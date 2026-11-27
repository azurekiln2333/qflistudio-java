Active task: D:/MyNewProjects/qfli_java/.trellis/tasks/10-09-terminal-shell-panel-fixes

You are the trellis-implement worker for this task. The user has explicitly approved the final plan and just said "你指挥pi让pi实施下去". The coordinator ran task.py start; task status is now in_progress. Your previous read-only freeze is lifted FOR THIS TASK'S OWNED FILES. IMPLEMENT DIRECTLY now, do not spawn implement/check agents or ask for planning approval again.

Read the current prd.md, design.md, implement.md and implement.jsonl in the active task, plus the listed spec/research context. Apply trellis-before-dev. Your existing model/provider/settings stay unchanged.

Ownership in D:/MyNewProjects/qfli_studio_core:
- lib/editor/terminal_pane.dart
- lib/editor/editor_page.dart: terminal sizing, collapse, drag lifecycle and terminal constructor wiring ONLY; preserve unrelated Run/HTML/other panel edits
- necessary lib/terminal/shell/ files, including a small parser/IO builtin helper if useful
- test/terminal_pane_test.dart, a focused shell-command test file, and terminal height/drag cases in or alongside test/editor_run_test.dart
You are not alone in this codebase. Preserve other agents' work and the extensive pre-existing dirty tree. Seven current-file baselines were rechecked and unchanged immediately before this handoff; see research/baseline/manifest.json. Do not reset or overwrite files from Git HEAD, format unrelated files, commit, update tooling/settings, or modify the Java runner/native bridges/navigation. Main owns task/spec records and the visual-render harness. If an additional pre-existing product file is necessary, report it before editing.

Implement the approved design completely:
1. One ShellBackend per LOCAL session, initialized at the real project cwd; reuse the backend for execution, cwd, streaming and cancellation instead of the raw cmd/sh engine. Real-file portable commands: ls/dir (-a/-l/-la), pwd, cd with quoted paths, clear/cls, cat, echo, mkdir (-p), touch, rm (-f/-r/combined). Explicit unsupported-option/errors, no fake filesystem. Keep dart:io behind the IO implementation/conditional import; BaseShellBackend and the web stub must remain platform-neutral.
2. Classify unquoted shell syntax before builtin tokenization. Preserve raw pipelines/redirection/chaining/expansions for external shells; where a shell cannot run, report errors without partial file operations. Handle quoted spaces/Unicode/Windows backslashes/-- deliberately. localShellAvailable is a hint, not proof of device permission.
3. Preserve single command echo, output ordering/UTF-8/pending-line drainage/500-line bound and actual nonzero exit information. Clear is a control event that clears only the target transcript/pending output, not cwd/history/session identity. Keep attached Java/online runs and cancellation intact. Derive local busy state from the backend while preserving attached-run/preparation ownership; asynchronous builtins must not race a second command.
4. Per-session FocusNode. Canvas tap focuses/reveals the input even when lazy scrollback unmounted it, but long press/double-click selection, scrolling, header/menu controls and scrollbar/resize gestures must retain behavior. Avoid stealing focus or opening keyboard during resize.
5. Add a real right scrollbar using the session's scroll controller, with a text/caret gutter and no duplicated automatic desktop scrollbar. Retain session scroll positions and follow streaming output only when already following the bottom.
6. Tabs: visible outlines, clear selection, comfortable outer/inter-tab spacing, >=36px close targets, horizontal overflow, keyboard semantics. The new user request supersedes the previous borderless-tab preference.
7. Resize: enlarged persistent drag target and desktop cursor; single authoritative collapse state in the editor with compatible standalone pane usage; track actual displayed height under viewport clamps; no 150ms animation lag while dragging. Drag below threshold collapses to header, upward drag/control reopens, retain useful preferred expanded height and all session/running state. Keep AI-panel geometry independent.

Work in bounded saved steps. Use edit/write/powershell; do not lose already saved work if a tool fails. Do not produce only a report: implement and verify.

Validation (one Flutter command at a time; avoid running unrelated suites repeatedly):
- Flutter toolchain: D:/ProgramFiles/flutter_ohos/bin/flutter.bat and D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe.
- Meaningful shell tests on temporary real directories/files: required commands/options, quoting, cwd/session persistence, errors, unsupported syntax and compound-command classification, mobile builtins independent of process permission, desktop external output/cancellation.
- Widget regressions: clear/cwd/history, focus including offscreen input, selection versus taps, scrollbar dragging/history during stream, session switches, drag collapse/reopen, preferred height, tiny/keyboard viewport, disposal. Keep existing Run/long-press, stream and cancellation tests.
- Format/analyze affected Dart files. Run shared-core focused shell + terminal + editor suites using --no-pub --reporter expanded.
- Main will run the Java app regression suite and render/review the actual widget after you release the files.
Report progress, changed-file names, exact test/analyzer results and any blocker. On completion report concise results through this Pi pane; keep implementation available for independent review.
