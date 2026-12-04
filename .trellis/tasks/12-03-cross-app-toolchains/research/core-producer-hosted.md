# Core capability producer: Java hosted integration receipt

Date: 2026-12-04. **Frozen scoped PR receipt; development candidate only.**
This records the real producer, its consumers, the Android extension job and
p2's final PR-matrix reconciliation. This is not final-main, shared OHOS
receiver, Next-UID runtime, signing or release-promotion acceptance.

## Immutable identities

- Java PR 2 source head: `dbf3fceca11b9941c8adebd4b20be4a1cfb0b2bc`.
- Actual PR merge checkout: `6f8269c9ecdc7ca15fe40e8d1bc0d5e703337ea3`.
  The extension checkout log records this full SHA and merges the source head
  into base `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33`. It is a PR test
  merge, not evidence that main merged the change.
- Dedicated accepted Core producer checkout:
  `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`, directory
  `qfli-toolchain-core`, separate from the product dependency.
- Producer: `tool/interop/canonicalize_capabilities.dart`, Git blob
  `a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd`.
- Product Core pin remains
  `8e031313ffc8d531c5a6b4d131f721f35da04c86`. No product pin wave or shared
  OHOS adapter integration is authorized by this receipt.

## Primary hosted results

Both run APIs report `pull_request`, attempt `1`, source head above, and
`completed/success`. The two jobs below ran on GitHub-hosted `ubuntu-24.04`.
The final PR matrix is reconciled separately below; final-main delivery is
not established by these PR results.

| Workflow / run | Job | Scoped result |
| --- | --- | --- |
| Cloud checks `47307757383` | Workflow and packaging contracts `144955006479` | success; completed `2026-12-04T09:37:16Z` |
| Application packages `47307757294` | Java toolchain / Android candidate `144955082690` | success; completed `2026-12-04T09:38:27Z` |

The source job's completed log records `OK` for the actual producer helper
suite, 12 tests in 4.937s; asset suite, 32 in 6.709s; APK-inspector suite, 49
in 8.380s; and OHOS process suite, 16 in 7.797s. The latter is Linux-host
process evidence, not an OHOS-device or shared-receiver pass. The extension
job records six actual SDK 36 manifest fixtures in 16.027s and Gradle
`BUILD SUCCESSFUL in 48s` before final APK inspection.

## Final PR-matrix reconciliation

P2's primary snapshot at `2026-12-04T10:08:38Z` records PR 2 source head
`dbf3fceca11b9941c8adebd4b20be4a1cfb0b2bc` with **12/12 checks successful**.
All three PR runs are attempt `1`, `completed/success`:

| Workflow / run | API updated at (UTC) |
| --- | --- |
| Application packages `47307757294` | `2026-12-04T10:08:12Z` |
| Cloud checks `47307757383` | `2026-12-04T09:38:01Z` |
| Java OHOS interop `47307757381` | `2026-12-04T09:34:39Z` |

The final application matrix includes successful iOS job `144955082763`,
`2026-12-04T09:55:12Z`–`2026-12-04T10:08:11Z`, and successful macOS job
`144955082746`, `2026-12-04T09:41:38Z`–`2026-12-04T09:55:06Z`.
This closes the pending PR-matrix reconciliation, not final-main acceptance.
The source-head identity remains distinct from the actual PR merge checkout
recorded above. This subsection preserves p2's supplied primary snapshot;
no additional API calls were made for this reconciliation.

## Raw input, real generation, exact pair

The extension log at `09:36:08Z` records the actual Dart CLI, run from the
accepted Core package context on the untouched Java
`toolchain/capabilities.json`, followed by the same arguments plus `--check`:

```sh
# GitHub-hosted only; cwd: $QFLI_TOOLCHAIN_CORE_ROOT (qfli-toolchain-core).
"$QFLI_FLUTTER_ROOT/bin/dart" run tool/interop/canonicalize_capabilities.dart \
  --input "$JAVA_ROOT/toolchain/capabilities.json" \
  --output "$CAPABILITIES_OUTPUT" --digest-output "$CAPABILITIES_DIGEST"
"$QFLI_FLUTTER_ROOT/bin/dart" run tool/interop/canonicalize_capabilities.dart \
  --input "$JAVA_ROOT/toolchain/capabilities.json" \
  --output "$CAPABILITIES_OUTPUT" --digest-output "$CAPABILITIES_DIGEST" --check
```

`JAVA_ROOT` above denotes the logged Java checkout, not a new workflow flag.
The logged output paths are `$RUNNER_TEMP/qfli-toolchain-core/capabilities.json`
and `$RUNNER_TEMP/qfli-toolchain-core/capabilities.sha256`, outside packaged
assets. The helper passes original file bytes to Core before any Python JSON
decode, stops on generation/check failure, checks unchanged input bytes, and
reports `generated_and_checked`. Python consumers check pair integrity and
project Core output only; they do not own capability grammar/canonicalization.
Prepare and inspect both receive required `--capabilities-output` and
`--capabilities-digest` paths. General Java manifest/inventory serialization
and independent JDK/native/package checks remain separate.

| Identity | Exact primary-log value |
| --- | --- |
| Original input SHA-256 | `93aeaaf7a07a44d48c3d58df09043576653b477f6705276984aee145b6c8f449` |
| Canonical capability bytes | `683`, no terminal LF |
| Canonical SHA-256 / digest-file ASCII content | `1946b1623a1af9b86554d1b7665fa9d8b06c87f84858fe7aefa9bb5ca7ae8fec` |
| Inspected APK SHA-256 | `79a6cc716d78f0b68eb51604fa7e306709f3a74723af182194ee80b0a528c7fe` |
| Java toolchain manifest SHA-256 | `42b2f0448edb5e79e63c2588c01d8d2bc8ab3f09a5dde9bde841666ee2e262a3` |

The digest file is exactly 64 lowercase hexadecimal ASCII bytes with no LF;
it hashes the exact canonical bytes, not the raw input. Successful real Core
`--check` and the bound-pair consumer checks establish this output identity.
The final inspector log records package `com.azurekiln.qfli.java.toolchain`,
ABIs `arm64-v8a` and `x86_64`, 91 native files, and
`releasePromotion: not_performed`. At the exact PR merge checkout,
`android/toolchain/build.gradle.kts` configures release with
`signingConfig = signingConfigs.getByName("debug")`: debug-release signing,
not production signing. This configuration was read from the pinned GitHub
source API. The inspected log/API fields do not supply a signer-certificate
equality or production-signing receipt; neither is asserted here.

## GitHub artifact envelopes

API metadata was read without downloading archive contents. All three
artifacts reported `expired: false`. Each name uses the actual PR merge SHA,
while `workflow_run.head_sha` binds the source head above. API envelope digests
below are not the APK or capability digest.

| Envelope | Artifact ID | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- |
| `java-toolchain-development-6f8269c9ecdc7ca15fe40e8d1bc0d5e703337ea3-1` | `15828230887` | `74eeb597389868547ad44383f40034ab914854e7fa087539dc96ac5b688cee68` | `2026-12-18T09:38:18Z` |
| `java-toolchain-diagnostics-6f8269c9ecdc7ca15fe40e8d1bc0d5e703337ea3-1` | `15826558844` | `022454f8b2debf41f64cba572f22988ac36c3570529f5e37f38da7b5b65e5f4d` | `2026-12-18T09:38:22Z` |
| `cloud-source-checks-6f8269c9ecdc7ca15fe40e8d1bc0d5e703337ea3-1` | `15826244400` | `84c6331eeb994fd88d1029b528512b57faf66fc9dd661474d965337191e33308` | `2026-12-18T09:37:13Z` |

## Historical failures and remaining gates

- Cloud run `47305217263`, attempt 1, failed. Source job `144946373579`
  records `FileExistsError` in the linked-Core fixture, not a producer grammar
  failure. Fix `2f9d6cc249ee5fdd01b9f3065be8407cd2534fba` isolates the fixture.
- Application run `47306249560`, attempt 1, has overall conclusion
  `cancelled`; its extension job `144950182324` failed with exit 2 because
  committed assets CLI did not yet recognize the pair flags. The consumer
  changes were committed in `dbf3fceca11b9941c8adebd4b20be4a1cfb0b2bc`.
  Neither historical run is relabeled successful by the current receipt.
- P2 reconciled the PR matrix above; final-main acceptance remains with main.
  Shared OHOS receiver/adapter integration, real OHOS runtime, Next-UID API 29
  and actual 16 KiB x86_64 execution, release verifier/promotion and central
  production signing remain separate open gates.

Evidence was read through `gh api` in `azurekiln2333/qflistudio-java`:
`actions/runs/{47307757383,47307757294}`, jobs and completed logs
`144955006479` / `144955082690`, run artifact metadata and artifact
`15826244400`, plus the two historical run/job records above. No artifact was
downloaded, no local executable validation ran, and no Git write was made.
