# Java exercise probe: compact report

- Task: `.trellis/tasks/10-22-offline-ide-completeness`
- Owner: `research/java-exercise-v2/` and `research/java-exercise-probe/` only
- Status: `FROZEN_UNRUN`
- Execution: none. No JDK, SDK, WSL, build, device or grant use.
- All Java 17 and OHOS gates: `UNRUN`.

## Reviewed v2 corrections applied

### 147

- Prompt now asks `List.of(-3, -2, -1, 0, 1)`, keeps odd values, and squares
  them. Per reviewer N3, it does not spell the predicate or the expected list.
- The answer keeps `% 2 != 0`, the fixture still asserts `[9, 1, 1]` and is
  byte-identical to the previously proven fixture.
- The original primary program is unchanged. The fixture appends the exercise
  after the four primary output lines.
- The correction records guarded task-field changes only (`prompt`, `answer`),
  not a broad primary replacement.
- Expected stdout: four primary lines, then `squares=[9, 1, 1]` and
  `exercise147=OK`.

### 171

- Prompt and answer agree on `position=10`, `remaining=10`, `viewLimit=2`,
  `firstTwo=7,9`, and two filler bytes outside the view.
- The answer prints and observes `firstTwo` and `tail`.
- New real Java negative control `java-exercise-v2-171-negative` asserts that a
  third `putInt` into `allocate(10)` throws `BufferOverflowException` before
  flip, the failed write does not advance position, and the limit stays 10.
- Positive assertions are preserved.

### 181

- Unchanged from the reviewed source-ready state.

### Chinese and gates

- New prompt sentences are `<= 25`, hint sentences `<= 40`.
- `ste-lint-zh.py` reports 0 hard violations on `chinese-fields.txt`.
- `validate_assembly.py` prints `SOURCE_READY_UNRUN` with assembly replay, hash
  guards, minimal replacements, controlled Chinese and structural sanity `PASS`.
- Compile, runtime and OHOS stay `UNRUN`.

## v2 artifact hashes (SHA-256)

| File | SHA-256 |
| --- | --- |
| `manifest.json` | `586f9262a005789ab93a9d3b33c12d46e246eb48a68e24b77830d630557b2968` |
| `corrections.json` | `fe91b0e5af51c0f00b3a46677403f9674fa45546b6394208cbde7c1869635143` |
| `java-exercise-v2-147/Main.java` | `a426876a603503eb5dd1e15e6a2f31c3ffa9c7eb2299937d5c0976591f16bdfa` |
| `java-exercise-v2-171/Main.java` | `c64da50a02e04e53599845ff27cd2dbc31253712b5aa21fe836300a17c49efa3` |
| `java-exercise-v2-181/Main.java` | `ee005f96809793f40284959502cb03baec50c85ee26e3bba34ffe2e258288ba7` |
| `java-exercise-v2-171-negative/Main.java` | `23c133d2106f5016a813032e5e74bcb12b49064ffc681bf083d0e155fcab65a3` |
| `validate_assembly.py` | `69887de4b6e2dd25ae412006521620eeec74ee7eb13d16ed29f9ee7906bc8bdf` |
| `prepare_v2.py` | `3780a8c5291ae9a5061b113585fdda64a67622221d19e7b62639b5d4d41933f9` |

## Probe artifact hashes (SHA-256)

| File | SHA-256 |
| --- | --- |
| `build_readiness.py` | `f391342e4f7daa6aa4b7bce1e2e4cf934a1d7bd756146610cc68eb0e9052459d` |
| `run_java_exercise_probe.py` | `454080db3076b1ad7a426fc242fbea60bd274db026bdbbbb7667751f71454778` |
| `test_probe_controls.py` | `0124ae6c851c95c9422040fc0e2bca1cf18b7e93ee50ffd41482624cd23cb115` |
| `readiness.json` | `7cbb4591d09fef06802e7d5e4ed3084c960890aa45f6be72042274ce18c7d10f` |

Readiness: status `FROZEN_UNRUN`, digest
`54ed921f99f35edaee9b0e192a0d5c24211233f7cb29b310c1a0aa6b891b205c`,
14 cases (13 positive, 1 negative control).

## Refreeze state

- Historical host runner hash: `8d24ed70...`.
- Final host runner hash: `08b718a3...`.
- Root retired the earlier global grant after the previous runner published a
  premature RELEASE.
- `refreeze.required = false`, `refreeze.blockedUntil = null`.
- Readiness is frozen at `54ed921f...` against batch A `c93745f1...`, v2
  `586f9262...`, host `08b718a3...` and the unchanged helpers.
- The probe still refuses any changed readiness, manifest, source, helper or
  core file, and any stale `--frozen-readiness-digest`.

## Input refusal

The probe refuses:

- a changed readiness self-digest or a mismatch with
  `--frozen-readiness-digest`.
- a changed batch manifest, v2 corrections, source, helper, core file or frozen
  v1 manifest.
- a changed inventory or v2 corrections digest against the frozen `inputs`
  binding, including a one-newline edit.
- superseded v2 manifests `4efe5385...` and `bba1d01c...`, and corrections
  `ddb0cabf...` and `5cb6e5f3...`.
- any readiness that is not `FROZEN_UNRUN`.

## Pure controls

`python test_probe_controls.py` -> 94 checks, 0 failed, no Java or WSL.

Covered: wrong Java/Javac version, nonzero exit, signalled process, timeout,
incomplete capture, stdout mismatch, unexpected stderr, stale readiness digest,
stale source hash, task drift, old-manifest refusal, refreeze refusal, missing
cleanup `HOLD`, assembly replay mismatch, the 171 negative control, the frozen
inventory and corrections binding with one-newline drift, and the AST
safety contract (no `start_new_session=True`, no `shell=True`, no fork/setsid,
reuses the frozen helpers).

## Honest limits

- Source readiness is not compilation, runtime or cleanup proof.
- The cleanup logic is exercised only by pure controls and fake records.
- Host execution does not establish OHOS behavior.
- Do not edit the host runner or the frozen helper while readiness is bound.
- No case is tested until a named host grant records real stdout.

## Next gates

1. Root reviews the reviewed v2 source and the probe source.
2. Host-publication-v2 review completed, runner final at `08b718a3...`.
3. Readiness frozen at `54ed921f...`.
4. A later named host grant runs the probe under the outer GNU `timeout`.
5. A separate OHOS grant validates the same cases on device.