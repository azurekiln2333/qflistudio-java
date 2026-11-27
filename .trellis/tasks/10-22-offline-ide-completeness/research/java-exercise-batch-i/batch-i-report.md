# Java exercise batch-i

Batch-i is the third source-ready batch. It covers the 12 remaining inventory
topics: 203, 205, 206, 208, 209, 210, 212, 219, 227, 232, 240, 267.

## Status

- Candidate status: `SOURCE_READY_UNRUN`.
- Gates: Java compile `UNRUN`, runtime `UNRUN`, OHOS `UNRUN`.
- No Java, Dart, SDK, JVM, WSL, build or device command ran for this batch.
- Source readiness is not compile, runtime or cleanup proof.
- Java execution stays blocked until a named host grant.

## Method

Each case keeps the original primary program unchanged. The builder adds:

1. one `require(boolean, String)` helper after `public class Main {`.
2. topic-local class or method inserts where the exercise needs them.
3. the exercise block before the closing brace of `main`.

`build_batch_i.py` reads the frozen inventory `_sources.json` read-only. It
rebuilds every source from the recorded primary text and refuses any hash drift
on the primary source, the original task, the task fields or the three core
guard files.

The exercise uses `~` as a backslash placeholder in the spec chunks. JSON needs
no escaping, and the builder converts each `~` to a backslash.

## Cases

| Topic | Case | Source sha256 (12) | Expected stdout lines | Assertions |
| --- | --- | --- | --- | --- |
| 203 | java-exercise-203 | 7d0a5b0f6b00 | 11 | 3 |
| 205 | java-exercise-205 | d8a16d8c3022 | 11 | 3 |
| 206 | java-exercise-206 | 048372f5ce45 | 11 | 2 |
| 208 | java-exercise-208 | 73f99d602e55 | 11 | 2 |
| 209 | java-exercise-209 | 07cb4ae8c6fb | 12 | 4 |
| 210 | java-exercise-210 | 8b40122e697b | 9 | 3 |
| 212 | java-exercise-212 | 24ebdde331f5 | 11 | 3 |
| 219 | java-exercise-219 | 1bd871227d3f | 12 | 3 |
| 227 | java-exercise-227 | 5c56a08a55b2 | 4 | 4 |
| 232 | java-exercise-232 | 968c0ce674a3 | 6 | 3 |
| 240 | java-exercise-240 | e883ec0601ff | 6 | 3 |
| 267 | java-exercise-267 | 10bdef8f8784 | 8 | 8 |

Total expected stdout lines: 112.

Exercise intent per topic:

- 203: keep three-letter uppercase units, reject lowercase, record the
  two-letter versus longer-word boundary gap.
- 205: escape the dot in `split`, show the wildcard literal trap.
- 206: combine `MULTILINE` with `DOTALL`, show the newline cross needs dotall.
- 208: `Duration` hours over a 1696 hour span, reversed sign.
- 209: count Mondays in 2024 and 2023 with `datesUntil`, end is exclusive.
- 210: `withLaterOffsetAtOverlap` on the 2024-11-03 overlap, offsets differ.
- 212: last weekday of a month, weekend backs to Friday, leap February.
- 219: exact `BigDecimal` zero and its scale-sensitive equality.
- 227: level-descending then score-ascending comparator, level dominates.
- 232: `maxOf` over a new `LengthName`, longest wins, tie keeps first.
- 240: empty name returns `hello unknown`, normal name retained.
- 267: `descending()` yields 4, 3, 2, second iteration independent.

## Pure validation

`validate_batch_i.py` checks, with no execution:

- gate and status fields, `javaAllocation` null, frozen `javacArgs`.
- case and topic coverage, inventory digest, live core head.
- primary, task, field and core hashes against the live core.
- assembly replay from the recorded primary reproduces the case source.
- case file equals source plus one newline, source and stdout hashes.
- adaptation, assertions, anchors and required assertions present.
- structure: one `class Main`, balanced braces, one `require`, no `System.exit`,
  no leftover `~` placeholder.
- regex guards for 205 `.`, 203 lookahead and 206 newline plus dotall.
- combined manifest and case digest.

`selftest_validate_batch_i.py` proves the validator rejects 47 defects,
including every gate flip, forged hash and digest, dropped assertion and core
drift. All controls pass.

## Independent review repairs

An independent review found five case defects and one probe gap. All six are
repaired in this candidate.

| Topic | Defect | Repair |
| --- | --- | --- |
| 209 | Expected stdout said `totalDays=1461`, but the program prints 1462 | Fixture corrected, stdout guard added |
| 203 | The lowercase control built a different pattern and ran it on uppercase input | The control now runs `p203` on `7 usd` |
| 232 | The prompt asked for a `Weight` subclass, but `Weight` is `final` | Guarded prompt repair to `LengthName 类`, plus an empty-list observation |
| 206 | The prompt said two lines, but the answer input is three lines | Guarded prompt repair to `三行文本` |
| 267 | An `int` cursor from `end - 1` overflows at `MIN_VALUE` | Rewritten with a `long` cursor and a done flag, plus boundary controls |
| probe | `input_snapshot` never compared the inventory or corrections to frozen values | Readiness binds both digests and the probe refuses drift |

The three guarded task repairs live in `_repairs.json` and are recorded as
`candidateTaskRepairs` in the manifest. No catalog field was edited.

## Integrity

- `_sources.json` sha256: `05075207060f4a78eecba48b3eb96de4d23f5901e4f1c907c282fe3fe83daed6`.
- `manifest.json` sha256: `30ad9d9f178ef5cb9d7e9e18f63d4ce87d8f0d9515f71d2871d3ef694c2e841a`.
- Core head: `2f9039a3ba95449679b17257b0313c1ee3644a2c`.
- Core guard files stay unchanged, the builder refuses any drift.

## Remaining gates

Java results stay `UNRUN`. A later named host grant must compile with
`--release 17 -encoding UTF-8 -proc:none`, run under the bounded supervisor,
compare stdout byte-exact, and confirm descendant cleanup before any `PASS`.

## Non-goals

No core, app, README, runner, v1, batch-a, v2 or probe file was modified. No
staging or commit happened. `research/` stays gitignored.