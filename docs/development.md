# QFLIJVMX development notes

[English README](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

QFLIJVMX is an offline Java editor.
It compiles source with `javac`.
It runs programs with `java`.
The shared `qfli_studio_core` package supplies the interface.

## Features

- A file tree and syntax highlighting.
- Empty and Java project templates.
- Compilation of every project `.java` file.
- Local JAR dependencies under `lib/` and `libs/`.
- Standard input from `input.txt` at the project root.
- Compiler diagnostics and program output in the terminal.
- Compiler checks of unsaved buffers, with diagnostic locations in the editor.
  Analysis does not write source files or run user programs.
- A separate local JDI debugger page with breakpoints, stepping, stack frames and locals.
  That page reads saved files only.
- Built-in terminal commands for `javac` and `java` through the same JDK.
- Nine Java tool cards and nine shared tool cards directly on the tools page.
- 280 Java topics from the shared content package.
- These features need no internet connection.
  JDI uses a local loopback connection.
  The native OHOS entry rejects remote routes.

## Repository layout

This app is an independent repository.
Check out the shared core beside it.

```text
checkout-parent/
  qflistudio-core/
  qflistudio-java/
```

`pubspec.yaml` references the core through a path dependency.
The editor override is `../qflistudio-core/vendor/re_editor`.
The terminal override is `../qflistudio-core/vendor/xterm`.
Both overrides belong in the application manifest.

## Setup

The project requires Dart `^3.11.5`.
GitHub Actions installs the pinned SDK.
Use the local checkout only for source editing and Git inspection.
Do not build, test, install dependencies, download artifacts or start WSL locally.
See [AGENTS.md](../AGENTS.md) for the complete policy.

## Desktop JDK

Windows, Linux and macOS use the host JDK.
The app searches in this order:

1. `QFLI_JAVA_HOME`
2. `JAVA_HOME`
3. Directories on `PATH`

Set either environment variable to the JDK root.
Its `bin/` directory must contain both `javac` and `java`.
Alternatively, add that `bin/` directory to `PATH`.
Compilation uses `--release 17`.
JDK 17 is recommended.
A pass on a newer host JDK does not establish a target-device pass.

## Multiple sources, JARs and input

The compiler collects project `.java` files recursively.
It skips directories whose names begin with a dot and the `build` directory.
The app collects JARs recursively under `lib/` and `libs/`.
It determines the entry class from the selected file.
It reads the package name from source.
The compiler writes its output to a temporary directory.
The app removes that directory after the run.
The default compile timeout is 60 seconds.
The default compiler-output limit is 512 KiB.

Write standard input to `input.txt` at the project root.
The app does not download dependencies.

## Mobile native JDK

Android and HarmonyOS packages can bundle OpenJDK 17.0.20.
Android uses HotSpot server.
HarmonyOS uses the Zero interpreter.
The image ABI must match the target device.
The app reports the JDK as available only after real version probes pass.

Hosted workflows build the platform images.
Packaging verifies the native inputs before producing application packages.
The following build recipes are for hosted runners only.

- [Native JDK overview](../native/openjdk/README.md)
- [Android build recipe](../native/openjdk/android/README.md)
- [HarmonyOS build recipe](../native/openjdk/ohos/README.md)

## Checks and tests

Run all analysis and tests through GitHub Actions.
Read results through the GitHub API and retain artifacts on GitHub.
Host tests do not establish device behavior.
Device acceptance entry points remain as source, but no device acceptance
was performed in this migration.

## Cloud delivery

Workflows live under [`.github/workflows`](../.github/workflows).
Hosted runners produce native and Flutter intermediates.
Packages must include checksums and provenance.
The following table preserves the package proposal in the 2026-11-27 README
snapshot at revision `e38420d`.

| Platform | Package contract | Signing state |
| --- | --- | --- |
| Windows | ZIP and EXE | Unsigned |
| Linux | tar.gz and deb | Unsigned |
| macOS | Universal DMG | Ad hoc |
| iOS | IPA | Unsigned |
| Android | Universal APK for three ABIs | Debug |
| OHOS | arm64 HAP | Unsigned |

That README snapshot listed three Android ABIs and missing armeabi-v7a inputs.
On 2026-12-02, the approved Android package scope changed to arm64-v8a and x86_64.
On 2026-12-02, prerelease `native-build-inputs-v1` was the only published release.
The prerelease, dated 2026-11-16, contains source and dependency archives,
provenance, and SHA-256 checksums.
It contains no application installers.
The 2026-11-27 README listed six-platform installer acceptance as incomplete.
Unsigned output does not establish production installation readiness.
The private [qflistudio-release](https://github.com/azurekiln2333/qflistudio-release)
repository owns production signing.
Workflows record artifact retention; regenerate expired outputs on hosted runners.
See the [cloud evidence](../.trellis/tasks/11-26-github-cloud-migration/cloud-evidence.md)
for observed revisions, runs and limitations.

## Java EE environment

The tools page includes `JavaEE 环境`. It inspects dependency packs and project
configuration. It can create a basic project.

| Profile | Offline runtime dependencies |
| --- | --- |
| `javaee8` | Tomcat 9, Servlet, JSP, EL and JSTL |
| `spring-boot` | Spring Boot 3, Spring MVC and JSON |

Hosted workflows download dependencies from the lock files and verify the
offline packs.

The runtime downloads no dependencies. Use the editor's Run button to start
the project. Use Stop to end the service. Services bind only to `127.0.0.1`.

Boot projects can opt into JDBC and MyBatis. Basic projects leave database
dependencies disabled. qflisql owns the database.
The 2026-11-27 README listed JDBC integration as pending.

This environment covers Servlet and JSP.
The 2026-11-27 README reported no full platform certification.
It listed real HTTP acceptance and OHOS device acceptance as pending.

## Verification scope

These results cover the source at the recorded dates.
Validate later revisions again on their target platforms.

| Date | Target | Result |
| --- | --- | --- |
| 2026-10-22 | WSL, OpenJDK 17.0.20.1 | 280/280 primary programs passed. |
| 2026-10-22 | App test host | 235 tests passed. Static analysis reported no issues. |
| 2026-10-22 | HarmonyOS 7.0.0.107, API 26, x86_64 | 280/280 primary programs passed. All 26 diagnostics checks and 16 debugger checks passed. |
| 2026-09-30 | OpenHarmony 6.1.1.125, API 24, x86_64 | All eight in-app JDK checks passed. |
| 2026-10-02 | Android, API 37, x86_64, 16 KiB pages | All eight in-app JDK checks passed. |

## Acceptance items listed on 2026-11-27

The following items come from the README snapshot at revision `e38420d`.

- Device acceptance of the shared-editor debugger in this app remained pending.
- Complete acceptance of the exercise answers remained pending.
- Android and HarmonyOS ARM64 physical-device execution was unverified.
  Packaging success did not establish a device pass.
- Android API 28 execution was unverified.
- Java execution remains unavailable on iOS and Web.

## License

Maintained implementation contracts:

- [Mobile JDK](../.trellis/spec/backend/mobile-jdk.md)
- [Java analysis and debugging](../.trellis/spec/backend/java-analysis-debug.md)
- [Shared editor debugger](../.trellis/spec/backend/java-editor-debugger.md)
- [Java catalog](../.trellis/spec/backend/java-catalog-audit.md)
- [Java EE environment](../.trellis/spec/backend/javaee-environment.md)
- [Application packaging](../.trellis/spec/backend/app-package-ci.md)

This project is licensed under the [GNU General Public License v3.0](../LICENSE).
Third-party components retain their respective licenses.
