# Java tutorial finder source review

Verdict: **PASS for source correctness; runtime rerun pending.**

Reviewed target:
`D:/MyNewProjects/qfli_studio_core/test/java_content_render_test.dart`

SHA-256:
`a72379a36ed50de2fa8a18f06a396bf968748f4e3f78cdfde14331c0e1314552`

## Failure and owning behavior

The retained `java-host-publication-v2/runs/20261025T204451150511Z/worker/command-6.log`
ends with **24 passed, 2 failed**. Both failures occur when tapping the duplicate
text `Java 001：第一个 Java 程序`: `render java tutorial page` and
`render tutorial lesson route with inline output (layout fixture)`.

Actual shared UI in `lib/pages/local_content_pages.dart` confirms the cause:

- Lines 358-367 render a chapter heading as `Padding` containing `Text`.
- Lines 369-392 render a lesson as `ListTile`, with its title under
  `_ContentTitle`, and `onTap` pushes `_LessonPage` for that exact lesson.
- `_ContentTitle` lines 693-710 contains `Text(title)` under a `Row`.

The installed Flutter `flutter_test/lib/src/finders.dart` lines 164-168
implements `widgetWithText` as text descendants with matching widget ancestors.
Therefore `find.widgetWithText(ListTile, title)` excludes the chapter heading
while retaining the actual tappable lesson row. It does not depend on whichever
duplicate text happens to appear first.

## Repair review

- The helper at test line 412 uses `find.widgetWithText(ListTile, title)`.
- Both affected tests use the authored first lesson title, assert
  `findsOneWidget`, then tap the exact lesson tile (lines 185-187 and 312-314).
- The inline lesson wait uses the same helper (line 309).
- Neither repaired lesson selection uses arbitrary `.first` or suppresses tap
  hit-test warnings.
- Objective, pitfall and 280-lesson assertions remain at lines 191-198.
- The shared render helper still waits for actual `CodeSnippet` at line 107.
- Real route navigation, run tooltip, completion icon, labelled fixture output,
  dialog exclusion and screenshot capture remain in the inline lesson case.
- Example output placement, import dialog and class-name assertions remain.
- The labelled layout fixture still makes no real-JDK execution claim.

## Scope and verification

No defect found in the narrow finder repair. No product or shared UI edits were
made. This reviewer wrote only this report. Publication protocol files were
left unchanged. No tests, SDK, JDK, WSL, build, device, channel or grant actions
were performed. Grant 676 was already consumed and released as 679; this review
does not reuse it. A fresh authorized runtime window must rerun the failed cases
before recording a test pass.
