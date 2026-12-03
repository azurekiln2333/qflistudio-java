# Journal - lichengyu (Part 1)

> AI development session journal
> Started: 2026-09-30
>
> Historical evidence: entries before 2026-11-27 retain their original local
> build/test/device claims and limits. They are not instructions to repeat those
> operations locally. The current cloud-only policy is in root AGENTS.md and
> .trellis/spec/guides/cloud-only-delivery.md.

---



## Session 1: Native OpenJDK on Android and HarmonyOS
<!-- trellis-session: v=2 fp=0ccfc05be8c800da -->

**Date**: 2026-09-30
**Task**: Native OpenJDK on Android and HarmonyOS
**Branch**: `main`

### Summary

Built and integrated native OpenJDK 17.0.20 for Android ARM64 and HarmonyOS ARM64/x86_64; HarmonyOS x86_64 in-app smoke passed all eight checks.

### Main Changes

- Pinned build recipes, staged mobile runtime assets, Android provisioning, HarmonyOS native JVM child transport, and version-based availability.

### Git Commits

| Hash | Message |
|------|---------|
| `021a90e` | feat(java): bundle native JDK for Android and HarmonyOS |

### Testing

- [OK] 16 Flutter tests and Dart analysis passed; native recipes passed ShellCheck and fresh configure validation; APK and two signed HAPs rebuilt and inspected.
- [OK] HarmonyOS API 24 x86_64 phone simulator passed version probes, multiple sources, stdin, UTF-8, compiler diagnostics, exit code 7, and cancellation; normal app restored.

### Status

[OK] **Completed**

### Next Steps

- Verify Android ARM64 and HarmonyOS ARM64 execution on physical devices when available.

---

## Session 2: Spring Boot support on HarmonyOS (feasibility probe)
<!-- trellis-session: v=2 fp=springboot-ohos -->

**Date**: 2026-10-13
**Task**: Spring Boot project support on HarmonyOS: feasibility probe and template
**Branch**: `main`

### Summary

Stages 0 and 1 completed: pinned and verified a 28-JAR Spring Boot 3.5.16 dependency set
(17.46 MB) and proved the exact classpath on the host JVM (started in 1.87 s, HTTP 200).
Stage 2 probe written and confirmed to build and package for ohos; the device run is
blocked on a pre-existing signing-material issue, not on this task's code.

### Main Changes

- `tools/spring_boot.lock.json` — pinned versions + SHA-256 for 28 artifacts, all cross-checked against Maven Central (0 mismatches).
- `tools/prepare_spring_boot.ps1` — idempotent download + verify + manifest generation.
- `lib/spring_boot_bundle.dart` — materialises bundled JARs from Flutter assets into real files.
- `tools/spring_boot_probe.dart` — Stage 2 probe driving `OhosJdkProcess` directly (not the product runner, which cannot represent a server).
- `test/spring_boot_bundle_test.dart` — 4 tests guarding lock/manifest/JAR consistency.
- `pubspec.yaml` — declares `assets/spring_boot/3.5.16/`; `.gitignore` ignores the JARs but tracks the lock file and script; `analysis_options.yaml` excludes `build/**`.

### Findings

- Desktop baseline (JIT available) is 1.87 s — this says nothing about the ohos Zero interpreter, which has no JIT. The Stage 2 gate stays open.
- The ohos build succeeds through every stage and packages all 28 JARs; **only** `SignHap` fails because `ohos/build-profile.json5` references signing material that DevEco regenerated under a new name at 01:33 on 2026-10-13.
- `entry-default-unsigned.hap` (239.5 MB) is produced but cannot be installed until signing is restored.

### Testing

- [OK] `dart analyze lib tools test` clean; `flutter analyze` clean; `flutter test` 34/34 pass (30 existing, 4 new).
- [OK] Desktop proof: `javac --release 17` exit 0; server reached `Tomcat started`; HTTP 200 `PROBE_OK`.
- [OK] ohos build packaged 28 JARs + manifest into the app (verified in the build intermediates).
- [BLOCKED] Stage 2 device measurement — awaiting signing fix and ARM64 device.

### Status

[WIP] **In progress** — Stage 0/1 complete, Stage 2 blocked on environment.

### Next Steps

- Restore ohos signing (DevEco automatic signature or update `build-profile.json5`).
- Run `tools/jdk_smoke.dart` as the device baseline, then `tools/spring_boot_probe.dart`.
- Evaluate the Stage 2 gate from the measured numbers; do not build the template before it passes.


## Session 3: Inline Java tools and share offline tools in core
<!-- trellis-session: v=2 fp=944ed1f2814da172 -->

**Date**: 2026-10-15
**Task**: Inline Java tools and share offline tools in core
**Branch**: `main`

### Summary

Completed inline tools and nine common offline tools across products, retaining four Java tools and existing product routes; no push.

### Main Changes

- Core owns the common tool catalogue, pure helpers, detail pages and shared card widgets; Java consumes them without copies.
- Fixed regression-test fixtures for actual filesystem I/O, lazy editor trees, project directory layout and backup metadata.

### Git Commits

| Hash | Message |
|------|---------|
| `1281298` | feat(pages): let products render their tools inline on the tools tab |
| `6966df6` | feat(java): show the tools grid directly on the tools tab |
| `39507ba` | feat(tools): share offline developer tools across products |
| `0232a1d` | refactor(java): use the shared offline tools grid |

### Testing

- [OK] Core: dart analyze lib test clean; flutter test --no-pub --timeout 60s: 438 passed.
- [OK] Java: dart analyze lib test clean; flutter test --no-pub --timeout 60s: 84 passed.
- [OK] Final review and diff checks clean; original signing config SHA256 unchanged.

### Status

[OK] **Completed**


## Session 4: Shared retained editor, content performance and project scopes
<!-- trellis-session: v=2 fp=91b98c75e4a546bf -->

**Date**: 2026-10-15
**Task**: Shared retained editor, content performance and project scopes
**Branch**: `main`

### Summary

Shared-core implementation and release delivery completed. User declined task creation. No push and no other product workspaces modified.

### Main Changes

- Retain live editor sessions while minimized; animate enter, minimize and resume with reduced-motion support.
- Parse catalog data on a worker isolate, share the lazy repository and construct catalog rows on demand.
- Restore all/history/favorite project tabs independently of product language filters.

### Git Commits

| Hash | Message |
|------|---------|
| `93a45e1` | perf(content): parse shared catalogs off the UI isolate |
| `a56dc26` | feat(editor): retain live sessions while minimized |
| `ad17f35` | fix(home): restore project scope tabs in language apps |
| `665febb` | fix(editor): animate retained session transitions |
| `59d4bb1` | test(ohos): avoid JVM transport cleanup races |

### Testing

- [OK] Shared core at 665febb: analysis clean and 472 tests passed; Java 84 tests passed.
- [OK] Animation release APK6006 installed on OPD2413 and startup verified; signed HAP installed on 14u.

### Status

[OK] **Completed**

### Next Steps

- 14u remains locked; user may unlock and open the installed final version. Device startup verification remains pending.


## Session 5: Fix New File dialog cancellation lifecycle
<!-- trellis-session: v=2 fp=d0b9c5effe133bca -->

**Date**: 2026-10-15
**Task**: Fix New File dialog cancellation lifecycle
**Branch**: `main`

### Summary

Reproduced early TextEditingController disposal in the shared Explorer New File dialog and fixed ownership in dialog State. No new task, product workspace, build/install or push.

### Main Changes

- New File and custom-extension dialogs retain their controllers until actual unmount; preserve filename/suffix behavior.

### Git Commits

| Hash | Message |
|------|---------|
| `89da310` | fix(editor): keep file dialog controllers alive through dismissal |

### Testing

- [OK] Old real-Explorer regression reproduces disposed-controller first exception; fixed focused suite 15/15 passes.
- [OK] Core analyze clean; shared core full 485/485 and Java 84/84 pass.

### Status

[OK] **Completed**

### Next Steps

- Include shared core89da310 in the next product release rebuild; currently installed packages predate it.


## Session 6: Keep retained editor restore clear of phone project actions
<!-- trellis-session: v=2 fp=66afe76789e58983 -->

**Date**: 2026-10-16
**Task**: Keep retained editor restore clear of phone project actions
**Branch**: `main`

### Summary

Fixed the shared mobile restore/create-project overlap and root modal hit interception, then committed the two scoped core files. No task, product source, build/install or push.

### Main Changes

- Position restore above themed navigation/FAB tier and let long labels shrink beside the session selector.
- Hide restore during root PopupRoutes through exit completion; coalesce safe post-frame updates and guard disposed owners.

### Git Commits

| Hash | Message |
|------|---------|
| `7768b91` | fix(editor): keep restore control clear of project actions |

### Testing

- [OK] Old host reproduces overlap at390dp and320dp; final retained editor/animation12/12 covers modal/selector clicks and dirty state.
- [OK] Core analyze clean; full shared core487/487 and Java84/84 pass.

### Status

[OK] **Completed**


## Session 7: Shared core floating editor About and qfliz backups
<!-- trellis-session: v=2 fp=584c51a8f4612828 -->

**Date**: 2026-10-16
**Task**: Shared core floating editor About and qfliz backups
**Branch**: `main`

### Summary

Shared core delivery through three Herdr Pi: draggable/collapsible retained-editor control, About secondary page and whole private-data qfliz backups with app_info.json, background staging, recoverable startup transaction and cold restart gate.

### Main Changes

- All application changes committed in D:/MyNewProjects/qfli_studio_core; task archived in Java workspace.

### Git Commits

| Hash | Message |
|------|---------|
| `40d9251` | feat(editor): allow moving and collapsing the restore control |
| `84f68a7` | feat(settings): show product details on a dedicated About page |
| `104dc5f` | feat(backup): export and restore whole application data as qfliz |

### Testing

- [OK] Core: 570 passed, 1 Unix-only skipped on Windows. Java: 84 passed. Both analyses clean.

### Status

[OK] **Completed**

### Next Steps

- Optional device verification for Android/OHOS permissions and restore restart flow; no package build or device installation in this task.


## Session 8: Java offline IDE and real OHOS acceptance
<!-- trellis-session: v=2 fp=af779d2c837a73c4 -->

**Date**: 2026-10-22
**Task**: Java offline IDE and real OHOS acceptance
**Branch**: `main`

### Summary

Java adds180 to280 paired topics, nine direct tools, actual dirty-buffer compiler diagnostics and real local debugger; fixed missing OHOS JVM tmp path; all owned changes pushed. Umbrella stays in progress.

### Main Changes

- Exclusive common-core ownership respected; core Java-only9a1c8b9 pushed, no workspace/UI staging.

### Git Commits

| Hash | Message |
|------|---------|
| `142a9f0db39dfe61f5088a7562839d30d09074de` | fix(java): bound JVM processes and use sandbox temporary files |
| `a377d1ba33f57ced75d2b54912517b4a25f723ae` | feat(java): add offline diagnostics tools and local debugging |
| `f461881c2604d81b36b602f354361f584d4077b6` | test(java): verify the full catalog and runtime on OHOS |

### Testing

- [OK] 235 Java tests and analysis clean; core Java23 tests; hostJava17 and actual OHOS x86 catalog280 programs/1120 assertions pass.
- [OK] Actual OHOS exact CRLF Unicode unsaved diagnostics/no-source-writes/no-execution and16 JDI lifecycle checks pass; normal main restored.

### Status

[OK] **Completed**

### Next Steps

- Web receives live Mate90Pro API26 x86 device window119; Java must not touch target again without new agreement.
- Keep physicalARM64, other products and shared workspace/URI boundary gates open; do not archive umbrella.


## Session 9: Native GitHub builds and GPL alignment
<!-- trellis-session: v=2 fp=33cf3ba00f271893 -->

**Date**: 2026-11-17
**Task**: Native GitHub builds and GPL alignment
**Branch**: `ci/native-build-20261117`

### Summary

Built Android and OHOS ARM64/x86_64 on GitHub. Verified Android artifacts locally and exact OHOS artifacts in verification run 43949447383. Aligned three README GPL-3.0 declarations with the main studio LICENSE. Published retained verified inputs, preserved original application changes and 79 GiB WSL disk, and recorded download/restore instructions. Changes pushed on isolated ci/native-build-20261117 branch; main is not merged.

### Git Commits

| Hash | Message |
|------|---------|
| `d5e4026` | ci(native): build and publish mobile JDK artifacts on GitHub |
| `036e77e` | docs(license): declare GPL-3.0 across project readmes |
| `d136c72` | fix(native): select the complete OHOS libc++ header tree [skip ci] |
| `6759444` | fix(native): guard Xrender headers in OHOS headless builds [skip ci] |
| `796d5d0` | ci(native): verify published OHOS artifacts without rebuilding |
| `d0c7383` | docs(native): record verified cloud builds and artifact downloads [skip ci] |

### Status

[OK] **Completed**


## Session 10: Merge verified native builds into GitHub main
<!-- trellis-session: v=2 fp=23d10387d984f0bf -->

**Date**: 2026-11-17
**Task**: Merge verified native builds into GitHub main
**Branch**: `integration/native-main-20261117`

### Summary

User requested merging the completed native CI and GPL delivery. Verified remote main ancestry, reviewed scope, and exact merge-tree equality with tested branch 7eb5347. Pushed merge commit a0e8899 to GitHub main and verified its remote SHA. Existing four-target builds and artifact checks remain valid; merge message skips redundant CI. Original local main and all uncommitted application changes were preserved.

### Git Commits

| Hash | Message |
|------|---------|
| `a0e8899` | merge: integrate native CI builds and GPL-3.0 declarations [skip ci] |

### Status

[OK] **Completed**


## Session 11: Preserve portable Trellis knowledge for cloud migration

**Date**: 2026-11-27
**Task**: `.trellis/tasks/11-26-github-cloud-migration`
**Branch**: `main`

### Summary

Assigned implement/check peer restored tracking eligibility for portable
Trellis knowledge and aligned active instructions with cloud-only execution.
The main coordinator retains Git writes and publication ownership.

### Main Changes

- Removed blanket ignores for workflow, config, agents, scripts, specs, tasks,
  research and journals. Portable shared skill definitions remain eligible.
- Copied the parent workspace cloud rules verbatim into versioned AGENTS.md
  without removing existing Trellis or controlled-Chinese rules.
- Disabled implicit journal/archive Git commits. Updated active workflow,
  agent and verification guidance to require GitHub-hosted runners.
- Added the legacy app-package PRD supersession note while preserving original
  requirements and the three-ABI universal Android APK/format contract.
- Corrected archived native-task context paths to the actual archive tree.
- Moved 710 clearly generated/private files (21,767,993 bytes) into the
  authorized backup tree without deletion. Exact moves and reasons are in
  `D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/trellis-excluded/manifest-20261127-trellis.csv`.
  Fourteen previously tracked raw-evidence paths require coordinator review.
- Kept curated historical findings, source fixtures, patches, reproduction
  recipes and journals. Added notices explaining relocated raw references.

### Review and verification

Only source/text/file-metadata and read-only Git inspection occurred. Parent
cloud rules are contained verbatim. All 46 task context manifests resolve to
existing file targets. Runtime/private/binary exclusions remain effective.
No local build, test, analyzer, formatter, dependency installation, artifact
download, emulator/WSL/device startup or Git write was performed. No agents
were spawned. GitHub verification remains pending with the coordinator.

### Status

[WIP] **Peer scope delivered for coordinator review**. The migration and cloud
acceptance gates are not complete. No commit or publication claim is made.

### Next Steps

- Review the peer candidate/exclusion inventory and the 14 tracked relocations.
- Run all syntax/content/analysis/tests in GitHub Actions at the reviewed commit.
- Preserve coordinator-owned parent plans/audit/branches/cloud evidence and
  other peers' native-startup/app-package specs and application/CI changes.

## Session 12: Coordinated Java migration implementation

Date: 2026-11-27. Branch: main. Status: in progress.

The coordinator fast-forwarded release work, reconciled background interop,
committed portable core/vendor paths, added hosted delivery/check workflows,
redacted private configuration and preserved portable Trellis knowledge.
Commits: 468561d, e38420d, 81be244, 051ca90, 2a32e68.

All four Herdr Pi used gpt-6.1-sol with scoped ownership. Source/text review,
private backups and exact-path preservation are recorded in the active task.
Transient concurrency/upstream errors were retried before any model fallback.
No local product build/test or dependency operation ran. One accidental local
Git whitespace check is disclosed in implementation-checkpoint.md.

GitHub publication, exact-candidate cloud evidence, resolved app lock, Android
ARMv7, final core input and target handoff remain open. Do not archive this task
or delete the old checkout. Continue from the active task checkpoint and the
external orchestra progress file.


## Session 13: Complete Java rollout and begin cross-app toolchains
<!-- trellis-session: v=2 fp=6d94913a2d22bb66 -->

**Date**: 2026-12-03
**Task**: Complete Java rollout and begin cross-app toolchains
**Branch**: `feat/cross-app-toolchains-20261203`

### Summary

Merged rollout PR1 with successful source/native/six-platform/verification workflows. Retired merged branches and recycled temporary worktrees without file deletion. Recorded exact artifact attempts and retained failed baseline53 history. Current cross-app task implements amendment2 9e74ae678acf87573700161c38bc83e4aa09334f with disjoint Pi ownership; shared Core and Next-UID implementation receipts remain pending.

### Git Commits

| Hash | Message |
|------|---------|
| `5d6dec54ac07bfe16996173d2486bcfa4d586a48` | feat(release): deliver Java product rollout |
| `ba86eceb9aeef4cfb0f9195e83468e36f1b9c0b4` | docs(debugger): capture source identity and cleanup contracts |
| `5ce522c` | docs(rollout): record final hosted delivery evidence |

### Status

[OK] **Completed**
