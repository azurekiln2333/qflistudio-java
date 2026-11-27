# Java exercise probe: bounded host runner for 13 cases plus one control

Status: `FROZEN_UNRUN` (source-only, no grant, no execution).

This directory holds a source-only host probe for the 13 prepared contextual
exercise cases (batch A: 10, v2: 3) and the v2 171 negative control. It binds a
frozen readiness digest, refuses superseded inputs, reuses the frozen
process-safety helpers, and reports an honest `HOLD` when cleanup is not
confirmed.

Every Java 17 compile, Java 17 runtime and OHOS gate stays `UNRUN`. Nothing in
this directory was compiled or executed.

## Files

| File | Purpose |
| --- | --- |
| `build_readiness.py` | Read-only against core, batch A and v2. Writes only `readiness.json`. |
| `readiness.json` | Frozen input digest: cases, sources, assembly, expected stdout, helper/core/supervisor identities, frozen `inputs` digests, rejected digests. |
| `run_java_exercise_probe.py` | The bounded probe. Refuses a changed readiness, a changed manifest, a changed source, a drifted frozen input, and the superseded v2 manifests. |
| `test_probe_controls.py` | 94 pure Python and AST controls. Starts no Java, JVM, WSL, SDK, build or device. |
| `REPORT.md` | Compact status and evidence summary. |

## Frozen inputs

The publication runner is final at `08b718a3...`. Root retired the earlier
global grant after the previous runner published a premature RELEASE.

The readiness records:

- historical host runner hash `8d24ed70...`.
- final host runner hash `08b718a3...`.
- `refreeze.required = false`, `refreeze.blockedUntil = null`.
- status `FROZEN_UNRUN`, digest
  `54ed921f99f35edaee9b0e192a0d5c24211233f7cb29b310c1a0aa6b891b205c`.

`build_readiness.py --freeze` was run against the current exact bytes: batch A
`c93745f1...`, v2 `586f9262...`, host runner `08b718a3...`. Any later change
changes the digest and the probe refuses it.

## Future command (only under a named host grant)

```bash
timeout --kill-after=5s 65s python3 \
  .trellis/tasks/10-22-offline-ide-completeness/research/java-exercise-probe/run_java_exercise_probe.py \
  <repo> <report.json> /usr/lib/jvm/java-17-openjdk-amd64 \
  --frozen-readiness-digest <readinessDigest printed by --freeze> \
  [--execution-deadline-epoch <unix epoch>]
```

The outer GNU `timeout` must own the process group. The probe refuses any other
outer shape.

Exit codes: `0` PASS, `1` FAIL, `2` HOLD_CLEANUP_UNCONFIRMED, `3` refused input.

## Frozen input contract

The probe refuses:

- a changed `readiness.json` self-digest or a digest mismatch against
  `--frozen-readiness-digest`.
- a changed batch manifest, v2 corrections file, source file, helper, core file
  or frozen v1 manifest.
- a changed inventory or v2 corrections digest against the frozen `inputs`
  binding, including a one-newline edit.
- the superseded v2 manifests `4efe5385...` and `bba1d01c...`, and corrections
  `ddb0cabf...` and `5cb6e5f3...`.
- any readiness that is not `FROZEN_UNRUN`.

## Bounded process contract

- Outer GNU `timeout` owns the group (`--kill-after=5s`, `65s`, no `--foreground`).
- Inner cumulative deadline, 58 s default.
- Each case reserves the full remaining-case budget before it starts.
- Bounded stdout/stderr capture with an exact byte cap.
- Retained per-process `pid`, state, parent pid, process group, session and
  `startTicks` from `/proc`.
- Descendant terminal and empty proof after cleanup.
- Missing cleanup yields `HOLD_CLEANUP_UNCONFIRMED`, never a pass.
- Reuses `proc_identity`, `group_workers`, `import_verified`, `exact_replace`,
  `case_budget`, `admit_case`, `validate_compile` and `validate_runtime` from the
  frozen `run_java_shared_debugger_jdk17.py` and `run_java_exercises_jdk17.py`.
- `start_new_session=False` on every launch, no `shell`, fork, setsid or
  `preexec_fn`.

## Pure controls

```bash
python test_probe_controls.py
```

Covers wrong Java/Javac version, nonzero exit, signalled process, timeout,
incomplete capture, stdout mismatch, unexpected stderr, stale readiness digest,
stale source hash, task drift, superseded manifest refusal, refreeze refusal,
missing cleanup `HOLD`, assembly replay mismatch, the negative control, and the
AST safety contract. It also checks the built `readiness.json`.

## Honest limits

- This is source readiness, not a compilation or runtime proof.
- Source readiness is not actual process cleanup proof. The cleanup logic is
  exercised only by pure controls and fake records here.
- Host execution does not establish OHOS behavior.
- Do not edit the host runner or the frozen helper while this readiness is bound.
- Do not treat any case as tested until a Java 17 run records real stdout.

## Gates

| Gate | Value |
| --- | --- |
| Java compile | `UNRUN` |
| Java run | `UNRUN` |
| Dart analyze | `UNRUN` |
| OHOS execution | `UNRUN` |
| Host grant | none |