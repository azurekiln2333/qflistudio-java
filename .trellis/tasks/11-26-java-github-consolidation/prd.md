# Preserve Java source and reconcile GitHub main

## Goal

Audit all branches and worktrees, retain durable Trellis progress, exclude generated files and reconcile reviewed code into GitHub main.

## Requirements

- Own parent requirements R1, R2 and R3. Preserve all reviewed Java source and durable Trellis progress.
- Audit every remote, branch, worktree and stash before reconciliation.
- Exclude generated outputs, credentials and ephemeral agent state.
- Integrate accepted work into GitHub main without losing unique changes.

## Acceptance Criteria

- [ ] Every inventoried head has a documented disposition.
- [ ] Durable tasks, archives, specs and journals are tracked or explicitly accounted for.
- [ ] No generated or sensitive path enters the commit.
- [ ] GitHub main contains all accepted changes and final Git status is clean.
- [ ] No local builds or tests were run.

## Notes

- This child remains in planning. Its parent owns final review and integration approval.
