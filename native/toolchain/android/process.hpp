#pragma once

#include "io.hpp"

#include <algorithm>
#include <chrono>
#include <csignal>
#include <functional>
#include <map>
#include <poll.h>
#include <sys/prctl.h>
#include <sys/wait.h>

namespace qfli::toolchain {

using Deadline = std::chrono::steady_clock::time_point;
using OutputSink = std::function<void(bool, std::string_view)>;

struct ProcessResult {
  int exit_code;
  bool timed_out;
  bool signalled = false;
};

inline void nonblocking(int fd) {
  const int flags = ::fcntl(fd, F_GETFL);
  if (flags < 0 || ::fcntl(fd, F_SETFL, flags | O_NONBLOCK) < 0)
    throw IoError("Cannot configure process pipe");
}

struct Pipe {
  Fd read;
  Fd write;
  Pipe() {
    int ends[2];
    if (::pipe2(ends, O_CLOEXEC) != 0) throw IoError("Cannot create process pipe");
    read = Fd(ends[0]);
    write = Fd(ends[1]);
  }
};

// Drivers remain in Next's supervised process group. Do not call setsid or
// setpgid here: only the outer supervisor can acknowledge descendant cleanup.
inline ProcessResult run_child(const std::vector<std::string>& arguments,
                               const std::string& cwd,
                               const std::map<std::string, std::string>& environment,
                               std::string_view input, Deadline deadline,
                               const OutputSink& sink) {
  if (arguments.empty()) throw IoError("Missing child executable");
  std::vector<char*> argv;
  for (const auto& value : arguments) argv.push_back(const_cast<char*>(value.c_str()));
  argv.push_back(nullptr);
  std::vector<std::string> env_strings;
  for (const auto& [key, value] : environment) env_strings.push_back(key + "=" + value);
  std::vector<char*> envp;
  for (auto& value : env_strings) envp.push_back(value.data());
  envp.push_back(nullptr);
  Pipe in, out, err;
  const pid_t parent_pid = ::getpid();
  const pid_t pid = ::fork();
  if (pid < 0) throw IoError("Cannot start child");
  if (pid == 0) {
    if (::prctl(PR_SET_PDEATHSIG, SIGKILL) != 0 || ::getppid() != parent_pid)
      _exit(126);
    ::signal(SIGPIPE, SIG_DFL);
    if (::dup2(in.read.get(), STDIN_FILENO) < 0 ||
        ::dup2(out.write.get(), STDOUT_FILENO) < 0 ||
        ::dup2(err.write.get(), STDERR_FILENO) < 0 || ::chdir(cwd.c_str()) != 0)
      _exit(126);
    ::execve(argv.front(), argv.data(), envp.data());
    constexpr char message[] = "Cannot execute Java runtime\n";
    const auto ignored = ::write(STDERR_FILENO, message, sizeof(message) - 1);
    (void)ignored;
    _exit(126);
  }
  in.read = Fd();
  out.write = Fd();
  err.write = Fd();
  int status = 0;
  bool reaped = false, timed_out = false;
  try {
    nonblocking(in.write.get());
    nonblocking(out.read.get());
    nonblocking(err.read.get());
    std::size_t sent = 0;
    std::array<char, 4096> buffer {};
    while (!reaped || out.read.get() >= 0 || err.read.get() >= 0) {
      if (!reaped) {
        const auto result = ::waitpid(pid, &status, WNOHANG);
        if (result == pid) reaped = true;
        else if (result < 0 && errno != EINTR) throw IoError("Cannot reap child");
      }
      if (std::chrono::steady_clock::now() >= deadline) {
        timed_out = true;
        if (!reaped) ::kill(pid, SIGKILL);
        // A descendant can retain pipe ends. The supervisor still owns its
        // group and leases; driver timeout is not a confirmed-stop receipt.
        in.write = Fd(); out.read = Fd(); err.read = Fd();
        break;
      }
      if (sent == input.size() || reaped) in.write = Fd();
      std::array<pollfd, 3> fds {{
        {in.write.get(), POLLOUT, 0},
        {out.read.get(), POLLIN, 0},
        {err.read.get(), POLLIN, 0}
      }};
      const int result = ::poll(fds.data(), fds.size(), 25);
      if (result < 0 && errno == EINTR) continue;
      if (result < 0) throw IoError("Cannot poll child streams");
      if (in.write.get() >= 0 && fds[0].revents != 0) {
        const auto written = ::write(in.write.get(), input.data()+sent,
                                     std::min<std::size_t>(4096, input.size()-sent));
        if (written > 0) sent += static_cast<std::size_t>(written);
        else if (written < 0 && errno == EPIPE) in.write = Fd();
        else if (written < 0 && errno != EAGAIN && errno != EINTR)
          throw IoError("Cannot write child stdin");
      }
      for (int index = 1; index <= 2; ++index) {
        Fd& stream = index == 1 ? out.read : err.read;
        if (stream.get() < 0 || fds[index].revents == 0) continue;
        const auto count = ::read(stream.get(), buffer.data(), buffer.size());
        if (count > 0) sink(index == 2, {buffer.data(), static_cast<std::size_t>(count)});
        else if (count == 0) stream = Fd();
        else if (errno != EAGAIN && errno != EINTR) throw IoError("Cannot read child stream");
      }
    }
    if (!reaped) {
      pid_t result;
      do { result = ::waitpid(pid, &status, 0); } while (result < 0 && errno == EINTR);
      if (result != pid) throw IoError("Cannot finish child wait");
      reaped = true;
    }
  } catch (...) {
    if (!reaped) {
      ::kill(pid, SIGKILL);
      while (::waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
    }
    throw;
  }
  if (timed_out) return {124, true};
  if (WIFEXITED(status)) return {WEXITSTATUS(status), false};
  if (WIFSIGNALED(status)) return {std::min(255, 128+WTERMSIG(status)), false, true};
  throw IoError("Unknown child result");
}

}  // namespace qfli::toolchain
