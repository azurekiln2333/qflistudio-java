# Integration plan

## Planning gate

- [x] Obtain task creation and planning consent.
- [x] Confirm paths and Herdr agent identities.
- [x] Create parent and three delivery children.
- [x] Dispatch four read-only Pi audits on gpt-6.1-sol.
- [x] Obtain the core coordinator dependency layout contract.
- [x] Record completed audits and converge planning artifacts.
- [x] Present the final scope and acceptance summary.
- [x] Record subsequent implementation approval before task.py start: unified execution directive, 2026-11-27.

## Execution order

1. Start 11-26-java-github-consolidation. Inventory live refs and preserve source/Trellis work. Review generated-file exclusions.
2. Review unique changes and reconcile accepted histories into main. Coordinate shared dependency paths and other writers.
3. Start 11-26-java-cloud-delivery. Pin workflows to accepted core main `476a30acee21dc486ee2849dd8064a7be665e4d5`; do not wait for a final core SHA. Treat the post-final-core `CORE_REF` bump as a follow-up, not a blocker. Continue native and app package work. Run all checks/builds/tests in GitHub Actions.
4. Write the exact-HEAD request to D:/MyNewProjects/_orchestra/push/qflistudio-java.json. Only the orchestrator may push. Read its result and observe actual cloud jobs. Remedy failures with reviewed commits and renewed gate requests.
5. Start 11-26-java-clone-handoff. Pull the exact verified main into the clean destination and compare all preserved inventories.
6. Send final Herdr handoff and obtain acknowledgement. Keep signing/device/run blockers explicit.
7. Move reviewed private/generated data to D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/ without deleting it. Never move registered WSL storage. Provide the old-directory cleanup procedure; no deletion or WSL unregister occurs in this migration.

## Evidence

Allowed local inspections: git status --porcelain=v1 --untracked-files=all; git remote -v; git worktree list --porcelain; git stash list; git ls-remote --heads; git rev-parse HEAD; git rev-parse HEAD^{tree}; git ls-files; branch reachability inspection.

GitHub checks: actionlint, shell/Python syntax, controlled-Chinese lint, Flutter analysis/tests, native validation, six platform builds and package inventories. No local execution of these checks.

Final report: exact SHAs and tree IDs, each branch disposition, dirty-path counts, durable Trellis parity, dependency resolution, pinned core SHA and pending post-final-core `CORE_REF` follow-up, per-platform conclusions, signing gates, destination acknowledgement and cleanup exclusions.
