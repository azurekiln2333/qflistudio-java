# Pi final implementation and verification handoff

Active task: `.trellis/tasks/10-09-terminal-run-current-file` (in_progress).
The user has approved all feature work and explicitly says pi DeepSeek should do the remaining work while the main session coordinates. Continue directly; do not create tasks, redo planning, ask approval again, or spawn another agent.

## Current state

You authored both shared editor UI changes in previous sessions. All saved code remains. The independent checker finished source review and supplied two guarded fix scripts. BOTH HAVE ALREADY BEEN APPLIED by the coordinator:

- `research/fix-final-widget-review.py`: fixes prompt remaining width, flat tab accessibility/keyboard close, test semantics-node selection, Windows test fixture cleanup and lint.
- `research/fix-terminal-history-bound.py`: uses existing bounded `_append` for local command echoes and adds a quiet-command history regression.

Do not rerun these one-shot scripts. The last test result before those fixes was 17 passed / 3 failed. After the scripts there should be 22 focused widget tests. Those post-fix tests have not yet run.

Already passed: Java full suite (20 tests), Java lib/test analysis, and five real TerminalPane screenshot renders before the final small layout fixes. The coordinator inspected all five screenshots; continuity and line rhythm were good.

## Your ownership now

The independent checker is finished and is not editing files. You now own any remaining local fixes in:

- `D:/MyNewProjects/qfli_studio_core/lib/editor/editor_page.dart`
- `D:/MyNewProjects/qfli_studio_core/lib/editor/terminal_pane.dart`
- `D:/MyNewProjects/qfli_studio_core/test/editor_run_test.dart`
- `D:/MyNewProjects/qfli_studio_core/test/terminal_pane_test.dart`

You are not alone in this workspace. Both repositories contain extensive pre-existing edits. Preserve them; do not reset, revert, commit, or format entire projects. Task baselines are in `research/baseline/` for scope comparison.

Read `check.jsonl`, the task PRD/design/implementation plan and `.trellis/spec/frontend/editor-terminal.md` as needed. No new feature design is required.

## Execute now

From `D:/MyNewProjects/qfli_studio_core`:

1. Run `D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe format` on the FOUR files above only.
2. Run the same Dart executable `analyze` on those four paths.
3. Run `D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded --timeout 30s test/editor_run_test.dart test/terminal_pane_test.dart`.
4. If any real failures remain, fix within your owned files, preserving test intent and all original features. Rerun only checks justified by each fix until green.

Then from `D:/MyNewProjects/qfli_java`:

5. Run `D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded .trellis/tasks/10-09-terminal-run-current-file/research/terminal_visual_test.dart` to refresh all five PNGs after the layout changes. The coordinator will inspect them.
6. Run task-scoped whitespace checks. Report exact passed counts, actual command results and all changed files. Save the final summary in `research/pi-final-check.md`.

There are no other Flutter tests running. Your global automatic retry limit is already 10. Do not change models/config or publish anything. Use edit/powershell for small saved changes, not apply_patch. If a tool fails, state the concrete failure and keep already saved work.

## Required behavior

Tap Run still resolves Main.java/project entry; long press captures and runs Main2.java/current file once, after the normal save pipeline. Invalid/deleted/outside/read-only selections must not run or be recreated. Preserve default-profile compatibility and actual button semantics/keyboard activation.

Commands, output and prompt stay in the same scrolling terminal. Success and preparation add no synthetic completion text, nonzero errors retain original numbers, and Java titles have no JDK suffix. Preserve real stdout/stderr, session ownership, history limit, command submission and cancellation.
