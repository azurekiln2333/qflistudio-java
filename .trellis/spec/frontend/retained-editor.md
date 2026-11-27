# Retained editor sessions

## 1. Scope / Trigger

Apply when changing editor entry points, temporarily hiding an editor, handling
platform Back, or changing editor/terminal disposal. This is an in-memory session
feature shared by products using core `QfliApp`; it does not create an OS window
or promise recovery after process termination.

Core owns `lib/editor/retained_editor_host.dart`, `lib/editor/editor_page.dart`,
and the `lib/app.dart` integration. Core Home project opens and code-snippet
imports use the shared opening helper. Java must not implement a second editor
cache or terminal backend. Keep the original Home/content route stack alive.

## 2. Signatures

Paths below are relative to core `lib/`.

```dart
// editor/retained_editor_host.dart
Future<void> openEditorPage(
  BuildContext context, {
  required Project project,
  required AuthStore auth,
  required ProjectStore store,
  required SettingsStore settings,
  String? initialOpenPath,
});

class RetainedEditorController extends ChangeNotifier {
  NavigatorObserver get navigatorObserver;
  bool get isVisible;
  Project? get activeProject;
  List<Project> get projects;
  void open({
    required Project project,
    required AuthStore auth,
    required ProjectStore store,
    required SettingsStore settings,
    String? initialOpenPath,
  });
  void resume(Project project);
  void minimize();
}

const RetainedEditorHost({
  super.key,
  required RetainedEditorController controller,
  required Widget child,
});

RetainedEditorController? RetainedEditorScope.maybeOf(BuildContext context);

// editor/editor_page.dart: optional additions to existing required arguments
const EditorPage({
  super.key,
  required Project project,
  required AuthStore auth,
  required ProjectStore store,
  required SettingsStore settings,
  String? initialOpenPath,
  int openRequest = 0,
  VoidCallback? onMinimize,
  VoidCallback? onClose,
  ValueListenable<bool>? retainedVisibility,
});
```

## 3. Contracts

- `QfliApp` owns and disposes one controller. Register its `navigatorObserver`
  on the MaterialApp root Navigator, and install `RetainedEditorHost` through
  `MaterialApp.builder`. The root Navigator and per-project editor Navigators
  are siblings, not ancestor/descendant Navigators.
- Session identity is the normalized absolute project path, lowercased on
  Windows. Opening the same project resumes the same mounted `EditorPage`;
  opening another project retains both instances. `projects` is an unmodifiable
  snapshot. `resume` ignores projects without a live session.
- A hosted `openEditorPage` future finishes after requesting activation; it
  does not wait for file I/O or for the editor to close. Code-snippet imports
  must therefore leave their busy state after opening. Without a scope, the
  helper pushes a normal `MaterialPageRoute<void>` and completes when it pops.
- `initialOpenPath` may be project-relative or absolute. Each non-null hosted
  request increments `openRequest`, including repeated requests for the same
  path. `EditorPage.didUpdateWidget` queues such requests after initial session
  restoration. Existing `EditorController.openPath` selects an already-open
  file without replacing its dirty text with disk contents.
- Minimize changes visibility only. Keep the editor State, tab and code
  controllers, selection, scroll position, terminal sessions, drafts, output,
  and running processes alive. Existing auto-save/cloud behavior continues;
  minimizing must not force an extra save or cancel execution.
- Hidden root/editor branches use `Offstage`, `TickerMode(enabled: false)` and
  `ExcludeFocus(excluding: true)`. Unfocus before switching visibility. Offstage
  alone does not prevent a hidden terminal from requesting keyboard focus.
- Notify `retainedVisibility` before unfocusing: mobile re_editor collapses a
  selection on focus loss. EditorPage snapshots selections and scroll offsets,
  then restores them after the visible layout without requesting focus. Discard
  stale restoration callbacks using a visibility generation.
- Every editor Navigator has its own `ScaffoldMessenger`. Its dialogs and menus
  resolve that Navigator as their root, and its snackbars do not leak to Home
  or another project. Contain its `NavigationNotification`s so hidden editor
  stacks cannot overwrite the root app's platform Back state.
- A dialog result completes when its route is popped, before the reverse
  animation removes its widgets. Controllers used by dialog inputs belong to
  the dialog's `State` and are disposed in `State.dispose`, not immediately
  after `await showDialog`. This applies to nested custom-extension dialogs as
  well. Check `mounted` before using parent State after asynchronous work.
- Register a `PopEntry` on the actual top root `ModalRoute`: the host itself
  has no enclosing route. While an editor is visible, Back first calls the
  active editor Navigator's `maybePop` for a dialog, child page, drawer or local
  history. Only an unhandled Back at its root minimizes the editor. The hidden
  Home/content stack must not pop during that operation.
- The restore control appears above the root stack when sessions are hidden.
  It resumes the last active session; a selector offers retained projects.
  Its host context has no Navigator ancestor: show the selector using the
  observed root Navigator's Overlay context. Convert anchor coordinates through
  global space because the anchor and Overlay are siblings. Hide the restore
  control while its modal selector is open so it cannot cover menu items or
  intercept the barrier.
- Reserve Home's primary-action tier below the restore control: narrow windows
  (<900dp) include the themed NavigationBar height, then the standard FAB margin,
  extended FAB height and a visible gap. SafeArea supplies system insets. Let the
  restore button shrink next to the selector so long names and larger text fit.
- Root PopupRoutes (dialogs, sheets and menus) must cover the restore control.
  Keep it hidden until their `completed` futures resolve after exit and overlay
  removal, including nested popups. Defer observer-triggered rebuilds until after
  the frame and ignore callbacks after disposal. Ordinary root pages still offer
  restoration.
- The host uses `Overlay.wrap` so the restore control's tooltip has an Overlay
  ancestor. This does not give it a Navigator; keep the explicit root Overlay
  context for the project selector.
- Keep the keyed `RetainedEditorRestoreControl` mounted even with no session,
  during editor activation, and while popups hide it. It owns in-memory drag
  coordinates and expanded/collapsed mode. A circle tap expands the bar; the bar
  resumes the editor and offers session selection and explicit collapse.
- Clamp the actual child bounds after safe-area/keyboard/resize changes. Begin
  each drag from the painted position so an overshoot does not accumulate an
  invisible offset. Do not seed the initial position from a hidden zero-size
  placeholder. Preserve default Home FAB clearance and input/focus isolation.
- The host owns per-session motion controllers (180ms enter/resume, 140ms
  exit). Fade fully between 0 and 1 with a short vertical slide; keep Home
  painted behind transitions. Offstage follows completed exit, while focus,
  hit testing, semantics and child tickers follow logical visibility immediately.
  Motion controllers stay above those child TickerModes. Rapid activation
  reverses the same motion; keyed, cached Navigators keep live identity. Honor
  `MediaQuery.disableAnimations` by moving directly to the endpoint.
- Explicit `关闭编辑器` asks before discarding dirty files, then removes only
  that session. Cancel leaves all state and running work intact. Session removal
  or app teardown disposes the editor and its terminal resources. Standalone
  `EditorPage` callers omit the optional callbacks and retain ordinary route
  navigation, without hosted minimize/close controls.

## 4. Validation & Error Matrix

| Condition | Result |
| --- | --- |
| Open an already retained project without a path | Resume its existing instance; no disk reload or duplicate editor. |
| Import a new file into a retained project | Select/open the requested file after restoration; preserve other dirty tabs. |
| Import over a file with a dirty open buffer | Existing open buffer remains intact and is selected; do not silently replace its text. |
| Requested file cannot be opened | Existing editor file validation reports the error through that session's snackbar. |
| Minimize during terminal execution | Process and output subscriptions continue; hidden input cannot acquire focus. |
| Back while editor dialog/child route is open | Pop that route first; keep the editor visible and mounted. |
| Back at editor root while Home has a pushed tool page | Hide editor and reveal that same tool page with its form state intact. |
| Close with dirty files, then Cancel | Keep the session and all resources; do not cancel its program. |
| Confirm dirty-file discard or close a clean session | Dispose only that editor; retain other projects and offer restoration. |
| Cancel the project selector | Keep the Home stack and sessions intact; restore the control. |
| No `RetainedEditorScope` | Fall back to an ordinary editor route and its original lifetime. |
| App process ends | Unsaved in-memory buffers and terminal sessions are not durable; history is not a substitute for a live session. |

## 5. Good / Base / Bad Cases

- Good: edit Alpha without saving, run a program, minimize, format JSON on the
  tools page, then restore Alpha. Controller identities, text, dirty flag,
  selection, scroll, terminal draft and running program remain unchanged.
- Good: retain Alpha and Beta, select Alpha from the restore menu, cancel a
  close confirmation, then confirm it. Alpha alone is disposed; Beta resumes
  with its previous dirty text.
- Base: a standalone product page calls `openEditorPage` outside `QfliApp`.
  It still receives a normal route; Back disposes it as before.
- Bad: pop the editor and reopen from `history.json`, push a replacement Home,
  recreate an editor on every activation, or call `Navigator.of(hostContext)`
  from the restore selector. These lose live state or fail route lookup.

## 6. Tests Required

Accumulate every drag delta received before a frame; layout must not overwrite
earlier movement events with the last delta. Preserve position and collapsed
mode while root modals or the active editor temporarily hide the control.

Use core `test/retained_editor_test.dart` with the real `QfliApp` wiring.

- Assert identical editor State, `EditorController`, file controllers, tab
  ordering, selection and scroll before/after Home, tools, tutorial and example
  navigation. Disable auto-save for unsaved-buffer assertions.
- Keep a controlled runner alive: assert output arrives while minimized,
  `cancelCount == 0` during minimize/switch, and cancellation occurs only on
  explicit close or teardown.
- Retain terminal input/controller identities, multiple terminal sessions and
  output. Request focus while hidden and assert both editor and terminal input
  remain unfocused.
- Repeated code imports must finish their busy state, reuse the same project
  editor, open new files and preserve an already-open dirty imported buffer.
- Exercise the actual multi-project restore selector, including selection and
  cancellation, rather than only calling the controller directly. Assert no
  missing-Navigator or sibling-render-box exception.
- On 390dp and 320dp screens, include safe insets, 2x text, long project names
  and multiple sessions. Measure the whole restore Material against the real Home
  create-project FAB, tap creation and cancel its dialog, then restore the same
  dirty editor. Also open/cancel the selector at narrow width. Neither control
  may overlap the other, and root modal actions must remain directly tappable.
- Assert dialogs and settings consume Back before the editor minimizes; a
  root tool route and its edited form survive editor activation and Back.
- Cancel New File through the real Explorer twice and pump its complete exit:
  the same editor/controller and dirty buffer must remain visible, with no new
  disk files. `test/new_file_dialog_test.dart` also covers creation and nested
  extension dialogs. Preserve the first Flutter exception during reproduction:
  an early disposed-controller error can cause later element cleanup assertions.
- Assert Home and each editor resolve different ScaffoldMessenger instances;
  a session snackbar must not appear in another visible session or Home.
- Confirm dirty close can be cancelled, confirmed close disposes only one
  session, and standalone fallback still pops normally.
- Drain both fake frames and real I/O with bounded pumps plus `runAsync` before
  deleting temporary files. A live progress indicator prevents unbounded
  `pumpAndSettle`; teardown must first unmount widgets and finish runner streams.
  Run core/Java analyze and relevant full suites on GitHub-hosted runners only;
  widget passes do not establish device build or installation success. Do not
  run local builds, analysis, tests or device/emulator probes.
- `test/retained_editor_animation_test.dart` covers intermediate motion,
  transparent exit endpoint, Back exit, Home interaction during exit, live
  Navigator identity, rapid reversal, project paint order and reduced motion.
  Read `TickerMode.valuesOf(context).enabled`; allow the nested Navigator's next
  frame to propagate the inherited mode after platform Back.

## 7. Wrong vs Correct

Wrong: leave by removing the live route, then reconstruct a new editor.

```dart
Navigator.of(context).pop(); // Disposes EditorController and terminal processes.
// Later: push(EditorPage(...)); // History restores only part of the state.
```

Correct: use the shared entry point and visibility callbacks.

```dart
await openEditorPage(
  context,
  project: project,
  auth: auth,
  store: store,
  settings: settings,
  initialOpenPath: importedPath,
);
// Hosted EditorPage receives onMinimize: controller.minimize.
// Its mounted Navigator stays in Offstage/ExcludeFocus while hidden.
```

Wrong: show the restore menu with its sibling host context. Correct: use the
observed root Navigator's Overlay context and globally converted anchor bounds;
wrap each editor Navigator in a separate ScaffoldMessenger.
