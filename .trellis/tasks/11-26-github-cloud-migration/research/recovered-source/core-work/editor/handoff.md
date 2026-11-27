# Retained editor handoff

Implementation is staged and ready for coordinator integration/checks. No actual
core files were written, SDK commands run, tasks created, commits/pushes made, or
signing files touched by this worker.

Changed copies (relative to this directory):

- `lib/editor/retained_editor_host.dart` (new): in-memory project sessions, root
  scope, compact restore/project chooser, stable per-project Navigator, platform
  Back delegation, and shared open/resume helper.
- `lib/app.dart`: install the host via MaterialApp.builder and its root observer.
- `lib/pages/home_page.dart`: open/resume through the helper. This staged copy
  predates coordinator shared-repository integration; preserve/reapply that
  integration when copying Home.
- `lib/widgets/code_snippet.dart`: hosted imports finish on open/resume so the
  import button is enabled again while its editor remains retained.
- `lib/editor/editor_page.dart`: optional minimize/close callbacks and file-open
  request revision; explicit close confirms dirty files before removal. Fix the
  escaped dirty-file count in the reused confirmation dialog.
- `test/retained_editor_test.dart` (new): six gesture-driven regression cases.

API contracts:

- `openEditorPage(context, project:, auth:, store:, settings:,
  initialOpenPath:)` finds the inherited controller from Home or any pushed root
  route. Hosted calls complete after requesting open/resume, independent of
  eventual editor disposal. Without a host it pushes an ordinary EditorPage and
  retains the existing Navigator route future semantics.
- `RetainedEditorController.navigatorObserver` must be installed on the root
  Navigator. `RetainedEditorHost(controller:, child:)` belongs in
  MaterialApp.builder. `RetainedEditorScope.maybeOf(context)` exposes the same
  controller to every root route. `open`, `resume`, `minimize`, `projects`,
  `activeProject`, and `isVisible` describe live sessions.
- Sessions are keyed by normalized absolute project path (case folded on
  Windows). Revisit reuses the same EditorPage State, EditorController, OpenFile
  instances and TerminalPane State. Another project creates a separate session.
- The optional EditorPage fields `onMinimize`, `onClose`, and `openRequest`
  preserve all existing constructor calls. A new openRequest/initialOpenPath is
  processed after initial restoration, through existing openPath; already-open
  dirty content is selected without being reloaded from disk.
- Only the explicit More > Close editor action removes the retained subtree,
  following dirty-file confirmation. Back at the nested Navigator root hides;
  dialogs/menus/child routes consume Back first. Hidden subtrees are Offstage,
  have tickers disabled and focus excluded, and are unfocused immediately.
- The editor Navigator is a sibling of Home's root Navigator, so default
  showDialog(useRootNavigator:true), including TerminalPane dialogs, resolves to
  that editor's Navigator. No terminal or other dialog call sites were changed.
  Root Back interception uses a PopEntry on the top root route; editor navigation
  notifications are contained so they do not overwrite root Back capability.
- Each editor Navigator has its own ScaffoldMessenger, isolating editor
  snackbars from hidden Home and other project sessions.
- The restore selector uses showMenu with the observed root Navigator's Overlay
  context. Its builder-sibling context is used only to measure the button;
  sibling coordinates are converted through global space. The multiple-project
  regression presses this selector and checks both retained editor identities.
  The restore control is hidden while its modal menu is open, so the host cannot
  paint over menu items or intercept the root Overlay's modal barrier.

Regression coverage: live streamed run identity/output/cancellation; dirty text,
selection, tabs and scroll; Home/tools/tutorials/examples while hidden; restore
from a pushed tool route; repeated imports/new files/dirty replacement target;
separate projects and close cancellation/disposal; real editor dialog and nested
settings Back; two terminal sessions, draft/controller/focus retention; standalone
fallback. Fixtures alternate pump and runAsync for real IO and bounded cleanup,
following editor_run_test.dart/widget_test.dart. There are no timing thresholds.

Coordinator commands, in actual core after integration:

```text
dart format lib/app.dart lib/pages/home_page.dart lib/editor/editor_page.dart lib/editor/retained_editor_host.dart lib/widgets/code_snippet.dart test/retained_editor_test.dart
flutter analyze
flutter test test/retained_editor_test.dart
flutter test test/editor_run_test.dart test/editor_terminal_touch_test.dart test/content_code_import_test.dart test/widget_test.dart
flutter test
```

Use the configured OHOS SDK. Worker performed source/API/spec review only;
format/analyzer/test results are deliberately pending coordinator execution.
Retention lasts for the current app process; app termination still uses the
existing disk-history behavior. There is no new serialization or restoration
substitute. Each live project retains its resources until explicit close/app
disposal. Coordinator should capture this navigation lifetime contract in specs.
