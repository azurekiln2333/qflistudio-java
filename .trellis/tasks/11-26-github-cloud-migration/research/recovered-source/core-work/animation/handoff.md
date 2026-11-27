# Retained editor motion

Ready for coordinator formatting/analyze/tests. Based on the current actual
core source, preserving its navigation and selection fixes. Only these new
staged artifacts were written:

- `lib/editor/retained_editor_host.dart`: 180ms enter/resume and 140ms reverse
  slide (3.5% height) with subtle 0.94-to-1 fade. Each session keeps one motion
  controller and an identical cached Navigator child. Rapid toggles reverse at
  the current value. The active keyed editor paints above an outgoing project.
  Sessions still mount immediately; no delay or snapshots.
- `test/retained_editor_animation_test.dart`: first entry, Back exit, Home input
  during exit, restore timing, controller/Navigator/state identity, rapid
  reversal, overlapping project switch and reduced-motion cases. Existing
  retained_editor_test.dart was not changed.

Home remains rendered behind motion and becomes Offstage only once the editor
settles. Exiting editors immediately lose input, focus, semantics and child
tickers; their host-owned motion continues. Fully hidden editors become
Offstage after the reverse finishes. Restore controls appear after all exits
finish. Existing immediate selection/focus snapshots, root/nested Back, scoped
messengers, Overlay/menu context and confirmed explicit close are preserved.
MediaQuery.disableAnimations skips motion and settles immediately. Source public
APIs are unchanged. Motion resources are disposed on explicit close/app teardown.

Coordinator commands in actual core after applying these two files:

```text
dart format lib/editor/retained_editor_host.dart test/retained_editor_animation_test.dart
flutter analyze
flutter test test/retained_editor_animation_test.dart test/retained_editor_test.dart
flutter test
```

No SDK commands, actual-core edits, task creation, commits or signing changes
were performed. Root owns runtime validation and the device rebuild.
