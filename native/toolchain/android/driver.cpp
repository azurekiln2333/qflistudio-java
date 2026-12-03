#include "events.hpp"
#include "session.hpp"

#include <csignal>
#include <memory>

namespace qfli::toolchain {

struct ChildSignal final : std::exception {
  explicit ChildSignal(int status) : exit_code(status) {}
  int exit_code;
};

inline bool has_suffix(std::string_view value, std::string_view suffix) {
  return value.size() >= suffix.size() && value.substr(value.size() - suffix.size()) == suffix;
}

struct Session {
  RequestFields fields;
  Deadline deadline;
  Fd project;
  Fd output;
  Fd assets;
  std::vector<FileRecord> snapshot;

  explicit Session(RequestFields value)
      : fields(std::move(value)),
        deadline(std::chrono::steady_clock::now() +
                 std::chrono::milliseconds(fields.timeout_ms)) {
    require_disjoint(fields.project_root, fields.output_dir);
    require_disjoint(fields.project_root, fields.assets_root);
    require_disjoint(fields.output_dir, fields.assets_root);
    project = open_owned_directory(fields.project_root, false);
    output = open_owned_directory(fields.output_dir, true);
    assets = open_owned_directory(fields.assets_root, false);
    const auto cwd = Fd(::open(".", O_PATH | O_DIRECTORY | O_CLOEXEC));
    const auto actual = fd_stat(cwd.get()), expected = fd_stat(project.get());
    if (actual.st_dev != expected.st_dev || actual.st_ino != expected.st_ino)
      throw RequestSemanticError("Cwd does not name the project snapshot", "bad_request");
    snapshot = inspect_tree(project.get(), 4096, 33554432, deadline);
    const auto found = std::find_if(snapshot.begin(), snapshot.end(), [&](const FileRecord& record) {
      return record.path == fields.entry;
    });
    if (found == snapshot.end())
      throw RequestSemanticError("Entry is not a snapshot file", "bad_request");
    DirectoryListing existing(output.get());
    if (!existing.next().empty())
      throw RequestSemanticError("Output directory must be empty", "bad_request");
  }

  void verify_snapshot() const {
    require_same_directory(project.get(), fields.project_root, false);
    require_same_directory(output.get(), fields.output_dir, true);
    require_same_directory(assets.get(), fields.assets_root, false);
    if (inspect_tree(project.get(), 4096, 33554432, deadline) != snapshot)
      throw RequestSemanticError("Project snapshot changed", "payload_integrity");
  }

  std::string classpath(const std::string& class_root) const {
    std::string value = class_root;
    for (const auto& member : snapshot) {
      if ((member.path.rfind("lib/", 0) == 0 || member.path.rfind("libs/", 0) == 0) &&
          has_suffix(member.path, ".jar"))
        value += ":" + fields.project_root + "/" + member.path;
    }
    return value;
  }
};

inline std::string main_class(int output, const std::string& path) {
  auto file = open_owned_file_at(output, path);
  auto value = read_bounded(file.get(), 4096);
  if (value.size() < 2 || value.back() != '\n') throw IoError("Missing main class identity");
  value.pop_back();
  if (!is_valid_utf8(value) || value.front() == '-' || value.front() == '@' ||
      value.front() == '.' || value.back() == '.' || value.find("..") != std::string::npos)
    throw IoError("Invalid main class identity");
  for (const unsigned char byte : value)
    if (byte < 0x20 || byte == 0x7f || byte == '/' || byte == '\\' || byte == ':')
      throw IoError("Invalid main class identity");
  return value;
}

inline std::vector<FileRecord> class_artifacts(int classes, Deadline deadline) {
  auto all = inspect_tree(classes, 65, 33554432 + 4096, deadline);
  std::vector<FileRecord> result;
  std::uint64_t total = 0;
  for (auto& member : all) {
    require_deadline(deadline);
    if (member.path == ".qfli-main") continue;
    if (!has_suffix(member.path, ".class") ||
        !is_canonical_relative_path("classes/" + member.path))
      throw RequestSemanticError("Compiler produced an unexpected artifact", "payload_integrity");
    if (result.size() >= 64 || member.size > 33554432 - total)
      throw RequestSemanticError("Class artifact budget exceeded", "payload_too_large");
    auto fd = open_owned_file_at(classes, member.path);
    const auto bytes = read_bounded(fd.get(), 33554432);
    if (bytes.size() < 8 || static_cast<unsigned char>(bytes[0]) != 0xca ||
        static_cast<unsigned char>(bytes[1]) != 0xfe ||
        static_cast<unsigned char>(bytes[2]) != 0xba ||
        static_cast<unsigned char>(bytes[3]) != 0xbe || sha256(bytes) != member.hash)
      throw RequestSemanticError("Class artifact changed or is invalid", "payload_integrity");
    total += member.size;
    result.push_back(std::move(member));
    require_deadline(deadline);
  }
  if (result.empty()) throw RequestSemanticError("Compiler produced no class files", "compile_failed");
  return result;
}

int execute_request(const TrustedRequest& request, EventWriter& events) {
  auto fields = read_request_fields(request, default_request_policy());
  const bool source = has_suffix(fields.entry, ".java");
  const bool bytecode = has_suffix(fields.entry, ".class");
  if ((!source && !bytecode) || (fields.is_compile() && !source))
    throw RequestSemanticError("Unsupported Java entry type", "bad_request");
  if (fields.is_compile() && (fields.stdin_present || !fields.argv.empty()))
    throw RequestSemanticError("Compile does not accept program input", "bad_request");
  Session session(std::move(fields));
  const auto& value = session.fields;
  const auto input = read_finite_stdin(value.stdin_present, 1048576, session.deadline);
  const auto native = installed_native_directory();
  const auto launcher = native + "/libqfli_java.so";
  require_installed_executable(launcher);
  auto helper = open_owned_file_at(session.assets.get(), "qfli-toolchain.jar");
  const auto helper_hash = sha256(read_bounded(helper.get(), 4194304));
  const auto home = create_private_directory(session.output.get(), "home");
  const auto temp = create_private_directory(session.output.get(), "tmp");
  const auto environment = java_environment(value.output_dir, value.assets_root, native);
  std::vector<std::string> java {launcher, "-Xmx256m", "-XX:-UsePerfData",
      "-Dfile.encoding=UTF-8", "-Djava.io.tmpdir=" + value.output_dir + "/tmp",
      "-Duser.home=" + value.output_dir + "/home"};
  const auto invoke = [&](std::vector<std::string> args, std::string_view stdin_bytes) {
    session.verify_snapshot();
    auto current_helper = open_owned_file_at(session.assets.get(), "qfli-toolchain.jar");
    if (sha256(read_bounded(current_helper.get(), 4194304)) != helper_hash)
      throw RequestSemanticError("Leased Java helper changed", "payload_integrity");
    require_deadline(session.deadline);
    auto result = run_child(args, value.project_root, environment, stdin_bytes,
                            session.deadline, [&](bool error, std::string_view bytes) {
                              events.output(error, bytes);
                            });
    events.finish_streams();
    if (result.timed_out)
      throw RequestSemanticError("Java session timed out", "timeout");
    if (result.startup_failed)
      throw RequestSemanticError("Cannot start the installed Java runtime", "run_failed");
    if (result.signalled) throw ChildSignal(result.exit_code);
    session.verify_snapshot();
    require_deadline(session.deadline);
    return result.exit_code;
  };
  auto helper_args = java;
  helper_args.insert(helper_args.end(), {"-cp", value.assets_root + "/qfli-toolchain.jar",
                                        "QfliToolchain"});
  std::string main;
  std::string class_root;
  std::vector<FileRecord> artifacts;
  if (source) {
    const auto classes = create_private_directory(session.output.get(), "classes");
    helper_args.insert(helper_args.end(), {value.is_compile() ? "compile-only" : "compile",
        value.project_root, value.entry, value.output_dir + "/classes",
        value.output_dir + "/classes/.qfli-main"});
    const int compiled = invoke(std::move(helper_args), {});
    if (compiled != 0) {
      events.error("compile_failed", "Java compilation failed", compiled);
      return compiled;
    }
    artifacts = class_artifacts(classes.get(), session.deadline);
    if (value.is_compile()) {
      for (std::size_t index = 0; index < artifacts.size(); ++index) {
        require_deadline(session.deadline);
        const auto& member = artifacts[index];
        events.artifact("classes/" + member.path, member.size, member.hash,
                        "class-" + std::to_string(index + 1));
      }
      require_deadline(session.deadline);
      events.done(0);
      return 0;
    }
    main = main_class(session.output.get(), "classes/.qfli-main");
    class_root = value.output_dir + "/classes";
  } else {
    helper_args.insert(helper_args.end(), {"class-main", value.project_root, value.entry,
                                          value.output_dir + "/.qfli-main"});
    const int inspected = invoke(std::move(helper_args), {});
    if (inspected != 0) {
      events.error("bad_request", "Invalid Java class input", inspected);
      return inspected;
    }
    main = main_class(session.output.get(), ".qfli-main");
    std::string binary_path = main;
    std::replace(binary_path.begin(), binary_path.end(), '.', '/');
    binary_path += ".class";
    if (value.entry != binary_path && !has_suffix(value.entry, "/" + binary_path))
      throw RequestSemanticError("Class identity does not match entry", "bad_request");
    const auto prefix = value.entry.substr(0, value.entry.size() - binary_path.size());
    class_root = value.project_root;
    if (!prefix.empty()) class_root += "/" + prefix.substr(0, prefix.size() - 1);
  }
  java.insert(java.end(), {"-cp", session.classpath(class_root), main});
  java.insert(java.end(), value.argv.begin(), value.argv.end());
  const int result = invoke(std::move(java), input);
  require_deadline(session.deadline);
  events.done(result);
  return result;
}

}  // namespace qfli::toolchain

int main(int argc, char** argv) {
  using namespace qfli::toolchain;
  ::signal(SIGPIPE, SIG_IGN);
  TrustedRequest request;
  try {
    if (argc != 3 || std::string_view(argv[1]) != "--qfli-request")
      throw RequestRejected();
    request = parse_trusted_request(read_owned_request(argv[2]));
  } catch (...) {
    try { write_all(STDERR_FILENO, kRequestRejectedDiagnostic); } catch (...) {}
    return 2;
  }
  EventWriter events(request.session_id);
  try {
    events.accepted(request.lease);
    return execute_request(request, events);
  } catch (const RequestSemanticError& failure) {
    const int code = failure.code() == "timeout" ? 124 : 1;
    try {
      events.finish_streams();
      events.error(failure.code(), failure.what(), code);
    } catch (...) { return 1; }
    return code;
  } catch (const OutputLimitError&) {
    try {
      events.finish_streams();
      events.error("output_limit", "Java protocol output exceeded its budget", 1);
    } catch (...) {}
    return 1;
  } catch (const ChildSignal& failure) {
    try {
      events.finish_streams();
      events.error("run_failed", "Java child terminated by a signal", failure.exit_code);
    } catch (...) { return 1; }
    return failure.exit_code;
  } catch (const IoError&) {
    try {
      events.finish_streams();
      events.error("payload_integrity", "Java session file or stream failed", 1);
    } catch (...) {}
    return 1;
  } catch (...) {
    try {
      events.finish_streams();
      events.error("internal", "Java toolchain failed", 1);
    } catch (...) {}
    return 1;
  }
}
