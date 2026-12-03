#pragma once

#include "json.hpp"

#include <cstdint>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace qfli::toolchain {

// ---------------------------------------------------------------------------
// Exception taxonomy, frozen by Next design section 6.3.
//
// RequestRejected  = pre-accept rejection. No stdout, no JSONL, one fixed
//                    diagnostic on raw stderr, exit 2, no side effect.
// RequestSemanticError = post-accept correlated error. Emitted as structured
//                    `error` after `accepted`, with a known code token.
//
// JsonError is intentionally distinct: parse_json throws it, and
// parse_trusted_request converts it to RequestRejected so a caller can catch
// exactly one type for "untrusted request".
// ---------------------------------------------------------------------------

inline constexpr std::string_view kRequestRejectedDiagnostic =
    "qfli-toolchain: request rejected\n";

class RequestRejected : public std::runtime_error {
 public:
  RequestRejected() : std::runtime_error("Request rejected") {}
  // Fixed, caller-independent bytes. Never contains request content.
  std::string_view diagnostic() const noexcept { return kRequestRejectedDiagnostic; }
};

class RequestSemanticError : public std::runtime_error {
 public:
  RequestSemanticError(const char* message, std::string_view code)
      : std::runtime_error(message), code_(code) {}
  // Known tokens only, e.g. bad_request, unsupported_action,
  // unsupported_language, payload_too_large.
  std::string_view code() const noexcept { return code_; }
 private:
  std::string_view code_;
};

// ---------------------------------------------------------------------------
// Path grammar: Next design section 6.1 `entry`, reused for snapshot members.
// ---------------------------------------------------------------------------

inline constexpr std::size_t kEntryBytesLimit = 240;
inline constexpr std::size_t kEntryComponentsLimit = 64;
inline constexpr std::size_t kAbsolutePathBytesLimit = 4096;
inline constexpr std::size_t kPathComponentsLimit = 256;

namespace detail {

inline bool has_forbidden_path_byte(std::string_view component) {
  for (const unsigned char value : component)
    if (value < 0x20 || value == 0x7F || value == '\\' || value == ':')
      return true;
  return false;
}

// Rejects absolute forms, drive prefixes and Windows separators before any
// segment analysis, so `/sdcard` and `C:foo` differ from a relative entry.
inline bool reject_prefix(std::string_view path, bool absolute) {
  if (path.empty()) return true;
  if (path.front() == '/') return !absolute;
  if (absolute) return true;
  if (path.size() >= 2 && path[1] == ':') return true;
  return false;
}

inline bool split_components(std::string_view path, bool absolute,
                             std::vector<std::string_view>& parts,
                             std::size_t max_components) {
  if (reject_prefix(path, absolute)) return false;
  if (absolute) path.remove_prefix(1);
  while (!path.empty()) {
    const auto slash = path.find('/');
    const auto part = path.substr(0, slash);
    if (part.empty() || part == "." || part == "..") return false;
    if (has_forbidden_path_byte(part)) return false;
    parts.push_back(part);
    if (parts.size() > max_components) return false;
    if (slash == std::string_view::npos) break;
    path.remove_prefix(slash + 1);
    if (path.empty()) return false;
  }
  return !parts.empty();
}

}  // namespace detail

// Canonical relative path: no leading '/', no drive prefix, no ':' or '\',
// no U+0000..U+001F/U+007F, no empty/'.'/'..' segment, no trailing separator.
inline bool is_canonical_relative_path(
    std::string_view path,
    std::size_t max_bytes = kEntryBytesLimit,
    std::size_t max_components = kEntryComponentsLimit) {
  if (path.size() > max_bytes) return false;
  if (!is_valid_utf8(path)) return false;
  std::vector<std::string_view> parts;
  return detail::split_components(path, false, parts, max_components);
}

// Canonical absolute path rooted at '/'. The same character and segment rules
// apply; callers still bound ownership and mode through their own descriptors.
inline bool is_canonical_absolute_path(
    std::string_view path,
    std::size_t max_bytes = kAbsolutePathBytesLimit,
    std::size_t max_components = kPathComponentsLimit) {
  if (path.size() > max_bytes) return false;
  if (!is_valid_utf8(path)) return false;
  std::vector<std::string_view> parts;
  return detail::split_components(path, true, parts, max_components);
}

// ---------------------------------------------------------------------------
// Trusted correlation envelope.
// ---------------------------------------------------------------------------

struct Lease {
  std::string package_name;
  std::string long_version_code;
  std::string abi;
  std::string manifest_sha256;
};

struct TrustedRequest {
  std::string session_id;
  Lease lease;
  JsonValue document;
};

// Accepts only arm64-v8a and x86_64, the two revision-1 extension ABIs.
inline constexpr bool is_supported_abi(std::string_view abi) noexcept {
  return abi == "arm64-v8a" || abi == "x86_64";
}

// ---------------------------------------------------------------------------
// Compiled driver ABI. Amendment 3 requires the leased ABI to equal the ABI
// this translation unit was built for, so a universal APK rejects a request
// that names the other ABI. The value comes from the compiler architecture and
// nothing else: no environment variable, request key, argv switch or file.
// ---------------------------------------------------------------------------
inline constexpr std::string_view kCompiledAbi =
#if defined(__aarch64__) || defined(__arm64__)
    "arm64-v8a";
#elif defined(__x86_64__) || defined(__amd64__)
    "x86_64";
#else
    "unsupported";
#endif

// True only when the compiled ABI is one member of the revision-1 ABI set.
inline constexpr bool kCompiledAbiSupported = is_supported_abi(kCompiledAbi);

// ^[1-9][0-9]{0,18}$ with value at most 9223372036854775807. Zero, a leading
// zero, sign, whitespace, fraction, exponent and overflow all fail.
inline bool is_canonical_long_version_code(std::string_view value) {
  if (value.empty() || value.size() > 19) return false;
  if (value.front() < '1' || value.front() > '9') return false;
  for (const char digit : value)
    if (digit < '0' || digit > '9') return false;
  std::uint64_t number = 0;
  for (const char digit : value)
    number = number * 10 + static_cast<std::uint64_t>(digit - '0');
  return number <= 9223372036854775807ULL;
}

inline bool is_canonical_session_id(std::string_view value) {
  if (value.size() != 32) return false;
  for (const char digit : value)
    if (!((digit >= '0' && digit <= '9') || (digit >= 'a' && digit <= 'f')))
      return false;
  return true;
}

inline bool is_lower_hex64(std::string_view value) {
  if (value.size() != 64) return false;
  for (const char digit : value)
    if (!((digit >= '0' && digit <= '9') || (digit >= 'a' && digit <= 'f')))
      return false;
  return true;
}

// Amendment 5: full decoded ASCII package grammar, 3..223 bytes total.
// At least two dot-separated segments: ASCII letter, then letters/digits/_.
// No per-segment cap or catalog membership check; preserve the exact value.
inline bool is_valid_package_name(std::string_view value) {
  if (value.size() < 3 || value.size() > 223) return false;
  std::size_t segments = 0;
  std::size_t index = 0;
  while (index <= value.size()) {
    const auto dot = value.find('.', index);
    const auto segment = value.substr(
        index, dot == std::string_view::npos ? std::string_view::npos : dot - index);
    if (segment.empty()) return false;
    const auto first = static_cast<unsigned char>(segment.front());
    if (!((first >= 'A' && first <= 'Z') || (first >= 'a' && first <= 'z')))
      return false;
    for (const unsigned char byte : segment)
      if (!((byte >= 'A' && byte <= 'Z') || (byte >= 'a' && byte <= 'z') ||
            (byte >= '0' && byte <= '9') || byte == '_'))
        return false;
    ++segments;
    if (dot == std::string_view::npos) break;
    index = dot + 1;
  }
  return segments >= 2;
}

// Validates the closed top-level envelope and closed lease, then returns the
// decoded document for semantic validation. Throws RequestRejected only.
//
// Which keys exist is fixed by Next design section 6.1. Unknown keys here are
// envelope faults, not semantic faults: `options` is the sole optional key and
// its own closed schema is the action's semantic validator.
//
// Order matters and follows section 6.3: syntax and duplicate keys are rejected
// by parse_json, then the key set, then protocol/sessionId types, then the closed
// lease. Amendment 3 adds the compiled-ABI equality check here, before
// correlation, because a lease naming another supported ABI is an invalid lease
// rather than a semantic field error.
//
// `compiled_abi` is the ABI this driver binary was built for. Hosts and probes
// pass it explicitly so a universal APK's other-ABI lease is rejected while the
// running binary keeps its own value; nothing is read from the wire or the
// environment.
inline TrustedRequest parse_trusted_request(std::string_view bytes,
                                           std::string_view compiled_abi) {
  // A host declaring a non-revision-1 ABI can match no valid lease.
  if (!is_supported_abi(compiled_abi)) throw RequestRejected();
  TrustedRequest result;
  try {
    result.document = parse_json(bytes, JsonLimits {});
  } catch (const JsonError&) {
    throw RequestRejected();
  }
  const JsonValue& document = result.document;
  if (document.kind != JsonKind::Object) throw RequestRejected();
  for (const auto& member : document.members) {
    if (member.key == "protocol" || member.key == "sessionId" ||
        member.key == "action" || member.key == "language" ||
        member.key == "projectRoot" || member.key == "entry" ||
        member.key == "outputDir" || member.key == "assetsRoot" ||
        member.key == "timeoutMs" || member.key == "stdinPresent" ||
        member.key == "argv" || member.key == "lease" ||
        member.key == "options")
      continue;
    throw RequestRejected();
  }
  const JsonValue* protocol = document.find("protocol");
  const JsonValue* session_id = document.find("sessionId");
  const JsonValue* lease = document.find("lease");
  if (protocol == nullptr || session_id == nullptr || lease == nullptr)
    throw RequestRejected();
  if (protocol->kind != JsonKind::String ||
      std::string_view(protocol->text) != "qfli-toolchain/1")
    throw RequestRejected();
  if (session_id->kind != JsonKind::String || !is_canonical_session_id(session_id->text))
    throw RequestRejected();
  result.session_id = session_id->text;
  if (lease->kind != JsonKind::Object) throw RequestRejected();
  for (const auto& member : lease->members) {
    if (member.key == "packageName" || member.key == "longVersionCode" ||
        member.key == "abi" || member.key == "manifestSha256")
      continue;
    throw RequestRejected();
  }
  const JsonValue* package_name = lease->find("packageName");
  const JsonValue* long_version_code = lease->find("longVersionCode");
  const JsonValue* abi = lease->find("abi");
  const JsonValue* manifest_sha256 = lease->find("manifestSha256");
  if (package_name == nullptr || long_version_code == nullptr || abi == nullptr ||
      manifest_sha256 == nullptr)
    throw RequestRejected();
  if (package_name->kind != JsonKind::String ||
      !is_valid_package_name(package_name->text))
    throw RequestRejected();
  if (long_version_code->kind != JsonKind::String ||
      !is_canonical_long_version_code(long_version_code->text))
    throw RequestRejected();
  if (abi->kind != JsonKind::String || !is_supported_abi(abi->text))
    throw RequestRejected();
  // Amendment 3: the lease ABI must equal this driver's compiled ABI. A
  // universal APK contains both ABIs, and only the running one is valid here.
  if (std::string_view(abi->text) != compiled_abi) throw RequestRejected();
  if (manifest_sha256->kind != JsonKind::String ||
      !is_lower_hex64(manifest_sha256->text))
    throw RequestRejected();
  result.lease.package_name = package_name->text;
  result.lease.long_version_code = long_version_code->text;
  result.lease.abi = abi->text;
  result.lease.manifest_sha256 = manifest_sha256->text;
  return result;
}

// Production entry point: the compiled ABI of this translation unit.
inline TrustedRequest parse_trusted_request(std::string_view bytes) {
  return parse_trusted_request(bytes, kCompiledAbi);
}

// ---------------------------------------------------------------------------
// Host-declared policy: the effective caps this driver instance enforces.
// The portable Java defaults match Next design sections 4.2 and 6.1.
// ---------------------------------------------------------------------------

struct RequestPolicy {
  std::vector<std::string> actions;
  std::vector<std::string> languages;
  std::int64_t min_timeout_ms = 1000;
  std::int64_t max_timeout_ms = 120000;
  std::size_t max_argv_count = 64;
  std::size_t max_argv_bytes = 16384;
  std::size_t max_argv_item_bytes = 4096;
  std::size_t max_entry_bytes = kEntryBytesLimit;
  std::size_t max_entry_components = kEntryComponentsLimit;
  std::size_t max_stdin_bytes = 1048576;
  // Submitted action-specific option keys; empty means `options` must be an
  // empty object when present. Unknown keys are semantic errors.
  std::vector<std::string> allowed_option_keys;
};

struct RequestFields {
  std::string action;
  std::string language;
  std::string project_root;
  std::string entry;
  std::string output_dir;
  std::string assets_root;
  std::int64_t timeout_ms = 0;
  bool stdin_present = false;
  std::vector<std::string> argv;
  const JsonValue* options = nullptr;  // nullptr when the key is absent

  bool is_compile() const noexcept { return action == "compile"; }
  bool is_run() const noexcept { return action == "run"; }
};

inline RequestPolicy default_request_policy() {
  RequestPolicy policy;
  policy.actions = {"compile", "run"};
  policy.languages = {"java"};
  return policy;
}

namespace detail {

inline bool contains(const std::vector<std::string>& values, std::string_view key) {
  for (const auto& value : values)
    if (std::string_view(value) == key) return true;
  return false;
}

inline std::string require_string(const JsonValue& document, std::string_view key) {
  const JsonValue* value = document.find(key);
  if (value == nullptr || value->kind != JsonKind::String)
    throw RequestSemanticError("Missing string field", "bad_request");
  return value->text;
}

}  // namespace detail

// Post-accept semantic validation. Every failure is a correlated bad_request or
// unsupported_* error, never a pre-accept rejection. No filesystem access here:
// ownership, mode, no-follow and confinement are checked by the IO layer.
inline RequestFields read_request_fields(const TrustedRequest& request,
                                         const RequestPolicy& policy) {
  const JsonValue& document = request.document;
  RequestFields fields;
  fields.action = detail::require_string(document, "action");
  if (!detail::contains(policy.actions, fields.action)) {
    if (fields.action == "analyze" || fields.action == "validate" ||
        fields.action == "format" || fields.action == "query" ||
        fields.action == "preview")
      throw RequestSemanticError("Action is not implemented", "unsupported_action");
    throw RequestSemanticError("Unknown action", "bad_request");
  }
  fields.language = detail::require_string(document, "language");
  if (!detail::contains(policy.languages, fields.language))
    throw RequestSemanticError("Language is not implemented", "unsupported_language");
  fields.project_root = detail::require_string(document, "projectRoot");
  if (fields.project_root.find('\0') != std::string::npos)
    throw RequestSemanticError("Invalid project root", "bad_request");
  if (!is_canonical_absolute_path(fields.project_root, kAbsolutePathBytesLimit,
                                  kPathComponentsLimit))
    throw RequestSemanticError("Invalid project root", "bad_request");
  fields.entry = detail::require_string(document, "entry");
  // An escaped U+0000 survives syntax parsing by design. It is a semantic path
  // fault, so it is a correlated bad_request after accepted, not a size fault.
  if (fields.entry.find('\0') != std::string::npos)
    throw RequestSemanticError("Invalid entry path", "bad_request");
  if (!is_canonical_relative_path(fields.entry, policy.max_entry_bytes,
                                  policy.max_entry_components))
    throw RequestSemanticError("Invalid entry path", "bad_request");
  fields.output_dir = detail::require_string(document, "outputDir");
  if (!is_canonical_absolute_path(fields.output_dir, kAbsolutePathBytesLimit,
                                  kPathComponentsLimit))
    throw RequestSemanticError("Invalid output directory", "bad_request");
  fields.assets_root = detail::require_string(document, "assetsRoot");
  if (!is_canonical_absolute_path(fields.assets_root, kAbsolutePathBytesLimit,
                                  kPathComponentsLimit))
    throw RequestSemanticError("Invalid assets root", "bad_request");

  const JsonValue* timeout = document.find("timeoutMs");
  if (timeout == nullptr || timeout->kind != JsonKind::Number)
    throw RequestSemanticError("Missing timeout", "bad_request");
  if (!is_integer_lexeme(timeout->text))
    throw RequestSemanticError("Timeout must be an integer", "bad_request");
  const bool negative = timeout->text.front() == '-';
  const std::string_view digits = negative ? timeout->text_view().substr(1)
                                           : timeout->text_view();
  // The accepted range is at most 120000, so more than nine digits cannot fit
  // any policy; reject before accumulating into a signed accumulator.
  if (digits.size() > 9)
    throw RequestSemanticError("Timeout out of range", "bad_request");
  std::int64_t timeout_ms = 0;
  for (const char digit : digits)
    timeout_ms = timeout_ms * 10 + static_cast<std::int64_t>(digit - '0');
  if (negative) timeout_ms = -timeout_ms;
  if (timeout_ms < policy.min_timeout_ms || timeout_ms > policy.max_timeout_ms)
    throw RequestSemanticError("Timeout out of range", "bad_request");
  fields.timeout_ms = timeout_ms;

  const JsonValue* stdin_present = document.find("stdinPresent");
  if (stdin_present == nullptr || stdin_present->kind != JsonKind::Bool)
    throw RequestSemanticError("stdinPresent must be a boolean", "bad_request");
  fields.stdin_present = stdin_present->boolean;

  const JsonValue* argv = document.find("argv");
  if (argv == nullptr || argv->kind != JsonKind::Array)
    throw RequestSemanticError("argv must be an array", "bad_request");
  if (argv->items.size() > policy.max_argv_count)
    throw RequestSemanticError("argv has too many items", "payload_too_large");
  std::size_t argv_bytes = 0;
  for (const auto& item : argv->items) {
    if (item.kind != JsonKind::String)
      throw RequestSemanticError("argv item must be a string", "bad_request");
    // Escaped U+0000 is a semantic argument fault, not a budget fault. Check it
    // before the size checks so the reported code stays bad_request.
    if (item.text.find('\0') != std::string::npos)
      throw RequestSemanticError("argv item contains NUL", "bad_request");
    if (item.text.size() > policy.max_argv_item_bytes)
      throw RequestSemanticError("argv item is invalid", "payload_too_large");
    argv_bytes += item.text.size();
    if (argv_bytes > policy.max_argv_bytes)
      throw RequestSemanticError("argv is too large", "payload_too_large");
    fields.argv.push_back(item.text);
  }

  const JsonValue* options = document.find("options");
  if (options != nullptr) {
    if (options->kind != JsonKind::Object)
      throw RequestSemanticError("options must be an object", "bad_request");
    for (const auto& member : options->members)
      if (!detail::contains(policy.allowed_option_keys, member.key))
        throw RequestSemanticError("Unknown option", "bad_request");
    fields.options = options;
  }
  return fields;
}

}  // namespace qfli::toolchain
