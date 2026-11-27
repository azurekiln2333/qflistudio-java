# Preservation receipt — 2026-11-27

Active task: `.trellis/tasks/11-26-github-cloud-migration`.
Peer: Herdr `w5W:p4`. Coordinator: `w5W:p1`.
Source: `D:/MyNewProjects/qfli_java`.
Private backup: `D:/MyNewProjects/_migration-backup/qflistudio-java-20261127`.
Source HEAD observed: `60d97c783f29da767fafe503980812101f6aa61f`.

## Authority and boundary

The parent task is already `in_progress`. The peer owns `../cleanup.md`, this
receipt and the external backup manifest. Other writers own source, CI, Git
staging, commits and publication. This peer does not stage, commit, push,
resolve another writer's files or edit the target/core repositories.

Preservation uses copies only. Keep all source originals. Do not move a build
or core-work tree, source root, linked worktree or WSL storage. Do not enumerate
`build/wsl`. No deletion, local build, test, analyzer, formatter, syntax/content
check, dependency install/restore or artifact download is authorized.

## Corrected backup metadata

At first inspection, backup-root `backup-manifest.json` did not exist.
The earlier `cleanup.md` reference described an unwritten plan, not a receipt.
The actual prior operation is recorded in:

- `trellis-excluded/manifest-20261127-trellis.csv`: 710 rows, 21,767,993 bytes.
- `research/trellis-preservation-20261127.md`: prior peer's bounded handoff.
- `research/trellis-tracked-exclusions-20261127.txt`: 14 tracked exclusions.

The last two paths are in this task, not at the external backup root. This
peer did not perform the prior moves. Current checks use path/existence/length
metadata only. They do not re-read raw captures, logs or JSON payloads.
The new external `backup-manifest.json` now separates prior observations,
186 new copy receipts, retained originals and unexecuted proposals. Its
`authoredInventory.path` points to the exact 124-row authored-only CSV.

All 14 excluded paths were still tracked during this peer's read-only Git
inventory. Ignore rules do not remove them from Git. Coordinator disposition
remains required.

## Fourteen tracked exclusions

All 14 destination files exist. Each length matches its original CSV row.
All 14 source paths are absent, as the prior peer documented. Only the
coordinator may approve their Git-index disposition. This is not history
removal, secret clearance or authorization to delete a preserved copy.

Paths below are relative to
`.trellis/tasks/10-22-offline-ide-completeness/research/`.
Destinations use `trellis-excluded/tasks/10-22-offline-ide-completeness/research/`
under the private backup.

| File | Original CSV bytes | Preserved bytes |
| --- | ---: | ---: |
| `java-baseline-jdk17.json` | 33,438 | 33,438 |
| `java-debugger-ohos.jpeg` | 207,106 | 207,106 |
| `java-final-analysis.log` | 56 | 56 |
| `java-final-core-content-tests.log` | 3,786 | 3,786 |
| `java-final-full-test-supplementary-failure.log` | 35,189 | 35,189 |
| `java-final-full-test.log` | 34,722 | 34,722 |
| `java-final-host17-audit.json` | 1,992,008 | 1,992,008 |
| `java-final-host17-rerun.json` | 2,027,463 | 2,027,463 |
| `java-host17-audit.json` | 645,846 | 645,846 |
| `java-main-ohos.jpeg` | 121,542 | 121,542 |
| `java-ohos-x64-catalog-before-tmp-fix.json` | 1,476,121 | 1,476,121 |
| `java-ohos-x64-catalog-final.json` | 1,467,880 | 1,467,880 |
| `java-ohos-x64-runtime-acceptance.json` | 13,319 | 13,319 |
| `java-tools-ohos.jpeg` | 181,256 | 181,256 |

## Core review and hold

Read-only evidence:
`D:/MyNewProjects/qfli_studio_core/.trellis/tasks/11-26-github-cloud-workspace-migration/research/java-core-work-review.md`.
The report reviews published core baseline
`476a30acee21dc486ee2849dd8064a7be665e4d5`.
Its acceptance summary is **15 covered candidates, 1 duplicate, 5 unresolved**.
Covered means reviewed behavior, not byte identity or executed acceptance.
The one duplicate is `content/test/support/content_catalog_fixture.dart`.

The report's five unresolved ledger rows are:

1. `animation/lib/editor/retained_editor_host.dart`
2. `content/lib/pages/local_content_pages.dart`
3. `content/test/home_content_repository_test.dart`
4. `filters/lib/pages/home_page.dart`
5. `restore-layout/lib/editor/retained_editor_host.dart`

The report ledger is authoritative. The coordinator corrected its earlier
forwarded list on 2026-11-27. The former list is superseded, not a second valid
unresolved set. All five paths above are relative to `build/core-work/`.

Latest core progress was also read:
`D:/MyNewProjects/_orchestra/status/qflistudio-core.progress.md`, core parent
`task.json`, `implement.md` and `research/execution-preservation.md`.
Core implementation has resumed and the parent is `in_progress`. The earlier
stay-in-planning blocker is superseded. **No final accepted core migration SHA
is available.** The report's immutable baseline is not a final dependency pin.
The reviewed preservation and portability work does not establish target parity.

Retain all 20 non-identical Dart variants, all 21 Dart originals and the
reviewed integration helpers. A copy in `authored-source-hold/` is a preservation
hold, not archive-only acceptance. Keep the entire original `build/core-work/`
in place, including private/unreviewed surroundings. Do not execute the three
old Python helpers: they write into another repository and can partially
overwrite newer source before checking their assertions. Core-owner disposition
remains open for whole-file differences and helper publication.

## Writer check documented before raw copying

A read-only `Win32_Process` path/name scan found
`matchingCaptureProcessCount=0` for `output/device-bg`,
`tools/power-report/captures` and their known capture/background helpers.
The initial scan had 172 unavailable command lines. The coordinator explicitly
confirmed that limitation. This is **no known live writer**, not absolute proof
of no writer. No process was stopped, launched or signaled.

A repeat scan at **2026-11-27T07:37:11.5212965Z** found zero matching processes
among 1,227 processes. It had 166 unavailable command lines. The current
metadata shell was excluded from matching. No raw payload was read.

The coordinator confirmed no known raw capture writers in this coordinated
workspace. The original pre-copy receipt was written at
**2026-11-27T07:38:24.8769519Z**, before any raw copy. A final pre-copy process
scan at **2026-11-27T07:42:30.6550751Z** found zero matches among 1,228
processes, with 165 unavailable command lines. These changing visibility
counts do not prove global writer absence.

Copy controls resolved only the two exact roots below. Every traversed path
was checked against the source/backup bounds. Reparse points and destination
collisions were rejected. All raw input files were held open with
`FileAccess.Read` / `FileShare.Read` throughout copying. This rejects existing
file writers and prevents new file writers while those handles are held.
Source membership, length and last-write metadata were unchanged after copying.
This is a bounded stable copy, not an atomic filesystem snapshot or proof
against a hidden future writer. Never infer a scenario pass from these files.

| Exact source root | Exact private destination |
| --- | --- |
| `output/device-bg/` | `private/output/device-bg/` |
| `tools/power-report/captures/` | `private/tools/power-report/captures/` |

The four reviewed authored exceptions also have independent copies under
`authored-source-hold/tools/power-report/captures/`: the three `scratch/*.ps1`
helpers and `invalid-unverified/README.md`. The README rejects scenario
acceptance from the captures. It is authored evidence-validity rationale, not
a raw device-pass claim. Keep hard-coded device identifiers private.

## Completed copy receipts

Copy window: **2026-11-27T07:42:31.3799111Z–07:42:37.7694334Z**.
Each destination used create-new semantics. No existing backup was overwritten.
Every source original remains. Paths and byte lengths were read back at
**2026-11-27T07:52:08.4927357Z**: all 186 new copies and all 14 prior tracked
exclusion copies matched their recorded lengths. No raw payload was inspected
or hashed. Metadata agreement is not cryptographic byte-equivalence.

| Copy group | Files | Bytes |
| --- | ---: | ---: |
| Core Dart variants, including the duplicate fixture | 21 | 441,355 |
| Core integration helpers | 3 | 5,235 |
| Core authored provenance, kept private | 32 | 79,858 |
| Core authored fragment | 1 | 86 |
| Direct build authored files | 5 | 61,119 |
| Host source/helpers | 12 | 10,553 |
| Termux source patches | 42 | 98,458 |
| Spring probe source | 4 | 5,456 |
| Authored exceptions inside captures | 4 | 14,352 |
| **Authored subtotal** | **124** | **716,472** |
| Private `output/device-bg/` exact root | 4 | 1,922,001 |
| Private `tools/power-report/captures/` exact root | 58 | 5,900,719 |
| **New-copy total** | **186** | **8,539,192** |

No complete build/core-work tree was copied or moved. Unreviewed surrounding
logs/screenshots remain at the original source. WSL, generated build trees,
source roots, worktrees and other repositories remain untouched.

## Refs and stash backup

Coordinator created
`pre-integration/post-reconciliation-refs-20261127.bundle` under the backup
root. Observed length: **3,355,285 bytes**. Last write:
**2026-11-27T07:42:49.2456218Z**. Read-only `git bundle list-heads` advertises:

- `refs/stash`: `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2`.
- `refs/heads/main`: `60d97c783f29da767fafe503980812101f6aa61f`.
- Both linked-worktree HEADs and the existing backup/release/tag refs.

This peer did not create, overwrite, unpack, restore or run a validation
harness on the bundle. The older `pre-integration/all-refs.bundle` remains
untouched and predates the stash. Neither bundle preserves ignored authored
payloads merely because it preserves Git refs.

## Exact authored file inventory

Machine-readable, authored-only receipt:
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/authored-source-hold-manifest-20261127.csv`.
It has **124 data rows**, 54,538 bytes. Columns include category,
`sourceRelativePath`, absolute source/destination, source/copy byte length,
source last-write time, original-retained flag, copy time and status.
The external JSON also contains these rows in `copyReceipts`; select categories
not starting with `private-raw:`. The CSV does not enumerate raw capture
payloads.

All paths below are relative to the Java source root. Each exact copied path
is `authored-source-hold/<source-relative-path>` under the private backup.
The source and destination byte lengths are the same at read-back.

### Core Dart source — 21 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/core-work/animation/lib/editor/retained_editor_host.dart` | 16895 |
| `build/core-work/animation/test/retained_editor_animation_test.dart` | 11486 |
| `build/core-work/content/lib/content/asset_content_repository.dart` | 2467 |
| `build/core-work/content/lib/pages/local_content_pages.dart` | 18670 |
| `build/core-work/content/test/asset_content_performance_test.dart` | 7074 |
| `build/core-work/content/test/home_content_repository_test.dart` | 7919 |
| `build/core-work/content/test/local_content_lazy_catalog_test.dart` | 6803 |
| `build/core-work/content/test/support/content_catalog_fixture.dart` | 3081 |
| `build/core-work/dialog-cancel/lib/editor/new_file_dialog.dart` | 8285 |
| `build/core-work/dialog-cancel/test/new_file_dialog_test.dart` | 8040 |
| `build/core-work/dialog-cancel/test/retained_editor_test.dart` | 30996 |
| `build/core-work/editor/lib/app.dart` | 3975 |
| `build/core-work/editor/lib/editor/editor_page.dart` | 104249 |
| `build/core-work/editor/lib/editor/retained_editor_host.dart` | 12840 |
| `build/core-work/editor/lib/pages/home_page.dart` | 39094 |
| `build/core-work/editor/lib/widgets/code_snippet.dart` | 28765 |
| `build/core-work/editor/test/retained_editor_test.dart` | 25075 |
| `build/core-work/filters/lib/pages/home_page.dart` | 40496 |
| `build/core-work/filters/test/home_project_scope_test.dart` | 8790 |
| `build/core-work/restore-layout/lib/editor/retained_editor_host.dart` | 19490 |
| `build/core-work/restore-layout/test/retained_editor_test.dart` | 36865 |

### Core integration helpers and fragment — 4 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/core-work/apply_editor.py` | 1397 |
| `build/core-work/apply_home_content_cache.py` | 1325 |
| `build/core-work/fix_editor_tests.py` | 2513 |
| `build/core-work/restore-layout/test/retained_editor_layout_cases.dart.fragment` | 86 |

### Core authored provenance — 32 files, private publication review required

| Source-relative path | Bytes |
| --- | ---: |
| `build/core-work/animation/handoff.md` | 1916 |
| `build/core-work/content/handoff.md` | 7307 |
| `build/core-work/dialog-cancel/research/dialog-lifecycle.md` | 12659 |
| `build/core-work/dialog-cancel/handoff.md` | 2968 |
| `build/core-work/dialog-cancel/completion.md` | 1398 |
| `build/core-work/dialog-cancel/ownership.md` | 1017 |
| `build/core-work/editor/handoff.md` | 5246 |
| `build/core-work/filters/handoff.md` | 2257 |
| `build/core-work/restore-layout/handoff.md` | 3257 |
| `build/core-work/restore-layout/completion.md` | 1287 |
| `build/core-work/restore-layout/ownership.md` | 754 |
| `build/core-work/floating-about/ownership.md` | 1420 |
| `build/core-work/floating-about/commit-about.txt` | 276 |
| `build/core-work/floating-about/commit-anchor-fix.txt` | 322 |
| `build/core-work/floating-about/commit-backup.txt` | 670 |
| `build/core-work/floating-about/commit-floating.txt` | 352 |
| `build/core-work/floating-about/core-ready.txt` | 763 |
| `build/core-work/floating-about/pi-about-prompt.txt` | 1410 |
| `build/core-work/floating-about/pi-backup-prompt.txt` | 1872 |
| `build/core-work/floating-about/pi-backup-safety-followup.txt` | 1602 |
| `build/core-work/floating-about/pi-floating-prompt.txt` | 1604 |
| `build/core-work/floating-about/pi-settings-followup.txt` | 1618 |
| `build/core-work/animation-prompt.md` | 1814 |
| `build/core-work/apk-animation-report.md` | 4925 |
| `build/core-work/apk-final-prompt.md` | 1273 |
| `build/core-work/apk-final-report.md` | 4319 |
| `build/core-work/apk-prompt.md` | 2211 |
| `build/core-work/content-prompt.md` | 2945 |
| `build/core-work/core-ready-notice.md` | 1695 |
| `build/core-work/editor-prompt.md` | 3332 |
| `build/core-work/filters-prompt.md` | 1863 |
| `build/core-work/plan.md` | 3506 |

### Direct build authored files — 5 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/content_code_import_audit_test.dart` | 47154 |
| `build/entryability-jdk.patch` | 939 |
| `build/java-studio-jdk17-probe.py` | 9355 |
| `build/content-import-acceptance.md` | 2297 |
| `build/startup-acceptance.md` | 1374 |

### Host source/helpers — 12 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/host-tools/android-clang` | 344 |
| `build/host-tools/android-clang++` | 361 |
| `build/host-tools/headless-fontmanager.patch` | 1020 |
| `build/host-tools/ohos-clang` | 238 |
| `build/host-tools/ohos-clang++` | 308 |
| `build/host-tools/ohos-dlinfo.patch` | 360 |
| `build/host-tools/ohos-hotspot.patch` | 942 |
| `build/host-tools/ohos-probe.c` | 82 |
| `build/host-tools/ohos-reconfigure.sh` | 1843 |
| `build/host-tools/ohos-zero-build.sh` | 2368 |
| `build/host-tools/ohos-zero-memory-update.sh` | 1394 |
| `build/host-tools/update-app-layout.sh` | 1293 |

### Spring probe source — 4 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/spring_boot_probe/pom.xml` | 1796 |
| `build/spring_boot_probe/run_probe.ps1` | 2126 |
| `build/spring_boot_probe/src/probe/ProbeApplication.java` | 1208 |
| `build/spring_boot_probe/src/probe/ProbeController.java` | 326 |

### Termux source patches — 42 files

| Source-relative path | Bytes |
| --- | ---: |
| `build/termux-openjdk17-patches/0001-libinet-include-netinet-in.h-for-android-builds.patch` | 768 |
| `build/termux-openjdk17-patches/0002-os_linux-add-android-checks-and-fixes.patch` | 1423 |
| `build/termux-openjdk17-patches/0003-Define-sys-gettid-on-arm-and-aarch64.patch` | 1244 |
| `build/termux-openjdk17-patches/0004-Disable-posix-print-uptime-overridden-by-linux.patch` | 1323 |
| `build/termux-openjdk17-patches/0005-Link-against-system-libiconv.patch` | 1555 |
| `build/termux-openjdk17-patches/0006-aarch64_get_thread_helper-Thread-current.patch` | 1255 |
| `build/termux-openjdk17-patches/0007-Remove-aarch64_get_thread_helper.patch` | 1176 |
| `build/termux-openjdk17-patches/0008-Use-Android-s-strerror_r.patch` | 1062 |
| `build/termux-openjdk17-patches/0009-Use-utimensat-on-android.patch` | 4103 |
| `build/termux-openjdk17-patches/0010-Fixed-Java_sun_nio_fs_UnixNativeDispatcher_futimes.patch` | 1976 |
| `build/termux-openjdk17-patches/0011-Add-CXXFLAGS_JDKLIB-to-CXXFLAGS.patch` | 1584 |
| `build/termux-openjdk17-patches/0012-Use-ASCII-codeset-on-android.patch` | 1896 |
| `build/termux-openjdk17-patches/0013-Fix-libjvm.so-path-when-run-from-Android-app.patch` | 2952 |
| `build/termux-openjdk17-patches/0014-arm-cast-address-to-char-when-clearing-cache.patch` | 839 |
| `build/termux-openjdk17-patches/0015-Don-t-run-fpu_control-related-functions-on-Android.patch` | 2324 |
| `build/termux-openjdk17-patches/0016-Libfontmanager-link-against-libawt-to-fix-link-error.patch` | 1548 |
| `build/termux-openjdk17-patches/0017-Try-to-get-libjvm.so-path-from-proc-self-maps-on-and.patch` | 2655 |
| `build/termux-openjdk17-patches/0018-Warn-instead-of-exiting-if-getcpu-2-is-unsupported.patch` | 859 |
| `build/termux-openjdk17-patches/0019-Remove-pre-UAL-aliases.patch` | 4178 |
| `build/termux-openjdk17-patches/0020-arm-fix-assembly-in-os_linux_arm.cpp.patch` | 916 |
| `build/termux-openjdk17-patches/0021-Add-workaround-for-tagged-pointers-on-Android-12.patch` | 2000 |
| `build/termux-openjdk17-patches/0022-x86-always-compile-with-PIC.patch` | 1878 |
| `build/termux-openjdk17-patches/0023-Fix-StackOverflowError-on-ARM.patch` | 895 |
| `build/termux-openjdk17-patches/0024-android-dlvsym-is-available-if-ANDROID_API-24.patch` | 886 |
| `build/termux-openjdk17-patches/0025-Update-hardcoded-paths-to-work-in-termux.patch` | 30524 |
| `build/termux-openjdk17-patches/0026-elfFile.hpp-no-need-to-define-ELF-32-64-_ST_TYPE-on-.patch` | 1230 |
| `build/termux-openjdk17-patches/0027-os-linux-add-getloadavg-implementation-for-android.patch` | 1144 |
| `build/termux-openjdk17-patches/0028-os-linux-use-getpagesize-instad-of-SHMLBA.patch` | 1327 |
| `build/termux-openjdk17-patches/0029-libjava-change-return-type-of-strerror_r.patch` | 2406 |
| `build/termux-openjdk17-patches/0030-make-cflags-handle-arm-like-other-arches.patch` | 1097 |
| `build/termux-openjdk17-patches/0031-Fix-bugs-in-File.getCanonicalPath.patch` | 7063 |
| `build/termux-openjdk17-patches/0032-JvmMapfile.gmk-filter-same-symbols-for-linux-and-and.patch` | 1068 |
| `build/termux-openjdk17-patches/0033-Fix-build-with-lld-17.patch` | 999 |
| `build/termux-openjdk17-patches/0034-Remove-sysThreadAvailableStackWithSlack-from-hotspot.patch` | 1223 |
| `build/termux-openjdk17-patches/0035-hotspot-os_linux-do-not-use-dlinfo-and-RTLD_DI_LINKM.patch` | 892 |
| `build/termux-openjdk17-patches/0036-OUTTREE-bionic-type-redef-fix.patch` | 1058 |
| `build/termux-openjdk17-patches/0037-Fix-hardcoded-paths-in-jdk.attach.patch` | 1167 |
| `build/termux-openjdk17-patches/0038-Do-not-disable-new-dtags.patch` | 977 |
| `build/termux-openjdk17-patches/0039-disable-statx-syscall.patch` | 1511 |
| `build/termux-openjdk17-patches/0040-make-autoconf-define-ARM-for-arm-build-with-clang.patch` | 1381 |
| `build/termux-openjdk17-patches/0041-android-Prevent-build-of-libsaproc.patch` | 1055 |
| `build/termux-openjdk17-patches/tmpdir-path-length.diff` | 1041 |

### Authored capture exceptions — 4 files

| Source-relative path | Bytes |
| --- | ---: |
| `tools/power-report/captures/scratch/identify_buttons.ps1` | 2950 |
| `tools/power-report/captures/scratch/run_copy_scenario.ps1` | 4175 |
| `tools/power-report/captures/scratch/run_scenario.ps1` | 5619 |
| `tools/power-report/captures/invalid-unverified/README.md` | 1608 |

## Cloneable-source follow-up — open gate

The private backup and this inventory do not put source payloads in a fresh
clone. Root `build/` is hard-banned from publication. Raw capture trees also
remain excluded. Do not force-add either tree or bulk-publish the private hold.

Coordinator/core owner must map every accepted authored item to a reviewed,
versioned source file, inert patch or exact published provenance. Use a
non-generated, non-capture destination with original-path/intent documentation.
Review/redact device identifiers, machine paths and private prose first.
Keep historical helpers inert and label their non-execution contract. Record
each accepted destination or superseding immutable revision in a per-file
ledger. Preserve the five unresolved variants in cloneable reviewed form
without silently enabling old UI behavior. All 20 non-identical original
variants remain held until core-owner disposition. No archive-only acceptance
or successful fresh-clone preservation is claimed here.

## Review and handoff gate

The peer's repository candidate paths are exactly:

- `.trellis/tasks/11-26-github-cloud-migration/cleanup.md`
- `.trellis/tasks/11-26-github-cloud-migration/research/preservation-receipt-20261127.md`

Keep the external JSON, authored-only CSV, source-hold payloads, refs bundles
and raw copies outside Git. The exact 14 previously tracked exclusions are
listed above and in the existing tracked-exclusions file. This peer made no
index/ref/commit writes and preserved other agents' source edits.

Only source/Git/file metadata inspection and authorized copy receipts ran
locally. No local validation harness or cloud pass is claimed. Cloud checks,
publication security, cloneable-source disposition, final core SHA,
source/target parity, signing, worktree-owner release and destination
acknowledgement remain open. Safe read-only cleanup proposals are in
`../cleanup.md`; no deletion or move command is authorized.
