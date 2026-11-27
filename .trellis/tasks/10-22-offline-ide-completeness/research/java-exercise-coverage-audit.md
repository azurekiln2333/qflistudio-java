# Java exercise answer coverage audit

Date: 2026-10-23. Active umbrella: `10-22-offline-ide-completeness`.

## Conclusion

The retained Java catalog result covers every **bundled default code block that
the current tutorial/example UI offers to Run, Copy, Import into editor, or Import
into project**: 280 distinct complete programs, represented by 1,120 code-field
occurrences across four mirrors. No additional complete runnable exercise-answer
program or exercise-answer execution/import route was found.

It does **not** execute or semantically validate `JavaTask.answer`. There are 280
logical exercise answers, emitted twice (560 stored answer occurrences), with 271
distinct answer strings. Those fields are contextual statements, expressions,
method/declaration fragments, edit instructions or expected-result explanations.
They are displayed as reference text, not separate executable code blocks. The
catalog result must not be described as proof that all 280 reference answers are
correct or that all exercise modifications were executed.

The smallest concrete defect found is a reference-task wording mismatch in topic
107: the prompt requests right-side zero padding, while its `%05d` hint/answer
perform left-side zero padding. This does not invalidate the existing primary
program execution evidence, but it demonstrates the separate exercise-content
quality gap.

## Method and source state

Read-only inspection of the actual generator, typed models, aggregate/legacy
loaders, tutorial/example UI, shared catalog inventory, host verifier, app audit
and existing OHOS report. Python was used only to decode and compare JSON, count
fields, inspect all answer strings and compute source/payload/file hashes. No
Java programs, tests, builds, generator, device or daemon commands were run.

Core HEAD during inspection:
`0ec321c974c524a57cedcfcc39f09bb8ab7f50e7`. Concurrent C/Python work was preserved.
Only this Java research file was written.

## Exact denominators

| Surface | Complete-program code fields | Exercise reference-answer fields |
| --- | ---: | ---: |
| `assets/content/tutorials.json`, Java lessons | 280 | 280 |
| `assets/content/examples.json`, Java examples | 280 | 0 |
| `assets/tutorials/java.json`, chapter lessons | 280 | 280 |
| `assets/tutorials/java.json`, examples | 280 | 0 |
| Stored occurrences | **1,120** | **560** |
| Logical authored/generated items | **280 programs** | **280 exercises** |

Every Java topic has exactly one exercise in each tutorial mirror. Exercise
objects have only `prompt`, `hint` and `answer`; they have no separate source,
expected-output, input-fixture or executable/importable marker. The aggregate and
legacy exercise object lists currently match exactly for all 280 topics.

Of the 280 answers, 99 are the generator's concept-specific fallback edit
instructions (topics 2..100). Topic 1 has an authored `println` statement; all 180
added topics have authored answers. Repeated fallback concept names account for
some repeated answer text; 271 distinct strings do not mean 271 distinct runnable
programs. No answer equals any complete primary program. Across all 280 answers,
none contains a `main(...)` declaration or a fenced code block. Inspection of the
only type-keyword candidates found two fallback prose references (`enum` and
`record`) and topic 199's contextual `record User(...)` declaration followed by
explanatory prose; none is a standalone program.

## What the application actually exposes

- `tool/java_content/java_topic.dart:7` and `:42` explicitly distinguish the
  complete runnable `JavaTopic.code` from the practice prompt model
  `JavaTask` (`:62`).
- `tool/generate_java_content.dart:90` emits the primary lesson `code`/`output`
  and then the separate `exercises` list (`:116`). `_tasksFor` (`:132`) returns
  authored tasks or an edit instruction, not a generated executable solution.
  `_writeLegacy` (`:180`, `:201`) duplicates these tasks under legacy `tasks`.
- `lib/content/local_content_adapter.dart:68` copies exercises into
  `TutorialTask` without converting answers into `ExampleCode`.
  `lib/services/tutorial_service.dart:172` does the same for legacy tasks.
- `lib/pages/local_content_pages.dart:790` gives example `code` to `CodeSnippet`.
  `:901` constructs a lesson `ExampleCode` whose source is **only** `lesson.code`
  (`:909`), retaining that lesson's output and fixtures.
- In the same lesson page, `:933..940` renders each task as a `ListTile` with a
  `Text` subtitle containing hint and reference answer. There is no answer
  `CodeSnippet`, answer callback, or separate Run/Copy/Import action.
- `lib/widgets/code_snippet.dart:53` defines the action source as the displayed
  example code/current example editor text. Its action row (`:147..179`) offers
  Java Run, Copy, Import into editor and Import into project. `_runDemo` uses
  `widget.example.copyWith(code: _code)`; `_copy` copies `_code`; `_import`
  constructs the same source-bearing `ExampleCode`. None reads `TutorialTask`.

Arbitrary user edits to an editable example are intentionally not a finite bundled
catalog denominator. The existing audit covers the packaged defaults, not every
possible user-written modification.

## What the existing inventory proves and excludes

`lib/content/java_catalog_audit.dart` inventories `_snippet` calls for exactly
these four surfaces (`:166`, `:176`, `:209`, `:229`). `_snippet` (`:264`) reads
`code`, the corresponding expected output, and input fixtures. Execution grouping
uses all three, not source alone. `_verifyParity` (`:348`) compares those payloads
and optional authored primary metadata.

`JavaAuditTopic` (`:22`) has no tasks/answers field. Neither inventory construction
nor parity checks visit `exercises`/`tasks`/`answer`. Accordingly a malformed,
missing, changed or incorrect answer could leave the execution inventory green.
The host verifier `tool/verify_java_content.dart:74` and the product
`lib/java_catalog_audit.dart:62` use that same inventory; they do not add an
independent answer-execution pass.

The durable report `java-ohos-x64-catalog-final.json` contains 280 executions and
1,120 snippet results, with no inventory issues. Its SHA-256 remains:

`a6b40d9524919010b24fdb1946385083b20457b448d07b3300ccf2c7ea007ee0`.

Current Java primary code/output/fixture payloads were compared with that report
by `(surface, topicId)` and both exact UTF-8 source SHA-256 and exact payload
SHA-256. All **1,120/1,120 match**; there are still exactly 280 distinct source
strings and 280 distinct runnable payloads. The aggregate files' complete hashes
have changed through other-language work, so whole-file inequality alone does not
show a changed Java runnable program.

Observed file identities at this inspection:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `assets/content/tutorials.json` | 4,728,982 | `055f0eb3d7415b5037ae02d6d0aa994a532280b9fd847203d44ccf9f2b0ca5ec` |
| `assets/content/examples.json` | 2,286,562 | `df0555c005d4230ad8248fc0d0a44073d393e60fc3ae152254be3ca20f4306b6` |
| `assets/tutorials/java.json` | 1,036,369 | `95be7d1144b651cd37555c8c4c4d8cd9132d7988233fd815111cfce128f72712` |

## Representative contextual answers and concrete defects

| Topic | Exact answer or relevant content | Why this is a separate reference item |
| --- | --- | --- |
| 001 | `System.out.println("你的名字");` | Replaces a statement inside the lesson's main method; no enclosing program. |
| 101 | `System.out.println(joined.intern() == literal);` | Depends on lesson-local `joined` and `literal`. |
| 105 | `static boolean same(String a, String b) { ... }` | A method to insert into a class, with the lesson's `Normalizer` import. |
| 122 | `queue.offerLast(node); Node next = queue.pollFirst();` | Illustrates operations using contextual names/types. |
| 157 | `public int groups() { return groups; }` | An accessor to add to the lesson's nested `DisjointSet`. |
| 199 | `record User(String name, int level, String email) 后 components 变为 3。` | Declaration fragment mixed with a predicted outcome. |
| 208 | `Duration.between(Instant.parse(...), Instant.parse(...)).toHours()` | Expression using lesson imports; no program/output field. |
| 212 | `LocalDate last = date.with(...); while (...) { ... }` | Procedure using contextual `date`. |
| 280 | `kitten → sitten（替换）→ sittin（替换）→ sitting（插入），共 3 步。` | Explanatory result, not Java source. |

Two statically confirmed exercise inconsistencies are outside the catalog run:

1. **Topic 107, smallest repair:**
   `tool/java_content/java_topics_collections.dart:239`; aggregate JSON path
   `entries[1526].lessons[0].exercises[0]` at this inspection. Prompt: “把 42 输出成宽度
   5、右侧补零的字符串。” Hint/answer use `%05d`. The topic's own verified primary
   example demonstrates zero padding on the **left** (`[003.1]`). Change “右侧” to
   “左侧” if the intended exercise is ordinary zero-padded integer formatting.
   No primary program or expected-output change is needed for that correction.
2. **Topic 161, incomplete reference procedure:**
   `tool/java_content/java_topics_io_time.dart:87`; aggregate JSON path
   `entries[1580].lessons[0].exercises[0]`. The prompt requires creating a
   subdirectory, writing a file, then deleting file before directory. Answer:
   `Path sub = Files.createDirectories(dir.resolve("sub")); Files.delete(sub);`.
   It never writes/deletes a file, so it does not demonstrate the requested
   procedure. This is an incomplete contextual solution, not an uncovered
   standalone executable program.

This was not a complete semantic exercise-solution review. Other reference
claims must not inherit PASS status from a primary program that exercises
different input cases or has not incorporated the requested modification.

## Recommended next boundary

1. Keep the valid OHOS claim precise: **280 bundled default programs / 1,120
   mirrored runnable code assertions**. Record the 280 reference exercises as a
   separate, currently non-executed content-quality surface.
2. Repair the two confirmed authored task inconsistencies in a narrow Java content
   batch, then mirror the generated task fields while preserving other languages.
   Do not rerun all 280 unchanged primary programs solely because prose changed.
3. Extend a future Java-only inventory/integrity check to count all 280 exercises,
   require nonempty prompt/hint/answer and compare authored/aggregate/legacy task
   objects. This closes the present omission/parity blind spot without pretending
   contextual text is executable Java.
4. If exercises are later promoted to independently runnable/importable solutions,
   introduce explicit complete solution source, output and fixture fields first,
   add those identities to the execution inventory, and obtain their actual host
   and OHOS observations. Do not auto-wrap prose, method fragments or mutation
   hints and count the resulting guesses as authored solution programs.
