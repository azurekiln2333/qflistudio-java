#pragma once

#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace qfli::toolchain {

// Request envelope budget from Next design section 6.1. The parser applies it
// before allocation and never expands a document that exceeds it.
inline constexpr std::size_t kRequestBytesLimit = 65536;

class JsonError : public std::runtime_error {
 public:
  JsonError(const char* message, std::string_view code)
      : std::runtime_error(message), code_(code) {}
  // One of invalid_json, invalid_utf8, duplicate_key, limit_exceeded.
  std::string_view code() const noexcept { return code_; }
 private:
  std::string_view code_;
};

// Strict UTF-8: rejects overlong forms, surrogates and values above U+10FFFF.
inline bool is_valid_utf8(std::string_view bytes) {
  std::size_t index = 0;
  while (index < bytes.size()) {
    const auto lead = static_cast<unsigned char>(bytes[index]);
    if (lead <= 0x7F) {
      ++index;
      continue;
    }
    std::size_t extra = 0;
    std::uint32_t code = 0;
    std::uint32_t minimum = 0;
    if ((lead & 0xE0) == 0xC0) {
      extra = 1;
      code = lead & 0x1FU;
      minimum = 0x80;
    } else if ((lead & 0xF0) == 0xE0) {
      extra = 2;
      code = lead & 0x0FU;
      minimum = 0x800;
    } else if ((lead & 0xF8) == 0xF0) {
      extra = 3;
      code = lead & 0x07U;
      minimum = 0x10000;
    } else {
      return false;
    }
    if (index + extra >= bytes.size()) return false;
    for (std::size_t step = 1; step <= extra; ++step) {
      const auto next = static_cast<unsigned char>(bytes[index + step]);
      if ((next & 0xC0) != 0x80) return false;
      code = (code << 6) | (next & 0x3FU);
    }
    if (code < minimum || code > 0x10FFFF ||
        (code >= 0xD800 && code <= 0xDFFF))
      return false;
    index += extra + 1;
  }
  return true;
}

enum class JsonKind { Null, Bool, Number, String, Array, Object };

struct JsonMember;

// Number values keep the exact source lexeme in `text`; nothing here converts
// to double. String values hold decoded UTF-8 bytes after escape processing.
// Escaped U+0000 decodes to a real '\0' byte and survives syntax parsing. The
// request semantic layer, not this parser, decides whether a decoded string may
// contain it; see request.hpp entry/argv validation.
struct JsonValue {
  JsonKind kind = JsonKind::Null;
  bool boolean = false;
  std::string text;
  std::vector<JsonMember> members;
  std::vector<JsonValue> items;

  const JsonValue* find(std::string_view key) const noexcept;
  std::string_view text_view() const noexcept { return text; }
};

struct JsonMember {
  std::string key;
  JsonValue value;
};

inline const JsonValue* JsonValue::find(std::string_view key) const noexcept {
  if (kind != JsonKind::Object) return nullptr;
  for (const auto& member : members)
    if (std::string_view(member.key) == key) return &member.value;
  return nullptr;
}

struct JsonLimits {
  std::size_t max_bytes = kRequestBytesLimit;
  std::size_t max_depth = 64;
  std::size_t max_nodes = 16384;
};

namespace detail {

class JsonParser {
 public:
  JsonParser(std::string_view input, const JsonLimits& limits)
      : input_(input), limits_(limits) {}

  JsonValue parse() {
    if (input_.size() > limits_.max_bytes) fail("JSON exceeds byte limit", "limit_exceeded");
    if (!is_valid_utf8(input_)) fail("Invalid UTF-8", "invalid_utf8");
    skip_space();
    JsonValue value = parse_value(0);
    skip_space();
    if (position_ != input_.size()) fail("Trailing JSON content", "invalid_json");
    return value;
  }

 private:
  [[noreturn]] void fail(const char* message, std::string_view code) const {
    throw JsonError(message, code);
  }

  char peek() const noexcept {
    return position_ < input_.size() ? input_[position_] : '\0';
  }

  void skip_space() noexcept {
    while (position_ < input_.size()) {
      const char value = input_[position_];
      if (value != ' ' && value != '\t' && value != '\n' && value != '\r') break;
      ++position_;
    }
  }

  static bool is_digit(char value) noexcept {
    return value >= '0' && value <= '9';
  }

  JsonValue parse_value(std::size_t depth) {
    if (depth > limits_.max_depth) fail("JSON nesting too deep", "limit_exceeded");
    if (++nodes_ > limits_.max_nodes) fail("JSON node limit exceeded", "limit_exceeded");
    if (position_ >= input_.size()) fail("Unexpected end of JSON", "invalid_json");
    switch (peek()) {
      case '{': return parse_object(depth);
      case '[': return parse_array(depth);
      case '"': {
        JsonValue value;
        value.kind = JsonKind::String;
        value.text = parse_string();
        return value;
      }
      case 't': expect_literal("true"); return make_bool(true);
      case 'f': expect_literal("false"); return make_bool(false);
      case 'n': expect_literal("null"); return JsonValue {};
      default: break;
    }
    if (peek() == '-' || is_digit(peek())) {
      JsonValue value;
      value.kind = JsonKind::Number;
      value.text = parse_number();
      return value;
    }
    fail("Invalid JSON value", "invalid_json");
  }

  static JsonValue make_bool(bool flag) {
    JsonValue value;
    value.kind = JsonKind::Bool;
    value.boolean = flag;
    return value;
  }

  void expect_literal(std::string_view literal) {
    if (input_.compare(position_, literal.size(), literal) != 0)
      fail("Invalid JSON literal", "invalid_json");
    position_ += literal.size();
  }

  JsonValue parse_object(std::size_t depth) {
    JsonValue value;
    value.kind = JsonKind::Object;
    ++position_;
    skip_space();
    if (peek() == '}') {
      ++position_;
      return value;
    }
    for (;;) {
      skip_space();
      if (peek() != '"') fail("Object key is not a string", "invalid_json");
      std::string key = parse_string();
      for (const auto& existing : value.members)
        if (existing.key == key) fail("Duplicate object key", "duplicate_key");
      skip_space();
      if (peek() != ':') fail("Missing object colon", "invalid_json");
      ++position_;
      skip_space();
      value.members.push_back(JsonMember {std::move(key), parse_value(depth + 1)});
      skip_space();
      const char separator = peek();
      if (separator == ',') {
        ++position_;
        continue;
      }
      if (separator == '}') {
        ++position_;
        return value;
      }
      fail("Invalid object separator", "invalid_json");
    }
  }

  JsonValue parse_array(std::size_t depth) {
    JsonValue value;
    value.kind = JsonKind::Array;
    ++position_;
    skip_space();
    if (peek() == ']') {
      ++position_;
      return value;
    }
    for (;;) {
      skip_space();
      value.items.push_back(parse_value(depth + 1));
      skip_space();
      const char separator = peek();
      if (separator == ',') {
        ++position_;
        continue;
      }
      if (separator == ']') {
        ++position_;
        return value;
      }
      fail("Invalid array separator", "invalid_json");
    }
  }

  std::string parse_number() {
    const std::size_t start = position_;
    if (peek() == '-') ++position_;
    if (position_ >= input_.size()) fail("Malformed number", "invalid_json");
    if (input_[position_] == '0') {
      ++position_;
    } else if (is_digit(input_[position_])) {
      while (position_ < input_.size() && is_digit(input_[position_])) ++position_;
    } else {
      fail("Malformed number", "invalid_json");
    }
    if (position_ < input_.size() && input_[position_] == '.') {
      ++position_;
      if (position_ >= input_.size() || !is_digit(input_[position_]))
        fail("Malformed fraction", "invalid_json");
      while (position_ < input_.size() && is_digit(input_[position_])) ++position_;
    }
    if (position_ < input_.size() &&
        (input_[position_] == 'e' || input_[position_] == 'E')) {
      ++position_;
      if (position_ < input_.size() &&
          (input_[position_] == '+' || input_[position_] == '-'))
        ++position_;
      if (position_ >= input_.size() || !is_digit(input_[position_]))
        fail("Malformed exponent", "invalid_json");
      while (position_ < input_.size() && is_digit(input_[position_])) ++position_;
    }
    return std::string(input_.substr(start, position_ - start));
  }

  std::string parse_string() {
    ++position_;  // opening quote
    std::string output;
    while (position_ < input_.size()) {
      const auto value = static_cast<unsigned char>(input_[position_]);
      if (value == '"') {
        ++position_;
        return output;
      }
      if (value == '\\') {
        parse_escape(output);
        continue;
      }
      if (value < 0x20) fail("Control character in string", "invalid_json");
      // Input UTF-8 already validated, so sequence bytes copy unchanged.
      output.push_back(static_cast<char>(value));
      ++position_;
    }
    fail("Unterminated string", "invalid_json");
  }

  void parse_escape(std::string& output) {
    ++position_;  // backslash
    if (position_ >= input_.size()) fail("Unterminated escape", "invalid_json");
    const char escape = input_[position_++];
    switch (escape) {
      case '"': output.push_back('"'); return;
      case '\\': output.push_back('\\'); return;
      case '/': output.push_back('/'); return;
      case 'b': output.push_back('\b'); return;
      case 'f': output.push_back('\f'); return;
      case 'n': output.push_back('\n'); return;
      case 'r': output.push_back('\r'); return;
      case 't': output.push_back('\t'); return;
      case 'u': break;
      default: fail("Invalid escape", "invalid_json");
    }
    std::uint32_t code = parse_hex4();
    if (code >= 0xD800 && code <= 0xDBFF) {
      if (position_ + 1 >= input_.size() || input_[position_] != '\\' ||
          input_[position_ + 1] != 'u')
        fail("Unpaired high surrogate", "invalid_utf8");
      position_ += 2;
      const std::uint32_t low = parse_hex4();
      if (low < 0xDC00 || low > 0xDFFF) fail("Invalid surrogate pair", "invalid_utf8");
      code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
    } else if (code >= 0xDC00 && code <= 0xDFFF) {
      fail("Unpaired low surrogate", "invalid_utf8");
    }
    append_utf8(code, output);
  }

  std::uint32_t parse_hex4() {
    if (position_ + 4 > input_.size()) fail("Truncated escape", "invalid_json");
    std::uint32_t code = 0;
    for (int step = 0; step < 4; ++step) {
      const char digit = input_[position_++];
      code <<= 4;
      if (digit >= '0' && digit <= '9') code |= static_cast<std::uint32_t>(digit - '0');
      else if (digit >= 'a' && digit <= 'f') code |= static_cast<std::uint32_t>(digit - 'a' + 10);
      else if (digit >= 'A' && digit <= 'F') code |= static_cast<std::uint32_t>(digit - 'A' + 10);
      else fail("Invalid hex escape", "invalid_json");
    }
    return code;
  }

  static void append_utf8(std::uint32_t code, std::string& output) {
    if (code <= 0x7F) {
      output.push_back(static_cast<char>(code));
    } else if (code <= 0x7FF) {
      output.push_back(static_cast<char>(0xC0 | (code >> 6)));
      output.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    } else if (code <= 0xFFFF) {
      output.push_back(static_cast<char>(0xE0 | (code >> 12)));
      output.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    } else {
      output.push_back(static_cast<char>(0xF0 | (code >> 18)));
      output.push_back(static_cast<char>(0x80 | ((code >> 12) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F)));
      output.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    }
  }

  std::string_view input_;
  JsonLimits limits_;
  std::size_t position_ = 0;
  std::size_t nodes_ = 0;
};

}  // namespace detail

inline JsonValue parse_json(std::string_view input, const JsonLimits& limits = {}) {
  return detail::JsonParser(input, limits).parse();
}

// True when a Number token is an integer literal: no fraction and no exponent.
// The caller decides whether the integer fits its own declared range.
inline bool is_integer_lexeme(std::string_view token) {
  if (token.empty()) return false;
  std::size_t index = token.front() == '-' ? 1 : 0;
  if (index == token.size()) return false;
  for (; index < token.size(); ++index)
    if (token[index] < '0' || token[index] > '9') return false;
  return true;
}

// Serializes one UTF-8 string body with quotes and RFC 8259 escapes for the
// protocol-only JSONL frames. Raw invalid UTF-8 is rejected instead of being
// replaced or dropped.
//
// This is NOT the capability-document canonicalizer. Canonical capability
// spelling (scalar-value key ordering, U+0000 rejection, lowercase \u00xx for
// U+0001..U+001F, literal U+007F/U+2028/U+2029, no BOM or final LF) is a
// Core-owned codec and is deliberately not implemented here.
inline std::string quote_json_string(std::string_view utf8) {
  if (!is_valid_utf8(utf8)) throw JsonError("Invalid UTF-8", "invalid_utf8");
  constexpr char kHex[] = "0123456789abcdef";
  std::string output;
  output.reserve(utf8.size() + 2);
  output.push_back('"');
  for (const unsigned char value : utf8) {
    switch (value) {
      case '"': output += "\\\""; break;
      case '\\': output += "\\\\"; break;
      case '\b': output += "\\b"; break;
      case '\f': output += "\\f"; break;
      case '\n': output += "\\n"; break;
      case '\r': output += "\\r"; break;
      case '\t': output += "\\t"; break;
      default:
        if (value < 0x20) {
          output += "\\u00";
          output.push_back(kHex[(value >> 4) & 0x0F]);
          output.push_back(kHex[value & 0x0F]);
        } else {
          output.push_back(static_cast<char>(value));
        }
        break;
    }
  }
  output.push_back('"');
  return output;
}

}  // namespace qfli::toolchain
