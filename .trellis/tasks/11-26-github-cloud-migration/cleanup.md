# Preservation and privacy cleanup report

Date: 2026-11-27. Source: `D:/MyNewProjects/qfli_java`.
Backup root: `D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/`.
External receipt: `backup-manifest.json`, created during the prior preservation
follow-up.
Prior backup metadata: `trellis-excluded/manifest-20261127-trellis.csv`.
Durable receipt: [research/preservation-receipt-20261127.md](research/preservation-receipt-20261127.md).
Exact authored-only inventory at the backup root:
`authored-source-hold-manifest-20261127.csv` (124 rows, 54,538 bytes).
The durable receipt's **Exact authored file inventory** section mirrors those
124 source-relative paths and source/copy lengths without raw payloads.

## Dated correction and CI-decoupled boundary — 2026-11-27

This correction uses p4's completed 18:50–18:53 +08:00 Git observation and
the accepted frozen recovery handoff. It adds no inventory, source/private
payload read, generated-root traversal, validation, copy, move or deletion.
Only this report, `branches.md` and `audit.md` are edited in this correction.
All counts and byte totals below keep their original observation dates.

The 116-path recovery candidate set now contains 108 inert payload snapshots,
with dispositions for all 124 inputs. Sixteen original private bodies remain
outside Git with curated intent in provenance. All 21 core Dart variants are
retained: 15 covered candidates, one duplicate and five unresolved reuse holds.
The accepted inert-archive publication review is not feature integration,
whole-file supersession, original-byte equality, license or runtime approval.
Gated publication and fresh-clone availability require coordinator evidence.
Do not publish private originals, replay recovered helpers or retire originals.

The 17:00 core-last ruling accepts
`476a30acee21dc486ee2849dd8064a7be665e4d5` for migration. Final core publication
and the consumer pin bump are follow-up. This supersedes the older
final-core-unavailable blocker below without clearing any source/reuse hold.

The 18:50 ruling in `D:/MyNewProjects/_orchestra/decisions/ci-decoupled.md`
allows source migration to finish independently of pending CI. Once reviewed
publication, exact pushed-SHA/tree parity, committed rules, preservation records
and destination acknowledgement exist, the coordinator may record
`migrated.json` with pending CI IDs. `done.json` needs final-SHA CI evidence
and failure triage. Migration-caused failures still require correction and a
new gate. No marker or new parity result is claimed by this report.

**CI decoupling is not cleanup clearance.** All 27 exact generated roots
remain KEEP. Four OHOS totals remain unknown after six skipped reparse entries.
The future release map and acceptance fields below remain empty. Root-specific
hosted regeneration, fresh writer/path review, backup receipts and separate
literal-path owner release still precede any future cleanup operation.

The source `.git` still serves both linked worktrees. Native-worktree
`results.md` lacks main's later historical cloud-only warning; the old claim
that both dirty task records equal current main is stale. Preserve the
worktrees, two dirty records, recovery stash and backup identity. No reset,
worktree retirement or old source-root removal is authorized.

Keep the registered
`build/wsl/qfli-java-build/ext4.vhdx`, the whole `build/core-work/`, original
private/raw capture roots, external backups, other distributions and other
repositories excluded. No WSL, `build/wsl`, raw or generated root was accessed
in this correction. The future procedure remains unexecuted and supplies no
current deletion or movement authorization.

## Scope and status — historical preservation and metadata rounds

The initial report was a read-only inventory and an unexecuted preservation
plan. Its claim that external `backup-manifest.json` existed was incorrect.
That file was absent at first follow-up inspection. The actual prior metadata
was the Trellis CSV: 710 entries, 21,767,993 bytes. The new JSON index separates
that prior peer's moves, observed existing backups and this peer's new copies.

The earlier preservation follow-up copied 124 exact authored/helper files
(716,472 bytes) into `authored-source-hold/`. It copied 62 private
device/capture files (7,822,720 bytes) into the two exact private roots recorded
below. Total: 186 new copies, 8,539,192 bytes. Each source original remains.
Existing backup files were never overwritten. No build/core-work tree, source
root, worktree or WSL storage was moved. That assignment owned this report,
the durable receipt and the external manifest.

The **metadata-only cleanup follow-up** below owns only `cleanup.md`. It made
no copies or manifest/receipt edits. Other source and Git changes remain
coordinator/peer-owned. Its authorization covers documentation and bounded
metadata inventory, not cleanup execution.

No deletion, build, test, analyzer, formatter, syntax/content check, dependency
installation/restore, artifact download, emulator, WSL/device probe, Git write,
target edit or other-repository edit ran. Metadata receipts are not a push
approval, source/target parity proof, secret clearance or cloud pass. Another
peer/coordinator is editing concurrently; the coordinator must review the exact
publication tree.

Baseline source HEAD was `18b8c661c3681756a85bce8666fbcc280d033117`.
Follow-up source HEAD was `60d97c783f29da767fafe503980812101f6aa61f`.
The initial tracked inventory had 454 paths. No tracked hard-banned
extension/directory/name or file over 20 MiB was found in that initial
inventory. This is dated evidence, not a repeated publication scan. It does
not authorize generated files, renamed binaries, private content or historical
credentials.

Only metadata and text were inspected. The initial ignored-path listing
outside root `build/` encountered long-path and disappearing-file warnings in
generated OHOS trees. The later bounded inventory below records file-count and
length metadata only. It does not resolve the initial content-classification
gaps. `build/wsl` was not opened, enumerated, mounted or started; its facts below
come only from the existing `audit.md`.

## Immediate privacy and push blockers

| Path | Disposition / reason |
| --- | --- |
| `ohos/build-profile.json5` | Coordinator backed up the original to `private/ohos/build-profile.json5` outside Git. Current text has `app.signingConfigs: []` and no `app.products[].signingConfig`. Historical signing entries contained `material.certpath`, `keyAlias`, `keyPassword`, `profile`, `signAlg`, `storeFile`, `storePassword`, and machine-specific paths. Keep all credentials and machine paths absent. Do not edit this file from this peer. |
| Historical `ohos/build-profile.json5` | Current sanitization does not revoke exposed credentials or remove published history. Coordinator/security owner must assess rotation/revocation and history exposure. Do not rewrite shared history here. External bundles/patches can retain the old secret-bearing version and must remain private. |
| `tools/power-report/capture_scenario.ps1` | Initial review found private device-address markers at lines 11 and 18. Existing private original observed at `private/tools/power-report/capture_scenario.ps1` (6,878 bytes). Another writer owns publication redaction. |
| `tools/power-report/ohos-power-verification-report.md` | Initial review found private device-address markers at lines 11, 25 and 88. Existing private original observed at the matching `private/` path (8,809 bytes). Retain redacted conclusions only. |
| `.trellis/tasks/10-15-open-performance/notes/perf.md` | Initial review found a private device-address marker at line 72. Existing private original observed at the matching `private/` path (8,788 bytes). Retain redacted authored findings. |
| `tools/power-report/captures/` | Raw UI dumps, screenshots and device text. Copied privately: 58 files, 5,900,719 bytes. `invalid-unverified/README.md` rejects scenario acceptance. Four authored exceptions also have separate source-hold copies. Never allow-list the raw tree. |
| `output/device-bg/` | Copied privately: 4 files, 1,922,001 bytes. Keep raw payloads out of Git. Only separately reviewed, redacted conclusions may be published. |
| `.trellis/**` raw captures, logs, runtime and per-run grants | Preserve outside Git. Ignore rules do not untrack existing evidence. The Trellis owner/coordinator must remove excluded paths from the proposed publication tree while preserving authored research. |
| `android/local.properties`, `ohos/local.properties` | Machine-specific SDK/device paths; hard-banned filenames. Back up privately, never publish. |

The initial text search of enumerated tracked and untracked publication text, excluding raw output and root build, found no additional high-confidence private-key blocks, GitHub-token formats, AWS access-key formats, credential URLs or signing-password assignments after coordinator sanitization. No additional tracked signing key/certificate/keystore files were identified by path inspection. This is dated, bounded evidence, not a repeated scan or comprehensive secret-clearance claim. Binary payloads, history, ignored private state and unread trees remain unverified. Certificate extensions exempted by the gate are not permission to publish private keys.

## Generated/private inventory — no move authorization

The following table retains the initial classification and possible future
backup destinations. **No listed build tree may be moved in this task.** No
row is an executed command, an instruction to retire its parent or a completed
backup claim. Keep every listed source in place. Any later preservation plan
requires owner approval, writer checks, exact-root constraints, rejection of
reparse traversal, collision checks and a new receipt. Never overwrite a backup.

| Source relative to repository | Destination relative to backup root | Reason |
| --- | --- | --- |
| `.dart_tool/` | `generated/.dart_tool/` | Dart/Flutter generated state; hard-banned directory. |
| `android/.gradle/` | `generated/android/.gradle/` | Gradle cache; hard-banned directory. |
| `build/.cxx/` | `generated/build/.cxx/` | Native intermediate cache. |
| `build/app/` | `generated/build/app/` | Application build outputs. |
| `build/f73b270abb336becfb4767323e61c6ac/` | `generated/build/f73b270abb336becfb4767323e61c6ac/` | Flutter intermediate tree. |
| `build/file_selector_android/` | `generated/build/file_selector_android/` | Plugin build output. |
| `build/native_assets/` | `generated/build/native_assets/` | Generated native assets. |
| `build/native_hooks/` | `generated/build/native_hooks/` | Generated hook output. |
| `build/ohos/` | `generated/build/ohos/` | OHOS output staging. |
| `build/path_provider_android/` | `generated/build/path_provider_android/` | Plugin build output. |
| `build/qfli_studio_core/` | `generated/build/qfli_studio_core/` | Dependency build output, not the sibling core source checkout. |
| `build/reports/` | `generated/build/reports/` | Generated build reports. |
| `build/staged-images/` | `generated/build/staged-images/` | Staged runtime images. |
| `build/test_cache/` | `generated/build/test_cache/` | Test cache. |
| `build/unit_test_assets/` | `generated/build/unit_test_assets/` | Generated test assets. |
| `build/spring_boot_probe/out/` | `generated/build/spring_boot_probe/out/` | Compiled probe output only; preserve `src/`, `pom.xml`, `run_probe.ps1` separately. |
| `native/build/` | `generated/native/build/` | Native runtime outputs; keep `native/openjdk/` recipes. |
| `ohos/build/`, `ohos/entry/build/` | matching paths under `generated/` | Generated OHOS outputs; content classification remains incomplete. The metadata-only follow-up below skipped reparse entries. Keep both exact roots. |
| `ohos/.hvigor/`, `ohos/oh_modules/`, `ohos/node_modules/` | matching paths under `generated/` | Build state/dependency caches; never allow-list for publication. |
| `ohos/entry/libs/` | `generated/ohos/entry/libs/` | Generated native runtime libraries. |
| `ohos/entry/src/main/resources/rawfile/flutter_assets/` | matching path under `generated/` | Generated Flutter asset mirror, including downloaded packs. |
| `assets/javaee8/`, `assets/spring_boot/` | matching paths under `generated/` | Hydrated dependency packs. Publish lockfiles/preparation source, not downloaded binaries. |
| `tools/__pycache__/` | `generated/tools/__pycache__/` | Compiled Python cache. |

Possible future copies also include
`test/fixtures/java_developer_tools/greeting.class` and empty `sent1`, `sent2`,
`sent3`. None was copied or moved by this follow-up. Root Flutter/Herdr logs,
PID and `done*` markers are runtime state. Do not disturb another agent's live
writers or session files.

Do not move any `build/` tree. It contains registered storage, authored source
and unresolved preservation material. `build/data/`, direct root build
archives/reports and unlisted paths remain blocked for classification. Large
archives, installers, runtime binaries, logs and captures are not publication
inputs. No generated tree has received retirement acceptance.

## Metadata-only cleanup follow-up — 2026-11-27

Peer: Herdr `w5W:p4`. Reporting coordinator: `w5W:p1`.
Inventory window: **2026-11-27T08:10:56.9765891Z–08:11:01.8101966Z**.
Source HEAD observed after counting:
`2a32e68ace51283fa9957b3d0ff919cfde9c08f2`.
This is a source observation, not final GitHub/target parity.

Only the **27 exact generated roots already listed above** were traversed.
The inventory used literal paths, resolved ancestor/root checks and
non-recursive directory listings with an explicit stack. It included hidden
entries. It read file-count, length and attribute metadata, not file bodies.
It rejected reparse ancestors and skipped reparse entries without resolving
their targets. It never listed the repository or `build/` recursively.
`build/wsl`, `build/core-work`, authored holds, raw captures, Git administration,
worktrees, backups and other repositories were outside this inventory.

**Bytes means the sum of file `Length` values**, not allocated disk space or
recoverable capacity. Counts are pathname counts; hard links, compression and
sparse allocation can change physical usage. The observation is not an atomic
snapshot or a writer-absence check. It establishes neither content equivalence
nor permission to retire a tree.

Regeneration status codes apply to the table:

- **F — Flutter/platform recipe present, current proof pending.**
  `.github/workflows/cloud-checks.yml` performs hosted dependency preparation,
  analysis and tests. `.github/workflows/app-package.yml` performs hosted
  builds and captures intermediates through `tools/ci_app_package.py`.
  Exact historical cache bytes need not recur. No accepted candidate run is
  established by this inventory. The later core-last ruling accepts the core
  input without releasing any generated root. Android packaging remains
  blocked on reviewed armeabi-v7a native/application support.
- **N — Native recipe with historical hosted evidence only.**
  `.github/workflows/native-build.yml` and `native/openjdk/ci/` provide the
  four-target Android/OHOS recipe. Run `44166620205` succeeded at
  `41cbb8c502e86b4300394359eb0509f4dd42ba0f`. That does not prove every local
  native/staged variant redundant. Require current compatible inputs and
  per-tree owner release. See [cloud-evidence.md](cloud-evidence.md).
- **P — Locked hydration recipe present, hosted proof pending.**
  `tools/prepare_javaee_packs.py --packs all`, called by the hosted package
  helper, uses `tools/javaee8.lock.json` and `tools/spring_boot.lock.json`.
  Preserve those locks and preparation source. Do not run hydration locally.
- **S — Probe regeneration unproved.** The four probe source files now have
  inert recovery candidates as well as private source-hold copies. Gated
  cloneable availability and a hosted recipe/run for this exact compiled output
  remain separate evidence gaps. No compiled output is cleared for retirement.
- **C — Interpreter cache only.** Python may recreate bytecode from reviewed
  source during permitted hosted execution. These cache bytes are not a
  portable dependency, source backup or cloud acceptance result.

**KEEP** means no retirement acceptance, move or deletion. It does not mean a
complete generated-tree backup exists. Every row still needs the future gates
below. **Unknown** is never zero. Where traversal was incomplete, the numeric
subtotal covers observed regular files only and is not the root's total.

| Exact source-relative path | Files observed | Logical bytes / total status | Regeneration | Current disposition |
| --- | ---: | ---: | --- | --- |
| `.dart_tool/` | 301 | 1,002,571,241 | F | KEEP; dependency/check evidence pending. |
| `android/.gradle/` | 16 | 6,917,501 | F; Android blocked | KEEP; no current package acceptance. |
| `build/.cxx/` | 194 | 1,426,956 | F; Android blocked | KEEP; exact native-intermediate release pending. |
| `build/app/` | 2,019 | 2,807,979,542 | F; Android blocked | KEEP; no current package acceptance. |
| `build/f73b270abb336becfb4767323e61c6ac/` | 8 | 1,395 | F | KEEP; release pending. |
| `build/file_selector_android/` | 713 | 2,234,558 | F; Android blocked | KEEP; plugin rebuild/release pending. |
| `build/native_assets/` | 1 | 45 | F | KEEP; release pending. |
| `build/native_hooks/` | 1 | 32 | F | KEEP; release pending. |
| `build/ohos/` | 231 | 1,111,523,045 | F + N | KEEP; hosted package/input proof pending. |
| `build/path_provider_android/` | 630 | 1,553,944 | F; Android blocked | KEEP; plugin rebuild/release pending. |
| `build/qfli_studio_core/` | 10 | 72,710 | F | KEEP; generated output only, not core source. |
| `build/reports/` | 1 | 144,394 | F | KEEP; preserve any accepted conclusions first. |
| `build/staged-images/` | 2,089 | 946,189,430 | N | KEEP; local variant equivalence unproved. |
| `build/test_cache/` | 1 | 62,793,376 | F | KEEP; hosted tests/release pending. |
| `build/unit_test_assets/` | 52 | 29,612,067 | F | KEEP; hosted tests/release pending. |
| `build/spring_boot_probe/out/` | 2 | 2,345 | S | KEEP; do not include neighboring probe source. |
| `native/build/` | 177 | 304,149,207 | N | KEEP; local variant equivalence unproved. |
| `ohos/build/` | 4 observed; total unknown | **Unknown**; observed 173,713,228 | F + N | KEEP; 1 reparse entry skipped. |
| `ohos/entry/build/` | 1,356 observed; total unknown | **Unknown**; observed 897,960,285 | F + N | KEEP; 2 reparse entries skipped. |
| `ohos/.hvigor/` | 37 | 19,554,675 | F | KEEP; hosted toolchain/release pending. |
| `ohos/oh_modules/` | 212 observed; total unknown | **Unknown**; observed 80,363,996 | F | KEEP; 2 reparse entries skipped. |
| `ohos/node_modules/` | 1 observed; total unknown | **Unknown**; observed 496 | F | KEEP; 1 reparse entry skipped. |
| `ohos/entry/libs/` | 80 | 38,554,528 | N | KEEP; verified native restore proof pending. |
| `ohos/entry/src/main/resources/rawfile/flutter_assets/` | 170 | 121,431,137 | F + P | KEEP; hosted asset-mirror proof pending. |
| `assets/javaee8/` | 24 | 12,136,510 | P | KEEP; preserve locks/source, prove hosted hydration. |
| `assets/spring_boot/` | 121 | 27,371,852 | P | KEEP; preserve locks/source, prove hosted hydration. |
| `tools/__pycache__/` | 4 | 128,886 | C | KEEP; owner release still required. |

The 23 fully enumerated metadata roots account for **6,882 files and
6,496,349,376 logical bytes**. The four incomplete roots contribute another
**1,573 observed files and 1,152,038,005 observed bytes**. Across the permitted
roots, the observed subtotal is **8,455 files and 7,648,387,381 bytes**.
**The combined total and reclaimable disk space remain unknown.** No WSL,
core-work, authored hold or raw-capture size is included in these subtotals.

Six exact reparse entries were not traversed or counted as target bytes:

- `ohos/build/outputs/default/symbol/release/entry`
- `ohos/entry/build/default/outputs/default/symbol/release/arm64-v8a`
- `ohos/entry/build/default/outputs/default/symbol/release/x86_64`
- `ohos/oh_modules/@ohos/hypium`
- `ohos/oh_modules/.ohpm/oh_modules/@ohos/hypium`
- `ohos/node_modules/flutter-hvigor-plugin`

No access, long-path, disappearing-file or time-budget error occurred in this
bounded metadata pass. The six skipped links still leave four totals unknown.
The earlier OHOS listing warnings remain historical evidence of an incomplete
content review. Any later access/long-path/missing-metadata error must stop
release and be recorded as **unknown**, never converted to an empty directory
or zero bytes. Do not follow a link to fill a gap.

A read-only Git index query over these 27 literal roots returned no tracked
paths at this snapshot. This is not an authored-content review or a future
untracking/deletion authorization. Fresh membership and owner review remain
required before cleanup.

## Authored files outside Trellis

- Keep/review `tool/verify_background_device.ps1`, `tool/verify_interop_background.cjs`, `tool/verify_interop_background.md`, `tools/ci_app_package.py`, `tools/ci_native_inputs.py`, and the newly observed `tools/ci_app_installers.py` as source. They are not build output. Another peer owns their implementation.
- Ignored authored scripts mixed into captures: `tools/power-report/captures/scratch/identify_buttons.ps1`, `run_copy_scenario.ps1`, and `run_scenario.ps1`. All three contain hard-coded device addresses. Exact private copies now exist under `authored-source-hold/tools/power-report/captures/scratch/`. Source originals remain. Coordinator must choose reviewed, parameterized source placement rather than treat the only source as disposable evidence.
- `tools/power-report/captures/invalid-unverified/README.md` now has an exact copy under the matching source-hold prefix. Its evidence-invalidity conclusion is durable. Neighboring raw captures remain private.
- Ignored `test/fixtures/java_developer_tools/greeting.class` is compiled output. Existing tracked Java fixture source and small test bytecode fixtures have separate gate disposition below.
- `sent1`, `sent2`, `sent3` are zero-byte files. No authored content was present.
- Authored-looking direct build files now have exact copies under `authored-source-hold/build/`: `build/content_code_import_audit_test.dart`, `build/entryability-jdk.patch`, `build/java-studio-jdk17-probe.py`, `build/content-import-acceptance.md`, `build/startup-acceptance.md`. No same-basename tracked counterpart was found for the first three in the initial review. Originals remain. Semantic publication/supersession is unverified.
- Historical review found authored wrappers, shell recipes, patches and `ohos-probe.c` in `build/host-tools/`. Twelve exact files now have source-hold copies. Initial review found a newline-normalized counterpart for `headless-fontmanager.patch` at `native/openjdk/android/headless-fontmanager.patch`. Other entries remain source holds, not generated-only.
- All 41 numbered patches plus `tmpdir-path-length.diff` from `build/termux-openjdk17-patches/` now have exact source-hold copies. Regeneration equivalence remains unproved. The original tree was not moved.
- Four exact `build/spring_boot_probe/` source files now have source-hold copies: `pom.xml`, `run_probe.ps1`, `src/probe/ProbeApplication.java`, `src/probe/ProbeController.java`. No compiled `out/` tree was copied or moved.

The manifest lists each exact source, destination and byte length. The authored
copy set totals 124 files, 716,472 bytes. These are private preservation copies,
not publication clearance or permission to execute historical recipes.

**Cloneable-source publication still needs coordinator evidence.** The earlier
private-hold inventory below is historical. The completed recovery batch now
maps all 124 inputs to 108 inert payload candidates or 16 private-original
curated dispositions in `research/recovered-source/disposition.csv`.
See `research/recovered-source-review.md` for the accepted review and limits.
That finite candidate set is not a completed publication or retirement receipt.

The authored-only CSV is at
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/authored-source-hold-manifest-20261127.csv`.
The durable receipt mirrors all 124 paths/lengths. Do not force-add `build/`,
bulk publish the private hold or count an inventory as payload preservation.
Retain originals until gated cloneable preservation and separate owner release.

## Core-work source comparison and disposition

The initial read-only comparison used the sibling core source and its
last-fetched `refs/remotes/github/main` at
`476a30acee21dc486ee2849dd8064a7be665e4d5`. It observed local core main at
`573d1b6eecf1c2b392ad753264a5a09f62f8335e`. These are historical observations,
not current remote proof. Latest core progress and parent task records were
read during this follow-up. Implementation has resumed and the task is
`in_progress`. The prior stay-in-planning blocker is superseded. The later
17:00 core-last ruling accepts published core
`476a30acee21dc486ee2849dd8064a7be665e4d5` as the migration input. Final core
publication and the consumer pin bump are follow-up, not migration blockers.
This does not authorize substitution of another in-flight SHA or source reuse.

All 21 staged-source Dart files had current/published-path counterparts in the
initial comparison. Only
`build/core-work/content/test/support/content_catalog_fixture.dart` matched both
after newline normalization. The following 20 were non-identical against both
counterparts. Preserve all as authored variants pending core-owner disposition:

- `animation/lib/editor/retained_editor_host.dart`
- `animation/test/retained_editor_animation_test.dart`
- `content/lib/content/asset_content_repository.dart`
- `content/lib/pages/local_content_pages.dart`
- `content/test/asset_content_performance_test.dart`
- `content/test/home_content_repository_test.dart`
- `content/test/local_content_lazy_catalog_test.dart`
- `dialog-cancel/lib/editor/new_file_dialog.dart`
- `dialog-cancel/test/new_file_dialog_test.dart`
- `dialog-cancel/test/retained_editor_test.dart`
- `editor/lib/app.dart`
- `editor/lib/editor/editor_page.dart`
- `editor/lib/editor/retained_editor_host.dart`
- `editor/lib/pages/home_page.dart`
- `editor/lib/widgets/code_snippet.dart`
- `editor/test/retained_editor_test.dart`
- `filters/lib/pages/home_page.dart`
- `filters/test/home_project_scope_test.dart`
- `restore-layout/lib/editor/retained_editor_host.dart`
- `restore-layout/test/retained_editor_test.dart`

Paths above are relative to `build/core-work/`. Exact source-hold copies now
cover all 21 Dart files, the three Python integration helpers, one authored
fragment and 32 authored provenance files. This is a selected-file copy, not a
copy or move of the complete mixed tree. Keep every original in place. Logs,
screenshots and unreviewed surroundings remain in the original tree. Do not
execute `apply_editor.py`, `apply_home_content_cache.py` or `fix_editor_tests.py`.
They target another repository and may partially overwrite newer source.

Latest core report:
`D:/MyNewProjects/qfli_studio_core/.trellis/tasks/11-26-github-cloud-workspace-migration/research/java-core-work-review.md`.
Its published baseline is `476a30acee21dc486ee2849dd8064a7be665e4d5`.
It records **15 covered candidates, 1 duplicate, 5 unresolved**. Covered refers
to reviewed behavior, not byte identity or an executed test. The report ledger
is authoritative for these five unresolved whole-file/behavior variants:

1. `animation/lib/editor/retained_editor_host.dart`
2. `content/lib/pages/local_content_pages.dart`
3. `content/test/home_content_repository_test.dart`
4. `filters/lib/pages/home_page.dart`
5. `restore-layout/lib/editor/retained_editor_host.dart`

The coordinator corrected its earlier forwarded list to this ledger. That
superseded list did not release any preservation hold. All 20 non-identical
originals remain held against deletion or overwrite. The completed inert
recovery candidates and accepted publication review supersede the earlier
blanket archive-only publication blocker. They do not resolve the five reuse
holds, approve helper replay or establish whole-file supersession. Source-hold
copies and completion prose remain insufficient for original retirement.

## Merge-backup disposition

For `build/merge-backup-20261118/.trellis/tasks/archive/2026-11/11-17-native-github-build/`, `check.jsonl`, `design.md`, `implement.jsonl`, `implement.md`, and `prd.md` match source HEAD after newline normalization. `results.md` and `task.json` are older pre-merge records; current source carries merged status instead. The diff targets only these two task records, and `native-ci-worktree.diff` matches the existing external `pre-integration/native-ci-worktree.patch` text.

No copy or move of `build/merge-backup-20261118/` was performed. A future
copy-only proposal may target `archive/build/merge-backup-20261118/`, subject
to exact-root review and a fresh receipt. No unique application source was
found in the initial comparison. Keep the original patch even though an
equivalent external copy was observed. Never overwrite that copy. Coordinator
must reconcile the two live dirty archived task files in
`D:/MyNewProjects/qfli_java-native-ci` before any worktree retirement. This peer
did not edit or retire that worktree.

Coordinator created
`pre-integration/post-reconciliation-refs-20261127.bundle` (3,355,285 bytes,
last write `2026-11-27T07:42:49.2456218Z`). Read-only `git bundle list-heads`
advertises recovery stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2` at
`refs/stash` and main `60d97c783f29da767fafe503980812101f6aa61f`. It also lists
the linked-worktree HEADs and retained backup/release/tag refs. Existing
`pre-integration/all-refs.bundle` is historical and predates the stash. Neither
bundle is a backup of ignored authored payloads. This peer created or changed
neither bundle and ran no bundle validation/restore harness.

## Push gate allow list and must-block policy

Recommended narrowly scoped allow entry:

```json
{"path":"test/fixtures/java_developer_tools/greeting.jar","reason":"Small deliberate JAR parser fixture (1325 bytes), backed by tracked Java fixture source and referenced by developer-tools tests; not a hydrated runtime or application package."}
```

`greeting.bin`, `dynamic.class.bin`, and `unicode.class.bin` are also deliberate test bytecode fixtures referenced by tests. Their renamed binary form does not automatically make arbitrary generated binaries acceptable. Coordinator must confirm the publication gate's content policy permits these source-backed fixtures. If it does not, preserve originals outside Git and regenerate on GitHub; do not rename hard-banned outputs to evade the gate. `gradle-wrapper.jar` has the directive's explicit extension exception; any decision to add the currently ignored wrapper remains coordinator-owned.

No document archive assets (`.docx`, `.pdf`, `.xlsx`, `.pptx`) or additional retained archives were identified in the baseline tracked inventory. Do not invent allow entries. No allow entry is recommended for these tracked screenshots; back them up and exclude them instead:

- `.trellis/tasks/10-22-offline-ide-completeness/research/java-debugger-ohos.jpeg`
- `.trellis/tasks/10-22-offline-ide-completeness/research/java-main-ohos.jpeg`
- `.trellis/tasks/10-22-offline-ide-completeness/research/java-tools-ohos.jpeg`

Must block all directive hard-banned extensions, root `build/`, dependency/cache directories, `local.properties`, `key.properties`, `.env`, LuaJava binary packages, files over 20 MB, credentials/private keys, private documents, raw device captures and generated outputs regardless of any extension allow list. Subdirectory `build/`, `target/`, `out/`, `dist/`, 5-20 MB files and archives require exact-path review, not blanket approval. Historical raw Trellis logs/reports are not current CI proof.

## Raw-copy writer limits and preservation check

The writer-check receipt was saved before copying. The initial process scan
found zero known capture writers, with 172 unavailable command lines. The
coordinator confirmed no known raw capture writers in this workspace. At
`2026-11-27T07:42:30.6550751Z`, the final pre-copy scan found zero matches
among 1,228 processes, with 165 unavailable command lines. This is no known
writer, not absolute process visibility.

All raw input files were held open with `FileAccess.Read` / `FileShare.Read`
throughout the two exact-root copies. Reparse traversal and overwrite were
rejected. Source membership, length and last-write metadata stayed unchanged.
All 186 new source/copy paths and all 14 prior tracked backup paths were read
back by existence/length at `2026-11-27T07:52:08.4927357Z`. No raw content was
inspected or hashed. Metadata is not cryptographic equality, a device pass or
cleanup acceptance. The private copy does not authorize raw publication.

## Future gated generated-path cleanup — not executed

This replaces the earlier incomplete `Copy-Item -WhatIf` example. It is a
**future procedure**, not present removal authorization. This assignment ran
neither the function below nor any removal, movement or copy command. Keep
current sources in place. Do not execute an old local build/hydration recipe
to make a cleanup gate pass.

Before an owner releases even one exact generated root:

1. Record accepted source/GitHub/destination commit and tree parity. Obtain
   destination acknowledgement and the relevant worktree/writer-owner release.
2. Finish cloneable authored-source disposition. Preserve reviewed source,
   patches, locks and conclusions outside ignored generated roots. Keep
   private backups/receipts. A Git bundle does not preserve ignored source.
3. Record the applicable hosted regeneration run, exact revision/input pins,
   job conclusion, artifact/checksum/provenance, expiry and signing limits.
   Close the root's specific regeneration gap from the table. A recipe or an
   old successful native run alone is not sufficient.
4. Confirm no writers use the exact candidate. Re-inventory its metadata
   without reparse traversal. Any unknown total, access/long-path error or
   unresolved reparse entry blocks release. Stop rather than broadening scope.
5. Obtain a separate coordinator approval naming each literal generated path
   and its release receipt. Keep the root, `build/`, Git administration,
   worktrees, WSL, core holds, authored/private captures and other repositories
   excluded. This document does not supply that approval.
6. Review this procedure on GitHub-hosted runners before future execution.
   Then preview the released exact path with `-WhatIf`. Review the printed
   literal target. Only a later authorized operation may use `-Execute`.

The allow list is an upper scope bound, **not a release list**. The release
map and migration receipt deliberately start empty. The four unknown OHOS
roots fail the no-reparse preflight today. Missing/inaccessible paths fail
closed instead of being counted as zero. Do not automatically remove links,
change their targets or substitute a parent path.

**Recipe review status:** text read-back only. The embedded PowerShell has
not been executed, parsed, syntax-checked or tested in this follow-up. Hosted
verification is pending and must precede any future execution. No current
cleanup approval or cloud pass is claimed.

```powershell
# FUTURE PROCEDURE ONLY. Not run by this documentation assignment.
# All validation of this recipe belongs on GitHub-hosted runners.
$MigrationAcceptanceReceipt = '' # Accepted parity, handoff and cloud evidence.
$ConfirmedSourceRoot = ''       # Owner must confirm the exact root for execution.
$ReleasedGeneratedPaths = @{}    # Exact path -> separately approved release receipt.
# Example release-map entry only after all gates, not an approval supplied here:
# $ReleasedGeneratedPaths['D:\MyNewProjects\qfli_java\tools\__pycache__'] = '<receipt>'

function Invoke-GeneratedCleanup {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [string[]] $LiteralPath,
        [switch] $Execute
    )
    $ErrorActionPreference = 'Stop'
    $Source = 'D:\MyNewProjects\qfli_java'
    $Comparison = [StringComparison]::OrdinalIgnoreCase
    # Literal generated roots only. Never derive this list from a directory scan.
    $Allowed = @(
        'D:\MyNewProjects\qfli_java\.dart_tool',
        'D:\MyNewProjects\qfli_java\android\.gradle',
        'D:\MyNewProjects\qfli_java\build\.cxx',
        'D:\MyNewProjects\qfli_java\build\app',
        'D:\MyNewProjects\qfli_java\build\f73b270abb336becfb4767323e61c6ac',
        'D:\MyNewProjects\qfli_java\build\file_selector_android',
        'D:\MyNewProjects\qfli_java\build\native_assets',
        'D:\MyNewProjects\qfli_java\build\native_hooks',
        'D:\MyNewProjects\qfli_java\build\ohos',
        'D:\MyNewProjects\qfli_java\build\path_provider_android',
        'D:\MyNewProjects\qfli_java\build\qfli_studio_core',
        'D:\MyNewProjects\qfli_java\build\reports',
        'D:\MyNewProjects\qfli_java\build\staged-images',
        'D:\MyNewProjects\qfli_java\build\test_cache',
        'D:\MyNewProjects\qfli_java\build\unit_test_assets',
        'D:\MyNewProjects\qfli_java\build\spring_boot_probe\out',
        'D:\MyNewProjects\qfli_java\native\build',
        'D:\MyNewProjects\qfli_java\ohos\build',
        'D:\MyNewProjects\qfli_java\ohos\entry\build',
        'D:\MyNewProjects\qfli_java\ohos\.hvigor',
        'D:\MyNewProjects\qfli_java\ohos\oh_modules',
        'D:\MyNewProjects\qfli_java\ohos\node_modules',
        'D:\MyNewProjects\qfli_java\ohos\entry\libs',
        'D:\MyNewProjects\qfli_java\ohos\entry\src\main\resources\rawfile\flutter_assets',
        'D:\MyNewProjects\qfli_java\assets\javaee8',
        'D:\MyNewProjects\qfli_java\assets\spring_boot',
        'D:\MyNewProjects\qfli_java\tools\__pycache__'
    )
    # Lexical exclusions only: never enumerate or resolve these protected trees.
    $ProtectedTrees = @(
        'D:\MyNewProjects\qfli_java\.git',
        'D:\MyNewProjects\qfli_java\build\wsl',
        'D:\MyNewProjects\qfli_java\build\core-work',
        'D:\MyNewProjects\qfli_java\tools\power-report\captures',
        'D:\MyNewProjects\qfli_java\output\device-bg'
    )

    function Assert-PlainDirectoryChain([string] $Path) {
        $Full = [IO.Path]::GetFullPath($Path)
        $Drive = [IO.Path]::GetPathRoot($Full)
        $Cursor = $Drive
        $Parts = @('') + $Full.Substring($Drive.Length).Split(
            '\', [StringSplitOptions]::RemoveEmptyEntries)
        foreach ($Part in $Parts) {
            if ($Part -ne '') { $Cursor = [IO.Path]::Combine($Cursor, $Part) }
            $Item = Get-Item -LiteralPath $Cursor -Force -ErrorAction Stop
            if (-not $Item.PSIsContainer -or
                ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Non-directory/reparse ancestor: $Cursor"
            }
            $Resolved = Resolve-Path -LiteralPath $Cursor -ErrorAction Stop
            if ($Resolved.Provider.Name -ne 'FileSystem' -or
                -not $Resolved.ProviderPath.TrimEnd('\').Equals(
                    $Cursor.TrimEnd('\'), $Comparison)) {
                throw "Resolved root/ancestor differs: $Cursor"
            }
        }
    }

    function Assert-PlainGeneratedTree([string] $Root) {
        $Pending = [Collections.Generic.Stack[string]]::new()
        $Pending.Push($Root)
        while ($Pending.Count -gt 0) {
            $Directory = $Pending.Pop()
            Assert-PlainDirectoryChain $Directory
            # No -Recurse or -FollowSymlink. Any listing error stops the release.
            foreach ($Entry in @(Get-ChildItem -LiteralPath $Directory -Force -ErrorAction Stop)) {
                if (-not $Entry.FullName.StartsWith(($Root + '\'), $Comparison)) {
                    throw "Entry outside exact generated root: $($Entry.FullName)"
                }
                if ($Entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw "Reparse entry; total unknown, no cleanup: $($Entry.FullName)"
                }
                if ($Entry.Name -ieq '.git') {
                    throw "Nested repository metadata; no cleanup: $($Entry.FullName)"
                }
                if ($Entry.PSIsContainer) { $Pending.Push($Entry.FullName) }
            }
        }
    }

    # Preflight the entire requested batch before any Remove-Item call.
    foreach ($Path in $LiteralPath) {
        if ($Allowed -cnotcontains $Path -or
            -not [IO.Path]::GetFullPath($Path).Equals($Path, $Comparison) -or
            -not $Path.StartsWith(($Source + '\'), $Comparison) -or
            $Path.Equals($Source, $Comparison) -or
            $Path.Equals(($Source + '\build'), $Comparison)) {
            throw "Not an exact allow-listed generated root: $Path"
        }
        foreach ($Protected in $ProtectedTrees) {
            if ($Path.Equals($Protected, $Comparison) -or
                $Path.StartsWith(($Protected + '\'), $Comparison) -or
                $Protected.StartsWith(($Path + '\'), $Comparison)) {
                throw "Protected-tree overlap: $Path"
            }
        }
        Assert-PlainDirectoryChain $Source
        try { Assert-PlainGeneratedTree $Path }
        catch { throw "Incomplete metadata (unknown); no cleanup for ${Path}: $_" }
        $Relative = $Path.Substring($Source.Length + 1).Replace('\', '/')
        $Tracked = @(& git --no-optional-locks -C $Source ls-files -- $Relative)
        if ($LASTEXITCODE -ne 0 -or $Tracked.Count -gt 0) {
            throw "Git inventory failed or tracked content exists: $Path"
        }
        if ($Execute) {
            if ([string]::IsNullOrWhiteSpace($MigrationAcceptanceReceipt) -or
                $ConfirmedSourceRoot -cne $Source -or
                -not $ReleasedGeneratedPaths.ContainsKey($Path) -or
                [string]::IsNullOrWhiteSpace($ReleasedGeneratedPaths[$Path])) {
                throw "Separate migration/per-path owner release is missing: $Path"
            }
        }
    }
    foreach ($Path in $LiteralPath) {
        # Repeat immediately before use. Owner must keep all writers quiescent.
        Assert-PlainGeneratedTree $Path
        if ($Execute) {
            Remove-Item -LiteralPath $Path -Recurse -Force -Confirm -ErrorAction Stop
        } else {
            Remove-Item -LiteralPath $Path -Recurse -Force -WhatIf -ErrorAction Stop
        }
    }
}

# Concrete future preview. No -Execute means Remove-Item -WhatIf.
Invoke-GeneratedCleanup -LiteralPath 'D:\MyNewProjects\qfli_java\tools\__pycache__'
# Only after separate approval, keep the same exact literal target:
# Invoke-GeneratedCleanup -LiteralPath 'D:\MyNewProjects\qfli_java\tools\__pycache__' -Execute
# Empty release fields above intentionally prevent execution until owner review.
```

The directory-chain checks pin the resolved source and candidate ancestors.
The no-link preflight does not eliminate a check/use race. Keep writers stopped
for the approved operation and abort on any membership/path change. Never
continue with `SilentlyContinue`, substitute wildcard paths, derive candidates
from a broad recursive listing or treat a WhatIf preview as a cleanup receipt.
No source-root retirement, worktree removal, Git cleanup, WSL startup or WSL
unregister command is supplied. The five core holds listed in the core-work
ledger above remain excluded even if every generated row is later released.

## Worktree, WSL and old-directory exclusions

- Keep `D:/MyNewProjects/qfli_java/.git/` and its `worktrees/` administration intact. Linked `D:/MyNewProjects/_wt/release-v5.0.5/qfli_java` and detached `D:/MyNewProjects/qfli_java-native-ci` depend on it. No old source directory removal is authorized.
- Do not move/remove the source root, linked worktrees, sibling `D:/MyNewProjects/qfli_studio_core`, target clone, or any other repository.
- Keep the whole `build/core-work/` excluded. The five unresolved ledger paths under **Core-work source comparison and disposition** remain explicit preservation holds. Generated-path releases do not release those five paths, the other non-identical variants or their helpers.
- Existing inventory only: `qfli-java-build` uses `D:/MyNewProjects/qfli_java/build/wsl/qfli-java-build/ext4.vhdx`, previously reported as 84,817,215,488 bytes. Guest-only source/config remains unverified. Do not move, open, mount, start, copy, delete or unregister it in this task.
- Existing inventory only: `qfli-terminal-test`, `qfli-terminal-al3-clean`, and `qfli-terminal-al3-test` belong to another product. Ubuntu's VHD location was unresolved. All are excluded from Java cleanup.
- Final retirement remains blocked on final GitHub/source/target parity, cloud evidence, backup receipts, authored-source disposition, worktree-owner release and destination acknowledgement. This report authorizes no deletion and claims none of those gates passed.
