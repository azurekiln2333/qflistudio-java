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

## UI-copy review status

The initial UI/resource search is complete. Its separately reported scope and source-based dispositions will be appended after the Trellis handoff so the publication units remain distinct.
