# Complete Java cloud build and package delivery

## Goal

Continue existing native and app package work with GitHub-only checks, reproducible inputs and six-platform artifact evidence.

## Requirements

- Own parent requirements R4 and the cloud validation part of R5.
- Continue existing app-package and native CI work without losing task history.
- Provide native inputs, Flutter intermediates, checks and packages for all six platforms.
- Record signing state, checksums, provenance, retention and actual cloud run results.
- Coordinate portable core paths and pinned inputs.

## Acceptance Criteria

- [ ] Native inputs are reproducible and verified on GitHub.
- [ ] Windows, Linux, macOS, iOS, Android and OHOS jobs expose actual results.
- [ ] Every accepted package has checksums, provenance and a signing-state report.
- [ ] GitHub runs code/content checks and tests with no local build/test execution.
- [ ] Expired artifacts have a cloud regeneration path.
- [ ] Missing signatures or runtime support remain explicit blockers.

## Notes

- Historical planning note: the parent owns final review and integration approval.
- Unified migration implementation was authorized on 2026-11-27. The user
  explicitly resumed this existing child on 2026-11-28 for remaining cloud CI
  repairs. The task is in progress.
- Preserve migration acceptance at `2d69d3f04d4ec83224859193529bc4f1aea5e803`
  as `done_with_followups`. Its 53 failed Flutter suite/name pairs remain the
  accepted failed baseline, with extra 0 and missing 0 at that revision.
- This continuation repairs actionable packaging infrastructure faults. It
  does not authorize new product features, an ARMv7 runtime implementation,
  another core pin wave, weakened inspections or an all-platform pass claim.

## Bounded publication authorization: 2026-12-01

The dispatcher stopped the 2026-11-28 continuation after correcting its scope.
Its uncommitted edits were preserved. On 2026-12-01 the user explicitly
authorized one bounded job: review and finish the nine existing paths, make
one conventional commit, publish through the exact-SHA shared gate, and have
target `w6P:p1` receive that revision with `pull --ff-only` and parity checks.

The nine paths are `tools/ci_app_package.py`, `tools/ci_contract_tests.py`,
`ohos/entry/build-profile.json5`, `.trellis/spec/backend/app-package-ci.md`,
and this task's `prd.md`, `implement.md`, `implement.jsonl`, `check.jsonl`,
and `research/packaging-repair-20261128.md`. Fix only real defects within them.

Hosted CI observations belong in the existing external progress file.
Further CI repairs transfer to the target workspace. Preserve the historical
53-failure baseline and all strict package checks. This job leaves the WSL/VHDX,
stash, backup refs and both linked worktrees untouched and deletes nothing.
