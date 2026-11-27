# Java GitHub migration and cloud-only delivery

## Goal

Preserve Java source and Trellis progress on GitHub main, audit six-platform cloud delivery, verify the E drive clone and prepare Herdr handoff and safe cleanup.

## Current coordination decision - 2026-11-27

The 18:50 CI-decoupled ruling separates source migration from delivery checks.
After gated publication, clean source/target parity, branch dispositions,
cloud-only rules, cleanup documentation and destination acknowledgement,
record `qflistudio-java.migrated.json` without waiting for CI. Record CI run IDs
and pending conclusions separately. `done.json` additionally needs final-SHA
CI evidence. Fix migration-caused failures now. Retry infrastructure-only
failures once. A failure proven at pre-migration GitHub main becomes a dated
follow-up, never an invented pass. This supersedes earlier all-CI prerequisites
for migration handoff while preserving delivery and cleanup limits.

The user requires subprojects to finish before core. Core commit
`476a30acee21dc486ee2849dd8064a7be665e4d5` is the accepted Java migration
input. A final core migration SHA is not a prerequisite. Record a later
CORE_REF bump as follow-up work. This supersedes earlier final-core gates in
dated inventory notes without changing their historical observations.

Published checkpoint `67a04f07b5bab18aa7d8be75d041cb1621a88cf5` reached source,
GitHub and destination. Both Git trees were
`aa54021f7325042beb960ef7c06934a887126345`, with 966 identical tracked entries
and 597 Trellis entries. Both worktrees were clean at inspection. Destination
Codex w6P:p1 independently acknowledged that checkpoint through Herdr. This
does not accept the still-failing cloud checks/packages or unresolved recovery
publication. Subsequent changes require a new gate, cloud evidence and sync.

## Confirmed scope

- The source repository is `D:/MyNewProjects/qfli_java`.
- The destination repository is `E:/MyNewProjects/QFLIProjects/qflistudio-java`.
- Herdr reports source workspace `w5W` and destination workspace `w6P`.
- This task owns the Java product. Cross-product coordination uses Herdr.
- The user approved task creation and planning on 2026-11-26.

## Requirements

- R1: Inventory every local branch, remote branch, worktree, stash and unpublished source change. Preserve recoverable source and task progress before cleanup.
- R2: Reconcile reviewed branches into GitHub `main` without force-pushing or losing work. Record every branch disposition.
- R3: Publish durable Trellis tasks, archives, specs, journals, project rules and reproducibility instructions. Exclude credentials, session state, caches, logs and build outputs.
- R4: Complete GitHub workflows for native inputs, Flutter intermediates, checks and packages for Windows, Linux, macOS, iOS, Android and OHOS. Record real cloud run results and package signing limits.
- R5: All builds and tests run on GitHub. New workspace rules prohibit local builds, dependency hydration, emulator use and generation or download of build or test artifacts.
- R6: The destination uses only GitHub remotes. Pull the verified main commit and compare source trees, durable progress, required dependencies and clean Git state.
- R7: Hand off the verified commit, cloud evidence, unresolved gates and cleanup inventory to the destination Codex through Herdr.
- R8: Inventory WSL images and generated directories. Deletion waits for source preservation, destination verification and identification of shared resources.
- R9: Use the four existing source Pi agents through Herdr. Prefer gpt-6.1-sol, retry capacity failures, compact or renew exhausted sessions, and use deepseek-v4.1-flash only if recovery fails.

## Acceptance Criteria

- [ ] GitHub main, source main and destination main have the same commit and tree.
- [ ] Every accepted branch head is reachable from main, with no unreviewed unique work remaining.
- [ ] Both repositories have no unstaged, staged or untracked changes at acceptance.
- [ ] Durable Trellis progress is available from a fresh GitHub clone.
- [ ] No generated build inputs, outputs, private keys or machine state enter Git.
- [ ] Six platform jobs expose packages, checksums and provenance, with actual run evidence.
- [ ] Required native artifacts can be regenerated on GitHub and restored by packaging.
- [ ] The new directory resolves shared dependencies without copying the old build cache.
- [ ] GitHub-only remotes and cloud-only rules are verified in the destination.
- [ ] The destination Codex acknowledges the Herdr handoff.
- [ ] Cleanup candidates and exclusions are documented before any deletion.

Unresolved remote, preservation, build, signing or handoff gates prevent a completion claim. They must be reported explicitly rather than counted as passed.

## Delivery map

| Child task | Requirements | Prerequisites |
| --- | --- | --- |
| 11-26-java-github-consolidation | R1, R2, R3 | Final planning approval |
| 11-26-java-cloud-delivery | R4, cloud checks for R5 | Source preservation and coordinated core inputs |
| 11-26-java-clone-handoff | R5, R6, R7, R8 | Accepted GitHub main and cloud evidence |

The parent owns R9, shared-resource coordination and final integration.

## Out of scope

- Uncoordinated edits to other product repositories.
- Local builds, local tests, force-pushes and deletion of unidentified shared WSL data.
- Publishing credentials or claiming unsigned packages are ready for production installation.

## Dated Git and dependency observations — 2026-11-27

These observations were recorded at 15:29–15:38 +08:00 by inventory peer
`w5W:p5`. They are not final acceptance. Exact refs, URLs and dispositions
are recorded in [branches.md](branches.md) and [audit.md](audit.md).

Later coordinator update, recorded at 15:48 +08:00 on 2026-11-27: source main
advanced to `468561dc2013c0b39ff532f65f48591ad5e83047` through the interop
commit. The coordinator also reported
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/pre-integration/post-reconciliation-refs-20261127.bundle`
containing refs and retained recovery stash. This supersedes the earlier
pending-bundle statement. The source tree and dirty-path counts below describe
the earlier snapshot only. No additional inventory or bundle validation was
performed. Final acceptance remains pending.

- At the inventory snapshot, source main was `60d97c783f29da767fafe503980812101f6aa61f`, tree `804e84e517afc1a73264d1262a0231029c8535ea`. It fast-forwarded from `18b8c661c3681756a85bce8666fbcc280d033117` to the release head at 08:55:20 +08:00 on 2026-11-27. Local release integration is complete. GitHub main publication remains pending.
- All five live source remotes still advertise main at `18b8c661c3681756a85bce8666fbcc280d033117`. Only GitHub also advertises release `60d97c783f29da767fafe503980812101f6aa61f` and tag `native-build-inputs-v1` at `5cc53be254fa925d5675766e534f530e77be7a85`. All five unfiltered queries succeeded, including tag inventory. No other refs were advertised.
- Recovery stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2` remains retained from 08:55:18 +08:00. Backup ref `refs/backup/pre-strip-trailers` remains at `dbf265692a33678756d597dca4131a9e8dc0e3e0`. Its tree equals main ancestor `fc7cddd537247b1453afee8368f6bbbeb0fdc801`, so its file snapshot is not unique. Preserve its historical identity without a duplicate-history merge. The original external bundle predates the stash. The later coordinator-reported `post-reconciliation-refs-20261127.bundle` contains refs and stash, as recorded above.
- At the inventory snapshot, source main was dirty. Its 15:30:29 +08:00 snapshot contained 14 staged, 52 unstaged tracked and 513 untracked paths. The release worktree is clean. The detached native-CI worktree still has two dirty archived task files, whose contents equal committed local main. Both linked worktrees depend on the source Git directory and remain preserved.
- Destination main is clean at `18b8c661c3681756a85bce8666fbcc280d033117`, tree `f176026d713149b6aa9085da483d277815fe2494`, with no stash or backup ref. Its only remote is origin, with GitHub-only fetch and push URLs. It matches live GitHub main, not source main. Final source/GitHub/destination parity and handoff remain pending.
- Target manifests still declare missing `../qfli_studio_core`. The portable sibling `../qflistudio-core` now exists. Source working manifests contain unpublished portable-path edits, but committed source HEAD still uses the old path. The observed target core checkout is not an accepted final integration input. Core final migration remains unavailable. No dependency restore or local verification was run.

### Historical CI and storage baseline — 2026-11-26

These findings retain the original audit date. They do not describe current
working drafts or supply a current cloud pass. See [cloud-evidence.md](cloud-evidence.md)
for the separately maintained cloud record. This Git inventory round did not
inspect WSL or `build/wsl`.

- GitHub had native build and verification workflows at the 2026-11-26 audit. That audit found no application packaging workflow, Flutter analysis/test gate or observed six-platform installer run. The packaging draft was incomplete and did not meet the universal-package contract.
- The agreed dependency contract was `../qflistudio-core`, package name `qfli_studio_core`, with tracked `vendor/re_editor` and optional `vendor/xterm` overrides. The audit reported core baseline `476a30acee21dc486ee2849dd8064a7be665e4d5` as tested. That historical report is not current cloud evidence or the final Java integration SHA.
- The 2026-11-26 storage audit recorded Java-owned `D:/MyNewProjects/qfli_java/build/wsl/qfli-java-build/ext4.vhdx` at 78.99 GiB, three terminal distributions owned by another product and an Ubuntu registration with unresolved VHD path. No image was opened or deleted in that audit.

## Planning status

The user approved unified execution on 2026-11-27 through D:/MyNewProjects/_orchestra/qfli-unified-migration.md. This supersedes the prior read-only round and supplies explicit implementation authorization without further questions. Preserve generated/private material outside the repository, publish only through the shared push gate, retain published history and remote branches, verify GitHub and target parity, and obtain the destination Codex acknowledgement. All builds/tests remain cloud-only. WSL remains inventory-only with no startup, movement or unregister. See audit.md for baseline evidence and limits.
