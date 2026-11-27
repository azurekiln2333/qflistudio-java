# Java exercise batch D — authored contextual cases

- Scope: internal, source-only, task `.trellis/tasks/10-22-offline-ide-completeness`.
- Owner: exclusive NEW files under `research/java-exercise-batch-d/`.
- IDs: 134, 135, 136, 137, 138, 139, 140, 141, 142, 143 (10 of the remaining 95).
- Status: transformed complete Java 17 programs and expected stdout authored.
  Compile, runtime and OHOS are **UNRUN**. Nothing was compiled or executed.
- No app/core/README/v1/v2/batch-A/batch-B/batch-C file was edited. No staging,
  commit or push.

## What was produced

| File | Purpose |
| --- | --- |
| `manifest.json` | Per-case source, hashes, anchors, assembly ops, assertions, expected stdout, decisions. |
| `cases/java-exercise-NNN/Main.java` | Ten complete transformed Java 17 programs. |
| `case_specs.py` | The ten case specifications (ops, assertions, expected stdout, decisions). |
| `build_batch_d.py` | Authoring script. Applies declared ops to the recorded primary source. |
| `validate_batch_d.py` | Assembly/hash integrity validator. Pure Python, no Java. |
| `selftest_validate_batch_d.py` | Negative controls proving the validator detects defects. |
| `batch-d-report.md` | This report. |

## Method

Each case starts from the exact primary source recorded in
`java-exercise-remaining-contexts-20261024.json`, applies declared
`unique-exact-replacement` operations, and adds a `require` helper plus explicit
checks. All ten anchors matched exactly once. Every case is ASCII-only,
LF-normalized, and carries `static void require(boolean, String)` so the checks
throw without `-ea`.

Hash contract:
- File and source hashes use the exact UTF-8 bytes.
- Primary-source and field hashes use the exact decoded string bytes.
- Task hash uses sorted-key compact JSON with `ensure_ascii=false`.
- Authoring block hashes are copied from the inventory and re-checked.

Three cases carry an extra ordering check. Because some new statements print
mid-`main`, the validator compares the ordered `println` labels in the source
with the ordered labels in the expected stdout. This check caught three
misordered stdout drafts during authoring (139, 141, 143) and is kept.

## Cases and discriminating assertions

### 134 — score descending with null first
- Anchor: `staff.sort(...)` at primary line 14. Plan: replace the complete
  comparator chain.
- Decision: the answer keeps no team or name tie-breaker, so equal scores rely
  on the documented stability of `List.sort`. The case asserts Ann before Cara
  and records that dependency.
- Assertions: the null score sorts first (Dan), scores then descend 90, 90, 75,
  equal scores keep insertion order, and one employee has no score.

### 135 — group by customer, count distinct products
- Anchor: `Map<String, Long> counts` at primary line 23. Plan: add a
  distinct-product count result.
- Decision: the answer has no map supplier, so the result is captured in a new
  `Map<String, Integer>` rather than forced into the legacy `Map<String, Long>`.
  `java.util.Set::size` is fully qualified because `java.util.Set` is not
  imported. The new print is placed before the legacy counts line and wrapped in
  a `TreeMap` for deterministic order.
- Assertions: ann has two distinct products despite two pen orders, bob has two,
  and both customers are present.

### 136 — partitioningBy with a 75 threshold
- Anchor: `Map<Boolean, Long> counts` at primary line 13. Plan: replace the
  partitioning collector for the counts pipeline.
- Decision: only the counts pipeline moves to 75, because the prompt asks to
  recount people. The pass list and the averages keep 60; that is asserted.
- Assertions: three scores reach the inclusive 75 line and three fall below; the
  two counts add up to the six inputs; a literal 75 goes to the true side; the
  legacy 60 split still yields `[88, 95, 61, 77]`; both boolean keys are present.
- Fixture adaptation: the legacy line printed `split.keySet()` directly, whose
  order follows the JDK `Collectors.Partition` entry set (true first, then
  false). The authored case prints `new java.util.TreeSet<>(split.keySet())`
  instead, so the order is deterministic at `keys=[false, true]`. This is a
  fixture adaptation for deterministic output, recorded in the manifest; it
  changes no predicate and no result value, and the answer fragment is
  untouched.

### 137 — toMap conflict merge by maximum
- Anchor: `Map<String, Integer> merged` at primary line 11. Plan: replace the
  merge collector.
- Decision: the answer omits the map supplier, so the authored case keeps
  `TreeMap::new` for deterministic order, which the gap text allows.
- Assertions: sku a merges to 3; the sum rule would give 5 and is rejected; sku b
  stays 1; negative quantities merge by value (-2 beats -7, not clamped).

### 138 — teeing count and maximum
- Anchor: `record Stats(long count, int sum)` at primary line 5. Plan: add a
  String result from the teeing collector.
- Decision: the answer returns a String, so it is captured in a new variable and
  never assigned to the existing `Stats` record.
- Assertions: six values give `6:42`; an empty stream gives `0:0`; all-negative
  values give `2:-9`, so the maximum is not clamped to zero.

### 139 — multiples of three from 1 to 100
- Anchor: `public static void main` at primary line 5. Plan: add the sum within
  `main`.
- Decision: the sum block is added at the end of `main`, so the legacy
  demonstrations keep their order.
- Assertions: the sum is 1683; ending the range at 99 leaves it unchanged because
  100 is not a multiple of three; the largest kept multiple is 99; exactly 33
  multiples are kept.

### 140 — first five multiples of ten
- Anchor: `List<Integer> powers` at primary line 12. Plan: add a distinct
  collected result.
- Assertions: the result is exactly 10, 20, 30, 40, 50; `limit(5)` keeps exactly
  five elements; a `limit(6)` run would add 60, so the cut-off is real.

### 141 — takeWhile on a leading negative run
- Anchor: `List<Integer> values` at primary line 6. Plan: supply a numbers
  fixture and capture the takeWhile result.
- Decision: a `numbers` fixture is supplied because it is absent from the
  primary source. The block is added at the end of `main`.
- Assertions: `-3, -1, 2, -5` yields only `-3, -1`; a filter with the same
  predicate would retain `-5`, which shows the distinction.

### 142 — laziness and peek under anyMatch
- Anchor: `List<String> log` at primary line 7. Plan: execute with a fresh log or
  cleared log and a fresh stream.
- Decision: the answer writes into `log`, but `log` already holds the earlier
  pipeline traces. The case uses a fresh list instead, as the gap requires, and
  the legacy log output stays unchanged.
- Assertions: `anyMatch` is true; the observed peeks are exactly `p1, p2`; 3 and
  4 are never visited; the side effect ran exactly twice.

### 143 — noneMatch on non-negative values
- Anchor: `List<Integer> values` at primary line 5. Plan: add the `safe`
  calculation.
- Assertions: the fixture is safe; one negative value makes `noneMatch` false; an
  empty stream is vacuously safe. The empty case uses an explicit `Integer` type
  argument so the stream type is unambiguous.

## Newly corrected or clarified task fields

Flagged in `manifest.json` under `decisions` and `taskWordingClarification`.

- 135: the answer's result type is not stated. Fixed as `Map<String, Integer>`
  and kept separate from the legacy `Map<String, Long>`.
- 136: the prompt does not say whether the pass list and averages also move to
  75. The change is limited to the counts pipeline and the untouched 60 views
  are asserted.
- 142: the answer names `log` although `log` is already populated. A fresh list
  is used for the clean observation.

## Verification performed

`python build_batch_d.py` — writes ten cases and `manifest.json`. All ten anchors
matched exactly once.

`python validate_batch_d.py` — 395 checks, all passed:
- Case set matches the assigned IDs. No duplicate `caseId` or `topicId`.
- Each path is safe, relative, LF-normalized and matches its case ID.
- Assembly ops reproduce each source file exactly.
- `sourceSha256`, primary-source hash, task hash, field hashes and the authoring
  block hash bind to the inventory.
- Answer fragment, anchor line and insertion plan match the inventory.
- The require helper is present and every source is ASCII-only.
- `println` count does not exceed the expected stdout line count, and the ordered
  println labels are a subsequence of the ordered expected labels.
- Execution fields are honestly `UNRUN`; no case claims Java validity, an applied
  core change or an applied batch A change.
- Live core files still match the recorded hashes. No source drift observed.
- Frozen v1 and frozen batch A matched their recorded snapshots when the
  validator ran. The batch A guard records one observed snapshot, so it is not a
  timeless byte-identical claim about batch A.

`python selftest_validate_batch_d.py` — clean copy plus 17 negative controls:
duplicate `caseId`, missing case file, malformed path, case source drift, CRLF
source, assembly mismatch, core hash drift, frozen v1 change, frozen batch A
change, extra case file, println overflow, print label order, base inventory
drift, missing require helper, applied-to-core claim, applied-to-batch-A claim,
missing stdoutModel. All were detected.

## Honest limits

- This proves assembly and hash integrity only. It does not prove the Java
  compiles, runs, or produces the listed stdout.
- Every compile, runtime and OHOS field is `UNRUN`. Host execution, if later
  added, does not establish OHOS behavior.
- Expected stdout was authored by reading source. It is a prediction, not a
  captured result. A run must confirm it.
- Expected stdout depends on documented JDK behavior in three places: stable
  `List.sort` (134), the `Collectors.Partition` key order (136), and
  `Collectors.toMap` map ordering via `TreeMap` (137). Each is recorded in the
  case decisions.
- Core and authoring hashes were observed at authoring time. Later edits by other
  owners require a fresh validator run.

## Scope note

The request named the remaining 95 and listed ten IDs. Batch D covers exactly
those ten, matching the ten-per-batch shape of batches A and B.

## Provenance

Authoritative inventory:
`research/java-exercise-remaining-contexts-20261024.json`, sha256
`d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d` (also
`baseInventorySha256` in `manifest.json`).

Recorded core file hashes at authoring time are in `manifest.json`
`coreSourceFiles`. Frozen v1 and frozen batch A hashes are in `frozenV1` and
`frozenBatchA`.