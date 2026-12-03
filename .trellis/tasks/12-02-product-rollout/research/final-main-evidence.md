# Final main rollout evidence

Read-only evidence collected 2026-12-02 UTC with Git metadata and GitHub Actions API/logs. The rollout merge is `5d6dec54ac07bfe16996173d2486bcfa4d586a48` (PR #1, merged 2026-12-02 11:21:54Z). Its two parents are `c987bc64a433990b6e2afa0ae424548a357dec44` and `46a70c29039561dcbdd04d9e554b30a9cda8f3c4`. The merge message records the successful PR checks at `46a70c2`.

**Scope:** the rollout successes below validate source SHA `5d6dec54…`, not the later current `main` tip. The docs-only commit `ba86eceb9aeef4cfb0f9195e83468e36f1b9c0b4` was separately checked by Cloud checks run [46933414989](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46933414989), which succeeded with all three jobs: workflow and packaging contracts `143648385597`, Flutter/tests `143648385732`, and Flutter/analysis `143648385750`. GitHub's check-runs API for that exact SHA returned three successful check runs: `https://api.github.com/repos/azurekiln2333/qflistudio-java/commits/ba86eceb9aeef4cfb0f9195e83468e36f1b9c0b4/check-runs`. Run metadata is at `https://api.github.com/repos/azurekiln2333/qflistudio-java/actions/runs/46933414989`. This is evidence for `ba86ece…` only; it does not validate this report's eventual commit.

## Hosted checks on the rollout merge

| Workflow / purpose | Run | Conclusion and evidence |
| --- | --- | --- |
| Cloud checks | [46870482798](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46870482798) | `success`, push on `main`, SHA `5d6dec54…`. Jobs: Flutter/tests `143423019882`, workflow and packaging contracts `143423020360`, Flutter/analysis `143423020400`; all succeeded. |
| Native OpenJDK | [46870483250](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46870483250) | `success`, push on `main`, SHA `5d6dec54…`. Target selector `143423021318`; Android arm64-v8a `143423701687`, Android x86_64 `143423701711`, OHOS x86_64 `143423701713`, OHOS arm64-v8a `143423701882`; all succeeded. |
| Application packages, direct push | [46870482824](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46870482824) | Run attempt 2 succeeded at `5d6dec54…`. Android was HTTP 429 from Maven Central on attempt 1 (job `143423633193`); its attempt-2 job `143472225392` succeeded without a source change. Other platforms succeeded on attempt 1 and their artifacts remain retained. |
| Application packages, native-completion route | [46875275023](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46875275023) | Run attempt 2 succeeded at `5d6dec54…`. Android attempt 1 job `143440091247` failed on Maven HTTP 429; attempt 2 job `143465923468` succeeded. The other five platform jobs succeeded on attempt 1. |
| Verify OHOS artifacts | [46875275185](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46875275185) | `success`, SHA `5d6dec54…`; verification job `143439694114`. It checked the hosted OHOS outputs without retaining downloaded runtime archives. Verification report artifact `ohos-verification-46870483250-1`, ID `15600621082`, 656 bytes, SHA-256 `3fdbde554372a179f41b21ff0b92d8941def7f3a919dbd45be95a8b8cabc6bc0`, expires `2026-12-16T11:52:33Z`. |
| Cloud evidence collector | [46885943991](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46885943991) | `success`, source SHA `5d6dec54…`; evidence job `143477016834`. Artifact `cloud-evidence-46870482824-1`, ID `15606171475`, 5,276 bytes, SHA-256 `6dce3f2228e56759d656ca425fe7be46ddc3c34827e8587760316457f9e97d2a`, expires `2026-12-16T12:55:15Z`. |

### Package jobs and retained accepted artifacts

Package artifact API metadata identifies the artifact envelope digest, not the digest of an individual APK/HAP/APP inside it. Artifacts shown here were unexpired at inspection and have the recorded GitHub expiry. Non-Android outputs were produced by attempt 1; Android was produced by attempt 2 after the transient Maven response.

| Platform | Run 46870482824 job | Artifact ID; name suffix | Bytes | Artifact SHA-256 | Expires |
| --- | ---: | --- | ---: | --- | --- |
| Android | `143472225392` (attempt 2; attempt 1 `143423633193` failed) | `15605258380`; `packages-android-5d6dec54ac07bfe16996173d2486bcfa4d586a48-2` | 252,009,466 | `f571f43f8ddd839c4a1e4b67b11ef10ceda1963667205c278b890ab17bdfd9cf` | 2026-12-16 12:54:47Z |
| Android attempt-1 diagnostic (not a package) | `143423633193` | `15598995637`; `package-evidence-android-…-1` | 41,290 | `5ded4851539493bbfb3ce3b6c05561710235f6e6c47e7e33eb3d15e59c4d4037` | 2026-12-16 11:29:24Z |
| iOS | `143423633204` (attempt 1) | `15598708028`; `packages-ios-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 50,007,042 | `9bafaf9fb97bfcf85998a94cc46a7bfbb7df5e0acc63cc7b44408ced9b5e02ca` | 2026-12-16 11:39:17Z |
| OHOS | `143423633249` (attempt 1) | `15597469238`; `packages-ohos-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 267,417,087 | `bc10776f98fa9af482307b75f64309ebaf50c1c643162570c8beb0983409d0b0` | 2026-12-16 11:31:49Z |
| Windows | `143423633175` (attempt 1) | `15598882630`; `packages-windows-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 112,842,159 | `00e941fb014850066c31e9456d3f8821ec863307a86a9b901e421e3e80095ed6` | 2026-12-16 11:27:10Z |
| Linux | `143423633225` (attempt 1) | `15598571768`; `packages-linux-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 121,117,076 | `59888cd23245f1356e40bcdbfbfa13a5b468762d28777e6b363b75e264942550` | 2026-12-16 11:29:05Z |
| macOS | `143423633248` (attempt 1) | `15599486506`; `packages-macos-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 68,682,515 | `3595aebc0f1b8565456d9b6a1b9d31963ad415a2e5605de8171a3bd22cf1dc20` | 2026-12-16 11:38:59Z |

| Platform | Run 46875275023 job | Artifact ID; name suffix | Bytes | Artifact SHA-256 | Expires |
| --- | ---: | --- | ---: | --- | --- |
| Android | `143465923468` (attempt 2; attempt 1 `143440091247` failed) | `15603527471`; `packages-android-5d6dec54ac07bfe16996173d2486bcfa4d586a48-2` | 252,009,466 | `27fec437fd2cd1cb5e7f7654947873e9ce2f8001496e71a60512cf849d67e7cd` | 2026-12-16 12:45:10Z |
| Android attempt-1 diagnostic (not a package) | `143440091247` | `15601215140`; `package-evidence-android-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 41,175 | `4aa0cb615ffef9a19b18f936ab0facc2c4343703b106531dacb5edbb949ed604` | 2026-12-16 11:55:39Z |
| iOS | `143440091325` (attempt 1; attempt 2 carried forward) | `15601980495`; `packages-ios-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 50,007,043 | `fab4b7e6d74135e762625cb29a53260a24c5e03b46a17e1592492093f6bffc2a` | 2026-12-16 12:06:40Z |
| OHOS | `143440091298` (attempt 1; attempt 2 carried forward) | `15600818697`; `packages-ohos-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 267,418,666 | `9ed33933ee6957e3f2418e2d386cfd36c6be6c998b3cd9810a30b39f824fad01` | 2026-12-16 11:59:04Z |
| Windows | `143440091316` (attempt 1; attempt 2 carried forward) | `15599104780`; `packages-windows-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 112,837,586 | `06b8c027c936d5296dfef8b4a6d8b881851fd930c4e634210881760f63df3ca0` | 2026-12-16 11:57:13Z |
| Linux | `143440091192` (attempt 1; attempt 2 carried forward) | `15600088376`; `packages-linux-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 121,114,920 | `2b6924a1265cb2b64ecceb23501f40556fc899be8095078660e1db760d5d732a` | 2026-12-16 11:59:30Z |
| macOS | `143440091284` (attempt 1; attempt 2 carried forward) | `15601775369`; `packages-macos-5d6dec54ac07bfe16996173d2486bcfa4d586a48-1` | 68,682,426 | `3de067a87ff562baf13b84e7311f107547f5ddcc6138bd8fde22fdba245db946` | 2026-12-16 12:02:22Z |

| Platform | Run 46875275023 attempt 2 API job ID (carried-forward unless noted) |
| --- | ---: |
| Android (rerun) | `143465923468` |
| iOS (carried forward from attempt 1) | `143465925201` |
| OHOS (carried forward from attempt 1) | `143465925425` |
| Windows (carried forward from attempt 1) | `143465924559` |
| Linux (carried forward from attempt 1) | `143465925476` |
| macOS (carried forward from attempt 1) | `143466017007` |

The attempt-2 API exposes new job records for the five carried-forward successes,
with their original execution timestamps. The table uses the original attempt-1
job IDs. Those outputs were not rebuilt during the Android retry.

The two package workflow runs each ended successfully with all six platform jobs successful. Both initial Android jobs logged Maven Central HTTP `429 Too Many Requests` for Kotlin artifacts; retrying each job produced a successful APK without a source change. The failed attempts retained only Android `package-evidence` diagnostic artifacts listed above; they did not produce accepted Android package artifacts. The successful `packages-android-…-2` artifacts are the accepted retry outputs. The other five platform package artifacts are the successful attempt-1 outputs. Attempt-2 Android intermediates and package evidence are retained separately from the accepted package artifact.

### Native runtime artifacts

All four Native OpenJDK matrix jobs and their upload steps succeeded in run `46870483250`. Artifact digests are API envelope digests. Retention expires on the dates shown.

| Target | Job | Artifact ID | Bytes | Artifact SHA-256 | Expires |
| --- | ---: | ---: | ---: | --- | --- |
| Android arm64-v8a | `143423701687` | `15599012676` | 197,994,332 | `ae7d6faa7631e8c976b16e923f17cf37bce31345dc9524902bc4984ec7f0eca2` | 2026-12-16 11:49:17Z |
| Android x86_64 | `143423701711` | `15598974180` | 199,085,622 | `5f42f5eee7ff6ede11b19e74d7efe6596180827cf384d1531308027e9aa1ff46` | 2026-12-16 11:50:54Z |
| OHOS arm64-v8a | `143423701882` | `15599042394` | 238,493,554 | `d7a393417a841edc5df38f0240b30350e350fcf19b603b74dd602b381cfe3566` | 2026-12-16 11:40:10Z |
| OHOS x86_64 | `143423701713` | `15597544411` | 239,267,026 | `59db7ff176128bd99b2385e18a84f6d1cb19c3e1ac99a74499dd280e3059d6ce` | 2026-12-16 11:42:36Z |

The accepted Android release supports `arm64-v8a` and `x86_64`; its application ID is `com.azurekiln.qfli.jvmx` as fixed by `.github/release-artifacts.json`. ARMv7 is not part of this delivery and remains a separate follow-up requiring a full native/runtime/package recipe and validation, not an ABI-filter-only change.

## OHOS output and acceptance boundary

The successful OHOS package job in `46875275023` (`143465925425`) logged `hvigorw assembleApp` completion and `BUILD SUCCESSFUL`, with no signing config. It inspected and uploaded both the standalone arm64 HAP and the APP containing its embedded HAP. The artifact has bundle name `com.azurekiln.qfli.java`. Run `46875275185` independently verified the hosted OHOS artifacts and retained only its small verification report.

Package verification is not a device/runtime acceptance test. No source-bound run on a physical OHOS device is claimed here. Android release is debug-signed, OHOS HAP/APP are unsigned, iOS output is unsigned, macOS is ad-hoc signed and not notarized, and Windows/Linux outputs are unsigned. No production signing keys were used; production signing remains in `qflistudio-release`.

## README commit history

The three user README additions were committed separately in history:

- English `README.md`: `a71956d1af31ed475a25c0843dd57f36e0fad6d8` (`docs(readme): rewrite README for users`).
- Simplified Chinese `docs/README.zh-CN.md`: `ddf6bb3edfa50c72cfd6ba2bd8b815478d470a46` (`docs(readme): add Simplified Chinese README`).
- Traditional Chinese `docs/README.zh-TW.md`: `69cd1cfcc4e3a913a682efd5079d43a064230d50` (`docs(readme): add Traditional Chinese README`); this commit also removes the obsolete root `README.zh-TW.md`.

Later aligned-copy commits were separate: English `d20bf95494e477e519cb9bacdc0b16dfbefe03d2`, Simplified Chinese `d81fe42d30b4a9bb757940dfc2def4432fb53200`, Traditional Chinese `98fd843c79f884018f99a324e7054c3aafde9cdb`. `de6ba26cac7a96460fc1695dfdfaa4b5dad04c11` moved developer material into `docs/development.md`; it also removed obsolete `README.en.md`.

## Current repository inventory and remaining limits

Read-only current metadata snapshot: local `main` and `origin/main` are both at `ba86eceb9aeef4cfb0f9195e83468e36f1b9c0b4`; remote branch API lists only `main`; open PR query is empty. PR #1 is merged. The coordinator reports deleting the merged branches `docs/readme-20261202`, `feat/product-rollout-20261202`, and `release/studio-v5.0.5-interop` after proving ancestry; the coordinator reports no unique tips and no archive tags were required. The coordinator also reports moving the intact temporary directory `E:/MyNewProjects/Temp/qflistudio-java-rollout-20261202` to `E:/MyNewProjects/Temp/ARecyclerBin/qflistudio-java-rollout-20261202`. These branch and directory dispositions are coordinator-reported, not independently inferred. Registered worktrees are the main checkout and two detached, recycled worktrees:

- Main checkout: `E:/MyNewProjects/QFLIProjects/qflistudio-java`, branch `main`.
- `E:/MyNewProjects/Temp/ARecyclerBin/qflistudio-java-claude-rules-20261202`, detached at `c987bc64a433990b6e2afa0ae424548a357dec44`.
- `E:/MyNewProjects/Temp/ARecyclerBin/qflistudio-java-readme-20261202`, detached at `61ddffd43bfefff789616a6e9c218d7c11da8564`.

At inspection, unrelated `icon/` and `.trellis/tasks/12-03-cross-app-toolchains/` were untracked. They were not edited, staged, or removed. The global baseline comparison remains failed evidence: run `46006598973` recorded 53 failed tests; it is not a pass or a waiver. Local builds, tests, analyzers, lints, installs, downloads, WSL and Git writes were not performed for this research record.
