# Migration implementation checkpoint

Date: 2026-11-27. Coordinator: Herdr w5W:p1.
Source: `D:/MyNewProjects/qfli_java`.
Destination: `E:/MyNewProjects/QFLIProjects/qflistudio-java`.

## Integrated source

| Commit | Reviewed change | Verification status |
| --- | --- | --- |
| `60d97c783f29da767fafe503980812101f6aa61f` | Release branch fast-forward into local main | Historical release host run succeeded; migration validation pending |
| `468561dc2013c0b39ff532f65f48591ad5e83047` | Foreground/background interop reconciliation and hosted regressions | Source review complete; new cloud run pending |
| `e38420dfe4574338c6263a24ef646ec27f7729e4` | Portable sibling paths, root editor/terminal overrides, cloud-only README setup | Hosted dependency resolution pending |
| `81be244076dccbdc3c07721d218856c66c009528` | Hosted checks, six-platform package recipes, native refresh and evidence collection | No candidate workflow pass yet |
| `051ca904c992e54f7333f14cce8619cd22e2c16d` | Signing configuration and device-endpoint redaction | Private originals preserved; history unchanged |
| `2a32e68ace51283fa9957b3d0ff919cfde9c08f2` | Portable Trellis knowledge and hosted validation policy | Reviewed exact path inventory; raw exclusions backed up |

The parent task and delivery children remain in progress. Initial inventory
tables in other reports are dated observations, not claims about this later
commit. Recovery stash and both linked worktrees remain intact.

## Preservation receipts

The external backup root is
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/`.
The original 710-file raw/generated Trellis relocation has its own CSV.
All 14 previously tracked exclusions have retained destination copies with
the recorded lengths. A later copy receipt covers 124 authored/helper files
and 62 private raw files. Those original source files remain in place.

`pre-integration/post-reconciliation-refs-20261127.bundle` includes recovery
stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2` and the backup/release/tag refs.
It predates the migration commits listed above. Private bundles and raw bytes
must stay outside Git. See the preservation and publication review reports.

## Acceptance gates

The 2026-11-27 18:50 CI-decoupled ruling allows gated source migration,
target parity and handoff to complete while hosted delivery remains pending.
The external `migrated.json` records that boundary. `done.json` requires the
final-SHA evidence and failure dispositions described in the ruling.

- Publish only through the orchestra exact-SHA push gate. Its one-shot
  processor remains available even though the scheduler loop was stopped.
- Record actual hosted source, helper, interop, Flutter and package results.
  Workflow source alone is not a pass.
- Read the complete cloud-resolved application lock through job logs. Review
  its path identities and digest before updating the committed lock text.
- Android requires a reviewed armeabi-v7a native/staging/application design.
  Current preflight fails explicitly rather than weakening the three-ABI contract.
- Core `476a30acee21dc486ee2849dd8064a7be665e4d5` is the accepted migration
  input under the 2026-11-27 core-last ruling. The final core bump is follow-up,
  not a prerequisite for this migration.
- The core report retains five unresolved variants. Inert source preservation
  does not approve integration, supersession, deletion or helper replay.
- Verify destination HEAD/tree, clean status, GitHub-only origin and Herdr
  acknowledgement after gated publication. No final handoff is claimed yet.
- Keep unsigned/ad-hoc package and device-validation limits explicit.

## Local execution boundary

No local build, test, dependency/SDK operation, artifact download or WSL/device
startup occurred in this continuation. A coordinator `git diff --check` call
was inadvertently made during read-only review; it was a local whitespace
check and does not count as a cloud gate. It must not be repeated here.

The source directory cannot be retired. Its `.git` still serves two linked
worktrees, source holds remain, and final cloud/clone acceptance is pending.
Cleanup documentation supplies future scoped previews only. No deletion has
been performed.
