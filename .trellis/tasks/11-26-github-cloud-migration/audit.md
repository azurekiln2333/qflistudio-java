# Migration audit evidence

## Dated correction and CI-decoupled status — 2026-11-27

Peer `w5W:p4` uses the completed 18:50–18:53 +08:00 Git observation for this
correction. No new inventory or validation accompanies this text update.
Source main was `ec941dd0757b9773cd96c8ffa1b220a3bb397d9f`, tree
`1926b86c61d9c98ad1a3ccead1f05f966662ea96`. Live GitHub main remained
`67a04f07b5bab18aa7d8be75d041cb1621a88cf5`, so source was one commit ahead.
Concurrent CI/recovery edits were uncommitted. These are dated facts, not a
later HEAD, publication, clean-state or destination-parity claim.

All five live remote queries succeeded with unchanged release/tag identities.
Release remained clean at `60d97c7`. Native remained detached at `a0e8899`
with two dirty archived-task records. The earlier claim that both records
match current main is superseded: `results.md` lacks main's cloud-only
historical warning, while `task.json` still matches. Both worktrees depend
on source `.git`. Backup/stash identities remain preserved. Three stashed
interop source files still differ from main; no stash replay/drop or worktree
retirement is authorized. See [branches.md](branches.md) for exact identities.

The frozen recovery record now supplies 108 inert payload candidates and
124 per-input dispositions in a 116-path candidate set. The independent
publication review is accepted with its limits. This is not published-clone,
content-equivalence, runtime, license or cleanup acceptance. All five core
reuse holds, the 16 private original bodies and every raw/generated exclusion
remain. See `research/recovered-source-review.md` and [cleanup.md](cleanup.md).

The 18:50 ruling in `D:/MyNewProjects/_orchestra/decisions/ci-decoupled.md`
requires non-CI work to proceed without waiting for cloud runs. After reviewed
source publication, exact pushed-SHA/tree parity, committed cloud-only rules,
preservation/cleanup records and destination acknowledgement, the coordinator
may record `migrated.json` with CI pending. `done.json` additionally requires
final-SHA CI evidence and the ruling's failure triage. Migration-caused
failures still require correction and another publication gate. Neither
marker is asserted by this audit update. No cloud failure is relabelled passed.

Core `476a30acee21dc486ee2849dd8064a7be665e4d5` is accepted for migration;
final core publication/pin replacement is follow-up, not a current blocker.
CI decoupling does not relax generated-path regeneration, owner-release or
WSL/worktree protections for any future cleanup. Target and storage state
were not re-inspected. No deletion, movement or Git write was performed.

## Published checkpoint - 2026-11-27

The shared gate accepted `67a04f07b5bab18aa7d8be75d041cb1621a88cf5` at
16:34:51 +08:00, with no problems or warnings. The coordinator independently
queried GitHub main, then fast-forwarded the clean destination from `18b8c66`.
Source and destination had tree `aa54021f7325042beb960ef7c06934a887126345`,
966 identical tracked entries and 597 Trellis entries. Both porcelain outputs
were empty at inspection. Target Codex w6P:p1 independently confirmed the
same checkpoint through Herdr. Target origin fetch and push are GitHub-only.
Source retains its five legacy remotes; no non-GitHub publication occurred.

Native run `45966775345` and OHOS verifier `45968648636` succeeded. Interop
run `45966774971` succeeded. Cloud checks `45966775631` failed on two EOF
blank lines and SDK tooling lock resolution. Package runs `45966774824` and
`45968648558` failed. No successful six-platform installer result is implied.
See `cloud-evidence.md` for the artifact and job ledger.

The 17:00 core-last ruling accepts core
`476a30acee21dc486ee2849dd8064a7be665e4d5` for this migration. Final core
publication and the consumer pin bump are follow-up work, not current blockers.
Recovery publication and real package/check results remain open. The original
source directory, linked worktrees, private backups and all cleanup holds remain.

The inventory below is dated historical evidence and predates this checkpoint.

## Dated Git and dependency inventory — 2026-11-27

Herdr peer `w5W:p5` rechecked Git metadata at 15:29–15:38 +08:00
(07:29–07:38 UTC). See [branches.md](branches.md) for every ref, URL,
worktree and recovery disposition. This peer made no fetch, pull, Git write
or target edit. No WSL or `build/wsl` inspection, local build, test, analyzer,
dependency operation or artifact download was performed.

Later coordinator update, recorded at 15:48 +08:00 on 2026-11-27: source main
advanced to `468561dc2013c0b39ff532f65f48591ad5e83047` through the interop
commit. The coordinator reported
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/pre-integration/post-reconciliation-refs-20261127.bundle`
containing refs and retained stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2`.
This supersedes the earlier pending-bundle statement. The source SHA, tree,
counts and comparisons below are the 15:29–15:38 snapshot, not the later source
state. No new tree, status, remote audit or bundle validation was performed.
Final acceptance remains pending.

- At the inventory snapshot, source main was `60d97c783f29da767fafe503980812101f6aa61f`, committed tree `804e84e517afc1a73264d1262a0231029c8535ea`. The reflog records a fast-forward from `18b8c661c3681756a85bce8666fbcc280d033117` to the release head at 08:55:20 +08:00 on 2026-11-27. Local release integration is complete, not pending. Publication to GitHub main remains pending.
- Live unfiltered `git ls-remote --symref` queries succeeded for cnb, gitcode, gitee, github and gitlab. All five still advertise main at `18b8c661c3681756a85bce8666fbcc280d033117`. Only GitHub additionally advertises release `60d97c783f29da767fafe503980812101f6aa61f` and tag `native-build-inputs-v1` at `5cc53be254fa925d5675766e534f530e77be7a85`. No other refs or tags were advertised. All source fetch and push URLs were inspected without changing them.
- The complete local ref inventory contains two branches, eleven remote-tracking refs, one tag, one backup ref and one stash ref. The recovery stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2` remains at `stash@{0}`. It was created at 08:55:18 +08:00 before the fast-forward and retains five tracked OHOS file changes and three formerly untracked files. Do not drop or replay it automatically.
- Backup ref `refs/backup/pre-strip-trailers` remains at `dbf265692a33678756d597dca4131a9e8dc0e3e0`. It is outside main's ancestry, but its tree `9d86ad22f7792b7a3047608b2540096ac68a90ad` equals the tree of main ancestor `fc7cddd537247b1453afee8368f6bbbeb0fdc801`. Its file snapshot is not unique. Retain the historical identity in the ref and external all-refs bundle without merging duplicate history. The original `all-refs.bundle` predates the recovery stash and does not advertise it. The later coordinator-reported `post-reconciliation-refs-20261127.bundle` contains refs and stash, as recorded above.
- The release worktree is clean at `60d97c783f29da767fafe503980812101f6aa61f`. The native-CI worktree remains detached at main ancestor `a0e8899b377f6066bf5d512d1cd88e5d1b146290`. Its only two dirty archived task files exactly match their committed local-main blobs. Preserve both linked worktrees and the external native patch. Both worktrees depend on the source `.git` directory.
- At the inventory snapshot, source main was dirty. At 15:30:29 +08:00, status listed 579 paths: 14 staged, 52 unstaged tracked and 513 untracked, without staged/unstaged overlap. This count excludes ignored files and may change while peers work. The source HEAD tree does not represent these pending edits.
- Destination `E:/MyNewProjects/QFLIProjects/qflistudio-java` remains clean at main `18b8c661c3681756a85bce8666fbcc280d033117`, tree `f176026d713149b6aa9085da483d277815fe2494`, with no stash or backup ref. Its only remote is origin. Both effective fetch and push URLs are `https://github.com/azurekiln2333/qflistudio-java.git`. Its live origin query matches the GitHub advertisement above. It matches GitHub main, not current source main, and is not a final verified handoff.
- Target Java still declares missing `../qfli_studio_core` in its manifests. The correctly named sibling `qflistudio-core` now exists, including `vendor/re_editor` and `vendor/xterm`. It was clean at local main `ee83f1c0d72708547d0692e6cd05498d3539ce02`, tree `10b5c6f17d04a644636fc6b70c675a982d0d9e31`, with GitHub-only origin. Live core GitHub main remained `476a30acee21dc486ee2849dd8064a7be665e4d5`. Neither revision is an accepted final migration input. Source working manifests contain unpublished portable-path edits, but committed source HEAD still uses the old path. Core final migration remains unavailable.

## Historical baseline — 2026-11-26

The peer-audit sections below, through the VHDX review, retain the
2026-11-26 baseline. Their present-tense wording is historical, not a current
status claim or permission to repeat local checks. The dated update above
supersedes their Git and dependency-state claims. Current cloud evidence is
maintained separately in [cloud-evidence.md](cloud-evidence.md).

Four existing Herdr Pi peers used gpt-6.1-sol. All communication used Herdr. One transport-failed peer was retried on the same model and completed. No local build, test, analyzer, dependency installation, artifact download or WSL mutation was run.

## Git — source peer w5W:p2

- Live source remotes cnb, gitcode, gitee, github and gitlab, plus destination origin, all advertise main at 18b8c661c3681756a85bce8666fbcc280d033117.
- GitHub additionally advertises release/studio-v5.0.5-interop at 60d97c783f29da767fafe503980812101f6aa61f, one commit ahead of main. Its worktree D:/MyNewProjects/_wt/release-v5.0.5/qfli_java is clean.
- refs/backup/pre-strip-trailers points to dbf265692a33678756d597dca4131a9e8dc0e3e0, outside main and not advertised by queried remotes. Establish content equivalence or preservation before cleanup.
- Detached D:/MyNewProjects/qfli_java-native-ci is at a0e8899b377f6066bf5d512d1cd88e5d1b146290, already an ancestor of main. Its archived native-task results.md and task.json contain uncommitted changes.
- Source main has five modified OHOS files and untracked source, helpers, tasks and evidence. No staged changes or stashes were reported. No exhaustive dangling-object audit was performed.

## Trellis and generated data — source peer w5W:p4

- 22 of 31 spec files are ignored and untracked. Root .gitignore:94–103 also hides workflow, scripts, configuration, journals and the bootstrap task.
- .gitignore:119–121 hides authored research along with disposable evidence. Preserve decisions and handoff notes selectively. Preserve local identity/runtime exclusions from .trellis/.gitignore:2–8.
- Tracked task manifests reference missing context in the target. Examples: 10-09-java-tutorial-rewrite/implement.jsonl:1 and 10-22-offline-ide-completeness/implement.jsonl:2,4,6–7.
- Archived 11-17-native-github-build implement/check manifests still reference its former unarchived directory. Repair after identifying the archived evidence.
- Do not blanket-clean build/: merge-backup-20261118 holds a Trellis backup and native-ci-worktree.diff; core-work holds source directories and authored reports; wsl holds a registered image.
- Preserve pending OHOS background interop source, tool verification source and the two CI helper drafts after review. Review/redact output/device-bg captures before retaining only useful evidence.
- Target lacks generated offline packs/native inputs and Android wrapper files. Cloud bootstrap must restore or regenerate them from verified inputs.

## GitHub CI — source peer w5W:p3

- Native OpenJDK run 44166620205 succeeded at commit 41cbb8c with four Android/OHOS arm64-v8a/x86_64 jobs. Follow-up OHOS verification run 44169728170 succeeded. Earlier run 44166620032 failed before those outputs existed.
- Branch interop run 44713004619 succeeded at 60d97c7. Its two Node host-contract tests do not establish a main-branch Flutter or device gate.
- No application package workflow exists on main. No Flutter analysis/test or six-platform installer run was found.
- tools/ci_app_package.py imports missing ci_app_installers and calls missing ci_native_inputs.restore. Its eight architecture-specific targets conflict with the existing six-platform universal-package requirement.
- Android armeabi-v7a native inputs remain missing. Production signing availability and installer execution remain unverified. Draft unsigned/ad hoc outputs are not production installation evidence.
- The successful native run exposes four runtime artifacts and four diagnostic artifacts. Reported expiry is 2026-12-01 around 20:18–20:28 UTC. Retention is 14 days with no scheduled refresh. No artifact contents were downloaded.

## Destination and WSL — source peer w5W:p5

- Target is clean on main at the shared SHA, tree f176026d713149b6aa9085da483d277815fe2494, with GitHub-only origin. Destination Codex independently acknowledged these facts through Herdr and awaits final handoff.
- pubspec.yaml:13–26 and pubspec.lock:360–370 use missing target sibling qfli_studio_core. Core coordinator supplied the portable qflistudio-core folder contract, retaining the package name. Core final migration SHA remains pending.
- Registered qfli-java-build image: D:/MyNewProjects/qfli_java/build/wsl/qfli-java-build/ext4.vhdx, 84,817,215,488 bytes (78.99 GiB by file length). Image contents and unique source inside remain uninspected.
- Registered qfli-terminal-test, qfli-terminal-al3-clean and qfli-terminal-al3-test images belong under the separate qflistudio checkout. They are outside Java deletion ownership. Ubuntu registration has no VHD identified by the bounded registry/path inspection.
- Lua and Dart coordinators acknowledged Java ownership of qfli-java-build and will not delete it. Dart also requires preservation of guest-only source/config before distribution-specific cleanup. Cross-product shared resources remain intact.

## Read-only VHDX review — 2026-11-26

- The registered qfli-java-build distribution is stopped. Its BasePath is exactly D:/MyNewProjects/qfli_java/build/wsl/qfli-java-build.
- The directory contains only ext4.vhdx. Host file length and qemu-img actual-size are both 84,817,215,488 bytes. QEMU reports a 1 TiB virtual size, 1 MiB clusters and a clear dirty flag. A read-only `qemu-img check` reports zero container check errors. These checks do not verify ext4 contents or prove that there are no guest-only files.
- Repository documentation confirms the guest was used for an OpenJDK `make images` build. The image held a JDK image with modules, launchers, licenses and a source archive. The distribution also contains its Linux system and build environment. Documentation does not inventory current contents, user home directories or local configuration.
- No offline ext4 reader is installed. The distribution was not started or mounted. The VHDX was not changed. Guest-only data is therefore still unverified.
- Candidate cleanup target after GitHub parity: the single registered `qfli-java-build` distribution at this BasePath, not the repository `build/` tree. Before unregistering it, perform a read-only guest file inventory and migrate or back up any unique source/config. Then remove only this named WSL distribution through WSL lifecycle tooling; do not manually delete its VHDX while registered. Other distributions and the Ubuntu registration are excluded.

## Current completion gates — 2026-11-27

Non-CI migration acceptance is not declared here. The dated checkpoint proves
parity only for `67a04f0`, not later source/recovery edits. Coordinator source
review, gated publication, exact pushed-SHA/tree parity, committed cloud-only
rules, preservation records and destination acknowledgement remain the
non-CI acceptance steps. CI may remain pending in `migrated.json` under the
18:50 ruling. Final-SHA evidence and failure triage remain requirements for
`done.json` and honest delivery reporting. The accepted core pin is available;
the final core bump is not a migration blocker.

Preserve the recovery stash, duplicate-tree backup identity and linked
worktrees. Preserve every generated/private/raw and core-reuse hold.
The 2026-11-26 WSL observations above were not rechecked in this round. They
supply no permission to start, move, unregister or delete WSL storage.
