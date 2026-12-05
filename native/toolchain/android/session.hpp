#pragma once

#include "io.hpp"
#include "process.hpp"
#include "request.hpp"
#include "sha256.hpp"

#include <algorithm>
#include <cstdlib>
#include <dirent.h>
#include <memory>
#include <tuple>

namespace qfli::toolchain {

inline void require_deadline(Deadline deadline) {
  if (std::chrono::steady_clock::now() >= deadline)
    throw RequestSemanticError("Session deadline expired", "timeout");
}

inline bool contains_path(const std::string& parent, const std::string& child) {
  return child == parent || (child.size() > parent.size() &&
      child.compare(0, parent.size(), parent) == 0 && child[parent.size()] == '/');
}

inline void require_disjoint(const std::string& left, const std::string& right) {
  if (contains_path(left, right) || contains_path(right, left))
    throw RequestSemanticError("Session roots must be separate", "bad_request");
}

struct FileRecord {
  std::string path;
  std::uint64_t size;
  std::string hash;
  std::uint64_t device;
  std::uint64_t inode;
  bool operator==(const FileRecord& other) const {
    return std::tie(path, size, hash, device, inode) ==
           std::tie(other.path, other.size, other.hash, other.device, other.inode);
  }
};

class DirectoryListing {
 public:
  explicit DirectoryListing(int directory) {
    // A fresh open file description avoids sharing the directory stream offset.
    Fd copy(::openat(directory, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC));
    if (copy.get() < 0) throw IoError("Cannot enumerate owned directory");
    stream_ = ::fdopendir(copy.get());
    if (stream_ == nullptr) throw IoError("Cannot enumerate owned directory");
    copy.release();
  }
  ~DirectoryListing() { ::closedir(stream_); }
  DirectoryListing(const DirectoryListing&) = delete;
  DirectoryListing& operator=(const DirectoryListing&) = delete;
  std::string next() {
    for (;;) {
      errno = 0;
      const auto* entry = ::readdir(stream_);
      if (entry == nullptr) {
        if (errno != 0) throw IoError("Cannot read owned directory");
        return {};
      }
      std::string name(entry->d_name);
      if (name != "." && name != "..") return name;
    }
  }
 private:
  DIR* stream_ = nullptr;
};

inline std::vector<FileRecord> inspect_tree(int root, std::size_t max_files,
                                          std::uint64_t max_bytes,
                                          Deadline deadline) {
  std::vector<FileRecord> result;
  std::uint64_t total = 0;
  std::size_t directories = 0;
  std::function<void(int, const std::string&)> visit;
  visit = [&](int directory, const std::string& prefix) {
    if (++directories > 4096 * 64)
      throw RequestSemanticError("Too many snapshot directories", "payload_too_large");
    DirectoryListing entries(directory);
    for (;;) {
      require_deadline(deadline);
      const auto name = entries.next();
      if (name.empty()) break;
      const auto path = prefix.empty() ? name : prefix + "/" + name;
      if (!is_canonical_relative_path(path))
        throw RequestSemanticError("Invalid snapshot member", "bad_request");
      struct stat status {};
      if (::fstatat(directory, name.c_str(), &status, AT_SYMLINK_NOFOLLOW) != 0)
        throw IoError("Cannot inspect snapshot member");
      if (status.st_uid != ::geteuid()) throw IoError("Snapshot owner mismatch");
      if (S_ISDIR(status.st_mode)) {
        auto child = traverse_dir(directory, name);
        visit(child.get(), path);
      } else {
        if (result.size() >= max_files || status.st_size < 0 ||
            static_cast<std::uint64_t>(status.st_size) > max_bytes - total)
          throw RequestSemanticError("Snapshot budget exceeded", "payload_too_large");
        auto file = open_owned_file_at(root, path);
        const auto content = read_bounded(file.get(), static_cast<std::size_t>(max_bytes - total));
        const auto saved = fd_stat(file.get());
        total += content.size();
        result.push_back({path, content.size(), sha256(content),
                          static_cast<std::uint64_t>(saved.st_dev),
                          static_cast<std::uint64_t>(saved.st_ino)});
        require_deadline(deadline);
      }
    }
  };
  visit(root, "");
  std::sort(result.begin(), result.end(), [](const FileRecord& a, const FileRecord& b) {
    return a.path < b.path;
  });
  require_deadline(deadline);
  return result;
}

inline void require_same_directory(int held, const std::string& path, bool private_mode) {
  const auto original = fd_stat(held);
  auto current = open_owned_directory(path, private_mode);
  const auto now = fd_stat(current.get());
  if (original.st_dev != now.st_dev || original.st_ino != now.st_ino)
    throw IoError("Session directory changed");
}

inline Fd create_private_directory(int parent, const std::string& name) {
  if (!is_canonical_relative_path(name) || name.find('/') != std::string::npos ||
      ::mkdirat(parent, name.c_str(), 0700) != 0)
    throw IoError("Cannot reserve fresh session directory");
  Fd result(::openat(parent, name.c_str(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC));
  if (result.get() < 0 || fd_stat(result.get()).st_uid != ::geteuid() ||
      (fd_stat(result.get()).st_mode & 07777) != 0700)
    throw IoError("Cannot open reserved session directory");
  return result;
}

inline std::string read_finite_stdin(bool present, std::size_t limit, Deadline deadline) {
  nonblocking(STDIN_FILENO);
  std::string result;
  std::array<char, 8192> bytes {};
  for (;;) {
    if (std::chrono::steady_clock::now() >= deadline)
      throw RequestSemanticError("Input deadline expired", "timeout");
    pollfd input {STDIN_FILENO, POLLIN, 0};
    const int ready = ::poll(&input, 1, 25);
    if (ready < 0 && errno == EINTR) continue;
    if (ready < 0) throw IoError("Cannot wait for stdin");
    if (ready == 0) continue;
    const auto count = ::read(STDIN_FILENO, bytes.data(), bytes.size());
    if (count < 0 && (errno == EINTR || errno == EAGAIN)) continue;
    if (count < 0) throw IoError("Cannot read stdin");
    if (count == 0) return result;
    if (!present) throw RequestSemanticError("Unexpected stdin bytes", "bad_request");
    if (static_cast<std::size_t>(count) > limit - result.size())
      throw RequestSemanticError("Stdin exceeds limit", "payload_too_large");
    result.append(bytes.data(), static_cast<std::size_t>(count));
  }
}

inline std::string installed_native_directory() {
  std::array<char, 4097> executable {};
  const auto length = ::readlink("/proc/self/exe", executable.data(), executable.size());
  if (length <= 0 || static_cast<std::size_t>(length) >= executable.size())
    throw IoError("Cannot identify installed driver");
  const std::string path(executable.data(), static_cast<std::size_t>(length));
  if (!is_canonical_absolute_path(path)) throw IoError("Invalid installed driver path");
  return path.substr(0, path.rfind('/'));
}

inline void require_installed_executable(const std::string& path) {
  auto parent = absolute_parent(path);
  Fd file(::openat(parent.directory.get(), parent.name.c_str(),
                  O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC));
  if (file.get() < 0) throw IoError("Installed Java launcher is missing");
  const auto status = fd_stat(file.get());
  if (!S_ISREG(status.st_mode) || (status.st_mode & 0111) == 0)
    throw IoError("Installed Java launcher is not executable");
}

inline std::map<std::string, std::string> java_environment(
    const std::string& output, const std::string& assets, const std::string& native) {
  std::map<std::string, std::string> result {
    {"HOME", output + "/home"}, {"TMPDIR", output + "/tmp"},
    {"JAVA_HOME", assets + "/jdk"}, {"QFLI_JAVA_HOME", assets + "/jdk"},
    {"LD_LIBRARY_PATH", native}, {"LANG", "C.UTF-8"}, {"LC_ALL", "C.UTF-8"}
  };
  // Next supplied these platform bootstrap/alias values. No Java option,
  // preload, classpath or package-manager variable is inherited.
  for (const char* key : {"PATH", "ANDROID_ROOT", "ANDROID_DATA", "ANDROID_ART_ROOT",
                          "ANDROID_I18N_ROOT", "ANDROID_TZDATA_ROOT"}) {
    const char* value = ::getenv(key);
    if (value != nullptr) result.emplace(key, value);
  }
  return result;
}

}  // namespace qfli::toolchain
