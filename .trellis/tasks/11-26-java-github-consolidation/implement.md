# Source consolidation plan

- [ ] Obtain parent planning approval and start this child.
- [ ] Record live remote heads, local heads, worktrees, detached heads, stashes and dirty files.
- [ ] Classify durable Trellis and source files against generated/private exclusions.
- [ ] Preserve pending source/task changes with reviewed commits.
- [ ] Fetch verified remotes and inspect all unique commits and conflicts.
- [ ] Integrate reviewed branches into main without discarding unique changes.
- [ ] Publish GitHub main normally and verify its live SHA.
- [ ] Recheck branch reachability and tracked-file inventories.
- [ ] After final evidence commits, verify source and destination cleanliness.

Local operations are limited to source/Git inspection and authorized changes. All code validation and tests run on GitHub. If an operation fails, inspect actual state before retrying. Never force-push, reset user work, or blanket-clean ignored directories.

