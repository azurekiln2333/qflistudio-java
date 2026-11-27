# Planning evidence

## Current code

- `qfli_java/pubspec.yaml:14` uses the sibling shared core through a path dependency.
- Core `lib/editor/terminal_pane.dart:154` enters `_run`; `:174` starts `cmd /c` or `sh -c` with the fixed widget directory. It does not use the reusable shell backend. This explains Windows `ls`, display clearing, and non-persistent `cd` problems. No device execution was performed in planning.
- Core `lib/terminal/shell/shell_backend.dart:219` already handles `clear`/`cls`, `pwd`, `help`, and `cd`; `local_shell_io.dart` owns cwd, process supervision, shell resolution and streaming. Reuse this boundary rather than duplicate a pane command engine.
- Core `lib/editor/terminal_pane.dart:738` has an 8 px drag strip; the collapsed early return (`:685`) excludes it. The output at `:879` is a bare list with no canvas focus behavior or explicit scrollbar. Input (`:944`) has no per-session FocusNode. Tabs (`:1003`) have flat surfaces and only 4 px inter-tab spacing.
- Core `lib/editor/editor_page.dart:1391` computes a 70% maximum; `:1462` clamps dragging to at least 150 px. `:1443` animates each height change for 150 ms. The pane and parent maintain separate collapsed values.
- `lib/terminal/widgets/terminal_output.dart:198` provides a useful raw-pointer focus reference and `:226` wraps its list in a scrollbar. It is a reference, not a complete solution: long-press/double-click selection, offscreen lazy input, and scrollbar taps need explicit handling.
- Existing pane tests cover continuous prompt/output, stream drainage, errors, session ownership, keyboard tabs, cancellation, command submission/history, and the 500-line bound. They do not yet cover the reported `ls`/`clear`/resize defects.

## Pi review and decisions

The existing Java Pi worker is `pi-terminal`, observed at Herdr pane `wE:p3`. Retain its configured provider/model. The first review confirmed the runtime split and UI causes without file writes. The coordinator resolved suggested process/engineering questions without asking the user: the user already requested automatic collapse and authorized core edits; shared built-ins, helper placement, and portable filesystem command execution are technical choices within that scope.

The completed second review found no architectural blocker beyond safeguards now in the design: classify shell operators before built-in dispatch; use one local busy source and one editor collapse owner; avoid duplicate command echoes; consume clear as a control event; preserve text selection; stop unconditional bottom snapping; and disable the 150 ms animation during drag. The coordinator additionally requires IO built-ins to stay behind the existing IO conditional import. Pi did not edit files and remains idle until final plan approval.

## Working tree and ownership

Java initially has 26 uncommitted entries. The shared core also has extensive unrelated edits; the terminal/editor files and the previous focused tests are already modified/untracked. The previous task's final read-only Pi report mentions other language workspaces reviewing nearby HTML/Run routing. Limit ownership to the terminal and its sizing hunks.

Seven baseline copies and SHA-256 hashes are recorded in `research/baseline/manifest.json`; these preserve the pre-task bytes of the pane, editor, shell base/local backend, reference output widget, and both existing focused widget test files. Capture any additional pre-existing file before editing it. Recheck hashes at implementation handoff.
