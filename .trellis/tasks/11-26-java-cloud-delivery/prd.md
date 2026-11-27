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

- This child remains in planning. Its parent owns final review and integration approval.
