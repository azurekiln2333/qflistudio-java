# Workflow coverage and branch inventory

Date: 2026-12-02. Review scope: read-only coverage and trust-boundary review for
`.github/workflows/**`, plus local/remote branch, worktree, and open-PR inventory.
The branch/worktree/PR inventory below is a non-atomic CLI/API snapshot collected
on 2026-12-02 during the 01:35 UTC inspection session. It records feature SHA
`6493c61e54c1a9e24d413eccd0ec14ea840dc8c3` and main SHA
`16e6f822d28e5a68ff2b37222bd7dba4f54452ed`. The feature branch later advanced
first to `fee68595eeb2f12fcaa218c854c494b02ea5b769`; the inventory is not a
current-state assertion. The only file added by this review is this research
record. No workflow, collector, test, package helper, `icon/`, staging, commit,
push, cleanup, or local validation was performed.

## Main handoff before any further edit

No workflow edit is requested from this review. The coordinator's workflow unit is
present at `6493c61e54c1a9e24d413eccd0ec14ea840dc8c3`.

The one concrete hardening issue is in the existing manual path of
`verify-native-artifacts.yml`: `scripts/verify-ohos-artifact.py` validates the
workflow ID, repository, completion, success, and artifact contents for an
explicit `source_run`, but it does not require that run's `head_branch` be
`main` or that its event be `push`/`schedule`. The automatic `workflow_run` path
has those restrictions in the YAML. Before using manual verification as trusted
main evidence, either:

1. make the explicit `source_run` path enforce the same owned-main push/schedule
   constraints and check out the trusted main source, or
2. keep this workflow main-only and create a separate, explicitly non-release PR
   verifier that binds its result to the PR head SHA and is never consumed by
   packaging or cloud evidence.

Do not add a generic PR trigger to this verifier. A PR native artifact must not
become a trusted main/release input through a shared verification path.

## Workflow coverage

| Workflow | Current routes | Review result |
| --- | --- | --- |
| `cloud-checks.yml` | `push` on `main` and `ci/app-package-*`; `pull_request`; manual dispatch | Both push and PR path filters include `README.md`, `docs/**`, and `.codex/**` at lines 29-31 and 56-58. Docs-only commits on main and docs-only PR changes therefore receive hosted source checks. |
| `app-package.yml` | `push` on `main` and `ci/app-package-*`; `pull_request`; `workflow_run` from `Native OpenJDK`; manual dispatch | Both push and PR path filters include `.github/release-artifacts.json` at lines 22 and 40. Direct PR package jobs remain available. The downstream `workflow_run` route is restricted to a successful owned main Native OpenJDK run and rejects a pull-request source event. |
| `native-build.yml` | `push` on `main` and `ci/native-build-*`; `pull_request`; weekly schedule; manual dispatch | Native source changes receive a PR build. The matrix remains only `arm64-v8a` and `x86_64`; no ARMv7 support is inferred. Artifacts from PR runs are not automatically promoted into the trusted main package chain. |
| `interop-check.yml` | `push` on `main` and `release/**`; `pull_request`; manual dispatch | PR coverage is limited to the listed OHOS interop paths, which matches this workflow's host-contract scope. |
| `verify-native-artifacts.yml` | `workflow_run` from `Native OpenJDK`; manual dispatch with optional `source_run` | Automatic route is main-only and requires a successful owned `push` or `schedule` run. There is no PR route, which avoids treating PR-produced native artifacts as release evidence. The explicit manual `source_run` gap is recorded above. |
| `cloud-evidence.yml` | `workflow_run` from four owned workflows on `main`; manual dispatch | The job requires the owned repository, `main` head branch, and a non-`pull_request` source event. It does not collect PR evidence. This is the correct trust boundary for release/main evidence. |
| `flutter-baseline.yml` | manual dispatch only | This remains a controlled old-source comparison experiment, not a required current check. Preserve the historical comparison's 53 failed tests as failed evidence. Do not convert them into a pass or use them as current CI acceptance. |

### Native and package PR route assessment

`Native OpenJDK` does have a meaningful PR route for compiling and validating
native changes. Its uploaded PR artifacts are not accepted by the automatic
`verify-native-artifacts` route because that route listens only for successful
main `push`/`schedule` runs. `Application packages` does run directly on a PR,
but its mobile native-input restore selects a compatible successful main native
run when `native_run` is blank. The helper compares the native recipe and staging
inputs against the package checkout and fails closed if those inputs differ.
This keeps PR package checks from silently consuming an unrelated or untrusted
native artifact, although a PR that changes the native recipe requires a new
trusted main-native input before the package route can pass.

A future PR-native verification route should be isolated from the release route.
It must bind the source run, artifact provenance, and checked-out PR SHA; it must
not feed `app-package.yml`, `cloud-evidence.yml`, or any signing/release consumer.
The current no-PR route is therefore intentional, not missing coverage.

## Manual baseline disposition

`flutter-baseline.yml:3-5` describes a controlled current-environment comparison
and exposes only `workflow_dispatch`. It is not attached to `push` or
`pull_request`, so it cannot block rollout PRs or docs-only main commits.

The task requirement explicitly preserves the historical baseline comparison's
53 failed tests as failed evidence. “Baseline53” denotes that failure count, not a
GitHub Actions run ID. No baseline rerun or result reinterpretation was performed.

## Branch inventory snapshot: feature `6493c61e`, main `16e6f822`

Inventory was read from local Git metadata and the successful GitHub PR query at
those exact revisions during the 2026-12-02 01:35 UTC inspection session. The
queries ran sequentially, not as an atomic snapshot. This is a historical record,
not a statement about later branch tips. The feature tip has since advanced to
`3351b62cb6385340d69702e83bc1d0efe283f2a5`.
The remote listing endpoint later hit a TLS handshake failure, so no repeated
remote request was made.

| Ref | Commit | Disposition/evidence |
| --- | --- | --- |
| `feat/product-rollout-20261202` | `6493c61e54c1a9e24d413eccd0ec14ea840dc8c3` | Current checkout, tracking `origin/feat/product-rollout-20261202`. It is 10 commits ahead of local `main` and has no commits unique to `main` in the local comparison. |
| `origin/feat/product-rollout-20261202` | `6493c61e54c1a9e24d413eccd0ec14ea840dc8c3` | Cached remote-tracking ref agrees with the current feature tip. |
| `main` / `origin/main` | `16e6f822d28e5a68ff2b37222bd7dba4f54452ed` | Main baseline. The feature branch is based on and ahead of this ref. |
| `docs/readme-20261202` | `7927d87cf1ebb71dbc6963829ac13ec485207315` | Readme worktree branch. It is an ancestor of the feature branch and is five commits behind the feature tip in the local comparison. Its worktree is dirty and belongs to the documentation unit. Preserve it. |
| `origin/release/studio-v5.0.5-interop` | `60d97c783f29da767fafe503980812101f6aa61f` | Stale remote release tip. It is an ancestor of local `main`; no branch deletion or archive action was taken. |
| `origin/HEAD` | `origin/main` | Cached remote default-branch pointer. |

The configured `origin` fetch and push URLs are both
`https://github.com/azurekiln2333/qflistudio-java.git`.

## Worktree inventory snapshot: feature `6493c61e`, main `16e6f822`

| Worktree | Branch and state | Disposition |
| --- | --- | --- |
| `E:/MyNewProjects/QFLIProjects/qflistudio-java` | `feat/product-rollout-20261202` at `6493c61e...` | Current shared checkout. At review time, uncommitted paths included `test/java_web_environment_page_test.dart`, `tools/ci_app_package.py`, and untracked `icon/`. These paths were not edited. |
| `E:/MyNewProjects/Temp/qflistudio-java-readme-20261202` | `docs/readme-20261202` at `7927d87...` | Approved Temp worktree, dirty documentation changes: `README.md`, `docs/README.zh-CN.md`, `docs/README.zh-TW.md`, `docs/development.md`, and `.trellis/spec/guides/readme-localization.md`. No move, detach, cleanup, or overwrite was performed. |

No additional registered target worktree was observed. The external readme
worktree is inside the approved Temp root and must remain under its owning
writer's control until the coordinator completes the documented recycle gate.

## Open PR inventory snapshot: feature `6493c61e`, main `16e6f822`

GitHub returned one open PR:

- PR #1, `feat(release): deliver Java product rollout`
- URL: `https://github.com/azurekiln2333/qflistudio-java/pull/1`
- base: `main` at `16e6f822d28e5a68ff2b37222bd7dba4f54452ed`
- head at inventory snapshot: `feat/product-rollout-20261202` at
  `6493c61e54c1a9e24d413eccd0ec14ea840dc8c3`
- state: open; GitHub reported `MERGEABLE` with `UNSTABLE` merge state

The observed PR checks were still changing during the query. The relevant
hosted run IDs were:

- Cloud checks PR run `46787148383`: completed `failure`. The source and
  packaging-contract job succeeded, while Flutter analysis and tests failed.
- Application packages PR run `46787148363`: still reported `in_progress` by
  the run-list snapshot. The PR check rollup had already reported Linux and
  Windows success, OHOS failure, and other matrix jobs still in progress.
- Native OpenJDK PR run `46787148341`: still reported `in_progress`, with the
  four supported Android/OHOS ABI matrix jobs active in the snapshot.

These are status snapshots, not green evidence. The coordinator must re-query
run conclusions and failed logs after the hosted jobs settle. The historical
main failures remain historical, including application package run
`46565590835` and cloud checks run `46565590739` at
`2bc9195021c8ba99de48e10f44e606379716ba4d`; this review did not relabel them.

## Validation boundary

No local build, test, analyzer, formatter, syntax check, content lint,
dependency/SDK install, artifact download, WSL operation, commit, push, branch
switch, or cleanup was performed. This document records source review, Git
metadata, and GitHub API/CLI metadata only. Hosted validation remains pending
until the coordinator reviews the settled PR checks.
