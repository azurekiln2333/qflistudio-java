# Shared OHOS receiver: hosted source-sync and package receipt

Date: 2026-12-04. **Frozen scoped PR receipt: source synchronization and
unsigned application packaging only.** The two receiver suites passed, the
real OHOS package job succeeded, and all three specified runs completed
successfully. Individual HAP/APP SHA-256 values are not exposed by the inspected
job logs or check-run API. Their absence is recorded below, not replaced by an
artifact-envelope digest.

This receipt does not activate the shared Java adapter or establish compiled
reachability of unreferenced receiver files, runtime/device behavior, Next UID
execution, release promotion, production signing or final-main acceptance.
Primary run metadata was re-read at `2026-12-04T12:16:24Z`.

## Immutable source identities

| Boundary | Exact identity |
| --- | --- |
| Repository / PR | `azurekiln2333/qflistudio-java`, PR `2`, `pull_request` |
| PR source head | `bbd1169d9bc1f849f0e0b9e148ebf49c3eae3ab1` |
| Actual checkout in all three cited job logs | `dc90968fbbb6f3aa3246690e787d6b77aa00a920` |
| PR base | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| Source-head and PR-merge tree | `edf9936f29fab4d90c16241f2256b66a5bbbbad7` |
| Dedicated Core source checkout | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`, directory `qfli-toolchain-core` |
| Unchanged product Core checkout | `8e031313ffc8d531c5a6b4d131f721f35da04c86`, directory `qflistudio-core` |
| Actual upstream synchronization tool | `tool/interop/sync_ohos_receiver.py`, blob `b7d499d16ea0d674107c3cc73b2a9c3fc18872dd` |
| Immutable upstream source set | `interop/ohos/receiver/v1`, exactly `10` files |
| Generated consumer directory | `ohos/entry/src/main/ets/interop/shared/core` |
| `CORE-SOURCE-MANIFEST.json` SHA-256 | `075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de` |

The source log records checkout SHA `dc90968f...` at `11:27:49.8439558Z`.
The OHOS log records it at `11:28:01.3251856Z`; the interop log records it at
`11:27:51.0985562Z`. Each preceding checkout message says that the PR head
was merged into the base above. The pinned Git commit API confirms the two
parents and tree. This is a synthetic PR test merge, not a merge into main.
Run APIs and artifact `workflow_run.head_sha` identify the PR head, not the
actual merge checkout. [S][O][I][M]

The OHOS log separately records product Core `8e031313...` at
`11:28:04.0899172Z` and dedicated Core `97cad7ed...` at
`11:28:05.8603823Z`. The independent source checkout does not advance the
product dependency. The accepted Core contents API confirms the upstream tool
blob and ten source files. [O][C]

At the Java source head, the relevant file blobs are:

| File | Git blob |
| --- | --- |
| `tools/ci_ohos_receiver.py` | `65c94bab163177df4c5b51df135bda1fd1a78d85` |
| `tools/ci_ohos_receiver_tests.py` | `36ac8a42aefdf14b2e41879e84750ad7538f767d` |
| `tools/ci_ohos_receiver_package_tests.py` | `3892bf0cfdca68bc081fcb676d4cbea91498c9eb` |
| `tools/ci_app_package.py` | `ac3e3c7efbc2817efaf742fef75d293276b53ebc` |
| `.github/workflows/app-package.yml` | `c46e8a97c7f590ff452ae2f1fa3991f9a041005e` |
| `.github/workflows/cloud-checks.yml` | `057fd95441e00c8c5396abf456112c10178add62` |

## Completed primary runs

All three run APIs report the exact PR source head above, attempt `1`, event
`pull_request`, and final state `completed/success`. All started at
`2026-12-04T11:27:42Z`. The following are API `updated_at` values, not an
invented run-level `completed_at` field. [R]

| Workflow | Run / attempt | Final API state | API updated at (UTC) | Job inventory |
| --- | --- | --- | --- | --- |
| Cloud checks | `47325429399` / `1` | `completed/success` | `2026-12-04T11:31:53Z` | `3/3` successful |
| Application packages | `47325428170` / `1` | `completed/success` | `2026-12-04T11:42:56Z` | `8/8` successful |
| Java OHOS interop | `47325428168` / `1` | `completed/success` | `2026-12-04T11:28:06Z` | `1/1` successful |

The attempt-specific jobs APIs identify twelve successful jobs across these
runs. This includes the complete application matrix, not just its OHOS job:

| Run | Job | Job ID | Completed at (UTC, 2026-12-04) |
| --- | --- | --- | --- |
| Cloud | Flutter / analysis | `145015250314` | `11:29:47Z` |
| Cloud | Workflow and packaging contracts | `145015250688` | `11:30:47Z` |
| Cloud | Flutter / tests | `145015250737` | `11:31:52Z` |
| Application | targets | `145015244372` | `11:27:55Z` |
| Application | Java toolchain / Android candidate | `145015355485` | `11:31:57Z` |
| Application | Package / linux | `145015355533` | `11:32:07Z` |
| Application | Package / windows | `145015355534` | `11:33:02Z` |
| Application | Package / android | `145015355561` | `11:35:07Z` |
| Application | Package / ohos | `145015355596` | `11:33:40Z` |
| Application | Package / ios | `145015355626` | `11:42:55Z` |
| Application | Package / macos | `145015355627` | `11:40:27Z` |
| Interop | host-contracts | `145015243770` | `11:28:05Z` |

The three scoped evidence jobs use GitHub-hosted `ubuntu-24.04`. Source job
`145015250688` ran `11:27:46Z`–`11:30:47Z`; OHOS job `145015355596` ran
`11:27:58Z`–`11:33:40Z`; interop job `145015243770` ran
`11:27:45Z`–`11:28:05Z`. No final-main result is inferred. [J]

## Actual hosted suites and their limits

Source-job step `10`, **Test actual shared OHOS receiver synchronization and
drift refusal**, succeeded. Its log prints the actual commands for both
receiver suites at `11:29:28.7113199Z`–`11:29:28.7114791Z`. [S][J]

| Actual suite | Result in primary log | Evidence locator |
| --- | --- | --- |
| `python -B tools/ci_ohos_receiver_tests.py` | `Ran 11 tests in 5.606s`, `OK` | source raw-log lines `3354`–`3356`, `11:29:34.5097997Z`–`11:29:34.5098342Z` |
| `python -B tools/ci_ohos_receiver_package_tests.py` | `Ran 7 tests in 4.112s`, `OK` | source raw-log lines `3359`–`3361`, `11:29:38.8624248Z`–`11:29:38.8624755Z` |
| Existing `tools/ci_contract_tests.py` | `Ran 33 tests in 0.127s`, `OK` | source raw-log lines `3780`–`3782`, `11:30:38.2273702Z`–`11:30:38.2274327Z` |

The eleven helper cases execute the actual accepted upstream sync/check tool
against immutable Git inputs. They assert the exact ten-file set and source
bytes, generated metadata bytes, repeated before/after checks, missing or
modified source/metadata refusal without repair, required existing evidence,
wrong HEAD/tool refusal, unsafe/aliased/hardlinked paths, preserved peer files,
unknown report/phase refusal, and the hosted guard. The primary log names all
eleven passing cases at lines `3341`–`3351`. [S][T]

The seven packaging cases retain the real helper and real upstream sync/check.
They cover valid before/after checks, missing/modified/extra source, drift
introduced at either compiler boundary, stale successful receipts, and
preparation-identity disagreement. Their product/Flutter identity, historical
unsigned-profile boundary, compiler and collection are doubles. Passing these
seven cases establishes guard orchestration, not real compilation or package
contents. The separate real OHOS job supplies the build/package result below.
The test source states and asserts this boundary. [T]

Interop job `145015243770` passed its existing three-file Node host-contract
suite: `22` tests, `22` passed, `0` failed, `740.581242ms`, at
`11:27:56.7431041Z`–`11:27:56.7433040Z`. Its separate
`tool/verify_interop_background.cjs` command also completed successfully.
These are existing host/legacy regressions, not acceptance of a newly activated
shared receiver or a new Java adapter. [I]

## Real synchronization and live build guards

The OHOS job API marks step `9`, accepted receiver checkout, and step `10`,
**Synchronize and check the exact shared OHOS receiver bytes**, successful.
Step `10` ran `11:28:05Z`–`11:28:06Z`; its primary log prints
`python tools/ci_app_package.py prepare-ohos-receiver` at
`11:28:05.9792364Z`. [O][J]

At the pinned source, `ci_app_package.py:1147-1165` calls the real receiver
helper and compares preparation/live-check identity. Its `build():1168-1207`
requires the product/SDK/native inputs, checks the current receiver tree
**before** Flutter builds the HAP, assembles the APP, checks the current tree
**after** both compiler commands, then collects inspected packages. Failure
raises and prevents accepted collection/upload. [P]

| Phase | Actual pinned operation | Hosted evidence |
| --- | --- | --- |
| `prepare` | Actual upstream `--sync`, then `--check`; preserve exact manifest/digest snapshots | successful package step `10` and real-helper tests |
| `before-build` | Fresh upstream `--check`; no source or snapshot repair | mandatory call before Flutter in the successful real build step `16`; passing drift/refusal fixtures |
| `after-build` | Fresh upstream `--check`; compare source/metadata again before collection | mandatory call after Hvigor in successful step `16`; passing both compiler-boundary drift fixtures |

The actual upstream command is the current Python executable with `-I -B`,
the pinned Core tool path, `--sync` or `--check`, `--core-root`, full accepted
`--core-ref`, and the consumer ETS root. The helper verifies accepted HEAD,
tool blob and working tool bytes around invocation, reads immutable source
blobs, and requires exactly ten destination source files plus the two metadata
files. It does not implement a second manifest generator. [H][T][C]

`CORE-SOURCE-MANIFEST.json` is canonical UTF-8 with **no terminal LF** and the
SHA-256 above. `CORE-SOURCE.sha256` is that lowercase 64-character digest
followed by **one LF**, exactly `65` ASCII bytes. The helper tests execute
upstream generation and assert those exact bytes and identical report
snapshots. This receiver digest-file format is distinct from the no-LF
capability-producer digest format. [H][T][C]

Preparation and live-check DTOs use `status=checked`, `checkStatus=passed`,
the phase, accepted revision/path/tool blob, `fileCount=10`, manifest digest,
and `licenseStatus=absent_at_accepted_source`. The accepted source has no
applicable LICENSE file. No applicable receiver LICENSE is copied, no vendor
license is substituted, and no receiver `licensePath` or `licenseSha256` is
claimed. This absence classification is resolved; it is not a license hash or
redistribution approval. Unrelated product/native license handling remains
separate. [H][T][C]

**Visibility distinction:** the outer package CLI captures upstream command
output into `reports/receiver/*-check.log` and writes DTOs into provenance and
phase JSON files; it does not print those DTOs to the inspected main job log.
The real before/after execution result is established by pinned mandatory
control flow plus the successful enclosing build/package step, not by a claim
that those individual production DTO/log payloads were directly read here.
No artifact payload was read. [H][P][O][J]

## Real OHOS package build, signing and per-file hash visibility

The restored selected SDK identifies release `26.0.0.821`, API `26`, archive
SHA-256 `0cbdf7ac5c1be1e42694d448ffaee0c0be0ba9a948197e2bc5b61ca5bdc481f2`
in the primary SDK declaration report at `11:29:18.2512915Z`. This is SDK
metadata, not device identity evidence. [O]

The real build command is `flutter build hap --release --target lib/main.dart
--no-pub --no-codesign --target-platform ohos-arm64`. The log reports
`Built build/ohos/hap/entry-default-unsigned.hap (156.1MB)` at
`11:32:13.8369550Z`. Hvigor then runs `assembleApp` with the pinned release
properties and reports `BUILD SUCCESSFUL in 1 min 5 s 434 ms` at
`11:33:19.8583162Z`. The log also reports `No signingConfig found for product
default` at `11:33:19.8580187Z` and `11:33:19.8582508Z`. [O]

| Package path declared by pinned collector | Per-file SHA-256 in inspected primary log/API | Signing scope |
| --- | --- | --- |
| `packages/qflijvmx-ohos-arm64-v8a-unsigned.hap` | **Not exposed; not recorded as an observed hash** | unsigned; signing required before device installation |
| `packages/qflijvmx-ohos-arm64-v8a-unsigned.app` | **Not exposed; not recorded as an observed hash** | unsigned; signing required before device installation |

The successful build step includes the pinned HAP and APP inspections, saved
pre-build native-input comparisons, unsigned archive checks, APP inner-HAP
checks and receipt collection. These are source-enforced executed package
gates, not an independent local reinspection of their archive contents.
`ci_app_package.py:1001-1003,1014-1101,1265-1294` records package SHA-256 values
in `provenance.json`, `SHA256SUMS` and the job step summary, but does not print
them to stdout. The inspected check-run API has `output.summary=null`,
`output.text=null`, and `output.title=null`. [P][K]

Therefore this receipt records **no individual HAP/APP digest or signer
certificate fingerprint**. The immutable package envelope below is not either
file's digest. Closing per-file hash visibility requires a GitHub-hosted text
export of this exact run/attempt's package provenance or SHA256SUMS; it does
not authorize a workstation artifact download. [A][K]

## GitHub artifact envelopes

Only artifact API metadata and upload-log output were read. All four listed
envelopes report `expired=false` at inspection. Requested retention is `14`
days. Each artifact name below ends with the actual PR merge checkout and
attempt; each API `workflow_run.head_sha` binds the distinct PR head above.
The `SHA-256` column hashes the uploaded archive envelope, not an inner HAP,
APP, receiver source file or source manifest. [A][S][O]

| Exact artifact name | Artifact ID | Bytes | Envelope SHA-256 | API expiry (UTC) |
| --- | --- | --- | --- | --- |
| `packages-ohos-dc90968fbbb6f3aa3246690e787d6b77aa00a920-1` | `15834829321` | `267460430` | `b831726fb59cd2de4b6bb5177cf7720eb0b4b541e27e59ac6cf77367adf7e9ea` | `2026-12-18T11:33:24Z` |
| `flutter-intermediate-ohos-dc90968fbbb6f3aa3246690e787d6b77aa00a920-1` | `15834989345` | `51634378` | `35f9ab9614f59a336905647996b3cf0d944fdb48db2b08c6afadacd0e3bdc924` | `2026-12-18T11:33:27Z` |
| `package-evidence-ohos-dc90968fbbb6f3aa3246690e787d6b77aa00a920-1` | `15835019241` | `54895` | `e965b04fed3af58ff921fe599d481944a6f1f222b2d0910fb95bef04063364ec` | `2026-12-18T11:33:29Z` |
| `cloud-source-checks-dc90968fbbb6f3aa3246690e787d6b77aa00a920-1` | `15836294740` | `17345` | `993843409a38279b05a6d7f7ff29ee140cf58f1370c7d2114912a2d5a470e90a` | `2026-12-18T11:30:41Z` |

The OHOS upload log independently prints the first three IDs and matching
digests at `11:33:26.7873206Z`–`11:33:30.1041897Z`. Its final upload-evidence
environment records `JOB_STATUS=success` at `11:33:30.1226723Z`. The source
log prints its envelope digest at `11:30:42.3395457Z` and ID at
`11:30:42.8276504Z`. The interop artifacts API reports `total_count=0`. [A]

## Preserved acceptance ceilings

- Accepted shared source synchronization and real unsigned application
  packaging are covered at this PR source and test merge only.
- Synchronizing ten ETS files does not activate the shared Java adapter or
  prove that unreferenced receiver files are compiler-reachable or present as
  executable shared receiver code in the final application.
- The receiver guard suites do not establish Java-port activation, caller
  authentication, OS grants, installed-package identity or shared protocol
  behavior on an OHOS runtime/device.
- Legacy host regressions and selected-SDK packaging do not establish Next UID
  API 29 or actual 16 KiB x86_64 execution, OHOS device execution, release
  verifier/promotion, signer-set equality, central production signing or main.
- Product Core `8e031313...` remains distinct from dedicated accepted source
  `97cad7ed...`. No product pin wave or new advertised OHOS action is accepted.
- `licenseStatus=absent_at_accepted_source` supplies no LICENSE file/hash and
  no redistribution approval. Individual HAP/APP hashes remain unobserved by
  this permitted log/API-only inspection.

## Exact primary evidence coordinates

All API paths below are GETs under
`https://api.github.com/repos/azurekiln2333/qflistudio-java/`, unless a Core
repository is explicitly named. Raw-log line locators count the newline-split
response of the corresponding `actions/jobs/{id}/logs` endpoint from line 1;
timestamps and step names are also supplied above.

- **[R] Runs:** `actions/runs/47325429399/attempts/1`,
  `actions/runs/47325428170/attempts/1`, and
  `actions/runs/47325428168/attempts/1`.
- **[J] Jobs and steps:** each run's `attempts/1/jobs?per_page=100`, plus
  `actions/jobs/145015250688`, `actions/jobs/145015355596`, and
  `actions/jobs/145015243770`.
- **[S] Source log:** `actions/jobs/145015250688/logs`.
  [Job UI](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47325429399/job/145015250688).
- **[O] OHOS log:** `actions/jobs/145015355596/logs`; checkout at
  `11:28:01.3251856Z`, product Core at `11:28:04.0899172Z`, dedicated Core at
  `11:28:05.8603823Z`, prepare command lines `540-556`, actual build
  `3654-3825`, and uploads `3849-4053`.
  [Job UI](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47325428170/job/145015355596).
- **[I] Interop log:** `actions/jobs/145015243770/logs`; checkout `128-131`,
  Node suite `183-218`, background command/results `219-338`.
  [Job UI](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47325428168/job/145015243770).
- **[M] Merge identity:** `git/commits/dc90968fbbb6f3aa3246690e787d6b77aa00a920`.
- **[A] Artifact metadata only:** `actions/runs/47325428170/artifacts?per_page=100`,
  `actions/runs/47325429399/artifacts?per_page=100`, and
  `actions/runs/47325428168/artifacts?per_page=100`. No `/zip` payload request.
- **[K] Check-run visibility:** `check-runs/145015355596`, which reports
  success and null summary/text/title rather than package SHA-256 values.
- **[H] Pinned helper:** `contents/tools/ci_ohos_receiver.py?ref=bbd1169d9bc1f849f0e0b9e148ebf49c3eae3ab1`.
- **[P] Pinned packaging:** `contents/tools/ci_app_package.py?ref=bbd1169d9bc1f849f0e0b9e148ebf49c3eae3ab1`;
  matching workflow `contents/.github/workflows/app-package.yml` at the same
  `ref`, lines `301-351`; package prefix in `tools/ci_app_installers.py`.
- **[T] Pinned assertions:** `contents/tools/ci_ohos_receiver_tests.py` and
  `contents/tools/ci_ohos_receiver_package_tests.py`, each with exact query
  `?ref=bbd1169d9bc1f849f0e0b9e148ebf49c3eae3ab1`.
- **[C] Accepted Core source:** GETs under
  `https://api.github.com/repos/azurekiln2333/qflistudio-core/` for
  `contents/tool/interop/sync_ohos_receiver.py`,
  `contents/interop/ohos/receiver/v1`, and root `contents`, each with exact
  `?ref=97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`.

Only this authored research file is a candidate edit. No Git write, local
build/test/analyzer/content linter, dependency/SDK installation, artifact
payload download or WSL invocation was performed. `icon/` and peer-owned
paths are excluded. Main owns documentation/spec/workflow integration and Git.
