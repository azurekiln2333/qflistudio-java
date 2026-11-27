# Java exercise batch F — authored contextual cases

- Scope: internal, source-only, task `.trellis/tasks/10-22-offline-ide-completeness`.
- Owner: exclusive NEW files under `research/java-exercise-batch-f/`.
- IDs: 156, 157, 158, 159, 160, 162, 163, 164, 165, 166 (ten of the remaining 95).
  Topic 161 is not in this assignment.
- Status: transformed complete Java 17 programs and expected stdout authored.
  Compile, runtime and OHOS are **UNRUN**. Nothing was compiled or executed.
- No app/core/lib/assets/README/v1/v2/batch-A/B/C/D/E/probe file was edited.
  No staging, commit or push.

## What was produced

| File | Purpose |
| --- | --- |
| `manifest.json` | Per-case source, hashes, anchors, assembly ops, assertions, expected stdout, decisions. |
| `cases/java-exercise-NNN/Main.java` | Ten complete transformed Java 17 programs. |
| `case_specs.py` | The ten case specifications (ops, assertions, expected stdout, decisions). |
| `build_batch_f.py` | Authoring script. Applies declared ops to the recorded primary source. |
| `validate_batch_f.py` | Assembly/hash integrity validator. Pure Python, no Java. |
| `selftest_validate_batch_f.py` | Negative controls proving the validator detects defects. |
| `batch-f-report.md` | This report. |

## Method

Each case starts from the exact primary source recorded in
`java-exercise-remaining-contexts-20261024.json`, applies declared
`unique-exact-replacement` operations, and adds a `require` helper plus explicit
checks. All ten anchors matched exactly once on the first build. Every case is
ASCII-only, LF-normalized, and carries `static void require(boolean, String)` so
the checks throw without `-ea`.

The original answer fragment is carried verbatim in `originalAnswerFragment` and
is incorporated into each program as the answer text, including 163's trailing
`// 2` comment.

Hash contract:
- File and source hashes use the exact UTF-8 bytes.
- Primary-source and field hashes use the exact decoded string bytes.
- Task hash uses sorted-key compact JSON with `ensure_ascii=false`.
- Authoring block hashes are copied from the inventory and re-checked.

Batch F records **no cross-batch freeze guards** (`crossBatchDependencies: []`).
It depends only on the inventory and the live core source hashes. The validator
verifies that declaration and verifies that `frozenV1` and `frozenBatchA` are
absent, so no silent cross-batch coupling can appear later.

## Cases and discriminating assertions

### 156 — counting sort with a size guard
- Anchor: `int max = Arrays.stream(values).max().orElse(0)` at primary line 8.
  Plan: insert the guard immediately after max, before the counts allocation.
- Assertions: a maximum above 10000 returns an unchanged clone in original order;
  a maximum of exactly 10000 still sorts and ends at 10000; mutating the returned
  clone leaves the input untouched; the empty array still returns empty.
- Clarification recorded: the answer returns `values.clone()`, so the guard
  returns a copy, not the identical input array instance.

### 157 — component count getter
- Anchor: `private int groups` at primary line 5. Plan: add a public getter
  inside `DisjointSet`.
- Assertions: three successful unions leave three components; the getter agrees
  with the tracked field; a repeated union returns false and does not decrement
  again; a fresh set of four nodes starts at four; nodes 0 and 2 share one
  component; nodes 0 and 3 stay in disjoint components.
- The union logic is untouched, so the count is never decremented twice.
- Review defect, fixed here: the expected stdout said `differentRoot=true`, but
  the authored expression is `set.find(0) == set.find(3)`. Nodes 0 and 3 sit in
  two disjoint components, so the expression is false and the line prints
  `differentRoot=false`. The expected line is corrected and the authored
  expression is unchanged. Two `require` calls now assert the actual values: the
  roots of 0 and 2 agree, and the roots of 0 and 3 differ.
- New mechanism, `stdoutFacts`: each deterministic legacy value is recorded in
  the manifest separately from the expected stdout text. The validator
  cross-checks every fact against the expected line, so a wrong expected value is
  rejected mechanically and not only by comparing labels. Two negative controls
  prove it: a flipped expected value and a flipped fact value are both caught.

### 158 — prefix sums and an inclusive range
- Anchor: `int[] prefix = prefix(values)` at primary line 18. Plan: add
  `range(prefix, 2, 6)`.
- Assertions: the inclusive range 2 through 5 sums to 19; ending at 5 instead of
  6 drops index 5; an empty range sums to zero.
- The block is added at the end of `main` so the six legacy lines keep their
  order; `prefix` is equally available there.

### 159 — longest unique substring instead of its length
- Anchor: `static int longestUnique` at primary line 5. Plan: complete a
  String-returning helper with `bestStart` and `bestLength`.
- Assertions: abcabcbb returns abc; pwwkew returns wke; an all-unique text
  returns the whole text; the empty text returns the empty string; the returned
  window is contiguous in the source and has no repeated character.
- Tie policy fixed and recorded as first-maximal-window, from the strict `>`.

### 160 — inverted index returning document text
- Anchor: `static List<Integer> search` at primary line 19. Plan: add a
  documents parameter, a String-list return, and update the callers.
- Assertions: the two matching documents come back in id order; a multiword
  intersection narrows to one document; a missing word returns nothing; a query
  with no words returns nothing; the index is lowercase only.
- The null-result guard is preserved, so an empty query stays an empty list.

### 162 — three atomic replacements
- Anchor: `Path staging` at primary line 14. Plan: replace the staging write and
  move block with the loop, then print the final content.
- Assertions: the target ends at v3; staging is gone; v3 is a single line.
- Proven defect recorded: the legacy `second=` read calls
  `readAllLines(...).get(1)` on one-line content and would throw
  `IndexOutOfBoundsException`, so that read is removed.
- ATOMIC_MOVE availability is not assumed. No silent non-atomic fallback is
  added, and the platform fact stays UNRUN.

### 163 — mismatch on the third byte
- Anchor: `Files.copy(source,` at primary line 17. Plan: insert the mutation
  after the copy.
- Assertions: mismatch reports 2; the copy still holds abcdef; the source holds
  abXdef.
- Conflict recorded: the plan says to insert before the later source truncation,
  but the required assertions need the source to end as abXdef, and the legacy
  `abc` truncation would overwrite it. The mutation is inserted after the
  truncation, and the four legacy lines stay unchanged.

### 164 — text files from a walked tree
- Anchor: `Path root = Files.createTempDirectory("qfli-walk-")` at primary line
  11. Plan: create a fresh walk, collect and print matching names and the total.
- Assertions: only readme.txt and a/b/deep.txt end with .txt; together they hold
  eight bytes; regular-file filtering keeps directories out; each walk uses its
  own stream.
- Additions recorded: the answer computes only a byte sum, so the name list is
  added because the prompt also asks to output the matching files. Names are
  sorted as relativized strings so the order does not depend on platform `Path`
  comparison, and the size error policy matches the answer by contributing 0.

### 165 — skip a named subtree in walkFileTree
- Anchor: `preVisitDirectory` at primary line 24. Plan: insert SKIP_SUBTREE at an
  explicitly chosen point in the callback.
- Assertions: `dirs` is `[src]` and `files` is `[build.gradle:10]`; App.java is
  never visited.
- Insertion point chosen before the root check and before `dirs.add`, so `main`
  itself is not listed. That resolves the gap note about before/after ordering.

### 166 — first differing line
- Anchor: `Path left` at primary line 11. Plan: add an int-return line-list
  comparison helper and read both files.
- Assertions: equal lists return -1; a third-line difference returns 3; a prefix
  case returns the next line index on either side; two empty lists are equal; an
  empty left list against one line returns 1; the file-based demo reads both
  files and reports line 3.
- `java.util.List` is imported because the primary source does not import it.

## Newly corrected or clarified task fields

Flagged in `manifest.json` under `decisions` and `taskWordingClarification`.

- 156: the answer returns a clone, not the identical array, so "return the
  original array" is read as copy semantics.
- 159: the tie policy is unstated; fixed to first-maximal-window.
- 162: the legacy `second=` read cannot succeed on one-line v3 and is removed.
- 163: the plan position conflicts with the required assertions; the assertions
  win and the deviation is recorded.
- 164: the answer prints no names although the prompt asks for them; the names
  are added.
- 165: whether `main` itself is listed is unstated; fixed to not listed.

## Verification performed

`python build_batch_f.py` — writes ten cases and `manifest.json`. All ten anchors
matched exactly once.

`python validate_batch_f.py` — 432 checks, all passed:
- Case set matches the assigned IDs. No duplicate `caseId` or `topicId`.
- Each path is safe, relative, LF-normalized and matches its case ID.
- Assembly ops reproduce each source file exactly.
- `sourceSha256`, primary-source hash, task hash, field hashes, authoring block
  hash and inventory required assertions all bind to the inventory.
- Answer fragment, anchor line and insertion plan match the inventory.
- The require helper is present and every source is ASCII-only.
- `println` count does not exceed the expected stdout line count, and the ordered
  println labels are a subsequence of the ordered expected labels.
- Execution fields are honestly `UNRUN`; no case claims Java validity, an applied
  core change or an applied cross-batch change.
- `crossBatchDependencies` is empty and no frozen v1 or frozen batch A guard is
  present.
- Live core files still match the recorded hashes. No source drift observed.

`python selftest_validate_batch_f.py` — clean copy plus 21 negative controls:
duplicate `caseId`, missing case file, malformed path, case source drift, CRLF
source, assembly mismatch, core hash drift, extra case file, println overflow,
print label order, base inventory drift, missing require helper, applied-to-core
claim, applied-to-other-batches claim, missing `stdoutModel`, cross-batch guard
added, cross-batch dependency declared, inventory required-assertion drift,
filesystem case list drift, wrong expected stdout value, stdout fact value
drift. All were detected.

## Honest limits

- This proves assembly and hash integrity only. It does not prove the Java
  compiles, runs, or produces the listed stdout.
- Every compile, runtime and OHOS field is `UNRUN`. Host execution, if later
  added, does not establish OHOS behavior.
- Expected stdout was authored by reading source. It is a prediction, not a
  captured result. A run must confirm it.
- Five cases (162, 163, 164, 165, 166) touch the real file system. Their expected
  stdout assumes a temporary directory that permits `ATOMIC_MOVE`, default file
  separators normalised to `/`, and the recorded byte counts. Those are
  platform facts that only a run can confirm.
- Expected stdout depends on documented JDK behaviour for stream short-circuit
  and `Collectors` ordering in 159 and 160; both are asserted positively, not
  merely assumed.

## Scope note

The assignment named ten IDs for batch F. Topic 161 is not included, so no case
covers it and the other 85 remaining IDs stay untouched.

## Provenance

Authoritative inventory:
`research/java-exercise-remaining-contexts-20261024.json`, sha256
`d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d` (also
`baseInventorySha256` in `manifest.json`).

Recorded core file hashes at authoring time are in `manifest.json`
`coreSourceFiles`.