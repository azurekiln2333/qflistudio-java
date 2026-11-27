# Pi implementation handoff

Active task: `.trellis/tasks/10-09-terminal-run-current-file` (in_progress).
The user has already approved task creation, the plan and implementation. The user explicitly wants the right Herdr pi DeepSeek to implement. Do not create a task or ask for approval again. Continue the saved work.

You are not alone in the codebase. Both repositories had unrelated dirty files. Preserve all existing changes and do not commit. You authored the initial shared editor/terminal changes in the previous session; they are saved on disk.

## Ownership

Only edit `D:/MyNewProjects/qfli_studio_core/lib/editor/terminal_pane.dart`.
The independent check agent owns `editor_page.dart`, `test/editor_run_test.dart`, and `test/terminal_pane_test.dart`. The coordinator owns Java/task/spec files and screenshot rendering. Do not edit those files or spawn more agents.

## Read first

- `.trellis/tasks/10-09-terminal-run-current-file/research/visual-qa.md`
- `.trellis/spec/frontend/editor-terminal.md`
- Relevant local portions of your terminal file; avoid rereading unrelated large files.

## Finish these changes

1. Remove the extra play IconButton from the prompt row. Retain Enter/IME submission. Prompt, input and output must use the same 12.5 font size and 1.45 line height, with no extra blank row.
2. Constrain prompt width using actual pane constraints (maximum about 45%) and let the input expand into all remaining width. Long folder names must not push the input offscreen.
3. Replace InputChip pills/checkmarks with compact flat `Terminal N` / `Remote` labels. Preserve session switching, closing and creation. Keep a single continuous transcript canvas.
4. In `_runOnline` result handling, suppress exit code 0; show concise English `exit code N` for nonzero and retain the original numeric result.
5. In `runOnlineProject`, make the old successful preparation message silent too. Preserve actionable errors and real output.

Keep the existing shared ListView transcript/prompt design, busy state, command/history handling, cancellation, original output stream ownership and all user stdout/stderr. No new PTY, fake data or change to runtime routing.

Save small direct edits using edit/powershell. Do not use apply_patch (it stalled in this environment). Then format/analyze this file only using `D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe`, from the core repository. Do not run Flutter tests; the check agent owns that lock. Report saved changes and validation.
