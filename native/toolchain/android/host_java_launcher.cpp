// Hosted-only stand-in for the installed OpenJDK executable used by the real driver.
// Compile as a sibling named libqfli_java.so with both required macros, for example:
//   -DQFLI_HOSTED_TEST_BUILD -DQFLI_TEST_JAVA=\"/usr/bin/java\"
// The production driver has no runtime launcher override.
#ifndef QFLI_HOSTED_TEST_BUILD
#error "host_java_launcher.cpp is only for hosted black-box tests"
#endif
#ifndef QFLI_TEST_JAVA
#error "Define QFLI_TEST_JAVA to the absolute host Java executable"
#endif

#include <unistd.h>

namespace {
constexpr char kJavaExecutable[] = QFLI_TEST_JAVA;
constexpr char kExecFailure[] = "qfli hosted Java launcher: execv failed\n";
}

int main(int, char** argv) {
  if (argv == nullptr || argv[0] == nullptr) return 126;
  // Keep every JVM option and application argument supplied by the driver.
  argv[0] = const_cast<char*>(kJavaExecutable);
  ::execv(kJavaExecutable, argv);
  (void)::write(STDERR_FILENO, kExecFailure, sizeof(kExecFailure) - 1);
  return 127;
}
