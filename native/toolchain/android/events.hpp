#pragma once

#include "io.hpp"
#include "json.hpp"
#include "request.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <unistd.h>

namespace qfli::toolchain {

inline constexpr std::size_t kEventLineBytesLimit = 65536;
inline constexpr std::size_t kEventTransportBytesLimit = 1048576;
inline constexpr std::size_t kEventCountLimit = 8192;
inline constexpr std::size_t kEventRetainedTextLimit = 131072;
inline constexpr std::size_t kEventTextChunkBytes = 4096;
inline constexpr std::size_t kEventErrorTextBytesLimit = 8192;
inline constexpr std::size_t kEventTerminalReserveBytes = kEventLineBytesLimit;
inline constexpr std::size_t kEventArtifactCountLimit = 64;
inline constexpr std::uint64_t kEventArtifactBytesLimit = 33554432;

class EventWriterError : public std::runtime_error {
 public:
  explicit EventWriterError(const char* message) : std::runtime_error(message) {}
};

class OutputLimitError : public EventWriterError {
 public:
  OutputLimitError() : EventWriterError("Toolchain event output limit exceeded") {}
};
using EventOutputLimit = OutputLimitError;

class EventStateError : public EventWriterError {
 public:
  explicit EventStateError(const char* message) : EventWriterError(message) {}
};

// One serialized stdout JSONL writer. Program bytes are independently decoded
// per stream with incremental UTF-8 replacement. All state, sequence numbers
// and writes are protected by one mutex so concurrent stream callbacks share a
// single ordered frame writer.
class EventWriter {
 public:
  explicit EventWriter(std::string session_id)
      : session_id_(std::move(session_id)) {
    if (!is_canonical_session_id(session_id_))
      throw std::invalid_argument("Invalid toolchain session id");
  }

  EventWriter(const EventWriter&) = delete;
  EventWriter& operator=(const EventWriter&) = delete;
  EventWriter(EventWriter&&) = delete;
  EventWriter& operator=(EventWriter&&) = delete;

  void accepted(const Lease& lease) {
    std::lock_guard<std::mutex> guard(mutex_);
    require_live();
    if (accepted_) throw EventStateError("accepted already emitted");
    std::string extra = ",\"lease\":{";
    append_member(extra, "packageName", lease.package_name, false);
    append_member(extra, "longVersionCode", lease.long_version_code, true);
    append_member(extra, "abi", lease.abi, true);
    append_member(extra, "manifestSha256", lease.manifest_sha256, true);
    extra += "}";
    write_event_locked("accepted", extra, false);
    accepted_ = true;
  }

  // stderr_stream selects the event name only. Raw bytes are never written to
  // process stderr or directly to stdout.
  void output(bool stderr_stream, std::string_view raw_bytes) {
    std::lock_guard<std::mutex> guard(mutex_);
    require_accepted_live();
    if (budget_exceeded_) throw OutputLimitError();
    if (streams_finished_) {
      if (artifacts_started_) throw EventStateError("Output after artifact");
      streams_finished_ = false;  // Begin a fresh child's stream boundary.
    }
    Decoder& decoder = stderr_stream ? stderr_decoder_ : stdout_decoder_;
    std::string& chunk = stderr_stream ? stderr_chunk_ : stdout_chunk_;
    decode_locked(decoder, chunk, stderr_stream ? "stderr" : "stdout", raw_bytes, false);
  }

  // Finalize pending UTF-8 prefixes independently for both streams. A truncated
  // prefix produces one U+FFFD, matching an incremental decoder finalized at EOF.
  void finish_streams() {
    std::lock_guard<std::mutex> guard(mutex_);
    require_accepted_live();
    if (budget_exceeded_) {
      // A preceding event hit the writer's hard transport/event budget. Discard
      // pending decoder fragments and use the reserved room for output_limit.
      stdout_decoder_ = Decoder {};
      stderr_decoder_ = Decoder {};
      stdout_chunk_.clear();
      stderr_chunk_.clear();
      output_truncated_ = true;
      streams_finished_ = true;
      return;
    }
    if (streams_finished_) {
      // A completed child boundary is already clean. Repeated boundaries with
      // no intervening bytes are harmless and keep per-child orchestration
      // simple.
      return;
    }
    if (artifacts_started_) throw EventStateError("Streams finished after artifact");
    decode_locked(stdout_decoder_, stdout_chunk_, "stdout", {}, true);
    decode_locked(stderr_decoder_, stderr_chunk_, "stderr", {}, true);
    append_text_locked("stdout", stdout_chunk_);
    stdout_chunk_.clear();
    append_text_locked("stderr", stderr_chunk_);
    stderr_chunk_.clear();
    streams_finished_ = true;
  }

  // Java compile artifacts are typed class files runnable by the Java VM.
  void artifact(std::string_view relative_path, std::uint64_t size,
                std::string_view sha256, std::string_view id) {
    std::lock_guard<std::mutex> guard(mutex_);
    require_streams_finished();
    if (!is_canonical_relative_path(relative_path, kEntryBytesLimit,
                                    kEntryComponentsLimit))
      throw std::invalid_argument("Invalid artifact path");
    if (!valid_token(id)) throw std::invalid_argument("Invalid artifact id");
    if (!is_lower_hex64(sha256)) throw std::invalid_argument("Invalid artifact digest");
    if (budget_exceeded_) throw OutputLimitError();
    if (artifact_count_ >= kEventArtifactCountLimit ||
        size > kEventArtifactBytesLimit - artifact_bytes_) {
      budget_exceeded_ = true;
      throw OutputLimitError();
    }

    std::string artifact_json = "{\"id\":" + quote_json_string(id) +
        ",\"path\":" + quote_json_string(relative_path) +
        ",\"type\":\"java-class\",\"size\":" + std::to_string(size) +
        ",\"sha256\":" + quote_json_string(sha256) +
        ",\"abi\":\"none\",\"runMode\":\"vm\"}";
    write_event_locked("artifact", ",\"artifact\":" + artifact_json, false);
    artifacts_started_ = true;
    ++artifact_count_;
    artifact_bytes_ += size;
  }

  void done(int exit_code) {
    std::lock_guard<std::mutex> guard(mutex_);
    require_streams_finished();
    if (budget_exceeded_) throw OutputLimitError();
    if (exit_code < 0 || exit_code > 255)
      throw std::invalid_argument("Invalid terminal exit code");
    const std::string extra = ",\"exitCode\":" + std::to_string(exit_code) +
        ",\"outputTruncated\":" + (output_truncated_ ? "true" : "false");
    write_terminal_locked("done", extra);
  }

  // Terminal diagnostic text shares the decoded retention budget. A smaller
  // 8192-byte prefix also guarantees worst-case JSON escaping fits inside the
  // reserved 64 KiB terminal frame. Clipping always ends on a scalar boundary.
  void error(std::string_view code, std::string_view text, int exit_code) {
    std::lock_guard<std::mutex> guard(mutex_);
    require_streams_finished();
    if (!known_error_code(code)) throw std::invalid_argument("Unknown toolchain error code");
    if (exit_code < 1 || exit_code > 255)
      throw std::invalid_argument("Invalid error exit code");
    if (!is_valid_utf8(text))
      throw std::invalid_argument("Invalid toolchain error text");
    const std::size_t remaining = kEventRetainedTextLimit - retained_text_bytes_;
    const std::size_t error_budget = std::min(kEventErrorTextBytesLimit, remaining);
    const std::size_t clipped_size = utf8_prefix_bytes(text, error_budget);
    if (clipped_size < text.size()) output_truncated_ = true;
    const auto clipped_text = text.substr(0, clipped_size);
    const std::string extra = ",\"code\":" + quote_json_string(code) +
        ",\"text\":" + quote_json_string(clipped_text) +
        ",\"exitCode\":" + std::to_string(exit_code) +
        ",\"outputTruncated\":" + (output_truncated_ ? "true" : "false");
    write_terminal_locked("error", extra);
    retained_text_bytes_ += clipped_size;
  }

  bool output_truncated() const {
    std::lock_guard<std::mutex> guard(mutex_);
    return output_truncated_;
  }
  bool terminal_emitted() const {
    std::lock_guard<std::mutex> guard(mutex_);
    return terminal_;
  }
  std::size_t retained_text_bytes() const {
    std::lock_guard<std::mutex> guard(mutex_);
    return retained_text_bytes_;
  }
  std::size_t serialized_bytes() const {
    std::lock_guard<std::mutex> guard(mutex_);
    return serialized_bytes_;
  }
  std::size_t event_count() const {
    std::lock_guard<std::mutex> guard(mutex_);
    return event_count_;
  }

 private:
  struct Decoder {
    std::uint32_t codepoint = 0;
    unsigned char lead = 0;
    unsigned expected = 0;
    unsigned seen = 0;
  };

  static std::size_t utf8_prefix_bytes(std::string_view value,
                                       std::size_t limit) noexcept {
    std::size_t end = std::min(value.size(), limit);
    while (end > 0 && end < value.size() &&
           (static_cast<unsigned char>(value[end]) & 0xC0) == 0x80)
      --end;
    return end;
  }

  static bool valid_token(std::string_view value) noexcept {
    if (value.empty() || value.size() > 64) return false;
    const auto first = static_cast<unsigned char>(value.front());
    if (!((first >= 'A' && first <= 'Z') || (first >= 'a' && first <= 'z') ||
          (first >= '0' && first <= '9')))
      return false;
    for (const unsigned char byte : value)
      if (!((byte >= 'A' && byte <= 'Z') || (byte >= 'a' && byte <= 'z') ||
            (byte >= '0' && byte <= '9') || byte == '_' || byte == '.' || byte == '-'))
        return false;
    return true;
  }

  static bool known_error_code(std::string_view code) noexcept {
    constexpr std::array<std::string_view, 18> codes = {
      "bad_request", "unsupported_action", "unsupported_language",
      "manifest_invalid", "signature_mismatch", "package_changed",
      "abi_unsupported", "toolchain_unavailable", "busy", "payload_too_large",
      "payload_integrity", "insufficient_space", "compile_failed", "run_failed",
      "output_limit", "protocol_error", "timeout", "cancelled"
    };
    if (code == "internal") return true;
    for (const auto known : codes)
      if (known == code) return true;
    return false;
  }

  static void append_member(std::string& object, std::string_view key,
                            std::string_view value, bool comma) {
    if (comma) object.push_back(',');
    object += quote_json_string(key);
    object.push_back(':');
    object += quote_json_string(value);
  }

  static void append_codepoint(std::uint32_t codepoint, std::string& output) {
    if (codepoint <= 0x7F) {
      output.push_back(static_cast<char>(codepoint));
    } else if (codepoint <= 0x7FF) {
      output.push_back(static_cast<char>(0xC0 | (codepoint >> 6)));
      output.push_back(static_cast<char>(0x80 | (codepoint & 0x3F)));
    } else if (codepoint <= 0xFFFF) {
      output.push_back(static_cast<char>(0xE0 | (codepoint >> 12)));
      output.push_back(static_cast<char>(0x80 | ((codepoint >> 6) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | (codepoint & 0x3F)));
    } else {
      output.push_back(static_cast<char>(0xF0 | (codepoint >> 18)));
      output.push_back(static_cast<char>(0x80 | ((codepoint >> 12) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | ((codepoint >> 6) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | (codepoint & 0x3F)));
    }
  }

  void require_live() const {
    if (poisoned_) throw EventStateError("Event writer is poisoned");
    if (terminal_) throw EventStateError("Event after terminal");
  }

  void require_accepted_live() const {
    require_live();
    if (!accepted_) throw EventStateError("Event before accepted");
  }

  void require_streams_finished() const {
    require_accepted_live();
    if (!streams_finished_) throw EventStateError("Streams are not finished");
  }

  void write_event_locked(std::string_view event, std::string_view extra,
                          bool terminal) {
    require_live();
    if (!terminal && !accepted_ && event != "accepted")
      throw EventStateError("First event must be accepted");
    if (!terminal && accepted_ && event == "accepted")
      throw EventStateError("accepted already emitted");
    if (event_count_ >= kEventCountLimit ||
        (!terminal && event_count_ >= kEventCountLimit - 1)) {
      budget_exceeded_ = true;
      throw EventOutputLimit();
    }

    const std::uint64_t next_seq = static_cast<std::uint64_t>(event_count_) + 1;
    std::string frame = "{\"protocol\":\"qfli-toolchain/1\",\"sessionId\":" +
        quote_json_string(session_id_) + ",\"seq\":" + std::to_string(next_seq) +
        ",\"event\":" + quote_json_string(event) + std::string(extra) + "}\n";
    if (frame.size() > kEventLineBytesLimit) {
      budget_exceeded_ = true;
      throw EventOutputLimit();
    }
    const std::size_t byte_limit = terminal
        ? kEventTransportBytesLimit
        : kEventTransportBytesLimit - kEventTerminalReserveBytes;
    if (serialized_bytes_ > byte_limit || frame.size() > byte_limit - serialized_bytes_) {
      budget_exceeded_ = true;
      throw EventOutputLimit();
    }

    try {
      write_all(STDOUT_FILENO, frame);
    } catch (...) {
      poisoned_ = true;
      throw;
    }
    serialized_bytes_ += frame.size();
    ++event_count_;
    if (terminal) terminal_ = true;
  }

  void write_terminal_locked(std::string_view event, std::string_view extra) {
    if (terminal_) throw EventStateError("Terminal already emitted");
    write_event_locked(event, extra, true);
  }

  void append_text_locked(std::string_view event, std::string_view encoded) {
    if (encoded.empty() || output_truncated_) return;
    std::size_t offset = 0;
    while (offset < encoded.size()) {
      const std::size_t remaining = kEventRetainedTextLimit - retained_text_bytes_;
      if (remaining == 0) {
        output_truncated_ = true;
        return;
      }
      std::size_t take = std::min(kEventTextChunkBytes, encoded.size() - offset);
      if (take > remaining) take = remaining;
      while (take > 0 && offset + take < encoded.size() &&
             (static_cast<unsigned char>(encoded[offset + take]) & 0xC0) == 0x80)
        --take;
      if (take == 0) {
        output_truncated_ = true;
        return;
      }
      // The decoder only produces valid UTF-8, and take ends on a scalar
      // boundary. If the budget cuts the decoded stream, mark truncation.
      const std::string_view piece = encoded.substr(offset, take);
      const std::string extra = ",\"text\":" + quote_json_string(piece);
      write_event_locked(event, extra, false);
      retained_text_bytes_ += take;
      offset += take;
      if (offset < encoded.size() && retained_text_bytes_ == kEventRetainedTextLimit) {
        output_truncated_ = true;
        return;
      }
    }
  }

  void emit_codepoint_locked(std::string_view event, std::uint32_t codepoint,
                             std::string& chunk) {
    if (output_truncated_) return;
    std::string encoded;
    append_codepoint(codepoint, encoded);
    const std::size_t remaining = kEventRetainedTextLimit - retained_text_bytes_;
    if (encoded.size() > remaining) {
      append_text_locked(event, chunk);
      chunk.clear();
      output_truncated_ = true;
      return;
    }
    if (chunk.size() + encoded.size() > kEventTextChunkBytes) {
      append_text_locked(event, chunk);
      chunk.clear();
      if (output_truncated_) return;
    }
    chunk += encoded;
  }

  void decode_locked(Decoder& decoder, std::string& chunk, std::string_view event,
                     std::string_view raw, bool final) {
    auto replacement = [&]() { emit_codepoint_locked(event, 0xFFFD, chunk); };
    std::size_t index = 0;
    while (index < raw.size()) {
      const auto byte = static_cast<unsigned char>(raw[index]);
      if (decoder.expected == 0) {
        if (byte <= 0x7F) {
          emit_codepoint_locked(event, byte, chunk);
          ++index;
        } else if (byte >= 0xC2 && byte <= 0xDF) {
          decoder.lead = byte; decoder.expected = 2; decoder.seen = 0;
          decoder.codepoint = byte & 0x1F; ++index;
        } else if (byte >= 0xE0 && byte <= 0xEF) {
          decoder.lead = byte; decoder.expected = 3; decoder.seen = 0;
          decoder.codepoint = byte & 0x0F; ++index;
        } else if (byte >= 0xF0 && byte <= 0xF4) {
          decoder.lead = byte; decoder.expected = 4; decoder.seen = 0;
          decoder.codepoint = byte & 0x07; ++index;
        } else {
          replacement(); ++index;
        }
        continue;
      }

      bool valid_continuation = byte >= 0x80 && byte <= 0xBF;
      if (valid_continuation && decoder.seen == 0) {
        if (decoder.lead == 0xE0 && byte < 0xA0) valid_continuation = false;
        if (decoder.lead == 0xED && byte > 0x9F) valid_continuation = false;
        if (decoder.lead == 0xF0 && byte < 0x90) valid_continuation = false;
        if (decoder.lead == 0xF4 && byte > 0x8F) valid_continuation = false;
      }
      if (!valid_continuation) {
        replacement();
        decoder = Decoder {};
        continue;  // Re-process the current byte as a new sequence.
      }
      decoder.codepoint = (decoder.codepoint << 6) | (byte & 0x3F);
      ++decoder.seen;
      ++index;
      if (decoder.seen + 1 == decoder.expected) {
        emit_codepoint_locked(event, decoder.codepoint, chunk);
        decoder = Decoder {};
      }
    }
    if (final && decoder.expected != 0) {
      replacement();
      decoder = Decoder {};
    }
    if (chunk.size() == kEventTextChunkBytes) {
      append_text_locked(event, chunk);
      chunk.clear();
    }
  }

  std::string session_id_;
  mutable std::mutex mutex_;
  Decoder stdout_decoder_;
  Decoder stderr_decoder_;
  std::string stdout_chunk_;
  std::string stderr_chunk_;
  std::size_t event_count_ = 0;
  std::size_t serialized_bytes_ = 0;
  std::size_t retained_text_bytes_ = 0;
  std::uint64_t artifact_bytes_ = 0;
  std::size_t artifact_count_ = 0;
  bool accepted_ = false;
  bool streams_finished_ = false;
  bool artifacts_started_ = false;
  bool output_truncated_ = false;
  bool terminal_ = false;
  bool poisoned_ = false;
  bool budget_exceeded_ = false;
};

}  // namespace qfli::toolchain
