# Trellis preservation peer handoff - 2026-11-27

## Scope and authority

Active task: `.trellis/tasks/11-26-github-cloud-migration`.
Authorization: `D:/MyNewProjects/_orchestra/qfli-unified-migration.md`, read in
full. Assigned implement/check peer worked directly without spawning agents.

Edited root `.gitignore`, `AGENTS.md`, portable Trellis policy/config, agent
instructions, specs, task context manifests, legacy execution-policy notes,
journals and authored-research preservation notices. Restored eligibility for
portable shared skill definitions, with cloud-only overrides for check/finish.

Did not edit the target clone, another repository, application/CI code,
`frontend/native-startup.md`, `backend/app-package-ci.md`, or parent task
prd/design/implement/audit/branches/cloud-evidence files. Parent context JSONL
manifests received the new cloud-policy reference; those are assigned scope.

## Implemented

- Removed root blanket ignores hiding `.trellis/.gitignore`, workflow/config,
  agents, scripts, specs, bootstrap task, journals and all task research.
- Made `.agents/skills/` portable definitions tracking-eligible; only its local
  runtime tree remains ignored. Preserved existing local tool-state exclusions.
- Added credential/generated-output exclusions. Scoped known raw report,
  consumed grant and per-run output exclusions inside `.trellis/.gitignore`.
  No blanket research or JSON exclusion exists. Authored source fixtures,
  manifests, candidate patches, recipes, curated findings and journals remain.
- Copied the complete parent QFLI workspace rules verbatim into versioned
  `AGENTS.md`. Retained the existing managed Trellis block and controlled-
  Chinese rules. Only the mechanical-lint execution location changed to GitHub.
- Set `session_auto_commit: false` so journal/archive helpers do not implicitly
  stage or commit during coordinator-owned migration.
- Updated active workflow, bundled agents, check/finish skills, spec entry
  points and verification sections to require GitHub-hosted checks. Added
  `.trellis/README.md`, task-tree `AGENTS.md` and cloud-only delivery guidance.
- Added dated policy/supersession notices to legacy active task plans. Kept
  historical results qualified instead of rewriting old local successes.
- Added the specifically requested 2026-11-27 note to legacy app-package PRD:
  GitHub-only gated publication, retain remote branches, cloud-only checks,
  and CI analysis/tests no longer excluded. The original PRD body remains.
  Universal Android APK ABIs `arm64-v8a`, `armeabi-v7a`, `x86_64`, native JDK
  coverage and all package-format contracts are unchanged. Missing ARMv7 input
  remains an explicit gate. Parent branches/cloud-evidence ownership is stated.
- Fixed four stale file references across archived native-task implement/check
  manifests to `.trellis/tasks/archive/2026-11/11-17-native-github-build/research/`.
- Recorded the work in the durable journal and indexes without invoking
  auto-committing session helpers.

## Non-destructive exclusions

Moved 710 reviewed generated/private files totaling 21,767,993 bytes to:
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/trellis-excluded/`.
No files were deleted. Source and destination absolute paths were constrained
to the allowed trees. Reparse-point traversal and destination overwrite were
rejected. Original source path, destination, byte length and reason are in
`manifest-20261127-trellis.csv` in that backup directory. Move read-back used
existence and byte-length metadata only, not a build/test/analyzer.

| Classification | Files |
| --- | ---: |
| Generated emitted-program execution tree | 431 |
| Raw generated execution logs | 144 |
| Screenshots/raw device images | 36 |
| Python bytecode caches | 31 |
| Generated observer run/session/grant transport files | 31 |
| Raw host/device reports or generated machine inventories | 12 |
| Expired local readiness inventories | 9 |
| Expired session coordination messages | 7 |
| Other generated per-run transport/execution evidence | 7 |
| Private user-global retry configuration notes/helper | 2 |

Fourteen moved paths were already tracked. They now appear absent in the
worktree and need explicit coordinator disposition; no index write occurred.
See `trellis-tracked-exclusions-20261127.txt` for their exact paths. Their raw
bytes are preserved in the private backup. Useful historical outcomes, failure
history, hashes and limits remain in curated task reports. Old raw relative
references are documented as historical backup references, not clone inputs.

Left active `.runtime` session pointers and local identity untouched and
ignored, so other agents retain their session state. Template hashes/version
remain ignored. No WSL or build directory was opened, moved or deleted.

## Exact path inventories

- `trellis-candidate-paths-20261127.txt`: exact current portable candidate paths
  for coordinator review; this is not permission to bulk-stage unrelated work.
- `trellis-tracked-exclusions-20261127.txt`: exact 14 previously tracked raw
  paths moved to private backup.
- Private backup `manifest-20261127-trellis.csv`: every moved path and reason.

The candidate inventory excludes coordinator-owned parent plans/audit/branches/
cloud evidence, other peers' application/CI work, native-startup.md and
app-package-ci.md. The coordinator still reviews new durable files and private
content before publication. Ignoring a path never removes already published
history; history was not rewritten.

## Source/text inspection and remaining gates

- Parent cloud-rule text is contained verbatim in root AGENTS.md after line-
  ending normalization. Existing rules remain present.
- All 46 task context JSONL manifests currently reference existing targets.
- Git ignore metadata exposes workflow/config/scripts/specs/journals/research
  and preserves runtime/private/binary/raw exclusions.
- No obvious credential patterns were found in the remaining portable text
  during bounded text inspection; this is not a substitute for cloud security
  checks or coordinator publication review.
- Local builds/tests/analyzers/formatters/syntax/content checks, dependency
  installation, artifact downloads, emulator/WSL/device startup and Git writes
  were not run. No agent was spawned. No GitHub pass is claimed by this peer.
- GitHub checks remain coordinator-owned and pending. Run shell/Python syntax,
  controlled-Chinese lint, source/content checks and applicable tests there.
- Shared Git state acquired unresolved entries while other writers worked:
  `ohos/entry/src/main/ets/entryability/JavaBridge.ets`,
  `ohos/entry/src/main/ets/interop/InteropAbility.ets`,
  `ohos/entry/src/main/ets/interop/InteropReceiver.ets`, and
  `ohos/entry/src/main/module.json5`. Peer did not touch or resolve them.

Scope is ready for coordinator review, not final migration acceptance. Keep
cloud results, source/target parity, signing/device gates and handoff explicit.
