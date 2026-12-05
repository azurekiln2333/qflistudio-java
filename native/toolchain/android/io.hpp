#pragma once

#include <array>
#include <cerrno>
#include <cstdint>
#include <fcntl.h>
#include <stdexcept>
#include <string>
#include <string_view>
#include <sys/stat.h>
#include <unistd.h>
#include <utility>
#include <vector>

namespace qfli::toolchain {

class IoError : public std::runtime_error {
 public:
  explicit IoError(const char* message) : std::runtime_error(message) {}
};

class Fd {
 public:
  explicit Fd(int value = -1) noexcept : value_(value) {}
  ~Fd() { if (value_ >= 0) ::close(value_); }
  Fd(const Fd&) = delete;
  Fd& operator=(const Fd&) = delete;
  Fd(Fd&& other) noexcept : value_(std::exchange(other.value_, -1)) {}
  Fd& operator=(Fd&& other) noexcept {
    if (this != &other) {
      if (value_ >= 0) ::close(value_);
      value_ = std::exchange(other.value_, -1);
    }
    return *this;
  }
  int get() const noexcept { return value_; }
  int release() noexcept { return std::exchange(value_, -1); }
 private:
  int value_;
};

inline struct stat fd_stat(int fd) {
  struct stat value {};
  if (::fstat(fd, &value) != 0) throw IoError("Cannot inspect file");
  return value;
}

// Input strings have already passed strict UTF-8 decoding. This traversal
// rejects filesystem aliases independently of request semantic validation.
inline std::vector<std::string> path_components(std::string_view path,
                                               bool absolute) {
  if (path.empty() || path.size() > 4096 || (path.front() == '/') != absolute)
    throw IoError("Invalid path");
  if (absolute) path.remove_prefix(1);
  std::vector<std::string> parts;
  while (!path.empty()) {
    const auto slash = path.find('/');
    const auto part = path.substr(0, slash);
    if (part.empty() || part == "." || part == "..")
      throw IoError("Noncanonical path");
    for (unsigned char c : part)
      if (c < 32 || c == 127 || c == '\\' || c == ':')
        throw IoError("Invalid path character");
    parts.emplace_back(part);
    if (parts.size() > 256) throw IoError("Path is too deep");
    if (slash == std::string_view::npos) break;
    path.remove_prefix(slash + 1);
    if (path.empty()) throw IoError("Trailing path separator");
  }
  if (parts.empty()) throw IoError("Missing path component");
  return parts;
}

inline Fd traverse_dir(int parent, const std::string& name) {
  // O_PATH avoids requiring read/list access on /data and /data/user.
  Fd result(::openat(parent, name.c_str(), O_PATH | O_DIRECTORY |
                    O_NOFOLLOW | O_CLOEXEC));
  if (result.get() < 0 || !S_ISDIR(fd_stat(result.get()).st_mode))
    throw IoError("Unsafe directory");
  return result;
}

struct ParentPath {
  Fd directory;
  std::string name;
};

inline ParentPath absolute_parent(const std::string& path) {
  auto parts = path_components(path, true);
  Fd parent(::open("/", O_PATH | O_DIRECTORY | O_CLOEXEC));
  if (parent.get() < 0) throw IoError("Cannot open filesystem root");
  for (std::size_t i = 0; i + 1 < parts.size(); ++i)
    parent = traverse_dir(parent.get(), parts[i]);
  return {std::move(parent), std::move(parts.back())};
}

inline Fd open_owned_directory(const std::string& path, bool private_mode) {
  auto parent = absolute_parent(path);
  Fd fd(::openat(parent.directory.get(), parent.name.c_str(),
                O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC));
  if (fd.get() < 0) throw IoError("Cannot open owned directory");
  const auto st = fd_stat(fd.get());
  if (!S_ISDIR(st.st_mode) || st.st_uid != ::geteuid() ||
      (private_mode && (st.st_mode & 07777) != 0700))
    throw IoError("Directory ownership or mode mismatch");
  return fd;
}

inline Fd open_owned_file_at(int directory, const std::string& relative) {
  auto parts = path_components(relative, false);
  Fd parent(::fcntl(directory, F_DUPFD_CLOEXEC, 0));
  if (parent.get() < 0) throw IoError("Cannot duplicate directory handle");
  for (std::size_t i = 0; i + 1 < parts.size(); ++i)
    parent = traverse_dir(parent.get(), parts[i]);
  Fd result(::openat(parent.get(), parts.back().c_str(),
                    O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC));
  if (result.get() < 0) throw IoError("Cannot open input file");
  const auto st = fd_stat(result.get());
  if (!S_ISREG(st.st_mode) || st.st_uid != ::geteuid() || st.st_nlink != 1)
    throw IoError("Unsafe input file");
  return result;
}

inline std::string read_bounded(int fd, std::size_t limit) {
  const auto before = fd_stat(fd);
  if (!S_ISREG(before.st_mode) || before.st_size < 0 ||
      static_cast<std::uint64_t>(before.st_size) > limit)
    throw IoError("Input size exceeds limit");
  std::string result;
  result.reserve(static_cast<std::size_t>(before.st_size));
  std::array<char, 8192> buffer {};
  for (;;) {
    const auto count = ::read(fd, buffer.data(), buffer.size());
    if (count < 0 && errno == EINTR) continue;
    if (count < 0) throw IoError("Cannot read input");
    if (count == 0) break;
    if (static_cast<std::size_t>(count) > limit - result.size())
      throw IoError("Input grew beyond limit");
    result.append(buffer.data(), static_cast<std::size_t>(count));
  }
  const auto after = fd_stat(fd);
  if (before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
      before.st_size != after.st_size || before.st_mode != after.st_mode ||
      before.st_uid != after.st_uid || before.st_nlink != after.st_nlink ||
      before.st_mtim.tv_sec != after.st_mtim.tv_sec ||
      before.st_mtim.tv_nsec != after.st_mtim.tv_nsec ||
      before.st_ctim.tv_sec != after.st_ctim.tv_sec ||
      before.st_ctim.tv_nsec != after.st_ctim.tv_nsec ||
      static_cast<std::uint64_t>(after.st_size) != result.size())
    throw IoError("Input changed while reading");
  return result;
}

inline std::string read_owned_request(const std::string& path) {
  auto parent = absolute_parent(path);
  const auto owner = fd_stat(parent.directory.get());
  if (owner.st_uid != ::geteuid() || (owner.st_mode & 07777) != 0700)
    throw IoError("Unsafe request directory");
  auto fd = open_owned_file_at(parent.directory.get(), parent.name);
  if ((fd_stat(fd.get()).st_mode & 07777) != 0600)
    throw IoError("Unsafe request mode");
  return read_bounded(fd.get(), 65536);
}

inline void write_all(int fd, std::string_view data) {
  while (!data.empty()) {
    const auto count = ::write(fd, data.data(), data.size());
    if (count < 0 && errno == EINTR) continue;
    if (count <= 0) throw IoError("Cannot write output");
    data.remove_prefix(static_cast<std::size_t>(count));
  }
}

}  // namespace qfli::toolchain
