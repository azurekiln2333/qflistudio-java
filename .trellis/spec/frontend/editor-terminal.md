# Editor Terminal and Run Contract

## 1. Scope / Trigger

Use this contract for the shared editor Run button, embedded terminal presentation, or Java runner display titles. The actual UI belongs to `../qfli_studio_core/lib/editor/editor_page.dart` and `terminal_pane.dart`; Java execution belongs to `lib/java_runner.dart`. Preserve unrelated uncommitted work in both repositories.

## 2. Signatures

- `ProgramRunner.run({required String projectPath, required String entryFile})` remains the execution boundary.
- `TerminalPaneState.beginPreparation([String? title])` marks the terminal busy. An absent/blank title is silent preparation.
- `TerminalPaneState.attachOutput({required String title, required Stream<String> stdout, required Stream<String> stderr, required Future<int> exitCode, Future<void> Function()? cancel})` returns the original exit status after stream drainage.
- The editor routes both gestures through its existing `_runProject` flow; an explicit entry override must be validated before saving. No project configuration change is needed.

## 3. Contracts

Normal Run uses `RunnerService.findEntry(project.path)`, including an explicit project entry and profile defaults. Long press captures `EditorController.current` when the gesture fires and runs that source exactly once. Do not reread the active tab after awaits or silently fall back to the default entry on invalid selection.

Use one Material tap/long-press gesture owner. Keep button semantics, disabled state, keyboard activation and a discoverable long-press hint. The raw long-press listener around CodeEditor does not wrap the Run toolbar and must not be modified for this feature.

Validate the explicit file before the save loop: saving a stale OpenFile can recreate a deleted file. Reuse the existing save queue and runtime routing, including dependency compilation, package handling and cancellation. A nonempty profile extension list constrains selection; an empty/unspecified list delegates support to the existing runner.

Commands, stdout, stderr and the next prompt share one top-aligned scrollback and one canvas. The prompt is its last row, with the same line rhythm as output, and is hidden while a run/preparation owns the pane. Keep a bounded history and session-specific controllers. Capture the session before listening to streams so switching tabs never redirects output.

Use the same monospace 12.5px / 1.45 line rhythm for prompt, input and output. Bound the prompt to at most 45% of the real pane width with a non-flex ConstrainedBox, then let the input Expanded consume all remaining width. A Flexible prompt beside Expanded reserves unused flex space even when the prompt is short. Keep flat session labels with selected/button semantics and keyboard activation; constrain close controls outside compact IconButton density so their actual touch area remains 36px.

Every transcript addition, including a command with no stdout and exit code 0, must pass through the existing _append trimming path. The terminal retains at most 500 lines; do not rely on a synthetic completion line to trigger trimming.

Successful completion adds no synthetic line. All presentation paths (local command, attached streams and online result) suppress exit code 0. Nonzero status remains visible in concise English, and the returned integer is unchanged. Preserve `kProgramNotRunExitCode` for fallback logic. Never strip, translate or regex-filter user stdout/stderr to remove UI labels.

Java successful titles are `java <mainClass>` (package-qualified when appropriate). Compilation failures use `javac <source-file>` while retaining the compiler diagnostic. Do not append `(JDK)` or localized run/preparation banners to the transcript.

## 4. Validation and Error Matrix

| Input/state | Required behavior |
| --- | --- |
| Tap with Main2 active | Resolve the configured/default entry, normally Main.java |
| Long press with valid Main2 | Save through the existing pipeline; run Main2 once |
| No active file, read-only, missing, outside project | Short error; no runner invocation, save recreation or default fallback |
| Extension excluded by a declared profile list | Short error before saving/running |
| No declared extension restriction | Let the existing runner determine support |
| Save fails | Display failure and do not launch the program |
| Program exits 0 | Preserve output and restore the following prompt silently |
| Program exits nonzero | Preserve stderr and numeric status; show a concise status |
| Session switch during output | Output and completion stay in the originating session |

## 5. Good / Base / Bad Cases

- Good: Main.java and Main2.java share a helper; tap, long press, tap produces Main, Main2, Main without changing the project entry.
- Base: an empty or short transcript begins at the top; the next prompt sits immediately below the last output line.
- Good: long output and small panel heights scroll normally; dark and light themes keep one continuous canvas.
- Bad: moving a fixed input bar next to the output without including it in scrollback still produces two separate areas.
- Bad: a long-press wrapper and an independent child tap callback can create competing gesture ownership. Do not add ad hoc timers for the Run gesture.

## 6. Required Verification

Run all verification in this contract on GitHub-hosted runners only, including
formatting, analysis, real-JDK tests and rendering. Do not start local device,
emulator or WSL probes. Keep raw artifacts on GitHub and device gates open
when no authorized cloud route exists.

- `test/java_app_test.dart`: real JDK default -> Main2 -> default execution, shared helper, package-qualified titles, diagnostics and exit semantics.
- Shared `test/editor_run_test.dart`: public tap/long-press gestures, exactly one invocation, default-entry preservation, save ordering and invalid selection. Inject a recording runner through existing `StudioProfile.current.runner`; do not add a public editor test seam.
- Shared `test/terminal_pane_test.dart`: prompt/output positions and shared scrolling, input reaching the usable right edge, busy visibility, success silence, nonzero diagnostics, quiet-command history trimming, session/cancellation ownership and keyboard-accessible session close.
- Render the real widget at wide, narrow, light and short heights; inspect text rhythm, prompt placement, clipping and header controls. A test counting Divider widgets is insufficient visual evidence.
- Format changed Dart files and analyze the affected shared-core files and Java app. Do not claim a device build/run from a widget or desktop JDK test.
- Editor widget teardown must drain both FakeAsync microtasks (tester.pump) and real I/O (tester.runAsync) after unmount before deleting its own fixture directory. EditorPage.dispose schedules an unawaited history.json write; real-time deletion retries alone cannot finish that chain. Keep cleanup bounded and throw the final error rather than swallowing it.

## 7. Wrong vs Correct

Wrong: change `findEntry` to return the active file, so every ordinary tap changes behavior.
Correct: normal Run keeps resolution; only the long-press action supplies a validated explicit entry to the common path.

Wrong: replace exit codes with zero or remove arbitrary text containing JDK to hide status noise.
Correct: keep runtime data intact and suppress only synthetic successful status at its rendering boundary; change the Java-owned title at its source.

Wrong: show a lesson's declared `expectedOutput` as if it were execution output.
Correct: run the code through the real runner and render only its actual stdout/stderr.

Wrong: present a run in a modal dialog, bottom sheet, or a jump to the editor.
Correct: render run status and output inline, directly below the code block on the same page, scoped to that block.

Wrong: leave the Run spinner until the next rebuild (e.g. notify only after
cleanup, or catch only a custom failure type).
Correct: publish completed/error/cancel before best-effort cleanup and observe
both resolution and rejection of the exit future; guard stale callbacks with a
generation id.

Wrong: rewrite an unrelated local/field/parameter that happens to share the entry
class name during a text-level rename.
Correct: reject genuinely ambiguous (value-binding shadowed) source with a clear
error before writing anything.

Wrong: name an imported lesson project's directory with the Chinese title.
Correct: keep the Chinese title as the persisted display name and use a unique
ASCII `demo_*` directory on disk.

## 8. Unified in-app sandbox terminal

There is one terminal implementation. The editor pane, the home built-in
terminal and the quick-tools local terminal all run on `SandboxShellBackend`
(`../qfli_studio_core/lib/terminal/shell/sandbox_shell_backend.dart`), created
through the single factory `createSandboxShell(...)` in `local_shell_io.dart`.
`LocalTerminalPage` is a thin wrapper over `TerminaxTerminalPage`; do not add a
fourth engine. `LocalShellBackend` survives only as the desktop delegate for
commands the sandbox does not implement.

Built-in file commands operate on **real** files under `sandboxRoot` with Dart
file IO (`ls`/`dir`, `cd`, `pwd`, `cat`, `echo`, `mkdir`, `touch`, `rm`, `cp`,
`mv`, `clear`/`cls`, `help`), so the terminal works where exec is forbidden.
`..` and absolute paths can never leave the root: `resolveSandboxPath` throws
`SandboxEscapeException`, which surfaces as a plain "不能越出沙盒目录" error and
leaves `cwd` untouched. Errors are honest; a built-in that fails is still
*recognised* and must not fall through to a shell.

## 9. `sandboxRoot` versus `startDirectory` per entry point

`SandboxShellBackend` takes two independent paths. `sandboxRoot` is the
absolute confinement boundary; `startDirectory` is where `cwd` begins. Callers
choose both; the backend never guesses.

| Entry point | `sandboxRoot` | `startDirectory` |
| --- | --- | --- |
| Editor (`terminal_pane.dart`) | app private data directory when already resolved, else the project | the current project directory |
| Home built-in terminal (`terminax_terminal_page.dart`) | `AppPaths.storageDirectory()` | the same app private data directory |
| Quick tools (`LocalTerminalPage`) | inherited from `TerminaxTerminalPage` | inherited |

`TerminalManager.create({required String sandboxRoot, String? startDirectory})`
is the only creation path; the prompt's `~` is the sandbox root, not the home
directory. If a project lives outside the app data directory, the constructor
widens the root to the start directory instead of rejecting the session, so the
terminal still works while remaining confined.

## 10. `TerminalCommandDelegate` and its honesty obligation

A host language app injects its toolchain through
`StudioProfile.terminalCommandDelegate` (the profile is the only coupling; the
shared core must not depend on the Java app). The delegate receives the sandbox
backend and the **raw** command line and returns `true` only when it handled the
line. The Java implementation is `_javaTerminalDelegate` in `lib/main.dart`,
routing `javac`/`java` through
`JavaProgramRunner.runToolchainCommand({workingDirectory, arguments})`.

Honesty rules the delegate must keep:

- Tokenize with `CommandParser` using the sandbox's `EscapePolicy.backslashLiteral`
  policy so a quoted operand survives as one argument
  (`javac "src/Hello World.java"`). Do not split on whitespace.
- Refuse compound lines (`CommandParser.classify != simple`) by returning
  `false`, never by running `javac` with `|`, `&`, `>`, `*` … as operands. The
  sandbox then names the unavailable construct (see §11).
- Read `backend.cwd` at call time so `javac`/`java` see the directory the prompt
  shows after `cd`; pass arguments through verbatim (`-d`, `-cp`,
  `--module-path`, `-encoding`); never reorder or rewrite them.
- Stream real stdout/stderr and the exit code via `backend.runStreams(...)` and
  return `false` when no result can be produced, so the sandbox can report.

App-level wiring must set the delegate on the manager (`initState` **and**
`_createSession`, because the profile may be swapped in tests and multi-profile
hosts) before `create(...)` reads it. The manager keeps the field across
sessions, so an auto-recreated session after the last tab closes still receives
it.

## 11. JDK dispatch and compound-syntax refusal

The terminal never execs on mobile. `runToolchainCommand` reuses the same JDK
resolution as the Run button: on desktop `_findJdk()` and `Process.start`; on
mobile `MobileJdk.prepare()` + `OhosJdkProcess.start`, with `javac` as the module
entry `jdk.compiler/com.sun.tools.javac.Main`. Its output is decoded with
`Utf8Decoder(allowMalformed: true)`: javac prints diagnostics in the host code
page (GBK on a Chinese Windows) and a strict decoder would replace the real
diagnostic with `shell: FormatException`.

`BaseShellBackend.handleBuiltin` classifies unquoted `|`, `&`, `;`, `<`, `>`,
backticks, `$(...)`, `*`, `?`, `[` as `CommandSyntax.compound` and routes the
whole line to `runExternal`. With no delegate claim, `SandboxShellBackend`
reports the specific unavailable feature (pipeline, redirection, chaining,
wildcard expansion, command substitution) and falls back to the generic
"不支持该命令" text only for a plain unknown command. Quoted operators are
literal operands and must not be reported as syntax.

On desktop the factory offers the line to the delegate first and then to a real
`LocalShellBackend` fallback. The fallback must mirror that shell's output and
exit status back into the sandbox (`delegateToProcessShell`); calling
`execute` without subscribing would run every desktop-only tool silently and
lose its status, and interrupt would not reach the real process.

## 12. Required Verification for the unified terminal

- `test/sandbox_terminal_test.dart`: built-in commands, quotes/spaces, escape
  prevention, root parameterisation, per-construct compound messages, the cwd
  contract, and `delegateToProcessShell` forwarding against a backend double.
- `test/terminal_manager_delegate_test.dart`: the app-level page wires the
  profile delegate into `TerminalManager`. Assert through `execute`, not by
  inspecting the manager field alone.
- `test/terminal_pane_test.dart` and `test/editor_run_test.dart`: the editor's
  local path still runs through the sandbox without regressing attached runs.
- `lib/main.dart` terminal-delegate tests in the Java repo: drive the **real**
  delegate (not `runToolchainCommand`) so the tokenizer boundary, quoted
  operands, cwd, pass-through and compound refusal are covered. `runToolchainCommand`
  alone does not exercise them.
- Analyzer-clean in both repositories; the focused suites above stay green.

## 13. OHOS soft-keyboard focus and the terminal Return key

The HarmonyOS IME detaches when Flutter's focus tree hands an editable's
connection to another widget. Two bugs follow from that, and both are fixed by
ordering and by an action choice that must not be "simplified" later.

### 13.1 Platform predicate

Use `TerminalInputBehavior.isOhosPlatform`
(`!kIsWeb && defaultTargetPlatform == TargetPlatform.ohos`). Do **not** use
`Platform.isOHOS` (does not exist; the fork spells it `Platform.isOhos`) and do
not hand-roll the check per file. `defaultTargetPlatform` is what
`vendor/re_editor` keys its own OHOS handling off (`kIsOhosMobileLike`) and it
stays correct under widget tests.

### 13.2 `TextInputAction.unspecified` is required, and `_onKey` must not guess

The terminal prompt uses `TerminalInputBehavior.action`
(`TextInputAction.unspecified`) with `onSubmitted: (_) => _submit()`. The OHOS
engine turns this into a **platform message**, not a key event:

```
ListenableEditingState.handleFunctionKey  (EnterKeyType.UNSPECIFIED)
  -> TextInputChannel.unspecifiedAction
  -> TextInputClient.performAction("TextInputAction.unspecified")
  -> EditableText.performAction -> _finalizeEditing(shouldUnfocus: false)
  -> onSubmitted                       (keyboard stays up)
```

Consequences to keep:

- The soft keyboard's Return **never** passes through `Focus.onKeyEvent`, so
  `_onKey` cannot intercept it. Do not add a soft-keyboard branch there
  (`physicalKey` checks are meaningless on this path); `_onKey` handles physical
  keys only.
- Do not "fix" Enter by switching to `send`/`done`/`go` (they set
  `shouldUnfocus: true` and hide the keyboard) or `none` (it maps to
  `EnterKeyType.NONE`, which the engine's switch has no branch for, so Return is
  dropped silently).
- A dead Return key with a live-looking field usually means the IME connection
  was detached, not that the action is wrong. Fix the focus race first.

### 13.3 The editor-tap race

`re_editor` opens its IME connection synchronously from a `FocusNode` listener
(`_code_input.dart` `_onFocusChanged` -> `_openOrCloseInputConnectionIfNeeded` ->
`_openInputConnection`, which calls `TextInput.attach(...)` + `connection.show()`).
If the terminal's FocusNode loses focus on the same tap, Flutter closes the
terminal's connection *after* that `show`, and OHOS dismisses the keyboard it
just raised.

Required ordering:

- `EditorPage._handlePointerDown` releases the terminal first when the terminal
  is visible and the platform is OHOS:
  `if (TerminalInputBehavior.isOhosPlatform && _terminalVisible)` →
  `_terminalKey.currentState?.unfocusInput()`, **before** pointer bookkeeping.

#### Do NOT set `resizeToAvoidBottomInset: false` on the editor `Scaffold`

This was tried and **reverted**. Setting it to `false` makes the `Scaffold`
ignore `MediaQuery.viewInsets.bottom`, so on OHOS the soft keyboard stops
pushing the layout up and floats over the content instead. `editor_page.dart`
has no other inset handling, so the layout loses keyboard avoidance entirely.

The original justification — that a keyboard-driven resize rebuilds the body via
`LayoutBuilder` and can detach the freshly attached IME — was inference and was
never confirmed on a device. It does not justify the confirmed regression it
causes, and it was **masking a real bug**: with resize enabled, a keyboard-driven
shrink flips `compactPanel` and the terminal's input is unmounted. See §13.6.

If a body resize is ever shown on hardware to detach the IME, compensate
explicitly instead of disabling the flag:

```dart
Padding(
  padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
  child: body,
)
```

Do not re-add `resizeToAvoidBottomInset: false` without that compensation and
without device evidence.

### 13.4 Re-opening a terminal the editor stole focus from

`TerminalPaneState._focusInput` uses `TerminalInputBehavior.restoreKeyboard`,
not `focusAndShowKeyboard`. After the editor has taken focus once, the prompt's
Flutter `focusNode` can still report `hasFocus` while the platform IME is
detached; `focusAndShowKeyboard` returns early on `hasFocus` and would leave the
keyboard down with a Return key that does nothing. `restoreKeyboard` issues
`TextInput.show` in that state.

### 13.5 Required verification for this area

- `test/terminal_input_behavior_test.dart`: `action` stays `unspecified`;
  `isOhosPlatform` is true only for `TargetPlatform.ohos`; `restoreKeyboard`
  focuses an unfocused node, issues `TextInput.show` for an already-focused
  node, and is inert when the node cannot request focus.
- `test/terminal_pane_test.dart` and `test/editor_run_test.dart` stay green.
- Device verification of the actual IME behaviour still requires an OHOS device;
  an emulator/signing gap is not evidence that the fix works or fails.

### 13.6 The terminal body must keep one element path across layout modes

This is the real cause of "the keyboard pops then immediately closes" on OHOS,
and it is a **layout** bug, not an IME bug.

Mechanism:

1. With `resizeToAvoidBottomInset` at its default `true`, opening the keyboard
   shrinks the editor body height.
2. `EditorPage` derives `compactPanel` from that height
   (`editor_page.dart`): `maxPanelHeight = min(bodyHeight * 0.7, bodyHeight -
   140)`, and `compactPanel = maxPanelHeight < 120`. This is equivalent to
   `bodyHeight < 260`.
3. `compactPanel` becomes `TerminalPane.compact`.
4. The prompt's `TextField` is the only holder of `_session.focusNode`. If the
   compact branch returns a different subtree, that `TextField` element is
   unmounted, the `FocusNode` loses its element, and the platform IME closes.

It only appears at a *middle* drag height because `compact` turns true while the
panel is still visible. Dragging very high also hides the panel via `Offstage
(bodyHeight < 198)`, so nothing observable happens;
dragging low never reaches the threshold at all.

**Required invariant:** `TerminalPane.build` keeps the same two Column slots in
collapsed, compact, and expanded modes — a header and then the body — and the
body is built from one place. When the pane is header-only the body is collapsed
to **zero height** rather than removed:

```dart
Flexible(
  fit: FlexFit.loose,
  child: SizedBox(
    width: double.infinity,
    height: headerOnly ? 0 : null,
    child: _buildBody(context),
  ),
),
```

Do **not** use `Offstage` or `Visibility(maintainState: true)` for this. They do
preserve state, but they hand the child unbounded height, and the transcript's
`ListView` then throws `Vertical viewport was given unbounded height`. Zero is
still a bounded height, which is why the `SizedBox` form is correct.

**Required verification:** `test/terminal_compact_focus_test.dart` mounts the
pane expanded at 600x300, focuses the prompt, rebuilds at 600x90 with
`compact: true` (the same `GlobalKey`), and asserts the `EditableText` is the
*same element* and still focused — then expands again and re-checks. Use
`skipOffstage: false` when finding it, because the zero-height slot is not
onstage. The test must fail before the fix and pass after.

This is a regression guard, not device evidence: the real keyboard behaviour
still has to be re-tested on an OHOS device.

### 13.7 Editor/terminal touch routing and the compact guard

Two rules govern how a touch picks a pane, and one guard keeps the keyboard up
while the prompt is focused.

**Touch the editor while the terminal is expanded → collapse the terminal.**
`EditorPage._handlePointerDown` sets `_terminalCollapsed = true` and deliberately
leaves `_terminalHeight` alone, so re-expanding restores the user's dragged
height. It is a `Listener(onPointerDown)` side effect on the existing handler,
not a `GestureDetector`, so it cannot win the gesture arena and cannot disturb
the editor's own taps, selection, scrolling, or IME. It is skipped while
`_draggingTerminal` is true, so resizing by dragging the handle never collapses
the panel.

**Touch the terminal (header or body) → expand it and focus the prompt.**
`TerminalPane` wraps its root `Column` in `Listener(onPointerDown:)` and calls
`widget.onActivated`. `EditorPage` expands first (clearing `_terminalDragHeight`
so the preserved height applies) and then focuses the prompt in a
`addPostFrameCallback`, because the prompt row does not exist until the expanded
layout has been built.

**The compact guard: skip compact while the prompt holds focus.** `compactPanel`
is `compactByHeight && !_terminalInputHasFocus`. `TerminalPane` reports focus
changes through `onInputFocusChanged`, backed by a listener on the session's
`focusNode` (attached and detached as the node changes).

Why this form rather than recomputing the threshold from a keyboard-free
height: the guard states the invariant directly — *a focused input must never be
laid out at zero height* — so it holds for any inset, any viewport, and any
future change to the arithmetic. The alternative only works while its inset
accounting stays in sync with the `Scaffold`'s, which is exactly the coupling
that produced this bug. `test/editor_terminal_touch_test.dart` removes the guard
and watches the test fail, which shows it is load-bearing rather than cosmetic.

Two consequences of the guard are required for it to be safe:

- The lower bound of the panel-height clamp must not exceed the upper bound.
  With the keyboard up, `maxPanelHeight` can fall below
  `TerminalPanelMetrics.minExpandedHeight`; that is precisely the state the guard
  keeps non-compact, so `effectivePreferred.clamp(min, maxPanelHeight)` would
  receive an inverted range and throw `ArgumentError`. Use
  `min = min(maxPanelHeight, minExpandedHeight)`.
- The panel must not be height-animated while the prompt is focused, and the
  body-level `Offstage` must not fire while it is focused. Both would either
  overshoot the available height (overflowing the body `Column`) or detach the
  caret's element. The editor gives up height instead.

**Required verification:** `test/editor_terminal_touch_test.dart` covers all four
behaviours — editor touch collapses and preserves the height preference, terminal
touch expands and focuses, a keyboard-driven shrink keeps the focused prompt
mounted/focused/non-zero-height, and the editor still takes focus. The keyboard
case mounts at `900x560` and raises `viewInsets.bottom` to 280, which is a
viewport small enough that the inset genuinely crosses the compact threshold;
larger viewports never flip it, so a test there would pass vacuously.

### 13.8 Terminal header height and tab breathing room

The session tab pills previously filled the header edge to edge: the pill was
34 px inside a 36 px header, leaving 1 px above and below. Add the header's own
1 px border and the tabs read as cramped.

`TerminalPanelMetrics` owns the geometry, and both the pane and `EditorPage`
read it, so the numbers cannot drift:

| Constant | Value | Meaning |
| --- | --- | --- |
| `collapsedHeight` | 40 | Header row height (was 36) |
| `tabBarVerticalPadding` | 4 | Padding above and below the pill row |
| `tabHeight` | 30 | Session tab pill height (was a literal 34) |
| `dragHandleHeight` | 22 | Unchanged |
| `collapsedTotalHeight` | 62 | Derived: drag handle + header (was 58) |

Measured result: the pill occupies 30 px inside the 40 px header, giving ~5 px
above and below. The collapsed/compact header renders from the same
`collapsedHeight`, so the collapsed title row matches without change.

**Do not reintroduce the pill height as a literal.** The tab row sums its own
vertical padding, so `2 * tabBarVerticalPadding + tabHeight` must stay within
`collapsedHeight`; keeping the number in `TerminalPanelMetrics` is what makes
that checkable in one place.

`collapsedHeight` feeds `collapsedTotalHeight`, which in turn shifts the compact
and offstage thresholds in `EditorPage` (`bodyHeight < 260`-family arithmetic).
That is intentional and the existing tests assert against the constants, not
against literals, so they absorb the change. Re-run the terminal suites after
any edit here; do not hand-tune the thresholds to match an old number.

**Required verification:** the terminal suites
(`editor_terminal_touch_test.dart`, `terminal_compact_focus_test.dart`,
`terminal_pane_test.dart`, `editor_run_test.dart`) plus the analyse pass.

### 13.9 Tab label, pill width, and where a tab tap leaves the caret

Three fixes, all in `TerminalPane`.

**Labels are the session id, not `Terminal <id>`.** The full string measured
~148 px for one pill, so two tabs already forced the bar into scrolling. The
label is now `1`/`2`/… locally and `R1` for a remote session (the online tab
needs to stay distinguishable). The pill is additionally capped:

| Constant | Value | Meaning |
| --- | --- | --- |
| `maxTabWidth` | 96 | Hard cap on a pill, via `ConstrainedBox` |
| `tabHorizontalPadding` | 8 | Padding around the label |
| `tabHeight` | 30 | Unchanged from §13.8 |

The label `Text` sets `maxLines: 1`, `softWrap: false`, and
`overflow: TextOverflow.ellipsis`, and sits inside a `Flexible` so a long label
clips instead of pushing the header's action buttons off screen. The bar remains
a horizontal `SingleChildScrollView`.

Measured: a single pill went from ~148 px to ~51 px.

**A header touch must not collapse the terminal or move focus to the editor.**
The expanded header is wrapped in `GestureDetector(behavior:
HitTestBehavior.opaque, onTap: () {})`. The blank area beside the tabs is part of
the terminal and must absorb the touch. `onResizeDelta`-driven collapse is
skipped, and the header never calls `onCollapseChanged`.

**A tab tap must leave the caret in the prompt, not on the pill.**
`_selectSession` moves focus back to the prompt, but only when the prompt
already had it (`promptHadFocus`), and it does so **inside** the existing
post-frame callback, after the scroll offset is restored. Both details matter:

- The condition preserves keyboard navigation. A blanket `requestInputFocus()`
  steals focus from a user tabbing the pills with the keyboard, breaking
  Enter-to-select.
- The ordering preserves per-session scroll restoration. Focusing the prompt
  scrolls the transcript to the bottom, which would overwrite the offset just
  restored by the same callback.

Do **not** wrap the whole header in `Focus(canRequestFocus: false,
descendantsAreFocusable: false)` to stop focus escaping. It was tried and it
disables the tabs' own keyboard activation, so Enter no longer selects a tab
(`terminal_pane_test.dart` "session tabs support keyboard selection and
accessible close"). Guard individual buttons instead.

The per-tab close button uses a dedicated `_tabCloseFocusNode`
(`skipTraversal: true`, `canRequestFocus: false`) so closing a tab cannot leave
focus on the removed button.

**Closing the only tab replaces it.** `_closeSession` previously returned early
when `_sessions.length == 1`, so a single tab had no close button at all
(`closable = !online && sessions.length > 1`). A lone local session is now
closable: it is replaced in place by a fresh session with the same id, so the
pane never ends up empty and the old transcript and caret are cleared. A remote
session is still not closable this way.

**Required verification:** `test/terminal_tab_bar_test.dart` (11 tests) pins the
label, the width cap on a narrow pane, the ellipsis configuration, that a header
touch takes no focus and reports activation without collapsing, that a single
tab has a close button, that closing it yields a cleared session, and that
closing one of several removes just that one. `editor_terminal_touch_test.dart`
adds the page-level cases: a tab-bar touch does not collapse the terminal, a
header-button tap keeps terminal focus, and switching tabs keeps the caret in
the prompt.

Two of these assertions were verified to fail without their fix, so they are
regression guards rather than documentation: the short label, and the
tab-switch focus hand-off.
