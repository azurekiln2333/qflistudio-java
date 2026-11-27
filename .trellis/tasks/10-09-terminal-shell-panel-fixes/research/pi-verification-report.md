# Terminal panel fixes — final verification evidence (Pi)

Scope: `10-09-terminal-shell-panel-fixes` shared-core terminal/editor work only.
No commit, no settings/model changes, no Java/native/navigation edits.
The `editor_page.dart` HTML/web-preview branch was NOT touched by this work.

## Test results (exact)

Command (from `D:/MyNewProjects/qfli_studio_core`):

```
D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded \
  --timeout 90s test/shell_command_test.dart test/terminal_pane_test.dart test/editor_run_test.dart
```

Result: **61 passed / 0 failed** (`All tests passed!`).

Per suite:
- `test/shell_command_test.dart` — **30 passed** (`+30`), stable across 3 consecutive runs.
- `test/terminal_pane_test.dart` — **18 passed** (`+18`).
- `test/editor_run_test.dart` — **13 passed** (`+13`).

Full combined-run log: `%TEMP%\terminal_suite_run.log` (also reproduced inline above).

### Analyzer
```
D:/ProgramFiles/flutter_ohos/bin/cache/dart-sdk/bin/dart.exe analyze lib
```
Result: **No issues found!** (whole `lib` tree).

## Actual-widget render harness

Command (from `D:/MyNewProjects/qfli_java`):

```
D:/ProgramFiles/flutter_ohos/bin/flutter.bat test --no-pub --reporter expanded \
  .trellis/tasks/10-09-terminal-shell-panel-fixes/research/terminal_visual_test.dart
```

Result: **7 passed / 0 failed**.

## Latest terminal screenshots

Directory: `.trellis/tasks/10-09-terminal-shell-panel-fixes/research/screenshots/`

- `desktop-dark.png`
- `phone-dark.png`
- `phone-light.png`
- `short-viewport.png`
- `narrow-phone.png`
- `editor-desktop-expanded.png`, `editor-desktop-collapsed.png`, `editor-desktop-reopened.png`
- `editor-phone-expanded.png`, `editor-phone-collapsed.png`, `editor-phone-reopened.png`

## Notable fixes landed this session

- One `ShellBackend` per local session (real cwd, portable built-ins, cancellation).
- Portable real-filesystem commands: `ls`/`dir` (`-a`/`-l`/`-la`), `cd`, `pwd`,
  `clear`/`cls`, `cat`, `echo`, `mkdir -p`, `touch`, `rm` (`-f`/`-r`), with
  explicit unsupported-option errors; operator classification before tokenizing.
- Interrupt now cancels during shell probing/startup (startup race fixed);
  strict cancellation tests use a long sleep and require completion far before
  natural exit (both pass in ~1s).
- Panel: enlarged persistent drag handle, raw-displacement drag math, single
  authoritative collapsed state, no animation during drag, preferred height
  preserved, compact-band clamp bounds fixed, no collapsed overflow.
- Focus via pointer identity/travel/timing, excluding scrollbar/multi-touch;
  right scrollbar with persistent draggable thumb; per-session scroll offset
  retention; follow-bottom only when already following.

## Files touched by this work

- `lib/editor/terminal_pane.dart`
- `lib/editor/editor_page.dart` (terminal sizing/collapse/drag hunks only)
- `lib/terminal/shell/shell_backend.dart`
- `lib/terminal/shell/local_shell_io.dart`
- `lib/terminal/shell/command_parser.dart` (new)
- `lib/terminal/shell/portable_filesystem.dart` (new)
- `lib/terminal/models/terminal_session.dart` (consumer fix: restore nonzero
  exit-code notice for the standalone terminal after removing the localized
  banner from the backend)
- `test/shell_command_test.dart` (new), `test/terminal_pane_test.dart`,
  `test/editor_run_test.dart`

No other files were intentionally edited; `dart format` side effects on
unowned files (`lib/terminal/shell/ansi.dart`, `lib/terminal/shell/local_shell_stub.dart`)
were reverted.
