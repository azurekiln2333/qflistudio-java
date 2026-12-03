// Hosted-only probe for the real qfli::toolchain request parser.
//
// This file implements no JSON, path or lease grammar. Every verdict comes from
// json.hpp and request.hpp, so a fixture failure means the driver parser failed
// and never that a second private implementation disagreed.
//
// The probe reproduces the observable contract of Next design section 6.3
// exactly, so hosted tests can assert the driver-visible behaviour rather than a
// private test format:
//
//   pre-accept rejection  no stdout, the fixed diagnostic on stderr, exit 2
//   post-accept semantic  ACCEPT line, then the correlated error code, exit 1
//   accepted              ACCEPT, then the request fields, exit 0
//
// Exit 2 is the code the contract fixes, and it fixes it only for the pre-accept
// rejection. A correlated `error` terminal must carry a nonzero exitCode in
// 1..255, so the semantic path exits 1. Three distinct statuses let a test tell
// the boundaries apart instead of trusting stdout alone.
// It never opens a request file, never spawns a child and never writes JSONL, so
// the test boundary stays a pure parser unit.

#include "request.hpp"

#include <cstdio>
#include <string>
#include <string_view>

namespace {

std::string read_stdin() {
  std::string bytes;
  char buffer[8192];
  std::size_t total = 0;
  for (;;) {
    const std::size_t count = std::fread(buffer, 1, sizeof buffer, stdin);
    if (count == 0) break;
    total += count;
    // Only guards the probe's own memory. The parser must be the component that
    // rejects an oversize document, so the ceiling sits far above the limit.
    if (total > 4 * qfli::toolchain::kRequestBytesLimit) break;
    bytes.append(buffer, count);
  }
  return bytes;
}

// The ABI is the only value a test may vary. It stands in for a driver binary
// compiled for another architecture; everything else comes from the real headers.
std::string_view select_abi(int argc, char** argv) {
  if (argc >= 3 && std::string_view(argv[1]) == "--compiled-abi")
    return std::string_view(argv[2]);
  return qfli::toolchain::kCompiledAbi;
}

void write_stdout(std::string_view text) {
  const std::size_t written = std::fwrite(text.data(), 1, text.size(), stdout);
  (void)written;
}

void write_stderr(std::string_view text) {
  const std::size_t written = std::fwrite(text.data(), 1, text.size(), stderr);
  (void)written;
}

}  // namespace

int main(int argc, char** argv) {
  const std::string_view compiled_abi = select_abi(argc, argv);
  const std::string input = read_stdin();

  try {
    const auto trusted =
        qfli::toolchain::parse_trusted_request(input, compiled_abi);
    const auto policy = qfli::toolchain::default_request_policy();
    const auto fields = qfli::toolchain::read_request_fields(trusted, policy);
    // `accepted` is written first because correlation already succeeded; the
    // field line stands in for the event payload the driver would serialize.
    std::string accepted = "ACCEPT " + trusted.session_id + ' ' +
                           trusted.lease.long_version_code + ' ' +
                           trusted.lease.abi + '\n';
    accepted += "FIELDS " + fields.action + ' ' +
                std::to_string(fields.timeout_ms) + ' ' +
                (fields.stdin_present ? "true" : "false") + ' ' +
                std::to_string(fields.argv.size()) + '\n';
    write_stdout(accepted);
    return 0;
  } catch (const qfli::toolchain::RequestSemanticError& error) {
    // Post-accept: the driver had already emitted `accepted`, so the failure is
    // one correlated error event with a known code token.
    std::string report = "ACCEPT\nSEMANTIC ";
    report += error.code();
    report += '\n';
    write_stdout(report);
    return 1;
  } catch (const qfli::toolchain::RequestRejected& rejected) {
    // Pre-accept: no stdout at all, one fixed caller-independent diagnostic.
    write_stderr(rejected.diagnostic());
    return 2;
  }
}
