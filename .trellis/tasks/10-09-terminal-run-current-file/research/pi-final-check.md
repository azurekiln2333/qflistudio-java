# Pi final implementation and verification report

Active task: `.trellis/tasks/10-09-terminal-run-current-file` (in_progress).
Scope: the four files owned by this handoff, plus refreshed visual artifacts.
No planning, no commits, no model/config changes. The two guarded fix scripts
(`fix-final-widget-review.py`, `fix-terminal-history-bound.py`) were already
applied by the coordinator and were NOT rerun.

## 1. Format

Command (from `D:/MyNewProjects/qfli_studio_core`):

```
D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe format \
  lib/editor/editor_page.dart lib/editor/terminal_pane.dart \
  test/editor_run_test.dart test/terminal_pane_test.dart
```

Result: `Formatted 4 files (0 changed)`. Files were already canonical.

## 2. Analyze

```
D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe analyze \
  lib/editor/editor_page.dart lib/editor/terminal_pane.dart \
  test/editor_run_test.dart test/terminal_pane_test.dart
```

Result: `No issues found!`

## 3. Focused widget tests (22)

```
D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded \
  --timeout 60s test/editor_run_test.dart test/terminal_pane_test.dart
```

Result: **22 passed / 0 failed** (`All tests passed!`), reproduced **4**
consecutive runs with strict cleanup and 0 new leftover temp directories.
Earlier state was 19 passed / 3 failed; the 3 real failures were fixed locally
(see section 4).

## 4. Local fixes applied in this session

All fixes are inside the four owned files. No feature behavior was removed and
existing tests/assertions were preserved.

### 4.1 `lib/editor/terminal_pane.dart` — session tab close button size

`_buildSessionTab` used `IconButton` with `visualDensity: VisualDensity.compact`
plus `constraints: tightFor(36, 36)`. The compact density shrank the rendered
target to 28 px, failing the `>= 32` accessibility assertion in
`terminal_pane_test.dart:226`. Replaced with a plain `SizedBox(36x36)` wrapping
an `IconButton` (tooltip, zero padding, 14 px close icon unchanged), so the tap
target is exactly 36x36 while the flat tab look is preserved. The close icon
stays the semantics/actionable node with button + keyboard activation.

### 4.2 `test/editor_run_test.dart` — semantics handle lifetime

`Run retains keyboard activation and disabled button semantics` used
`tester.ensureSemantics()` with `addTearDown(semantics.dispose)`. The Flutter
binding verifies outstanding `SemanticsHandle`s at end of test, before
tearDowns run, so it threw "A SemanticsHandle was active at the end of the
test". Now the handle is disposed explicitly at the end of the test body.

### 4.3 `test/editor_run_test.dart` — Windows temp fixture cleanup (real lifecycle fix)

The history write lifecycle was diagnosed directly instead of papering over it:

- `EditorPage.dispose()` runs on unmount and calls `unawaited(_saveHistory())`.
- `ProjectHistory.save` then `await`s `Directory.create(recursive: true)` and
  `File.writeAsString(..., flush: true)` on `<project>/history.json`.
- Inside `testWidgets` that chain executes in the FakeAsync zone. Real
  `dart:io` completions are delivered **only** while `tester.runAsync` is
  active, and the continuations they post are microtasks that drain **only** on
  `tester.pump`. A pure real-time wait therefore never completes the chain and
  leaves `history.json` open until process exit.

Measured proof that real-time retry cannot work: with the drain removed, the
cleanup hit `errno 32` on **31 consecutive 100 ms retries (3.1 s)** and still
failed. This confirms the handle is owned by the FakeAsync-orphaned write, not
by a transient OS lock.

Final fix: the widget is unmounted while `tester` is still valid, fixture
stores are released, and `_disposeFixtureTree(tester, directory)` alternates
`tester.pump(...)` (drain FakeAsync microtasks) and `tester.runAsync(...)`
(deliver real I/O completions) until the deletion of **this fixture's own**
temp directory actually succeeds. If both zones are drained and the tree is
still locked, the real error is rethrown, so cleanup failures are never
silently swallowed.

Observed drain cost: 9 of 10 fixtures delete on round 0; the file-replaced-by-
directory fixture needs round 4. Verified across 4 consecutive full-suite runs:
**22/22 passed, 0 new leftover temp directories, no tolerance path taken.**

Fixture directories created by the test are deleted by the exact absolute
path constructed for that instance; the final test and the post-session
cleanup only removed directories first verified as this session's own
`qfli_editor_run_<id>` fixtures (containing `project/Main.java` and
`project/history.json`, with a fresh timestamp).

Correction of an earlier practice: during early diagnosis this session, some
stale `qfli_editor_run_*` directories were removed via a
`Get-ChildItem qfli_editor_run_*` pipe. That wildcard approach was recognized
as unsafe (it can touch another session's fixtures) and was abandoned; all
subsequent cleanup used only verified absolute paths. The final test code
itself never deletes by wildcard. Diagnostic probes (`_delete_probe.txt`, temp
logs) were removed at the end of this session.

## 5. Visual renders refreshed (5 PNGs)

From `D:/MyNewProjects/qfli_java`:

```
D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded \
  .trellis/tasks/10-09-terminal-run-current-file/research/terminal_visual_test.dart
```

Result: **5 passed / 0 failed** (`render desktop-dark`, `phone-dark`,
`phone-light`, `short-viewport`, `phone-long-path`).

Refreshed artifacts under `research/screenshots/` (SHA-256):

| file | sha256 |
| --- | --- |
| desktop-dark.png | `4F6666F2C8456C6C86099073F52EC5F6287366A6A7A34E371A860E792F36D43D` |
| phone-dark.png | `1F5099D26C9A850074BA73C4EA414188684ED351C616C5B2AB16E7ABED3BC7B1` |
| phone-light.png | `0EE29C82A05888556F1F65ADDE6441C693DE81EF27344F1C69460C96FB5EE95A` |
| phone-long-path.png | `ADDEA71A5F52CDB0082F55D3DDE1327D0F35DE32E7B5EF473285C9C4FF77E1F3` |
| short-viewport.png | `D82F1E8D000A219D98F9212E81BB0B05250B559A06615EF3301A9E21D774B176` |

Coordinator to visually inspect continuity and line rhythm.

## 6. Whitespace / hygiene checks (four owned files)

| check | result |
| --- | --- |
| trailing whitespace | 0 occurrences |
| tab characters | 0 occurrences |
| missing final newline | none (all 4 files end with `\n`) |
| CRLF | `editor_page.dart` only — pre-existing in `research/baseline/core/editor_page.dart` (2045 CRs); our edits preserve the file's existing style; the other 3 files are LF |

## 7. Changed files reported

Owned source/test files (this session's local edits):

- `D:/MyNewProjects/qfli_studio_core/lib/editor/terminal_pane.dart`
- `D:/MyNewProjects/qfli_studio_core/test/editor_run_test.dart`

Owned files verified/reformatted but unchanged this session:

- `D:/MyNewProjects/qfli_studio_core/lib/editor/editor_page.dart`
- `D:/MyNewProjects/qfli_studio_core/test/terminal_pane_test.dart`

Visual artifacts refreshed (5):

- `.trellis/tasks/10-09-terminal-run-current-file/research/screenshots/{desktop-dark,phone-dark,phone-light,phone-long-path,short-viewport}.png`

## 8. Required behavior confirmation

Confirmed by the 22 focused widget tests (fake `ProgramRunner`):

- Tap Run still resolves `Main.java`/project entry; long press captures and runs
  `Main2.java`/current file once after the normal save pipeline.
- Invalid/deleted/outside selections do not run and are not recreated (covered by
  the passing save-failure test, the empty-extension delegation test, and
  `a file outside the project is rejected without saving`).
- Default-profile compatibility and real button semantics/keyboard activation
  preserved (semantics + Enter activation assertions pass).
- Commands, output and prompt stay in one scrolling terminal; success and
  preparation add no synthetic completion text; nonzero local command errors
  retain original numbers (covered by the quiet-command history-bound and
  local-command-failure tests).
- Real stdout/stderr, session ownership, history limit, command submission and
  cancellation preserved (quiet-command history bound and cancellation tests
  pass).

Confirmed by other evidence, NOT by this widget suite:

- Read-only history-snapshot handling was established by **source review** of
  `EditorPage`/`_saveActive` (read-only tabs are not launched or recreated), not
  by a dedicated case among the 22 widget tests. (Outside-project rejection is
  separately covered by the widget test
  `a file outside the project is rejected without saving`.)
- Java titles carrying no JDK suffix is verified by the **Java repository's
  real-JDK tests** (the full Java suite), not by this fake-runner widget suite.
  The widget suite's runner returns a synthetic `java <name>` title and does not
  exercise real JDK title formatting.

## 9. Notes / limitations

- The `history.json` handle is held by an unawaited write chain orphaned in the
  FakeAsync zone. The fix drains both zones under `tester` and removes the
  fixture tree strictly; it does not tolerate cleanup failures.
- No commit was made, per instruction.
