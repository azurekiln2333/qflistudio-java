# Java exercise batch B — authored contextual cases

- Scope: internal, source-only, task `.trellis/tasks/10-22-offline-ide-completeness`.
- Owner: exclusive NEW files under `research/java-exercise-batch-b/`.
- IDs: 111, 113, 114, 116, 117, 118, 119, 120, 121, 122 (10 of the remaining 95).
- Status: transformed complete Java 17 programs and expected stdout authored.
  Compile, runtime and OHOS are **UNRUN**. Nothing was compiled or executed.
- No app/core/README/v1/v2/batch-a file was edited. No staging, commit or push.

## What was produced

| File | Purpose |
| --- | --- |
| `manifest.json` | Per-case source, hashes, anchors, assembly ops, assertions, expected stdout, decisions. |
| `cases/java-exercise-NNN/Main.java` | Ten complete transformed Java 17 programs. |
| `build_batch_b.py` | Authoring script. Applies declared ops to the recorded primary source. |
| `validate_batch_b.py` | Assembly/hash integrity validator. Pure Python, no Java. |
| `selftest_validate_batch_b.py` | Negative controls proving the validator detects defects. |
| `batch-b-report.md` | This report. |

## Method

Each case starts from the exact primary source recorded in
`java-exercise-remaining-contexts-20261024.json`, applies declared
`unique-exact-replacement` operations, and adds a `require` helper plus
explicit checks. The assembly is recorded, so the file bytes can be
re-derived and verified. This is not a textual patch to core.

All ten anchors matched exactly once on the first build. Every case is pure
ASCII, LF-normalized, and carries `static void require(boolean, String)` so the
checks throw without `-ea`.

Hash contract:
- File and source hashes use the exact UTF-8 bytes.
- Primary-source and field hashes use the exact decoded string bytes.
- Task hash uses sorted-key compact JSON with `ensure_ascii=false`.

## Cases and discriminating assertions

### 111 — digit-only palindrome with two-sided skipping
- Anchor: `static boolean isPalindrome` at primary line 2. Plan: replace both
  non-digit skip branches.
- Decision: the answer shows only the left branch, so the right branch is
  mirrored to `isDigit`. The legacy demonstrations contain no digits, so all
  five legacy lines now print `true`. Authored digit fixtures distinguish the
  policy.
- Assertions: `12a21`, `1221!` and `!1221` are true, so skipping works from both
  sides. `1231` and `12x31` are false, so a skipped inner character cannot
  rescue a mismatch. `abc` is true and is recorded as a policy consequence: a
  string with no digits is skipped entirely.

### 113 — regex named groups with an optional message
- Anchor: `static final Pattern LINE`. Plan: replace the `LINE` pattern, keep
  the declaration and terminator.
- Decision: only `.+` becomes `.*`. The literal separator space stays required,
  so `INFO 09:30` without a trailing space is still invalid.
- Assertions: `INFO 09:30 ` yields an empty message; `INFO 09:30` is rejected;
  `WARN 11:59 slow` is preserved; a lowercase level and a one-digit hour are
  rejected; the named group count stays three.

### 114 — KMP first index
- Anchor: `static List<Integer> search` at primary line 20. Plan: first-index
  variant of the full search method.
- Decision: the existing method is changed in place. The return type becomes
  `int`, the hits list is removed, a match returns immediately and a miss
  returns `-1`. The empty pattern is not defined by the prompt; it is fixed to
  `0` to match `String.indexOf("")` and recorded in the manifest.
- Assertions: the only occurrence is index 4; `aaaaa`/`aa` is 0, so repeated
  overlapping matches keep the first index; an interior match is found; an
  absent pattern is `-1`; the empty pattern is 0; an empty text with a nonempty
  pattern is `-1`.

### 116 — longest palindromic subsequence through LCS
- Anchor: `static int[][] buildTable`. Plan: add a local `String a` fixture in
  `main` and the answer.
- Decision: a local fixture named `a` is added because `a` existed only as a
  method parameter. Subsequence versus substring is stated as a discriminator
  on the same fixture.
- Assertions: `agbdba` has LPS 5, while its longest palindromic substring is
  `bdb` of length 3, so the two readings differ. A distinct-character string is
  1; the empty string is 0; `aab` is 2. The answer is asserted, not printed, so
  legacy stdout is unchanged.

### 117 — palindrome length wrapper
- Anchor: `static String longest`. Plan: add a class-level `longestLength`
  method that calls `longest`.
- Decision: the method is added next to the require helper, not nested in
  `main`. Only the length is asserted, because `babad` has both `bab` and `aba`
  and the helper's tie choice is not part of the requirement.
- Assertions: empty is 0, `babad` is 3 (odd), `cbbd` is 2 (even), `x` is 1, and
  the wrapper agrees with `longest(...).length()`.

### 118 — rolling hash base change
- Anchor: `static final long BASE = 131` at primary line 5. Plan: replace the
  BASE value, not duplicate the field.
- Decision: the existing field is replaced in place. `MOD` and the
  `regionMatches` verification stay, so correctness does not depend on the hash
  alone.
- Assertions: `BASE == 31`; `abracadabra`/`abra` still yields `[0, 7]`;
  `aaaa`/`aa` still yields `[0, 1, 2]` with overlapping duplicates; an absent
  pattern and a pattern longer than the text are both empty.

### 119 — anagram key from character counts
- Anchor: `static String keyOf`. Plan: replace the body with a complete
  count-key implementation.
- Decision: the recorded answer fragment lacks the `String` return and any key
  encoding. The authored key emits letter plus count for each nonzero slot
  (`a1e1t1`), which avoids ambiguous count concatenation such as 10 versus 1.
  The key domain is lowercase `a..z`, matching the fixed fixture; `count[c - 97]`
  would throw for any other character.
- Consequence: the legacy `oneGroup` lookup used the sorted literal `aet`, which
  no longer matches. It is updated to `keyOf("eat")` so the demo stays coherent.
  This is recorded, not silent.
- Assertions: anagrams share a key and non-anagrams do not; `a` and
  `aaaaaaaaaa` produce different keys; `aab` and `aba` agree; the `eat` group
  keeps first-appearance order.

### 120 — first three ordered pages
- Anchor: `Set<String> ordered = new LinkedHashSet<>()` at primary line 8.
  Plan: insert the print after the visit collection is complete.
- Decision: the plan assumes at least three unique items. The fixed fixture has
  exactly three, and the fewer-than-three policy is stated explicitly with
  `Math.min(3, size)`.
- Assertions: the first three pages are `home`, `search`, `detail` in
  first-appearance order; a two-element set caps the end at its size; the legacy
  lines are unchanged except for the added first line.

### 121 — independent copied slice
- Anchor: `List<String> middle = all.subList(1, 4)` at primary line 7. Plan:
  add the independent copied slice before the destructive view mutations.
- Decision: the copy is inserted immediately before `middle.set`, because
  timing matters once the source list is mutated.
- Assertions: the copy holds `b, c` before mutation; it still holds `b, c` after
  `set`, `remove` and `add` on the source; mutating the copy does not change the
  source list.

### 122 — FIFO node queue identity
- Anchor: `Deque<String>` queue with `offerLast`/`pollFirst`. Plan: build a
  separate `Node` queue fixture.
- Decision: a separate `Deque<Node>` fixture is built, because the existing
  queue is `Deque<String>` and the answer uses `Node`. `Node` is a static nested
  class next to the require helper.
- Assertions: `pollFirst` returns the same identity enqueued first, then second,
  and an empty queue polls `null`. The existing String queue and stack
  demonstrations are unchanged.

## Newly corrected or clarified task fields

These are flagged in `manifest.json` under `decisions` and
`taskWordingClarification`. None of them silently changes the recorded answer
fragment.

- 114: the empty-pattern policy is not stated. Fixed to `0`, matching
  `String.indexOf`.
- 119: the prompt asks for a count key but defines no key encoding. Defined as
  letter-plus-count pairs, and the legacy `aet` lookup is updated to `keyOf`.
- 120: the plan assumes at least three unique pages. The fixed fixture is pinned
  and the fewer-than-three policy is made explicit.
- 111: the digit-only policy makes a digit-free string return true. Recorded as a
  consequence, with fixtures that discriminate.

## Verification performed

`python build_batch_b.py` — writes ten cases and `manifest.json`. All ten
anchors matched exactly once.

`python validate_batch_b.py` — 362 checks, all passed:
- Case set matches the assigned IDs. No duplicate `caseId` or `topicId`.
- Each declared path is safe, relative, LF-normalized and matches its case ID.
- No unexpected extra `Main.java` on disk.
- Assembly ops reproduce each source file exactly.
- `sourceSha256`, primary-source hash, task hash and field hashes bind to the
  inventory.
- Recorded answer fragment, anchor line and insertion plan match the inventory.
- The require helper is present and every source is ASCII-only.
- `System.out.println` call count equals the expected stdout line count in every
  case, so no printed line is unaccounted for.
- Execution fields are honestly `UNRUN`; no case claims Java validity or an
  applied core change.
- Live core files still match the recorded hashes. No source drift observed.
- Frozen v1 is byte-identical, and frozen batch A matches the repaired actual A
  bytes recorded by the D1-D4 refresh described below.
- The frozen batch A guard set is the A manifest plus all ten A case sources, and
  the refresh context is recorded and checked.

`python selftest_validate_batch_b.py` — clean copy plus 15 negative controls:
duplicate `caseId`, missing case file, malformed path, case source drift, CRLF
source, assembly mismatch, recorded core hash drift, frozen v1 change, frozen
batch A change, extra case file, expected-stdout line-count mismatch, base
inventory drift, missing require helper, applied-to-core claim, frozen A refresh
context drift. All were detected.

## Frozen batch A guard refresh (authorized D1-D4)

Batch A is p3-owned and was not edited here. The authorized D1-D4 repairs changed
A's `manifest.json` and the case sources for 001, 101 and 104. A later batch A
pass changed the manifest and case 101 again. Each time, this batch's frozen
batch A guards failed against the repaired actual A. The guards were refreshed to
only the latest stable A state, whose validator reported 306 checks and passed.

What was done, and only this:

1. Ran batch A's own validator: at the latest stable batch A state it reported
   306 checks and `ALL INTEGRITY CHECKS PASSED`.
2. Read the authored literal statements to confirm the repairs before trusting the
   bytes: 001 contains the standalone `System.out.println("你的名字");`, 101
   contains the standalone `System.out.println(joined.intern() == literal);`, and
   104 prints characters with `new String(Character.toChars(cp))` with the emoji
   as the first expected stdout line plus a separate decimal code point check.
3. Refreshed the recorded frozen batch A bytes in `build_batch_b.py` generation and
   in `manifest.json` to the repaired actual A bytes.
4. Added `frozenBatchAContext` recording the refresh: A validator check count and
   result, the repaired case ids 001/101/104, the manifest repair, and that UNRUN
   is unchanged.
5. Added validator checks for that context and a negative control that proves the
   context guard is live.

The guard was not weakened and not removed. Every A case source is still
byte-frozen, the guard set is still the A manifest plus all ten A cases, and a
mismatch is still an error. Batch B's own ten case sources were re-derived and
are byte-identical to before the refresh. Nothing was staged, committed or
pushed, and no batch B compile, runtime or OHOS field changed: all stay `UNRUN`.

## Honest limits

- This proves assembly and hash integrity only. It does not prove the Java
  compiles, runs, or produces the listed stdout.
- Every compile, runtime and OHOS field is `UNRUN`. Host execution, if later
  added, does not establish OHOS behavior.
- Expected stdout was authored by reading source. It is a prediction, not a
  captured result. A run must confirm it.
- Two cases leave now-unused imports (114 `ArrayList`/`List`, 119 `Arrays`).
  Unused imports are legal Java and do not change stdout.
- Core asset and authoring hashes were observed at authoring time. Later edits
  by other owners require a fresh validator run.

## Scope note

The request named "the remaining 95" and listed ten IDs. Batch B covers exactly
the ten listed IDs, matching batch A's pattern of ten cases per batch. The other
85 IDs remain unassigned and untouched.

## Provenance

Authoritative inventory:
`research/java-exercise-remaining-contexts-20261024.json`, sha256
`d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d` (also
`baseInventorySha256` in `manifest.json`).

Recorded core file hashes at authoring time are in `manifest.json`
`coreSourceFiles`. All matched the inventory snapshot.
