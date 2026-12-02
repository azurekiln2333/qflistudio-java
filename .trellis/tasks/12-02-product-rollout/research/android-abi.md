# Android release ABI and PR CI evidence

Observation cutoff: 2026-12-02 04:44 UTC. This record covers read-only GitHub
workflow/job metadata, hosted job logs, and pinned Flutter Gradle source. No
workflow was triggered or cancelled. No artifact payload was downloaded. No
local build, test, analyzer, or Git write occurred.

## PR and current CI state

PR #1 is open against `main`:
`https://github.com/azurekiln2333/qflistudio-java/pull/1`.
Latest observed PR head: `d40b6bf80bfc4898413d08fa4c0c1585c8804d6a`.
At the cutoff, these workflow runs were queued:

| Workflow | Run | Source SHA | Observation |
| --- | ---: | --- | --- |
| Cloud checks | `46809902596` | `d40b6bf80bfc4898413d08fa4c0c1585c8804d6a` | Queued |
| Application packages | `46809903016` | `d40b6bf80bfc4898413d08fa4c0c1585c8804d6a` | Queued |
| Native OpenJDK | `46809902586` | `d40b6bf80bfc4898413d08fa4c0c1585c8804d6a` | Target selection succeeded; four native matrix jobs queued |

No result is inferred for the current queued runs.

## Pinned Flutter Gradle source explains ARMv7 injection

Flutter-OH pin: `adaf911c35c9136a7d18fc424d714c9ec7724e60`.

- [`FlutterPlugin.kt`](https://gitcode.com/openharmony-tpc/flutter_flutter/blob/adaf911c35c9136a7d18fc424d714c9ec7724e60/packages/flutter_tools/gradle/src/main/kotlin/FlutterPlugin.kt)
- [`FlutterPluginConstants.kt`](https://gitcode.com/openharmony-tpc/flutter_flutter/blob/adaf911c35c9136a7d18fc424d714c9ec7724e60/packages/flutter_tools/gradle/src/main/kotlin/FlutterPluginConstants.kt)

The read-only GitCode contents API returned these lines from the pinned files:

| File and lines | Behavior |
| --- | --- |
| `FlutterPlugin.kt:139-145` | The plugin separates split-per-ABI builds from the single/fat APK path. |
| `FlutterPlugin.kt:169-177` | Unless ABI filtering is disabled, it loops through every Android build type, clears each `buildType.ndk.abiFilters`, then repopulates filters from every `DEFAULT_PLATFORMS` entry. It does not use the CLI `--target-platform` list to limit these Gradle package filters. |
| `FlutterPluginConstants.kt:16-18` | Maps Flutter ARM32 to `armeabi-v7a`, ARM64 to `arm64-v8a`, and x86_64 to `x86_64`. |
| `FlutterPluginConstants.kt:25-30` | Maps Flutter platform names to those ABI names. |
| `FlutterPluginConstants.kt:46-51` | `DEFAULT_PLATFORMS` contains ARM32, ARM64 and x86_64. |

The previous `android/app/build.gradle.kts` configured only
`defaultConfig.ndk.abiFilters`. The pinned Flutter plugin separately populated
the release build type with all three defaults. This explains why a Flutter
command specifying `--target-platform android-arm64,android-x64` still packaged
`armeabi-v7a`.

## Minimal fix and unchanged strict gate

Commit `2e0259dcae9f2febb5cf1cf301474fa0ba6acc2a`
(`fix(android): enforce supported release ABI filters`) adds a release
build-type `ndk` block that clears the filters and sets `arm64-v8a` plus
`x86_64`.

The fix retains the defaultConfig two-ABI list, application ID
`com.azurekiln.qfli.jvmx`, debug release signing, and
`jniLibs.keepDebugSymbols += "**/*.so"`.

The package helper continues to define exactly
`ANDROID_ABIS = ('arm64-v8a', 'x86_64')`. Its mobile inspector requires actual
APK ABI coverage to equal that set and compares packaged native libraries,
manifests and data archives with hashes saved from verified native inputs. The
change does not accept ARMv7, remove extra entries after packaging, or waive
any hash comparison.

## Completed Android failures before the correction

- Application packages run `46787148363`, SHA
  `6493c61e54c1a9e24d413eccd0ec14ea840dc8c3`, Android job `143140014392`:
  Flutter built the APK with the requested two target platforms, then strict
  inspection found `[arm64-v8a, armeabi-v7a, x86_64]` instead of the expected
  two ABIs. No accepted Android package was uploaded.
- Application packages run `46789613114`, SHA
  `fee68595eeb2f12fcaa218c854c494b02ea5b769`, Android job `143150245173`:
  the APK built (252.7 MB), then strict inspection rejected the same extra
  ARMv7 ABI. No accepted Android package was uploaded.
- In run `46789613114`, iOS job `143150245240`, Linux `143150245137`, Windows
  `143150245186`, macOS `143150245128`, and OHOS `143150245116` succeeded.
  The OHOS job used the prior HAP-only implementation. These jobs do not change
  the failed overall workflow result and do not validate a later APP path.

## Successful hosted Android inspection after the correction

Application packages run `46798661091`, full source SHA
`ad8c9dd084d3baf42898cb61932862d0909fc055`, completed successfully. Android
job `143183776207` completed success after running Flutter with
`--target-platform android-arm64,android-x64`, building the release APK, and
passing the package helper. The helper source at that revision still enforces
exact two-ABI coverage and saved native SHA-256 comparisons. The accepted
artifact upload after inspection is supporting evidence that the strict check
completed successfully.

- Artifact name: `packages-android-6e092a92edeeed58ec6ec932ef03f98b7b2a570e-1`
- Artifact ID: `15567036862`
- Artifact-envelope digest: `sha256:b776545dab05f102ecd837f966b2e3c60d14d2e5576335c6fd1e48fe5fc175ba`
- Requested retention: 14 days

That digest is for the uploaded artifact envelope, not the individual APK.
The package job at `ad8c9dd...` predates importing the standalone Android
application-ID verifier into the package helper. It does not verify that
separate identity contract.

The next package run, `46806983384` at
`01b70ab4cea6b21ae76c205d8eb84ba9778e687f`, had Android job `143207465294`
complete successfully. This is a completed Android package result for that
exact source SHA. The run was later cancelled as a whole when newer source
arrived; do not transfer its result to later heads. Its Android artifact is
listed in that run's GitHub artifact metadata.

## OHOS HAP versus HAP+APP evidence

Application packages run `46798661091`, SHA `ad8c9dd...`, OHOS job
`143183776258` completed successfully for the HAP-only implementation present
at that revision. The log shows `flutter build hap`, Hvigor `assembleHap`, and
an unsigned `entry-default-unsigned.hap`. Accepted artifact:

- `packages-ohos-6e092a92edeeed58ec6ec932ef03f98b7b2a570e-1`
- Artifact ID `15565219236`
- Artifact-envelope digest
  `sha256:6305253c199a182c4a31d9b5018a13139f594d32327deed53bcffc5a1b6d9ff2`

This is HAP-only evidence. The pinned helper at `ad8c9dd...` has no `assembleApp`
helper or APP inspection path. Do not describe this as HAP+APP acceptance.

The HAP+APP implementation appears in later source
`01b70ab4cea6b21ae76c205d8eb84ba9778e687f`. Application packages run
`46806983384`, OHOS job `143207465399`, was cancelled during `setup-flutter`.
The hosted log shows `The operation was cancelled` before HAP or APP compilation.
The diagnostic artifact is not a package artifact. No HAP+APP build or package
inspection was completed at that revision. The later run was cancelled overall.

## Cloud checks failures

Cloud checks run `46789613040`, full SHA
`fee68595eeb2f12fcaa218c854c494b02ea5b769`, concluded failure:

- Workflow/package contracts job `143148400287`: success.
- Flutter analysis job `143148399926`: success.
- Flutter tests job `143148400411`: failure in the full suite. Hosted output
  showed multiple assertion, fixture/setup and timeout failures across Java
tool-grid, Java web runner, debugger, Java EE pack and startup tests.

Cloud checks run `46798660980`, full SHA
`ad8c9dd084d3baf42898cb61932862d0909fc055`, concluded failure:

- Flutter analysis job `143183075613`: success.
- Workflow/package contracts job `143183075849`: failure.
- Flutter tests job `143183075887`: failure.

The last two failure roots were not established by the available read-only
checks; no cause is inferred. A source job at superseded SHA `01b70ab...` also
reported failure before its workflow run was cancelled. It does not establish a
current-head result.

## Baseline53 remains failed evidence

The manual comparison is workflow `flutter-baseline.yml`, run `46006598973`,
harness SHA `ee89d2c18a5ec8f564f92ec49c430011f727658a`. Current job
`140531210065` and old-source retry job `140556550860` both concluded failure
and reported the same 53 suite/name pairs, per
`.trellis/tasks/11-26-github-cloud-migration/cloud-remediation.md:148-154`.
This is an old-source/current-environment reproduction, not a pristine
historical baseline and not a passing suite. Do not count the 53 failures as
current passes or use them to waive new regressions. No baseline rerun occurred.

## Acceptance and evidence limits

- Latest observed PR head: `d40b6bf80bfc4898413d08fa4c0c1585c8804d6a`.
  Its Cloud checks and Application packages runs were queued at the last
  successful metadata query. No current-head conclusion is recorded.
- The Android strict package inspection passed at `ad8c9dd...` and later at
  `01b70ab...`, each only for its own full SHA.
- No successful HAP+APP package run was observed. The HAP-only package pass at
  `ad8c9dd...` and cancelled HAP+APP job at `01b70ab...` remain distinct.
- GitHub metadata/log results are read-only observations. No artifact payload
  was downloaded.
- Retain the exact two-ABI expectation and saved native hashes. Treat OHOS
  HAP+APP acceptance as pending until a non-cancelled job at an exact source
  SHA builds and inspects both packages.
