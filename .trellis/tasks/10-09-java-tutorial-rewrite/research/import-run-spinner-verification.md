# Java import/run/spinner verification report (final)

Date: 2026-10-09. Status: **verified, uncommitted.**

## Commands and results (exact, latest)

| Command | Result |
| --- | --- |
| `dart analyze lib` (qfli_studio_core) | No issues found |
| `flutter test test/java_content_test.dart test/java_content_render_test.dart test/java_import_rename_test.dart test/java_import_overwrite_test.dart test/java_inline_run_test.dart` | **54 passed / 0 failed** |
| `dart analyze test` (qfli_java) | No issues found |
| `flutter test` (qfli_java, whole suite) | **24 passed / 0 failed** |
| Terminal suites + render harness from the terminal task | 79/79 focused, 7/7 render (reused, not rerun) |

Core Java suite breakdown: content integrity/migration 16, render 7, import
rename 17, import overwrite 4, inline run lifecycle 10.

Evidence tiers (important):
- The **10 core inline-run lifecycle tests** use **controlled runner/session
  seams** (`StudioProfile.current.runner` recording runners, and
  `DemoRunService.startOverride` / `DemoRunSession.forTest`) to drive
  U1/U2/U3, cancel and stale-callback state deterministically. They prove the
  controller lifecycle, **not** a real JDK execution.
- The **Java-app tests** (`qfli_java/test/java_app_test.dart`, part of the 24)
  and the **`real-run-*` render captures** use the **actual JDK**
  (`JavaProgramRunner` -> real `javac`/`java`). The real-run render assertion
  checks the genuine stdout lines render inside the inline panel, using
  `example.output` only as an oracle.

All runs use a bounded outer process timeout and the `runAsync` boundary for
real `dart:io`; no unbounded waits.

## Spinner bug — root cause and fixes

Root cause: `_CodeSnippetState` read the run controller's `running` for the Run
button/spinner, but only `_InlineRunPanelState` subscribed to the notifier, so
the action row never rebuilt on completion until an unrelated rebuild.

Fixes (reviewer PASS on U1/U2/U3 + stale callbacks):
- `_CodeSnippetState` now subscribes to the controller (`_onRunChanged`).
- **U1**: `run()` catches all errors, not only `DemoRunFailure`, so a raw
  filesystem/start throw still clears `_running`.
- **U2**: the exit future is observed with `onError`, so `exitCode.completeError`
  clears `_running` and does not leak an unhandled async error.
- **U3**: completion/error state is published **before** cleanup; cleanup runs as
  best-effort (`catchError`), so a cleanup failure cannot suppress the rebuild.
- Generation guard: stale callbacks from an older/cancelled/disposed run cannot
  overwrite a newer run's state.

Tests (`test/java_inline_run_test.dart`, 10): inline output below code from a
real run, no dialog; no double-launch; completion without a second tap; rerun;
startup failure; cancel; U1 raw startup throw; U2 rejecting exit future; U3
cleanup failure; stale old-run callback vs newer run.

## Import rules

- Java dialog shows the **class name** (label `类名`), no `.java`; pasted
  `.java`/path input normalized, path components rejected.
- Source rename covers declaration, constructors, `new X`, self-type uses
  (`X[]`, `List<X>`, `static X`, `X.factory()`, `X.class`, `X::new`), preserving
  comments/strings/chars/text blocks/package/indentation.
- **R-a**: source that binds the class name as a value (variable/parameter/field)
  is rejected with a clear error before any write (conservative), instead of
  silently renaming the value binding. Name collisions and uninterpretable
  source also fail clearly.
- Existing-project import resolves the target once (`<Class>.java`), so the
  overwrite pre-check and write agree (rejection + accepted replacement tested).
- New projects use a unique ASCII `demo_<ts>_<rand>` directory; the persisted
  display name keeps the Chinese title.

## Inline run UX

Run output renders inside the code block, directly below the code, on both the
tutorial and example pages. No dialog, no bottom sheet, no editor navigation.
The real runner (`RunnerService.runProject` via the app's `ProgramRunner`) is
reused; `expectedOutput` is never used as simulated execution.

## Screenshots and provenance

Directory: `.trellis/tasks/10-09-java-tutorial-rewrite/research/screenshots/`

| file | bytes | route / fixture / runner |
| --- | --- | --- |
| `real-run-java-example-route.png` | 85807 | REAL Java runner (JDK) on `ExampleDetailPage` for `java-example-001`; genuine stdout inline |
| `real-run-java-tutorial-route.png` | 135712 | REAL Java runner (JDK) on `LocalTutorialsTab` -> lesson detail; genuine output inline |
| `inline-run-example-route.png` | 85617 | LAYOUT FIXTURE runner on the actual `ExampleCodeTab` detail route |
| `inline-run-tutorial-route.png` | 142903 | LAYOUT FIXTURE runner on the actual tutorial lesson route |
| `import-dialog-java.png` | 76443 | import dialog overlay with class field `类名` = `Main` |
| `example-{beginner,intermediate,advanced}-{list,detail}.png` | 76-162 KB | actual example list/detail routes |
| `tutorial-beginner-{list,detail}.png` | 145-148 KB | actual tutorial list/lesson detail routes |

Fixture-runner images are explicitly labelled (`fixture-runner` title /
`fixture-runner-output` lines) and are layout/provenance evidence only; the two
`real-run-*` images carry genuine JDK stdout. The real-run assertion checks the
actual stdout lines render **inside the `CodeSnippet`** (the inline panel), using
`example.output` only as an oracle.

Pixel inspection was performed by the coordinator, not this worker (this model
cannot view images). The font gap the coordinator reported (Chinese stdout
rendering as tofu in the code/output style) was a **test-harness fallback** gap:
`EditorFonts.fallbacks` includes the generic `monospace` family, so the harness
now registers `NotoSansSC-VF.ttf` under `monospace` (and `Noto Sans SC`) in the
render harnesses. Production fonts are unchanged and no real output was replaced.
