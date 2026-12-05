// GitHub-hosted Linux proof for the production OHOS process lifecycle core.
// This is not an OHOS SDK/NAPI/device test. No kill/wait implementation is
// substituted for the core: the separate cleanup code below is TEST ownership.
#ifndef QFLI_JDK_PROCESS_TESTING
#error Build this hosted probe with QFLI_JDK_PROCESS_TESTING=1
#endif
#ifndef __linux__
#error This proof requires a Linux GitHub-hosted runner
#endif
#include "../../../ohos/entry/src/main/cpp/jdk_process_control.h"

#include <algorithm>
#include <array>
#include <cfloat>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <map>
#include <memory>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <sys/stat.h>
#include <time.h>

namespace jp = qfli::jdk_process;
namespace {
using Clock = std::chrono::steady_clock;
using Milliseconds = std::chrono::milliseconds;
constexpr int kWaitMs = 4000;
constexpr int kFixtureWatchdogMs = 20000;
std::string executable;

void Require(bool condition, const std::string& reason) {
    if (!condition) throw std::runtime_error(reason);
}
void Sleep(int ms = 10) { std::this_thread::sleep_for(Milliseconds(ms)); }
bool Before(Clock::time_point deadline) { return Clock::now() < deadline; }
Clock::time_point Deadline(int ms = kWaitMs) { return Clock::now() + Milliseconds(ms); }
std::string Path(const std::string& directory, const std::string& name) {
    return directory + "/" + name;
}
struct Fd {
    int value = -1;
    Fd() = default;
    explicit Fd(int fd) : value(fd) {}
    Fd(const Fd&) = delete;
    Fd& operator=(const Fd&) = delete;
    ~Fd() { Close(); }
    void Close() { if (value >= 0) { int fd = value; value = -1; close(fd); } }
};
void WriteAll(int fd, const std::string& text) {
    size_t position = 0;
    while (position < text.size()) {
        ssize_t n = write(fd, text.data() + position, text.size() - position);
        if (n < 0 && errno == EINTR) continue;
        Require(n > 0, "write failed: " + std::to_string(errno));
        position += static_cast<size_t>(n);
    }
}
void Put(const std::string& path, const std::string& data = "release\n") {
    Fd fd(open(path.c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600));
    Require(fd.value >= 0, "cannot open fixture file " + path);
    WriteAll(fd.value, data);
}
std::string ReadFile(const std::string& path) {
    std::ifstream input(path, std::ios::binary);
    return std::string(std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>());
}
bool Exists(const std::string& path) { return access(path.c_str(), F_OK) == 0; }
void Nonblock(int fd) {
    int flags = fcntl(fd, F_GETFL);
    Require(flags >= 0 && fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0, "fcntl nonblock");
}
struct Capture {
    Fd reader;
    Fd writer;
    std::string bytes;
    bool eof = false;
    Capture() {
        int fds[2];
        Require(pipe2(fds, O_CLOEXEC) == 0, "capture pipe");
        reader.value = fds[0]; writer.value = fds[1]; Nonblock(reader.value);
    }
    void Drain() {
        char buffer[4096];
        for (int i = 0; i < 128 && reader.value >= 0; ++i) {
            ssize_t n = read(reader.value, buffer, sizeof(buffer));
            if (n < 0 && errno == EINTR) continue;
            if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return;
            Require(n >= 0, "capture read");
            if (n == 0) { eof = true; reader.Close(); return; }
            bytes.append(buffer, static_cast<size_t>(n));
            Require(bytes.size() <= 1024 * 1024, "unbounded fixture output");
        }
    }
};

// /proc here is independent Linux TEST inventory, not production completion.
// Identity includes starttime so cleanup never signals a recycled numeric PID.
struct Identity {
    pid_t pid = -1;
    pid_t parent = -1;
    pid_t group = -1;
    pid_t session = -1;
    char state = '?';
    uint64_t start = 0;
    uint64_t cpu = 0;
};
bool Stat(pid_t pid, Identity& identity) {
    std::ifstream input("/proc/" + std::to_string(pid) + "/stat", std::ios::binary);
    if (!input) return false;
    std::string text((std::istreambuf_iterator<char>(input)), std::istreambuf_iterator<char>());
    size_t end = text.rfind(')');
    if (end == std::string::npos) return false;
    std::istringstream fields(text.substr(end + 1));
    Identity result; result.pid = pid;
    if (!(fields >> result.state >> result.parent >> result.group >> result.session)) return false;
    std::string field;
    uint64_t user = 0, system = 0;
    for (int number = 7; number <= 21; ++number) {
        if (!(fields >> field)) return false;
        if (number == 14) user = std::stoull(field);
        if (number == 15) system = std::stoull(field);
    }
    if (!(fields >> result.start)) return false;
    result.cpu = user + system;
    identity = result; return true;
}
bool Same(const Identity& identity) {
    Identity current;
    return Stat(identity.pid, current) && current.start == identity.start;
}
bool Live(const Identity& identity) {
    Identity current;
    return Stat(identity.pid, current) && current.start == identity.start && current.state != 'Z';
}
Identity Inspect(pid_t pid) {
    Identity result; Require(Stat(pid, result), "missing process " + std::to_string(pid)); return result;
}
std::vector<Identity> Descendants() {
    std::map<pid_t, Identity> processes;
    DIR* directory = opendir("/proc");
    Require(directory != nullptr, "test /proc inventory unavailable");
    while (dirent* entry = readdir(directory)) {
        char* end = nullptr;
        long value = std::strtol(entry->d_name, &end, 10);
        if (!*entry->d_name || !end || *end || value <= 0 || value > INT_MAX) continue;
        Identity identity;
        if (Stat(static_cast<pid_t>(value), identity)) processes.emplace(identity.pid, identity);
    }
    Require(closedir(directory) == 0, "close test /proc inventory");
    std::set<pid_t> owned{getpid()};
    bool changed = true;
    while (changed) {
        changed = false;
        for (const auto& entry : processes) {
            if (owned.count(entry.second.parent) && owned.insert(entry.first).second) changed = true;
        }
    }
    std::vector<Identity> result;
    for (pid_t pid : owned) if (pid != getpid()) result.push_back(processes.at(pid));
    return result;
}
void KillTestOwned(const Identity& identity) {
    Require(identity.pid > 1 && identity.pid != getpid(), "unsafe test cleanup PID");
    if (Same(identity)) Require(kill(identity.pid, SIGKILL) == 0 || errno == ESRCH, "test-owned kill");
}
void NoChildren() {
    siginfo_t status{};
    int result = waitid(P_ALL, 0, &status, WEXITED | WNOHANG | WNOWAIT);
    Require(result < 0 && errno == ECHILD, "private child remains after production completion");
    Require(Descendants().empty(), "fixture descendants remain after production completion");
}
// Runs even after assertion failure. It NEVER establishes a successful core
// cleanup assertion: any process found here makes an otherwise passing case fail.
bool CleanupTestOwner(bool& found) {
    found = false;
    auto deadline = Deadline();
    do {
        auto owned = Descendants();
        if (!owned.empty()) found = true;
        for (const auto& identity : owned) KillTestOwned(identity);
        bool noChildren = false;
        for (int i = 0; i < 1024; ++i) {
            int status = 0;
            pid_t pid = waitpid(-1, &status, WNOHANG);
            if (pid > 0) { found = true; continue; }
            if (pid < 0 && errno == EINTR) continue;
            noChildren = pid < 0 && errno == ECHILD;
            break;
        }
        if (noChildren && Descendants().empty()) return true;
        Sleep();
    } while (Before(deadline));
    return false;
}
int FdCount() {
    DIR* directory = opendir("/proc/self/fd");
    Require(directory != nullptr, "fd inventory");
    int result = 0;
    while (dirent* entry = readdir(directory)) {
        if (entry->d_name[0] != '.') ++result;
    }
    Require(closedir(directory) == 0, "close fd inventory");
    return result;
}
int WaitOwned(pid_t pid, int milliseconds = kWaitMs) {
    auto deadline = Deadline(milliseconds);
    do {
        int status = 0;
        pid_t result = waitpid(pid, &status, WNOHANG);
        if (result == pid) return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
        Require(result == 0 || (result < 0 && errno == EINTR), "test owner could not reap " + std::to_string(pid));
        Sleep();
    } while (Before(deadline));
    throw std::runtime_error("test-owned wait watchdog: " + std::to_string(pid));
}

struct Event { std::string tag; pid_t pid; pid_t parent; pid_t group; pid_t session; };
std::vector<Event> Events(const std::string& path) {
    std::istringstream input(ReadFile(path));
    std::vector<Event> result;
    Event event{};
    while (input >> event.tag >> event.pid >> event.parent >> event.group >> event.session) result.push_back(event);
    return result;
}
Event WaitEvent(const std::string& path, const std::string& tag) {
    auto deadline = Deadline();
    do {
        for (const auto& event : Events(path)) if (event.tag == tag) return event;
        Sleep();
    } while (Before(deadline));
    throw std::runtime_error("fixture event watchdog: " + path + ":" + tag);
}
void Emit(const std::string& path, const char* tag) {
    Fd fd(open(path.c_str(), O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600));
    Require(fd.value >= 0, "fixture event open");
    std::string row = std::string(tag) + " " + std::to_string(getpid()) + " " + std::to_string(getppid()) +
        " " + std::to_string(getpgrp()) + " " + std::to_string(getsid(0)) + "\n";
    WriteAll(fd.value, row);
}
void WaitRelease(const std::string& path) {
    auto deadline = Deadline(kFixtureWatchdogMs);
    while (!Exists(path)) {
        if (!Before(deadline)) _exit(190);
        Sleep();
    }
}
[[noreturn]] void Writer(const std::string& events, const char* tag) {
    Emit(events, tag);
    auto deadline = Deadline(kFixtureWatchdogMs);
    while (Before(deadline)) {
        WriteAll(STDOUT_FILENO, std::string(tag) + ":stdout\n");
        WriteAll(STDERR_FILENO, std::string(tag) + ":stderr\n");
        Sleep(20);
    }
    _exit(190);
}
int Fixture(const std::string& mode, const std::string& events, const std::string& release, int code) {
    Emit(events, "root");
    WriteAll(STDOUT_FILENO, "root:stdout\n");
    WriteAll(STDERR_FILENO, "root:stderr\n");
    if (mode == "finite") {
        char buffer[4096];
        for (;;) {
            ssize_t n = read(STDIN_FILENO, buffer, sizeof(buffer));
            if (n < 0 && errno == EINTR) continue;
            Require(n >= 0, "fixture stdin");
            if (n == 0) break;
            WriteAll(STDOUT_FILENO, std::string(buffer, static_cast<size_t>(n)));
        }
        WriteAll(STDOUT_FILENO, "\nUTF-8: \xe4\xbd\xa0\xe5\xa5\xbd\n");
        return code;
    }
    if (mode == "signal") { raise(SIGTERM); return 191; }
    if (mode == "stopped") { raise(SIGSTOP); return 192; }
    if (mode == "tree") {
        pid_t child = fork();
        Require(child >= 0, "fixture fork child");
        if (child == 0) {
            Emit(events, "child");
            pid_t grandchild = fork();
            if (grandchild < 0) _exit(193);
            if (grandchild == 0) Writer(events, "grandchild");
            Writer(events, "child-writer");
        }
    } else if (mode == "escaped") {
        pid_t child = fork();
        Require(child >= 0, "fixture fork detached");
        if (child == 0) {
            if (setsid() < 0) _exit(194);
            Writer(events, "detached");
        }
    } else Require(mode == "hold" || mode == "sentinel", "unknown fixture mode");
    WaitRelease(release);
    Emit(events, "root-exit");
    return code;
}
struct ExecSpec {
    std::vector<std::string> strings;
    std::vector<char*> argv;
    std::string entered;
    ExecSpec(const std::string& directory, const std::string& label, const std::string& mode, int code = 0)
        : strings{executable, "--fixture", mode, Path(directory, label + ".events"),
                  Path(directory, label + ".release"), std::to_string(code)},
          entered(Path(directory, label + ".entered")) {
        for (auto& item : strings) argv.push_back(&item[0]);
        argv.push_back(nullptr);
    }
};
int ExecWorker(void* context) {
    auto* spec = static_cast<ExecSpec*>(context);
    // Record entry before any callback check can fail. The path is built before
    // fork, and the marker is closed before the independent pre-exec FD check.
    int fd = open(spec->entered.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    if (fd < 0) return 195;
    if (close(fd) != 0) return 195;
    // Inspect BEFORE exec: CLOEXEC would otherwise hide the control/gate leaks
    // which break the actual in-process (non-exec) JLI callback contract.
    DIR* descriptors = opendir("/proc/self/fd");
    if (!descriptors) return 199;
    int inventory = dirfd(descriptors);
    bool clean = true;
    for (;;) {
        errno = 0;
        dirent* entry = readdir(descriptors);
        if (!entry) { if (errno != 0) clean = false; break; }
        char* end = nullptr;
        long fd = std::strtol(entry->d_name, &end, 10);
        if (*entry->d_name && end && *end == '\0' && fd > 2 && fd != inventory) clean = false;
    }
    if (closedir(descriptors) != 0 || !clean) return 199;
    execv(spec->argv[0], spec->argv.data());
    return 127;
}
struct Launch {
    std::string directory;
    std::string label;
    ExecSpec spec;
    Fd input;
    Capture output;
    Capture error;
    jp::Handle handle = 0;
    Launch(const std::string& cwd, const std::string& name, const std::string& mode, int code = 0)
        : directory(cwd), label(name), spec(cwd, name, mode, code),
          input(open(Path(cwd, "stdin").c_str(), O_RDONLY | O_CLOEXEC)) {
        Require(input.value >= 0, "fixture input");
    }
    jp::StartOptions Options() const {
        jp::StartOptions options;
        options.cwd = directory.c_str(); options.input = input.value;
        options.output = output.writer.value; options.error = error.writer.value;
        return options;
    }
    void CloseCallerStreams() { input.Close(); output.writer.Close(); error.writer.Close(); }
    void Drain() { output.Drain(); error.Drain(); }
    std::string EventPath() const { return Path(directory, label + ".events"); }
    Event Root() { return WaitEvent(EventPath(), "root"); }
    void Release() { Put(Path(directory, label + ".release")); }
};
std::unique_ptr<Launch> StartFixture(const std::string& directory, const std::string& label,
                                   const std::string& mode, int code = 0) {
    auto launch = std::make_unique<Launch>(directory, label, mode, code);
    auto result = jp::Start(launch->Options(), ExecWorker, &launch->spec);
    launch->CloseCallerStreams();
    Require(result.handle > 0 && result.error == 0, "Start failed: " + std::to_string(result.error));
    launch->handle = result.handle; return launch;
}
void Ready(const Event& root) {
    Require(root.pid > 1 && root.parent > 1, "invalid ready identities");
    Require(root.group == root.pid && root.session == root.parent && root.session != root.pid,
            "worker must own distinct PGID in private supervisor SID");
    Identity supervisor = Inspect(root.parent);
    Require(supervisor.group == root.parent && supervisor.session == root.parent,
            "supervisor must own SID and PGID before exec callback");
    Require(root.group != getpgrp() && root.session != getsid(0), "fixture inherited host group/session");
}
void PendingFor(Launch& launch, int milliseconds = 150) {
    auto deadline = Deadline(milliseconds);
    do {
        launch.Drain();
        auto result = jp::Poll(static_cast<double>(launch.handle));
        Require(result.state == jp::PollState::Pending, "expected Pending while a real owner remains");
        Sleep();
    } while (Before(deadline));
}
int Complete(Launch& launch) {
    auto deadline = Deadline();
    int code = -1;
    do {
        launch.Drain();
        auto result = jp::Poll(static_cast<double>(launch.handle));
        Require(result.state != jp::PollState::Error, "Poll error: " + std::to_string(result.error));
        if (result.state == jp::PollState::Complete) { code = result.exitCode; break; }
        Sleep();
    } while (Before(deadline));
    Require(code >= 0, "production completion watchdog");
    // Completion must already imply no remaining writers, not merely root exit.
    launch.Drain();
    Require(launch.output.eof && launch.error.eof, "Complete before final output EOF");
    for (const auto& event : Events(launch.EventPath())) {
        Identity identity;
        Require(!Stat(event.pid, identity), "Complete left fixture PID " + std::to_string(event.pid));
    }
    return code;
}
void Cancel(Launch& launch) {
    Require(jp::Cancel(static_cast<double>(launch.handle)) == 0, "Cancel failed");
}
void FailedStartsDrained() {
    auto deadline = Deadline();
    while (jp::FailedStartCountForTest() != 0 && Before(deadline)) Sleep();
    Require(jp::FailedStartCountForTest() == 0, "failed-start janitor retained ownership/FD");
    NoChildren();
}

void CaseReady(const std::string& directory) {
    auto launch = StartFixture(directory, "ready", "hold");
    Ready(launch->Root()); PendingFor(*launch);
    launch->Release(); Require(Complete(*launch) == 0, "normal ready exit");
}
void CaseFinite(const std::string& directory, int code) {
    auto launch = StartFixture(directory, "finite", "finite", code);
    Require(Complete(*launch) == code, "ordinary nonzero exit mapping");
    Require(launch->output.bytes == "root:stdout\n" + ReadFile(Path(directory, "stdin")) +
            "\nUTF-8: \xe4\xbd\xa0\xe5\xa5\xbd\n", "binary stdin/UTF-8/final stdout mismatch");
    Require(launch->error.bytes == "root:stderr\n", "stderr mismatch");
}
void CaseSignal(const std::string& directory) {
    auto launch = StartFixture(directory, "signal", "signal");
    Require(Complete(*launch) == 128 + SIGTERM, "signal exit mapping");
}
void CaseImmediate(const std::string& directory) {
    for (int i = 0; i < 24; ++i) {
        auto launch = StartFixture(directory, "immediate-" + std::to_string(i), "hold");
        Cancel(*launch); Cancel(*launch);
        Require(Complete(*launch) == 128 + SIGKILL, "immediate Cancel did not kill real worker");
        Require(!Exists(Path(directory, launch->label + ".release")), "test accidentally released callback workload");
        Require(jp::Cancel(launch->handle) == 0, "repeat cancellation after reap");
    }
}
void CaseTree(const std::string& directory, bool cancel) {
    auto launch = StartFixture(directory, "tree", "tree");
    auto root = launch->Root(); Ready(root);
    auto child = WaitEvent(launch->EventPath(), "child");
    auto grandchild = WaitEvent(launch->EventPath(), "grandchild");
    Require(child.group == root.pid && grandchild.group == root.pid, "fixture tree group");
    Require(Live(Inspect(grandchild.pid)), "grandchild never became a real writer");
    PendingFor(*launch);
    Require(launch->output.bytes.find("grandchild:stdout\n") != std::string::npos &&
            launch->error.bytes.find("grandchild:stderr\n") != std::string::npos,
            "grandchild did not exercise BOTH held/writing outputs");
    if (cancel) Cancel(*launch); else launch->Release();
    Require(Complete(*launch) == (cancel ? 128 + SIGKILL : 0), "root/tree exit code");
    Identity supervisor;
    Require(!Stat(root.parent, supervisor), "supervisor not reaped");
}
void CaseStopped(const std::string& directory) {
    auto launch = StartFixture(directory, "stopped", "stopped");
    auto root = launch->Root(); Ready(root);
    auto deadline = Deadline();
    Identity identity;
    do {
        Require(Stat(root.pid, identity), "stopped worker disappeared");
        if (identity.state == 'T') break;
        Sleep();
    } while (Before(deadline));
    Require(identity.state == 'T', "worker never stopped");
    PendingFor(*launch); Cancel(*launch);
    Require(Complete(*launch) == 128 + SIGKILL, "stopped root cleanup/status");
}
void CaseEscaped(const std::string& directory) {
    auto launch = StartFixture(directory, "escaped", "escaped");
    auto root = launch->Root(); Ready(root);
    Identity rootIdentity = Inspect(root.pid);
    auto event = WaitEvent(launch->EventPath(), "detached");
    Identity detached = Inspect(event.pid);
    Require(event.session == event.pid && event.group == event.pid && event.session != root.session,
            "fixture did not actually escape with setsid");
    launch->Release();
    auto deadline = Deadline();
    Identity observedRoot;
    do {
        Require(Stat(root.pid, observedRoot) && observedRoot.start == rootIdentity.start,
                "root was reaped before detached ownership drained");
        if (observedRoot.state == 'Z') break;
        Sleep();
    } while (Before(deadline));
    Require(observedRoot.state == 'Z', "root did not really exit into pinned zombie state");
    Require(Inspect(detached.pid).parent == root.parent, "detached child not adopted by private supervisor");
    Identity before = Inspect(root.parent);
    PendingFor(*launch, 400);
    Require(Stat(root.pid, observedRoot) && observedRoot.start == rootIdentity.start && observedRoot.state == 'Z',
            "Pending lost original pinned root while detached child stayed alive");
    Identity after = Inspect(root.parent);
    long ticks = sysconf(_SC_CLK_TCK);
    Require(ticks > 0 && after.cpu - before.cpu <= static_cast<uint64_t>(ticks / 4 + 2),
            "private drain busy-spun while detached child stayed alive");
    Require(Live(detached), "production unexpectedly killed TEST-owned escaped fixture");
    Require(!launch->output.eof && !launch->error.eof, "detached output ownership was not real");
    Cancel(*launch); PendingFor(*launch); Require(Live(detached), "Cancel crossed escaped session boundary");
    Require(Stat(root.pid, observedRoot) && observedRoot.start == rootIdentity.start && observedRoot.state == 'Z',
            "Cancel reaped original root before detached ownership drained");
    // Intentional escape: only the test owner can unblock this cleanup fence.
    KillTestOwned(detached);
    Require(Complete(*launch) == 0, "detached cleanup lost genuine normal root status");
    Require(!Same(rootIdentity), "Complete retained original pinned root");
    Require(!Same(detached), "detached child not reaped after test-owned kill");
}

pid_t SpawnExec(ExecSpec& spec, bool session = false) {
    pid_t pid = fork(); Require(pid >= 0, "test helper fork");
    if (pid == 0) {
        if (session && setsid() < 0) _exit(196);
        int null = open("/dev/null", O_RDWR);
        if (null < 0 || dup2(null, 0) < 0 || dup2(null, 1) < 0 || dup2(null, 2) < 0) _exit(196);
        if (null > 2) close(null);
        execv(spec.argv[0], spec.argv.data()); _exit(127);
    }
    return pid;
}
void CaseHandles(const std::string& directory) {
    ExecSpec sentinelSpec(directory, "sentinel", "sentinel");
    pid_t sentinelPid = SpawnExec(sentinelSpec, true);
    WaitEvent(Path(directory, "sentinel.events"), "root");
    Identity sentinel = Inspect(sentinelPid);
    auto first = StartFixture(directory, "first", "tree");
    auto second = StartFixture(directory, "second", "hold");
    auto firstRoot = first->Root(); auto secondRoot = second->Root();
    Ready(firstRoot); Ready(secondRoot);
    WaitEvent(first->EventPath(), "grandchild");
    Identity secondIdentity = Inspect(secondRoot.pid);
    Require(first->handle != second->handle && firstRoot.group != secondRoot.group &&
            firstRoot.session != secondRoot.session, "concurrent sessions alias ownership");
    const std::array<double, 12> invalid{{0, -0.0, -1, 0.5, 1.5,
        static_cast<double>(first->handle) + 0.25,
        static_cast<double>(INT32_MAX) + 1, 4294967296.0 + first->handle,
        DBL_MAX, std::numeric_limits<double>::quiet_NaN(),
        std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity()}};
    for (double number : invalid) {
        Require(jp::Cancel(number) == EINVAL, "invalid double Cancel not rejected before signalling");
        auto result = jp::Poll(number);
        Require(result.state == jp::PollState::Error && result.error == EINVAL, "invalid double Poll accepted");
        Require(Live(sentinel) && Live(secondIdentity), "invalid number signalled an unrelated process");
        Require(jp::Poll(first->handle).state == jp::PollState::Pending, "invalid number killed aliased first handle");
        first->Drain(); second->Drain();
    }
    double neverIssued = static_cast<double>(second->handle) + 100000;
    Require(jp::Cancel(neverIssued) == ESRCH, "never-issued Cancel");
    Require(jp::Poll(neverIssued).error == ESRCH, "never-issued Poll");
    Cancel(*first); Cancel(*first);
    Require(Complete(*first) == 128 + SIGKILL, "first concurrent cleanup");
    PendingFor(*second); Require(Live(sentinel) && Live(secondIdentity), "first cleanup crossed session boundary");
    auto third = StartFixture(directory, "third", "hold");
    auto thirdRoot = third->Root(); Identity thirdIdentity = Inspect(thirdRoot.pid);
    Require(third->handle > second->handle, "handles reused or wrapped");
    for (int i = 0; i < 12; ++i) {
        Require(jp::Cancel(first->handle) == 0, "stale Cancel not idempotent");
        auto stale = jp::Poll(first->handle);
        Require(stale.state == jp::PollState::Error && stale.error == ESRCH, "stale Poll fabricated status");
        Require(Live(sentinel) && Live(secondIdentity) && Live(thirdIdentity), "stale handle signalled live/unrelated owner");
    }
    Cancel(*second); Require(Complete(*second) == 128 + SIGKILL, "second concurrent cleanup");
    Cancel(*third); Require(Complete(*third) == 128 + SIGKILL, "third concurrent cleanup");
    Require(Live(sentinel), "unrelated sentinel was signalled");
    Put(Path(directory, "sentinel.release"));
    Require(WaitOwned(sentinelPid) == 0, "sentinel did not exit only on TEST release");
}
void CaseExhaustion(const std::string& directory) {
    Require(jp::SetNextHandleForTest(0) == EINVAL, "zero next-handle seam");
    Require(jp::SetNextHandleForTest(static_cast<int64_t>(INT32_MAX) + 2) == EINVAL, "overflow next-handle seam");
    Require(jp::SetNextHandleForTest(INT32_MAX) == 0, "fresh registry exhaustion seam");
    auto last = StartFixture(directory, "last", "hold");
    last->Root(); Require(last->handle == INT32_MAX, "last exact positive int32 handle");
    Require(jp::SetNextHandleForTest(INT32_MAX) == EBUSY, "seam mutated a live registry");
    int baseline = FdCount();
    {
        Launch exhausted(directory, "exhausted", "hold");
        auto result = jp::Start(exhausted.Options(), ExecWorker, &exhausted.spec);
        exhausted.CloseCallerStreams();
        Require(result.handle == 0 && result.error == EOVERFLOW, "handle exhaustion wrapped or launched");
        exhausted.Drain();
        Require(exhausted.output.eof && exhausted.error.eof && !Exists(exhausted.spec.entered),
                "exhaustion leaked streams or invoked callback");
    }
    Require(FdCount() == baseline, "exhaustion leaked host descriptors");
    Cancel(*last); Require(Complete(*last) == 128 + SIGKILL, "last-handle cleanup");
    Require(jp::Cancel(INT32_MAX) == 0 && jp::Poll(INT32_MAX).error == ESRCH, "last handle stale safety");
}
void CaseSetup(const std::string& directory) {
    const std::array<jp::SetupFailure, 7> failures{{jp::SetupFailure::Session, jp::SetupFailure::Subreaper,
        jp::SetupFailure::ForkWorker, jp::SetupFailure::WorkerGroup, jp::SetupFailure::Dup,
        jp::SetupFailure::Chdir, jp::SetupFailure::Ready}};
    int baseline = FdCount();
    int number = 0;
    for (auto failure : failures) for (int repeat = 0; repeat < 8; ++repeat) {
        {
            Launch launch(directory, "failure-" + std::to_string(number++), "hold");
            auto options = launch.Options(); options.failure = failure;
            auto result = jp::Start(options, ExecWorker, &launch.spec);
            launch.CloseCallerStreams();
            Require(result.handle == 0 && result.error > 0, "setup failure issued usable handle");
            FailedStartsDrained(); launch.Drain();
            Require(!Exists(launch.spec.entered), "failed setup ran callback before release");
            Require(launch.output.eof && launch.error.eof, "failed setup leaked stream writers");
        }
        Require(FdCount() == baseline, "repeated setup failure leaked host descriptors");
    }
    // Natural failures are not only a test-switch exercise.
    {
        Launch launch(directory, "bad-fd", "hold");
        auto options = launch.Options(); options.input = -1;
        auto result = jp::Start(options, ExecWorker, &launch.spec);
        launch.CloseCallerStreams();
        Require(result.handle == 0 && result.error == EBADF, "invalid caller FD accepted");
        FailedStartsDrained(); launch.Drain();
        Require(!Exists(launch.spec.entered) && launch.output.eof && launch.error.eof, "bad FD ownership cleanup");
    }
    Require(FdCount() == baseline, "bad caller FD leaked descriptors");
}
void CaseGate(const std::string& directory) {
    int baseline = FdCount();
    for (int i = 0; i < 3; ++i) {
        {
            Launch launch(directory, "gate-" + std::to_string(i), "hold");
            auto options = launch.Options(); options.gateDelayMs = 1500;
            auto started = Clock::now();
            auto result = jp::Start(options, ExecWorker, &launch.spec);
            auto elapsed = std::chrono::duration_cast<Milliseconds>(Clock::now() - started).count();
            launch.CloseCallerStreams();
            Require(result.handle == 0 && result.error == ETIMEDOUT, "pre-Ready gate did not time out");
            Require(elapsed < 2500, "Start gate blocked beyond bounded startup");
            FailedStartsDrained(); launch.Drain();
            Require(!Exists(launch.spec.entered) && Events(launch.EventPath()).empty(), "late callback after failed gate");
            Require(launch.output.eof && launch.error.eof, "timed-out gate retained output writers");
        }
        Require(FdCount() == baseline, "timed-out setup leaked descriptors");
    }
}

int StdioHelper(const std::string& directory) {
    // Sources deliberately collide with destinations: input=1/output=2/error=0.
    // Opening these after closing standard FDs also exercises valid 0/1/2 inputs.
    close(0); close(1); close(2);
    int error = open(Path(directory, "stdio-error").c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
    int input = open(Path(directory, "stdin").c_str(), O_RDONLY);
    int output = open(Path(directory, "stdio-output").c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
    Require(error == 0 && input == 1 && output == 2, "stdio collision fixture not real");
    ExecSpec spec(directory, "stdio", "finite");
    jp::StartOptions options; options.cwd = directory.c_str();
    options.input = input; options.output = output; options.error = error;
    auto result = jp::Start(options, ExecWorker, &spec);
    close(0); close(1); close(2);
    Require(result.handle > 0 && result.error == 0, "closed-stdio Start");
    auto deadline = Deadline();
    bool complete = false;
    do {
        auto polled = jp::Poll(result.handle);
        Require(polled.state != jp::PollState::Error, "closed-stdio Poll");
        if (polled.state == jp::PollState::Complete) {
            Require(polled.exitCode == 0, "closed-stdio child failed"); complete = true; break;
        }
        Sleep();
    } while (Before(deadline));
    Require(complete, "closed-stdio completion watchdog"); NoChildren(); return 0;
}
pid_t Helper(const std::vector<std::string>& arguments) {
    std::vector<std::string> strings{executable, "--helper"};
    strings.insert(strings.end(), arguments.begin(), arguments.end());
    std::vector<char*> argv;
    for (auto& argument : strings) argv.push_back(&argument[0]);
    argv.push_back(nullptr);
    pid_t child = fork(); Require(child >= 0, "helper fork");
    if (child == 0) { execv(argv[0], argv.data()); _exit(127); }
    return child;
}
void CaseStdio(const std::string& directory) {
    pid_t helper = Helper({"stdio", directory});
    Require(WaitOwned(helper) == 0, "stdio helper exit");
    Require(ReadFile(Path(directory, "stdio-output")) == "root:stdout\n" + ReadFile(Path(directory, "stdin")) +
            "\nUTF-8: \xe4\xbd\xa0\xe5\xa5\xbd\n", "FD collision changed stdout/input bytes");
    Require(ReadFile(Path(directory, "stdio-error")) == "root:stderr\n", "FD collision closed stderr");
}
int HostPolicyHelper(const std::string& directory) {
    int before = -1;
    Require(prctl(PR_GET_CHILD_SUBREAPER, &before, 0, 0, 0) == 0 && before == 0,
            "fresh host policy helper must start with subreaper disabled");
    auto launch = StartFixture(directory, "host-policy", "tree");
    auto root = launch->Root(); Ready(root);
    WaitEvent(launch->EventPath(), "grandchild");
    int during = -1;
    Require(prctl(PR_GET_CHILD_SUBREAPER, &during, 0, 0, 0) == 0 && during == 0,
            "production Start changed process-global host subreaper policy");
    PendingFor(*launch);
    launch->Release(); Require(Complete(*launch) == 0, "host policy tree cleanup");
    int after = -1;
    Require(prctl(PR_GET_CHILD_SUBREAPER, &after, 0, 0, 0) == 0 && after == 0,
            "production cleanup changed process-global host subreaper policy");
    NoChildren(); return 0;
}
void CaseHostPolicy(const std::string& directory) {
    pid_t helper = Helper({"host-policy", directory});
    Require(WaitOwned(helper) == 0, "host subreaper-policy helper failed");
}
int ParentHelper(const std::string& directory, int out1, int err1, int out2, int err2) {
    ExecSpec first(directory, "parent-a", "tree"), second(directory, "parent-b", "tree");
    Fd input(open(Path(directory, "stdin").c_str(), O_RDONLY | O_CLOEXEC));
    Require(input.value >= 0, "parent helper stdin");
    jp::StartOptions options; options.cwd = directory.c_str(); options.input = input.value;
    options.output = out1; options.error = err1;
    auto a = jp::Start(options, ExecWorker, &first);
    Require(a.handle > 0 && a.error == 0, "parent helper first Start");
    close(out1); close(err1);
    options.output = out2; options.error = err2;
    auto b = jp::Start(options, ExecWorker, &second);
    Require(b.handle > 0 && b.error == 0, "parent helper overlapping Start");
    close(out2); close(err2); input.Close();
    Put(Path(directory, "parent-helper-ready"));
    // No Poll/Cancel: parent death alone must deliver HUP to BOTH supervisors.
    WaitRelease(Path(directory, "never-release-helper")); return 197;
}
void CaseParentDeath(const std::string& directory) {
    Capture out1, err1, out2, err2;
    std::array<int, 4> endpoints{{out1.writer.value, err1.writer.value, out2.writer.value, err2.writer.value}};
    for (int fd : endpoints) Require(fcntl(fd, F_SETFD, 0) == 0, "pass helper-owned output FD");
    pid_t helper = Helper({"parent", directory, std::to_string(endpoints[0]), std::to_string(endpoints[1]),
                          std::to_string(endpoints[2]), std::to_string(endpoints[3])});
    out1.writer.Close(); err1.writer.Close(); out2.writer.Close(); err2.writer.Close();
    auto a = WaitEvent(Path(directory, "parent-a.events"), "root");
    auto b = WaitEvent(Path(directory, "parent-b.events"), "root");
    Ready(a); Ready(b);
    WaitEvent(Path(directory, "parent-a.events"), "grandchild");
    WaitEvent(Path(directory, "parent-b.events"), "grandchild");
    auto deadline = Deadline();
    while (!Exists(Path(directory, "parent-helper-ready")) && Before(deadline)) Sleep();
    Require(Exists(Path(directory, "parent-helper-ready")), "two-session helper-ready watchdog");
    Require(a.parent != b.parent && a.group != b.group, "parent-death sessions not independent");
    Require(kill(helper, SIGKILL) == 0, "test-owned parent kill");
    Require(WaitOwned(helper) == 128 + SIGKILL, "helper did not die by test kill");
    // Subreaper ownership transfers here. Only TEST-owned adopted supervisors
    // are reaped; the production core must reap their worker trees itself.
    Require(WaitOwned(a.parent) == 0, "first supervisor failed parent-death drainage");
    Require(WaitOwned(b.parent) == 0, "second supervisor failed parent-death drainage");
    out1.Drain(); err1.Drain(); out2.Drain(); err2.Drain();
    Require(out1.eof && err1.eof && out2.eof && err2.eof, "concurrent parent death leaked inherited control/output FD");
    for (const auto& label : {"parent-a.events", "parent-b.events"}) for (const auto& event : Events(Path(directory, label))) {
        Identity identity; Require(!Stat(event.pid, identity), "parent-death tree not fully reaped");
    }
}
void RunCase(const std::string& name, const std::string& directory) {
    Put(Path(directory, "stdin"), std::string("input\0bytes\n", 12));
    if (name == "ready") CaseReady(directory);
    else if (name == "finite") CaseFinite(directory, 0);
    else if (name == "nonzero") CaseFinite(directory, 23);
    else if (name == "signal") CaseSignal(directory);
    else if (name == "immediate") CaseImmediate(directory);
    else if (name == "normal-tree") CaseTree(directory, false);
    else if (name == "cancel-tree") CaseTree(directory, true);
    else if (name == "stopped") CaseStopped(directory);
    else if (name == "escaped") CaseEscaped(directory);
    else if (name == "handles") CaseHandles(directory);
    else if (name == "exhaustion") CaseExhaustion(directory);
    else if (name == "setup") CaseSetup(directory);
    else if (name == "gate") CaseGate(directory);
    else if (name == "stdio") CaseStdio(directory);
    else if (name == "host-policy") CaseHostPolicy(directory);
    else if (name == "parent-death") CaseParentDeath(directory);
    else throw std::runtime_error("unknown case " + name);
    NoChildren();
}
std::string Json(const std::string& text) {
    std::string result;
    for (unsigned char c : text) {
        if (c == '"' || c == '\\') { result += '\\'; result += static_cast<char>(c); }
        else if (c == '\n') result += "\\n";
        else if (c >= 32 && c < 127) result += static_cast<char>(c);
        else result += '?';
    }
    return result;
}
} // namespace

int main(int argc, char** argv) {
    const char* hosted = std::getenv("GITHUB_ACTIONS");
    if (!hosted || std::string(hosted) != "true") {
        std::cerr << "Run this Linux process proof on GitHub Actions only\n"; return 2;
    }
    char self[PATH_MAX];
    ssize_t length = readlink("/proc/self/exe", self, sizeof(self) - 1);
    if (length <= 0 || length >= static_cast<ssize_t>(sizeof(self) - 1)) return 2;
    self[length] = '\0'; executable = self;
    // argv[0], --fixture, mode, events, release, code.
    if (argc == 6 && std::string(argv[1]) == "--fixture") {
        try { return Fixture(argv[2], argv[3], argv[4], std::stoi(argv[5])); }
        catch (...) { return 198; }
    }
    bool helper = argc >= 3 && std::string(argv[1]) == "--helper";
    std::string name = argc >= 3 ? argv[2] : "invalid";
    // The policy helper must remain a genuine ordinary host. Its outer case
    // owner is still a test subreaper if any failed core leaks descendants.
    if (!(helper && name == "host-policy") && prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0) return 2;
    bool ok = false;
    std::string reason;
    try {
        NoChildren();
        if (helper && name == "stdio" && argc == 4) StdioHelper(argv[3]);
        else if (helper && name == "host-policy" && argc == 4) HostPolicyHelper(argv[3]);
        else if (helper && name == "parent" && argc == 8)
            ParentHelper(argv[3], std::stoi(argv[4]), std::stoi(argv[5]), std::stoi(argv[6]), std::stoi(argv[7]));
        else {
            Require(argc == 4 && std::string(argv[1]) == "--case", "usage: --case NAME DIRECTORY");
            RunCase(name, argv[3]);
        }
        ok = true;
    } catch (const std::exception& failure) { reason = failure.what(); }
    bool found = false;
    bool cleaned = false;
    try { cleaned = CleanupTestOwner(found); }
    catch (const std::exception& failure) { reason += "; cleanup: " + std::string(failure.what()); }
    if (found || !cleaned) { ok = false; reason += "; unexpected test-owner cleanup required"; }
    if (!helper) std::cout << "{\"case\":\"" << Json(name) << "\",\"ok\":" << (ok ? "true" : "false")
        << ",\"hostOnly\":true,\"cleanup\":\"" << (cleaned ? "ECHILD" : "FAILED")
        << "\",\"reason\":\"" << Json(reason) << "\"}\n";
    return ok ? 0 : 1;
}
