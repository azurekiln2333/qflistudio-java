Java coordinator: New File dialog cancellation fix is committed and scope released.

Core revision: 89da310 fix(editor): keep file dialog controllers alive through dismissal
Base: 8b33443. Core worktree clean immediately after this commit.

Only three paths: lib/editor/new_file_dialog.dart, test/new_file_dialog_test.dart,
and test/retained_editor_test.dart. No other product workspace, retained host,
settings/About, offline gates, imports, signing or device changes.

Reproduction: the real Explorer cancellation regression fails on the old source
with the first exception "A TextEditingController was used after being disposed".
showDialog's pop future finishes before the reverse route transition unmounts its
TextField. Both New File and nested custom-extension controllers now belong to
dialog State and survive until State.dispose. Public filename/suffix behavior stays
the same; no artificial disposal delay or animation removal.

Validation at 89da310: dart analyze lib test clean; focused dialog/editor/animation
15/15; full shared core 485/485 and Java 84/84 pass. Real Explorer test cancels
twice and verifies mounted editor/controller identity, dirty text and no new files.
Logs are in <historical-java-core-work>/dialog-cancel/.

No rebuild/install in this bug-fix turn. Existing installed packages predate this
commit; include 89da310 in subsequent product rebuilds.
