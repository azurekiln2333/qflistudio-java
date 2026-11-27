# Java batch-i independent review, 2026-10-26

Independent source review of the batch-i candidate, the batch-i task fields and
the Java exercise probe input binding.

This is a reading and arithmetic result. It is not a compile result and not a
run result. No JVM, no `javac`, no SDK, no WSL, no build, no device ran.

## Status

- Batch-i candidate: `SOURCE_READY_UNRUN`.
- Gates: Java compile `UNRUN`, runtime `UNRUN`, OHOS `UNRUN`.
- Probe readiness: `FROZEN_UNRUN`.
- Probe readiness digest: `54ed921f99f35edaee9b0e192a0d5c24211233f7cb29b310c1a0aa6b891b205c`.
- Every `executionStatus`, `actualStdout`, `actualCompileExit` and
  `actualRuntimeExit` field stays at its initial value.

## Findings and repairs

| # | Topic | Defect | Repair |
| --- | --- | --- | --- |
| 1 | 209 | Expected stdout said `totalDays=1461`. The program prints 1462 | Corrected the fixture to `totalDays=1462`, added a stdout guard |
| 2 | 203 | The lowercase control compiled a different pattern and ran it on the uppercase fixture | The control now runs the answer pattern on `7 usd` |
| 3 | 232 | The prompt asks for a `Weight` subclass, but `Weight` is `final` | Guarded prompt repair to `LengthName 类`, plus an empty-list observation |
| 4 | 206 | The prompt says two lines. The answer input `a\nx\nb` is three lines | Guarded prompt repair to `三行文本` |
| 5 | 267 | The descending cursor is an `int` from `end - 1`, which overflows at `MIN_VALUE` | Rewritten with a `long` cursor and a done flag, plus boundary controls |
| 6 | probe | `input_snapshot` observed the inventory and corrections but never compared them to frozen expected values | Readiness now binds both digests, and the probe refuses any drift |

## Detail

### 1. Topic 209 day count

The primary program computes
`ChronoUnit.DAYS.between(LocalDate.of(2020, 2, 29), LocalDate.of(2024, 3, 1))`.

Epoch days:

- `2020-02-29` = 18321,
- `2024-03-01` = 19783,
- difference = 1462.

The candidate fixture said 1461, so the fixture was wrong, not the program.
`period=P4Y1D` and `totalMonths=48` are correct and unchanged.

### 2. Topic 203 lowercase control

The old control was:

- build `\d+(?=\s[a-z]{3})`, a different pattern,
- run it on `text`, whose units are uppercase.

That proves nothing about the answer pattern. The control now runs the answer
pattern `p203` on `7 usd` and expects no match. The fixture `text` still proves
`100,250`, and `5 AB, 6 ABCD` still proves the two-letter and prefix gap.

### 3. Topic 232 prompt versus `final`

The primary declares `static final class Weight`. A prompt that asks for a
`Weight` subclass cannot be satisfied. The recorded answer already names
`LengthName`, and the runnable case adds an independent
`LengthName implements Comparable<LengthName>`.

Repair: replace `Weight 子类` with `LengthName 类` in the prompt only.

Added observation: `maxOf` starts from `values.get(0)`, so an empty list has no
maximum. The case now asserts that and prints `emptyThrows=true`.

### 4. Topic 206 line count

The answer matches `"a\nx\nb"`, which is three lines. The prompt said two.
Repair: replace `两行文本` with `三行文本` in the prompt only.

The pattern, the flags and the `true` result are unchanged.

### 5. Topic 267 descending cursor

The first candidate used:

- `private int current = end - 1;`
- `return current--;`

Failure modes without any run:

- `Range(MIN_VALUE, MIN_VALUE + 1)`: `current` is `MIN_VALUE`. After the first
  `next()` the decrement wraps to `MAX_VALUE`, and `hasNext()` stays true
  forever.
- `Range(MIN_VALUE, MIN_VALUE)`: `end - 1` wraps to `MAX_VALUE`, so the range
  starts at the largest value instead of being empty.

Repair: a `long cursor` initialised from `(long) end - 1L`, a `done` flag, and
`cursor == start` to close the range. A `long` cannot overflow at those bounds.

New controls in the case:

- `MIN` singleton yields exactly `-2147483648` once,
- `Range(MIN, MIN)` is empty,
- `Range(7, 8)` yields `7`,
- an exhausted iterator reports `hasNext() == false` and throws
  `NoSuchElementException` on `next()`.

The task answer was corrected and bound: original answer hash
`d9cb2edcb58d6da9407166ffc27cbfe364d5424aded32e257592993b44bab039`,
corrected answer hash
`41bd8af0ba80...` recorded in the manifest.

### 6. Probe frozen input binding

Before this change, `input_snapshot` put the inventory and the v2 corrections
file into its snapshot list. Their digests were computed, but never compared to
a frozen expected value. A one-newline edit to either file would pass the
readiness self-digest check.

After this change:

- `readiness.json` records `inputs` with the inventory digest and the v2
  corrections digest,
- `verify_inputs` refuses when a bound digest is absent or differs,
- `input_snapshot` calls `verify_inputs` before any Java launch step.

The readiness also keeps `baseInventorySha256`, and a control proves it equals
the `inputs` entry.

## Guarded task repairs

The manifest now carries `candidateTaskRepairs` bound to `_repairs.json`
(sha256 `c7fb9992ae5de1b604ec7640c47dbd5cc0e09110469a54628967f17145856562`).

Each repair records the original field, its hash, the exact replaced substring,
the corrected field, the corrected hash, a reason, and `require` / `forbid`
tokens. All three repairs keep untouched fields byte-identical.

No catalog field was edited. These are candidate repairs for a later owner.

## Controls

| Suite | Before | After | Result |
| --- | --- | --- | --- |
| `selftest_validate_batch_i.py` | 36 | 47 | 47 controls, 0 failed |
| `test_probe_controls.py` | 85 | 94 | 94 controls, 0 failed |

New batch-i controls cover: the 209 day count regression, the reintroduced 203
lowercase pattern, the reintroduced 267 `int` cursor, the dropped 232 empty-list
observation, and seven repair-guard failures.

New probe controls cover: exact-byte binding, one-newline inventory drift,
one-newline corrections drift, an empty binding, an unobserved input, and two
structural bindings of `input_snapshot`.

All controls are pure Python. The drift controls hash in-memory bytes and write
nothing.

## What is not claimed

- No row is claimed to compile.
- No row is claimed to print its expected stdout.
- The 209 and 267 findings are arithmetic and bound proofs, not run results.
- The repairs are candidates. They are not applied to any catalog.

## 摘要

六处缺陷已分级。
209 的天数改为 1462。
203 用答案正则测小写。
232 的提示改为 LengthName 类。
206 的提示改为三行。
267 改用 long 游标。
探针绑定冻结输入。
全部执行门仍为 UNRUN。

## Provenance

- `java-exercise-batch-i/manifest.json`
  `30ad9d9f178ef5cb9d7e9e18f63d4ce87d8f0d9515f71d2871d3ef694c2e841a`
- `java-exercise-batch-i/_repairs.json`
  `c7fb9992ae5de1b604ec7640c47dbd5cc0e09110469a54628967f17145856562`
- `java-exercise-batch-i/build_batch_i.py`
  `0fbca272b890b7de2625d7fc9fb3bf2a702e9449ddbc3e1a714b0b2a54e76559`
- `java-exercise-batch-i/validate_batch_i.py`
  `14228cea7c3d8736754a6c0b3d187cc5c277f561e9c9df4a72ef5f8cc72c8e96`
- `java-exercise-batch-i/selftest_validate_batch_i.py`
  `2c4719cbdd61e076651577bc2a35c1fc4f96d5c6b339e7abc9410bdbaa70ce58`
- `java-exercise-probe/readiness.json`
  `7cbb4591d09fef06802e7d5e4ed3084c960890aa45f6be72042274ce18c7d10f`
- `java-exercise-probe/build_readiness.py`
  `f391342e4f7daa6aa4b7bce1e2e4cf934a1d7bd756146610cc68eb0e9052459d`
- `java-exercise-probe/run_java_exercise_probe.py`
  `454080db3076b1ad7a426fc242fbea60bd274db026bdbbbb7667751f71454778`
- `java-exercise-probe/test_probe_controls.py`
  `0124ae6c851c95c9422040fc0e2bca1cf18b7e93ee50ffd41482624cd23cb115`
- No product, core, lib, test, tools or README file was edited.
- No staging or commit happened.
