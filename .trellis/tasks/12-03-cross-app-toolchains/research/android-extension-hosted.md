# Android extension hosted evidence

## Current receipt: development candidate succeeded

The Android extension passed hosted packaging and inspection at head
`cf4cb885d503ce66956892b70cd464103131d594`. This is a **development-only**
receipt, not runtime availability, production signing or release promotion.
The whole Application packages run completed successfully. All six platform
jobs and the supporting Cloud checks completed successfully at this head.

| Identity | Recorded value |
| --- | --- |
| Repository / PR | `azurekiln2333/qflistudio-java`, PR `2` |
| Application packages run / attempt | `47228075362` / `1` |
| Extension job | `144687728177`, `success`, completed `2026-12-03T23:33:46Z` |
| Source head | `cf4cb885d503ce66956892b70cd464103131d594` |
| Actual PR merge checkout | `536666a813c57f58fc3958ea04a73fc68fb9f905` |
| Merge base | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| Contract | Next amendment 5, `67b384e0be946af43796852ceb920f15ee0b5c42` |

Job evidence: <https://github.com/azurekiln2333/qflistudio-java/actions/runs/47228075362/job/144687728177>.
The checkout log identifies the merge of the source head into the base above;
the run head and tested merge checkout are different identities.

### Hosted results and exact inputs

- Actual SDK36 manifest fixtures: **6 tests in 19.498s, OK**, logged at
  `2026-12-03T23:32:25.978Z`. Literal JSON escaping, quotes, markup, attribute
  whitespace, namespace aliases and indirect-value rejection passed.
- Both verified product JDK ABIs restored successfully. Both real PIE drivers
  and verified assets were prepared successfully.
- Checksum-pinned Gradle packaging and strict APK inspection succeeded.
  The inspector recorded `arm64-v8a` and `x86_64`, **91 native files**, and
  package `com.azurekiln.qfli.java.toolchain`.
- Independent APK inspection suite: **39 tests in 4.756s, OK**, logged at
  `2026-12-03T23:32:08Z` in Cloud checks run `47228075423`, attempt `1`,
  source-contract job `144687583622` (`success`), at the same head and merge
  checkout. Command: `python tools/ci_java_toolchain_apk_tests.py`.

The hosted job used JDK `17`, NDK `27.0.12077973`, Android platform `36` and
Build Tools `36.0.0`. SDK root: `/usr/local/lib/android/sdk`, selected through
`ANDROID_HOME+ANDROID_SDK_ROOT`.

| Input or source | Exact SHA-256 |
| --- | --- |
| `build-tools/36.0.0/aapt2` | `1a6a396b9cd071f7040071fdd108718cb98c3c9f4960044f373b288993d19eb7` |
| `platforms/android-36/android.jar` | `d9eb9da824d9e247a352f570f01e1169e725b2954bca9e283a71786c59b59f9a` |
| `cmdline-tools/latest/lib/apkanalyzer-classpath.jar` | `676dbee435fccdc19d484a7b28bfca3bbcfae46d1da1853ba2c459200210f7b7` |
| Unchanged production manifest decoder source | `cc5a15a462c9e8c0649e31b209eff0a597d10a0ac459f3d8c31892cf939ac775` |
| `tools/ci_java_toolchain_manifest_tests.py` | `198648c5bb0593e26c4d76fa5e3c4639124dcbef347c82d4522338355f3ad202` |

### APK and GitHub artifact envelopes

| Output | Exact SHA-256 |
| --- | --- |
| APK | `fe8f9e9ae04bd834cabcc1db635bd22e6a0665e857fe6c00676c266c19cdcfac` |
| Packaged manifest | `42b2f0448edb5e79e63c2588c01d8d2bc8ab3f09a5dde9bde841666ee2e262a3` |

| Artifact | API identity and retention | Artifact ZIP SHA-256 |
| --- | --- | --- |
| `java-toolchain-development-536666a813c57f58fc3958ea04a73fc68fb9f905-1` | ID `15785680815`; `121732659` bytes; `expired=false` at observation; expires `2026-12-17T23:33:42Z` | `d4bfabdf49b7f6da5b5c78c504515ad9024be53d4eb728c64d955b8aa6b315c4` |
| `java-toolchain-diagnostics-536666a813c57f58fc3958ea04a73fc68fb9f905-1` | ID `15785221355`; `45771` bytes; `expired=false` at observation; expires `2026-12-17T23:33:44Z` | `679de4643dce0569848647432af4abd12223c0415841c4c16a67edd690f919fa` |

Both artifact API envelopes bind run `47228075362` and head `cf4cb885...`.
Artifact ZIP digests are distinct from the APK digest. Artifacts remain on
GitHub; this report uses handed-off log/API evidence, not downloaded members.
The inspector recorded `releasePromotion: not_performed`.

The final iOS matrix job `144687728289` also completed successfully at
`2026-12-03T23:54:33Z` from merge checkout
`536666a813c57f58fc3958ea04a73fc68fb9f905`. Its hosted artifacts were
unexpired at observation and retain the required unsigned-package limit:

| iOS artifact | ID | Bytes | Artifact ZIP SHA-256 | Expires |
| --- | ---: | ---: | --- | --- |
| `packages-ios-536666a813c57f58fc3958ea04a73fc68fb9f905-1` | `15785159018` | `50007043` | `80468c58f887ce3f3b7d0da5556b6b62d29181d18d57d895dee0f76241a19fd7` | `2026-12-17` |
| `flutter-intermediate-ios-536666a813c57f58fc3958ea04a73fc68fb9f905-1` | `15784759262` | `49742191` | `398a88f23513bbf8162a83485979063eeac8915594143013769e67e7e616b422` | `2026-12-17` |
| `package-evidence-ios-536666a813c57f58fc3958ea04a73fc68fb9f905-1` | `15787400010` | `53803` | `6067c4dcac1f5d80c789e9ee8e5db7d1454e1daa9cbd6cdee9ff4a12c9a5ab6c` | `2026-12-17` |

The iOS log records code signing disabled; manual signing remains required.

### SDK fixture failure history and minimal correction

Earlier SDK36 observations at `99cc62a` and
`92b7cfd6798d6d9b86d75b6b73a16623f08d87d2` failed metadata equality.
At `99cc62a`, run `47220190566`, extension job `144661705717`, compiled and
executed the Java decoder, but **3 of 6** fixture tests failed. AAPT2 consumed
backslash escapes in fixture XML attributes; XML escaping alone was insufficient.
Those failures remain failed historical evidence.

Commit `cf4cb885d503ce66956892b70cd464103131d594` corrected only fixture
source encoding in `_compile_fixture`: `android:value` receives
`value.replace("\\", "\\\\")` before ElementTree serialization. It doubles
each literal backslash for AAPT2's separate escape-consumption pass. Quotes
and actual whitespace stay literal; ElementTree retains XML entity and
attribute-whitespace escaping. Resource and attribute references remain real
references. `METADATA`, `JSON_VALUE` and every strict equality/byte assertion
remain unchanged. No decoder change, private parser, quote wrapper,
`--keep-raw-values` or output repair was introduced.

Source rationale: official AOSP revision
`a59c3a5a3a218573fd293d5f3494c6f17903a1b4`,
`tools/aapt2/flatten/XmlFlattener.cpp:257-280` uses
`StringBuilder(true /*preserve_spaces*/)`. Its
`tools/aapt2/util/Util.cpp:345-411` consumes backslash escapes while preserving
quotes, apostrophes and whitespace in this mode. The current six-test hosted
success establishes the correction at the exact recorded merge checkout.

### Remaining gates

- Core S3/producer: external acceptance is now recorded in
  [core-accepted-receipt.md](core-accepted-receipt.md), implementation
  `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`. Java integration and pin-wave
  authorization remain open. Keep Core pin
  `8e031313ffc8d531c5a6b4d131f721f35da04c86` unchanged.
- Next UID: real two-APK API29 and actual 16 KiB x86_64 execution, finite I/O,
  source-free class rerun, cancellation and process-tree cleanup remain pending.
  Hosted packaging and host fixtures do not establish these device results.
- Release: reviewed immutable harness/verifier pins, same-run/attempt
  candidate/gate/promotion binding and final promotion remain pending.
  Central production signing belongs to `qflistudio-release`; this receipt
  supplies no production-signing or current signer-set equality acceptance.
- Whole application matrix: run `47228075362`, attempt `1`, completed with all
  six platform jobs successful. iOS job `144687728289` completed successfully
  at `2026-12-03T23:54:33Z`. Baseline53 remains historical **FAILED**
  evidence. ARMv7 remains deferred.

Main owns Git and integration. This report was persisted from completed
handoffs without local executable validation or artifact downloads.

## Historical observations retained below

The following sections retain their original observation cutoffs. Their pending
and failed results do not describe the current extension-success receipt.

Date: 2026-12-03. This report records hosted results at the observation
cutoff below. It does not claim that the later producer fix passes.

### Exact source and hosted checks

- Reviewed source: `9c846b958b073be2601621be6ca6db28444611ce`.
- Documentation observation checkpoint: `1f77516a3f57972676ea5e8d35efa0f10cb6c7b8`.
- PR merge checkout recorded by the hosted workflow: `c7c19c50eaacaaecdaf1e149363604dd58d11e8c`.
- Cloud checks run: `47115952243`, conclusion `success`.
- Source-contract job: `144286870963`, conclusion `success`.
- The source job's APK step logged `Ran 22 tests in 0.205s`, then `OK`, at
  `2026-12-03T13:28:41.839Z`. The assets suite logged 26 successful cases.
  This is source and fixture evidence, not an extension APK release receipt.

### Application package run

- Application packages run: `47115951767`, source `9c846b958b073be2601621be6ca6db28444611ce`.
- Extension job: `144286945103`.
- Hosted preparation succeeded with Android NDK `27.0.12077973`, both
  `arm64-v8a` and `x86_64` real-PIE drivers, the verified dual-ABI assets,
  and Gradle output `BUILD SUCCESSFUL`.
- The strict APK inspector then rejected the package because it contained the
  unexpected member `META-INF/version-control-info.textproto`.
- Therefore the extension job and candidate packaging result are **failed**.
  No passing extension APK or release candidate is recorded from this run.

The five other package matrix jobs succeeded: Android, OHOS, Linux, macOS and
Windows. The iOS job `144286945430` failed during pinned Dart acquisition with
`curl: (6) Could not resolve host: flutter-ohos.obs.cn-south-1.myhuaweicloud.com`.

### Producer-fix status

Fix commit `68f153469d13463a4e34f3a49edd730336c3e6e2` changes
`android/toolchain/build.gradle.kts`: release `vcsInfo { include = false }`.
It is intended to suppress the optional VCS metadata member rejected above.
At this report's cutoff, post-fix Cloud checks `47135608015` and Application
packages `47135608156` are pending. The fix is **not** claimed as passing;
the failure at source `9c846b9...` remains retained.

### Pending gates and preserved history

- Core producer/source receipt: pending. The current Core map does not supply
  an accepted producer contract or green dependency receipt.
- Next UID API 29 and actual 16 KiB x86_64 runtime gates: pending.
- Release verifier, candidate/gate/promotion binding and production signing:
  pending. No availability or promotion claim is made.
- Baseline53 remains historical **FAILED** evidence.
- ARMv7 remains deferred.

Main owns Git staging, commits and release integration. Validation evidence
comes from GitHub-hosted jobs; no local executable validation substitutes for it.

### Follow-up observation: generated R class (2026-12-04)

At head `323c5d1d2809f2ebecab5223a388c2e2bf728b7f`, Cloud checks run
`47150400110` succeeded. Application packages run `47150400144`, extension
job `144410325129`, built successfully but failed strict no-DEX inspection.
Its checkout was PR merge `6d4feeb275502e180360106afe1f04de53bddcad`.
Hosted SDK apkanalyzer listed only
`com.azurekiln.qfli.java.toolchain.R` and its constructor. The previous VCS
member rejection did not recur.

The reviewed producer change enables standard R8 minification with AGP's
`proguard-android-optimize.txt` in the release build type. Actual removal of
DEX and full package inspection remain pending the changed-head hosted run.
No inspector allowlist or saved native hash changes are part of this repair.
