#include <cerrno>
#include <cstring>
#include <dlfcn.h>
#include <fcntl.h>
#include <string>
#include <vector>
#include "jdk_process_control.h"
#include "napi/native_api.h"

namespace {

bool ReadString(napi_env env, napi_value value, std::string& result) {
    size_t length;
    if (napi_get_value_string_utf8(env, value, nullptr, 0, &length) != napi_ok) return false;
    result.resize(length + 1);
    if (napi_get_value_string_utf8(env, value, &result[0], result.size(), &length) != napi_ok) return false;
    result.resize(length);
    return result.find('\0') == std::string::npos;
}

napi_value Error(napi_env env, const char* operation) {
    std::string message = std::string(operation) + ": " + std::strerror(errno);
    napi_throw_error(env, "JDK_PROCESS", message.c_str());
    return nullptr;
}

using Launch = int (*)(int, char**, int, const char**, int, const char**,
    const char*, const char*, const char*, const char*, unsigned char,
    unsigned char, unsigned char, int);

struct Invocation {
    const std::vector<std::string>& paths;
    std::vector<std::string>& arguments;
};

// The private supervisor releases this fresh worker only after checked native
// setup. No ArkTS/Flutter/NAPI API is called in the supervisor or JVM worker.
int RunChild(void* context) {
    auto& invocation = *static_cast<Invocation*>(context);
    const auto& paths = invocation.paths;
    auto& arguments = invocation.arguments;
    std::string temp = paths[0] + "/tmp";
    if (setenv("JAVA_HOME", paths[0].c_str(), 1) != 0 ||
        setenv("QFLI_JAVA_HOME", paths[0].c_str(), 1) != 0 ||
        setenv("QFLI_NATIVE_LIBRARY_DIR", paths[1].c_str(), 1) != 0 ||
        setenv("LD_LIBRARY_PATH", paths[1].c_str(), 1) != 0 ||
        setenv("TMPDIR", temp.c_str(), 1) != 0) {
        dprintf(STDERR_FILENO, "JDK environment: %s\n", std::strerror(errno));
        _exit(125);
    }
    for (const char* library : {"libffi.so", "libjvm.so", "libjava.so", "libjli.so"}) {
        std::string path = paths[1] + "/" + library;
        if (!dlopen(path.c_str(), RTLD_NOW | RTLD_GLOBAL)) {
            dprintf(STDERR_FILENO, "JDK load %s: %s\n", library, dlerror());
            _exit(125);
        }
    }
    auto launch = reinterpret_cast<Launch>(dlsym(RTLD_DEFAULT, "JLI_Launch"));
    if (!launch) {
        dprintf(STDERR_FILENO, "JDK launcher: %s\n", dlerror());
        _exit(125);
    }
    std::vector<char*> argv;
    for (auto& argument : arguments) argv.push_back(&argument[0]);
    argv.push_back(nullptr);
    int code = launch(arguments.size(), argv.data(), 0, nullptr, 0, nullptr,
        "17.0.20", "17.0.20", "java", "java", false, true, false, 0);
    fflush(nullptr);
    _exit(code);
}

napi_value Start(napi_env env, napi_callback_info info) {
    size_t count = 7;
    napi_value args[7];
    napi_get_cb_info(env, info, &count, args, nullptr, nullptr);
    std::vector<std::string> paths(6);
    if (count != 7) {
        napi_throw_type_error(env, "JDK_PROCESS", "Expected JDK paths and arguments");
        return nullptr;
    }
    for (size_t i = 0; i < paths.size(); ++i) {
        if (!ReadString(env, args[i], paths[i])) {
            napi_throw_type_error(env, "JDK_PROCESS", "Invalid JDK path");
            return nullptr;
        }
    }
    uint32_t length;
    if (napi_get_array_length(env, args[6], &length) != napi_ok || length == 0) {
        napi_throw_type_error(env, "JDK_PROCESS", "Invalid JDK arguments");
        return nullptr;
    }
    std::vector<std::string> arguments(length);
    for (uint32_t i = 0; i < length; ++i) {
        napi_value value;
        napi_get_element(env, args[6], i, &value);
        if (!ReadString(env, value, arguments[i])) {
            napi_throw_type_error(env, "JDK_PROCESS", "Invalid JDK argument");
            return nullptr;
        }
    }
    int input = open(paths[3].c_str(), O_RDONLY | O_CLOEXEC);
    int output = open(paths[4].c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    int error = open(paths[5].c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    if (input < 0 || output < 0 || error < 0) {
        int saved = errno;
        if (input >= 0) close(input);
        if (output >= 0) close(output);
        if (error >= 0) close(error);
        errno = saved;
        return Error(env, "JDK streams");
    }
    Invocation invocation{paths, arguments};
    qfli::jdk_process::StartOptions options;
    options.cwd = paths[2].c_str();
    options.input = input;
    options.output = output;
    options.error = error;
    auto started = qfli::jdk_process::Start(options, RunChild, &invocation);
    close(input); close(output); close(error);
    if (started.error != 0) { errno = started.error; return Error(env, "JDK start"); }
    napi_value result;
    napi_create_int32(env, started.handle, &result);
    return result;
}

bool HandleNumber(napi_env env, napi_callback_info info, double& handle) {
    size_t count = 1;
    napi_value value;
    // Do not use napi_get_value_int32: it coerces fractions/wrapped integers
    // before ownership lookup. The NAPI-free boundary checks this exact double.
    if (napi_get_cb_info(env, info, &count, &value, nullptr, nullptr) != napi_ok ||
        count != 1 || napi_get_value_double(env, value, &handle) != napi_ok) {
        napi_throw_type_error(env, "JDK_PROCESS", "Invalid JDK process handle");
        return false;
    }
    return true;
}

napi_value Poll(napi_env env, napi_callback_info info) {
    double handle;
    if (!HandleNumber(env, info, handle)) return nullptr;
    auto polled = qfli::jdk_process::Poll(handle);
    if (polled.state == qfli::jdk_process::PollState::Error) {
        errno = polled.error;
        return Error(env, "JDK poll");
    }
    napi_value value;
    if (polled.state == qfli::jdk_process::PollState::Pending) napi_get_null(env, &value);
    else napi_create_int32(env, polled.exitCode, &value);
    return value;
}

napi_value Cancel(napi_env env, napi_callback_info info) {
    double handle;
    if (!HandleNumber(env, info, handle)) return nullptr;
    int error = qfli::jdk_process::Cancel(handle);
    if (error != 0) { errno = error; return Error(env, "JDK cancel"); }
    napi_value value;
    napi_get_undefined(env, &value);
    return value;
}
}

void RegisterJdkProcesses(napi_env env, napi_value exports) {
    napi_property_descriptor properties[] = {
        {"startJava", nullptr, Start, nullptr, nullptr, nullptr, napi_default, nullptr},
        {"pollJava", nullptr, Poll, nullptr, nullptr, nullptr, napi_default, nullptr},
        {"cancelJava", nullptr, Cancel, nullptr, nullptr, nullptr, napi_default, nullptr},
    };
    napi_define_properties(env, exports, 3, properties);
}
