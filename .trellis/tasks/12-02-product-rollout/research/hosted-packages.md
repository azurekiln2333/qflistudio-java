# Hosted package and native-build evidence

Observed on 2026-12-02 through `gh` run/job APIs, job logs, and artifact metadata. All evidence below belongs to PR #1. No artifact payload was downloaded and no local validation or Git write occurred.

## Immutable source identities and runs

- PR head: `fb3ca30ec1840cbb5339dd41c92882791e5c9e20`.
- Actual checkout: synthetic PR merge `032bbbcf905d8160efea5abce6998bb7cd74b3c6`.
- Merge parents: main `16e6f822d28e5a68ff2b37222bd7dba4f54452ed` and the PR head above. The GitHub compare API reports no file differences between this merge and the PR head.
- Application packages: [run 46816081548](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46816081548), attempt 1, `pull_request`, completed **success** at 05:47:16 UTC.
- Native OpenJDK: [run 46816081586](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46816081586), attempt 1, `pull_request`, completed **success** at 05:49:35 UTC.

The run API reports the PR head as `head_sha`. Checkout logs and artifact names use the synthetic merge SHA. These identities describe different roles, not different source contents. This record is PR evidence, not a latest-main acceptance claim.

## Application package jobs

All six package jobs passed release compilation, package inspection, finalization, and accepted-package upload.

| Platform | Job ID | Conclusion | Package/signing scope |
| --- | --- | --- | --- |
| Android | `143239276937` | success | Two-ABI APK; debug signing |
| iOS | `143239276894` | success | arm64 IPA; unsigned |
| OHOS | `143239276947` | success | arm64-v8a HAP and APP; unsigned |
| Linux | `143239276954` | success | x64 tar.gz and deb; unsigned |
| Windows | `143239276996` | success | x64 ZIP and EXE; unsigned |
| macOS | `143239277014` | success | Universal DMG; ad hoc, not notarized |

Target selection job `143238118177` also succeeded. Job URLs are under the Application packages run's `/job/<ID>` path.

### Android identity and ABI coverage

Job `143239276937` built `build/app/outputs/flutter-apk/app-release.apk` with `--target-platform android-arm64,android-x64`. The accepted package name is `qflijvmx-android-arm64-v8a-x86_64.apk`.

The executed helper's mandatory collection path calls `verify_apk_identity()` before acceptance. That verifier requires the embedded application ID `com.azurekiln.qfli.jvmx`. The same path inspects `arm64-v8a` and `x86_64`, rejects extra/missing ABIs, checks ELF identity, and compares JDK libraries/data against saved native-input SHA-256 values (`tools/ci_app_package.py`, `tools/ci_android_package_identity.py`). The successful build/inspection step and accepted upload establish completion of those gates. The detailed identity result remains in hosted `provenance.json`; it was not independently read from the artifact here.

### OHOS assembleApp and inspection

Job `143239276947` logged:

- `Built build/ohos/hap/entry-default-unsigned.hap (156.0MB)` at 05:27:49 UTC.
- `hvigorw assembleApp -p product=default -p buildMode=release --no-daemon` with the pinned Flutter target properties.
- `Finished ::assembleApp` and `BUILD SUCCESSFUL in 1 min 40 s 703 ms` at 05:29:30 UTC.
- `No signingConfig found for product default`, consistent with unsigned output.

The helper requires the APP at `ohos/build/outputs/default/ohos-default-unsigned.app`. It stages `qflijvmx-ohos-arm64-v8a-unsigned.hap` and `qflijvmx-ohos-arm64-v8a-unsigned.app` only after both inspections complete.

The mandatory inspection checks bundle name `com.azurekiln.qfli.java`, unsigned ZIP structure, arm64 ELF identity, and saved native JDK/data hashes. APP inspection requires exactly one embedded HAP and compares all its payload members with the standalone HAP except `pack.info`. Build/inspection and accepted upload both succeeded. `reports/package-inspection.json`, `provenance.json`, and `SHA256SUMS` remain hosted evidence, not downloaded evidence.

### Accepted package artifacts

Names are exactly `packages-<platform>-032bbbcf905d8160efea5abce6998bb7cd74b3c6-1`. All six were unexpired when observed and have requested 14-day retention, with expiry on 2026-12-16.

| Platform | Artifact ID | Artifact-envelope SHA-256 |
| --- | --- | --- |
| Android | `15574935045` | `e882ded7b01ef2e10796a305786a0fdea41e87c263869948ecb9c7df568980bb` |
| iOS | `15573798515` | `8201b0710a6f61673f090bc7bc5d2a44f1c04f5ad31ea750533f4f780ba415ff` |
| OHOS | `15573204155` | `b32eb1479e3cac98614472e3def60406351a8ce26a75edb00897d380fb2452b5` |
| Linux | `15574190932` | `4d9911a5a4db9fac75ca4d3313aac3c0cc2cbb1a6ec3a07b36b4e6904e8251bf` |
| Windows | `15573723358` | `b93c2188dece37386b18f62e8a8aa3c49f880f9703a1f5df366c81b6e4321c42` |
| macOS | `15574891664` | `04bbe176f9d7f7abbb18c4886194ed59288eff423d217359ade996251f11b97d` |

In particular, the OHOS artifact is `packages-ohos-032bbbcf905d8160efea5abce6998bb7cd74b3c6-1`. Its size is 267,419,045 bytes. These digests identify uploaded artifact envelopes, not individual APK/HAP/APP files. Individual package hashes remain in hosted `SHA256SUMS` and provenance.

## Native OpenJDK jobs

All four native platform/ABI jobs passed compilation, staging validation, checksums, and runtime-input upload. Target selection job `143238089620` also succeeded.

| Native platform / ABI | Job ID | Conclusion | Runtime artifact ID |
| --- | --- | --- | --- |
| Android / arm64-v8a | `143239208338` | success | `15575031949` |
| Android / x86_64 | `143239208351` | success | `15574159236` |
| OHOS / arm64-v8a | `143239208414` | success | `15573774318` |
| OHOS / x86_64 | `143239208399` | success | `15575685665` |

Runtime artifact names are exactly `native-<platform>-<ABI>-032bbbcf905d8160efea5abce6998bb7cd74b3c6`, with 14-day retention. The native jobs are an independent PR build. Their completion does not establish that the earlier package jobs consumed inputs from this PR native run; package restoration accepts compatible trusted-main native inputs.

## Historical baseline53 and validation boundary

[Flutter old-source comparison run 46006598973](https://github.com/azurekiln2333/qflistudio-java/actions/runs/46006598973), harness SHA `ee89d2c18a5ec8f564f92ec49c430011f727658a`, remains **failure**. The recorded current-source job `140531210065` and old-source retry `140556550860` reported the same 53 suite/name failures. The old source was `18b8c661c3681756a85bce8666fbcc280d033117`. See `../../11-26-github-cloud-migration/cloud-remediation.md` for the dated comparison. This was old source in the current environment, not a passing suite or a waiver for later regressions.

These two successful workflows cover package delivery and native build/staging, not the Flutter test suite, application execution on devices, store acceptance, or production signing. Desktop packages require a host JDK; iOS cannot run Java. Production signing belongs to `qflistudio-release`. Regenerate expired artifacts on GitHub and keep payloads there.
