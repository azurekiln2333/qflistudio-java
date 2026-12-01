# Execution plan

User approved the rollout and direct execution. These artifacts capture the
approved scope. No additional permission loop is required.

1. Main publishes exact AGENTS rules and activates this task.
2. Main creates rollout branch and PR for code/workflow/config changes.
3. Pi p2 diagnoses hosted Flutter failures and owns app/test failure repairs.
4. Pi p3 owns package helpers/contracts and release-artifacts.json. Implement
   HAP/APP output and investigate Android ABI feasibility before contract edits.
5. Pi p4 owns portable Trellis metadata and factual UI/locales. Coordinate any
   lib/test overlap with p2 before editing.
6. Pi p5 owns PR workflow triggers and hosted CI review. Inspect branch
   disposition read-only for main. Coordinate package workflow edits with p3.
7. Main reviews and commits each completed change, pushes, inspects Actions and
   dispatches scoped repairs until all CI succeeds.
8. Main merges successful PR, verifies newest main workflows, retires branches
   and records evidence. Recycle temporary files after acceptance.

Verification is hosted only: gh run list, gh run view --log-failed and GitHub
job/artifact metadata. Pi never stage, commit, switch branches, push, delete files
or touch another worker's owned paths. Report exact candidate paths promptly.
