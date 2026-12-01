# Cloud delivery plan

- [x] Obtain parent planning approval and start this child (2026-11-27 unified
  authorization, explicitly resumed on 2026-11-28).
- [ ] Reconcile existing app-package task progress with current source.
- [ ] Pin coordinated core, Flutter, SDK and native inputs.
- [ ] Complete native ABI coverage and artifact restore/verification paths.
- [ ] Implement six platform packaging jobs with independent failure reporting.
- [ ] Add cloud static checks, tests and controlled-Chinese lint.
- [ ] Record intermediates, final packages, checksums, provenance and retention.
- [ ] Dispatch GitHub jobs at the reviewed commit and inspect every conclusion.
- [ ] Remedy failures via reviewed source changes and repeat affected cloud jobs.
- [ ] Record signing limitations, installability gates and exact successful run IDs.

Cloud validation is mandatory. YAML existence alone is not acceptance. Never label a failed, missing, expired or unsigned output as a verified production installer. Do not run builds/tests on this PC.

## Resumed packaging repairs: 2026-11-28

The accepted migration checkpoint is `2d69d3f04d4ec83224859193529bc4f1aea5e803`.
Historical reports and the external done marker retain their original meaning.

- [x] Read the migration rulings, final CI report and independent target ACK.
- [x] Classify ARMv7 as the existing baseline follow-up. Keep the three-ABI
  preflight failure; a reviewed 32-bit JDK implementation is outside this repair.
- [x] Diagnose Windows installer failure from run `46061107265`, job
  `140715395231`: installation reaches a 274-character license destination
  beneath the deep checkout scratch directory and fails with MoveFile code 3.
- [x] Put Windows installer scratch storage under hosted `RUNNER_TEMP`.
  Preserve the bundle, license names/bytes, payload equality and uninstall.
- [x] Diagnose OHOS mutation using job `140715395286` and installed toolchain
  evidence. Add the scoped no-strip override; hosted acceptance remains pending.
- [ ] Independently review source diffs and hosted regression coverage.
- [ ] Commit the reviewed source and durable knowledge on main. Submit the
  full SHA to the existing shared push gate, with no direct push or restart.
- [ ] Observe exact-SHA Cloud checks and package jobs. Compare failed Flutter
  suite/name pairs to the accepted 53; report added and missing pairs explicitly.
- [ ] Record exact results, signing limits and native provenance. Obtain a new
  target ACK only after the gate publishes the specific candidate SHA.

Ownership: source main `w5W:p1` owns task/spec/evidence coordination, Git and
publication. Pi `p2` observes CI and acceptance evidence. Pi `p3` reviews source
changes read-only. Pi `p4` owns only the Windows scratch selection in
`tools/ci_app_package.py` and its `tools/ci_contract_tests.py` regression.
Pi `p5` owns the scoped OHOS profile review. Target
`w6P:p1` remains frozen until an explicit gate-published SHA instruction.

## Bounded publication sequence: 2026-12-01

This sequence supersedes the broad source-side repair loop above. The earlier
continuation was stopped by the dispatcher. The user now authorizes only the
nine existing paths listed in `prd.md`, one commit and target handoff.

1. Reset the four Pi sessions to `gpt-6.1-sol`. Assign p3 the full read-only
   diff review, p4 Windows review, p5 OHOS review and p2 hosted CI observation.
2. State that hosted results at the new SHA are pending. Make no cloud-pass claim.
3. Stage exactly the nine paths and create one conventional commit without an
   attribution trailer. Run no local validation or dependency operation.
4. Write the full-SHA request to the existing shared gate. Ask `w65:pD` to run
   that request only. Do not push directly or restart a scheduler.
5. After gate PASS, ask `w6P:p1` to receive the full SHA with `pull --ff-only`
   and verify clean HEAD/tree parity and GitHub-only fetch/push URLs.
6. Have p2 append exact-SHA hosted run IDs, statuses and conclusions to
   `D:/MyNewProjects/_orchestra/status/qflistudio-java.progress.md`.
   Transfer further CI follow-up to the target; do not widen source-side work.

Preserve WSL/VHDX, stash, backup refs and both linked worktrees. Delete nothing.
