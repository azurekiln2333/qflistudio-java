# Branch and worktree preservation

## Coordinator refresh after publication - 2026-11-27

All five live unfiltered remote queries succeeded again after the first gate.
GitHub main is `67a04f07b5bab18aa7d8be75d041cb1621a88cf5`. Its release branch
remains `60d97c783f29da767fafe503980812101f6aa61f`, already integrated into
main. The tag remains `5cc53be254fa925d5675766e534f530e77be7a85`.
The other four remotes still advertise only main at
`18b8c661c3681756a85bce8666fbcc280d033117`, already in main ancestry. No
new branch or tag was advertised. No remote branch was deleted or rewritten.

Local release, backup and stash identities remain as inventoried below.
Release worktree is clean at `60d97c7`. Native worktree remains detached at
`a0e8899` with the same two dirty archived-task paths. Both worktrees and the
source Git directory remain protected. No stash replay or removal occurred.

Target fast-forwarded to the published checkpoint. Source and target tree
`aa54021f7325042beb960ef7c06934a887126345` had 966 identical entries,
including 597 Trellis entries; both were clean at that inspection. Destination
Codex independently confirmed this through Herdr. Target origin fetch and push
are GitHub-only; source retains all five configured remotes. Later CI and
recovery edits require another publication and parity check.

Core `476a30acee21dc486ee2849dd8064a7be665e4d5` is now an accepted migration
input under the user core-last ruling. A later core pin bump is follow-up work.
Earlier final-core/publication statements below are dated historical findings.

## Inventory boundary — 2026-11-27

Peer: Herdr `w5W:p5`. Live remote queries ran at 15:29–15:30 +08:00
(07:29–07:30 UTC). Local Git, worktree and dependency observations ran at
15:29–15:38 +08:00. These are dated snapshots, not final migration acceptance.

### Later coordinator update — recorded 2026-11-27 15:48 +08:00

The coordinator reported that source main advanced to
`468561dc2013c0b39ff532f65f48591ad5e83047` through the interop commit after
this inventory. The `60d97c7` source rows, tree ID, ahead count and dirty-path
counts below belong only to the earlier snapshot. They are not the latest
source state. No new HEAD tree, status or remote inventory was taken.

The coordinator also reported the new external recovery bundle
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/pre-integration/post-reconciliation-refs-20261127.bundle`
containing refs and retained recovery stash
`7157534e50b7ae29acbfc7bad1a7b8b904f4fce2`. This supersedes the earlier
pending-bundle statement. The report is coordinator-supplied evidence, not a
bundle validation by this peer. Publication, final core input, cloud results,
source/GitHub/destination parity and final acceptance remain pending.

This peer made no fetch, pull, checkout, merge, stash mutation, staging,
commit, push or target edit. Git inspection used `GIT_OPTIONAL_LOCKS=0`.
No WSL or `build/wsl` inspection, local build, test, analyzer, dependency
operation or artifact download was performed. No dangling-object audit was
performed.

## Live remote advertisements

Every configured source remote was queried with `git ls-remote --symref`
without a heads-only filter. All five queries succeeded. Each advertised
`HEAD` as a symbolic ref to `refs/heads/main`.

| Source remote | Fetch and push URL, both inspected | All advertised direct refs, excluding HEAD |
| --- | --- | --- |
| cnb | `https://cnb.cool/azurekiln/qflistudio-java` | `refs/heads/main` = `18b8c661c3681756a85bce8666fbcc280d033117` |
| gitcode | `https://gitcode.com/azurekiln/qflistudio-java.git` | `refs/heads/main` = `18b8c661c3681756a85bce8666fbcc280d033117` |
| gitee | `https://gitee.com/azurekiln/qflistudio-java.git` | `refs/heads/main` = `18b8c661c3681756a85bce8666fbcc280d033117` |
| github | `https://github.com/azurekiln2333/qflistudio-java.git` | `refs/heads/main` = `18b8c661c3681756a85bce8666fbcc280d033117`; `refs/heads/release/studio-v5.0.5-interop` = `60d97c783f29da767fafe503980812101f6aa61f`; `refs/tags/native-build-inputs-v1` = `5cc53be254fa925d5675766e534f530e77be7a85` |
| gitlab | `git@gitlab.com:azurekiln-team/qflistudio-java.git` | `refs/heads/main` = `18b8c661c3681756a85bce8666fbcc280d033117` |

No other refs or tags were advertised by these queries. The four non-GitHub
remotes expose no unique advertised branch or tag work. Retain their existing
configuration during this peer's read-only work. Do not publish to them.
GitHub publication remains coordinator-owned through the shared push gate.

## Local refs and dispositions — 15:29–15:38 snapshot

`git for-each-ref` returned 16 refs: two local branches, eleven remote-tracking
refs, one tag, one backup ref and one stash ref. There were no other local
branch, backup or stash refs in that inventory.

| Ref | Observed revision | Disposition |
| --- | --- | --- |
| `refs/heads/main` | `60d97c783f29da767fafe503980812101f6aa61f` | Already fast-forwarded to the release head. One commit ahead of live GitHub main, with zero commits behind. Preserve pending source and Trellis work before coordinator publication. |
| `refs/heads/release/studio-v5.0.5-interop` | `60d97c783f29da767fafe503980812101f6aa61f` | Equals local main and the live GitHub release branch. Local integration is complete. GitHub main integration is not published. Retain the branch and its clean worktree. |
| `refs/remotes/cnb/main`, `refs/remotes/cnb/HEAD` | `18b8c661c3681756a85bce8666fbcc280d033117` | Cached main matches the live query. HEAD is symbolic to this remote's main. No unique advertised work. |
| `refs/remotes/gitcode/main`, `refs/remotes/gitcode/HEAD` | `18b8c661c3681756a85bce8666fbcc280d033117` | Cached main matches the live query. HEAD is symbolic to this remote's main. No unique advertised work. |
| `refs/remotes/gitee/main`, `refs/remotes/gitee/HEAD` | `18b8c661c3681756a85bce8666fbcc280d033117` | Cached main matches the live query. HEAD is symbolic to this remote's main. No unique advertised work. |
| `refs/remotes/github/main`, `refs/remotes/github/HEAD` | `18b8c661c3681756a85bce8666fbcc280d033117` | Cached main matches the live query. HEAD is symbolic to GitHub main. Local main tracks this ref. Publication remains pending. |
| `refs/remotes/github/release/studio-v5.0.5-interop` | `60d97c783f29da767fafe503980812101f6aa61f` | Matches the live release branch and local main. Retain. |
| `refs/remotes/gitlab/main`, `refs/remotes/gitlab/HEAD` | `18b8c661c3681756a85bce8666fbcc280d033117` | Cached main matches the live query. HEAD is symbolic to this remote's main. No unique advertised work. |
| `refs/tags/native-build-inputs-v1` | `5cc53be254fa925d5675766e534f530e77be7a85` | Commit-valued tag, also advertised by GitHub. Its commit is an ancestor of local main. Retain the immutable tag. |
| `refs/backup/pre-strip-trailers` | `dbf265692a33678756d597dca4131a9e8dc0e3e0` | Not an ancestor of local main. Its tree is exactly `9d86ad22f7792b7a3047608b2540096ac68a90ad`, also the tree of main ancestor `fc7cddd537247b1453afee8368f6bbbeb0fdc801`. This head adds no unique file snapshot. Preserve the distinct historical identity in the local ref and external all-refs bundle. Do not merge duplicate history merely to preserve this snapshot. |
| `refs/stash`, `stash@{0}` | `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2` | Retained recovery stash, created on 2026-11-27 at 08:55:18 +08:00. Message: `On main: migration-preserve-ohos-before-release-fast-forward-20261127`. Do not drop, pop or reapply it automatically. Coordinator disposition remains required. |

The main reflog records `merge release/studio-v5.0.5-interop: Fast-forward`
at 2026-11-27 08:55:20 +08:00. The previous main was
`18b8c661c3681756a85bce8666fbcc280d033117`. The old statement that release
integration was still pending locally described the pre-08:55 baseline only.
The old statement that no stashes existed described the 2026-11-26 audit only.

The recovery stash has base `18b8c661c3681756a85bce8666fbcc280d033117`.
Its tracked-file snapshot differs at:

- `ohos/entry/src/main/ets/entryability/JavaBridge.ets`
- `ohos/entry/src/main/ets/interop/InteropAbility.ets`
- `ohos/entry/src/main/ets/interop/InteropReceiver.ets`
- `ohos/entry/src/main/module.json5`
- `ohos/entry/src/main/resources/base/profile/main_pages.json`

Its third parent preserves three formerly untracked files:

- `ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets`
- `ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets`
- `ohos/entry/src/main/ets/pages/InteropIdle.ets`

This recovery snapshot is not a final reviewed source commit.

## Source HEAD and both linked worktrees — 15:29–15:38 snapshot

| Checkout | HEAD and committed tree | Working-state disposition |
| --- | --- | --- |
| `D:/MyNewProjects/qfli_java` | Main `60d97c783f29da767fafe503980812101f6aa61f`, tree `804e84e517afc1a73264d1262a0231029c8535ea` | Dirty. At 15:30:29 +08:00, porcelain listed 579 paths: 14 staged, 52 unstaged tracked and 513 untracked, with no staged/unstaged overlap. Other writers remain active. These counts do not inventory ignored files. The committed tree is not the pending working tree. |
| `D:/MyNewProjects/_wt/release-v5.0.5/qfli_java` | Release `60d97c783f29da767fafe503980812101f6aa61f`, tree `804e84e517afc1a73264d1262a0231029c8535ea` | Clean for tracked and untracked Git status. Keep intact. |
| `D:/MyNewProjects/qfli_java-native-ci` | Detached `a0e8899b377f6066bf5d512d1cd88e5d1b146290`, tree `30c32bd5c3529dffcf1298f47e6b4bd2035489c0` | HEAD is an ancestor of local main. Two unstaged modified files remain: `.trellis/tasks/archive/2026-11/11-17-native-github-build/results.md` and `.trellis/tasks/archive/2026-11/11-17-native-github-build/task.json`. Both current file blobs equal their committed local-main blobs. No unique current file snapshot at those paths. Keep the worktree and external patch intact. |

Both linked worktrees use `D:/MyNewProjects/qfli_java/.git` as their common
Git directory. Do not delete the source directory while those links remain.
Their owners must preserve any later edits before independent checkout or
explicit retirement. This peer changed neither worktree.

## Destination and core dependency limits

At 15:30–15:32 +08:00, `E:/MyNewProjects/QFLIProjects/qflistudio-java` was
clean on main `18b8c661c3681756a85bce8666fbcc280d033117`, with tree
`f176026d713149b6aa9085da483d277815fe2494` and no stash. It had only `origin`.
Both effective fetch and push URLs were
`https://github.com/azurekiln2333/qflistudio-java.git`. Its live origin query
advertised exactly the GitHub refs listed above. Its local refs were main,
origin/main, symbolic origin/HEAD, origin/release/studio-v5.0.5-interop and
native-build-inputs-v1. There were no local backup refs.

The destination matches live GitHub main, not current source main. Its
`pubspec.yaml` and `pubspec.lock` still use missing `../qfli_studio_core`
and its `vendor/re_editor` path. The portable sibling
`E:/MyNewProjects/QFLIProjects/qflistudio-core` now exists, including
`vendor/re_editor` and `vendor/xterm`. At the dependency observation it was
clean on main `ee83f1c0d72708547d0692e6cd05498d3539ce02`, tree
`10b5c6f17d04a644636fc6b70c675a982d0d9e31`, with GitHub-only origin. Its
live GitHub main remained `476a30acee21dc486ee2849dd8064a7be665e4d5`.
Neither observed core revision is an accepted final migration input.

The source working `pubspec.yaml` and `pubspec.lock` contain unpublished
`../qflistudio-core` path edits. The working YAML also adds the xterm override.
Committed source HEAD still uses the old underscore-named sibling. Merely
fast-forwarding Java to `60d97c7` would therefore not fix target dependencies.
Core final migration remains unavailable. Directory presence and clean Git
status do not establish dependency resolution, cloud success or final handoff.
No target or core files were edited by this peer.

## External recovery evidence

Pre-integration preservation location:
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/pre-integration/`.
The existing `all-refs.bundle` was created at 08:43:07 +08:00. Read-only
`git bundle list-heads` confirms that it retains the duplicate-tree backup ref,
pre-fast-forward main, release head, native input tag, remote-tracking refs
and both linked worktree HEADs. It predates the 08:55:18 recovery stash and
does not advertise that stash. Do not describe it as a backup of the stash or
of later migration edits. At 15:48 +08:00, the coordinator reported the newer
`post-reconciliation-refs-20261127.bundle` in this same directory, containing
refs and stash. This later bundle supersedes the earlier preservation gap.
Its contents were not independently validated by this peer.

The same external directory holds `pending-ohos.patch`, copies of overlapping
OHOS files recorded by the earlier preservation round, and
`native-ci-worktree.patch`. The native patch was read and still describes the
two modified archived task files. These external recovery files remain outside
publication scope. This peer did not create, replace or validate the bundle.
They do not replace publishing reviewed portable source and Trellis knowledge.
