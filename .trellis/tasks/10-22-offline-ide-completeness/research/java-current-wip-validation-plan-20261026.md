# Current Java WIP validation and commit map

This is a source/evidence review on October 26, 2026. It runs no SDK, JVM,
WSL, build or device command. The full R1-R14 umbrella remains in progress.
Integration grant715 is consumed and final721 is terminal. Nothing here grants
another execution window. Source or helper changes require a new frozen READY.

## Current evidence boundary

Read `java-host-publication-v2/runs/20261025T220844872445Z/outer.json`, its
`worker/report.json`, command4/5/6 logs and `root-terminal-observation.json`.
The actual result is clean `lib/test/tools` analysis, Java transport6 plus
named-workspace2 passes, and core Java integrity19 plus render7 passes.
The root observed terminal exit0 and every exact Job empty. Final sender exit0
and total28.720s are recorded. This is current host integration evidence.
The core render fixture was formatted before that successful run. Its tested
SHA-256 is229b98b41520281e643359ca115d03252c329fc955464d04427d2cc1738d665c.
The earlier a72379a3 identity was the pre-format source repair, not these tested
bytes. A new full observer must also bind actual resolved dependency libraries
(including re_editor), app/core assets, Spring Boot test data and render fonts.

Integration does not select diagnostics, process cancellation, raw debugger,
studio debugger, direct debugger page, runtime acceptance or the full app suite.
Compilation by analyze is not execution of those tests. Older recovery47 and
historical app235/OHOS results predate later lifecycle/provider changes.
The new source must not inherit their broader pass claims.

## Smallest remaining execution scopes

The worker constants refer to `run_java_host_window.py` as read on this date.
Its v2 observer is integration-only. A different suite needs its own reviewed
observer/readiness and fresh grant. Do not call the bare worker and infer a
final release: it deliberately never publishes that release.

| Priority | Existing worker scope | Concrete coverage still needed | Evidence to retain |
| --- | --- | --- | --- |
| 1 | `full`: one serial `flutter test --no-pub --concurrency=1 --reporter=expanded` | All current Dart test files, including the new provider/EOF/cancellation regressions. Most efficient next scope after green integration if it completes within a separately granted240s. | Full log, per-failure name, actual counts/skips, JDK selection, exact source/helper hashes, actual outer terminal and Job cleanup. |
| 2 only if full cannot finish or isolates a failure | `recovery`: process cancellation, OHOS transport, direct page, diagnostics, Problems adapter | Retry/dedup/late exit, failed Back cleanup and exact dirty compiler ownership. | Exact test names and outcomes. Do not repeat transport solely for another pass count. |
| 3 only if debugger still unrun or failed | `debugger`: studio provider, raw debugger, genuine-JVM direct page | Actual JDI operations plus the new provider and EOF ownership cases. This can require many real JVM launches. | Verified stops/steps, target exit, saved-byte preservation, cleanup and actual timeout results. |
| 4 if full did not execute acceptance | `focused`: diagnostics, Problems adapter, direct page, runtime acceptance | Acceptance harness now includes shared provider and native/build-identifier logic. It overlaps recovery; request only for an uncovered or failing case. | Host report must retain false device/install gates. |
| 5 | `jdk17`: exact current helper extracted by the pinned Linux probe | Compile/run current embedded JDI helper on actual OpenJDK17, not host25 with release17. This does not execute the Dart provider suite. | Both version17 probes, exact helper digests, actual checks, Linux PID/pgid/sid/startTicks and group-empty proof. |
| 6 separate content owner gate | `exercise17` | Frozen V1 contextual cases only. This is not a debugger/diagnostics WIP gate and does not prove all new contextual batches. | Keep its14-case/13-positive/1-compile-negative scope explicit. |

The next full observer should use worker210s, hard worker229s, outer232s and
8s root relay inside240s. The existing worker supports a full deadline up to
220s, but a deadline option is not a grant. A timeout is an incomplete suite.
If full exceeds its admitted budget, preserve the failure and split once by
the already-defined recovery/debugger scopes. Never enlarge the active grant.

`JavaProgramRunner` discovers the configured `javaHome`, `QFLI_JAVA_HOME`,
`JAVA_HOME`, then PATH. Most real-JVM tests do not pin Java17. Retain the actual
selected versions. Their pass can prove desktop behavior without proving the
packaged Java17 runtime. OS-specific case-alias tests skip outside Windows.

## Concrete unexecuted current regressions

`test/java_diagnostics_test.dart` now covers unsupported README/non-Java active
documents, invalid/missing/duplicate captures, canonical physical ownership,
Windows case aliases and superseding cancellation. It also covers exact CRLF,
tab/emoji UTF-16 offsets, new unsaved files, local lib/libs JARs, disabled
annotation processors, release17 API rejection, and actual compiler bounds.
The latest ownership cases are named `early transport failure waits for actual
exit before cleanup`, `stdout failure retains the snapshot until stderr reaches
EOF after exit`, and `late-start cancellation retries failure and retains the
live snapshot`. Integration does not run this file.

`test/java_diagnostics_controller_test.dart` has two real EditorController/
ProblemsBar cases: README active with/without Java sources must be unavailable,
not clean, and must not call javac. The debounce must actually advance.

`test/java_process_cancellation_test.dart` has three controlled process cases:
failed termination request retries the same worker, concurrent Stop shares one
real terminal result, and a timed-out cancellation succeeds after later exit.
These fixtures prove wrapper semantics. They are not a native kill-tree test.

`test/java_studio_debugger_test.dart` adds actual dirty multi-file CRLF source
breakpoints in secondary/nested classes, stop-on-entry, all steps, foreign/stale
tokens, paused-only breakpoint replacement, isolated roots and source ownership.
Its named cleanup cases include compiler stdout failure with pending stderr,
late native start after failed cancellation, automatic cleanup/scratch failure,
bounded copied locals without target method calls, Unicode byte-cap behavior,
recursive stack/local omissions, and distinct real/non-launched exit codes.
The raw `java_debugger_test.dart` and genuine Unicode-package page test must
continue to pass with the extended launch signature and embedded helper.

`test/java_debugger_page_test.dart` must run the new `failed cleanup keeps the
session and exposes a stop retry`, `Back retains failed cleanup until retry
really finishes`, and `late attach or pause cannot reopen controls while
stopping` cases. A direct saved-source page pass does not prove editor snapshots.

The six current `ohos_jdk_process_test.dart` cases already passed integration.
They exercise method-channel fixtures for partial UTF-8, cancel/poll retry and
retryable local cleanup. They do not prove the real OHOS native child lifecycle.

## Narrow commit sequence after corresponding gates pass

Use exact owned paths and review staged diffs. Untracked `lib/src/` must be
enumerated; the needed file is `lib/src/java_process_cancellation.dart`.
Never stage a directory, task tree, core index or mixed aggregate assets.

| Order and proposed conventional subject | Owned paths | Required gate/dependency |
| --- | --- | --- |
| A `fix(java): retain process ownership through retryable cleanup` | `lib/src/java_process_cancellation.dart`, `lib/java_runner.dart`, `lib/ohos_jdk_process.dart`, `lib/mobile_jdk.dart`, `test/java_process_cancellation_test.dart`, `test/ohos_jdk_process_test.dart` | Full or recovery, analysis. Transport6 is already current; process cancellation remains unrun. Preserve actual native gate as pending. |
| B `fix(java): validate exact unsaved diagnostic snapshots` | `lib/java_diagnostics.dart`, `test/java_diagnostics_test.dart`, `test/java_diagnostics_controller_test.dart`, `test/java_named_workspace_test.dart` | A first; full or recovery plus the already-green named-workspace tests. Retain the `saved_workspace.dart show isMainStudioRelease` import in the workspace fixture. |
| C `feat(java): extend local JDI snapshots and cleanup lifecycle` | `lib/java_debugger.dart`, `lib/java_debugger_page.dart`, `test/java_debugger_page_test.dart`, `test/java_debugger_page_jvm_test.dart`, `tools/java_debug_smoke.dart` | A first; current raw debugger/direct page/EOF regressions, exact-helper actual Java17. `test/java_debugger_test.dart` is unchanged but still must run. |
| D `feat(java): connect editor debugging to local JDI` | `lib/java_studio_debugger.dart`, `lib/main.dart`, `test/java_studio_debugger_test.dart`, `tools/java_studio_debug_smoke.dart`, exact provider spec/index changes | C first; full provider tests and current analysis. Dirty snapshots and source breakpoints rely on C's raw launch/helper extensions. |
| E `feat(java): bind runtime acceptance to current OHOS builds` | `tools/java_runtime_acceptance.dart`, `test/java_runtime_acceptance_test.dart`, `tools/build_ohos_audit.ps1` | A-D first; current full/focused acceptance tests plus builder review and actual source-bound build/install/runtime proof before any OHOS completion claim. Validator/test commit `e28c418` is already published and must not be recommitted wholesale. |
| F `fix(java): observe smoke stream failures before exit` | `tools/jdk_smoke.dart`, `tools/spring_boot_probe.dart` | Review only semantic `.ignore()` additions separately from formatter churn. Current analysis/full does not run these standalone entry points. Require their appropriate later actual runtime smoke before a behavior claim. |

The proposed subjects do not authorize premature commits. Keep a dependent
batch together if splitting would produce an unbuildable intermediate commit.
`java_debugger.dart` contains both helper and lifecycle work; split by hunks only
if the staged result itself passes its gate. Do not stage partially dependent
test overrides against an older launch signature.

`.trellis/spec/backend/java-editor-debugger.md` exists but is ignored/untracked
in the inspected tree. The modified backend index links to it. If D publishes
that contract, add that specific owned file explicitly. Do not publish a dangling
index reference. Put exact spec paragraphs into the matching batch, then record
actual outcomes in the task ledger after final review. Never archive the umbrella.

## Platform and remaining acceptance risks

The new embedded helper, provider, native refusal adapter and transport changes
need a newly source-bound OHOS HAP. Re-capture full dependency identities after
the known shared Pub-cache lockfile drift. Verify build target/nonce/input hash,
actual packaged SO/JDK bytes, native source association and restored build-profile
bytes. A signed filename or host acceptance JSON proves none of installation,
target identity or signature acceptance.

After an exclusive reachable device/signing handoff, run the current runtime
acceptance entry, retain real diagnostics, shared-provider/legacy debugger,
native OFFLINE_ONLY results and cleanup, and restore normal main. Keep x86_64
and physical ARM64 separate. No current device access or reservation is assumed.
No peer host result or README result closes these platform gates.
