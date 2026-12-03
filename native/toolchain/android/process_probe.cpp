#include "process.hpp"

#include <iostream>

int main(int argc, char** argv) {
  try {
    if (argc < 4) return 2;
    ::signal(SIGPIPE, SIG_IGN);
    const int timeout = std::stoi(argv[1]);
    std::vector<std::string> arguments;
    for (int i=3; i<argc; ++i) arguments.emplace_back(argv[i]);
    std::string input;
    std::array<char, 8192> buffer {};
    while (std::cin) {
      std::cin.read(buffer.data(), buffer.size());
      input.append(buffer.data(), static_cast<std::size_t>(std::cin.gcount()));
      if (input.size() > 1048576) return 2;
    }
    const auto result = qfli::toolchain::run_child(
      arguments, argv[2], {{"PATH", "/usr/bin:/bin"}}, input,
      std::chrono::steady_clock::now()+std::chrono::milliseconds(timeout),
      [](bool error, std::string_view text) {
        qfli::toolchain::write_all(error ? STDERR_FILENO : STDOUT_FILENO, text);
      });
    // Optional probe-only status channel distinguishes a real signal from a
    // user program choosing the same numerical exit code or a startup failure.
    if (::getenv("QFLI_PROCESS_STATUS") != nullptr) {
      const char* status = result.startup_failed ? "STARTUP_FAILED\n" :
          result.timed_out ? "TIMEOUT\n" :
          result.signalled ? "SIGNAL\n" : "EXIT\n";
      qfli::toolchain::write_all(STDERR_FILENO, status);
    }
    return result.exit_code;
  } catch (...) {
    return 125;
  }
}
