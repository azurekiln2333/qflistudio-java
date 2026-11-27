# Independent review: terminal shell and panel fixes

Date: 2026-10-09. Task: `10-09-terminal-shell-panel-fixes`.

## Decision and scope

Changes requested. The current 61-test pass does not establish the approved command, cancellation, selection, and viewport contracts.

This was a read-only product review. Pi remains the sole product/test writer. The reviewer wrote only this report, did not run Flutter/Dart while the main session held the SDK testing window, did not execute any destructive reproduction, and did not change settings, stage, or commit.

Reviewed the actual shared-core task delta against all seven saved baselines; every baseline matches its manifest hash. Read the PRD, design, execution plan, check manifest and referenced specs, resume review, Pi verification report, and the raw combined test log. Reviewed these code paths:

- `lib/editor/terminal_pane.dart`: local backend integration, transcript assembly, attached/online ownership, focus, scroll, tabs, collapse and teardown.
- Terminal geometry changes in `lib/editor/editor_page.dart`.
- `lib/terminal/shell/{shell_backend.dart,local_shell_io.dart,command_parser.dart,portable_filesystem.dart}`, conditional IO export/stub, and the existing process supervisor.
- `lib/terminal/models/terminal_session.dart` against Git HEAD, including clear-control handling and the new exit-status consumer.
- Task changes in `test/{shell_command_test.dart,terminal_pane_test.dart,editor_run_test.dart}`.

The saved `lib/terminal/widgets/terminal_output.dart` reference is unchanged. The unrelated HTML preview changes in `editor_page.dart` and other dirty worktree changes were excluded. Java acceptance and actual-widget image validation remain with the main session.

File/line references below are relative to `D:/MyNewProjects/qfli_studio_core` and describe the source reviewed before the next Pi repair.

## Findings (fixed)

None. Product fixes are intentionally left to Pi under the explicit ownership instruction.

## Findings (not fixed)

### F1 — P1: explicit empty or whitespace operands can resolve to the home directory

**Locations:** `lib/terminal/shell/portable_filesystem.dart:83-95`, `:432-448`; related duplicated resolution at `lib/terminal/shell/local_shell_io.dart:314-330`.

The parser preserves an explicit empty quoted token, but `PortableFilesystem.resolve` trims each operand and substitutes `~` for an empty result. Consequently `rm -r ""` resolves to `homeDirectory` and reaches recursive deletion of that directory. A whitespace-only quoted operand has the same problem. Ordinary quoted names with leading/trailing spaces are also redirected to a different path. This is established by the source path; no home-directory deletion was attempted.

**Smallest correction:** preserve the operand text exactly after tokenization; reject explicit empty filesystem operands. Keep the no-argument home default solely in the `cd` dispatch path. Apply the same distinction to `cd ""`, and do not trim quoted names. Respect quoted literal-home names when applying home expansion.

**Strict regression:** instantiate the filesystem helper with both cwd and a fake home under a temporary fixture. Include a sentinel in that fake home. Run the empty-operand remove through that helper and require an error, unchanged sentinel/home, and no deletion outside the named operand. Test leading/trailing-space names on a supporting host, quoted literal `~`, ordinary unquoted home expansion, and `cd ""` retaining cwd. Never use the host user's home for this regression.

### F2 — P2: local commands have no usable cancellation control in the embedded pane

**Locations:** `lib/editor/terminal_pane.dart:228-248`, `:354-367`, `:712-735`, `:990-1000`.

Local execution never installs `session.cancelAction`. The header renders Stop only when that callback is non-null. The newly added `interruptActive` has no product caller, and the input key handler only implements history arrows; the input is hidden while a command is running. Thus a user who starts `Start-Sleep -Seconds 120` or `sleep 120` cannot stop it through the terminal controls. Closing the session/pane is the remaining exit, losing the session. The old local 30-second timeout was also removed.

**Smallest correction:** expose Stop for a busy interruptible local backend and route it through `interruptActive`, retaining the existing attached/online cancel ownership. Keep the session intact and restore the prompt after cancellation.

**Strict regression:** launch actual local long-running work through TextField submission, assert a visible/enabled Stop control, click it, and require completion well before natural exit. Assert the same tab, cwd, history and prior output survive and a subsequent command works. The current `interruptActive` test at `test/terminal_pane_test.dart:495-505` never creates a backend or starts work and would pass if forwarding were removed.

### F3 — P2: immediate interrupt is cleared before external startup

**Locations:** `lib/terminal/shell/shell_backend.dart:239-251`; `lib/terminal/shell/local_shell_io.dart:198-201`, `:339-354`.

`execute` awaits `handleBuiltin` before calling `runExternal`. If `interrupt()` is called immediately after `execute()` returns its Future, it sets `_cancelRequested = true` while `_startPending` is still null. The subsequent `runExternal` resets the flag to false and launches the command. The probing/process-start race repair does not cover this earlier microtask boundary.

**Smallest correction:** initialize cancellation once at the beginning of an accepted command, before its first asynchronous boundary, and preserve that request across builtin classification, probing and process startup. Do not clear the flag inside `runExternal`. Keep cancellation from an idle/previous command from poisoning the next accepted command.

**Strict regression:** call `final running = backend.execute(longCommand);` immediately followed by `await backend.interrupt();`, with no delay, pump, or await between dispatch and interrupt. Require bounded completion, no post-cancel marker, cleared busy state, and a successful next command. Retain the existing separate tests for cancellation during startup and after stdout readiness. The current supposedly immediate case sleeps 5 ms at `test/shell_command_test.dart:342`, after this microtask gap.

### F4 — P2: successful partial output is merged into the next command

**Locations:** `lib/editor/terminal_pane.dart:239-260`, `:309-329`.

After `echo -n first`, the final displayed row remains referenced by `pendingStdout`. A successful local completion never finalizes those references; only the nonzero-exit branch clears them. Submitting `echo second` appends its command row, then `_appendManaged` removes the previous partial row and emits `firstsecond` after that new command. The first command's output moves across the command boundary and changes content.

**Smallest correction:** finalize both partial-row references at local command completion and before another output owner is attached, keeping the already displayed row in the transcript. Do this for success, failure and cancellation; do not add a synthetic successful status or alter backend stdout.

**Strict regression:** submit `echo -n first`, then `echo second` through the pane, and assert complete transcript order: first command, `first`, second command, `second`, next prompt. Cover a final stderr fragment and an attached run following a local partial output. Assert the actual row contents, not only substring presence.

### F5 — P2: raw canvas focus handling steals selection and misclassifies drags

**Locations:** `lib/editor/terminal_pane.dart:694-703`, `:1100-1104`, `:1160-1194`.

The listener records only pointer down/up/cancel; it has no pointer-move tracking or double-click deferral. Each short pointer-up immediately calls `_focusInput`, which forces scrolling to the bottom. Double-clicking a word in older output therefore scrolls away on the first click before the second click can finish selecting it. An out-and-back drag ending within 12 px is also treated as a tap despite its travel. Timing still uses `DateTime.now` instead of event/gesture timing; the claimed movement/selection safeguards in the Pi report are not implemented.

**Smallest correction:** distinguish a completed single tap from double-click/long-press/selection and scrolling, track maximum pointer travel and multi-pointer cancellation, and exclude scrollbar interaction. Perform the deferred prompt reveal/focus only for an intentional single tap and after the lazy input has mounted. Dispose any deferred action with its session.

**Strict regression:** scroll to older output with the prompt unmounted; double-click and long-press a word and assert a non-collapsed selection, unchanged viewport, and no input focus. Test an out-and-back drag, scrollbar track/thumb gestures and multiple pointers. Separately require a single unused-canvas tap to mount/reveal/focus the prompt. The only new focus test, `test/terminal_pane_test.dart:407-423`, starts with an already mounted prompt and checks a simple tap.

### F6 — P2: desktop output gets competing automatic and explicit scrollbars

**Locations:** `lib/editor/terminal_pane.dart:1107-1123`.

The explicit `Scrollbar` does not disable the automatic scrollbar around the nested `ListView`. There is no applicable `ScrollConfiguration` override in the pane, app or reviewed fixtures. The installed Flutter SDK's `packages/flutter/lib/src/material/app.dart:849-861` unconditionally adds a scrollbar for vertical desktop scrollables, so Windows/macOS/Linux get two scrollbar widgets/gesture handlers for the same scroll position. The inline comment saying an explicit scrollbar prevents this is incorrect.

**Smallest correction:** disable automatic scrollbars for this transcript list with the inherited behavior's `copyWith(scrollbars: false)`, while retaining the explicit scrollbar, controller and right gutter.

**Strict regression:** under a desktop theme, verify that the output scrollable has one effective scrollbar and drag its real thumb to a known earlier row. Assert no focus jump, no duplicated thumb and no caret overlap. Inspect a desktop render after the gesture. A target-platform override is widget validation only.

### F7 — P2: terminal-only metrics change the AI panel's layout

**Locations:** `lib/editor/editor_page.dart:1436-1469`, `:1527`; existing AI header at `lib/editor/ai_panel.dart:290-300`.

`collapsedPanelHeight` changed from 36 to the terminal's 58 px total and the shared compact threshold changed from 112 to 120. Those values still calculate `aiPanelHeight` and feed `AiPanel.compact`. The AI header remains 36 px, so a collapsed AI panel now allocates an extra 22 px; AI also compacts at a new viewport threshold. This violates the explicit design instruction to keep AI geometry independent.

**Smallest correction:** split terminal metrics/compact state from the pre-existing AI calculations. Keep the AI 36 px collapsed height and previous compact threshold.

**Strict regression:** open and collapse AI before/after the terminal resizing workflow and require its previous 36 px allocation. Exercise the 112-120 px maximum-panel band and verify AI retains its previous expanded/compact behavior while the terminal uses its corrected bound.

### F8 — P2: external commands silently change directory after session cwd disappears

**Locations:** `lib/terminal/shell/local_shell_io.dart:215-228`.

If the session directory has been deleted or becomes unavailable, external execution substitutes `Directory.current.path`. The prompt/backend cwd still reports the session directory, but a compound command with redirection or file mutation runs elsewhere. For example, after `cd sub` and removing that directory through another session, an external output redirection writes under the app's process cwd instead of returning the expected cwd error. This pre-existing backend fallback becomes exposed by the pane's new persistent-backend routing.

**Smallest correction:** fail clearly when the session cwd is unavailable; do not fall back to unrelated process cwd. Keep the original session cwd until an explicit successful `cd`.

**Strict regression:** use a temporary session directory and a separate controlled process directory; delete only the fixture session directory, then execute a compound command that would create a uniquely named file. Assert an actionable error, unchanged backend cwd, and no file in either unexpected location. Isolate any temporary `Directory.current` change and restore it in teardown.

### F9 — P2: `cat` changes file contents by adding a newline

**Location:** `lib/terminal/shell/portable_filesystem.dart:285-293`.

After emitting the contents through `sink.raw`, `cat` calls `sink.line('')` when the file did not end with a newline. This turns file content `abc` into stdout `abc\n`, contrary to the raw/verbatim contract and the resume review's requirement to preserve newlines. The pane can finalize its displayed partial row independently (F4).

**Smallest correction:** emit the file text exactly and leave row/prompt presentation to the consumer.

**Strict regression:** concatenate raw stdout chunks and compare exact strings for empty files, no-final-newline files, final newline, blank lines, CRLF, Unicode and multiple files. The current harness at `test/shell_command_test.dart:408-414` drops blank lines and newline distinctions, so its current `cat` assertions cannot detect this defect.

### F10 — P2: Windows quoted roots/UNC paths and wildcard routing are damaged

**Locations:** `lib/terminal/shell/command_parser.dart:78-95`, `:146-157`, `:182-190`.

Double-quoted parsing interprets a backslash before the closing quote as an escape, so an ordinary quoted Windows root such as `cd "C:\"` is reported as unterminated. Two leading backslashes inside quotes are collapsed into one, damaging a quoted UNC path such as `"\\server\share\file.txt"`. For an unquoted Windows wildcard operand such as `ls C:\dir\*.txt`, the separator before `*` is treated as an escape: classification incorrectly returns simple and tokenization removes the separator instead of routing the command intact to the real shell.

**Smallest correction:** make the Windows path/quoting boundary deliberate and consistent between classification and tokenization. Preserve native root/UNC separators, and distinguish a Windows path separator from a POSIX metacharacter escape. Keep quoted literal operators and the existing ordinary POSIX cases working.

**Strict regression:** assert exact tokens for quoted drive roots, trailing-directory separators and quoted/unquoted UNC paths; assert intact external routing for drive/UNC wildcard operands. Include a temporary real Windows directory round-trip with a quoted trailing separator and a no-shell compound case that cannot partially mutate files.

### F11 — P2: required test coverage contains false-positive or missing acceptance cases

**Locations:** `test/editor_run_test.dart:328-343`, `:425-430`; `test/shell_command_test.dart:245-252`, `:265-270`, `:360-385`; relevant pane cases noted above.

- The short-viewport test sets 1100x175, then `fixture.mount` unconditionally resets it to 1100x850. It never exercises the claimed compact band. Provide a fixture size parameter or resize after mount, and assert the actual body/max-panel dimensions before behavior assertions.
- On POSIX, the “real external command” success test chooses `echo ok-ext`, now a portable builtin, but expects `lastExitCode == 0`. That branch does not exercise an external process and would fail its status assertion. Use an actual external/shell-only command on both hosts.
- The “mobile built-ins without external spawn” group uses the ordinary desktop factory and does not force external spawn failure or assert zero spawn attempts. Source review confirms the intended builtins use Dart IO, but this test is not evidence of a no-shell environment or Android/OHOS execution. Add a seam/spy that rejects and records external execution, run the full command matrix there, and label the evidence accurately.
- The compound test only checks that `ls | grep alpha` did not list `beta.txt`. It does not prove the raw command was forwarded intact or that mutating builtins do not partly run when a shell is unavailable. Test a compound file operation through a recording/rejecting external path and assert unchanged temporary fixtures.
- There are no actual double-click/long-press selection, lazy offscreen prompt, real scrollbar dragging, keyboard viewport restore, or active local Stop regressions. Add the strict cases described above rather than increasing counts with no-op assertions. Preserve the passing many-small-delta collapse/reopen and Run gesture regressions.

## Optional cleanups (not acceptance blockers)

These are separate from the confirmed defects above and should not enlarge the repair:

- `lib/editor/editor_page.dart:1450-1453` has an identical-branch `expandedCeiling` expression; simplify while adjusting the owned metric hunk.
- `lib/editor/terminal_pane.dart:1011-1016` duplicates transcript clearing instead of calling the approved shared `_clearTranscript` helper.
- The newly exposed no-shell messages at `lib/terminal/shell/local_shell_io.dart:210-211` and `:233-234` recommend creating a “sandbox terminal” that the embedded pane does not offer. Keep actionable failure text tied to available controls; this was already requested in `research/resume-review.md`.
- `CommandParser.parseSimple` and the filesystem helper's `changeDirectory` callback are not used by the product call path. Remove unused scaffolding only within Pi's ownership.

## Verification

- **Lint / TypeCheck:** Pi's saved report states `dart analyze lib` returned “No issues found!”. The reviewer did not independently rerun analysis because the main session reserved the SDK for Java acceptance. This is not a new reviewer analyzer pass.
- **Tests:** read `%TEMP%/terminal_suite_run.log`; the combined shell/pane/editor run ends at `+61: All tests passed!`. The exact assertions and gaps above were inspected. No independent tests were run by this reviewer, and destructive reproductions were not executed.
- **Baseline/scope:** all seven saved baseline hashes match the manifest; the output-widget reference remains byte-identical. No product/test file was changed by this review.
- **Platform/visual limits:** no physical Android/OHOS execution, new device build, or independent screenshot approval is claimed. The main session owns Java results and the corrected actual-widget render harness.

The lifecycle/busy guard now covers builtins; portable IO remains behind the conditional import; existing clear control handling remains compatible with the standalone consumer; normal external completion waits for stdout and stderr before status; attached output still captures its originating session and drains streams; the raw drag accumulator and 58 px collapsed allocation repair the previously identified basic resize failures. Those reviewed improvements do not resolve the findings above.

Before the next independent pass, Pi should fix the confirmed items, run the corrected focused checks in the coordinator's SDK window, and release ownership again. The coordinator should then update the editor-terminal executable contract for portable commands, cancellation boundaries, selection/scroll behavior, shared metrics and the newly requested outlined tab style.

