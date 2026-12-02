# Java Cross-App Toolchain Research

Date: 2026-12-02  
Task: `.trellis/tasks/12-02-product-rollout`  
Upstream contract: Section 4 of `.trellis/tasks/12-02-cross-app-toolchains/prd.md`  
Source checkout reviewed: `qflistudio-java`, HEAD `3351b62cb6385340d69702e83bc1d0efe283f2a5`

## Scope and implementation gate

This note researches the Java Android toolchain package and the existing OHOS receiver. Section 4 of the upstream PRD permits Android packaging research before contract freeze. Do not change code, modules, or workflows until `w6D:p1` sends the explicit contract-freeze (`契约冻结`) notification.

The upstream file `.trellis/tasks/12-02-cross-app-toolchains/design.md` did not exist when reviewed. This research does not define package metadata, signing, or process invocation contracts.

## Android toolchain findings

### Product identity

- The OHOS application bundle name is `com.azurekiln.qfli.java` (`ohos/AppScope/app.json5:2-8`).
- Applying the upstream PRD §1.1 suffix rule gives the candidate extension ID `com.azurekiln.qfli.java.toolchain`.
- The Android editor application ID is `com.azurekiln.qfli.jvmx` (`android/app/build.gradle.kts:22-33`).
- `QFLIJVMX` is the Java language editor, not the main application `com.azurekiln.qflistudio`.
- The signing-certificate comparison must follow the frozen main-app contract. Do not infer the main-app identity from the `jvmx` suffix.

### Native OpenJDK inputs and paths

- Android native builds target `arm64-v8a` and `x86_64` (`.github/workflows/native-build.yml:18-28,53-64`).
- The recipe builds OpenJDK `17.0.20` for Android API 28 or newer (`native/openjdk/android/README.md:1-7`).
- The Android app ABI filters list the same two architectures (`android/app/build.gradle.kts:27-33`).
- The native build produces `java`, `javac`, `jar`, `javap`, and `jshell` (`native/openjdk/ci/package.sh:8-12`, `native/openjdk/android/build.sh`).
- `native/openjdk/stage.ps1:18-46` checks Android ELF machine identity, 16 KiB LOAD alignment, and offset congruence.
- `native/openjdk/android/build.sh:137-157` sets 16384-byte page alignment for the spawn library and OpenJDK links.
- Stage renames `bin/java` and `bin/javac` to `libqfli_java.so` and `libqfli_javac.so` (`native/openjdk/stage.ps1:67-69`).
- Stage places runtime libraries in `native/build/android/jniLibs/<ABI>/` (`native/openjdk/stage.ps1:58-83`).
- Stage places configuration, JDK modules, legal files, and `release` in `native/build/android/assets/jdk-<ABI>.zip`, then creates the matching `.json` layout manifest (`native/openjdk/stage.ps1:84-107`).
- The layout manifest has `version: 1`, a content ID, and library mappings (`native/openjdk/stage.ps1:95-107`).
- The native workflow uploads `native-android-<ABI>-<SHA>` with image, staged inputs, `SHA256SUMS`, and `provenance.json`; artifact retention is 14 days (`.github/workflows/native-build.yml:98-107`, `native/openjdk/ci/package.sh:18-30,44-55`).
- The native workflow currently watches only `native/openjdk/**` and itself (`.github/workflows/native-build.yml:4-12`). A new extension module will need explicit PR CI after freeze.

### Current Android installation

- Gradle adds the staged native and data directories as `jniLibs` and assets (`android/app/build.gradle.kts:36-39`).
- Gradle enables `jniLibs.useLegacyPackaging = true` (`android/app/build.gradle.kts:41-45`).
- `JdkRuntime.prepare()` reads `libqfli_java.so` and `libqfli_javac.so` from `context.applicationInfo.nativeLibraryDir` and checks the ELF ABI (`android/app/src/main/kotlin/com/example/qflistudio/c/JdkRuntime.kt:10-28`).
- The same method reads `assets/jdk-<ABI>.json`, extracts `jdk-<ABI>.zip` to private `files/usr`, and uses the content ID to decide whether extraction is needed (`JdkRuntime.kt:29-68`).
- The Java runtime supplies `JAVA_HOME`, `QFLI_JAVA_HOME`, temporary-directory settings, and the library path to launched processes (`lib/mobile_jdk.dart:32-49`).
- The built-in terminal currently delegates only simple `javac` and `java` commands to the Java runner (`lib/main.dart:56-87`).

The extension APK can reuse the current arm64/x86_64 Native OpenJDK inputs. The frozen contract must define command mappings, native-library layout, asset-version metadata, and the runner API. The existing stage names only `libqfli_java.so` and `libqfli_javac.so`. Other executable files need a frozen mapping to `lib<command>.so`. Do not modify staging before freeze.

## Android extension-package constraints

Upstream PRD §1.1 defines a pure Android module without Flutter, launcher icon, or permissions. It requires `<meta-data>` for protocol version, language, toolchain version, actions, command map, and asset version. The main app discovers the package through `PackageManager` and starts commands from its native-library directory.

After freeze, implementation and CI must cover:

1. Use the frozen package ID. The candidate `com.azurekiln.qfli.java.toolchain` derives from the OHOS bundle-name suffix `java`.
2. Omit `MAIN` / `LAUNCHER` activities and permissions.
3. Inspect the merged manifest and remove dependency-provided permissions with `tools:node="remove"`.
4. Add the extension package to the main app `<queries>`. Apply the frozen release-certificate matching rule.
5. Put command ELF files in ABI-specific `jniLibs` and launch them from the installed `nativeLibraryDir`. Preserve names required by ELF dependencies.
6. Put JDK data in assets and extract it to the private app directory based on frozen version or content-ID metadata.
7. Keep command names, executable names, and metadata command entries one-to-one.
8. Check every ARM64 and x86_64 ELF for 16 KiB LOAD alignment.
9. Keep keys out of build outputs. Verify production certificate matching through the central signing flow and hosted CI.

## Existing OHOS `qfli-interop/1` receiver

### Entry points and identity

- The Entry module declares `InteropAbility` and `InteropBackgroundAbility` with different Want actions (`ohos/entry/src/main/module.json5:41-75`).
- The foreground action is `action.system.qfli.interop.request`. The background action is `action.system.qfli.interop.background.request`.
- The receiver exports `PROTOCOL = 'qfli-interop/1'` and `LANGUAGE = 'java'`. It accepts only caller `com.azurekiln.qflistudio` (`ohos/entry/src/main/ets/interop/InteropReceiver.ets:23-38`).
- Requests support `compile`, `run`, and `analyze`. The timeout range is 1–120 seconds, and stdin is limited to 4 KiB (`InteropReceiver.ets:39-49,147-205`).
- The receiver validates session, token, caller, language, action, entry path, and payload URI. It copies the granted ZIP into its cache and validates each extracted path again (`InteropReceiver.ets:147-217,226-300`).

### Toolchain reuse and response behavior

- `JavaBridge.prepareJdk()` serves both the in-app editor and cross-app receiver. Both paths share one extraction cache (`ohos/entry/src/main/ets/entryability/JavaBridge.ets:39-95`).
- The Java runner uses the same JDK to compile all Java sources and then run the entry class (`ohos/entry/src/main/ets/interop/InteropReceiver.ets:360-480`).
- The OHOS native API supplies `startJava`, `pollJava`, and `cancelJava` (`JavaBridge.ets:97-115`).
- The foreground receiver aggregates javac and Java output and sends one final event. It avoids returning foreground to the caller between Want events, which would prevent later events from being delivered (`InteropReceiver.ets:355-370,438-520`).
- The foreground ability stays visible during the run, sends the response, and terminates afterward (`ohos/entry/src/main/ets/interop/InteropAbility.ets:1-7,94-120`).
- A separate background runner uses common-event streaming and cancellation (`ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets:1-25`). New languages must retain the protocol's caller, session-token, payload-validation, and cancellation semantics.
- Keep the OHOS profile bundle name `com.azurekiln.qfli.java` (`ohos/AppScope/app.json5:2-8`).

Java OHOS integration should reuse `InteropAbility`, `InteropReceiver`, and `prepareJdk()` rather than add another Java receiver. Wait for the main app to define capability metadata, action semantics, and protocol compatibility before implementation.

## Questions for contract freeze

1. What are the metadata field names, schema version, toolchain version, and asset version?
2. Does the Java command table include `java`, `javac`, `jar`, `javap`, and `jshell`? How do `java` and `javac` arguments and environment map to the process API?
3. Does `compile` only return an exit status, or preserve class output for a later `run`? The current OHOS compile path cleans the session directory.
4. How do launch failures, user cancellation, and process-tree reaping map to response events? How does the terminal pass stdin, stdout, and stderr?
5. Does certificate matching compare the main app `com.azurekiln.qflistudio` with the extension certificate? What is the debug-build rule?
6. What artifact name, glob, and files does `androidToolchain` use? How does the central repository sign and verify it?
7. Does OHOS keep `qfli-interop/1`? Which capability fields are added, and is a protocol version change required?
8. Which layer handles package visibility, version changes, missing-package prompts, and install links?

## Suggested GitHub Actions acceptance after freeze

- Run the existing Native OpenJDK Android ARM64 and x86_64 jobs. Check run SHA, provenance, 16 KiB ELF properties, and staged inputs.
- Add an extension-package job that uploads unsigned, ABI-specific APKs. Use `aapt2 dump badging` to check for launcher activities and permissions.
- On a hosted x86_64 Android emulator, install the main app and extension. Run a `javac` / `java` Hello World case and check terminal output, exit status, and cancellation.
- Add host tests for package metadata, command mappings, asset version, package visibility, certificate rejection, and ABI matching.
- Update `interop-check.yml` PR paths and production-source tests for OHOS multi-language capabilities and path validation.
- Use the hosted app-package job to inspect the Java HAP bundle name and ABI. Keep real cross-app OHOS Want tests separate from CI evidence.
- Route code and workflow changes through a PR. Merge only after all PR checks succeed.

No local build, test, analyzer, linter, formatter, syntax check, installation, download, WSL, or device command was run for this research.
