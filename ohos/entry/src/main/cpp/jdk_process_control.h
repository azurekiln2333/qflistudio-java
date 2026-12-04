#ifndef QFLI_JDK_PROCESS_CONTROL_H
#define QFLI_JDK_PROCESS_CONTROL_H

// NAPI-free lifecycle shared by the bridge and the hosted real-process probe.
// This is ownership/drainage, not a sandbox: a descendant can leave the worker
// process group. Such a descendant keeps completion pending until it exits.
#include <cerrno>
#include <chrono>
#include <climits>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dirent.h>
#include <fcntl.h>
#include <initializer_list>
#include <list>
#include <mutex>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <system_error>
#include <thread>
#include <unistd.h>
#include <unordered_map>
#include <vector>

namespace qfli {
namespace jdk_process {

using Handle = int32_t;
using WorkerMain = int (*)(void*);
#ifdef QFLI_JDK_PROCESS_TESTING
enum class SetupFailure { None, Session, Subreaper, ForkWorker, WorkerGroup, Dup, Chdir, Ready };
#endif
struct StartOptions {
    const char* cwd = nullptr;
    int input = -1;
    int output = -1;
    int error = -1;
#ifdef QFLI_JDK_PROCESS_TESTING
    SetupFailure failure = SetupFailure::None;
    int gateDelayMs = 0;
#endif
};
struct StartResult { Handle handle; int error; };
enum class PollState { Pending, Complete, Error };
struct PollResult { PollState state; int exitCode; int error; };

namespace detail {
constexpr int kStartTimeoutMs = 1000;
constexpr int kGateTimeoutMs = 2000;
constexpr int kTickMs = 10;
constexpr size_t kMaxChildren = 65536;
enum Kind { Ready = 1, Launch, Cancel, Failure, Complete };
struct Message { int kind; int value; int worker; };

inline int Close(int& fd) {
    if (fd < 0) return 0;
    int owned = fd;
    fd = -1;
    // Linux/OHOS releases the descriptor even on EINTR. Never retry a reused fd.
    return close(owned) == 0 ? 0 : errno;
}
inline int Duplicate(int fd) { return fcntl(fd, F_DUPFD_CLOEXEC, 3); }
inline int Channel(int (&fds)[2]) {
    int raw[2];
    if (socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0, raw) != 0) return errno;
    fds[0] = Duplicate(raw[0]);
    int saved = fds[0] < 0 ? errno : 0;
    fds[1] = saved == 0 ? Duplicate(raw[1]) : -1;
    if (fds[1] < 0 && saved == 0) saved = errno;
    Close(raw[0]); Close(raw[1]);
    if (saved != 0) { Close(fds[0]); Close(fds[1]); }
    return saved;
}
inline int Send(int fd, int kind, int value = 0, pid_t worker = 0) {
    Message message{kind, value, static_cast<int>(worker)};
    ssize_t n = send(fd, &message, sizeof(message), MSG_DONTWAIT | MSG_NOSIGNAL);
    if (n == static_cast<ssize_t>(sizeof(message))) return 0;
    return n < 0 ? errno : EIO;
}
// 1 = packet, 0 = would block/interrupted, -1 = EOF or error.
inline int Receive(int fd, Message& message, int& error) {
    ssize_t n = recv(fd, &message, sizeof(message), MSG_DONTWAIT | MSG_TRUNC);
    if (n == static_cast<ssize_t>(sizeof(message))) return 1;
    if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) return 0;
    error = n == 0 ? EPIPE : n < 0 ? errno : EPROTO;
    return -1;
}
inline int64_t Now() {
    return std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
inline void Pause(int fd = -1) {
    pollfd descriptor{fd, POLLIN, 0};
    // A fixed sleep on a closed/failed control channel avoids a HUP busy loop.
    poll(fd < 0 ? nullptr : &descriptor, fd < 0 ? 0 : 1, kTickMs);
}
inline bool Decimal(const char* text, int& value) {
    if (!text || !*text) return false;
    int parsed = 0;
    for (const char* p = text; *p; ++p) {
        if (*p < '0' || *p > '9' || parsed > (INT_MAX - (*p - '0')) / 10) return false;
        parsed = parsed * 10 + *p - '0';
    }
    value = parsed;
    return true;
}
inline int CloseExcept(std::initializer_list<int> keep) {
    DIR* directory = opendir("/proc/self/fd");
    if (!directory) return errno;
    int own = dirfd(directory);
    int error = 0;
    for (;;) {
        errno = 0;
        dirent* entry = readdir(directory);
        if (!entry) { if (errno != 0 && error == 0) error = errno; break; }
        int fd;
        if (!Decimal(entry->d_name, fd) || fd == own) continue;
        bool retained = false;
        for (int wanted : keep) if (wanted == fd) retained = true;
        if (!retained && close(fd) != 0 && error == 0) error = errno;
    }
    if (closedir(directory) != 0 && error == 0) error = errno;
    return error;
}
// The private supervisor is the sole reaper, with SIGCHLD reset and inherited
// handlers blocked. During this COMPLETE /proc PID/stat pass it does not reap.
// A direct child cannot disappear even if it exits: it remains a zombie. New
// adoptions cannot hide an existing subtree whose direct ancestor is also pinned.
// Never reuse a snapshot after reaping any child. Missing/partial/unreadable data
// is not proof of no children. Full proc visibility on OHOS is a runtime gate.
inline int Children(std::vector<pid_t>& result) {
    result.clear();
    DIR* directory = opendir("/proc");
    if (!directory) return errno;
    int error = 0;
    for (;;) {
        errno = 0;
        dirent* entry = readdir(directory);
        if (!entry) { if (errno != 0) error = errno; break; }
        int pid;
        if (!Decimal(entry->d_name, pid) || pid <= 0) continue;
        char path[64];
        std::snprintf(path, sizeof(path), "/proc/%d/stat", pid);
        int fd = open(path, O_RDONLY | O_CLOEXEC);
        if (fd < 0) {
            if (errno == ENOENT || errno == ESRCH) continue; // unrelated processes may vanish.
            error = errno; break;
        }
        char text[16384];
        size_t used = 0;
        for (;;) {
            if (used == sizeof(text) - 1) { error = EOVERFLOW; break; }
            ssize_t n = read(fd, text + used, sizeof(text) - 1 - used);
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) { error = errno; break; }
            if (n == 0) break;
            used += static_cast<size_t>(n);
        }
        int closed = Close(fd);
        if (error == ENOENT || error == ESRCH) { error = 0; continue; }
        if (error == 0) error = closed;
        if (error != 0) break;
        text[used] = '\0';
        // comm can contain spaces, parentheses and newlines. Its LAST ')' is
        // followed by the single state field and PPID, never split comm on space.
        char* end = std::strrchr(text, ')');
        char* pidEnd = nullptr;
        errno = 0;
        long statPid = std::strtol(text, &pidEnd, 10);
        if (!end || end + 4 >= text + used || statPid != pid || !pidEnd || pidEnd + 1 >= text + used ||
            pidEnd[0] != ' ' || pidEnd[1] != '(' ||
            end[1] != ' ' || end[2] == '\0' || end[3] != ' ') { error = EPROTO; break; }
        char* parentEnd = nullptr;
        long parent = std::strtol(end + 4, &parentEnd, 10);
        if (errno != 0 || parent < 0 || parent > INT_MAX || parentEnd == end + 4 ||
            !parentEnd || *parentEnd != ' ') { error = EPROTO; break; }
        if (parent == getpid()) {
            if (result.size() == kMaxChildren) { error = EOVERFLOW; break; }
            try { result.push_back(static_cast<pid_t>(pid)); }
            catch (...) { error = ENOMEM; break; }
        }
    }
    if (closedir(directory) != 0 && error == 0) error = errno;
    return error;
}
inline int ChildSignals() {
    struct sigaction action{};
    action.sa_handler = SIG_DFL;
    sigemptyset(&action.sa_mask);
    return sigaction(SIGCHLD, &action, nullptr) == 0 ? 0 : errno;
}
inline int WorkerSignals() {
    struct sigaction action{};
    action.sa_handler = SIG_DFL;
    sigemptyset(&action.sa_mask);
    for (int signal = 1; signal < NSIG; ++signal) {
        if (signal == SIGKILL || signal == SIGSTOP) continue;
        // libc reserves internal signal numbers which sigaction rejects.
        if (sigaction(signal, &action, nullptr) != 0 && errno != EINVAL) return errno;
    }
    sigset_t empty;
    sigemptyset(&empty);
    return sigprocmask(SIG_SETMASK, &empty, nullptr) == 0 ? 0 : errno;
}
inline int ExitCode(const siginfo_t& status) {
    return status.si_code == CLD_EXITED ? status.si_status : 128 + status.si_status;
}
inline int GroupSignal(pid_t worker, pid_t supervisor) {
    // The sole reaper still owns the live or WNOWAIT-pinned leader. Only this
    // stored, reverified identity is ever used as a negative kill argument.
    pid_t group = getpgid(worker);
    if (group < 0) return errno;
    pid_t session = getsid(worker);
    if (session < 0) return errno;
    if (group != worker || session != supervisor) return EPROTO;
    if (kill(-worker, SIGKILL) == 0 || errno == ESRCH) return 0;
    return errno;
}
[[noreturn]] inline void Worker(const StartOptions& options, WorkerMain main, void* context,
                               int gate, pid_t supervisor) {
    int error = 0;
#ifdef QFLI_JDK_PROCESS_TESTING
    if (options.failure == SetupFailure::WorkerGroup) error = EPERM;
#endif
    if (error == 0 && setpgid(0, 0) != 0) error = errno;
    if (error == 0 && (getpgrp() != getpid() || getsid(0) != supervisor)) error = EPROTO;
#ifdef QFLI_JDK_PROCESS_TESTING
    if (error == 0 && options.failure == SetupFailure::Dup) error = EBADF;
#endif
    // All three sources have already been preserved on distinct >=3 fds.
    if (error == 0 && (dup2(options.input, STDIN_FILENO) < 0 ||
        dup2(options.output, STDOUT_FILENO) < 0 || dup2(options.error, STDERR_FILENO) < 0)) error = errno;
    if (error == 0) error = CloseExcept({STDIN_FILENO, STDOUT_FILENO, STDERR_FILENO, gate});
#ifdef QFLI_JDK_PROCESS_TESTING
    if (error == 0 && options.failure == SetupFailure::Chdir) error = ENOENT;
#endif
    if (error == 0 && chdir(options.cwd) != 0) error = errno;
    if (error == 0) error = Send(gate, Ready, 0, getpid());
    if (error != 0) { Send(gate, Failure, error); Close(gate); _exit(125); }
    int64_t deadline = Now() + kGateTimeoutMs;
    for (;;) {
        Message message{};
        int received = Receive(gate, message, error);
        if (received < 0 || Now() >= deadline) { Close(gate); _exit(125); }
        if (received == 1) {
            if (message.kind != Launch) { Close(gate); _exit(125); }
            break;
        }
        Pause(gate);
    }
    // CLOEXEC is insufficient for an in-process JLI launch. Close the gate
    // explicitly before any callback can fork a descendant or open a JVM.
    if (Close(gate) != 0 || WorkerSignals() != 0) _exit(125);
    int code = main(context);
    _exit(code);
}
[[noreturn]] inline void Supervisor(StartOptions options, WorkerMain main, void* context, int control) {
    // Drop other invocations' host endpoints even when subsequent setup fails.
    int error = CloseExcept({control, options.input, options.output, options.error});
    if (error == 0) error = ChildSignals();
    pid_t self = getpid();
#ifdef QFLI_JDK_PROCESS_TESTING
    if (error == 0 && options.failure == SetupFailure::Session) error = EPERM;
#endif
    if (error == 0 && setsid() < 0) error = errno;
    if (error == 0 && (getsid(0) != self || getpgrp() != self)) error = EPROTO;
#ifdef QFLI_JDK_PROCESS_TESTING
    if (error == 0 && options.failure == SetupFailure::Subreaper) error = EPERM;
#endif
    if (error == 0 && prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0) error = errno;
    int subreaper = 0;
    if (error == 0 && prctl(PR_GET_CHILD_SUBREAPER, &subreaper, 0, 0, 0) != 0) error = errno;
    if (error == 0 && subreaper != 1) error = EPROTO;
    std::vector<pid_t> children;
    if (error == 0) error = Children(children); // proc support checked before any launch.
    int gate[2]{-1, -1};
    if (error == 0) error = Channel(gate);
    pid_t worker = -1;
#ifdef QFLI_JDK_PROCESS_TESTING
    if (error == 0 && options.failure == SetupFailure::ForkWorker) error = EAGAIN;
#endif
    if (error == 0) {
        worker = fork();
        if (worker == 0) Worker(options, main, context, gate[1], self);
        if (worker < 0) error = errno;
    }
    Close(gate[1]);
    Close(options.input); Close(options.output); Close(options.error);
    if (worker < 0) {
        // No worker exists. The parent still requires Complete + a real reap.
        Send(control, Failure, error);
        siginfo_t status{};
        if (waitid(P_ALL, 0, &status, WEXITED | WNOHANG | WNOWAIT) < 0 && errno == ECHILD)
            Send(control, Complete, 125);
        Close(gate[0]); Close(control); _exit(125);
    }
    if (error == 0 && setpgid(worker, worker) != 0) error = errno;
    bool drain = error != 0;
    bool workerReady = false;
    bool released = false;
    bool notified = false;
    bool rootExited = false;
    bool rootReaped = false;
    bool identityLost = false;
    bool controlOpen = true;
    int code = 125;
    int lastError = 0;
    int64_t deadline = Now() + kGateTimeoutMs;
#ifdef QFLI_JDK_PROCESS_TESTING
    int64_t readyAfter = Now() + (options.gateDelayMs > 0 ? options.gateDelayMs : 0);
#endif
    for (;;) {
        if (controlOpen) {
            for (int i = 0; i < 4; ++i) {
                Message command{};
                int receiveError = 0;
                int received = Receive(control, command, receiveError);
                if (received < 0) { drain = true; controlOpen = false; Close(control); break; }
                if (received == 0) break;
                if (command.kind == Cancel) drain = true;
                else if (command.kind == Launch && notified && !drain && !released) {
                    int sent = Send(gate[0], Launch);
                    if (sent == 0) { released = true; Close(gate[0]); }
                    else { error = sent; drain = true; }
                } else { error = EPROTO; drain = true; }
            }
        }
        if (!released && !drain) {
            if (!workerReady) {
                Message ready{};
                int receiveError = 0;
                int received = Receive(gate[0], ready, receiveError);
                if (received < 0) { error = receiveError; drain = true; }
                else if (received == 1) {
                    if (ready.kind == Failure) { error = ready.value; drain = true; }
                    else if (ready.kind != Ready || ready.worker != worker ||
                             getpgid(worker) != worker || getsid(worker) != self) { error = EPROTO; drain = true; }
                    else workerReady = true;
                }
            }
            bool canNotify = workerReady;
#ifdef QFLI_JDK_PROCESS_TESTING
            if (options.failure == SetupFailure::Ready && workerReady) { error = EIO; drain = true; }
            canNotify = canNotify && Now() >= readyAfter;
#endif
            if (canNotify && !notified && !drain) {
                int snapshot = Children(children);
                if (snapshot != 0) { error = snapshot; drain = true; }
                else {
                    bool visible = false;
                    for (pid_t child : children) if (child == worker) visible = true;
                    if (!visible) { error = ECHILD; drain = true; }
                    else {
                        int sent = Send(control, Ready, 0, worker);
                        if (sent == 0) notified = true;
                        else if (sent != EAGAIN && sent != EWOULDBLOCK && sent != EINTR) { error = sent; drain = true; }
                    }
                }
            }
            if (Now() >= deadline) { error = ETIMEDOUT; drain = true; }
        }
        if (drain && !released) Close(gate[0]); // EOF aborts a worker still behind the gate.
        if (!rootExited && !rootReaped && !identityLost) {
            siginfo_t status{};
            int waited = waitid(P_PID, static_cast<id_t>(worker), &status, WEXITED | WNOHANG | WNOWAIT);
            if (waited < 0 && errno != EINTR) {
                error = errno; drain = true;
                if (errno == ECHILD) identityLost = true;
            }
            else if (waited == 0 && status.si_pid == worker) {
                rootExited = true; code = ExitCode(status); drain = true;
            }
        }
        if (drain && !rootReaped && !identityLost) {
            // Before Launch, only checked setup runs; the worker cannot have
            // descendants. A failed setpgid must still have a positive-PID
            // cleanup path, never an unverified negative group signal.
            int signalled = 0;
            if (!released) {
                if (kill(worker, SIGKILL) != 0 && errno != ESRCH) signalled = errno;
            } else signalled = GroupSignal(worker, self);
            if (signalled != 0) error = signalled;
        }
        if ((rootExited || rootReaped) && !identityLost) {
            int snapshot = released ? Children(children) : 0;
            if (!released) {
                children.clear();
                if (!rootReaped) {
                    try { children.push_back(worker); }
                    catch (...) { snapshot = ENOMEM; }
                }
            }
            if (snapshot != 0) error = snapshot;
            else {
                bool other = false;
                bool foundRoot = rootReaped;
                // Never wait while building the snapshot: the pinned leader and
                // no-removal invariant must survive through the EOF proof.
                for (pid_t child : children) {
                    if (!rootReaped && child == worker) { foundRoot = true; continue; }
                    other = true;
                }
                if (!foundRoot) error = ECHILD;
                else if (other) {
                    for (pid_t child : children) {
                        if (!rootReaped && child == worker) continue;
                        int status;
                        pid_t waited = waitpid(child, &status, WNOHANG);
                        if (waited < 0 && errno != EINTR) error = errno;
                    }
                    // A fresh snapshot is required after every reap, even when
                    // all listed nonroot children have just become zombies.
                } else {
                    if (!rootReaped) {
                        int signalled = released ? GroupSignal(worker, self) : 0; // LAST group signal while pinned.
                        if (signalled != 0) error = signalled;
                        else {
                            int status;
                            pid_t waited = waitpid(worker, &status, WNOHANG);
                            if (waited == worker) rootReaped = true;
                            else if (waited < 0 && errno != EINTR) {
                                error = errno;
                                if (errno == ECHILD) identityLost = true;
                            }
                        }
                    }
                    if (rootReaped) {
                        siginfo_t status{};
                        int waited = waitid(P_ALL, 0, &status, WEXITED | WNOHANG | WNOWAIT);
                        if (waited < 0 && errno == ECHILD) {
                            Close(gate[0]);
                            int sent = controlOpen ? Send(control, Complete, code) : 0;
                            if (sent == 0 || !controlOpen) { Close(control); _exit(0); }
                            if (sent != EAGAIN && sent != EWOULDBLOCK && sent != EINTR) {
                                Close(control); _exit(0);
                            }
                            error = sent;
                        } else if (waited < 0 && errno != EINTR) error = errno;
                    }
                }
            }
        }
        if (error != 0 && error != lastError && controlOpen) {
            int sent = Send(control, Failure, error);
            if (sent == 0) lastError = error;
        }
        // A pinned zombie is immediately waitable forever. Always sleep between
        // snapshots; never spin on it or block waiting for an escaped live child.
        Pause(controlOpen ? control : -1);
    }
}

struct Record {
    pid_t supervisor = -1;
    pid_t worker = -1;
    pid_t group = -1;
    int control = -1;
    bool ready = false;
    bool starting = true;
    bool issued = false;
    bool cancel = false;
    bool cancelSent = false;
    bool complete = false;
    bool reaped = false;
    bool reapLost = false;
    bool closed = false;
    bool delivered = false;
    int exitCode = 125;
    int error = 0;
    int fault = 0;
};
struct Registry {
    std::mutex mutex;
    int64_t next = 1; // Never wraps or reuses even a failed launch's reservation.
    std::unordered_map<Handle, Record> records;
    std::list<Handle> active; // Tombstones never participate in housekeeping sweeps.
};
inline void ReadMessages(Record& record) {
    for (int i = 0; i < 16 && record.control >= 0; ++i) {
        Message message{};
        int error = 0;
        int received = Receive(record.control, message, error);
        if (received == 0) break;
        if (received < 0) {
            if (error != EPIPE || !record.complete) record.fault = error;
            break;
        }
        if (message.kind == Ready && !record.ready && message.worker > 0) {
            record.worker = message.worker;
            record.group = message.worker;
            record.ready = true;
        } else if (message.kind == Failure && message.value > 0) record.error = message.value;
        else if (message.kind == Complete && !record.complete) {
            record.complete = true; record.exitCode = message.value;
        } else { record.fault = EPROTO; record.cancel = true; }
    }
}
inline void Refresh(Record& record) {
    if (record.closed || record.supervisor <= 0) return;
    ReadMessages(record);
    if (record.cancel && !record.cancelSent && record.control >= 0 && !record.complete) {
        int error = Send(record.control, Cancel);
        if (error == 0) record.cancelSent = true;
        // A terminal receipt can be queued between recv(EAGAIN) and send(EPIPE).
        // Retrying/draining that receipt, not the failed send, decides completion.
        else if (error != EAGAIN && error != EWOULDBLOCK && error != EINTR) record.error = error;
    }
    if (!record.reaped && !record.reapLost) {
        int status;
        pid_t waited = waitpid(record.supervisor, &status, WNOHANG);
        if (waited == record.supervisor) record.reaped = true;
        else if (waited < 0 && errno != EINTR) {
            record.fault = errno;
            // Another host reaper invalidates the owned PID. Never wait on a
            // subsequently reused numeric identity, even after a later retry.
            if (errno == ECHILD) record.reapLost = true;
        }
    }
    // Complete may have been queued AFTER the first receive and BEFORE reap.
    // Drain it now; only drained EOF without a receipt proves protocol failure.
    if (record.reaped) ReadMessages(record);
    if (record.reaped && record.complete && record.fault == 0) {
        int error = Close(record.control);
        if (error != 0) record.fault = error;
        else record.closed = true;
    }
}
inline Registry& Store() {
    // Process-lifetime storage: no shutdown join can wait on an escaped child.
    static Registry* registry = []() {
        Registry* value = new Registry;
        try {
            std::thread([value]() {
                for (;;) {
                    {
                        std::lock_guard<std::mutex> lock(value->mutex);
                        // Bound lock hold time independently of all historical
                        // handles. Rotate only live ownership, no blocking reap.
                        size_t budget = value->active.size() < 16 ? value->active.size() : 16;
                        while (budget-- != 0) {
                            auto node = value->active.begin();
                            auto found = value->records.find(*node);
                            if (found == value->records.end()) { value->active.erase(node); continue; }
                            Refresh(found->second);
                            if (!found->second.starting && found->second.closed) {
                                if (!found->second.issued) value->records.erase(found);
                                value->active.erase(node);
                            } else value->active.splice(value->active.end(), value->active, node);
                        }
                    }
                    std::this_thread::sleep_for(std::chrono::milliseconds(kTickMs));
                }
            }).detach();
        } catch (...) { delete value; throw; }
        return value;
    }();
    return *registry;
}
inline bool Valid(double number, Handle& handle) {
    if (!std::isfinite(number) || number < 1 || number > INT32_MAX || std::floor(number) != number) return false;
    handle = static_cast<Handle>(number);
    return true;
}
} // namespace detail

#ifdef QFLI_JDK_PROCESS_TESTING
// Fresh-process hooks only. They are absent from the shipped NAPI/JLI library.
inline int SetNextHandleForTest(int64_t next) {
    detail::Registry& registry = detail::Store();
    std::lock_guard<std::mutex> lock(registry.mutex);
    if (!registry.records.empty()) return EBUSY;
    if (next < registry.next || next > static_cast<int64_t>(INT32_MAX) + 1) return EINVAL;
    registry.next = next;
    return 0;
}
inline size_t FailedStartCountForTest() {
    detail::Registry& registry = detail::Store();
    std::lock_guard<std::mutex> lock(registry.mutex);
    size_t count = 0;
    for (auto& entry : registry.records) if (!entry.second.issued && !entry.second.closed) ++count;
    return count;
}
#endif

// Start duplicates caller-owned streams. The callback/context are copied by fork;
// neither is retained in the host. Ready precedes Launch, and ownership is in the
// registry before Launch is sent. A pre-release timeout cannot run the callback.
inline StartResult Start(const StartOptions& source, WorkerMain main, void* context) {
    using namespace detail;
    if (!source.cwd || !*source.cwd || !main) return {0, EINVAL};
    Registry* registry;
    try { registry = &Store(); }
    catch (const std::system_error& failure) { return {0, failure.code().value()}; }
    catch (...) { return {0, ENOMEM}; }
    struct sigaction disposition{};
    if (sigaction(SIGCHLD, nullptr, &disposition) != 0) return {0, errno};
    // Never alter the Flutter host's signal or subreaper policy. A host that
    // auto-reaps cannot supply the required private-supervisor reap receipt.
    if (disposition.sa_handler == SIG_IGN || (disposition.sa_flags & SA_NOCLDWAIT)) return {0, EINVAL};
    StartOptions options = source;
    options.input = Duplicate(source.input);
    int error = options.input < 0 ? errno : 0;
    options.output = error == 0 ? Duplicate(source.output) : -1;
    if (options.output < 0 && error == 0) error = errno;
    options.error = error == 0 ? Duplicate(source.error) : -1;
    if (options.error < 0 && error == 0) error = errno;
    int channel[2]{-1, -1};
    if (error == 0) error = Channel(channel);
    if (error != 0) {
        Close(options.input); Close(options.output); Close(options.error);
        return {0, error};
    }
    Handle handle = 0;
    {
        std::lock_guard<std::mutex> lock(registry->mutex);
        if (registry->next > INT32_MAX) error = EOVERFLOW;
        else {
            handle = static_cast<Handle>(registry->next++);
            // Allocate ownership before fork, so allocation failure cannot
            // strand an already-forked private supervisor.
            try {
                registry->records.emplace(handle, Record{});
                registry->active.push_back(handle);
            } catch (...) {
                registry->records.erase(handle);
                error = ENOMEM;
            }
        }
    }
    if (error != 0) {
        Close(options.input); Close(options.output); Close(options.error);
        Close(channel[0]); Close(channel[1]); return {0, error};
    }
    sigset_t all, previous;
    sigfillset(&all);
    error = pthread_sigmask(SIG_SETMASK, &all, &previous);
    pid_t supervisor = -1;
    if (error == 0) {
        supervisor = fork();
        if (supervisor == 0) Supervisor(options, main, context, channel[1]);
        if (supervisor < 0) error = errno;
        int restored = pthread_sigmask(SIG_SETMASK, &previous, nullptr);
        if (restored != 0 && error == 0) error = restored;
    }
    Close(channel[1]);
    Close(options.input); Close(options.output); Close(options.error);
    {
        std::lock_guard<std::mutex> lock(registry->mutex);
        Record& record = registry->records.at(handle);
        if (supervisor < 0) {
            registry->records.erase(handle); Close(channel[0]); return {0, error};
        }
        record.supervisor = supervisor;
        record.control = channel[0];
        if (error != 0) record.cancel = true;
    }
    int64_t deadline = Now() + kStartTimeoutMs;
    for (;;) {
        {
            std::lock_guard<std::mutex> lock(registry->mutex);
            auto found = registry->records.find(handle);
            if (found == registry->records.end()) return {0, error != 0 ? error : EIO};
            Record& record = found->second;
            Refresh(record);
            if (error == 0 && record.error != 0) error = record.error;
            if (error == 0 && record.fault != 0) error = record.fault;
            if (error == 0 && record.complete) error = EIO;
            if (error == 0 && record.ready) {
                int sent = Send(record.control, Launch);
                if (sent == 0) { record.issued = true; record.starting = false; return {handle, 0}; }
                if (sent != EAGAIN && sent != EWOULDBLOCK && sent != EINTR) error = sent;
            }
            if (error == 0 && Now() >= deadline) error = ETIMEDOUT;
            if (error != 0) {
                record.cancel = true; record.starting = false; Refresh(record);
                // The janitor keeps this unissued record until the private
                // supervisor proves ECHILD and is actually reaped. No wait here.
                return {0, error};
            }
        }
        Pause();
    }
}
inline PollResult Poll(double number) {
    using namespace detail;
    Handle handle;
    if (!Valid(number, handle)) return {PollState::Error, 0, EINVAL};
    Registry* stored;
    try { stored = &Store(); }
    catch (const std::system_error& failure) { return {PollState::Error, 0, failure.code().value()}; }
    catch (...) { return {PollState::Error, 0, ENOMEM}; }
    Registry& registry = *stored;
    std::lock_guard<std::mutex> lock(registry.mutex);
    auto found = registry.records.find(handle);
    if (found == registry.records.end() || !found->second.issued || found->second.delivered)
        return {PollState::Error, 0, ESRCH};
    Record& record = found->second;
    Refresh(record);
    if (record.fault != 0) return {PollState::Error, 0, record.fault};
    // A final packet is sufficient after closure/reap; retain nonterminal errors
    // only while real cleanup is still owned and retryable.
    if (record.closed) { record.delivered = true; return {PollState::Complete, record.exitCode, 0}; }
    if (record.error != 0) {
        int error = record.error; record.error = 0;
        return {PollState::Error, 0, error};
    }
    return {PollState::Pending, 0, 0};
}
// Cancellation records intent; it is NOT a completion/reaping acknowledgement.
// Issued tombstones make repeat cancellation safe without ever reusing handles.
inline int Cancel(double number) {
    using namespace detail;
    Handle handle;
    if (!Valid(number, handle)) return EINVAL;
    Registry* stored;
    try { stored = &Store(); }
    catch (const std::system_error& failure) { return failure.code().value(); }
    catch (...) { return ENOMEM; }
    Registry& registry = *stored;
    std::lock_guard<std::mutex> lock(registry.mutex);
    auto found = registry.records.find(handle);
    if (found == registry.records.end() || !found->second.issued) return ESRCH;
    Record& record = found->second;
    if (record.closed) return 0;
    record.cancel = true;
    Refresh(record);
    return record.fault;
}

} // namespace jdk_process
} // namespace qfli
#endif
