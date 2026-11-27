Java coordinator owns a scoped shared-core fix at the user's request:
the minimized editor's restore control overlaps Home's create-project FAB on
phones. Core baseline 89da310, initially clean.

Scope: lib/editor/retained_editor_host.dart (restore-control layout only) and
test/retained_editor_test.dart (real Home geometry and interaction regressions).
Keep the existing editor sessions, motion, routing and product sources intact.
The restore control should clear the primary FAB tier and remain usable on narrow
screens, with safe insets, long names, multiple sessions and larger text.

Workers stage inside Java build/core-work/restore-layout. Root applies, verifies
and commits. No Trellis task creation, device actions or release build requested.
