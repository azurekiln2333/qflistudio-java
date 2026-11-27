# Java tutorial/example rewrite — final report

## Summary

All bundled Java tutorial/example content was replaced with 100 distinct,
progressive, real Java lessons, each paired 1:1 with a runnable example. Every
example is compiled and run with a real JDK and its stdout is asserted against
the declared output. A one-time content migration drops pre-migration Java
records on the two pages while preserving unrelated data.

Evidence tiers for the import/run lifecycle work are recorded in
`research/import-run-spinner-verification.md`: the 10 core inline-run lifecycle
tests use controlled runner/session seams, while the Java-app run/render tests
and the `real-run-*` captures use the actual JDK.

## Content source of truth

- `qfli_studio_core/tool/java_content/java_topic.dart` — model.
- `qfli_studio_core/tool/java_content/java_topics.dart` — the 100 authored
  topics (beginner/intermediate/advanced), each with objective, Chinese
  explanation, complete multi-line formatted code, exact output, pitfalls,
  concepts and a practice task.
- Outline: `research/java-topic-outline.md` (generated from the module).

## Pipeline

- Generator `tool/generate_java_content.dart` replaces **only** the Java rows in
  the shared multilingual `assets/content/{tutorials,examples}.json`, preserving
  the other 15 languages' 1500 rows and the document metadata, and regenerates
  the legacy `assets/tutorials/java.json`.
- Verifier `tool/verify_java_content.dart` compiles every sample with
  `javac --release 17 -encoding UTF-8` and runs it with `java`, diffing stdout.

## Runtime compatibility (deliberate)

- Host used for verification: **javac 25 / java 25** (recorded in the report).
- The bundled **mobile runtime is OpenJDK 17.0.20** (`native/openjdk/README.md`).
- Therefore every example is compiled with **`--release 17`**, and the one topic
  that used a Java 21-only feature (record patterns in `switch`) was rewritten to
  Java 17 `instanceof` pattern matching. A JVM version regex matching is not
  treated as proof of the feature floor; the `--release 17` compile is.

## Verification result (exact)

`dart run tool/verify_java_content.dart` (JAVA_HOME = jdk-25):

**100 passed, 0 failed of 100.** Each result is a real compile + run + stdout
diff. Report: `research/java-content-verification.json`, which also records:
host javac/java, `releaseTarget: 17`, the topic-source hash, and both asset
identities (bytes, total entries, java entries).

## Assets after generation

- `assets/content/tutorials.json`: 1600 entries, **100 java**, 100 distinct
  titles, code 7-64 lines.
- `assets/content/examples.json`: 1600 entries, **100 java**, 100/100 paired to
  a tutorial id.
- Other languages: 15 x 100 rows preserved (generator drops only `language ==
  java`).

## Migration

`ExampleCodeStore` persists user example overlays in
`<storage>/examples.json`. The doc now carries `contentVersion = 2`; on load,
when the persisted version is older, **all** Java content records are removed
(not just known ids) while other languages are kept, then the doc is rewritten
with the current version. A second load is a no-op; a Java example saved after
migration persists.

Covered by `test/java_content_test.dart` (16 tests):
- exactly 100 tutorials + 100 examples; unique ids/titles; 1:1 pairing;
- complete lesson/example fields; no placeholder markers;
- genuine multi-line structure (class line + main line + indented body);
- exactly one Hello World; distinct code bodies; three levels present;
- migration removes all pre-version Java records, preserves other languages,
  is idempotent, and keeps post-migration Java entries;
- real line breaks through the adapter and through `CodeImportService`.

## Rendering

`test/java_content_render_test.dart` renders the **actual** Java example page and
tutorial page plus their detail routes at phone width (390x844) with real new
assets and fonts, and writes PNGs to `research/screenshots/`:
`example-{beginner,intermediate,advanced}-{list,detail}.png` and
`tutorial-beginner-{list,detail}.png`. Result: **4 passed / 0 failed**.

## Test results (exact)

- `test/java_content_test.dart`: 16 passed.
- `test/java_content_render_test.dart`: 4 passed.
- `test/tutorial_test.dart`: passed (bundled asset contract incl. per-lesson
  tasks).
- `test/content_repository_test.dart`: passed.
- `test/content_code_import_test.dart`: 36 passed when run alone.
- Combined run: 73 passed, 1 flake (`content_code_import_test` `tearDownAll`
  Windows temp-dir sharing violation, errno 32) — a known cleanup flake, not a
  content regression; it passes in isolation.

## Hang diagnosis (render harness)

Earlier render runs hung for 26 minutes despite `--timeout`. Root cause: the
harness awaited **real `dart:io` asset reads inside the fake-async `testWidgets`
body**, a future that never completes there and that Flutter's timeout cannot
interrupt. Fixed by preloading content in `setUpAll` (real async) and using
`tester.runAsync` for widget-side waits. `toImage`/`toByteData` was isolated and
works. Render suite now finishes in ~2s.

## Independent review disposition (`research/pi-independent-content-review.md`)

- **S1 (blocking, AC3): objective/prerequisites/pitfalls were authored+emitted
  but parsed away and never shown — FIXED.** Added the three fields to
  `TutorialLessonContent` + `_parseLesson` (content_repository.dart), to
  `TutorialLesson` (models/tutorial.dart), through `LocalContentAdapter`, added
  i18n labels (`objective`/`prerequisites`/`pitfalls` in all three locales), and
  rendered them on the lesson detail page (`local_content_pages.dart`) as a
  "学习目标" line, a "前置知识" bullet list, and a "易错点" bullet list. Empty
  sections are hidden, so other languages are unaffected. Covered by
  `java_content_test.dart` (model fields present) and
  `java_content_render_test.dart` (real detail page shows the objective and
  pitfalls text).
- **S2 topic 095 — FIXED.** The title/summary/objective/explanation no longer
  claim switch pattern matching. It now teaches `sealed` + `instanceof` pattern
  matching (Java 17) and demonstrates both the cast-free matching and
  `getPermittedSubclasses()`. The pitfall now states the accurate rule: in a
  plain (unnamed) module, `sealed` direct subclasses must be in the same
  **package** (not the same file).
- **S3 unspecified map order (038/073/100) — FIXED.** 038 iterates via
  `TreeMap`; 073 adds a deterministic key tie-breaker; 100 groups into a
  `TreeMap`. Outputs are now ordering-stable. 073's expected output updated to
  `[bag=5, pen=5, book=1]`.
- **084 deadlock topic — CLARIFIED, not changed to an artificial deadlock.** A
  global lock order is a legitimate deadlock-avoidance technique; the topic
  continues to demonstrate it (the pitfall explains the ordering). No unbounded
  deadlock was introduced (per coordinator guidance).
- **S4 topic 035 Optional wording — optional; left as technically-correct** (the
  pitfall advises against `Optional` parameters, which is correct; the example
  `find` returns `Optional`, which is the recommended usage).

## Verifier hardening (prevents stale generated content)

The verifier now:
1. Cross-checks every authored topic against its emitted tutorial lesson,
   example and legacy lesson — code, output, objective, prerequisites, pitfalls
   and `sourceLessonId` — and fails on any mismatch (`status:
   asset_mismatch`).
2. Compiles/runs the code **read from the emitted assets**, not the authored
   string.
3. Records real `javac -version` / `java -version` output, `--release 17`, the
   topic-source fingerprint, and each asset's bytes/fingerprint/counts.

Run order is **generate first, then verify**.

## Final artifact identity

- host javac/java: `javac 25` / `java version "25"` (real `-version` strings).
- release target: **17** (bundled mobile OpenJDK 17.0.20).
- topic source fingerprint: `6a9a1fbf`.
- `assets/content/tutorials.json`: 3560384 bytes, fingerprint `59af90be`, 1600
  entries, 100 java.
- `assets/content/examples.json`: 1692144 bytes, fingerprint `366344ad`, 1600
  entries, 100 java.
- `assets/tutorials/java.json`: 249035 bytes, fingerprint `5bc5372b`, 5
  chapters.
- Verifier: **100 passed / 0 failed**.

## Final test results (exact)

- `test/java_content_test.dart`: 16 passed; `test/java_content_render_test.dart`:
  4 passed (combined **20/20**).
- `test/tutorial_test.dart`, `test/content_repository_test.dart`,
  `test/content_code_import_test.dart`, `test/studio_profile_test.dart`: **55/55**
  combined.
- `dart analyze lib`: **No issues found!**

