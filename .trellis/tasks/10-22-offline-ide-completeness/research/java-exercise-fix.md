# Java contextual exercise corrections

Date: 2026-10-23. Active task: `10-22-offline-ide-completeness`.

## Change boundary

The exercise reference text had two confirmed inconsistencies independent of the
280 primary runnable programs. Topic 107 requested right zero padding while its
formatter uses left zero padding. Topic 161 requested writing a child file and
deleting it before the subdirectory, but its answer skipped the file entirely.

The owning authored fields now correct those requirements:

- `java_topics_collections.dart`: topic 107 requests **left** zero padding. Its
  existing `%05d` hint/answer now match the prompt; code/output remain unchanged.
- `java_topics_io_time.dart`: topic 161 creates `sub`, resolves `note.txt`, writes
  UTF-8 text with the lesson's existing `StandardCharsets` import, then deletes
  `child` before `sub`. The reference is intended inside the lesson's existing
  `dir` lifetime and IOException context.

Neither answer was converted into a complete independent Java program. No shared
editor/UI or other product source was edited, and no index/staging/commit or
device command was performed by this worker.

## Serialized resource correction

The main coordinator granted the narrow asset mutation window at global 255
after Python 167/168 released it. The authorized command was:

```powershell
python .trellis/tasks/10-22-offline-ide-completeness/research/patch_java_exercise_fields.py --apply --report .trellis/tasks/10-22-offline-ide-completeness/research/java-exercise-field-preservation.json
```

The script changed only `107.prompt` and `161.answer` in
`assets/content/tutorials.json` and `assets/tutorials/java.json`: four scalar
occurrences in total. It did not invoke the Dart generator. It validates the
exact old task fields and their unique serialized JSON scalars before mutation,
compares the complete parsed candidate with a two-field expected document,
compares all untouched byte segments, and restores only the approved scalar
fields in a protected projection to prove every other document field is equal.
It also rechecks the preflight bytes immediately before writing and verifies the
actual bytes after writing. The script defaults to preview without `--apply` and
deliberately rejects the already-patched baseline rather than silently applying
to an unexpected source state.

Result: **PASS**. Both files have 280 complete task objects and all mirrors
compare equal (560 stored exercise occurrences). All non-Java records, all Java
primary code/output/fixtures, all other Java exercise fields, all metadata and
timestamps, ordering and every other byte segment are preserved. The examples
aggregate remained byte-identical with SHA-256
`df0555c005d4230ad8248fc0d0a44073d393e60fc3ae152254be3ca20f4306b6`.
The coordinator was immediately told the mutation finished and could explicitly
release the window. No further resource mutations are planned.

## Integrity regressions

`qfli_studio_core/test/java_content_test.dart` adds three checks:

1. Enumerate exactly all 280 authored IDs and all aggregate/legacy task objects;
   require one task per lesson, exactly `prompt`/`hint`/`answer`, nonempty string
   values, complete mirror equality, and typed aggregate-parser preservation.
2. Compare every explicitly authored task with its emitted object. For original
   lessons that use generated fallback tasks, require the lesson range and a
   reference answer tied to the actual first topic concept instead of duplicating
   the generator's entire fixed prose in a test.
3. Load the real page adapter and compare every displayed task field for all
   280 lessons with the source aggregate task object.

These are schema, coverage, authoring parity and display-preservation checks.
They are not a complete semantic proof of all contextual exercise solutions.
At this evidence point they are **written but not executed**, respecting the main
235/240 exclusive serial host hold. Dart formatting, scoped analysis and the
focused Java content tests require the coordinator's later host grant.

## Primary-program evidence remains exact

A lightweight read-only Python comparison after the resource correction matched
all **1,120/1,120** current primary source UTF-8 digests, exact expected outputs
and input fixtures against the retained actual OHOS report. The report SHA-256
remains `a6b40d9524919010b24fdb1946385083b20457b448d07b3300ccf2c7ea007ee0`.
Details: `java-exercise-program-preservation.json`.

This reuses existing primary-program execution evidence only for those identical
payloads. It does not claim new Java/OHOS execution or independently executable
exercise answers, and does not close the all-product umbrella.
