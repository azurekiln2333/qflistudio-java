# Java exercise batch A — authored contextual cases

- Scope: internal, source-only, task `.trellis/tasks/10-22-offline-ide-completeness`.
- Owner: exclusive NEW files under `research/java-exercise-batch-a/`.
- IDs: 001, 101, 102, 103, 104, 105, 106, 108, 109, 110 (10 of the remaining 95).
- Status: transformed complete Java 17 programs and expected stdout authored.
  Compile, runtime and OHOS are **UNRUN**. Nothing was compiled or executed.
- No app/core/README/v1/v2 file was edited. No staging, commit or push.

## What was produced

| File | Purpose |
| --- | --- |
| `manifest.json` | Per-case source, hashes, anchors, assembly ops, assertions, expected stdout. |
| `cases/java-exercise-NNN/Main.java` | Ten complete transformed Java 17 programs. |
| `build_batch_a.py` | Authoring script. Applies declared ops to the recorded primary source. |
| `validate_batch_a.py` | Assembly/hash integrity validator. Pure Python, no Java. |
| `selftest_validate_batch_a.py` | Negative controls proving the validator detects defects. |
| `batch-a-report.md` | This report. |

## Method

Each case starts from the exact primary source recorded in
`java-exercise-remaining-contexts-20261024.json`, applies declared
`unique-exact-replacement` operations, and adds a `require` helper plus
explicit checks. The assembly is recorded, so the file bytes can be
re-derived and verified. This is not a textual patch to core.

Hash contract:
- File and source hashes use the exact UTF-8 bytes.
- Primary-source and field hashes use the exact decoded string bytes.
- Task hash uses sorted-key compact JSON with `ensure_ascii=false`.

## Cases and discriminating assertions

### 001 — replace the first println with the name
- Anchor: `Hello, Java!` at primary line 3. Plan: replace the first println.
- Decision: the two other original lines stay, so only the first println is replaced.
- Candidate correction: the exact answer statement `System.out.println("你的名字");` is a
  standalone line in the fixture, not a variable-based rewrite.
- Reviewer N4: the fixture records `solutionFragment`, its SHA-256, and a
  `solutionFragmentInSource` flag that the validator recomputes from the bytes.
- Assertions: the name is four code units; the printed literal is not the
  original greeting.
- Expected stdout:
  ```
  你的名字
  这一行接着上一行
  ```

### 101 — String interning identity
- Anchor: `String joined` at primary line 14. Plan: insert after the declaration.
- Reviewer N1: the earlier `joined = joined.intern()` reassignment fabricated
  state and flipped the legacy `joinedEq` line to true. The reassignment is
  removed.
- The exact answer statement `System.out.println(joined.intern() == literal);`
  runs on the non-interned reference and prints true.
- Assertions: identity false before intern; the answer prints true; the intern
  call does not change the `joined` reference, so the legacy `joinedEq` line
  stays false.
- Expected stdout: eight lines; `true` then `joinedEq=false` at the end.

### 102 — length-descending sort with natural tie
- Anchor: `words.sort(Comparator.comparingInt` at primary line 12. Plan: replace the sort.
- Assertions: descending lengths Banana, apple, pear; equal lengths fall back to
  case-sensitive natural order `Bb, aa, bb`; empty list stays empty.
- Expected stdout: `byLength=[Banana, apple, pear]` and unchanged legacy lines.

### 103 — Unicode code points versus UTF-16 units
- Anchor: `String mixed` at primary line 4. Plan: append after the declaration.
- Assertions: `Java😀` is 5 code points and 6 UTF-16 units; the emoji alone is
  1 code point; empty is 0.
- Expected stdout: `5` first, then the legacy demonstrations.

### 104 — supplementary characters (candidate repair in the fixture)
- Anchor: `String text` at primary line 7. Plan: add the filter after the declaration.
- Candidate task repair: the original answer printed the decimal code point. Root
  decided the exercise must output characters, matching the original prompt.
  - Candidate prompt (split, 22 chars at the 25 limit):`把 text 中码点大于 U+FFFF 的字符过滤出来。打印这些字符。`
  - Candidate hint: use `codePoints().filter(cp -> cp > 0xFFFF)` and print with
    `new String(Character.toChars(cp))`.
  - Candidate answer:
    `text.codePoints().filter(cp -> cp > 0xFFFF).forEach(cp -> System.out.print(new String(Character.toChars(cp))));`
- The fixture runs that exact solution inside `capture` and asserts the printed
  value equals the emoji character. The decimal value 128512 is checked
  separately under the name `decimalCodepoint`.
- Assertions: the printed output is the supplementary character; the decimal
  value is 128512; only the supplementary emoji passes `cp > 0xFFFF`.
- Expected stdout: `😀` first, then the legacy lines including `reversed=😀中a`.
- Chinese record: `candidate-corrections-zh.md`.

### 105 — NFD equality method
- Anchor: `public static void main` at primary line 4. Plan: add the method at
  class level, not nested in `main`.
- Null policy: defined explicitly. A null argument raises `NullPointerException`.
- Assertions: composed/decomposed café are NFD equal; a base-only string is not;
  null is rejected.
- Expected stdout: unchanged legacy six lines.

### 106 — Locale.ROOT uppercase under a Turkish default
- Anchor: `public static void main` at primary line 4. Plan: add `raw` and the answer.
- Decision: set and restore the default locale inside `main`, so legacy
  explicit-locale output is unchanged.
- Assertions: ROOT gives `ISTANBUL` under a Turkish default; Turkish default
  differs; empty stays empty; dotted `i` maps to `I` under ROOT and to dotted
  capital `İ` under Turkish.
- Expected stdout: unchanged legacy five lines.

### 108 — null and blank short circuit
- Anchor: `String padded` at primary line 3. Plan: add a nullable fixture and the statement.
- Assertions: null short-circuits; empty and ASCII spaces are empty; U+2003 and
  U+3000 are blank after `strip`; a nonblank input is not empty.
- Decision: no-break space U+00A0 is excluded, because `Character.isWhitespace`
  reports it false. Unicode fixtures use Java escapes so the file stays ASCII.
- Expected stdout: unchanged legacy seven lines.

### 109 — split with a negative limit
- Anchor: `List<String> parts` at primary line 15. Plan: replace the declaration,
  not append a duplicate.
- Decision: `List<String> parts` becomes `String[] parts`, and `parts.size()`
  becomes `parts.length`.
- Assertions: `a,b,,c` splits into four entries with the middle empty field; a
  negative limit retains both trailing empties of `a,b,,`; the default split
  drops trailing empties and yields two entries.
- Expected stdout: unchanged legacy six lines, with `size=4` last.

### 110 — masking runs of digits
- Anchor: `String raw` at primary line 3. Plan: insert the answer and print or assert.
- Decision: assert only, so the legacy stdout is unchanged.
- Assertions: `a1b22c333` becomes `a#b#c#`; `a12b` becomes `a#b` and not `a##b`;
  text without digits is unchanged.
- Expected stdout: unchanged legacy six lines, with `digits=a#b##c###` first.

## Integrity results

`python validate_batch_a.py` — 306 checks, all passed:
- Case set matches the assigned IDs. No duplicate `caseId` or `topicId`.
- Each declared path is safe, relative, LF-normalized and matches its case ID.
- No unexpected extra `Main.java` on disk.
- Assembly ops reproduce each source file exactly.
- `sourceSha256`, primary-source hash, task hash and field hashes bind to the inventory.
- Expected stdout is declared and newline-terminated; assertions and anchors are present.
- Live core files still match the recorded hashes. No source drift observed.
- Frozen v1 (13 topics / 14 cases) is byte-identical.

`python selftest_validate_batch_a.py` — clean baseline plus 17 negative controls:
duplicate `caseId`, missing case file, malformed path, case source drift, CRLF
source, assembly mismatch, recorded core hash drift, frozen v1 change, extra case
file, correction marked applied to core, candidate answer printing decimal,
decimal expected stdout, missing corrections document, replaced answer fragment,
null solution fragment, fragment hash mismatch, and source losing the answer.
All were detected.

## Honest limits

- This proves assembly and hash integrity only. It does not prove the Java
  compiles, runs, or produces the listed stdout.
- Every compile, runtime and OHOS field is `UNRUN`. Host execution, if later
  added, does not establish OHOS behavior.
- Expected stdout was authored by reading source. It is a prediction, not a
  captured result. A run must confirm it.
- Core asset and authoring hashes were observed at authoring time. Later edits
  by other owners require a fresh run of the validator.
- The 001, 101 and 104 corrections are candidate task repairs in this research
  folder. They are not applied to core, and `appliedToCore` is false.

## Provenance

Authoritative inventory:
`research/java-exercise-remaining-contexts-20261024.json`, sha256
`d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d` (also
`baseInventorySha256` in `manifest.json`).

Recorded core file hashes at authoring time are in `manifest.json`
`coreSourceFiles`. All matched the inventory snapshot.