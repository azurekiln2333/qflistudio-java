# Implementation plan

## Supersession - 2026-11-27

Follow the PRD's 2026-11-27 supersession note and the unified migration
directive. Publish only to GitHub through the coordinator-owned push gate.
Retain remote branches. Run every check, analysis, test and build on
GitHub-hosted runners only. The old five-remote, branch-removal and local-check
procedures below are historical evidence, not current instructions. Preserve
the universal-package, Android ABI and package-format requirements unchanged.
The coordinator owns parent branches.md and cloud-evidence.md.

## Stage 1: Merge and Node.js 24 (user order, 2026-11-18)

- [x] Move the untracked copy of `archive/2026-11/11-17-native-github-build`
      task files aside. They match `github/main` except for line endings.
- [x] Merge `github/main` into `main` with a merge commit. Keep the local
      application edits in the worktree.
- [x] Record the merge in the archived native task (`results.md`, `task.json`).
- [x] Pin `actions/checkout`, `actions/cache` and `actions/upload-artifact` to
      Node.js 24 releases by full commit SHA. Read each release note first.
- [x] Validate: YAML parse, `git diff --check`, no `uses:` without a full SHA.
- [x] Push `main` to github, cnb, gitcode, gitee and gitlab without force.
      Check that each remote holds only `main` at the same commit.
- [ ] Observe the next GitHub run for Node.js 20 annotations.

Done 2026-11-18: merge `d40a44b` (strategy `ours` plus the patch
`5cc53be..a0e8899`), record `4b5d02e`, actions `41cbb8c`. All five remotes
hold only `main` at `41cbb8c`. The push started Native OpenJDK run
`44166620205`. Verify run `44166620032` failed: no successful Native OpenJDK
run exists on `main` yet. Its checkout v7 step raised no Node.js 20 notice.

## Stage 2: Package workflow

- [ ] Write `design.md` for per-platform universal packages (R1 to R9).
- [ ] Resolve the `armeabi-v7a` native JDK gap before the Android job.
