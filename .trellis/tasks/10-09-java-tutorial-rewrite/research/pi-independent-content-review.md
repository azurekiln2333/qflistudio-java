# Independent content review — Java tutorial/example rewrite (Pi/DeepSeek CHECK)

Review target: `.trellis/tasks/10-09-java-tutorial-rewrite`
Reviewer role: independent Pi/DeepSeek check worker (static review only)
Date: 2026-10-09
Revision: 4 (retains Rev 1–3; refreshes the related-work note)

Static-review disclaimer (all revisions): I read code, tests and data only. I did
not run `dart`, `flutter test`, `javac`, the app or any build, and I did not render
or inspect screenshots. Every behavioural statement is inferred from source.

---

## Revision 3 — reconciliation of prior findings (retained)

### N3 — RESOLVED

`research/java-content-verification.json` (regenerated `2026-10-09T15:15:31Z`)
matches the current `tool/verify_java_content.dart` shape: `javacVersion`,
`javaVersion`, `releaseTarget "17"`, `topicSource`, all three asset blocks with
`fingerprint` (`59af90be`/`366344ad`/`5bc5372b`, legacy `chapters: 5`), 100/100, no
mismatch statuses. The "generator must have just run" caveat is withdrawn: a full
equality check proves emitted-vs-authored sameness whenever assets are current, and
stale assets fail via `_crossCheck`.

### N1 — RESOLVED

`test/java_content_test.dart` no longer asserts `prerequisites` non-empty
("optional by design"); only objective + pitfalls are asserted, consistent with the
shipped data.

### N2 — RESOLVED as a decision

`prerequisites` remains unauthored and the UI guards with `isNotEmpty`; consistent
with the PRD ("where useful"). No action needed.

### Related work — inline-run / import / rename (updated)

The requirements (Java import class name without extension, safe rename of the
declared class and all self references, Chinese display title with a unique ASCII
`demo_*` directory, and one-click real run without import) are mapped in
`research/pi-import-run-review.md`.

That report's current revision (Rev 5) records that the inline-run UX is now
**implemented and verified statically**: Run appears on **both** the Java example
and tutorial code blocks, with status/output/errors/stop rendered **inline
immediately under the block on the same page** (no dialog, modal/bottom sheet, or
editor navigation), reusing `DemoRunService`/`RunnerService`. The run controller's
U1/U2/U3 lifecycle paths (raw startup throw, rejecting exit future, notify
independent of cleanup), the stale-callback-vs-newer-run case, and the R-a
ambiguous value-binding rename (rejected rather than over-renamed) are all
resolved at source with behavioral regression tests. Import behaviour
(class-name-only UI, source rename, ASCII `demo_*`) is unchanged and reviewed in
that report. Minor non-blocking cleanups are listed there; none is a blocker.

---

## Scope and method

Revision 1 read all 100 topics end to end. Later revisions re-checked the
findings the author claimed fixed, plus newly touched surfaces, without re-reading
all 100 unchanged topic bodies.

Read/re-read across revisions:

- `lib/content/content_repository.dart` (`TutorialLessonContent`, `_parseLesson`),
  `lib/content/local_content_adapter.dart`, `lib/models/tutorial.dart`,
  `lib/pages/local_content_pages.dart` (lesson detail + `_BulletLine`),
  `lib/i18n/studio_localizations.dart`.
- `tool/java_content/java_topics.dart` for topics 035, 038, 073, 084, 095, 100.
- `tool/verify_java_content.dart`.
- Emitted `assets/content/tutorials.json` (all 100 Java rows, objective/pitfalls/
  prerequisites presence, topics 038/095), `assets/content/examples.json`
  (topics 038/073/100), legacy `assets/tutorials/java.json` (095).
- Non-Java rows in `assets/content/tutorials.json` (python-tutorial-001 probe).
- Tests `test/java_content_test.dart`, `test/java_content_render_test.dart`.
- Evidence `research/java-content-verification.json`,
  `research/java-content-final-report.md`, `research/java-topic-outline.md`.

Verification limits: static source review only; no compile/run/render/image
inspection; author verifier numbers quoted as evidence, not reproduced.

## Coverage: all 100 topic IDs reviewed (Rev 1)

All 100 authored topics (`java-tutorial-001..100` / `java-example-001..100`) read
end to end. Bands: 001–015 fundamentals; 016–030 OOP; 031–045 core library;
046–060 errors/IO; 061–075 functional/streams; 076–085 concurrency; 086–100
advanced. Individually confirmed: 100 unique ids, 100 unique titles, exactly one
`Hello, Java!` intro (001), 1:1 `sourceLessonId` pairing, no clone/padding pair.
No topic uses `input.txt`, so `inputFixtures: {}` throughout is correct.

## Disposition summary (Rev 1 → current)

| ID | Rev 1 finding | Final disposition |
|----|---------------|------------------|
| S1 | objective/prerequisites/pitfalls emitted but never parsed/displayed | RESOLVED (all layers) |
| S2a | 084 did not demonstrate the stated mechanism | WITHDRAWN — global lock order is a valid, terminating avoidance demo |
| S2b | 095 title said `switch` but code used `instanceof` | RESOLVED |
| S3 | 038/073/100 asserted unspecified `HashMap` order | RESOLVED (TreeMap / total order) |
| S4 | 035 pitfall "contradicted" its code | RECLASSIFIED → optional clarification |
| N1 | test asserted prerequisites non-empty vs 100 empty | RESOLVED (assertion relaxed) |
| N2 | prerequisites never authored | RESOLVED as a decision; section inert by design |
| N3 | verifier report shape ≠ current tool | RESOLVED (15:15 report matches tool) |

## Resolution evidence

### S1 — RESOLVED (objective/pitfalls/prerequisites reach the UI)

- Parse: `content_repository.dart:152–154`; `_parseLesson` `:434–436`.
- Model: `models/tutorial.dart:125–127`, `:153–159` (safe defaults).
- Adapt: `local_content_adapter.dart:46–48`.
- i18n: `studio_localizations.dart:85–87` + labels `:223–225`, `:340–342`,
  `:461–463`.
- UI: `local_content_pages.dart:455–459` objective, `:461–467` prerequisites
  bullets, `:491–497` pitfalls bullets, `_BulletLine` `:517+`.
- Emitted: all 100 lessons carry non-empty `objective` and `pitfalls`.
- Tests: `java_content_test.dart:65–76` (parsed fields);
  `java_content_render_test.dart:169–176` asserts the objective/pitfall text
  renders on the real detail page.

Backward compatibility: non-Java rows have no objective/prerequisites/pitfalls
keys; safe defaults + `isNotEmpty` guards mean no crash/empty headers.

### S2a — WITHDRAWN

`java_topics.dart:2614–2660`: global lock order is a valid, terminating
demonstration of deadlock *avoidance*; requiring a real hanging deadlock would make
the sample non-terminating/unverifiable. Residual cosmetic nit: `transferBA` is
misnamed (takes A-then-B).

### S2b — RESOLVED

`java_topics.dart:3072–3079`: title/summary/objective/concepts now say
`instanceof` pattern matching; explain notes switch record patterns need a higher
release; code uses `sealed interface Shape permits Circle, Square` + `instanceof`
+ `Shape.class.getPermittedSubclasses().length`. Emitted/legacy/outline match.

### 095 pitfall — RESOLVED

Now "同一个普通（未命名）模块中，sealed 的直接子类必须在同一个包内（不要求同一个
文件）"; emitted identically at `tutorials.json:71814`.

### S3 — RESOLVED

- 038: `new TreeMap<>(count).entrySet()`.
- 100: `groupingBy(Task::owner, TreeMap::new, Collectors.counting())`.
- 073: `.thenComparing(Map.Entry.comparingByKey())`; output
  `[bag=5, pen=5, book=1]`.

### S4 — RECLASSIFIED to optional clarification

Topic 035's pitfall (against `Optional` as field/parameter type) is consistent with
the code returning `Optional` from a lookup method. No defect.

## Not findings (checked and clean)

- R1 counts/identity; R2 packaging (`--release 17`, temp dir, cleanup);
- R5 line breaks (real newlines preserved through display/copy/import; literal `\n`
  in Java strings intact; import test asserts `written == sample.code`);
- R4 migration (`ExampleCodeStore.contentVersion = 2`, purge other-languages-safe,
  idempotent, malformed-storage-safe);
- R6 scope (generator filters `language != 'java'`; single generator; legacy bundle
  regenerated);
- page wiring (`AssetContentRepository`/`LocalContentAdapter`; legacy
  `TutorialService` not wired to these pages);
- tests assert real behaviour, not no-op paths.

## Verdict

**PASS on the content scope reviewed here.** All Rev 1–3 blocking items are
resolved on current source and emitted data; S2a and S4 are withdrawn/reclassified;
N2 is an intentional product decision. The import/run/rename scope (including the
inline-run constraint and the U1/U2/U3/R-a lifecycle items) is reviewed in
`pi-import-run-review.md` and currently passes with only non-blocking cleanups
remaining. This verdict is static and bounded; I did not compile, run, render, or
inspect images, and did not reproduce the author's dynamic results.
