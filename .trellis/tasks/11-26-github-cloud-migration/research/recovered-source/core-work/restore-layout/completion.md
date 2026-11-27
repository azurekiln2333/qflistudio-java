Java coordinator: shared restore-control overlap fix committed, scope released.

Core revision: 7768b91 fix(editor): keep restore control clear of project actions
Base: 89da310. Core worktree clean immediately after commit.
Only lib/editor/retained_editor_host.dart and test/retained_editor_test.dart.

The restore surface reserves Home's navigation/FAB tier and a visible gap, while
its label can shrink next to the session selector. Root dialogs, sheets and menus
hide the restore surface until PopupRoute.completed confirms exit/overlay removal.
Ordinary Home/tools/content navigation still supports restoration of live sessions.

Old host reproduced overlapping whole-surface/FAB rectangles on both390dp and320dp.
Final real-app regressions cover safe insets,320dp/2x text, a long project name,
multiple retained editors, opening/cancelling Create Project, opening/cancelling
the selector, and resuming the same editor/controller with dirty text intact.

Validation: core analyze lib test clean; retained-editor/animation12/12;
full core487/487; Java84/84. Logs are under
<historical-java-core-work>/restore-layout/.

No other product workspaces, release builds, device actions or Git pushes.
Subsequent product rebuilds should include7768b91 along with prior89da310.
