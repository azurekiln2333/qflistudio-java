Java coordinator owns the user-requested shared-core features at baseline7768b91:

1. A draggable retained-editor restore control, collapsible to a small circular
   button. Expanded by default; explicit collapse, tap ball to expand, then resume
   or select an editor. Keep position/mode across root pages, modal visibility and
   minimize/resume during this app lifetime. Clamp the whole surface inside usable
   screen bounds on drag/resize/insets. Preserve default FAB clearance, root popup
   hiding, editor motion and live session/controller state.
2. Replace the shared About dialog with a normal secondary page, retaining the
   showQfliAbout entry API so Profile/Settings and products inherit it. Preserve
   active StudioProfile name and offline/online description, current version and
   open-source license access. Scroll and return normally on narrow/large text UI.

Ownership: editor worker edits lib/editor/retained_editor_host.dart and a new
lib/editor/retained_editor_restore_control.dart. Editor test worker owns only
test/retained_editor_test.dart. About worker owns lib/pages/settings_page.dart,
new lib/pages/about_page.dart and test/settings_about_test.dart.

No other product workspace, persistent preference schema, backend, device actions
or release builds. No Trellis task: user already declined. Root owns SDK checks,
final review, specs and commits; workers must not revert parallel changes.
