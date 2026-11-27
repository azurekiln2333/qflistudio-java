# Current code evidence and implementation boundary

## Ownership and baseline

Java profile and ProgramRunner: `qfli_java/lib/main.dart:24`, `lib/java_runner.dart:35`.
Shared Run: `qfli_studio_core/lib/editor/editor_page.dart:714`.
Shared transcript: `qfli_studio_core/lib/editor/terminal_pane.dart:606` and `:673`.
The affected core files are already modified before this task. Capture full file baselines before implementation and review only our incremental delta. The shared-core root contains no AGENTS.md or .trellis specs; apply the Java task contracts to this integration boundary.

## Entry routing

- `EditorController.current` is the active OpenFile (`editor_controller.dart:26`). OpenFile can represent another project or a read-only historical snapshot (`editor_controller.dart:36-45`, `:71-79`). Reject those for this long-press action rather than silently falling back.
- `_runProject` saves a snapshot of the open-file list before calling `RunnerService.findEntry` (`editor_page.dart:732-743`). Capture the explicit active file before the first await and validate it before the save loop, since saveFile can recreate a missing file.
- `saveFile` already captures source contents before its queued write (`editor_controller.dart:192-232`). Reuse this mechanism; do not introduce a second save pipeline.
- `RunnerService.findEntry` respects configured entryFile and then profile/default candidates (`runner_service.dart:59-117`). Normal Run must keep this behavior; long press must not mutate config.
- The current Run action is an IconButton (`editor_page.dart:1004`). Use a single tap/long-press gesture owner; ensure long press does not also trigger tap, keep accessibility and keyboard activation.
- The Java runner accepts explicit entryFile, validates project containment, compiles all Java sources, and derives the main class from entryFile (`java_runner.dart:35-46`, `:71`, `:127-133`). No new Java run API is needed.

## Terminal design evidence

- `_run` emits localized exitCode even for code 0 (`terminal_pane.dart:198-213`). `_runOnline` emits every result (`:394-405`), and `attachOutput` emits runEnded for all exit codes (`:642-650`). Suppress successful markers at these presentation points; keep numeric return values.
- `attachOutput` captures its owning session before listening (`terminal_pane.dart:614`) and must retain that binding while the user switches tabs.
- Existing full-screen terminal `TerminalOutputView` already uses prompt-as-final-row and one ColoredBox/ListView (`terminal/widgets/terminal_output.dart:76`, `:221-240`). Reuse this layout pattern, not its incompatible ShellBackend session model.
- Local Run preparation messages are introduced by `_runProject` (`editor_page.dart:730`, `:805`). Make successful preparation silent while retaining busy state and error paths.
- Java embeds full-width JDK suffixes in two return titles (`java_runner.dart:160`, `:185`). Remove at the source instead of filtering arbitrary user output in the terminal.

## Focused verification

- Existing `test/java_app_test.dart` has real JDK multiple-source, package, diagnostic, exit-code, stdin and UTF-8 tests; the final routing test currently asserts that the title contains JDK and needs its new contract.
- Add widget behavior tests for single-fire tap vs long press with Main2 active, short transcript prompt continuity, tall output scrolling, success silence and failure visibility. Prefer public gestures/TerminalPane APIs over testing private implementations.
- Add a real two-main-class runner regression proving explicit entry runs Main2 while default findEntry still chooses Main.

## Pi status

Herdr caller is wE:p2; the user-requested right sibling wE:p3 hosts pi-terminal. It received the research brief but its configured provider returned HTTP 502 then 429 for three automatic retries. A single subsequent retry was submitted. No product edits have been delegated during planning.
