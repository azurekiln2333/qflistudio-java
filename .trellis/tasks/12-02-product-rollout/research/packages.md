# Package rollout research and implementation

Date: 2026-12-02. Owner: package peer w6P:p3.
Task: `.trellis/tasks/12-02-product-rollout`.

## Authorized behavior boundary

Extend the existing `tools/ci_app_package.py` build/inspect/collect path, not a
parallel uploader. Its packages directory becomes uploadable only after every
required format passes. Own the package helper/contracts, package-specific
helpers/tests, this research and `.github/release-artifacts.json`. Main
additionally authorized only the `jniLibs.keepDebugSymbols` change in
`android/app/build.gradle.kts`. Peer p5 alone writes workflows and the cloud
metadata collector. Main owns all Git writes and publication.

Preserve the core/SDK pins, native provenance, strict package hashes, licenses,
ELF checks and unsigned signing boundaries. Leave user `icon/`, other workers'
edits, native recipes, runtime bridges and other repositories intact. Local
work is source/Git/API/log reading and text editing only.

## Android gap and product decision

The existing release APK command is present. Gradle signs release with the
debug key and applicationId is `com.azurekiln.qfli.jvmx`. The gap was native
architecture support, not a missing APK command:

- `android/app/build.gradle.kts` filters arm64-v8a and x86_64.
- `native/openjdk/android/build.sh` accepts those two ABIs with separate
  dependency locks. No ARMv7 recipe or dependency lock is present.
- `native/openjdk/ci/common.sh`, the native workflow and
  `native/openjdk/stage.ps1` enumerate the same two ABIs. Staging parses ELF64.
- `tools/ci_native_inputs.py` maps machines 183/62 and accepts ELF64 only.
- `android/app/src/main/kotlin/com/example/qflistudio/c/JdkRuntime.kt` requires
  ELF class 2 and selects the data ABI from machines 183/62.
- The prior package helper deliberately blocked the required three-ABI APK.

The user explicitly approved a release APK for arm64-v8a and x86_64 in this
rollout. Three-ABI universal delivery is now follow-up work. The current helper
names the target `arm64-v8a-x86_64`, records supported architectures and the
follow-up, restores both ABIs from one successful native run and requires
exactly those ABIs in the package. It does not add unsupported ARMv7 inputs or
claim universal support.

Gradle previously preserved symbols only for `libqfli_*.so`, while the package
inspector compares every JDK `.so` against the saved verified hashes. The
user authorized `jniLibs.keepDebugSymbols += "**/*.so"` to retain original
bytes. No strip exception or hash-comparison waiver is introduced. Other
Gradle behavior remains unchanged.

### Explicit ARMv7 follow-up

A future task must review and deliver all of: ARMv7 OpenJDK target/VM recipe,
pinned 32-bit dependencies with legal/source provenance, ELF32 ARM staging and
16-KiB LOAD policy, native workflow/artifact/restore support, runtime launcher
selection and matching data ZIP/manifest, application ABI integration, hosted
native/package validation and matching device runtime evidence. A filter-only
change is not support. No such recipe is added in this rollout.

## Immutable historical hosted evidence

Observed through GitHub API/log output only. No artifact payload was downloaded.

Application packages run `46565590835`, source
`2bc9195021c8ba99de48e10f44e606379716ba4d`, overall `failure`:

- Android job `142363673876`: `failure`. Preflight explicitly names missing
  armeabi-v7a. No accepted Android package artifact exists. Diagnostic artifact
  `15447867011` is not an APK.
- OHOS job `142363673841`: `success`. The log reports
  `build/ohos/hap/entry-default-unsigned.hap` (156.0 MB). Existing inspection
  and package upload passed. This run has no APP output and does not validate
  the new HAP/APP implementation.
- Accepted HAP artifact name:
  `packages-ohos-2bc9195021c8ba99de48e10f44e606379716ba4d-1`.
  Artifact ID `15447882596`, API digest
  `sha256:22f5a54df1c4c0a65a585a4b4ec471cfaacb3682473236b3c7ec9315e4e7586b`,
  expiry `2026-12-15T03:07:51Z`. This is the artifact-envelope digest, not an
  individual HAP checksum.
- iOS, Linux, Windows and macOS package jobs: `success` at that source.

Historical ARMv7 failures remain failed evidence. The new product decision is
not a passing APK result. New helper regressions, a real APK, and a real HAP/APP
pair still require hosted checks at the newly published source SHA.

## OHOS build and discovery contract

The tracked profile has empty `signingConfigs` and no product signingConfig.
The fixed bundleName is `com.azurekiln.qfli.java`. Keep both unchanged.

The pinned Flutter SDK source at
`adaf911c35c9136a7d18fc424d714c9ec7724e60` exposes an `assembleApp` Hvigor
path in `packages/flutter_tools/lib/src/ohos/hvigor.dart`. It runs in the OHOS
project with product default, release buildMode, no daemon, Flutter target and
OHOS target-platform properties. Existing Flutter HAP preparation supplies
compiled AOT/assets, native/plugin inputs and OHPM resolution before APP
assembly. No second SDK or local installation is used.

The official OpenHarmony packing-tool source
`adapter/ohos/Compressor.java` shows APP assembly can replace `pack.info` in
inner HAPs. Whole-ZIP byte equality with the standalone HAP is therefore not a
payload-identity contract. Inspect each inner HAP independently using the saved
native hashes, then compare actual non-pack.info payload member hashes to the
standalone HAP. Reject wrong bundle identity, signatures, malformed/duplicate
archive members, wrong ABI/ELF and changed JDK/data bytes.

## Manifest interface

The approved schema is exactly schema 1, branch main, android/ohos workflow and
artifact selectors, Android files/applicationId, OHOS bundleName/hap/app.
Workflow filename is `app-package.yml`. Artifact selectors are
`packages-android-*` and `packages-ohos-*`, not diagnostic/intermediate names.
File globs remain `*.apk`, `*.hap` and `*.app` as specified by the source PRD.
The workflow upload preserves its packages/ directory and checksum/provenance
layout. The signing consumer must discover matching basenames recursively.

## Verification status

Current changes have source review only. No local build, test, analyzer,
formatter, syntax/content check, dependency/SDK install/restore, native tool,
WSL or artifact download was run. Main publishes each coherent unit through
PR review. Record actual hosted source-contract/package jobs, accepted package
checksums, native source run and signing limitations after their execution.
