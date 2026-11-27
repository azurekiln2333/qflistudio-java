# New-file dialog cancellation regression

Scope: shared core `lib/editor/new_file_dialog.dart` plus the new
`test/new_file_dialog_test.dart`. This directory contains staged copies only;
the Java coordinator owns applying, SDK checks, and committing them in core.

## Cause and fix

`showNewFileDialog` previously created a `TextEditingController` outside the
dialog widget, awaited `showDialog`, and disposed the controller when the result
future completed. A dialog result completes when its route is popped, before
the closing animation and the route's mounted `TextField` finish. This can leave
the still-mounted input observing a disposed controller and cause later teardown
assertions, including misleading dependent-element assertions.

The main dialog now has its own `StatefulWidget`; its State owns the filename
controller and disposes it only when the dialog is actually unmounted. The
nested custom-suffix dialog uses the same ownership pattern, fixing the previous
unreleased controller without disposing it early. There are no timers, delayed
disposal workarounds, or retained-editor host changes.

The public API, suffix ordering/constants, filename trimming and suffix rules,
labels, SettingsStore calls, and mounted guard after asynchronous suffix updates
are preserved. The existing lack of an input onChanged callback is preserved.

## Regression coverage

Five focused widget cases cover cancellation and reopening, creation with and
without an already-present extension, cancelling the nested suffix dialog while
retaining filename/controller/selection, and adding a custom suffix through the
real SettingsStore API. The store is intentionally not loaded, so no disk writes
or unrelated app setup are needed.

The harness uses sibling root/editor Navigators under `MaterialApp.builder`, as
the retained host does, and isolates the editor with `HeroControllerScope.none`
to avoid accidentally sharing MaterialApp's HeroController. It confirms the
editor owns the dialog and both Navigator states remain mounted after cancelling.
Every close pumps through initial,
intermediate and completed exit frames; each frame checks the test binding's
exception and the full captured Flutter errors. The first FlutterErrorDetails is
included in assertion reasons so secondary `_dependents.isEmpty` failures cannot
hide the original exception.

## Suggested verification

1. Copy only the test into core and run it against the old source first. Preserve
   the first causal exception and failure results.
2. Apply the staged source; format both files with the existing Flutter SDK.
3. Run `flutter test test/new_file_dialog_test.dart` in core.
4. Run related retained-editor tests and analyze the touched files (or core).
5. Broaden to the core suite only when the coordinator's final gate requires it.

No SDK commands, core writes, product workspace writes, or Git commits were made
by this worker. The focused test has not yet been executed by this worker.
