# Java exercise v2: source-ready corrections for 147, 171, 181

Status: `SOURCE_READY_UNRUN`.

This directory holds source-only corrections and standalone Java 17 assembly
cases for three confirmed exercise defects. It records minimal task-field
replacements and a replayable assembly manifest. It runs no Java, Dart, SDK,
WSL, build or device command. Every compile, runtime and OHOS gate is `UNRUN`.

## Files

| File | Purpose |
| --- | --- |
| `prepare_v2.py` | Reads the shared core checkout, verifies recorded guards, writes the fixtures and manifests. |
| `validate_assembly.py` | Read-only re-verification of guards, assembly replay, minimal fields and controlled Chinese. |
| `corrections.json` | Old field/hash guards, minimal field replacements and corrected task objects. |
| `manifest.json` | Assembly steps, assertions, expected stdout, source hashes and `UNRUN` gates. |
| `java-exercise-v2-147/Main.java` | Complete transformed program for topic 147. |
| `java-exercise-v2-171/Main.java` | Complete transformed program for topic 171. |
| `java-exercise-v2-181/Main.java` | Complete transformed program for topic 181. |
| `java-exercise-v2-171-negative/Main.java` | Real negative control: the old three `putInt` writes into `allocate(10)` throw `BufferOverflowException` before flip. |
| `chinese-fields.txt` | Extracted new Chinese prompt/hint text for the linter. |

## Corrections

### 147 mapMulti odd squares

- Defect: the prompt did not name an observable input; the answer uses
  `value % 2 == 1`, which drops negative odd values.
- Fix: revise the prompt to ask `List.of(-3, -2, -1, 0, 1)`, and replace the
  answer predicate with `value % 2 != 0`.
- Scope: the original primary program is unchanged. The fixture appends the
  exercise after the primary output, and the correction records guarded task
  field changes only.
- Fixture: `[-3, -2, -1, 0, 1]` maps to `[9, 1, 1]`.
- Expected stdout: the four primary lines, then `squares=[9, 1, 1]` and
  `exercise147=OK`.

### 171 ten-byte view region

- Defect: changing the capacity to 10 overflows three `putInt` writes.
- Fix: rewrite the prompt, hint and answer for a coherent 10-byte region.
- Fixture: write two ints and two filler bytes, then flip and view.
- Observables: the prompt and answer agree on `position=10`, `remaining=10`,
  `viewLimit=2`, `firstTwo=7,9`, and two filler bytes outside the view.
- Negative control: `java-exercise-v2-171-negative` asserts that a third
  `putInt` into `allocate(10)` throws `BufferOverflowException` before flip,
  the failed write does not advance position, and the limit stays 10.
- Expected stdout: `big=01020304`, `little=04030201`, `position=10`,
  `remaining=10`, `viewLimit=2`, `firstTwo=7,9`, `tail=0,0`,
  then `exercise171=OK`. The negative control prints
  `overflow=BufferOverflowException`, `positionAtThrow=8`, and
  `exercise171negative=OK`.

### 181 spaced hex helper

- Defect: the answer contains unresolved `builder.append(...)`.
- Fix: rewrite the prompt, hint and answer for a concrete `toHexSpaced` helper.
- Fixture: add the helper and keep the compact `toHex`/`fromHex` round trip.
- Assertions: empty input, leading-zero byte `00`, negative byte `ff`,
  `QFLI` as `51 46 4c 49`, no edge spaces, and compact round trip.
- Expected stdout: the primary lines, then `exercise181=OK`.

## Validate

```bash
python validate_assembly.py
```

Success prints `SOURCE_READY_UNRUN` with `assemblyReplay`, `hashGuards`,
`minimalFieldReplacements`, `controlledChinese` and `structuralJavaSanity`
`PASS`. It also checks the 171 negative control source and guards. The check
is text-only. It is not a compilation or runtime proof.

## Gates

| Gate | Value |
| --- | --- |
| Java compile | `UNRUN` |
| Java run | `UNRUN` |
| Dart analyze | `UNRUN` |
| OHOS execution | `UNRUN` |

## Boundaries

- Writes stay under `research/java-exercise-v2/`.
- No core source, asset or index write.
- No change to the frozen v1 artifacts.
- Do not treat this candidate as tested until a Java 17 run records real stdout.
