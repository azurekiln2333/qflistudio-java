# Batch H — source-only Java 17 exercise cases

Scope: IDs 186, 188, 189, 190, 193, 194, 198, 199, 200, 201.
Ten transformed programs, ten manifests entries, one validator, one self-test.
Nothing here was compiled or run. Every compile, runtime and OHOS field is
`UNRUN`.

Author: task sub-agent, under task `10-22-offline-ide-completeness`.
Ownership: this directory only. Batch A, C, E, the V2 tree and the probe tree
belong to other owners and were not touched.

## What this batch proves, and what it does not

It proves assembly integrity and hash binding:

- each case file is reproduced byte for byte by replaying the declared
  `unique-exact-replacement` operations on the exact primary source recorded in
  the frozen inventory.
- every recorded hash matches: the primary source, the task text, the three
  answer/prompt/hint fields, the authoring block, the manifest and the live core
  source files.
- the honest-state flags are all negative: no claimed compile, no claimed run,
  no claimed core change, no claimed cross-batch change.

It does not prove that the Java compiles, that it runs, or that the expected
stdout is what a JVM prints. Those stay `UNRUN`.

## Inputs

- Frozen inventory: `../java-exercise-remaining-contexts-20261024.json`,
  sha256 `d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d`.
- Core source hashes: `assets/tutorials/java.json`,
  `assets/content/tutorials.json`, `tool/java_content/java_topics.dart`,
  `java_topics_collections.dart`, `java_topics_io_time.dart`,
  `java_topics_language.dart`, all read from `D:/MyNewProjects/qfli_studio_core`.
- No JDK source was needed and none was guessed. Nothing was installed.

## Files

- `case_specs.py` — the ten specs: operations, assertions, expected stdout,
  `stdoutFacts`, `exclusivePrints`, decisions, wording clarifications.
- `build_batch_h.py` — replays the operations onto the inventory source and
  writes the case files plus `manifest.json`. It never compiles or runs Java.
- `validate_batch_h.py` — 819 integrity checks.
- `selftest_validate_batch_h.py` — clean baseline plus 25 negative controls.
- `manifest.json` — sha256
  `72730966691cafc751085e1d4b05f25fdbae32f2cdbb65015e0f8ff8475a4d62`.
- `cases/java-exercise-NNN/Main.java` — the ten authored programs.

## Batch shape

Same shape as batch D and batch F: a separate `case_specs.py`, a `__HELPER__`
token substituted with the `require` helper block, and a validator that
re-derives every file from the recorded operations.

Two schema fields are new in this batch:

- `exclusivePrints` — how many pairs of `println` calls are mutually exclusive,
  because they sit in the two arms of one `try`/`catch`. Such a pair can
  contribute only one line, so the print budget is
  `printed <= expected_lines + exclusivePrints`. Cases 198 and 199 declare 3 and
  1. The other eight declare nothing and default to 0.
- `timezoneSensitiveCases` and `externalValueCases` in `requiredExecution` —
  recorded caveats that a run must handle, with a note for each.

The label-order check in this batch runs in the direction the branchy cases
need: the expected labels, after collapsing repeats that a loop produces, must
be a subsequence of the source labels. Batch F's cases had no mutually
exclusive print pairs, so its stricter direction was usable there and is not
usable here.

## Per-case notes

### 186 — HMAC-SHA256 with an empty key
- Anchor: `static byte[] hmac` at primary line 22. Plan: add an explicit empty
  `SecretKeySpec` construction in a `try`/`catch`.
- The refusal is the constructor's `IllegalArgumentException`, not `Mac.init`,
  because the answer names an unchecked type.
- Assertions: the empty key is refused. The message is non-empty. The non-empty
  key still yields 32 bytes. The tag equals the RFC 4231 test case 2 vector. No
  tag is produced on the empty path, so there is no false successful
  authentication.
- The vector `5bdcc146…ec3843` was cross-checked with an independent HMAC-SHA256
  implementation and matches the published RFC 4231 test case 2 value. A Java
  run must still confirm it. Recorded in `externalValueCases`.

### 188 — 32-byte salt with hex rendering
- Anchor: `byte[] salt` at primary line 7. Plan: change the salt length and add
  hex rendering.
- The primary source has no hex renderer, so `toHex` and `hexToBytes` are added,
  as the gap text requires.
- The hex text is printed by length only. Printing the salt itself would make the
  expected stdout non-deterministic.
- The `notAllZero` legacy line stays in the expected stdout but is deliberately
  absent from `stdoutFacts`, and no `require` depends on it, so no random
  property is asserted as certain.
- Changing the salt to 32 bytes while the second draw stays 16 bytes makes the
  legacy `freshSalt` line true by length. The case asserts that consequence
  explicitly instead of relying on a random collision.

### 189 — PBKDF2 with a 128-bit key
- Anchor: `static byte[] deriveWithSalt` at primary line 27. Plan: change the bit
  length in the helper.
- Only one literal changes, from 256 to 128. The algorithm, the iteration count,
  the salt and the `clearPassword` call in the `finally` block are untouched.
- The legacy `hex=` line prints the derived key, so the expected value
  `5ce847a8…603129` was computed with an independent PBKDF2-HMAC-SHA256
  implementation and is asserted. The computation is self-consistent: a 4-byte
  request returns the first 4 bytes of the 16-byte result. A Java run must
  confirm it. Recorded in `externalValueCases`.

### 190 — digest comparison instead of direct comparison
- Anchor: `static boolean constantTimeEquals` at primary line 20. Plan: add a
  `sha256` helper and explicit fixtures.
- `NoSuchAlgorithmException` is checked, so the helper wraps it in
  `IllegalStateException` instead of changing the `main` signature. SHA-256 is
  mandatory on Java 17.
- Assertions: every digest is 32 bytes, including the digest of the shorter
  input. Equal inputs compare equal. A first-position and a last-position
  difference are both still detected.
- The case does not claim that hashing first makes the whole operation constant
  time. The mapping cost still depends on the input length, as the gap text
  states.
- The legacy manual helper is kept so the length guard stays visible beside the
  digest approach.

### 193 — pinning the zip entry time
- Anchor: `static void put` at primary line 30. Plan: create the `ZipEntry`
  locally and set the time before `putNextEntry`.
- The `entry` variable in the answer cannot be the reader's variable, which
  belongs to the reading loop. A local entry is created inside `put`.
- `java.util.Arrays` is not imported in the primary source, so the import is
  added.
- Timezone caveat: the DOS timestamp field has no timezone, so the JDK converts
  the fixed instant with the default timezone. The case asserts byte equality
  only between two archives built in the same run. It prints neither the archive
  bytes nor the archive length, because both depend on JDK version details and
  on extra timestamp fields. Recorded in `timezoneSensitiveCases`.

### 194 — raw deflate with `Inflater(true)`
- Anchor: `static byte[] inflate` at primary line 41. Plan: add a paired
  raw-deflate fixture and a `nowrap` branch.
- The primary deflater emits a zlib wrapper, so toggling only the inflater would
  mismatch. A paired raw deflater with `nowrap=true` is added, as the gap text
  requires.
- The mismatch check accepts either an exception or different output, because the
  exception message for a wrapped stream read as raw is not specified.
- No gzip header is handled. The gap text marks gzip payload extraction as
  optional, so the case uses only the raw deflate pair.

### 198 — `maxbytes=64` on the object filter
- Anchor: `static Object read` at primary line 57. Plan: install the specified
  filter with a callback-triggering oversize fixture.
- A `Bulk` fixture with a 4096-byte array is added, because the existing `Safe`
  object may already exceed 64 bytes, which would make the allowed case
  ambiguous.
- The rejection is isolated: the same bytes pass a roomy cap
  (`maxbytes=1000000`) and fail the 64-byte cap, so the cause is `maxbytes` and
  not the class pattern.
- The class pattern `Main$*` keeps its intent, because every serialized class is
  a nested class of `Main`.
- The gap text says `maxbytes` is enforced at filter checkpoints and that the
  total archive length alone does not prove a strict whole-stream cap. The case
  asserts only the observed rejection and its isolated cause.

### 199 — record with an added component
- Anchor: `record User` at primary line 9. Plan: add the `email` component and
  keep `implements Serializable`.
- The answer skeleton omits the marker and the body. The case keeps both, as the
  gap text requires, and updates every construction of `User` so the readback
  cast and the accessor calls stay coherent.
- The `restored=` line prints the record `toString`, which the JDK derives from
  the components. Its exact text is asserted, so a component rename would be
  caught.

### 200 — serialization contract with an added field
- Anchor: `static class WithoutUid` at primary line 13. Plan: add the field to a
  separate variant source.
- The field is added exactly as the answer states.
- **Honest gap, not met.** The inventory requires the assertion that the default
  serial version UID *changes*. A single-file case cannot prove it: the gap text
  itself requires isolated compilations or loaders, and one `Main` class cannot
  provide them. Comparing two nested classes would fail too, because the class
  name is part of the computed UID, so two differently named classes differ
  regardless of their fields.
- The case therefore asserts the causes it can observe: the added field appears
  in the descriptor, the field count grows to 3, the explicit UID stays 42, and
  the computed UID is non-zero and stable. The report records the missing
  assertion instead of claiming it.

### 201 — named capture groups
- Anchor: `public static void main` at primary line 5. Plan: add the named date
  pattern and a checked `find`.
- The three groups are renamed and the numbered reads are kept, so the legacy
  lines still print 2024, 10 and 22.
- The regex escapes in the inventory are already decoded for Java source, so the
  literal is copied as recorded. The anchor carries two backslashes per group,
  and the spec file keeps them with a raw string.
- The no-match branch asserts that reading a named group before a successful
  match throws `IllegalStateException`. That is the documented `Matcher` state
  rule, not a timing or platform fact.
- The `kv` offsets are 0 and 10, because the semicolon sits at index 9.

## Commands and results

```
python build_batch_h.py
python validate_batch_h.py          # 819 checks, all passed
python selftest_validate_batch_h.py # clean copy plus 25 negative controls
```

The 25 controls: duplicate `caseId`, missing case file, malformed path, case
source drift, CRLF source, assembly mismatch, core hash drift, extra case file,
println overflow, print label order, base inventory drift, missing `require`
helper, applied-to-core claim, applied-to-other-batches claim, missing
`stdoutModel`, cross-batch guard added, frozen batch F guard added, cross-batch
dependency declared, inventory required-assertion drift, filesystem case list
drift, timezone case list drift, external value case list drift, wrong expected
stdout value, stdout fact value drift, exclusive print budget tampered. All were
detected.

The last three of those matter most for this batch. A wrong expected value
(`bytes=16` instead of `bytes=32`) is rejected by comparing the separately
recorded `stdoutFacts` value against the expected line, so the check is not a
label-only comparison. Tampering `exclusivePrints` on case 198 from 3 to 0 is
rejected, because the print budget then undershoots.

## Honest limits

- Assembly and hash integrity only. No compile, no run, no captured stdout.
- Expected stdout is a prediction from reading the source.
- Cases 186 and 189 assert cryptographic values computed by an independent
  implementation. A Java run must confirm both.
- Case 193 depends on the default timezone for the stored DOS time. The case
  asserts equality only inside one run.
- Case 200 records one unmet inventory assertion. It is not claimed as done.
- Host execution, if later added, would not establish OHOS behavior.

## 中文摘要

本批新增十个用例。
编号是 186、188、189、190、193、194、198、199、200、201。
每个用例只做说明要求的动作。
本批共做 819 项检查。
检查全部通过。
自测含 25 个反例控件。
全部控件都报错。
所有编译与运行字段保持 UNRUN。
186 与 189 打印密码学数值。
两个数值由独立实现算出。
186 的数值与 RFC 4231 测试用例 2 一致。
运行后必须再确认这两个数值。
200 有一项要求无法在单文件内证明。
该项要求是默认序列化编号会改变。
用例改为断言可观察的原因。
报告把该项记为未满足。
193 的归档时间依赖默认时区。
用例只比较同一次运行内的两个归档。
其他批次的文件没有改动。
