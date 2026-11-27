# Batch E — source-only authoring (IDs 144,145,146,148,149,150,151,153,154,155)

Scope: research only. This folder is the only thing batch E writes. No core,
app, asset, lib, v1/v2, batch-a/b/c/d, B/D/probe edits. No SDK, JDK, WSL,
build, device, staging or commit work.

Java 17 host: **UNRUN**. OHOS runtime: **UNRUN**. Nothing here is compile,
runtime or stdout proof. Every case carries `javaValidityProved = false`.

## Method

`build_batch_e.py` reads the authoritative snapshot
`research/java-exercise-remaining-contexts-20261024.json`, verifies each
recorded `primary_source_sha256`, applies declared
`unique-exact-replacement` operations to the recorded primary source, and
writes a complete Java 17 program. It refuses to run if any anchor count is not
exactly one, or if the recorded task answer is not bound verbatim in the result.

The author answer is bound verbatim in one of two forms:

- `statement` — the whole answer text appears, including the trailing `;`.
- `expression` — the answer is assigned to a local, so the answer text without
  the trailing `;` appears.

`validate_batch_e.py` re-derives every file from the primary source and the
assembly list, so a hand edit to a case file fails the checks.

## Per-case summary

### 144 — reduce 的三种形态
- Answer (statement): `int length = words.stream().map(String::length).reduce(0, Integer::sum);`
- Anchor: `List<Integer> values`. The primary list is `Integer`, so the case
  adds a separate `List<String> words`.
- Assertions: 1 + 2 + 3 = 6; an empty stream folds to identity 0; one emoji is
  2 UTF-16 units but 1 code point, so the length policy is UTF-16.

### 145 — flatMap 展开嵌套结构
- Answer (expression): `teams.stream().flatMap(team -> team.members().stream()).distinct().sorted().collect(Collectors.toList());`
- The primary `teams` has no duplicate, so the case adds an overlapping fixture
  with two bobs instead of editing `teams`.
- Assertions: sorted unique ann, bob, cara; 4 raw names collapse to 3; the
  original Team member lists stay unchanged.

### 146 — distinct 与 sorted 去重排序
- Answer (expression): `words.stream().distinct().sorted(Comparator.comparingInt(String::length).reversed()).collect(Collectors.toList());`
- The gap warns that the answer has no tie-break. The case does not invent one.
- Assertions: apple, pear, fig; pear precedes fig; equal lengths keep encounter
  order because `Stream.sorted` is stable.

### 148 — IntStream.range 带下标遍历
- Answer (expression): `IntStream.range(0, names.size()).mapToObj(i -> names.get(i) + ":" + names.get(i).length()).collect(Collectors.toList());`
- The plan replaces the numbered mapping, so the first legacy print line
  changes by design. The answer stays on one line.
- Assertions: ann:3, bob:3, cara:4; no index prefix; an empty list stays empty.

### 149 — Collector 与 joining 定制输出
- Answer (expression): `products.stream().map(product -> String.valueOf(product.price())).collect(Collectors.joining(","));`
- The gap warns that replacing only the collector keeps the name:price mapping,
  so the case writes the whole map step and adds `priceCsv`.
- Assertions: exactly `3,12,25`; no spaces and no edge commas; three fields; an
  empty stream joins to an empty string.

### 150 — Stream.toList 与不可变结果
- Answer (statement): `List<Integer> result = new ArrayList<>(values.stream().filter(v -> v > 1).toList());`
- The gap warns not to sort. The case filters without `sorted`.
- Assertions: 3, 2 in encounter order and not sorted; the copy accepts append;
  the original list stays 3, 1, 2.

### 151 — Optional 链式取值与 orElse 的代价
- Answer (expression): `Optional.ofNullable(list).orElseGet(ArrayList::new);`
- The primary imports add `ArrayList` and `List`; probe methods count calls so
  the legacy print lines stay unchanged.
- Assertions: a present list is the same instance; a null value creates an
  empty list; the created fallback is mutable; a present value does not call the
  supplier; an empty source calls the supplier once.

### 153 — OptionalInt 与 OptionalDouble
- Raw answer (statement, provenance): `int max = java.util.Arrays.stream(values).max().orElse(0);`
- Corrected answer (shipped): `int maxValue = java.util.Arrays.stream(values).max().orElse(0);`
- The raw answer cannot compile: the primary already declares `OptionalInt max` in
  the same `main` scope. The corrected answer renames the local to `maxValue` and
  runs in that original scope, with `OptionalInt max` still present.
- Assertions: 42; empty array gives the 0 fallback; a negative-only array keeps a
  negative maximum, so 0 is not a clamp; `maxValue` keeps the first result after
  `values` is reassigned.

### 154 — Optional.or 与 orElseThrow 链
- Raw answer (expression, provenance): `fromMemory().or(Main::fromDisk).or(() -> Optional.of("default")).orElse("none");`
- Corrected answer (shipped): `fromCache().or(Main::fromDisk).or(() -> Optional.of("default")).orElse("none");`
- The raw answer calls `fromMemory`, which the primary never defines, so it
  cannot compile. No alias is fabricated now; the corrected chain calls the
  existing `fromCache`.
- Assertions: a memory hit wins; a present value is kept and disk is not called;
  an empty disk falls through to default; `orElse` applies only when every
  source is empty.

### 155 — 对象数组排序与二分查找
- Answer (statement): `Arrays.sort(books, Comparator.comparingInt(Book::pages).reversed().thenComparing(Book::title));`
- The plan replaces the Book comparator, so the printed book order changes by
  design. `books[0]` becomes the largest page count, so the historic `min` label
  is renamed to `first`, which is the documented expected semantics.
- Assertions: beta 300 first; gamma 300 follows on title order; alpha 120 then
  delta 80; pages descend after the tie.

## Guarded wording and answer repairs

Recorded in `wording-repairs-zh.md`. Three cases carry a proven defect:

- 153 — the raw answer name `max` collides with the existing `OptionalInt max`.
  The corrected answer renames it to `maxValue` and stays in the original `main`
  scope, so the collision is fixed rather than hidden in a helper.
- 154 — the raw answer calls `fromMemory`, which the primary never defines, so
  it cannot compile. The corrected answer calls the existing `fromCache`, and no
  alias is fabricated.
- 155 — the historic `min` label stops describing `books[0]` after the
  descending sort; `first` is the documented expected label.

`153` and `154` record `candidateTaskRepairs` with the raw answer as provenance,
its SHA-256, the corrected answer and its SHA-256, `changedFields: [answer]`,
and `appliedToCore: false`. The validator requires the corrected fragment to
appear in the fixture and the raw fragment to stay recorded.

The Chinese file passes `scripts/ste-lint-zh.py` with 0 hard violations at the
default 40-character limit and at `--max-chars 25`.

## Integrity results

`python validate_batch_e.py` — 334 checks, all passed:

- assigned id set, no duplicate `caseId` and no duplicate `topicId`;
- safe relative LF paths that match the case ids; no extra `Main.java`;
- assembly reproduces every file byte for byte;
- source, primary-source, task and field hashes bind to the inventory;
- recorded task answer is bound verbatim in the fixture, and a corrected answer
  is bound instead where a candidate repair exists;
- `expectedStdout` newline-terminated, assertions and anchors present;
- `executionStatus = UNRUN`, `javaValidityProved = false`;
- required repairs for 153/154/155 present and semicolon-free;
- core source hash drift check;
- honest global status flags.

`python selftest_validate_batch_e.py` — clean baseline plus 19 negative
controls: duplicate `caseId`, missing case file, malformed path, source drift,
CRLF source, assembly mismatch, core hash drift, extra case file, missing
required repair, semicolon in repair, missing repairs document, rewritten answer
binding, unknown answer form, answer removed from source, missing corrected
answer field, corrected answer hash mismatch, corrected answer equal to the raw
answer, candidate original-answer drift, and corrected answer removed from
source. All were detected.

## Honest limits

- Integrity and hash binding only. No compile, run or stdout is proven.
- `expectedStdout` is read from source by hand. It is a prediction, not a
  captured result. A run must confirm it.
- Host execution, if later added, does not establish OHOS behavior.
- Core hashes were observed at authoring time. Later edits by other owners
  require a fresh validator run.
- The 153/154/155 wording repairs are candidate records in this folder. They are
  not applied to core or to the v1 authoring source.