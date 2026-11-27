# Cloud evidence and remaining delivery gates

## Exact-SHA observation — 2026-11-27

Peer `w5W:p4` refreshed GitHub API metadata and job log output on 2026-11-27
at 09:31–09:40 UTC. Repository: `azurekiln2333/qflistudio-java`.
No artifact payload was downloaded locally. No workflow was dispatched.
No local build, test, analyzer, formatter, syntax check, dependency operation,
Git write, target edit, WSL access or `build/wsl` access was performed.

- Application revision: `67a04f07b5bab18aa7d8be75d041cb1621a88cf5`.
- Application tree: `aa54021f7325042beb960ef7c06934a887126345`.
- All current Java runs below report that full `head_sha`, branch `main`,
  status `completed` and attempt `1`. These results do not validate later edits.
- Accepted migration core pin: `476a30acee21dc486ee2849dd8064a7be665e4d5`.
  The 2026-11-27 17:00 +08:00 ruling in
  `D:/MyNewProjects/_orchestra/decisions/core-last.md` accepts this input.
  The final core bump is follow-up work, not a migration blocker.
  Core-check [45689025146](https://github.com/azurekiln2333/qflistudio-core/actions/runs/45689025146)
  was independently rechecked: success at that exact core SHA, completed
  2026-11-25T19:58:10Z. This does not establish Java packaging success.
- Coordinated SDK: Flutter-OHOS `3.41.10-ohos-1.0.1`, framework
  `adaf911c35c9136a7d18fc424d714c9ec7724e60`.

### Run and job conclusions

Completion times are UTC on 2026-11-27. Links identify the observed runs.

| Workflow | Run ID | Event | Conclusion | Completed by (UTC) |
| --- | --- | --- | --- | --- |
| Native OpenJDK | [45966775345](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45966775345) | push | success | 08:49:17 |
| Java OHOS interop | [45966774971](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45966774971) | push | success | 08:35:16 |
| Cloud checks | [45966775631](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45966775631) | push | failure | 08:36:37 |
| Application packages, initial | [45966774824](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45966774824) | push | failure | 08:39:23 |
| Verify OHOS artifacts | [45968648636](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45968648636) | workflow_run | success | 08:50:05 |
| Application packages, follow-up | [45968648558](https://github.com/azurekiln2333/qflistudio-java/actions/runs/45968648558) | workflow_run | failure | 08:53:32 |

Native run `45966775345` passed all four build jobs. Its separate `targets`
selection job `140397221255` also succeeded.

| Native build job | Job ID | Conclusion |
| --- | --- | --- |
| android / arm64-v8a | 140397257001 | success |
| android / x86_64 | 140397256645 | success |
| ohos / arm64-v8a | 140397256682 | success |
| ohos / x86_64 | 140397256642 | success |

Interop job `host-contracts`, ID `140397220279`, succeeded. Logs show 20
passing Node tests and successful background streaming/cancellation scenarios
using system doubles. This is hosted contract evidence, not device execution.
The run has zero artifacts.

OHOS verification job `verify`, ID `140403364731`, succeeded against native
source run `45966775345`. Its log names artifacts `15184106055` and
`15184201231` at the exact application revision. For each ABI it reports
66 image ELF files, 40 staged native files and 235 legal files. Both report
`verification: passed` and `device_runtime_verified: false`. Archive digest,
internal checksum, architecture and mirror verification ran on GitHub only.

Cloud checks failed in all three jobs:

| Check job | Job ID | Actual result |
| --- | --- | --- |
| Workflow and packaging contracts | 140397222352 | failure: whitespace check |
| Flutter / tests | 140397222615 | failure: SDK tooling-lock bootstrap |
| Flutter / analysis | 140397222929 | failure: SDK tooling-lock bootstrap |

The source-check log reports `new blank line at EOF` at
`.trellis/tasks/11-26-github-cloud-migration/design.md:32` and
`.trellis/tasks/11-26-github-cloud-migration/implement.md:31`.
Actionlint succeeded. Packaging helper regressions passed 17 tests.
JavaScript host contracts passed 20 tests. Those individual successes do not
turn the failed source job into a pass.

Both Flutter jobs stopped at `Verify core and bootstrap the same pinned SDK
as packages` with `The Flutter tooling lock did not resolve the pinned override`.
The dependency-preparation, analysis and full Flutter test steps were skipped.
SDK lock text is diagnostic evidence, not a resolved application lock.
No successful application `pub get`, application lock marker, Flutter analysis
or Flutter test-suite result was established by these runs.

Both package runs passed their `targets` job and failed every platform job:

| Platform | Initial job, run 45966774824 | Follow-up job, run 45968648558 | Failure in both runs |
| --- | --- | --- | --- |
| Android | 140397275298 | 140403418929 | ARMv7 preflight |
| iOS | 140397275260 | 140403418940 | Flutter tooling-lock bootstrap |
| OHOS | 140397275373 | 140403418989 | Flutter tooling-lock bootstrap |
| Linux | 140397275358 | 140403418944 | Flutter tooling-lock bootstrap |
| Windows | 140397275391 | 140403418965 | Flutter tooling-lock bootstrap |
| macOS | 140397275324 | 140403419056 | Flutter tooling-lock bootstrap |

Android failed before core/SDK/native downloads: `armeabi-v7a` has no reviewed
native OpenJDK build/staging recipe and is excluded by application ABI filters.
A two-ABI APK is not an accepted three-ABI universal package.
The other five platforms report the same tooling-lock error as Cloud checks.
Core checkout/identity initialization succeeded for those five platforms.
The accepted core pin is not the reported failure.

Follow-up OHOS job `140403418989` successfully restored native inputs using
`NATIVE_RUN: 45966775345`. Its unsigned OHOS toolchain setup also succeeded.
The later Flutter tooling-lock failure still prevented release compilation.
All twelve platform jobs skipped release compilation, accepted-package upload
and Flutter-intermediate upload. Their logged `PACKAGE_URL`, `PACKAGE_ID`,
`PACKAGE_DIGEST` and `INTERMEDIATE_URL` are empty. Both artifact inventories
contain exactly six `package-evidence-*` diagnostics, zero `packages-*` and
zero `flutter-intermediate-*` artifacts.

### Artifact metadata at the observation

All artifacts in the current tables report `expired: false`. Digests below
are the API's SHA-256 digest of the uploaded artifact archive. They are not
installer checksums or locally recomputed hashes. Actual expiry is recorded
in UTC. Requested retention is 14 days. Artifact contents remain on GitHub.

For exact artifact names, `C` below expands to
`67a04f07b5bab18aa7d8be75d041cb1621a88cf5`.
An artifact link is
`https://github.com/azurekiln2333/qflistudio-java/actions/runs/<run-id>/artifacts/<artifact-id>`.

Native runtime artifacts, run `45966775345`, have names
`native-<platform>-<abi>-C`:

| Platform / ABI | Artifact ID | Bytes | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- | --- |
| android / arm64-v8a | 15182943978 | 197966786 | `82ee3bf6c8dc58d4848eaf6acd5db21404478212dce0eca804db47d65fbf43ad` | 2026-12-11T08:48:43Z |
| android / x86_64 | 15183957366 | 199083864 | `5c0b3de76232145939d795d85238890a8708bead5f62ecb887fcbebd7d8c2084` | 2026-12-11T08:49:06Z |
| ohos / arm64-v8a | 15184106055 | 238462318 | `b45c16e55901167d271ac7aca90fb669a3baf4752ddd89bda33088fc815b3721` | 2026-12-11T08:43:51Z |
| ohos / x86_64 | 15184201231 | 239265942 | `9a4f77adaea1ac986d9f5a853ec911d930cb21efc91f488d5e25f3899d884d00` | 2026-12-11T08:45:01Z |

The same run has four diagnostic artifacts, named
`native-logs-<platform>-<abi>-C`. These are not additional runtime inputs:

| Platform / ABI | Artifact ID | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- |
| android / arm64-v8a | 15183048657 | `2bf6bba711019c78ab0010b8837f88d9350e3aeaec7c46030ac42c1052038832` | 2026-12-11T08:48:46Z |
| android / x86_64 | 15184161816 | `a7d2c6d42693e92ea3500af0ca8ec5174210c5eb5e49f2eccd716d424491dfac` | 2026-12-11T08:49:10Z |
| ohos / arm64-v8a | 15183632098 | `6d57a97ee8b95115a4f6ee211d4caab3b20444a87abffc5783a669779ff39f34` | 2026-12-11T08:43:57Z |
| ohos / x86_64 | 15182959063 | `136276931f5457c9b848f6776ed9e2bfd8d3894c1d6d819225e65ff9622a3881` | 2026-12-11T08:45:04Z |

Check and verification reports are diagnostic/report artifacts, not Flutter
intermediates or application packages:

| Run ID | Artifact name | Artifact ID | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- | --- |
| 45966775631 | cloud-source-checks-C-1 | 15183421421 | `b9fd6ae4d207c35e315616436040b2bfcd66371a0f2ee652e281b412308e4dc4` | 2026-12-11T08:35:10Z |
| 45966775631 | flutter-analysis-C-1 | 15182986889 | `7d4e8676f1ccc48a296121d17bd1d85ab2e81a59c137355d5c5c0f86d8cf1450` | 2026-12-11T08:36:30Z |
| 45966775631 | flutter-tests-C-1 | 15183925815 | `1565253d6eef6e6fb5eb285b3662afa45426485f2b35c8de42821becad36c4f8` | 2026-12-11T08:36:32Z |
| 45968648636 | ohos-verification-45966775345-1 | 15183489249 | `c3aa26b504cf4bd5349e165929c2dca1609820bcc473734292d150fc5a1b3a00` | 2026-12-11T08:50:00Z |

Package diagnostics have names `package-evidence-<platform>-C-1`.
These are diagnostic uploads, not accepted installer or Flutter-intermediate
uploads. No archive-content claim is inferred from their metadata:

| Run ID | Platform | Artifact ID | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- | --- |
| 45966774824 | android | 15183231169 | `45e435e00efa1a2ff05aba8dbe1b6fd85376c85eff704c9734a7f8cdf1b0e9e4` | 2026-12-11T08:35:16Z |
| 45966774824 | ios | 15183931129 | `7f489934326eb085a47d41125f8d4022dec723eb61254ed06cbeec2586656ae8` | 2026-12-11T08:39:11Z |
| 45966774824 | ohos | 15184095266 | `5fb5bb8dd875da3285ab12d487f0ec4530a17fc71bb8239243bf99fc3c1f7726` | 2026-12-11T08:38:23Z |
| 45966774824 | linux | 15183336396 | `fd53acf60f4b781ec2d0f4dc069cbfdbf502026a8468d817cd114166b6a81447` | 2026-12-11T08:37:19Z |
| 45966774824 | windows | 15183282063 | `fdbddafb201b549150873803490f83e4a0533cc63f04799cb164e1a1dbe3f43d` | 2026-12-11T08:37:10Z |
| 45966774824 | macos | 15184115081 | `05e90bcedf21f6ad2f8a0af8a0f43321486bc4f35a60b2f31900e4d485441535` | 2026-12-11T08:38:27Z |
| 45968648558 | android | 15183284579 | `28d7b674f5814976f0f812c343ef968e413dd24bcdfd5622b955353b35ab75e1` | 2026-12-11T08:49:36Z |
| 45968648558 | ios | 15184162467 | `d9b2b8c413e2749b1323191887e68c1a7f8f976643602319db513bd78d02b191` | 2026-12-11T08:53:18Z |
| 45968648558 | ohos | 15183763325 | `dfa0e12a7cbec0253a6a7c29fb2aa9222cb5562c8d0f8e6dc09827fcfa08bd8c` | 2026-12-11T08:52:27Z |
| 45968648558 | linux | 15183633365 | `efeb545d43e3ef0c7b9ab952261435ac2bddba8205e6b64e2c6e6f0bafedf2b2` | 2026-12-11T08:51:34Z |
| 45968648558 | windows | 15184306299 | `92521caeb35910a4021418b851d237e2723ddba2fd8a2e197c5eedc625c3b8f8` | 2026-12-11T08:51:45Z |
| 45968648558 | macos | 15184237504 | `9a78c87994a8f10e66f28a092ec5b28d085bcbb3bebb5198658931c434bc2287` | 2026-12-11T08:52:33Z |

Five metadata-only `Cloud evidence` follow-ups also succeeded at the same
application SHA. Artifact names are `cloud-evidence-<source-run>-1`.
Collector success means metadata collection succeeded, not that its source
workflow passed:

| Collector run ID | Source run ID | Artifact ID | API SHA-256 | Expires at (UTC) |
| --- | --- | --- | --- | --- |
| 45967003521 | 45966775631 | 15183256995 | `7ad052cf64ed94be57eeefa9d5df99316fb2695ef5a9435afdd0240bd3e1afec` | 2026-12-11T08:36:48Z |
| 45967357533 | 45966774824 | 15183402108 | `47a4f1ffdf7b590d8bbb086a305cb5ee9a5171233798f9f58e9b5cbc766b360a` | 2026-12-11T08:39:33Z |
| 45968648598 | 45966775345 | 15183838267 | `304b52f40fc27f11831c99904c292f03e790a536ce4c8c22c650c12516c5d02e` | 2026-12-11T08:49:27Z |
| 45968750355 | 45968648636 | 15184018169 | `04dfca39da1df7129d7e9e35fada54ebc7e2d8188925554217d83375761261ff` | 2026-12-11T08:50:14Z |
| 45969204428 | 45968648558 | 15183819310 | `763e19470cfee003b3d3d2bec5653caca78669aaa1e37ec971d7e16dbf56f6de` | 2026-12-11T08:53:47Z |

### Open delivery gates at this revision

- Fix the whitespace and tooling-lock failures through coordinator-owned
  publication, then obtain new hosted checks. This evidence edit is not a fix.
- Supply separately reviewed Android ARMv7 native/staging/application support.
  Four successful 64-bit native jobs do not satisfy the three-ABI APK contract.
- Produce and inspect actual six-platform installers and Flutter intermediates.
  None exist in the observed package runs. No installer checksum, successful
  installer execution or device result is available from these runs.
- Resolve and review the application lock on GitHub. The failed SDK bootstrap
  did not reach application dependency preparation.
- Keep signing state explicit. The recipes target a debug-signed Android APK,
  unsigned IPA/HAP, unsigned Linux/Windows outputs and ad-hoc, non-notarized
  macOS output. No such package was produced here. Production signing,
  notarization and installation/device acceptance remain unverified.
- Previously published OHOS signing credentials still require owner-side
  revocation or rotation. Source sanitization does not revoke historical keys.
- Regenerate expired inputs on GitHub and reverify them before packaging.
  The fresh native runtime expires on 2026-12-11. A weekly refresh is not an
  availability guarantee. No local cache or WSL cleanup decision follows from
  these cloud successes.

The exact-SHA run listing contained 11 runs at this observation, including the
five metadata collectors above. No newer verification or package run was
visible. This is partial cloud evidence, not migration or six-platform delivery
acceptance. Final core pin replacement remains a follow-up, not an open blocker.
This evidence-only edit has no new hosted lint result. Coordinator publication
and hosted validation of the edited revision remain pending.

## Historical evidence — snapshot retained from 2026-11-27 before publication

The following baseline was recorded before the 08:34 UTC migration runs.
Its pending-gate wording is historical. The exact-SHA observation above
supersedes it. Historical results do not validate later source changes.

| Workflow | Run ID | Revision | Conclusion | Scope |
| --- | --- | --- | --- | --- |
| Native OpenJDK | 44166620205 | 41cbb8c502e86b4300394359eb0509f4dd42ba0f | success | Android/OHOS, arm64-v8a and x86_64 |
| Verify OHOS artifacts | 44169728170 | 18b8c661c3681756a85bce8666fbcc280d033117 | success | Published OHOS native inputs |
| Java foreground interop | 44713004619 | 60d97c783f29da767fafe503980812101f6aa61f | success | Release-branch Node host contracts, not device validation |
| Core core-check | 45689025146 | 476a30acee21dc486ee2849dd8064a7be665e4d5 | success, reported by core owner | Core Ubuntu analysis/tests/screenshots and pinned SDK setup, not Java packaging |

Native artifact metadata for run 44166620205 was unexpired at that historical
snapshot. These older artifact records were not re-queried in this refresh:

| Artifact name | Artifact ID | Expires at (UTC) |
| --- | --- | --- |
| native-android-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367735489 | 2026-12-01 20:25:30 |
| native-android-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14368115439 | 2026-12-01 20:28:23 |
| native-ohos-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14365932630 | 2026-12-01 20:18:37 |
| native-ohos-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367425051 | 2026-12-01 20:19:57 |

The prior workflows retained these artifacts for 14 days. Their existence
does not prove that local generated inputs or guest-only WSL files are
redundant. Regeneration and consumption must be proven on hosted runners.

### Historical pending gates — before the 08:34 UTC publication runs

These are retained baseline statements, not the current run assessment.
The later core-last ruling accepts core `476a30a` for migration and supersedes
the provisional-core gate below.

- The published baseline has no main-branch Flutter check/intermediate or
  six-platform installer workflow evidence.
- The Android three-ABI contract is blocked by missing armeabi-v7a native
  recipes and the current two-ABI Gradle configuration. A two-ABI APK cannot
  be labelled a successful three-ABI universal package.
- Core 476a30acee21dc486ee2849dd8064a7be665e4d5 is a provisional immutable
  input. The core owner has not accepted its final migration revision.
- The coordinated SDK baseline is Flutter-OHOS tag 3.41.10-ohos-1.0.1,
  revision adaf911c35c9136a7d18fc424d714c9ec7724e60.
- OHOS signing material and machine-specific paths were removed from the
  working copy of build-profile.json5 after an external private backup.
  Existing published history is unchanged. Previously published credentials
  require owner-side revocation or rotation before production signing.
- Unsigned IPA/HAP, ad-hoc macOS packages and unsigned desktop installers
  must retain their actual signing classification. No production signing
  or device installation success has been established.

The historical request to replace or supplement this baseline is fulfilled
by the exact-SHA observation above. Failed checks, missing installers and
missing Flutter intermediates remain open in that current assessment.
