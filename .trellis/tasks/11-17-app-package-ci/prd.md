# Package app installers for six platforms on GitHub Actions

## Supersession note - 2026-11-27

The unified directive at
`D:/MyNewProjects/_orchestra/qfli-unified-migration.md` supersedes the earlier
publication and verification policy in this legacy PRD:

- Publish only to GitHub, through the coordinator-owned push gate. Do not
  publish to the other four remotes.
- Retain remote branches. The earlier requirement to delete every branch
  except `main` no longer applies.
- Run all checks, analysis, tests and builds on GitHub-hosted runners only.
  The earlier exclusion of analysis/test gates from CI no longer applies.

The text below remains historical requirements evidence, including the old
five-remote goal, R10, A8, analysis/test exclusion and planning decisions. Those
superseded clauses are not active instructions. Preserve the Android ABI and
package-format contracts in R1-R3 and A3: one universal APK containing
`arm64-v8a`, `armeabi-v7a` and `x86_64`, with a native JDK for every packaged ABI.
All other package-format contracts remain unchanged unless separately reviewed.
The missing `armeabi-v7a` runtime remains an explicit delivery gate. The
migration coordinator owns the parent task's `branches.md` and
`cloud-evidence.md`; this legacy PRD does not define or edit those records.

## Goal

Build installable QFLIJVMX packages for Android, iOS, OHOS, Linux, Windows and
macOS on GitHub Actions. Deliver the workflow on `main` of all five remotes
together with the pending wrap-up merge.

## Background

- Before this task the repository has two workflows, both on `github/main`
  only: `native-build.yml` (Native OpenJDK inputs for Android and OHOS) and
  `verify-native-artifacts.yml` (OHOS artifact verification). Neither builds an
  application package.
- Local `main` (`9632d0f`) holds six unpublished commits. `github/main`
  (`a0e8899`) holds ten commits that local `main` lacks. The other four remotes
  stay at `5cc53be`.
- The app needs the Flutter-OH fork on every platform: `lib/main.dart:102`
  uses `TargetPlatform.ohos`. Dart is `^3.11.5` (`pubspec.yaml`).
- The app depends on the sibling checkout `../qfli_studio_core` (pushed head
  `573d1b6eecf1c2b392ad753264a5a09f62f8335e`).
- Java EE packs under `assets/spring_boot/3.5.16/` and `assets/javaee8/` are
  git-ignored but declared as Flutter assets. `tools/prepare_javaee_packs.py`
  materialises them from lock files.
- Desktop packages use a host JDK. Android and OHOS packages bundle OpenJDK
  17.0.20 from `Native OpenJDK` artifacts (14-day retention). iOS has no Java
  runtime.
- `ohos/build-profile.json5` is tracked and names local signing material.
- Sibling projects `qfli_lua` and `qfli_dart` already build such packages. Their
  recipes are recorded in `research/sibling-app-ci.md`.

## Requirements

- R1: One workflow builds one package job per platform: `android`, `ios`,
  `ohos`, `linux`, `windows` and `macos`. A failed job does not cancel the
  others. Each package covers every architecture of its platform; no job
  splits a platform into per-architecture packages.
  - Android: one universal APK for `arm64-v8a`, `armeabi-v7a` and `x86_64`.
  - iOS: `arm64`. OHOS: `arm64-v8a`.
  - Linux and Windows: `x86_64` only. Flutter has no 32-bit desktop target.
  - macOS: one universal app for `x86_64` and `arm64`.
- R2: Package formats: Android `.apk`; iOS unsigned `.ipa`; OHOS unsigned
  `.hap`; Linux `.tar.gz` and `.deb`; Windows `.zip` and installer `.exe`;
  macOS `.dmg` holding the ad hoc signed app.
- R3: Android and OHOS packages contain the native JDK for every packaged ABI.
  The job takes each JDK from a verified `Native OpenJDK` artifact whose recipe matches the
  packaged commit. The job fails with a clear message when none exists.
- R4: Every job publishes its packages with `SHA256SUMS` and `provenance.json`
  (commit, run, core commit, Flutter revision, target, signing state, native
  input source, device verification state).
- R5: Inputs are pinned: actions by commit SHA, core commit, Flutter tag and
  commit, OHOS command-line tools checksum. Permissions stay read-only.
- R6: The workflow runs on pushes to `main` and `ci/app-package-*` that touch
  application or packaging paths, and on manual dispatch with a target filter.
- R7: Each job writes a summary with the download link, signing state and
  validation scope. Failures surface as annotations.
- R8: The CI build never uses or publishes local signing material. The CI copy
  of the OHOS profile has its signing configuration removed.
- R9: The three READMEs and a backend spec describe the workflow, its outputs
  and its limits. Chinese text follows the controlled Chinese rules.
- R11: Every JavaScript action runs on Node.js 24 or later. Native and
  verification workflows move to such releases before the package workflow.
- R10: The wrap-up merge joins both histories without force-push. `main`
  reaches all five remotes. Remotes keep only `main`. Commits use conventional
  subjects and carry no AI attribution.

## Acceptance criteria

- A1 (R1, R6): A GitHub run of the workflow shows one job per target.
- A2 (R2, R4): Each successful job exposes an artifact with the package files,
  `SHA256SUMS` and `provenance.json`.
- A3 (R3): The APK holds `lib/<abi>/libqfli_*.so` and `assets/jdk-<abi>.zip` for
  `arm64-v8a`, `armeabi-v7a` and `x86_64`. The HAP holds the arm64-v8a JDK libraries and rawfile data.
- A10 (R11): No workflow run reports a Node.js 20 deprecation annotation.
- A4 (R5): actionlint or an equivalent YAML check, `bash -n`, Python syntax
  checks and `git diff --check` pass. Every `uses:` names a full commit SHA.
- A5 (R7): Failed jobs report a concrete cause in an annotation or summary.
- A6 (R8): The published HAP is unsigned. No job reads a signing secret.
- A7 (R9): README sections exist in three languages. The Chinese linter passes.
- A8 (R10): `git ls-remote --heads` shows only `main` on each remote, all at
  the same commit. The pushed range has no attribution line.
- A9: Observed run results are reported per target, including failures.

## Out of scope

- Store publishing, GitHub Releases and production signing secrets.
- Analysis or test gates in CI.
- OHOS x86_64 HAP, Linux arm64, Windows arm64, 32-bit desktop and Web packages.
- Proof of execution on a device or emulator.
- Changes to the native JDK recipes for existing ABIs. An `armeabi-v7a`
  recipe is in scope only to satisfy R1; it needs its own review gate.

## Planning status

The user approved task creation and direct implementation after planning on
2026-11-17. The user chose five-remote delivery and commits without AI
attribution. No product decision remains open.

On 2026-11-18 the user chose one package per platform with all architectures
included, and `x86_64` for Linux and Windows. The user ordered the delivery:
merge `github/main` into `main`, move actions to Node.js 24, then push to all
five remotes. Open item: `Native OpenJDK` builds no `armeabi-v7a` runtime yet.
