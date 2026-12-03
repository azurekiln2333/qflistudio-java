// Hosted black-box probe for the real serialized JSONL event writer.
// stdin is raw program output; --artifact-id-json uses the production JSON decoder.

#include "events.hpp"

#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>
#include <unistd.h>

namespace {

struct Options {
  std::size_t chunk_size = 0;
  bool stderr_stream = false;
  bool artifact = false;
  bool artifact_overflow = false;
  bool post_terminal = false;
  bool error_terminal = false;
  bool long_error = false;
  bool two_children = false;
  bool event_overflow = false;
  bool close_stdout = false;
  std::string artifact_id = "Main.class";
  std::string artifact_path = "classes/Main.class";
  int exit_code = 0;
};

bool parse_size(const char* text, std::size_t& value) {
  if (text == nullptr || *text == '\0') return false;
  char* end = nullptr;
  errno = 0;
  const unsigned long long parsed = std::strtoull(text, &end, 10);
  if (errno != 0 || end == text || *end != '\0' ||
      parsed > static_cast<unsigned long long>(SIZE_MAX))
    return false;
  value = static_cast<std::size_t>(parsed);
  return true;
}

bool parse_int(const char* text, int& value) {
  std::size_t parsed = 0;
  if (!parse_size(text, parsed) || parsed > 255) return false;
  value = static_cast<int>(parsed);
  return true;
}

bool parse_options(int argc, char** argv, Options& options) {
  for (int index = 1; index < argc; ++index) {
    const std::string_view option(argv[index]);
    if (option == "--chunk" && index + 1 < argc) {
      if (!parse_size(argv[++index], options.chunk_size)) return false;
    } else if (option == "--stream" && index + 1 < argc) {
      const std::string_view stream(argv[++index]);
      if (stream == "stderr") options.stderr_stream = true;
      else if (stream == "stdout") options.stderr_stream = false;
      else return false;
    } else if (option == "--exit" && index + 1 < argc) {
      if (!parse_int(argv[++index], options.exit_code)) return false;
    } else if (option == "--artifact") {
      options.artifact = true;
    } else if (option == "--artifact-id" && index + 1 < argc) {
      options.artifact = true;
      options.artifact_id = argv[++index];
    } else if (option == "--artifact-path" && index + 1 < argc) {
      options.artifact = true;
      options.artifact_path = argv[++index];
    } else if (option == "--artifact-id-json" && index + 1 < argc) {
      try {
        const auto decoded = qfli::toolchain::parse_json(argv[++index]);
        if (decoded.kind != qfli::toolchain::JsonKind::String) return false;
        options.artifact_id = decoded.text;
      } catch (const qfli::toolchain::JsonError&) {
        return false;
      }
      options.artifact = true;
    } else if (option == "--artifact-overflow") {
      options.artifact_overflow = true;
    } else if (option == "--post-terminal") {
      options.post_terminal = true;
    } else if (option == "--error") {
      options.error_terminal = true;
    } else if (option == "--long-error") {
      options.long_error = true;
    } else if (option == "--two-children") {
      options.two_children = true;
    } else if (option == "--event-overflow") {
      options.event_overflow = true;
    } else if (option == "--close-stdout") {
      options.close_stdout = true;
    } else {
      return false;
    }
  }
  return !(options.artifact && options.artifact_overflow);
}

std::string read_raw_stdin() {
  std::string bytes;
  char buffer[8192];
  constexpr std::size_t kProbeInputLimit = 2 * 1024 * 1024;
  for (;;) {
    const std::size_t count = std::fread(buffer, 1, sizeof buffer, stdin);
    if (count == 0) {
      if (std::ferror(stdin)) throw qfli::toolchain::IoError("Cannot read probe input");
      break;
    }
    if (count > kProbeInputLimit - bytes.size())
      throw qfli::toolchain::EventOutputLimit();
    bytes.append(buffer, count);
  }
  return bytes;
}

}  // namespace

int main(int argc, char** argv) {
  Options options;
  if (!parse_options(argc, argv, options)) return 2;

  std::string input;
  try {
    input = read_raw_stdin();
  } catch (const qfli::toolchain::EventOutputLimit&) {
    return 74;
  }

  qfli::toolchain::EventWriter writer("0123456789abcdef0123456789abcdef");
  const qfli::toolchain::Lease lease {
      "com.azurekiln.qfli.java.toolchain", "1", "x86_64",
      "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"};
  if (options.close_stdout) {
    ::close(STDOUT_FILENO);
    try {
      writer.accepted(lease);
    } catch (const qfli::toolchain::IoError&) {
      return 77;
    }
    return 76;
  }
  writer.accepted(lease);

  if (options.event_overflow) {
    try {
      for (std::size_t index = 0; index < 9000; ++index) {
        writer.output(false, "x");
        writer.finish_streams();
      }
    } catch (const qfli::toolchain::OutputLimitError&) {
      writer.finish_streams();
      writer.error("output_limit", "Event budget exceeded", 1);
      return 1;
    }
    return 76;
  }

  const std::size_t chunk_size = options.chunk_size == 0
      ? (input.empty() ? 1 : input.size()) : options.chunk_size;
  if (options.two_children) {
    writer.output(false, "first:");
    writer.output(false, std::string_view("\xE2\x82", 2));
    writer.finish_streams();
    writer.output(false, "second:");
    writer.output(false, std::string_view("\xAC", 1));
    writer.finish_streams();
  } else {
    for (std::size_t offset = 0; offset < input.size();) {
      const std::size_t count = std::min(chunk_size, input.size() - offset);
      writer.output(options.stderr_stream,
                    std::string_view(input).substr(offset, count));
      offset += count;
    }
    writer.finish_streams();
  }

  if (options.artifact_overflow) {
    try {
      writer.artifact("classes/Main.class", qfli::toolchain::kEventArtifactBytesLimit + 1,
                      "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                      "Main.class");
    } catch (const qfli::toolchain::OutputLimitError&) {
      writer.error("output_limit", "Java artifact budget exceeded", 75);
      return 75;
    }
    return 76;
  }
  if (options.artifact) {
    try {
      writer.artifact(options.artifact_path, 7,
                      "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                      options.artifact_id);
    } catch (const std::invalid_argument& error) {
      // Test-only exit markers identify which production validator rejected it.
      const std::string_view message(error.what());
      if (message == "Invalid artifact id") return 78;
      if (message == "Invalid artifact path") return 79;
      return 80;
    }
  }
  if (options.error_terminal || options.long_error) {
    constexpr int error_exit = 17;
    std::string diagnostic = "controlled compile failure";
    if (options.long_error) {
      diagnostic.clear();
      for (std::size_t index = 0; index < 10000; ++index) diagnostic += "α";
    }
    writer.error("compile_failed", diagnostic, error_exit);
    return error_exit;
  }
  writer.done(options.exit_code);

  if (options.post_terminal) {
    try {
      writer.output(false, "late");
    } catch (const qfli::toolchain::EventStateError&) {
      return writer.terminal_emitted() ? 73 : 74;
    }
    return 76;
  }
  return options.exit_code;
}
