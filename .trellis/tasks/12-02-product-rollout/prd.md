# Java product rollout

## Authorization and goal

The user approved execution on 2026-12-02 of sections 0, 1 and 2 of
`qflistudio-next/.trellis/tasks/12-02-product-rollout/prd.md`, including the
later PR-before-merge and recycle-directory corrections through `b0cd70c`.
Deliver portable collaboration rules, complete Trellis metadata, factual UI
copy and centrally consumable unsigned application artifacts.

## Requirements

1. Follow the global/project/workflow reading order. Main uses gpt-6-astra ultra;
   all four workspace Pi use newapi/gpt-6.1-sol with thinking max.
2. Copy the approved collaboration section into AGENTS.md, including PR CI,
   PowerShell/MSYS slash-command handling and recycling instead of deletion.
3. Review Trellis 0.6.17 files and publish portable `.codex` configuration and
   applicable version/template metadata. Preserve user `icon/` untracked.
4. Replace defensive UI copy with factual coverage/status in matching locales.
   Preserve tutorial technical facts and meaningful uncertainty in content.
5. Produce a release APK for arm64-v8a and x86_64 without production signing
   material. The user explicitly approved this two-ABI scope on 2026-12-02.
   Three-ABI/ARMv7 support remains a separate follow-up. State the supported
   architectures directly and retain strict checks for both shipped ABIs.
6. Produce an unsigned OHOS HAP and APP with Hvigor assembleApp. Retain empty
   signingConfigs, bundleName com.azurekiln.qfli.java and strict native checks.
7. Publish `.github/release-artifacts.json` with schema 1, main, correct workflow,
   artifact globs, APK applicationId and OHOS bundleName/HAP/APP globs.
8. Build/test workflows run on pull_request. Code/workflow changes use a branch
   and PR. All PR CI must succeed before merge. Commit and push each completed
   change with a short English imperative Conventional Commit.
9. Fix hosted CI failures without suppressing assertions. Baseline53 remains
   historical failed evidence, not a passing test result.
10. Inventory branches, registered worktrees and open PRs. Retire merged branches;
    archive obsolete unmerged tips with pushed archive tags. Recycle temporary
    worktrees after detaching. Report worktrees outside Temp without moving them.
11. Rewrite user-facing README.md in English, docs/README.zh-CN.md in Simplified
    Chinese and docs/README.zh-TW.md in Taiwan Traditional Chinese. Apply rollout
    section 5 and the approved ste-zh skill's Chinese-smooth mode. Use the actual
    UI product name and aligned facts/sections. Move development/CI/signing and
    acceptance information into docs/development.md without information loss.
    Commit each document separately and update old references plus hosted lint.

## Acceptance

- Exact current main SHA has successful GitHub-hosted workflows and jobs.
- APK and unsigned HAP/APP are uploaded and discoverable through the manifest.
- No open PR remains; only main/origin/main branches remain.
- Task evidence records commits, run/job IDs, conclusions, signing status,
  branch dispositions and recycle paths.
- No local build/test/analyzer/install/artifact download or WSL execution occurs.
- Three user READMEs each contain 40-100 lines with the required language links,
  accurate available features/platforms and a developer-documentation link.

## Boundaries and starting evidence

Starting main is `2bc9195021c8ba99de48e10f44e606379716ba4d`. Hosted checks
`46565590739` and packages `46565590835` failed. Windows/OHOS/Linux repairs
passed at that revision; Flutter tests and Android require investigation.
Initial pending paths are `.gitignore`, `.trellis/.version` and user `icon/`.
One remote release branch and no extra target worktree or PR were observed.
Old source stashes, backup refs, worktrees and WSL remain outside this task.
Production signing belongs to qflistudio-release. This task implies no new core
wave. Temporary files use the approved Temp directory and are recycled, not
deleted by agents.
