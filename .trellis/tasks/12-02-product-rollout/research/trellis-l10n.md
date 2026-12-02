# Portable Trellis and UI-copy review

- Task: `.trellis/tasks/12-02-product-rollout`
- Scope: portable Codex roles/hooks, Trellis 0.6.17 metadata, repository ignore rules, and factual user-facing copy.
- Authorization: approved rollout sections 0/1/2 through `qflistudio-next` revision `b0cd70c`, plus the explicit direction to publish the reviewed portable template baseline.
- Owner: implementation peer w6P:p4. Git publication belongs to coordinator w6P:p1.
- Review date: 2026-12-02 (rollout task date).

## Trellis provenance

The existing Java `.codex` files and `.trellis/.version` were inspected before editing. All eight Codex files and the version file matched the neighboring `qflistudio-next` files byte for byte when its HEAD was `b0cd70c`. Its HEAD later advanced during the review; no source was copied from that later work.

`.trellis/.version` contains `0.6.17`. The Java digest baseline has schema `__version: 2` and only relative template paths mapped to SHA-256 digests. Its Codex entries match all eight pre-edit files. It contains no absolute workstation path, credential, provider configuration, developer identity, runtime/session record, or private payload. The reviewed file SHA-256 is `bb7b65f25d5d8079d23d87ed5cac395c60c09aa871a4253c4fc1ff7508598b56`.

The baseline is intentionally retained unchanged after project-specific role/hook customization. These values identify the delivered templates, not a generated manifest of the customized working tree. Replacing them with customized-file hashes would hide local modifications from a later Trellis update.

### Pre-edit portable file identities

| Path | SHA-256 |
| --- | --- |
| `.codex/config.toml` | `9f2d20e28f0bc9c886312eca3ad3bba41533ef4615aaaafe25e98152302267bb` |
| `.codex/hooks.json` | `c7c638e0982599b0692ad97bc835651c9fa83af5310be5d86a58c59132eb2dec` |
| `.codex/agents/trellis-check.toml` | `206fd96a8aa17e95ed344cc435661d597093ece571671f298ca64490422fffe0` |
| `.codex/agents/trellis-implement.toml` | `388fb8f39797e0ee6cf4db447c859c79b4ac15f531f7e1e3c68c1d1d71a1c188` |
| `.codex/agents/trellis-research.toml` | `4435ce73197ba1d29d40359a3279b6423f7e4f559a449f934c016808090066c4` |
| `.codex/hooks/inject-subagent-context.py` | `a84240165c66a8891bf1d7eed06a3bcc26aefa219dc98db8192f3cb73c112c89` |
| `.codex/hooks/inject-workflow-state.py` | `71ef1aa1ed1051a697cae3c9ebffa518958a3bbd4d147434f382348829915f8c` |
| `.codex/hooks/session-start.py` | `c02780474c6f2dc174b66a19150210c6a4ac60872256ff9546966a7fb31a287e` |
| `.trellis/.version` | `d8af8f3b3cf781075792bf662ba3a2d6d81def4b88d9e3b5160d6c99675ebdb6` |

## Portable publication changes

1. Preserve the authorized existing removal of `/.trellis/.version` from the root ignore file.
2. Remove the exact `/.trellis/.template-hashes.json` exclusion. Publish this reviewed portable baseline as explicitly requested in rollout section 1.2.
3. Replace the root blanket `.codex` exclusion with an exact allowlist for `config.toml`, `hooks.json`, three role TOMLs, and three named Trellis Python hooks. Every other `.codex` child stays ignored, including future local credentials, history, sessions, provider settings, and caches.
4. Add cloud-only delivery and current PR gates to the implementation, check, and research roles. Preserve role-specific context loading and recursion guards.
5. Replace generic local lint/type-check instructions in the subagent-context hook's legacy implement/check/finish prompts with GitHub-hosted verification and exact evidence requirements. Preserve native Codex task resolution and context isolation.
6. Retain the existing `.trellis/.gitignore` unchanged. Its Java-specific runtime/private/raw-output exclusions are stricter than the common `qflistudio-next` baseline and remain applicable.

`config.toml` contains a generic trust-path example, not an active workstation project path or provider secret. `hooks.json` uses repository-relative script commands. All imported `.trellis/scripts/common` dependencies are already tracked. No model/provider credentials or user-global Codex configuration are copied.

### Precedence correction

The older cloud-only specification lists template-management state among exclusions. The approved rollout and the coordinator's explicit clarification require the inspected portable digest baseline to be committed. This scoped exception applies only to `.trellis/.template-hashes.json`; local identity, `.runtime`, session pointers, caches, and secrets remain excluded. The coordinator should synchronize the older specification during integration so future agents do not reintroduce the blanket exclusion.

## Trellis candidate paths

- `.gitignore`
- `.codex/config.toml`
- `.codex/hooks.json`
- `.codex/agents/trellis-check.toml`
- `.codex/agents/trellis-implement.toml`
- `.codex/agents/trellis-research.toml`
- `.codex/hooks/inject-subagent-context.py`
- `.codex/hooks/inject-workflow-state.py`
- `.codex/hooks/session-start.py`
- `.trellis/.version`
- `.trellis/.template-hashes.json`
- `.trellis/tasks/12-02-product-rollout/research/trellis-l10n.md`

## Exclusions and coordination

- `AGENTS.md` belongs to the coordinator and was not edited.
- `icon/` remains user-owned and untracked.
- Existing `.trellis/.gitignore` private/runtime exclusions remain unchanged.
- P2 owns `test/*.dart`, `lib/spring_boot_bundle.dart`, and backend-only debugger repairs. P4 coordinates before any edit to `lib/main.dart` or `lib/java_web_environment_page.dart`; neither is part of this Trellis unit.
- No direct shared-core write, file deletion, cleanup, branch switch, staging, commit, merge, or push was performed by this peer.

## Verification boundary

Local work was source/Git metadata inspection and scoped text editing only. No local build, test, analyzer, formatter, syntax/content validator, dependency installation/restore, artifact/SDK download, WSL, emulator, device probe, or package operation was run.

Cloud acceptance for the changed role/hook/config publication remains pending coordinator publication and GitHub-hosted checks. Record the exact published SHA, workflow/run IDs, and job conclusions during integration. Source review and matching template hashes are not passing execution evidence.

## UI-copy review and disposition

No qualifying defensive data-coverage/status copy was found in the owned repository scope. No UI/localization source edit is needed for rollout section 1.3.

### Exact search scope

| Root | Text files searched | Included extensions |
| --- | --- | --- |
| `lib/` | 22 | `.dart` |
| `ohos/` | 39 | 14 `.ets`, 5 `.ts`, 10 `.json`, 10 `.json5` |
| `assets/` | 0 | The only local asset is `app_icon.png`; no text catalog is present. |
| `web/` | 1 | `manifest.json` |

Search enumerated `.dart`, `.arb`, `.json`, `.json5`, `.xml`, `.strings`, `.ts`, `.ets`, and `.md`, excluding generated build/dependency directories. No `.arb` or `.strings` files are present in these roots. The reviewed localized resource paths are:

- `ohos/AppScope/resources/base/element/string.json`
- `ohos/entry/src/main/resources/base/element/string.json`
- `ohos/entry/src/main/resources/en_US/element/string.json`
- `ohos/entry/src/main/resources/zh_CN/element/string.json`
- `ohos/entry/src/ohosTest/resources/base/element/string.json`

The direct searches covered Chinese phrases for omitted/incomplete data, uncertainty, partial coverage, reference-only disclaimers, unavailable confirmation and future support. English searches included `may not`, `might not`, `may be`, `might be`, `partial`, `incomplete`, `coverage`, `not guaranteed`, `cannot guarantee`, `for reference only`, and `temporarily unavailable`. All returned user-facing candidates were inspected in their source context.

### Preserved factual matches

| Source | Match | Disposition |
| --- | --- | --- |
| `lib/java_developer_tools.dart:1265,1273,1276,1307` | Split-volume and ZIP64 archive rejection | Keep. The parser checks disk/directory/sentinel values and throws for unsupported formats. This is a concrete capability limit, not a data-coverage disclaimer. |
| `lib/java_developer_tools.dart:991` | Truncated class-file structure | Keep. It reports invalid binary input. |
| `lib/java_debugger_page.dart:417,604` | Not started / breakpoint not bound | Keep. These state labels reflect actual debugger lifecycle and class-load/line availability. |
| `lib/java_web_environment_page.dart:602` | Project not yet checked | Keep. This is a truthful initial state with an explicit next action. |
| `lib/java_web_templates.dart:326,337` | Environment not configured / service not started | Keep. These are explicit configuration and process states. |
| `ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets:363` | Background-process exit not confirmed | Keep. `stopAndReap()` returned false. The runner reports failure and retains files instead of claiming cleanup or completion. Rewording it as a confirmed exit would change the fact. |
| `ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets:120` | Callback is not guaranteed | Keep. This is a source comment about lifecycle handling, not UI copy. |
| `lib/java_developer_tools.dart:633,1507` | Exception-name and manifest-format comments | Keep. Technical comments are outside the UI-copy rewrite. |

`lib/main.dart:6-15,29-40` delegates the shared application shell and stores to `qfli_studio_core`; `lib/java_catalog_audit.dart:7,13,16-18` refers to shared content and catalogs. The core repository is outside this peer's write scope. No tutorial technical fact or shared-core translation was modified.

P2 was notified through Herdr that p4 has no `lib/` source edits. The UI/l10n result was reported separately from the Trellis unit. The only follow-up candidate is this report; no `fix(l10n)` code commit is warranted without a qualifying defect.

## Coordinator publication checkpoints

Read-only Git history confirms separate coordinator commits:

- `fefdd7e`: portable Codex agents/hooks and targeted ignore rules.
- `f74c2b0`: reviewed Trellis template/version metadata and initial research.

These commits are publication checkpoints, not a claim of passing GitHub-hosted verification. Hosted checks and final-main evidence remain integration gates.
