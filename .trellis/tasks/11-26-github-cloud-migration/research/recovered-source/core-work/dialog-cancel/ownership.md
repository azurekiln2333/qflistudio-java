Java coordinator owns this scoped shared-core bug fix:

- Symptom: cancelling the file explorer's New File dialog reports Flutter
  framework.dart:6268 `_dependents.isEmpty`.
- Required behavior: cancel, dismiss and create must finish without exceptions;
  the editor remains mounted and no file is created on cancellation.
- Expected code scope: lib/editor/new_file_dialog.dart and one new focused
  test/new_file_dialog_test.dart. Existing retained-editor integration tests may
  gain a regression case if needed to establish nested-Navigator behavior.
- Preserve retained editor/animations, offline gates, code-import and settings
  identity fixes. No other product workspace changes. No new Trellis task.
- Initial hypothesis: showDialog's pop future finishes before its exit animation,
  while the caller disposes its TextEditingController immediately. Verify the
  first failure before applying a State-owned controller lifecycle fix.
- Root applies staged changes and runs SDK checks; workers stage/read only.
