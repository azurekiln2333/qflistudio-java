# Publication review — 2026-11-27

Active task: `.trellis/tasks/11-26-github-cloud-migration`.
Reviewer: Herdr `w5W:p2`; coordinator: `w5W:p1`.

## Scope and evidence boundary

Read `check.jsonl`, its referenced policy/spec/audit, and the parent PRD,
design and implementation plan. Reviewed tracked and non-ignored untracked
publication candidates using source text and Git/file metadata. Portable
`.trellis/` and `.agents/skills/` received particular attention. Existing
`cleanup.md`, `research/trellis-preservation-20261127.md`, and exact candidate
and tracked-exclusion inventories remain the baseline; this report records
only the review delta.

Initial inspected HEAD was `60d97c783f29da767fafe503980812101f6aa61f`, tree
`804e84e517afc1a73264d1262a0231029c8535ea`. A later coordinator checkpoint
was `468561dc2013c0b39ff532f65f48591ad5e83047`, tree
`fb81412dc3c0f5c405bbe45602c6b7072ca2c705`. Neither identifies the complete
dirty publication candidate. Other agents are editing concurrently.

No local build, test, analyzer, formatter, syntax/content check, dependency
installation, artifact download, device probe or WSL startup ran. No Git
writes occurred. The reviewer did not enter `build/wsl`, raw
`output/device-bg/`, other raw capture trees or the private prior backup.
Binary fixtures and app icons were classified from tracked source references
and file/Git metadata, not executed or unpacked. This is bounded human source
review, not a cloud security pass or exhaustive history/binary clearance.

## Four accepted findings and remediation authority

The user accepted these four findings and authorized edits to these four
exact files after this report was written. Original bytes must first be
copied to unique, non-overwriting private backup paths. No `.gitignore`,
unrelated source or other agent's report may be edited by this reviewer.

| Exact repository path | Finding and required disposition |
| --- | --- |
| `.trellis/tasks/10-22-offline-ide-completeness/research/family-evidence-refresh-20261024.md` | Pre-edit line 188 contains a private wireless-device endpoint. Redact only the endpoint; preserve owner attribution, device-visibility correction and acceptance limits. This is an untracked publication candidate, not an already tracked file. |
| `.trellis/tasks/10-13-spring-boot-ohos/notes/stage2-ohos-probe.md` | Pre-edit lines 40–81 contain raw signing failure output, user-specific signing paths and generated signing-material names. Replace those identifiers with a concise historical signing-blocker account. Keep package/probe findings and the open device gate. Do not instruct future writers to commit signing credentials. This file is already tracked. |
| `.trellis/tasks/10-22-offline-ide-completeness/research/java-shared-debugger-jdk17-prior.json` | Contains a raw debugger event transcript, encoded scratch paths, transient listener/thread/request state and captured output. Retain the historical check outcomes, helper hash, runtime identity and cleanup conclusion. Replace raw transport/output with a concise historical summary and explicit host-only evidence limits. |
| `.trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/preparation-report.json` | Contains raw workstation memory/timing observations and obsolete per-run readiness/grant state. Preserve authored protocol/custody/selection policies, source hashes, historical pure-control findings and unrun gates. Replace transient machine/grant sections with historical conclusions; do not leave a replayable approval or current-readiness claim. |

Status at report creation: remediation authorized, private backup pending.
The four source remediations are now written. Exact backup receipts and changed
paths appear below. No secret values are reproduced in this report. Cloud
checks and final publication-tree review remain pending.

## Prior fixes and remaining coordinator gates

- Current `ohos/build-profile.json5` has empty `app.signingConfigs` and no
  product `signingConfig` or signing-material/password fields. Its inspected
  index version still contains the old signing entries. The coordinator must
  publish the sanitized bytes, not the old index version.
- Current `tools/power-report/capture_scenario.ps1` parameterizes the device
  target. Current `tools/power-report/ohos-power-verification-report.md` and
  `.trellis/tasks/10-15-open-performance/notes/perf.md` redact the previously
  reported device address. Their inspected index versions still contain the
  prior private markers. Keep these fixes and stage only reviewed bytes.
- Current sanitization does not revoke historical signing credentials or
  erase published history. The signing/security owner must decide rotation
  or revocation. Secret-bearing originals, patches and bundles stay private.
  The reviewer did not rewrite history or inspect private signing stores.
- Fourteen previously tracked raw paths were absent from the worktree but
  remained in the index inspected before the four remediations. Their exact
  paths are recorded in
  `research/trellis-tracked-exclusions-20261127.txt`, reproduced below.
  The coordinator must exclude them from the publication tree. The prior
  preservation peer reports that original bytes are in its private backup;
  this reviewer did not reopen that raw evidence.

### Exact previously tracked exclusions

All paths below are under
`.trellis/tasks/10-22-offline-ide-completeness/research/`:

- `java-baseline-jdk17.json`
- `java-debugger-ohos.jpeg`
- `java-final-analysis.log`
- `java-final-core-content-tests.log`
- `java-final-full-test-supplementary-failure.log`
- `java-final-full-test.log`
- `java-final-host17-audit.json`
- `java-final-host17-rerun.json`
- `java-host17-audit.json`
- `java-main-ohos.jpeg`
- `java-ohos-x64-catalog-before-tmp-fix.json`
- `java-ohos-x64-catalog-final.json`
- `java-ohos-x64-runtime-acceptance.json`
- `java-tools-ohos.jpeg`

Do not restore raw private bytes merely to make an old research link resolve.
Curated conclusions remain durable; old local successes are not current CI.

## Publishable candidates and deliberate fixtures

Use `research/trellis-candidate-paths-20261127.txt` as the existing exact
portable candidate inventory, not permission for indiscriminate staging.
Subject to the four remediations, portable workflow/config, agent definitions,
scripts, specs, task plans/archives, authored research/source snapshots,
patches, fixture manifests and journals remain preservation candidates.
`.agents/skills/` contains portable definitions/references, not agent runtime
state. `.trellis/config.yaml` disables automatic session commits.

Keep local identity, `.trellis/.runtime/`, `.agents/.runtime/`, template/version
management state, caches, credentials, raw captures and generated execution
outputs excluded. Inspected ignore metadata distinguishes these from durable
research and journals. No new blanket ignore is recommended.

Source-backed parser fixtures are intentional, not downloaded runtime inputs:

| Exact path | Bytes | Durable source/reference evidence |
| --- | ---: | --- |
| `test/fixtures/java_developer_tools/greeting.jar` | 1325 | Tracked `src/fixtures/Greeting.java`, `src/manifest.mf`, developer-tools parser/page tests and historical `research/tools.md`. |
| `test/fixtures/java_developer_tools/greeting.bin` | 1159 | Tracked `Greeting.java`; tests deliberately map `greeting.class` to this fixture. |
| `test/fixtures/java_developer_tools/dynamic.class.bin` | 371 | Tracked `src/fixtures/GenerateDynamicFixture.java`; dynamic-constant parser test. |
| `test/fixtures/java_developer_tools/unicode.class.bin` | 272 | Tracked `src/fixtures/UnicodeNames.java`; Unicode and malformed-class parser tests. |

These were introduced in `4968377`, per read-only Git history. Keep the exact
fixture-only allow decision coordinator-owned as described in `cleanup.md`.
Renaming arbitrary build output to `.bin` is not acceptable. If the publication
gate forbids even these fixtures, preserve originals privately and regenerate
on GitHub rather than weakening a broad exclusion. Tracked launcher/app-icon
assets are deliberate product resources, not raw device screenshots.

The credential-shaped URL in `tools/ci_contract_tests.py:73` is a rejection
fixture using a reserved invalid host, not a real access credential. Loopback
addresses and generic device/path placeholders in recipes/tests are not private
wireless endpoints. Condensed source-bound historical reports such as
`content-a-verification.json`, `content-b-verification.json`,
`content-c-verification.json`, their small `content-*-jdk17-results.tsv` tables,
`java-debugger-jdk17-evidence.json`, source snapshot manifests and authored
selection files are not automatically disposable because they are JSON/TSV.
Their dated outcomes remain historical, not present execution authorization.

## Acceptance limitations

No additional high-confidence private-key/token material was identified in the
remaining reviewed text. That is not a claim that history, ignored material or
binary payloads are secret-free. Final exact-tree cloud security/content checks,
syntax/lint/tests, fixture allow decisions, signing revocation, source/target
parity and destination acknowledgement remain coordinator-owned gates. Do not
report migration completion from this review alone.

## Remediation receipts

The report was written first. On 2026-11-27, before source edits, the four
originals were copied without overwrite into this unique private directory:

`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/publication-review-20261127-750ddc09a3f74cb2b697e5e00207b09f/`

For each exact source path below, the exact destination is **that backup root
plus the unchanged repository-relative path**. These are private backups, not
publication candidates or fresh-clone dependencies. The receipt file is
`backup-receipts.csv` at that root. It records each absolute source/destination,
source last-write time, copy time and source/backup byte length. Copies ran
between `2026-11-27T07:57:15.3306596Z` and
`2026-11-27T07:57:15.3811014Z`. Existing-path, root-containment and reparse-point
ancestor guards were applied; `File.Copy(overwrite=false)` refused overwrite.
The CSV itself used create-new semantics. No source was moved or deleted.

| Exact changed repository path | Original bytes = backup bytes | Edited bytes | Disposition |
| --- | ---: | ---: | --- |
| `.trellis/tasks/10-22-offline-ide-completeness/research/family-evidence-refresh-20261024.md` | 45777 | 46305 | Redacted the private endpoint. Kept owner attribution, visibility correction, all eleven-product findings and evidence limits. Added a dated policy/receipt note. |
| `.trellis/tasks/10-13-spring-boot-ohos/notes/stage2-ohos-probe.md` | 3998 | 3926 | Replaced raw signing output, private paths/material names and obsolete credential-writing instructions with the historical cause and a secure signing boundary. Retained probe/package results and the open device gate; corrected the overclaim that packaging alone proves all code correct. |
| `.trellis/tasks/10-22-offline-ide-completeness/research/java-shared-debugger-jdk17-prior.json` | 7709 | 2316 | Removed raw events, scratch/transport identities and captured output. Retained check outcomes, full runtime version, helper hash and historical cleanup conclusion. Added host-only/current-CI limits. |
| `.trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/preparation-report.json` | 4958 | 5914 | Replaced raw memory state and obsolete readiness/grant identifiers with historical conclusions. Retained authored protocol/custody/selection policies, source hashes and historical pure-control findings. Explicitly rejects current readiness or execution authorization. |

Those four paths and this report are the only repository files edited by this
reviewer. `.gitignore`, index/refs/history, other reports, raw evidence, WSL
storage and other agents' application/CI changes were left untouched. Original
private signing/device data remains only in the external copies, not quoted
in the review or Herdr handoff.

Read back edited source text and receipt text; inspected file-length metadata
only. No checksum, parser, syntax/content checker, test or validation harness
was executed locally. The byte-length receipts are not cryptographic integrity
or cloud-verification proof. JSON syntax, content/security checks and final
exact-tree acceptance must run on GitHub-hosted runners. Older `PASS` labels
inside curated historical records remain historical, not results of this work.

No repeated full inventory was run after the transient retry or remediation.
The coordinator must refresh the final proposed tree, apply reviewed privacy
fixes rather than old index bytes, exclude the fourteen raw tracked paths,
and handle signing/history/fixture decisions before the shared push gate.
