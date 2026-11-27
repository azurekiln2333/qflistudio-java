# Task and research execution rules

Root AGENTS.md and `.trellis/spec/guides/cloud-only-delivery.md` govern every
task, archive, research report, source snapshot and reproduction recipe here.

Effective 2026-11-27:

- Run every build, test, analyzer, formatter, content/syntax check, benchmark,
  generator and validation harness on GitHub-hosted runners only.
- Do not install or restore dependencies/SDKs, download artifacts, start WSL or
  emulators, or run device probes on the workstation.
- Historical local host paths, command blocks, grants, device windows and
  completed checklists remain historical. They are not current permission or
  current CI acceptance. Keep absent cloud/device evidence as an open gate.
- Publish only to GitHub through the coordinator-owned push gate. Retain
  remote branches. Superseded multi-remote/deletion directions are historical.
- Only the main coordinator stages, commits or reconciles Git. Assigned peers
  edit only their owned text and report exact candidate paths and exclusions.
- Keep tasks, archives, authored research, recipes, source fixtures, patches,
  curated results and journals tracking-eligible. Do not blanket-ignore research.
- Keep secrets, runtime/session state, caches, binaries, screenshots, raw
  device/log output and generated per-run/grant files out of version control.

## Historical raw-evidence relocation

Reviewed generated/private files were moved without deletion into
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/trellis-excluded/`.
`manifest-20261127-trellis.csv` there records every original path, destination,
byte length and reason. Old relative references to moved files remain dated
citations into that backup, not broken current execution dependencies.
Curated findings and their limits remain in the task reports.

Do not replay consumed readiness/grant files or treat an old source hash as
current. Recreate any needed inventory through a reviewed GitHub-hosted job.
Do not publish raw private backup material to make a historical link resolve.
The migration coordinator owns the parent prd/design/implement/audit records,
branches.md and cloud-evidence.md. Preserve other writers' current changes.
