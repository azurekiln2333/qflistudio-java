# Terminal checkpoint (pause for Java rewrite priority)

Date: 2026-10-09. Status: **RESOLVED — all focused terminal suites green.**

## Current focused test result (exact)

```
flutter test --no-pub --timeout 120s
  test/shell_command_test.dart test/terminal_pane_test.dart test/editor_run_test.dart
```

`79 passed, 0 failed`.

- `test/shell_command_test.dart`: 41 passed.
- `test/terminal_pane_test.dart`: 22 passed.
- `test/editor_run_test.dart`: 16 passed.

`dart analyze lib` => No issues found.

Terminal render harness
(`.trellis/tasks/10-09-terminal-shell-panel-fixes/research/terminal_visual_test.dart`):
**7 passed / 0 failed**, 11 screenshots refreshed.
Java full suite (`qfli_java`): **22 passed / 0 failed**.

## Previously outstanding (now fixed)

1. **Short-viewport layout (175px).** Root cause: the editor card's fixed
   chrome (tab bar + `SymbolsBar` 44 + status bar 30) could consume the whole
   editor height, leaving the `Expanded` code view at zero height where
   `re_editor`'s `DefaultCodeLineNumber` asserts. Fix: the editor card is now a
   `LayoutBuilder` that sheds optional chrome as height shrinks (tabs < 220,
   symbols < 160, status < 110), guaranteeing a positive code-view height. The
   `minEditorHeight` terminal clamp and the terminal `Offstage` guard remain.
2. **Mid-short viewport (320px).** The menu item needed `ensureVisible` (the
   popup scrolls on short screens); the assertion now checks the terminal is
   visible and bounded while the editor stays positive, instead of asserting the
   collapsed header, which was wrong at that height.
3. **Stray `qfli_java/test/editor_run_test.dart`.** Provenance established: an
   earlier accidental copy of the shared-core editor/terminal test (imports
   `qfli_studio_core/editor/*`), unreferenced by any Java test/build config. It
   was removed; no other work affected.

## Independent-review findings status

- F1 path semantics: FIXED (empty/whitespace operands rejected; quoted `~` literal;
  `_requirePath` added; fake-home regression in `shell_command_test.dart`).
- F2 local Stop: FIXED (`_run` installs `session.cancelAction`; header Stop wired;
  regression added).
- F3 immediate cancel: FIXED (`_cancelRequested` opens before first await;
  `runExternal` no longer resets it; no-delay regression added).
- F4 partial-output merge: FIXED (pending rows cleared at every command boundary
  and before `attachOutput`; ordering regression added).
- F5 focus/selection: FIXED (pointer-move max travel, multi-touch cancel,
  scrollbar exclusion, double-tap deferral; regressions added).
- F6 duplicate scrollbar: FIXED (`ScrollConfiguration.copyWith(scrollbars:false)`).
- F7 AI geometry: FIXED (`aiCompact`/36px restored independently).
- F8 cwd fallback: FIXED (errors when session cwd is gone).
- F9 `cat` verbatim: FIXED (raw emission, no appended newline; raw-stream test).
- F10/F11 parser policy: FIXED (`EscapePolicy` shared by classify+tokenize;
  Windows drive roots/UNC/globs; strict fixtures). Also fixed a real regression
  where tokenize duplicated every character.
- Remaining: NONE. Both short-viewport tests are fixed (see the "Previously
  outstanding" section above), the corrected render harness is green (7/7), and
  the Java full suite is green (22/22). Task is complete pending final records.

## Owned files (unchanged during the Java-priority pause)

- `lib/editor/terminal_pane.dart`
- `lib/editor/editor_page.dart` (terminal sizing/collapse/drag hunks only)
- `lib/terminal/shell/shell_backend.dart`
- `lib/terminal/shell/local_shell_io.dart`
- `lib/terminal/shell/command_parser.dart`
- `lib/terminal/shell/portable_filesystem.dart`
- `lib/terminal/models/terminal_session.dart` (consumer fix)
- `test/shell_command_test.dart`, `test/terminal_pane_test.dart`,
  `test/editor_run_test.dart`
- task research/render scripts and `.trellis/spec/frontend/editor-terminal.md`

## Files changed since the earlier accepted CORE_SNAPSHOT_READY

- `lib/terminal/shell/command_parser.dart` (EscapePolicy + duplicated-char fix)
- `lib/terminal/shell/portable_filesystem.dart` (`resolve`/`_requirePath`)
- `lib/terminal/shell/shell_backend.dart` (cancel lifecycle, policy hook)
- `lib/terminal/shell/local_shell_io.dart` (cancel window, cwd error, policy)
- `lib/editor/terminal_pane.dart` (Stop wiring, pending finalize, focus, scrollbar)
- `lib/editor/editor_page.dart` (AI independence, minEditorHeight guard)
- `test/*` as listed above.

No commit/stage was performed. Pre-existing dirty tree preserved.
