# Content inventory and runtime constraints

## Exact content sources / caches

- Aggregate assets (source of truth for the two pages):
  - `qfli_studio_core/assets/content/tutorials.json` (1,600 entries, 100 per
    language; `entries[]` with `language`, `lessons[]` each `code`/`output`).
  - `qfli_studio_core/assets/content/examples.json` (1,600 entries; `code`,
    `expectedOutput`, `inputFixtures`, `templateType`, `sourceLessonId`).
- Legacy per-language bundle loaded by `TutorialService`:
  - `qfli_studio_core/assets/tutorials/java.json` (5 chapters, 10 lessons).
  - `qfli_studio_core/build/unit_test_assets/assets/tutorials/java.json` is a
    build copy; regenerate by rebuilding test assets, do not hand-edit.
- Page entry points:
  - `lib/pages/local_content_pages.dart` -> `LocalTutorialsTab`, `ExampleCodeTab`.
  - `lib/content/asset_content_repository.dart` -> reads the two aggregate assets.
  - `lib/content/local_content_adapter.dart` -> typed -> legacy page models.
  - `lib/content/content_repository.dart` -> parsing (`_parseLesson`, `_parseExample`).
  - `lib/widgets/code_snippet.dart` -> display/copy/import surface.
  - `lib/services/example_code_store.dart` -> user overlay persisted to
    `<app storage>/examples.json`.
- Validator: `lib/content/content_validator.dart`
  (`ContentCatalogValidator.releaseMinimumPerType = 100`).

## Current Java content quality (to replace)

- `assets/content/tutorials.json` java entries `java-tutorial-001..100` and
  `examples.json` `java-example-001..100`: near-duplicate generated code (e.g.
  001 and 050 are the same weighted-sum program with different constants). This
  is placeholder padding and must be fully replaced.
- Code strings in the OLD generated rows contained an `import` line plus one
  packed line (2 real newlines), so `hasLF=true` alone did **not** prove real
  multi-line structure — the whole `class Main { ... }` was on a single line.
  The replacement enforces real structure: a class declaration line, a `main`
  line, and indented body statements per program (verified by tests and by the
  per-id compile/run report).

## Runtime constraints (from `qfli_java/lib/java_runner.dart`)

- Compiles **all** `.java` under the project: `javac -encoding UTF-8 -d <tmp>
  -classpath <tmp;lib/*.jar> <sources...>`.
- Main class = package (parsed from the entry source) + entry basename.
- Runs `java -Dfile.encoding=UTF-8 ... -classpath <tmp> <mainClass>` with
  UTF-8 stdout/stderr; feeds `input.txt` (if present) on stdin.
- JDK version probe accepts any `openjdk|java version "<digits>"`, so modern
  language features are available; content targets standard, non-preview Java.
- Multiple files and packages supported; jars in `lib/`/`libs/` are on classpath.
- Failure semantics: javac failure -> diagnostics + `kProgramNotRunExitCode`, no run.

## Verification approach

- A Dart generator emits the Java JSON from an authored module; a verifier runs
  every sample with the real JDK and diffs stdout. Where the JDK is unavailable
  on this host, report it as a blocker instead of claiming success.
