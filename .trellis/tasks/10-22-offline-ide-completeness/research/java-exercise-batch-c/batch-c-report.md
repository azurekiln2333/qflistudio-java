# Java exercise batch C — authored contextual cases

- Scope: internal, source-only, task `.trellis/tasks/10-22-offline-ide-completeness`.
- Owner: exclusive NEW files under `research/java-exercise-batch-c/`.
- IDs: 123, 124, 125, 126, 127, 128, 129, 131, 132, 133 (10 of the remaining 95).
- Status: ten complete Java 17 programs and expected stdout authored. Compile,
  runtime and OHOS are **UNRUN**. Nothing was compiled or executed.
- No app, core, README, v1, batch-a or batch-b file was edited. No stage,
  commit or push. No SDK, JDK, JVM, WSL, build or device command.

## Files

| File | Purpose |
| --- | --- |
| `manifest.json` | Per-case source, hashes, anchors, assembly, assertions, stdout, wording repairs |
| `cases/java-exercise-NNN/Main.java` | Ten complete transformed programs |
| `build_batch_c.py` | Applies declared ops to the recorded primary source |
| `validate_batch_c.py` | Assembly/hash integrity validator, pure Python |
| `selftest_validate_batch_c.py` | Sixteen negative controls |
| `wording-repairs-zh.md` | Task wording repairs in controlled Chinese |
| `batch-c-report.md` | This report |

## Cases and discriminating assertions

| ID | Transform | Key assertions | Expected stdout |
| --- | --- | --- | --- |
| 123 | Add `int[] arr` and the boxed list; replace the `e.getCause() == null` proxy with an explicit `rejected` flag | Keeps -1; `add` succeeds; source array mutation is independent; the immutable list rejects `add` and stays unchanged | Legacy 5 lines unchanged |
| 124 | Ascending sort becomes `reverseOrder`; `binarySearch` demo moves to an explicit ascending copy | 9,7,5,3,1; duplicates 4,2,2; still an `ArrayList`; copy is `[1, 3, 5, 7, 9]`; descending list unchanged | 8 lines including `ascending`, `indexOf7=3`, `missing4=-3` |
| 125 | `songs()` returns `new ArrayList<>(songs)` | Returned list is mutable; playlist and source isolated; fresh copy each call | 2 lines, no `playlistIsImmutable` |
| 126 | New `heavy` EnumMap keeps count>1 | Only HIGH=3; LOW and MEDIUM excluded; all-ones source gives empty map | Legacy 5 lines unchanged |
| 127 | Capacity 3 becomes 2 | After a,b,c keys are b,c; `get(a)` null; after d keys c,d; size<=2 | `{b=2, c=3}`, `hit=null`, `{c=3, d=4}`, `size=2` |
| 128 | SubMap count right after population | Range holds 25,40; 10 and 55 excluded; inclusive 20,50 count 3; exclusive count 1 | `2` first, then legacy 8 lines |
| 129 | Heap becomes `reverseOrder` max-heap | Smallest three are 62,70,88; order stays 88,70,62; k=0 empty; empty input empty | `[88, 70, 62]`, `[62]`, full desc, `[]` |
| 131 | Tail comparison `<=` becomes `>=` | k=3 minima -1,-3,-3,-3,3,3; equal elements; k=1 all values; invalid k empty | 4 lines including `[-3]` and `[]` |
| 132 | Add explicit mutable list then `removeIf` | Removes 1,2; keeps 3,4,5,6; no CME; empty stays empty | Legacy 4 lines unchanged |
| 133 | Add words and a merge loop | Exact map a=3,b=2,c=1; missing key starts at 1; repeat increments | Legacy 3 lines unchanged |

## Task wording repairs (recorded, not silently substituted)

Five cases carry a recorded wording or expectation repair. Full Chinese text is
in `wording-repairs-zh.md`, which passes the controlled Chinese linter at both
the 40-character and 25-character limits.

- **124**: the old content asserts `binarySearch` on an ascending list. The demo
  is preserved on an explicitly ascending copy, because binary search requires
  ascending order. The descending exercise list is left intact.
- **125**: the old hint assumed an immutable getter. The new answer returns a
  mutable copy, so `playlistIsImmutable` is retired and replaced by copy
  isolation.
- **126**: the prompt says replace `counts`. The answer creates a new `heavy` map
  and leaves `counts` alone. The final candidate prompt is recorded in
  `candidateTaskRepairs`.
- **127**: the prompt asks to predict the state after the third put. The answer
  only changes capacity, so the case asserts the full eviction timeline.
- **131**: the historic method name `maxWindow` is kept although it now returns
  minima.

## Candidate corrections (recorded, not applied to core)

- **123** — `candidatePrimaryCodeCorrection`. The primary code printed
  `immutableAddRejected=` + `(e.getCause() == null)`. That is a proxy: it asserts
  a property of the exception instead of asserting that the rejection happened.
  The candidate snippet sets an explicit `rejected` flag and prints it. The
  original snippet and its SHA-256 are kept as the guard, and the candidate
  snippet must appear in the fixture. `appliedToCore` is false.
- **126** — `candidateTaskRepairs`. Final prompt:
  `新建 heavy 映射。复制 counts 中计数大于 1 的条目。保留 counts。`
  It records `originalPrompt` and `originalPromptSha256` as the guard, the
  candidate prompt hash, `changedFields: [prompt]`, and `appliedToCore: false`.
  The prompt measures 20 characters at the 25 limit and passes the linter.
- **124**, **125**, **127**, **131** — `candidateTaskRepairs` is empty because
  their task fields already agree with the answers; only the fixture wording
  changed, and that is recorded in `taskWordingRepairs`.

## Integrity results

`python validate_batch_c.py` — 278 checks, all passed:
- Case set matches the assigned IDs. No duplicate `caseId` or `topicId`.
- Paths are safe, relative, LF-normalized and match their case IDs.
- No unexpected extra `Main.java`.
- Assembly ops reproduce every source file exactly.
- Source, task and field hashes bind to the inventory.
- Expected stdout is newline-terminated. Assertions and anchors are present.
- Required wording repairs are recorded and semicolon-free.
- Candidate prompts hash-bind the original and the candidate text.
- Code corrections bind the original snippet to the primary source and the
  candidate snippet to the fixture.
- Live core files still match the recorded hashes. No source drift observed.

`python selftest_validate_batch_c.py` — clean baseline plus 16 negative controls:
duplicate `caseId`, missing case file, malformed path, case source drift, CRLF
source, assembly mismatch, recorded core hash drift, extra case file, missing
required wording repair, semicolon in a repair, missing repair document, missing
candidate task repair, candidate prompt hash mismatch, candidate prompt left
unchanged, code snippet absent from the fixture, code snippet absent from the
primary source. All were detected.

## Honest limits

- Results prove assembly and hash integrity only. They do not prove the Java
  compiles, runs, or prints the listed stdout.
- Every compile, runtime and OHOS field is `UNRUN`. A host run later would not
  establish OHOS behavior.
- Expected stdout is a source-derived prediction, not a captured result.
- Core hashes were observed at authoring time. Later edits by other owners
  require a fresh validator run.

## Provenance

Inventory: `research/java-exercise-remaining-contexts-20261024.json`, sha256
recorded as `baseInventorySha256` in `manifest.json`. Core file hashes at
authoring time are in `coreSourceFiles` and all matched.