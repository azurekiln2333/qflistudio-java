# Application packaging and cloud-check contract

## Current Android release scope (user decision, 2026-12-02)

The user explicitly approved one release APK for the supported `arm64-v8a`
and `x86_64` architectures. The current target is `arm64-v8a-x86_64`, not
`universal`. This decision supersedes the earlier three-ABI blocker throughout
this specification for current delivery. The dated failures below retain their
original scope and remain failed evidence.

`ANDROID_ABIS` drives the Flutter target list, same-run native restoration and
exact package ABI coverage. Both ABIs require verified native provenance,
licenses/modules, ELF64 identity, saved JDK/data hash equality and all other
package checks. Gradle keeps every packaged `.so` byte with
`jniLibs.keepDebugSymbols += "**/*.so"`. Do not replace saved hashes with
post-build copies or accept stripped JDK differences. Keep debug release signing
and applicationId `com.azurekiln.qfli.jvmx` unchanged.

Preflight/provenance and job summaries state the supported architectures and
explicit ARMv7 follow-up. Hosted regressions require both native restore calls
from one successful native run, both packaged ELF machine identities, rejection
of missing/extra ABIs and rejection of native tampering for each supported ABI.
A real hosted APK build, strict inspection and upload remain acceptance gates.

Future work: add a separately reviewed ARMv7 OpenJDK recipe, pinned 32-bit
inputs/notices, ELF32 staging/restore/package validation, Android launcher
selection and hosted native/application evidence before offering a three-ABI
universal APK. This rollout adds no ARMv7 recipe and claims no ARMv7 support.

## Scope and authorization

This is the scoped design and execution note for CI peer w5W:p3 under
`.trellis/tasks/11-26-github-cloud-migration`. Execution was authorized by the
2026-11-27 unified migration directive. No new task is created. The original
`11-17-app-package-ci/prd.md` remains the architecture/format authority. Its
`audit.md` and `design.md` are absent. The migration task's `audit.md` supplies
the recorded CI audit. No absence is treated as a passed gate.

Ownership is `.github/workflows` except `interop-check.yml`, `tools/ci_*`, and
this specification. The coordinator owns manifests, core path/version policy,
Git operations, publication, source signing sanitization and final acceptance.
No peer changes native recipes, Android ABI filters, other repositories or the
target checkout. All builds, tests, analyzers, dependency hydration and artifact
downloads run on GitHub, never on the local machine.

## Behavior gap and design

The initial drafts had eight architecture jobs, no application workflow, an
incomplete native restore module and a missing installer module. The source now
has six platform jobs. Keep `fail-fast: false`. A job uploads accepted packages only
after release compilation and content inspection. Failures upload diagnostics
and provenance, not a partial package labeled successful.

| Platform | Architectures in one package | Required formats | Signing |
| --- | --- | --- | --- |
| Android | arm64-v8a, x86_64 | release APK, supported ABIs only | debug key, not store signing |
| iOS | arm64 | IPA with Payload/Runner.app | unsigned |
| OHOS | arm64-v8a | HAP and APP container embedding that HAP | unsigned |
| Linux | x86_64 | tar.gz and deb | unsigned |
| Windows | x86_64 | ZIP and installer EXE | unsigned |
| macOS | arm64 and x86_64 | universal app in DMG | ad hoc, not notarized |

Historical Android scope required a three-ABI universal APK and failed
preflight because the native recipes/staging and application support only
arm64-v8a and x86_64. The 2026-12-02 user decision above replaces that blocker
for current delivery. ARMv7 implementation remains separate reviewed work.

Use sibling checkouts `qflistudio-java` and `qflistudio-core`. The Dart package
stays `qfli_studio_core`. The root application must override both `re_editor`
and `xterm` to `../qflistudio-core/vendor/re_editor` and
`../qflistudio-core/vendor/xterm`. A core package's overrides do not propagate
to its consuming application. Verify the core checkout at immutable
`8e031313ffc8d531c5a6b4d131f721f35da04c86`, authorized by the second core wave
on 2026-11-28. This supersedes the earlier core-last pin. Historical results
below retain their original revisions; new consumer results must use this pin.

Use the accepted Flutter-OHOS tag `3.41.10-ohos-1.0.1` and verify framework SHA
`adaf911c35c9136a7d18fc424d714c9ec7724e60`. Its source metadata pins upstream
engine `42d3d75a56efe1a2e9902f52dc8006099c45d937` and OHOS/har engine
`3fb08d34b6f96a15fbb219b903c9d0ab37b6c2e0`. Keep the verified immutable native
hooks tooling override instead of trusting its movable SDK dependency tag.
`code_assets` and `hooks_runner` use repository
`https://gitcode.com/openharmony-sig/fluttertpc_dart_native`, paths
`pkgs/code_assets` and `pkgs/hooks_runner`, and exact ref/resolved-ref
`9d2eaf45940e5042637b3387b18292ed39223a4a`. Reject conflicting tooling package
records in the active `packages/flutter_tools` lock. The root SDK lock is retained
as evidence, but its separate reference graph is not an active bootstrap identity.
Dart's version token must equal `3.11.5`, not just start with that string. Verify all three engine identity files before SDK use.
These checks preserve the accepted pins; they do not change native recipes.

Native restore accepts only successful same-repository `Native OpenJDK` runs.
Check runtime artifact names, expiry, API size/digest, internal SHA256SUMS,
provenance, recipe/staging input identity, ELF architecture, legal/module data
and OHOS mirror equality. Never authenticate a storage redirect with the API
token. Reject diagnostic-only artifacts. Restore all required ABIs from one
successful run. Do not silently fall back from an explicitly requested run.

A weekly native build refreshes 14-day inputs. A successful trusted main native
run can trigger packaging at its exact commit. Manual dispatch selects one
platform or all six and can name a native source run. Checks have their own
workflow and do not depend on an Android package becoming feasible.

The tracked OHOS profile keeps `signingConfigs` empty and defines no
product-level `signingConfig`. Preserve that profile. The unsigned OHOS path
loads no signing secret or local certificate. Build the HAP with the pinned
Flutter SDK, then run this Hvigor command from `ohos/`:

```text
hvigorw assembleApp -p product=default -p buildMode=release --no-daemon -p FLUTTER_TARGET=lib/main.dart -p TARGET_PLATFORM=ohos-arm64 -p DART_OBFUSCATION=false -p TRACK_WIDGET_CREATION=false -p TREE_SHAKE_ICONS=true -p PACKAGE_CONFIG=.dart_tool/package_config.json
```

Pass the pinned Flutter release properties `DART_OBFUSCATION=false`,
`TRACK_WIDGET_CREATION=false`, `TREE_SHAKE_ICONS=true` and
`PACKAGE_CONFIG=.dart_tool/package_config.json` to Hvigor, in addition to the
target and product properties. Require the direct Hvigor output at
`ohos/build/outputs/default/ohos-default-unsigned.app`. Inspect the standalone
HAP and the APP's one embedded HAP against the same pre-build
native-input hash record. Require bundleName `com.azurekiln.qfli.java` in the
HAP module metadata and APP `pack.info`. Reject signature metadata, ZIP signing
blocks, unsafe or duplicate entries, malformed archives, invalid ELF identities
and any JDK library/data hash mismatch. APP assembly rewrites the inner HAP's
`pack.info`; compare SHA-256 for every other inner-HAP file against the
standalone HAP. Upload both inspected files as `*.hap` and `*.app`. Unsigned
IPA/HAP/APP, ad hoc DMG and unsigned EXE/DEB do not prove store readiness or
installation.

Extract the embedded HAP into a dedicated hosted inspection scratch directory
outside the final package staging directory. Keep only the declared standalone
HAP and APP in `packages/`; the extracted HAP is inspection input, not a release
artifact or receipt. Reject APP containers with zero or multiple inner HAPs.
Match signer metadata only at archive-root `META-INF/` signing-file locations.
The ZIP local-member layout check rejects signing blocks and trailing bytes
independently. Keep ordinary `.pem`, `.der` and `.mf` assets.
Desktop distributions require a host JDK. iOS has no Java runtime.

## Executable cloud interface and dependency-lock evidence

### 1. Scope and triggers

This interface applies to `ci_app_package.py`, its owned workflows and
`ci_contract_tests.py`. Every executable command below runs on GitHub-hosted
runners only. Local activity is source review and scoped editing.

`cloud-checks.yml` runs on main/CI-branch pushes to application, test, platform,
native, script, helper and workflow paths, or manual dispatch. Include `ohos/**`
so changed production host-contract sources cannot bypass the source job.
Include `scripts/**` and `tool/verify_*` for verifier changes.
`app-package.yml` also watches its imported OHOS verifier and `LICENSE`.
Native completion uses the trusted main head SHA for the application checkout,
not the default-branch workflow SHA. Failed/untrusted native completions do not
start packaging. A filtered native dispatch may omit required OHOS inputs and
must not be treated as a complete source run.

### 2. Signatures

- `python tools/ci_app_package.py targets --selection all|<target>` emits the
  six-row matrix and immutable `core_ref` through `GITHUB_OUTPUT`.
- `python tools/ci_app_package.py preflight|init|setup-flutter|prepare|build`
  acts on `QFLI_TARGET`; `setup-ohos` and `native-inputs --native-run <id>`
  supply mobile inputs. `finalize --job-status success|failure|cancelled`
  withdraws packages after failed/incomplete builds.
- `--output-dir <path>` selects reports/provenance output. Checks use
  `$RUNNER_TEMP/app-check`; packages use `build/app-package/<target>`.
- `validate_app_lock(text)` rejects missing/duplicate or incorrectly resolved
  core, re_editor and xterm package records in Pub's generated lock format.
- `report_resolved_lock(source, reports, name)` returns normalized lock text
  and its evidence record. It does not download an artifact.

### 3. Environment and evidence contract

`GITHUB_ACTIONS=true`, `QFLI_TARGET`, `RUNNER_TEMP` and the standard GitHub
repository/run environment identify the hosted invocation. Only native restore
receives `GH_TOKEN`, with read-only Actions/contents access. Flutter subprocesses
must not inherit that token. Keep the authorized second core wave and SDK pins above.
The source job installs `typescript@4.9.5` in runner scratch storage and passes
`QFLI_TYPESCRIPT` to `node --test test/*.cjs`. Node is `24.14.1`. The host tests'
old workstation fallback is not a cloud dependency source.

After successful application `flutter pub get`, require a nonempty lock file.
Require each package's own `source: path`, expected relative path, and
`relative: true`. Core is `direct main`; re_editor/xterm are
`direct overridden`. A matching path elsewhere in the file is not proof.
Always retain `reports/app-pubspec.lock`. Print its complete UTF-8/LF text in a
log group, without the command runner's 12,000-character tail limit:

```text
QFLI_LOCK_BEGIN app-pubspec.lock sha256=<64-hex> bytes=<UTF-8-byte-count>
<complete resolved pubspec.lock>
QFLI_LOCK_END app-pubspec.lock
```

`resolved_app_lock` in provenance contains `report`, `sha256`, `bytes`,
`encoding`, `newlines`, and `job_log_marker`. The active Flutter bootstrap lock is `flutter-tools-pubspec.lock`, because
`bin/internal/shared.sh` runs `pub upgrade` in `packages/flutter_tools`. Retain
`flutter-root-pubspec.lock` as complete evidence, but do not require its
repository reference graph to match the active tooling graph. The active lock
must bind each tooling package to the exact repository, subpath, `ref`, and
`resolved-ref` listed above.

Suppress Actions command interpretation with a random stop/resume token while
printing lock text. Reject text that would need credential/control-character
redaction before printing or copying it. Do not silently redact a lock and claim
its bytes are exact. Publish public lock evidence before resolution validation
so a mismatch remains diagnosable. A failed pub get is not resolved evidence.

The coordinator reads job log output or GitHub log APIs and extracts only the
application marker's contents. Normalize that text to UTF-8/LF before comparing
the declared digest/byte count on GitHub. Review the generated lock for the same
Java/core/SDK identities. Then the
coordinator may update the stale committed `pubspec.lock` in a follow-up source
change. Do not run local pub get, hand-invent transitive entries, or download a
report/package artifact. Updating the lock requires renewed cloud checks.

### 4. Validation and error matrix

| Condition | Required behavior |
| --- | --- |
| A supported Android ABI lacks verified native inputs or package coverage differs from arm64-v8a/x86_64 | Fail restore/inspection; ARMv7 is separate follow-up |
| pub get fails | Preserve command failure; do not claim a resolved lock |
| Resolved lock absent/empty | Fail; do not set `dependencies_prepared` |
| Path appears in a comment or another package | Reject incorrectly resolved package record |
| Active Flutter tooling record is missing or conflicts with its repository/path/ref/resolved-ref pins | Reject SDK setup |
| Lock contains credential-bearing or unsafe text | Fail before exposing or copying the text |
| No pinned host transpiler or missing `QFLI_TYPESCRIPT` | Host source job is not a pass |
| Native recipe/staging identity differs | Regenerate native inputs; do not bypass identity checks |
| No new cloud run at the candidate revision | Report pending, never accepted |

### 5. Good, base and bad cases

- Good: the active `flutter_tools` lock resolves both tooling overrides with
  exact identities. The root SDK lock remains complete diagnostic evidence.
- Bad: the active tooling lock contains the expected SHA followed by extra
  characters, a wrong package path, or a conflicting repository. Reject setup.
- Base: an unrelated root SDK lock may use hosted tooling records because
  Flutter's bootstrap does not use that lock for `flutter_tools`.

### 6. Required tests and assertion points

Run `python tools/ci_contract_tests.py` in the hosted source job only. Regressions
assert package-specific app path/source identity, active Flutter tooling lock
identity, missing-lock failure after pub get, complete log text beyond 12,000
characters, digest equality, sensitive-text refusal, exact Dart/tooling identity
and host-transpiler wiring. Existing tests
retain the six-target matrix, Android ABI blocker, native corruption/ELF rejection,
IPA modes/links, installer archive read-back and cross-run evidence distinction.
Run actionlint, Python/shell checks, complete Flutter analysis/tests, native
verification and real installer inspections on GitHub before acceptance.

### 7. Wrong versus correct

Wrong: copy a lock into a GitHub artifact and require a local artifact download
to repair the source lock. Correct: expose the full resolved lock in job logs
with immutable input identities and a checksum, then review a source-only update.

Wrong: search a whole lock for a path or a SHA substring. Correct: bind each
path/ref to its package record, reject conflicting values and fail closed.

## Mobile package identity after native restore

### 1. Scope and observed failure

This finite correction belongs to peer w5W:p5 under the migration task. Its
only candidate files are `tools/ci_app_package.py`, `tools/ci_contract_tests.py`
and this specification. It changes no workflow, dependency pin, native recipe,
platform configuration or lock file. Local work is source review and editing.

P2's read-only log inspection at Java revision
`7c6cafd905e5f26acde3d37cdf576903e044ba16`, Application packages run
`45990448453`, OHOS job `140476835132`, reports:

```text
✓ Built build/ohos/hap/entry-default-unsigned.hap (149.9MB).
ohos: build failed: The packaged native library differs: libapp.so
```

That is compilation evidence, not accepted package inspection. The old helper
called every post-build `ohos/entry/libs/<abi>/*.so` a staged JDK library.
Flutter writes application/native-asset output into that directory. Its
`libapp.so` comparison therefore did not establish JDK artifact corruption.
P4 independently confirmed this source boundary before reviewing the fix.
The queried build segment contains no `StripNativeLibs` or `DoNativeStrip`
entry. Neither that absence nor the hash mismatch proves which transformation
ran. Do not label this run as a proven strip result.

### 2. Signatures

- `mobile_native_hashes(records, platform, abi)` returns the canonical JDK
  library-name/hash map and its expected package-member/hash map.
- `inspect_mobile(package, platform, abi, native_records)` requires the saved
  `manifest['native_inputs']` list. `collect()` passes it explicitly. There is
  no post-build filesystem fallback.

### 3. Provenance and package contract

`ci_native_inputs.restore()` already saves `files` before Flutter builds. It is
an exact repository-relative-path to lowercase SHA-256 map, not a post-build
inventory. Restoration verifies artifact/recipe identity, ELF architecture and
OHOS original/mirror equality. Keep that producer and its checks unchanged.
Require exactly one record matching `(platform, abi)`. Derive direct-child
`.so` names only from `native/build/<platform>/jniLibs/<abi>/` keys. Require
`libqfli_java.so`, `libqfli_javac.so` and `libjvm.so`. Reject Flutter engine/AOT
names as JDK inputs. Require canonical `native/build/<platform>/assets/`
`jdk-<abi>.zip` and `.json` hashes. For OHOS, require the exact corresponding
`ohos/entry/libs/<abi>/` and rawfile mirror paths with equal recorded hashes.
Reject missing, malformed, nested or unexpected paths. Compare package JDK
libraries/data to these saved hashes, never freshly hashed mutable mirrors.
No JDK mismatch receives a stripping or other transform exception.

Independently require every packaged library in the selected ABI to have a
64-byte ELF64 little-endian header and the expected `e_machine`. Retain exact
ABI coverage, required Flutter/JDK members, unsigned-HAP/APP checks, ZIP integrity,
Java EE assets and data checks. `package-inspection.json` retains
`staged_jdk_libraries`, `native_comparison`, `native_files_sha256` and
`packaged_elf`. The last field maps every library name, including `libapp.so`,
`libflutter.so`, `libqfli_ohos.so` and plugins when present, to its package
`member`, `elf_class`, `byte_order`, `machine`, `bytes` and `sha256`.
Flutter/plugin identity is reported separately, not compared to the JDK input
artifact. Existing `flutter-embedded.zip` retains exact packaged Flutter bytes.
This establishes packaged content identity, not device runtime or equivalence
to an unstripped build output.

### 4. Validation and error matrix

| Condition | Required behavior |
| --- | --- |
| Missing or multiple matching restore records | Fail closed before inspecting package content |
| Missing/malformed hashes, incomplete JDK inventory, unequal or missing OHOS mirrors | Reject native-input provenance |
| Flutter/plugin files appear in mutable project libs | Do not add them to the saved JDK inventory |
| Packaged JDK library, manifest or data ZIP differs from a saved hash | Fail, even if both filesystem copies were changed |
| Packaged Flutter/plugin/JDK ELF has wrong class, endian or machine | Fail package inspection |
| Hvigor transforms a real JDK library | Keep exact-hash failure; a new equivalence contract needs separate hosted evidence |

### 5. Good, base and bad cases

- Good: packaged Flutter AOT bytes differ from a synthetic pre-package copy,
  while every verified JDK library/data hash still matches. Record packaged
  Flutter ELF identity without calling it a JDK mismatch.
- Base: exactly one complete restore record supplies all runtime/data hashes.
- Bad: mutated `libjvm.so` is also copied over both staged copies. Saved hashes
  still reject it. Missing or duplicate provenance is not permission to glob.

### 6. Required hosted regression and acceptance

The existing hosted source job runs `python tools/ci_contract_tests.py`.
Source regressions cover mixed JDK/Flutter/plugin libraries, synthetic Flutter
transformation, absent/ambiguous/malformed provenance, canonical/mirror shape,
JDK library/manifest/archive tampering, and invalid packaged ELF class/endian/
machine. They assert expected digests come from saved restore values. The
synthetic ELF fixture is not a native build or a reproduction of Hvigor strip.

After coordinator publication, require hosted source checks and a real OHOS
package run at the new revision. Require both HAP and APP inspection receipts,
both artifact checksums, the selected native source run, run/job IDs and signing
limits. This source change has no passing cloud result yet. Unsigned installation
and device execution remain open gates. No local checks or artifact downloads
are authorized.

### 7. Wrong versus correct and source evidence

Wrong: glob the populated project libs directory and compare every `.so` to
its mutable post-build copy. Correct: use the pre-build verified native hash
map only for JDK equality, and inspect/report package ELF identity separately.
Wrong: accept a different JDK hash because Hvigor may strip it. Correct: retain
the failure until a separately reviewed hosted equivalence contract exists.

Pinned primary Flutter source inspected read-only:
`https://raw.gitcode.com/openharmony-tpc/flutter_flutter/raw/adaf911c35c9136a7d18fc424d714c9ec7724e60/packages/flutter_tools/lib/src/ohos/ohos_builder.dart`.
Its `cleanAndCopyFlutterAsset` copies AOT `app.so` to project `libapp.so` and
copies native assets into project libs. Installed Hvigor source
`tasks/worker/native-strip.js` invokes SDK `llvm-strip --keep-section=.permission`
into its stripped-output directory and can copy instead. That installed source
is explanatory, not proof of the exact cloud toolchain/task path or a new pin.
The fix neither reproduces nor disables that operation.

## Scoped implementation plan

1. Complete verified native artifact selection/restoration without changing
   native build recipes.
2. Convert the existing package helper to six platform targets and the accepted
   core/Flutter pins. Add fail-closed architecture and portable-path preflight.
3. Supply real IPA, DEB, EXE and DMG recipes. Inspect universal Mach-O slices,
   bundled engine/assets/native JDK bytes and package inventories.
4. Add cloud source checks and Flutter analysis/tests using the same SDK/core
   bootstrap. Publish actual reports, not synthetic success markers.
5. Wire package, intermediate and failure-evidence artifacts, checksums,
   provenance, summaries and weekly native refresh.
6. Perform text-only review locally. Leave syntax, lint, tests, compilation and
   package validation for GitHub after the coordinator's push gate.
7. Record actual run/job conclusions and artifact expiry through the metadata-only
   Cloud evidence follow-up. Do not download package bytes to the workstation.
8. Report every pending cloud gate and provide actual run IDs only when observed.

## Implemented workflow wiring (not cloud acceptance)

- `cloud-checks.yml`: independent source-contract job and hosted Flutter analysis
  and complete-test jobs. The source job installs/passes the pinned host
  transpiler. Both Flutter jobs bootstrap the same helper/core pins as packaging;
  neither waits for Android packaging.
- `native-build.yml`: unchanged four supported native recipes, manual filters,
  weekly main refresh and 360-minute hosted compilation timeout.
- `verify-native-artifacts.yml`: trusted successful main push/schedule follow-up,
  manual source-run fallback and retained verification text (not redundant native
  archive uploads).
- `app-package.yml`: exactly six platform matrix rows, fail-fast disabled,
  architecture preflight, verified native restore, release compilation,
  installers, checksummed package/intermediate artifacts and failure diagnostics.
- `cloud-evidence.yml`: follows completed owned main workflows or a manual run ID.
  `ci_cloud_evidence.py` records actual jobs, artifact IDs/digests/expiry and
  missing/failed platforms without downloading runtime or package contents.
- `ci_contract_tests.py`: cloud-only regressions for the six-target matrix,
  Android blocker, immutable pins, sanitized OHOS profile, archive traversal,
  checksum corruption, wrong ELF architecture, IPA modes/links, tar/ZIP read-back,
  cross-run evidence identity and artifact-local checksum inventories.

Package content inspection includes native ELF/PE identity, all shipped macOS
Mach-O slices, packaged mobile JDK hashes and data manifests, OHOS HAP/APP
unsigned identity and embedded-HAP payload equality, IPA payload identity,
tar/ZIP read-back, DEB extraction identity and
read-only DMG verification. The IPA recipe removes pre-existing framework
signatures in the disposable cloud bundle, rejects provisioning profiles and
rechecks Mach-O load commands without a key. The Windows cloud recipe silently installs and
uninstalls its EXE in job scratch storage and compares payloads; it does not
launch the GUI. These are recipe intentions until actual cloud execution passes.

## Evidence availability, retention and regeneration

GitHub's default artifact retention is 90 days. Every workflow here instead
sets `retention-days: 14` explicitly for packages, Flutter intermediates,
diagnostics and check reports. Existing native artifacts also explicitly use
14 days. A repository default does not replace an action's individual retention
value; the permitted repository/organization maximum still bounds that value.
Keep explicit settings so retention is reviewable and storage usage remains
bounded. Check each artifact's actual `expires_at` in the API.
Artifact expiry is independent of source retention. Download links
appear in the run summary only after upload; a failed or skipped upload has no
successful package link. GitHub access and a non-expired artifact are required.
No local artifact download is authorized by this contract.

Preserve run ID, attempt, head SHA, workflow/job conclusion, artifact ID/name,
API digest, expiry, package checksums, signing state and native source run in
handoff evidence. A source workflow is not run evidence. A failed run with logs
is not an accepted installer. Never invent a run ID or infer device execution.

After expiry, dispatch `Native OpenJDK` on the desired published main commit,
wait for success and OHOS verification, then dispatch application packaging
with that source run. Recipe mismatch requires regeneration, not bypassing the
check. Weekly schedules are best effort: GitHub may delay them, and public
repository schedules can be disabled after 60 days without repository activity.
Do not treat schedules as an availability guarantee. Manual `workflow_dispatch`
on main is the required fallback when a schedule is disabled, missed or fails.

## Observed baseline evidence (metadata only, 2026-11-27)

The GitHub API reports Native OpenJDK run `44166620205` successful at
`41cbb8c502e86b4300394359eb0509f4dd42ba0f`. Runtime artifacts are currently
reported unexpired; no archive bytes were downloaded locally.

| Runtime artifact | Artifact ID | Actual expiry (UTC) |
| --- | --- | --- |
| native-android-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367735489 | 2026-12-01T20:25:30Z |
| native-android-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14368115439 | 2026-12-01T20:28:23Z |
| native-ohos-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14365932630 | 2026-12-01T20:18:37Z |
| native-ohos-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367425051 | 2026-12-01T20:19:57Z |

These are old native outputs, not a six-platform installer run or validation of
the new workflow source. Core-check run `45689025146` was independently queried:
completed/success at provisional core `476a30acee21dc486ee2849dd8064a7be665e4d5`.
All newly authored workflow/helper checks and package runs remain pending.

## Scoped implementation handoff

The CI peer changed only these assigned source files:

- `.github/workflows/app-package.yml` (new)
- `.github/workflows/cloud-checks.yml` (new)
- `.github/workflows/cloud-evidence.yml` (new)
- `.github/workflows/native-build.yml` (refresh trigger/timeout/evidence only)
- `.github/workflows/verify-native-artifacts.yml` (trusted refresh follow-up/report retention)
- `tools/ci_app_package.py` (completed existing draft)
- `tools/ci_native_inputs.py` (completed existing draft)
- `tools/ci_app_installers.py` (new)
- `tools/ci_source_checks.py` (new)
- `tools/ci_contract_tests.py` (new)
- `tools/ci_cloud_evidence.py` (new)
- this spec (new scoped plan/design/limits/evidence notes)

`interop-check.yml`, native recipe files, platform source, pubspec files, target
checkout and other repositories were not edited by this peer. Other agents'
concurrent edits are not part of this handoff. No local validation, build,
dependency installation, artifact download, Git staging/commit/merge/push or
delete was performed. Failed exact-text edits were read back before retry;
the corrected edits were confirmed through text reads, not executed.

The 2026-11-27 scoped check follow-up edited exactly:

- `.github/workflows/app-package.yml` (verifier and license trigger paths)
- `.github/workflows/cloud-checks.yml` (source triggers, Node pin, host transpiler)
- `tools/ci_app_package.py` (full lock logs/provenance and exact resolved identities)
- `tools/ci_contract_tests.py` (cloud-only regression source)
- `.trellis/spec/backend/app-package-ci.md` (this contract and handoff)

The follow-up read all owned workflow/helper contracts and installer source.
It did not edit native recipes, installer implementations, ABI filters, manifests
or other peers' files. No new workflow was dispatched in this source-only round.
All new assertions and recipes still need actual hosted-run results.

Coordinator cloud sequence after publication:

1. Observe/dispatch Cloud checks at the published Java SHA. Record the source,
   Flutter analysis and Flutter tests job conclusions independently. Read the
   `QFLI_LOCK_BEGIN app-pubspec.lock` log group and record its digest. The
   coordinator owns the generated-lock follow-up change and renewed checks.
2. Observe/dispatch Native OpenJDK on main with platform/ABI all. Record all four
   supported native job conclusions, runtime artifact IDs and expiry.
3. Observe Verify OHOS artifacts or dispatch it with the full native run ID.
4. Observe Application packages from native completion or dispatch target all
   with the native run ID. Android must report its deliberate blocked preflight;
   acceptance remains blocked even if the other five platform jobs succeed.
5. Read Cloud evidence JSON/Markdown and actual package/Flutter artifact
   inventories. Resolve any lint/build/inspection failures in source through a
   renewed coordinator gate. Do not treat metadata collection as content proof.
6. Record signing limits, production/device gates and final core acceptance
   separately. Retain only exact observed run IDs and conclusions.

Remaining implementation outside this ownership is the separately reviewed
Android arm32 runtime/staging/application change and any coordinator-approved
root dependency override/pin updates. Remaining work within CI ownership is
cloud-driven correction of actual failures, not a claim that unexecuted recipes
have passed.

## Pending acceptance gates

- Coordinator publication through the shared push gate; no peer Git mutation.
- GitHub actionlint, Python/shell syntax, workflow action pins, whitespace and
  applicable controlled-Chinese checks.
- GitHub helper regression tests, complete Flutter analysis/tests and host
  contract checks at the newly published Java SHA.
- Fresh native build/verification for the published recipe identity and
  non-expired artifact inventories.
- Real iOS, OHOS, Linux, Windows and universal macOS package runs, content
  inspection, intermediate uploads and checksummed provenance.
- Android reviewed 32-bit runtime/staging/application support; until then its
  platform job must fail explicitly.
- Cloud-resolved application lock text/digest and coordinator review of the
  stale committed lock; no local dependency resolution or artifact download.
- The authorized second core wave pin is `8e031313ffc8d531c5a6b4d131f721f35da04c86`.
  Consumer CI evidence must record this exact revision.
- Production signing, notarization and device/installer execution are separate
  unverified gates. This task does not supply credentials.

## Windows installer failure diagnostics

### 1. Scope and trigger

At migration SHA `ee89d2c18a5ec8f564f92ec49c430011f727658a`, Windows
job `140522495071` built the application and installer, then silent installation
returned `5`. That exit alone does not identify the failing operation. Keep
the install failure and expose its detailed log before choosing a remedy.

### 2. Signatures

`ci_app_installers.create(..., redact=redact)` receives the existing packaging
redactor. `emit_windows_installer_diagnostics(reports, redact)` handles only
`inno-run.log` and `inno-install.log`. The caller supplies the same redactor
used for command output; the installer module must not invent a second one.

### 3. Contract

When installation raises, decode UTF-16 with a BOM, otherwise UTF-8 with an
optional BOM, then Windows-1252 if UTF-8 decoding fails. Sanitize the decoded
text before writing the retained UTF-8 report or emitting the complete text.
Wrap each report in a random Actions stop/resume block and
`WINDOWS_INSTALL_DIAGNOSTIC_BEGIN/END <filename>` markers. Do not truncate.
Keep the original exception even if reading or emitting diagnostics fails.

### 4. Error matrix

| Condition | Result |
| --- | --- |
| Install fails and logs exist | Emit sanitized diagnostics; re-raise install failure |
| Known log is absent | Name the missing report; retain install failure |
| Diagnostic collection fails | Emit a fixed notice; retain original exception |
| Install succeeds | Require payload equality and successful uninstall as before |

### 5. Good, base and bad cases

Good: a detailed UTF-16 error remains readable inside stop-safe markers, with
credentials removed. Base: missing sidecar still leaves a failed installation.
Bad: treating exit `5`, a diagnostic report, or a compiled EXE as acceptance.

### 6. Hosted tests

Mock compilation and a failing installation on the hosted source runner.
Assert complete long-log output, redaction, retained UTF-8 text, marker order
and propagation of the original exception. Cover absent/unreadable diagnostics.
A real Windows package run must still pass installation, payload comparison
and uninstall; a mocked regression establishes none of those platform results.

### 7. Wrong versus correct

Wrong: infer an installer cause from code `5` and bypass installation. Correct:
surface the exact sanitized sidecar, preserve failure, then remedy the observed
operation through a reviewed change and new hosted run.

## OHOS native mismatch diagnostics

### 1. Scope and trigger

OHOS job `140522495020` built an unsigned HAP and then failed the saved JDK
hash comparison on `libasound.so`. A mismatch alone does not identify its
cause. On an OHOS inspection exception, collect bounded hosted diagnostics
and re-raise the original exception. Keep every package acceptance check.

### 2. Signatures

`ci_ohos_diagnostics.capture_failure(*, package, abi, native_records, root,
reports, redact, validate_native)` receives the existing package redactor
and saved-native validator. It must run only with `GITHUB_ACTIONS=true`.
The module does not import or execute the application helper or toolchain.

### 3. Contract

Use the saved native inventory as the reference. Report current canonical,
project-mirror and HAP member hashes separately. They are observations, never
replacement expected hashes. Report only finite relevant configuration and
installed toolchain sources from the current SDK/project roots. Missing,
unsupported or inaccessible evidence stays explicit; do not infer effective
strip settings from an example or silently obtain a second toolchain.

Sanitize retained text and complete job-log diagnostics with the supplied
redactor. Use random Actions stop/resume markers. Do not execute strip, change
configuration, copy package payloads into reports or inspect private roots.
The complete report includes explicitly bounded source excerpts: 512 KiB per
source, 160 selected lines and 20,000 characters, with truncation recorded.
Package discovery stops at depth six, 1,024 entries or 12 matching sources.
Native observations stop at 128 libraries and 512 MiB per copy/member. No
intermediate-directory discovery occurs in this diagnostic.

### 4. Error matrix

| Condition | Result |
| --- | --- |
| Inspection fails; diagnostics succeed | Retain observations; re-raise original inspection failure |
| Saved provenance is invalid | Report unavailable reference identity; retain original failure |
| Toolchain source cannot be located | Record discovery limit; make no configuration claim |
| Diagnostic read/write/emission fails | Preserve original inspection exception |
| Inspection succeeds | Normal acceptance path; diagnostics add no new waiver |

### 5. Good, base and bad cases

Good: saved input matches the canonical copy but a mirror or HAP differs;
record those distinct values. Base: toolchain source is unavailable, so the
cause remains unknown. Bad: set expected hashes to freshly observed bytes or
accept a changed JDK library because stripping seems plausible.

### 6. Hosted tests

Run `tools/ci_ohos_diagnostics_tests.py` in the hosted source job. Exercise
synthetic mismatch reporting, sanitization, safe log boundaries, unavailable
evidence and original-exception preservation. A real OHOS package run must
still meet saved-runtime equality; mocked diagnostics cannot establish it.

### 7. Wrong versus correct

Wrong: assume `strip: false` has the required semantics and weaken the hash
comparison. Correct: expose the actual installed source/configuration and
mutation observations, review a remedy, then require a new hosted package pass.

## Primary tooling references

- GitHub Actions artifact concepts and retention:
  https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts
- Flutter macOS deployment:
  https://docs.flutter.dev/deployment/macos
- Apple universal binary requirements:
  https://developer.apple.com/documentation/apple-silicon/building-a-universal-macos-binary
- Debian dpkg-deb build and root ownership:
  https://manpages.debian.org/bookworm/dpkg/dpkg-deb.1.en.html
- Inno Setup architecture policy and official example:
  https://jrsoftware.org/inno-setup/documentation/topic_setup_architecturesallowed.htm
  https://github.com/jrsoftware/issrc/blob/main/Examples/64Bit.iss
- OpenHarmony unsigned-HAP block identification:
  https://github.com/openharmony/developtools_hapsigner/blob/master/hapsigntool/hap_sign_tool_lib/src/main/java/com/ohos/hapsigntool/hap/utils/HapUtils.java
- GitHub scheduled-workflow limitations:
  https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- GitHub per-artifact retention:
  https://docs.github.com/en/actions/how-tos/writing-workflows/choosing-what-your-workflow-does/storing-and-sharing-data-from-a-workflow

Consulted these primary documents and accepted SDK source metadata during
implementation. Local review is text-only; no local validation is claimed.

## Final-core preparation contract (2026-11-28)

### Scope and trigger

Every Java platform uses the pinned OHOS Flutter SDK. At final core
`8e031313ffc8d531c5a6b4d131f721f35da04c86`, its consumer contract requires
explicit preparation before consumer analysis, tests or compilation.

### Signature

At the end of `setup_flutter`, invoke the current Python executable with `-B`,
`<core>/tool/ci/prepare_flutter_core.py --flavor ohos --sdk-root <sdk>` and
`--sdk-revision adaf911c35c9136a7d18fc424d714c9ec7724e60`.

### Contracts

Use the existing sanitized subprocess runner and environment after active-lock
verification. Keep output in `reports/core-flutter-preparation.log`. Core's
script requires `GITHUB_ACTIONS=true` and `RUNNER_ENVIRONMENT=github-hosted`.
OHOS mode verifies the original native view and preserves its bytes. Desktop
package targets also select OHOS flavor because they use that same fork SDK.

### Validation and errors

SDK revision/flavor mismatch, source drift or missing inputs fail preparation.
Propagate that failure before app preparation or checks; never catch it as a
successful SDK bootstrap. Successful invocation retains the core JSON receipt
in the log; it does not imply a consumer suite or device pass.

### Good, baseline and bad cases

Good: verify active SDK lock, prepare the exact core with OHOS flavor, then run
the consumer. Baseline: older checkpoints lack this explicit call and retain
that historical limitation. Bad: choose official flavor based on Windows as
package target, or assume updating the checkout pin performs preparation.

### Required hosted tests

The focused mocked setup regression covers Windows and OHOS targets, successful
and rejected preparation, exact command/log/environment, active-lock ordering,
one invocation and unchanged exception propagation. Actual hosted bootstrap and
consumer jobs must also record the final core/SDK identities.

### Wrong and correct

Wrong: start analysis after changing only `CORE_COMMIT`. Correct: explicitly
invoke the accepted core preparation script before consumer commands. Do not
modify core sources in the local workspace or silently replace its native view.

## Windows installer scratch path (2026-11-28)

### Scope and trigger

At Java `2d69d3f04d4ec83224859193529bc4f1aea5e803`, package job
`140715395231` in run `46061107265` compiled the installer, then installation
failed with MoveFile code 3 at a license destination 274 characters long.
The deep checkout scratch root is the actionable path-length diagnosis. A new
hosted installation must establish whether the path change resolves the fault.

### Signature and environment

`collect(args, manifest)` selects the installer temporary-directory parent.
For `args.platform == 'windows'`, use `Path(os.environ['RUNNER_TEMP'])`.
Other desktop platforms retain `args.output.parent`. Keep the existing
`app-installer-` prefix and cleanup behavior.

### Contract

`RUNNER_TEMP` is supplied by the hosted runner. Keep installer work outside the
deep repository checkout; reports and accepted packages stay at their existing
paths. Do not rename, omit or rewrite long license members. Git's `core.longpaths`
setting does not change the installer's temporary destination.

### Validation and errors

Missing `RUNNER_TEMP` must fail for Windows instead of silently selecting the
deep checkout. Installation failure still propagates. Successful installation
still requires exact payload equality and successful uninstall before upload.

### Good, base and bad cases

Good: Windows installation under the short runner scratch root preserves every
license. Base: Linux/macOS scratch storage remains beside output. Bad: shorten
license names or waive a failed installation to obtain a package upload.

### Required hosted tests

Exercise `collect()` with mocked installer execution to observe its actual work
path for Windows and another desktop target. Run the existing contract suite on
GitHub and then a real Windows package job. The mock does not prove installability.

### Wrong versus correct

Wrong: retry the identical long destination or remove the failing license.
Correct: shorten only hosted installer scratch storage and retain all gates.

## OHOS preserved native bytes (2026-11-28)

### Scope and trigger

At the same Java SHA, OHOS job `140715395286` built an unsigned HAP but its
JDK library bytes differed from the saved native-input hashes. Source and
project mirror hashes matched the saved inputs. The reduced HAP ELF sizes
support a packaging transformation diagnosis. The bounded diagnostics did not
capture the exact executed strip task, so that task is not asserted as observed.

### Configuration signature

Set `buildOption.nativeLib.debugSymbol` in `ohos/entry/build-profile.json5`
to `{ strip: false, exclude: [] }`. Preserve the existing native-library filter.

### Contract

The installed Hvigor `6.26.4` schema captured by that hosted job says that when
`strip` is false only the listed `exclude` entries are stripped. An empty list
therefore requests that no native libraries be stripped. Do not infer its default
from this schema or change the pinned toolchain/core while applying the override.

### Validation and errors

The real HAP must still pass every saved JDK/data hash, ELF, ABI, required-member,
unsigned-package and ZIP check. Any remaining transformation fails inspection.
Never replace expected hashes with new mirror/HAP observations.

### Good, base and bad cases

Good: the unsigned HAP preserves every saved JDK byte. Base: old reports retain
their failed native-byte result. Bad: treat a plausible strip diagnosis as proof
of an accepted HAP or as permission to ignore a mismatch.

### Required hosted tests

Run existing source/native-integrity regressions and a real OHOS package job at
the published repair SHA. Record native selection, package inspection and
signing limitations from that run. A source assertion of these configuration
literals would not prove the toolchain honored them.

## Android extension VCS metadata (2026-12-03)

### Scope and trigger

Application packages run `47115951767`, extension job `144286945103`, built
the standalone APK successfully at PR head
`9c846b958b073be2601621be6ca6db28444611ce`. Strict inspection then rejected
the AGP-generated member `META-INF/version-control-info.textproto`.

### Configuration

In `android/toolchain/build.gradle.kts`, set release build type
`vcsInfo { include = false }`. The pinned AGP version is `8.11.1`.

### Contract

The extension's payload is the prepared JDK/driver/assets inventory plus the
inspector's narrow structural APK members. Optional build-system VCS metadata
does not enter that inventory. Keep original native hashes and two-ABI checks.

### Validation and errors

| Observation | Required outcome |
| --- | --- |
| Optional VCS member reaches the APK | Inspection fails |
| Declared native or asset bytes differ | Inspection fails |
| Package builds with VCS inclusion disabled | Inspect the real APK before upload |

### Cases

Good: the real APK passes unchanged inventory/hash checks. Baseline: the cited
run built an APK but failed inspection. Bad: accept arbitrary `META-INF` members
or rewrite native hashes to make packaging succeed.

### Hosted verification

The existing Application packages job compiles the Gradle DSL, builds the APK
and runs `ci_java_toolchain_apk.py inspect`. That real package gate proves the
configuration; a source-string assertion would not. Keep failed evidence until
an exact new-head hosted result supplies the replacement observation.

### Wrong versus correct

Wrong: broaden the inspector for incidental build metadata. Correct: disable
the optional producer feature and retain the strict final-package boundary.

### Wrong versus correct

Wrong: weaken saved-hash equality to accept a transformed runtime. Correct:
request preserved bytes at packaging time and keep the original strict comparison.

## Android extension generated R bytecode (2026-12-04)

Application packages run `47150400144`, job `144410325129`, built the
extension at PR head `323c5d1d2809f2ebecab5223a388c2e2bf728b7f` and merge
checkout `6d4feeb275502e180360106afe1f04de53bddcad`. SDK apkanalyzer
identified only `com.azurekiln.qfli.java.toolchain.R` and its constructor in
the generated DEX. Strict inspection rejected the APK's bytecode.

The pure extension has no application classes or components. Set release
`isMinifyEnabled = true` and use the standard
`proguard-android-optimize.txt` configuration in its standalone Gradle module
to remove unused generated classes before packaging. Keep native-byte
preservation, ABI filters and VCS exclusion unchanged.

The real hosted APK must pass the existing no-DEX, manifest, inventory,
native-hash and alignment checks. A successful R8 task alone is insufficient.
Do not delete DEX after packaging or permit it in the inspector. Keep the
failed run above as evidence until the changed producer passes at a new head.

## Bounded OHOS SDK identity declarations (2026-12-04)

### Scope and signature

After the existing checksum-pinned `setup_ohos` validates SDK metadata, call
`ci_ohos_sdk_identity.collect_sdk_identity(*, sdk_home, report_path,
sdk_release, archive_sha256, expected_api) -> dict`. It reads the already
restored SDK; it neither restores another SDK nor invokes its compiler.

### Contract

Read only `default/sdk-pkg.json` and the four fixed identity declaration
files under `default/openharmony/ets/api`. Require metadata API 26. Record
raw byte lengths and SHA-256 values, named declarations/types and 1-based
line ranges. Keep excerpts within 32 lines and 8 KiB per file, each input
within 2 MiB and the entire JSON report within 64 KiB. Paths are relative.

Write `build/app-package/ohos/reports/ohos-sdk-identity-api.json`, retained by
the existing always-run diagnostic artifact and printed in the hosted log.
This evidence report is outside package SHA256SUMS. The report establishes
declaration bytes under the verified archive, not its upstream source mapping,
actual device caller types, reserved-field overwrite or cross-device trust.

### Validation and failure behavior

| Condition | Result |
| --- | --- |
| Exact bounded declarations and metadata match | Success report |
| Missing, conflicting or ambiguous declaration/type | Partial failure report and SDKIdentityError |
| Linked/escaping source, excessive bytes or invalid UTF-8 | Failure; never inspect an alternate source tree |
| Unsafe or unwritable report destination | Fail without writing to that destination |
| Non-hosted invocation | Reject before collection |

### Cases

Good: capture exact SDK callerToken documentation and installed-self lookup
fields. Base: keep documented string and reviewed runtime int32 as distinct
facts. Bad: substitute callerTokenId, normalize types or claim device proof.

### Hosted tests

Run `python tools/ci_ohos_sdk_identity_tests.py` in the source job. Fixtures
cover raw CRLF/UTF-8 hashes, exact ranges, dynamic/static variants, scope
decoys, duplicate declarations, byte/line bounds and retained failure reports.
Then run the real OHOS setup against its fixed archive. Synthetic declarations
do not prove the SDK archive contains the expected interfaces.

### Wrong versus correct

Wrong: download another SDK or cite upstream documentation as packaged bytes.
Correct: inspect the existing verified restore, retain bounded evidence and
leave the upstream mapping and device behavior as separate acceptance gates.

## Android binary manifest serialization (2026-12-04)

### Scope and observed failure

Run `47171386875`, job `144485755152`, at source
`81830ac6db53a7a74bedde1340a070ea9b8fda5e` passed no-DEX inspection after
R8. SDK `apkanalyzer manifest print` emitted the JSON actions array inside
unescaped XML attribute quotes, causing strict XML parsing to fail. The
packaged JSON string must retain its actual value.

### Signature and authority

Run `java -cp <selected-sdk>/cmdline-tools/<version>/lib/apkanalyzer-classpath.jar
tools/java/QfliApkManifestDecoder.java <final-apk>` on the hosted runner.
The helper uses the SDK's structured binary-resource parser. Standard JDK
DOM serialization supplies XML escaping; Python retains `_validate_manifest`.
No private binary XML parser or regular-expression XML repair is introduced.

### Contract and error handling

Preserve complete element/attribute namespaces and exact values, including
JSON quotes, backslashes and attribute whitespace. Reject duplicate expanded
attributes, unbalanced elements, unsupported chunks and indirect metadata
references. A nonzero decoder exit, malformed XML or excessive output fails
inspection. Keep existing no-permission/component, identity, metadata and
byte-inventory checks. Record helper and SDK classpath identities in evidence.

Serialize into a bounded UTF-8 output stream before publishing stdout. Accept
at most 1 MiB and retain at most 2048 diagnostic bytes. Typed-only SDK scalar
attributes are valid; use the SDK formatter and reject indirect references
before considering raw spelling. Empty-namespace element closure must handle
DOM elements whose local name and namespace URI are null.

The Linux hosted adapter captures raw nonblocking pipes with one tool deadline
and a finite cleanup budget. Keep the group leader unreaped with
`waitid(WNOWAIT)` until owned-group signalling is complete, including normal
leader exit. Never wait indefinitely for inherited pipe EOF or reader threads.
Retained pipes or unconfirmed original-group cleanup fail inspection. An SDK
descendant that creates a new session and closes inherited output streams is
outside this process-group boundary. The adapter runs trusted SDK tools; it
does not establish arbitrary descendant, OHOS or Next-UID containment.

### Cases and required hosted tests

Good: actual AAPT2-compiled metadata round-trips through SDK decoding and XML
serialization byte-for-byte as values. Base: retained diagnostic text shows
why the older CLI rendering failed. Bad: alter metadata to satisfy its text
renderer or skip manifest verification. Run real SDK fixture compilation in
the Android extension job and preserve all existing strict manifest negatives.
Use watchdog-backed real-child fixtures for bounded output, timeout, retained
pipes, descendant cleanup and preserved group identity before reaping.

### Wrong versus correct

Wrong: escape quotes in a guessed portion of diagnostic text. Correct: decode
the final APK's structured values and let the XML serializer escape them once.

### AAPT2 fixture input escaping

At `99cc62a3fa5f9cb5434118cf59979e9f413889a2`, Application packages run
`47220190566`, job `144661705717`, compiled and executed the SDK decoder.
Three of six real SDK36 tests failed metadata equality because AAPT2 consumed
one layer of fixture backslash escaping. Cloud run `47220190620` passed all
three jobs, including 39 APK checks; that did not cover actual SDK fixtures.

For generated fixture `android:value`, double literal backslashes before XML
serialization. Keep expected semantic values and byte-for-byte assertions
unchanged. XML escaping alone does not escape AAPT2 string syntax. The official
frameworks/base source at `a59c3a5a3a218573fd293d5f3494c6f17903a1b4`,
`tools/aapt2/flatten/XmlFlattener.cpp:257-280` and
`tools/aapt2/util/Util.cpp:345-411`, processes escapes with preserved spaces.
Do not wrap values in quotes, rewrite whitespace or alter actual resource
references. This fixture correction leaves production metadata and decoding
unchanged; acceptance requires a later real SDK36 hosted result.

## Accepted Core capability producer (2026-12-04)

### Scope

The Android extension and hosted capability fixtures use the actual Core
producer from a separate `qfli-toolchain-core` checkout. Pin implementation
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` and producer
`tool/interop/canonicalize_capabilities.dart`, blob
`a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd`. Preserve the product dependency
`ci_app_package.CORE_COMMIT=8e031313ffc8d531c5a6b4d131f721f35da04c86`.

### Signatures

On GitHub-hosted runners, prepare the accepted package and SDK, then invoke:

```bash
python -B tools/ci_java_toolchain_core.py setup \
  --core "$QFLI_TOOLCHAIN_CORE_ROOT" --output "$RUNNER_TEMP/qfli-toolchain-core"
python -B tools/ci_java_toolchain_core.py generate \
  --core "$QFLI_TOOLCHAIN_CORE_ROOT" \
  --input "$GITHUB_WORKSPACE/qflistudio-java/toolchain/capabilities.json" \
  --output "$RUNNER_TEMP/qfli-toolchain-core/capabilities.json" \
  --digest-output "$RUNNER_TEMP/qfli-toolchain-core/capabilities.sha256" \
  --report "$RUNNER_TEMP/qfli-toolchain-core/generation.json"
```

The workflow creates the output directory first. Setup publishes
`QFLI_TOOLCHAIN_CORE_ROOT`, `QFLI_FLUTTER_ROOT` and the SDK executable path.
The tests require these absolute roots and hosted environment markers
`GITHUB_ACTIONS=true` and `RUNNER_ENVIRONMENT=github-hosted`.
Both `ci_java_toolchain_assets.py prepare` and `ci_java_toolchain_apk.py inspect`
require `--capabilities-output PATH --capabilities-digest PATH`.
The shared loader is `load_capability_outputs(Path, Path) -> (bytes, str, dict)`.

### Contracts

Run Core on the untouched raw input before Python decodes capabilities. Invoke
generation, then the identical command with `--check`. Require both commands
to succeed, source verification before and after, and unchanged raw input bytes.
Use the real accepted package and its resolved dependencies. Copying the CLI
into a replacement package does not preserve its codec authority.

Stage Core's exact canonical bytes. Its 16 KiB ceiling applies to canonical
output, not raw input containing whitespace. Canonical bytes have no terminal
LF; the digest is exactly 64 lowercase ASCII hexadecimal bytes without LF.
The loader verifies the output pair and supplies a decoded projection. It does
not establish producer origin. Current successful workflow execution supplies
that boundary; neither pair presence nor an old success report is acceptance.

Python must not implement capability grammar, recanonicalize its resource or
fall back to the raw declaration. General manifest/metadata serialization stays
permitted. Manifest projection comparisons preserve JSON types, including
boolean versus integer. Prepared assets and final APK must equal the original
producer bytes. Keep digest, report and logs outside the packaged asset allowlist.

### Validation and error matrix

Before generation or evidence writes, preflight all six paths: raw input,
canonical output, digest, report, `capabilities-generate.log` and
`capabilities-check.log` (the logs share the report directory). Require absolute
paths and existing real parent directories. Reject retained dot segments before
normalization, symlink/nonregular leaves or ancestors, hardlinked files, equal
or ancestor/descendant destinations, and overlap with the protected Core root.

| Condition | Required outcome |
| --- | --- |
| Wrong HEAD/blob, changed package source or dependency override | Fail before producer execution |
| Unsafe or aliased generation/evidence paths | Fail before writing; preserve existing files and receipt |
| Actual generation/check fails after preflight | Write a failed receipt, raise and stop consumers |
| Pair digest, prepared bytes, APK bytes or typed projection differs | Fail preparation or inspection |
| Existing ready/generated receipt but current command fails | Fail the job; never consume stale output |

### Cases

Good: noncanonical raw whitespace produces exact Core bytes used by staging and
the real APK. Base: canonical input round-trips with the same digest. Bad: a raw
duplicate key or fractional/exponent numeric token is first parsed in Python,
then rewritten into a declaration that Core accepts. Pass original bytes to Core
so its actual codec decides admission.

### Required hosted verification

Run the helper, assets and APK suites with the accepted Core root and SDK.
Use real generation and check, including invalid raw input with a stale valid
pair, raw whitespace beyond 16 KiB, source drift in isolated hosted clones,
six-path aliases, hidden symlink traversal and writers hardlinked to Core source.
Assert failed preflight leaves bytes intact and no stale receipt grants success.
Keep real SDK36 binary-manifest fixtures and final dual-ABI APK inspection.
At `dbf3fce`, Cloud `47307757383` passed 12 helper, 32 assets and 49 APK cases;
Application `47307757294` passed the real extension and six product packages.
See the active task's `research/core-producer-hosted.md` for exact identities.

### Wrong versus correct

Wrong: accept a digest pair as proof that the accepted codec ran. Correct: require
the pinned actual generation/check steps, then enforce pair integrity and exact
consumer bytes. These PR/package results do not prove shared OHOS integration,
Next UID execution, release promotion or main delivery.

## Accepted OHOS receiver source preparation (2026-12-04)

### Scope

The OHOS package job derives shared receiver source from a dedicated checkout
of Core `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`. The source set is
`interop/ohos/receiver/v1`, containing ten files. The actual upstream sync tool
is `tool/interop/sync_ohos_receiver.py`, blob
`b7d499d16ea0d674107c3cc73b2a9c3fc18872dd`. Product Core remains
`8e031313ffc8d531c5a6b4d131f721f35da04c86`.

This contract covers derived source and live build-boundary checks. It does
not activate the Java adapter or prove that unreferenced ArkTS source reaches
the compiled runtime. OHOS actions remain empty pending adapter acceptance.

### Signatures

`ci_ohos_receiver.prepare(core: Path, consumer: Path, reports: Path) -> dict`
runs the accepted tool's `--sync`, followed by `--check`.
`check(core, consumer, reports, phase) -> dict` invokes only `--check`;
`phase` must be `before-build` or `after-build`. Neither check repairs drift.
The standalone CLI is:

```bash
python -B tools/ci_ohos_receiver.py prepare \
  --core "$QFLI_TOOLCHAIN_CORE_ROOT" \
  --consumer "$GITHUB_WORKSPACE/qflistudio-java/ohos/entry/src/main/ets" \
  --reports "$RUNNER_TEMP/qfli-ohos-source-reports"
python -B tools/ci_ohos_receiver.py check \
  --core "$QFLI_TOOLCHAIN_CORE_ROOT" \
  --consumer "$GITHUB_WORKSPACE/qflistudio-java/ohos/entry/src/main/ets" \
  --reports "$RUNNER_TEMP/qfli-ohos-source-reports" --phase before-build
```

Both APIs require `GITHUB_ACTIONS=true` and
`RUNNER_ENVIRONMENT=github-hosted`. Packaging invokes
`ci_app_package.py prepare-ohos-receiver`. Its `--receiver-core` defaults to
the sibling `qfli-toolchain-core`, separate from the product `--core`.

### Contracts

Verify the actual checkout root, exact HEAD, sync-tool blob and executable
bytes. Read the ten source files from immutable Git blobs. Invoke the actual
tool using Python `-I -B` with full `--core-ref`, `--core-root` and
`--consumer-root`. The destination is `interop/shared/core` below consumer.

Preflight absolute path representations and reject retained dot segments,
symlink/special components, hardlinked files and overlapping Core/consumer/
report roots before any writer. Inspect the full derived and evidence trees
against exact allowlists. Existing report snapshots are immutable.

Preserve actual upstream metadata bytes. `CORE-SOURCE-MANIFEST.json` has no
terminal LF and SHA-256
`075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de`.
`CORE-SOURCE.sha256` contains that lowercase digest plus one LF. Compare every
derived source to its immutable blob and reinspect after command/copy.

Evidence lives under `reports/receiver/`: the exact metadata pair,
`prepare.json`, `before-build.json`, `after-build.json`, `prepare-sync.log`,
`prepare-check.log`, `before-build-check.log` and `after-build-check.log`.
Receipts contain `sourceRevision`, `sourcePath`, `destination`, `syncToolBlob`,
`manifestSha256`, `fileCount`, `licenseStatus`, `status`, `checkStatus` and
`phase`. Success is `status=checked`, `checkStatus=passed`.
`licenseStatus=absent_at_accepted_source` records the absence of an applicable
license. There is no copied license, license hash or redistribution acceptance.

Preparation saves `manifest.ohos_receiver` and resets `ohos_receiver_checks`.
Build requires its checked/passed state, then runs a fresh `before-build` check
after dependency preparation and a fresh `after-build` check after both HAP
and APP compilation, before collection. Each phase compares the six source
identity fields through `fileCount` with preparation and saves its receipt.
Existing reports or generated files never replace the current successful check.

### Validation and error matrix

| Condition | Required result |
| --- | --- |
| Wrong host, source root/revision/tool, unsafe path/tree or corrupt existing snapshot | Reject before writes; preserve prior files and receipts |
| Actual sync/check fails or derived bytes drift after safe preflight | Write the current failed phase receipt and raise |
| Preparation missing or not checked/passed | Reject before compiler execution |
| Before-build source drift or identity mismatch | Reject before either compiler and collection |
| Drift during HAP or APP compilation | Reject after-build check before collection |
| Package command fails | Existing invalidation withdraws this attempt's package receipts |

### Good, base and bad cases

Good: accepted source passes preparation and both live checks around the real
OHOS build. Base: the earlier product package uses its preserved Core pin;
that alone supplies no shared-source receipt. Bad: reuse an old passed receipt
after changing a generated file, or rerun sync after compilation to hide drift.

### Required tests and evidence

On GitHub-hosted Linux, export the absolute accepted
`QFLI_TOOLCHAIN_CORE_ROOT` and run `python -B tools/ci_ohos_receiver_tests.py`
and `python -B tools/ci_ohos_receiver_package_tests.py`. The first suite runs
the actual upstream tool with isolated consumers and source clones. Assert
exact source/metadata, safe repeat checks, drift refusal and full snapshot
preservation on unsafe preflight. The package suite also uses the real helper
and upstream tool; only product/Flutter identity, unsigned-profile boundaries,
heavy compilation and collection are replaced. Assert source changes before
and during either compiler prevent collection, including stale success data.

Require the separate real OHOS job for HAP/APP compilation and live boundary
checks. Read run/job identities and artifact envelopes through GitHub; do not
infer unprinted per-package hashes from artifact ZIP digests. Source review,
host orchestration tests and package success remain distinct from actual
OS caller/grant behavior, N-API/JLI execution, device and release acceptance.

### Wrong versus correct

Wrong: synthesize Core metadata or treat copied files as adapter acceptance.
Correct: preserve actual upstream bytes, enforce current pre/post checks and
record their exact hosted evidence while the Java adapter remains a separate
implementation gate.

## OHOS capability resource and SDK observations (2026-12-04)

### Scope and signatures

The accepted producer also supplies the product's OHOS resource.
The workflow calls `ci_java_toolchain_core.py generate` to create
`ohos/entry/src/main/resources/rawfile/qfli-toolchain-capabilities.json`.
Use the dedicated accepted Core checkout and the producer contract above.
Product Core remains `8e031313`; OHOS actions remain empty.

Checksum-pinned `setup-ohos` calls
`ci_ohos_sdk_identity.collect_sdk_identity(*, sdk_home, report_path,
sdk_release, archive_sha256, expected_api) -> dict`. The separate ports probe
exposes `collect(sdk_home: Path, report: Path) -> dict` and CLI
`ci_ohos_sdk_ports.py --sdk-home "$HOS_SDK_HOME" --report PATH`. Reports live under
`build/app-package/ohos/reports/`, outside packaged resources.

### Contracts

Run actual Core generation and identical-argument `--check` on untouched
`toolchain/capabilities.json` before packaging. Preserve no-LF canonical
bytes and digest. Require one complete standalone-HAP capability member
equal to those bytes. Verify the APP's embedded HAP through the existing
member inventory checks. This establishes member equality, not whole-archive
byte equality. No Python capability re-encoding or fallback is permitted.

SDK reports have `schema=1`, `status=success|failure`, `sourceRoot`, `limits`,
raw metadata identity, fixed-path `declarations` and `limitations`. Present
rows retain raw byte length/SHA-256, scoped matches, absences and numbered
excerpts. The ports report records missing paths as scoped absence, never
an inferred substitute. Keep its `publicStatus=not_inferred` and
annotation/restriction ranges. A missing
permission annotation does not establish permission-free availability.
Absent grant/revoke functions and permission-bound alternatives stay distinct.

The probes reuse safe bounded IO: hosted markers, absolute real SDK/report
paths, no links or aliases, report outside SDK, bounded input/report/excerpts.
They observe only selected restored declarations. They do not execute device
identity, clock or URI-grant operations or select another SDK on failure.

### Validation and error matrix

| Condition | Required result |
| --- | --- |
| Capability producer/check fails or packaged member differs | Fail packaging; no old report or resource fallback |
| Unsafe report/source path or non-hosted invocation | Reject without replacing existing evidence |
| Input, parse or evidence budget fails with a safe destination | Retain a bounded failure report and raise |
| Fixed path or scoped symbol is absent | Record exact absence; never infer public availability |
| Namespace re-export exists without the required function definition | Do not accept it as an actual function match |

### Cases and required hosted tests

Good: actual SDK declarations retain overloads and restrictions, and three
selected-SDK cases read back exact raw identities/ranges. Base: fixture tests
exercise masking, scope and bounded safe IO. Bad: a comment, string, nested
decoy or re-export alone is counted as a callable function.

The selected-SDK suite requires `HOS_SDK_HOME` without fixture fallback. At
`be84c207`, the port suite passed 24 fixture and three selected-SDK cases.
The separate 36 identity cases are fixtures. The real package contained
683 canonical bytes with SHA-256
`1946b1623a1af9b86554d1b7665fa9d8b06c87f84858fe7aefa9bb5ca7ae8fec`.
See the task's `research/ohos-capability-sdk-hosted.md` for immutable jobs,
source/merge identities, exact SDK hashes and unsigned-package evidence.

### Wrong versus correct

Wrong: treat an SDK declaration or successful HAP build as ordinary-app
grant/identity acceptance. Correct: retain the exact observation and test
counts, then require independent platform execution and adapter gates.
