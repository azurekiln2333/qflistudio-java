# Android extension hosted evidence

Date: 2026-12-03. This report records hosted results at the observation
cutoff below. It does not claim that the later producer fix passes.

## Exact source and hosted checks

- Reviewed source: `9c846b958b073be2601621be6ca6db28444611ce`.
- Documentation observation checkpoint: `1f77516a3f57972676ea5e8d35efa0f10cb6c7b8`.
- PR merge checkout recorded by the hosted workflow: `c7c19c50eaacaaecdaf1e149363604dd58d11e8c`.
- Cloud checks run: `47115952243`, conclusion `success`.
- Source-contract job: `144286870963`, conclusion `success`.
- The source job's APK step logged `Ran 22 tests in 0.205s`, then `OK`, at
  `2026-12-03T13:28:41.839Z`. The assets suite logged 26 successful cases.
  This is source and fixture evidence, not an extension APK release receipt.

## Application package run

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

## Producer-fix status

Fix commit `68f153469d13463a4e34f3a49edd730336c3e6e2` changes
`android/toolchain/build.gradle.kts`: release `vcsInfo { include = false }`.
It is intended to suppress the optional VCS metadata member rejected above.
At this report's cutoff, post-fix Cloud checks `47135608015` and Application
packages `47135608156` are pending. The fix is **not** claimed as passing;
the failure at source `9c846b9...` remains retained.

## Pending gates and preserved history

- Core producer/source receipt: pending. The current Core map does not supply
  an accepted producer contract or green dependency receipt.
- Next UID API 29 and actual 16 KiB x86_64 runtime gates: pending.
- Release verifier, candidate/gate/promotion binding and production signing:
  pending. No availability or promotion claim is made.
- Baseline53 remains historical **FAILED** evidence.
- ARMv7 remains deferred.

Main owns Git staging, commits and release integration. Validation evidence
comes from GitHub-hosted jobs; no local executable validation substitutes for it.

## Follow-up observation: generated R class (2026-12-04)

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
