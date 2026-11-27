# Research: New-file dialog cancellation lifecycle

- Query: Explain the new-file dialog Cancel assertion at Flutter `framework.dart:6268`, determine whether retained editor hosting is responsible, and identify minimal regression coverage.
- Scope: internal source inspection and local Flutter SDK documentation; no implementation, SDK execution, or other product changes.
- Date: 2026-10-15
- Research root: `<historical-java-core-work>/dialog-cancel` (explicitly assigned by the coordinating session; this is an ignored staging directory, not a Trellis task).

## Findings

### Confirmed resource-lifetime defect

`<historical-core-root>/lib/editor/new_file_dialog.dart:63` constructs a `TextEditingController` outside the dialog widget. Line 69 awaits `showDialog<String>`, and line 192 disposes the controller as soon as that Future resolves. The still-mounted dialog TextField uses that controller at lines 94–96.

The local Flutter SDK explicitly distinguishes popped from disposed:

- `<historical-flutter-sdk>/packages/flutter/lib/src/material/dialog.dart:1513`: `showDialog` directly returns `Navigator.push(DialogRoute(...))`.
- `.../widgets/navigator.dart:440`: the route result Future is `popped`.
- `.../widgets/navigator.dart:451`: after `didPop` succeeds the route remains undisposed so it can play its exit animation.
- `.../widgets/navigator.dart:458`: routes resolve `popped` without waiting for that animation.
- `.../widgets/navigator.dart:487`: `didComplete` completes the popped completer.
- `.../widgets/routes.dart:117`: `TransitionRoute.completed` completes only after the transition finishes and Overlay entries are removed; its documentation says this happens after `popped`, which commonly completes before the animation even starts.

Therefore Cancel, Create, barrier dismissal, and platform Back can all return from the function while its TextField is still mounted. Disposing the controller immediately after `await showDialog` gives the controller a shorter lifetime than its consumers. A StatefulWidget that owns both its TextField and controller, with controller disposal in State.dispose, fits the lifetime naturally. A fixed delay would not provide the same guarantee across reduced motion, changed animation timings, or route removal.

`_askCustomExt` in the same source constructs its own TextEditingController at line 199 and never disposes it. The same dialog-owned State pattern can address this leak within the existing dialog scope.

### First plausible exception versus the reported assertion

The reported `framework.dart:6268` is `InheritedElement.debugDeactivated` asserting `_dependents.isEmpty` (`.../widgets/framework.dart:6252–6269`). It reports an inconsistent inherited-dependency cleanup state. The single assertion text does not identify the original widget or prove retained-editor hosting caused it.

There is a concrete earlier failure path when the closing TextField rebuilds after its controller was disposed:

1. TextField.build creates a new `Listenable.merge([focusNode, controller])` for an AnimatedBuilder (`.../material/text_field.dart:1786–1787`).
2. AnimatedWidget.didUpdateWidget detects that new merged Listenable, removes its old listener and calls addListener on the new merged Listenable (`.../widgets/transitions.dart:115–119`).
3. ChangeNotifier.addListener asserts the notifier is not disposed (`.../foundation/change_notifier.dart:271`).

A focus change or inherited-layout change during the reverse transition can schedule that rebuild. This is source-supported and explains a likely disposed-controller first error, but this research did not execute a reproducer. It does **not** establish that the user's `_dependents.isEmpty` assertion is necessarily secondary to this first error; the implementing agent should retain the earliest complete Flutter exception from its regression run.

### No cancellation-triggered retained-host teardown found

`<historical-core-root>/lib/editor/file_explorer.dart:334` awaits `showNewFileDialog`; line 340 returns immediately when its result is null. It does not write a file, refresh the tree, open another editor, minimize, or close the session on Cancel. The primary sidebar action is the `新建文件` IconButton at lines 715–718. A folder context-menu action reaches the same `_create` method at lines 517–518.

`<historical-core-root>/lib/editor/retained_editor_host.dart:268–285` gives each editor a cached nested Navigator. Dialogs opened inside an editor resolve this Navigator as their root; the main Home Navigator is a sibling, not an ancestor. Minimize is a separate operation at lines 116–123. Explicit close removes a session at lines 133–141. Neither path is called by new-file cancellation.

Platform Back at lines 144–154 calls the editor Navigator.maybePop and minimizes only if that pop was unhandled. A dialog is therefore expected to pop while the same editor remains mounted. The host's route cache, keyed editor layers, and Offstage/motion code do not mutate sessions merely because a dialog is canceled. Source inspection provides no evidence that this cancellation bug requires changing the retained host; an integration regression should verify that conclusion.

### Existing tests and recommended minimum

- `<historical-core-root>/test/ai_test.dart:163` tests `orderedExts` ordering; it does not mount a new-file dialog.
- No existing dedicated new-file/dialog widget test was found when inspected.
- `.../test/retained_editor_test.dart:363` already tests that an editor dialog and a settings child route consume Back before hiding the editor. It uses the actual QfliApp wiring and is the best place for one sidebar cancellation integration case.
- `.../test/retained_editor_animation_test.dart:17` focuses on editor enter/exit/resume motion, not TextField dialog ownership; adding dialog behavior there would mix responsibilities.

Minimal meaningful coverage for the implementation:

1. A focused `test/new_file_dialog_test.dart` mounts the actual dialog, waits for autofocus, enters a draft, taps Cancel, pumps both the first reverse-animation frame and its remaining frames, and asserts a null result and no framework exceptions. Reopen then successfully create a file name to catch broken reusable caller state. The pre-fix test should expose the early disposal, preferably recording the first disposed-controller error.
2. In that same focused test file, exercise barrier dismissal and platform Back, plus nested custom-extension Cancel/Add, since they share controller lifetime and nested routes.
3. One real-sidebar integration case near `retained_editor_test.dart:363`: open Alpha, record EditorPage State/controller and host visibility, invoke the explorer `新建文件` action, type and Cancel, drain bounded animation frames, then assert the same State/controller remains mounted and visible and no draft file exists. If testing platform Back, the first Back must dismiss the dialog; a later Back at the editor root should still minimize normally.

The retained fixture already supplies a 1100×850 viewport, temporary real project files, a local runner and cleanup. Its `_pumpFrames` helper at line 511 uses bounded frames rather than pumpAndSettle because live I/O/progress can keep scheduling frames. This convention should be retained. The narrow dialog tests can use a small MaterialApp harness and avoid loading the full editor fixture for every dismissal path.

### Read-only review of the staged State-owned implementation

At the coordinator's follow-up request, reviewed `<historical-java-core-work>/dialog-cancel/lib/editor/new_file_dialog.dart` after the implementing agent staged its candidate. No code or tests were changed by this researcher.

- `_NewFileDialogState` owns `_baseController` at line 89 and disposes it only in State.dispose at lines 102–106. `_CustomExtDialogState` similarly owns `_controller` at line 239 and disposes it at lines 242–245. Both consumers therefore share the route widget lifecycle; dialog Future completion no longer releases the controller early.
- No new custom controller listener is installed, so there is no paired listener-removal obligation missing in this candidate. TextField retains ownership of its default FocusNode and removes its listeners through its normal lifecycle. No manual FocusNode ownership or retained-host focus change was introduced.
- Nested custom-extension dialog creation uses the currently mounted dialog State context. The result callback checks `mounted` before calling setState at lines 187–191, including after asynchronous persistence.
- A defensive `if (custom == null || !mounted) return` directly after `_askCustomExt` would avoid issuing the settings mutation if an external route/session removal already disposed the parent. The present code only checks null before settings persistence. This behavior already existed in the original implementation; the normal Cancel/Add flow does not expose an identified failure here. This is optional lifecycle hardening, not evidence that the retained host needs changes.
- No blocking defect was identified in the staged ownership scheme. No regression execution was performed by this researcher, so this review does not substitute for the focused and real-sidebar tests being run by their assigned owners.

## Files Found

| File | Purpose |
| --- | --- |
| `qfli_studio_core/lib/editor/new_file_dialog.dart` | New-file and nested custom-extension dialog implementation and controller ownership. |
| `qfli_studio_core/lib/editor/file_explorer.dart` | Sidebar/context-menu launch and null-result handling. |
| `qfli_studio_core/lib/editor/retained_editor_host.dart` | Persistent editor Navigators, Back delegation, minimize/close and animation ownership. |
| `qfli_studio_core/test/retained_editor_test.dart` | Actual-app retained state and dialog Back integration fixture. |
| `qfli_studio_core/test/retained_editor_animation_test.dart` | Editor host motion and live Navigator identity tests. |
| `qfli_studio_core/test/ai_test.dart` | Existing suffix-ordering unit test only. |
| `flutter_ohos/packages/flutter/lib/src/material/dialog.dart` | showDialog returns Navigator.push result. |
| `flutter_ohos/packages/flutter/lib/src/widgets/navigator.dart` | Route.popped and didComplete semantics. |
| `flutter_ohos/packages/flutter/lib/src/widgets/routes.dart` | TransitionRoute.completed and transition/Overlay lifetime. |
| `flutter_ohos/packages/flutter/lib/src/widgets/framework.dart` | Exact reported inherited-dependency assertion. |
| `flutter_ohos/packages/flutter/lib/src/material/text_field.dart` | Merged controller/focus listeners created during rebuild. |
| `flutter_ohos/packages/flutter/lib/src/widgets/transitions.dart` | AnimatedWidget listener switching on rebuilt Listenable. |

## External References and Related Specs

- Local SDK cached metadata: `<historical-flutter-sdk>/bin/cache/flutter.version.json` reports `frameworkVersion: 3.27.5-ohos-1.0.1` and framework revision `12587c79e88aacf3172a84e536f226457d037594`. The installed source was inspected directly; no SDK command was run to independently refresh that cached version metadata.
- Flutter API/source documentation listed above is the reference for route completion semantics; no external web access was required.
- `<historical-java-root>/.trellis/spec/frontend/retained-editor.md`: per-editor Navigator isolation, dialogs consume Back first, preserve State/controllers, bounded test pumps.
- `<historical-java-root>/.trellis/spec/frontend/index.md`: frontend guideline entry point.
- `<historical-java-root>/.trellis/workflow.md`: loaded for research conventions; the user declined task creation, so this record remains in assigned ignored staging storage.

## Caveats / Not Found

- Read-only research only: no production code or tests were changed, no SDK/build/test processes were run, and no Git operation was performed.
- The full device exception stack was not supplied, so the exact first device exception and its relation to `_dependents.isEmpty` remain for regression reproduction to confirm.
- Sources are concurrently edited by other agents; line numbers refer to the source snapshots read during this research. An implementing agent separately owns the staged new-file dialog and focused test.
- No evidence was found that Cancel itself removes/reparents retained editor sessions. This is narrower than a claim that all retained-host lifecycles are universally correct.
- No changes were made or requested in Python, Dart, or any other product workspace.
