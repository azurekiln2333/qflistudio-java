# Java exercise candidates review — 2026-10-26

Reviewer: Trellis CHECK sub-agent (own report).

Status: `SOURCE_READY_UNRUN` with four actionable defects. None is a compile
proof, because this review ran no Java.

## Scope

- Read-only review of `research/java-exercise-v2` (147, 171, 181) and
  `research/java-exercise-batch-a` (001, 101..106, 108..110).
- Checked: expected stdout, assembly replay, author-answer incorporation,
  defect discrimination, new Chinese fields, modality, manifest claims.
- Ran: pure-Python validators, the Chinese linter, hash and link-free text
  checks. No Java, Dart, SDK, JDK, WSL, build or device command ran.
- No app, core, README or v1 file was edited. No staging or commit.

## Snapshot reviewed

| File | SHA256 |
| --- | --- |
| `java-exercise-v2/manifest.json` | `4efe53857dfb75fa4108835749ea73e269dab55e360e24bd7d22454022ac31f1` |
| `java-exercise-v2/corrections.json` | `ddb0cabf6543e7be4b2ca9c163d89725268ce2dd41d0abe01f10632929c7a1a9` |
| `java-exercise-v2/validate_assembly.py` | `59146652c4e99c2007fbf10d6b117c61bc35f74eaccb02f3679a17467440f69d` |
| `java-exercise-v2/java-exercise-v2-147/Main.java` | `3149d560555ed96a3be02c2d49e2a970d93e49e9bd6b7048e92ec8cca1a70fd8` |
| `java-exercise-v2/java-exercise-v2-171/Main.java` | `c64da50a02e04e53599845ff27cd2dbc31253712b5aa21fe836300a17c49efa3` |
| `java-exercise-v2/java-exercise-v2-181/Main.java` | `ee005f96809793f40284959502cb03baec50c85ee26e3bba34ffe2e258288ba7` |
| `java-exercise-batch-a/manifest.json` | `333df61012e3649a4db22484873b8dd8d6d923f08fd5f05d502203a5bffd70f2` |
| `java-exercise-batch-a/validate_batch_a.py` | `fe1a36d6f7103096a47ba194f5b85c34dab46ef947b1fdfcb5d039724d4929ad` |
| `java-exercise-batch-a/batch-a-report.md` | `8f0d8334c97572fc5c5cd9f70976745783498bd0308f9813b15720a500f62420` |

All ten batch-a case files match their manifest `sourceSha256`. The three v2
fixtures match their manifest `sourceSha256`.

## Mechanical results

| Check | Result |
| --- | --- |
| `python java-exercise-v2/validate_assembly.py` | PASS: assembly replay, hash guards, minimal fields, Chinese, structural sanity; core untouched; all gates UNRUN |
| `python java-exercise-batch-a/validate_batch_a.py` | 243 checks passed |
| `python java-exercise-batch-a/selftest_validate_batch_a.py` | clean baseline plus 9 negative controls detected |
| `python scripts/ste-lint-zh.py java-exercise-v2/chinese-fields.txt` | 0 hard violations, 169 chars |
| `python scripts/ste-lint-zh.py --max-chars 25 java-exercise-v2/chinese-fields.txt` | 0 hard violations |

Both validators are real guards, not self-assertion.

- `validate_assembly.py` reads the live core assets and the frozen inventory,
  checks recorded core hashes, verifies the frozen primary source and task
  hashes, replays every assembly step from the frozen primary to the on-disk
  fixture byte-for-byte plus a trailing newline, enforces that a minimal
  replacement touches only the listed fields, and re-checks core hashes after.
- `validate_batch_a.py` reads `java-exercise-remaining-contexts-20261024.json`
  and live core files, binds source and task hashes to the inventory, and fails
  on drift.
- The selftest proves the batch-a validator detects duplicate ids, missing
  files, malformed paths, source drift, CRLF, assembly mismatch, core hash
  drift, v1 change and an extra case file.

## Verified true

Do not re-check these.

### v2 cases

- 147: fixture `values=[-3,-2,-1,0,1]`, fixed predicate `% 2 != 0`, expected
  `squares=[9, 1, 1]`, embedded control `% 2 == 1` yields `[1]`. Arithmetic
  correct. `-3 % 2 == -1 != 0`, so negative odds are kept.
- 171: `ByteBuffer.allocate(10)`, two `putInt` plus two filler bytes,
  `position()==10` before flip, `remaining()==10` after flip,
  `view.limit()==2`, `firstTwo=7,9`, `tail=0,0`. Absolute `get(8)` and `get(9)`
  are inside the limit. Arithmetic and expected stdout correct.
- 181: `toHexSpaced` uses `(value >>> 4) & 0xF` and `value & 0xF`. Empty gives
  `""`, `{0}` gives `"00"`, `{(byte)0xFF}` gives `"ff"`,
  `toHexSpaced("QFLI")` gives `"51 46 4c 49"`, no edge spaces, and the compact
  `toHex`/`fromHex` round trip still returns `QFLI`. Correct.

### batch-a cases

- 001: first line `你的名字`, then `这一行接着上一行`; `name.length()==4`. Correct.
- 101: identity false before `intern()`, true after, plus `equals`. The runtime
  concatenation `"ja" + "v".concat("a")` is not interned, so identity is false
  before the reassignment. Correct.
- 102: `naturalOrder` gives `[Banana, apple, pear]`; `CASE_INSENSITIVE_ORDER`
  gives `[apple, Banana, pear]`; the replacement sort gives descending length
  `[Banana, apple, pear]`; `compare=-1`. Tie list `["bb","aa","Bb"]` maps to
  `[Bb, aa, bb]`. Correct.
- 103: `Java😀` is 5 code points and 6 UTF-16 units; `charAt(4)==55357`,
  `codePointAt(4)==128512`. The `5` prints before the legacy lines because the
  insertion follows the `mixed` declaration. Correct.
- 104: only the supplementary emoji passes `cp > 0xFFFF`; the decimal reading is
  `128512`; the character reading is `😀`; `broken` is 3 UTF-16 units and 3 code
  points with a dangling high surrogate. Correct as authored. See D3.
- 105: NFD equality of composed and decomposed `café` is true; base-only `cafe`
  is not equal; `same(null, "a")` raises `NullPointerException`. Correct.
- 106: `Locale.ROOT` uppercase gives `ISTANBUL`, Turkish gives `İSTANBUL`,
  `"I".toLowerCase(tr)` gives `ı`, `"ı".toUpperCase(tr)` gives `I`, dotted `i`
  gives `İ` under Turkish. Locale default is set and restored inside main.
  Correct.
- 108: `null` short-circuits; `""` and ASCII spaces are empty; U+2003 and U+3000
  are blank after `strip`; nonblank `x` is not empty. Excluding U+00A0 is
  correct, because `Character.isWhitespace` reports it false. Correct.
- 109: `a,b,,c` splits into four entries with a middle empty field;
  `a,b,,` with `-1` keeps both trailing empties; the default split drops them
  and yields two entries; `size=4`. Correct.
- 110: `a1b22c333` becomes `a#b#c#`; `a12b` becomes `a#b`, not `a##b`; text
  without digits is unchanged; legacy `digits=a#b##c###` comes from the
  per-digit `[0-9]` pattern. Correct and discriminating.

### Chinese fields

The only new Chinese fields are the 171 and 181 prompt and hint. All six pass
the linter at both limits. Manual review: one action per sentence, active
imperative voice, one term per concept (`缓冲区`, `视图`, `填充字节`,
`字节`), no marketing or stock phrases, no vague words, and observation modality
preserved (`观察 viewLimit`, `保留原来的紧凑十六进制编解码`).

## Actionable defects

### D1 — 147 fix is latent in the shipped context (medium)

The v2 change touches only the `answer` field (`changedFieldCount=1`). The
shipped prompt, hint and primary program still use `List.of(1, 2, 3, 4, 5, 6)`.
For every value `1..6`, `% 2 == 1` and `% 2 != 0` return the same result.
A learner who runs the shipped topic cannot observe the fix.

Options:

- Replace the topic program with the assembled fixture, which contains `-3` and
  `-1`.
- Or add one negative odd value to the prompt and code.

Record which one the parent ships, so the fix is observable in the topic itself,
not only in the separate fixture.

### D2 — 171 prompt and answer disagree on scope (medium)

The corrected prompt asks to observe `viewLimit` and the two tail bytes. The
corrected answer prints `position`, `remaining` and `viewLimit`, and never
prints the tail bytes. The answer also prints two values the prompt does not
request.

Fix one side:

- Prompt: `观察 viewLimit。`
- Answer: keep `position` and `remaining` only if the prompt names them.
- Fixture: keep the tail assertions; they are correct.

### D3 — 104 wording defect is still open (medium)

The prompt says 字符 filtering. The shipped answer prints the decimal code point
`128512`, because `System.out.println(int)` prints a number. The manifest
records both readings and defers the wording to the parent. Until the parent
decides, the task remains internally inconsistent.

Fix one side:

- Say `输出码点数值。` in the prompt, keeping the decimal answer.
- Or print the character with
  `System.out.print(new String(Character.toChars(cp)));`.

### D4 — 001 and 101 fixtures do not exercise the literal answer text (low)

The author answers are `System.out.println("你的名字");` (001) and
`System.out.println(joined.intern() == literal);` (101). The fixtures instead
use `String name = "你的名字"; System.out.println(name);` and
`joined = joined.intern();`. Both deviations are recorded in `decisions`, and
the observable stdout is preserved. The exact answer string is therefore not
hash-bound to the fixture, even though `originalAnswerFragment` is recorded.

Fix: add a `solutionFragmentSha256` binding for 001 and 101, or state in the
manifest that these two cases validate the answer's stdout, not its text.

### D5 — 171 has no negative control (low)

147 embeds the old predicate and asserts `[1]`, so it proves discrimination in
the same file. 171 and 181 carry no runnable control. 181's old answer did not
compile, so a control is impossible there. For 171, a control could assert that
three `putInt` writes into `allocate(10)` throw `BufferOverflowException`
before flip, which is exactly the recorded defect. This would strengthen
`no early overflow` without changing the positive expectation.

## Readiness

- v2 and batch-a are internally consistent and hash-bound to the frozen
  inventory. Both validators and the selftest pass.
- No source defect blocks a Java 17 compile check. D1 to D5 are
  correctness-clarity or observability issues for the shipped task fields, not
  assembly breaks.
- Every compile, runtime and OHOS gate stays `UNRUN`. Expected stdout is a
  source reading, not a captured result. A real Java 17 run must confirm it.
- The new Chinese fields pass the controlled-Chinese rules and preserve
  modality.

## Limits

- One review pass over the named files. I did not re-audit other batch IDs or
  the v1 set.
- Structural sanity is brace balance plus expected tokens. It is not a
  compilation or type check.
- I did not verify the claim that `Comparator.comparingInt(String::length)
  .reversed().thenComparing(Comparator.naturalOrder())` compiles without an
  explicit type witness. That needs the Java 17 run.
- Reviewer name and date: 2026-10-26. This report is the only file written.