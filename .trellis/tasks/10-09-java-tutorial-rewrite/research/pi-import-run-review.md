# Java import / rename / one-click run — code-path map and review

Work target: `.trellis/tasks/10-09-java-tutorial-rewrite`
Reviewer: independent Pi read-only researcher/reviewer (static review only)
Date: 2026-10-09
Revision: 5 — focused final recheck of U1/U2/U3, stale callbacks, and R-a

Requirements in force: (a) Run on **both** the Java example and tutorial code
blocks with status/output/errors/stop rendered **inline immediately under the
block on the same page** (no result dialog, modal/bottom sheet, or editor
navigation merely to execute), reusing the Java runner **service**; (b) Import
separate: class-name-only UI, source rename of declared class + all self
references, Chinese display title with unique ASCII `demo_*` directory.

Static-review disclaimer: I read code and tests only. I did **not** run `dart`,
`flutter test`, `javac`, the app or any build, and I did not render or inspect
screenshots. The author's results (inline 6/6 → now 10 tests, Java app 17/17,
core Java combined 45/45, consumers 53/53, analyze clean) are **author evidence**,
not results I reproduced. Snapshot note: the tree is being actively edited by
pi-terminal; the pointers below are the current read.

---

## A. Final verdict

**All previously open lifecycle items are RESOLVED at source AND covered by new
behavioral tests. No must-fix blocker remains for this review scope.**

- **U1** (raw non-`DemoRunFailure` startup throw left `_running` stuck) — RESOLVED.
- **U2** (rejecting `exitCode` future unhandled, spinner stranded + unhandled async
  error) — RESOLVED.
- **U3** (completion notify gated on cleanup success) — RESOLVED.
- **Stale callbacks vs newer runs** — RESOLVED (generation guard + test).
- **R-a** (ambiguous value-binding `Main` silent over-rename) — RESOLVED by
  conservative rejection, with both rejection and preservation tested.
- **P1** (existing-project import pre-check path) — RESOLVED (shared resolved
  `<Class>.java`).
- **P2** (no tests) — RESOLVED: `java_import_rename_test.dart`,
  `java_import_overwrite_test.dart`, `java_inline_run_test.dart` now exist and are
  substantive.

Minor non-blocking observations are listed in §E.

---

## B. U1 / U2 / U3 / stale-callback — current resolved evidence

File: `lib/widgets/code_snippet.dart`, `_DemoRunController`.

- **U1 — raw throw.** `run()` now has a catch-all after the specific one:
  `} on DemoRunFailure catch (failure) { _fail(generation, failure.message); }
  catch (error) { _fail(generation, error); }` (≈ lines 622–629). `_fail` clears
  `_running`, sets `_error` (using `failure.message` for `DemoRunFailure`, `'$error'`
  otherwise), notifies, and runs cleanup best-effort. So a raw `FileSystemException`
  from `DemoRunService.start` (whose `createSync`/`createTempSync`/`writeAsString`
  remain outside its try) is now surfaced and the spinner clears.
- **U2 — rejecting exit future.** The exit is observed with both branches:
  `exitCode.then((code) => _finish(generation, exitCodeValue: code),
  onError: (Object error) => _fail(generation, error))` (≈ lines 603–616). A
  rejected exit future clears `_running`, records the error, and is no longer an
  unhandled async error. Stream subscriptions also gained
  `onError: (Object error) => _fail(generation, error)`.
- **U3 — notify independent of cleanup.** `_finish`/`_fail` publish first, then
  clean up: `_running = false; _safeNotify(); unawaited(_clearSession().catchError((_) {}));`
  (≈ lines 632–648). Cleanup failure can no longer suppress the rebuild that stops
  the spinner. `_clearSession` additionally wraps each subscription cancel in
  `try/on Object` and `_safeDispose` swallows session-dispose errors.
- **Stale callbacks vs newer runs.** Every async callback guards on
  `_disposed || generation != _generation` (startup post-check, stdout/stderr
  listeners, exit handler, `_finish`/`_fail`); `cancel()` sets `_cancelRequested`
  so a startup-pending cancel disposes the late session and clears state; a late
  exit from a superseded run is ignored. Verified by the stale-callback test
  (§D).

The action row and the inline panel both subscribe to the same controller
(`_CodeSnippetState` adds `_onRunChanged` → `setState`, `code_snippet.dart` 51/59–61/
69; action row reads `_runController?.running` at 110/116; `_InlineRunPanel` adds
its own listener in `initState`). No stale-parent-subscription defect.

---

## C. R-a — ambiguous value-binding rename (resolved, rejection semantics)

`lib/services/java_source_renamer.dart`:
- `renameEntryClass` now calls `_hasShadowingValueBinding(source, target, oldName)`
  before rewriting and throws `JavaSourceRenameException` when the entry-class
  simple name is also bound as a value (variable/parameter/field). The comment is
  explicit: "Reject with a clear error instead of guessing."
- `_isTypeUse` classifies positions: type uses (`new`, `.`/`::` before; `Name.class`,
  `Name(`, `Name[`, `Name<`, `Name.`, `Name::`, `Name <identifier>` after) are
  renamed; a bare `Name` used as a value (e.g. `Name =`, `Name;`, `Name +`) makes
  the rename ambiguous and is rejected.
- Existing collision rules still apply (declared `newName` type; any code-position
  `newName` identifier).

Net effect: over-renaming a value binding is now impossible — the rename is
rejected instead, which is the requested conservative behavior. The trade-off
(legitimate-but-ambiguous sources cannot be imported with a rename) is acceptable
and documented in the helper.

---

## D. Regression-test boundary check (current files, author evidence)

`test/java_inline_run_test.dart` (10 widget tests via the `DemoRunService.startOverride`
/ `DemoRunSession.forTest` seams — real interaction, not happy-path mocks):
- inline output below code, no `AlertDialog`/`BottomSheet`, `<Class>.java` written;
- second tap while running does not double-launch;
- spinner clears on exit **without another tap**, output retained, rerun works;
- startup failure re-enables Run;
- cancel clears running and a **late exit does not resurrect** the spinner;
- **U1**: `startOverride` throws a raw `FileSystemException` → error text shown,
  spinner clears, `takeException()` null;
- **U2**: `exit.completeError(StateError(...))` → spinner clears, no exception;
- **U3**: `cancel: () async => throw StateError(...)` → completion still published,
  spinner clears, no exception;
- **stale callback**: cancel run 1, start run 2, complete run 1's exit → run 2's
  spinner stays running (`play` icon absent), then run 2 completes.

`test/java_import_rename_test.dart` (author evidence):
- declaration/constructor/self-refs; comments/strings/chars/text-block preservation;
  package+indentation;
- **R-a rejection** `('rejects source that binds the class name as a value')` with
  `int Main = 3;` → throws;
- **R-a preservation** `('accepts legitimate self-type field and parameter uses')`
  → `Demo next;`, `Demo[] peers;`, `Demo combine(Demo other)`;
- arrays/generics/static/factory/`::new`/`Main.class`; declaration/type-use/new
  collision rejection; identifier/path validation; ASCII `demo_*` uniqueness.

`test/java_import_overwrite_test.dart`: resolved `<Class>.java` target, `fileExists`
rejection, accepted replacement writes renamed code, uninterpretable source fails.

`test/java_content_render_test.dart`: layout fixtures assert the inline output is
**below** the code on the example-detail route and the tutorial-lesson route, with
no dialog/sheet.

`qfli_java/test/java_app_test.dart` (author evidence): real-JDK multi-file package
compile+run, compile-error diagnostics with `kProgramNotRunExitCode`, preserved
`System.exit(7)`, stdin, UTF-8, `DemoRunService` real run with real exit, and
renamed import compiling/running.

These tests exercise the boundaries I flagged (U1 raw throw, U2 rejection, U3
cleanup failure, stale supersession, R-a rejection/preservation), so the earlier
"only mocks of happy outcomes" concern is addressed.

---

## E. Minor non-blocking observations (not blockers)

- `_DemoRunController.hasResult` (`code_snippet.dart:558`) is dead (declared, never
  read) — cleanup only.
- `DemoRunService.start` still performs `createSync`/`createTempSync`/`writeAsString`
  outside its try; harmless now that the controller catch-all handles raw throws,
  but wrapping them in `DemoRunFailure` would keep the error message domain-specific.
- `test/_probe_snippet_test.dart` is a stray print-only diagnostic with no
  assertions (appears to be scratch scaffolding left by the implementing Pi) —
  should be removed so it does not linger as a fake "test".
- Overwrite behavior is covered at service level; the dialog's shared-resolution
  path is not separately widget-tested (covered indirectly by
  `render java import dialog shows class name only`).

---

## F. What I did not do

No execution (no generator/verifier/analyzer/tests/javac); no rendering or image
inspection. Author test results echoed as evidence only. No product files changed.
I did not re-review the unchanged 100-topic content.

## G. Final disposition

**PASS** for the content, import/rename, and inline-run scope. U1, U2, U3, the
stale-callback case, R-a, P1 and P2 are all resolved with source evidence and
behavioral test coverage. Only the minor cleanups in §E remain, none of which is a
must-fix. If any further lifecycle path is discovered that can leave `_running`
true or suppress a completion rebuild, it should be treated as must-fix; as of this
read, none is present.
