# Cloud-only delivery and durable Trellis knowledge

Effective: 2026-11-27. Root `AGENTS.md` contains the verbatim QFLI workspace
rules. This contract applies to active tasks, workflow prompts, agent guidance,
research recipes and project specs, including old command examples.

## Local boundary

- Read and edit source text. Inspect file metadata and Git metadata read-only.
- Do not run local builds, tests, benchmarks, analyzers, formatters, syntax
  checks, controlled-Chinese lint, content probes or validation harnesses.
- Do not install or restore dependencies/SDKs. Do not download artifacts,
  installers, build caches or native inputs into either migration workspace.
- Do not start an emulator, WSL distribution or device probe. Device acceptance
  remains open unless an explicitly authorized GitHub-hosted route provides it.
- Do not convert an old local result into a current cloud pass. Pre-policy
  journal entries, archives, research and baseline snapshots are historical.
- A recipe's `local` transport or path describes its original execution model,
  not permission to invoke it on the workstation. Adapt recipes on GitHub.

## GitHub verification

Run static checks, shell/Python syntax checks, content/translation checks,
Flutter/Dart analysis/tests, JVM probes, native builds and package validation
on GitHub-hosted runners. Keep artifacts on GitHub. Inspect API responses or
log output without downloading artifact payloads to this workspace.

Record the full source revision, workflow/run ID, job conclusion, platform/ABI,
artifact name, checksum/provenance, retention and signing state. Keep missing,
failed, expired, skipped and unsigned gates explicit. Source review or a YAML
file is not a successful cloud run. Host tests do not establish device behavior.

## Versioned knowledge and exclusions

Track `.trellis/.gitignore`, `workflow.md`, `config.yaml`, portable agents and
scripts, every applicable spec, tasks and archives, authored research,
reproduction fixtures, curated conclusions and developer journals. Portable
shared skills under `.agents/skills/` remain tracking-eligible too.

The user-approved 2026-12-02 rollout also tracks `.trellis/.version` and the
reviewed `.trellis/.template-hashes.json`. This narrow template-state exception
contains the updater version and relative template paths with SHA256 values.
Keep the original upstream baseline hashes instead of replacing them with
customized-file hashes. Portable `.codex` config, three role TOMLs and the
three named Trellis hook scripts use the exact root `.gitignore` allowlist.
Other local Codex and Trellis runtime state remains excluded.

Do not blanket-ignore `research/`, scripts, specs or workspace journals.
Classify files by content rather than extension alone. Source snapshots,
fixture manifests and authored patches can be durable research. Retain
historical identities/hashes when they explain the conclusion, but do not
publish device identifiers, credentials or raw private content.

Exclude local identity, session pointers, `.runtime`, PID/lock files, template
management state, caches, compiled binaries, screenshots, raw device captures,
per-run transport/grant state and raw execution logs. Convert useful findings
from excluded raw evidence into dated Markdown with their original limits.
Ignoring an already tracked file does not untrack it; report exact paths for
coordinator review instead of silently staging or rewriting history.

## Coordinated migration

Only the main coordinator stages, commits, reconciles branches and requests the
shared push gate. Peers make scoped text edits and report candidate/excluded
paths. `session_auto_commit: false` prevents journal/archive helpers from
implicitly staging or committing. Never overwrite another writer's changes.

Move only clearly generated/private files within the owned `.trellis` tree
when specifically authorized. Resolve absolute source and backup paths first.
Reject paths outside those roots and any reparse-point traversal. Record each
source, destination and reason in a backup manifest. Do not delete files. Do
not move WSL storage, modify the target clone, or change another repository.

## Review gates

The hosted source job parses tracked portable Codex Python hooks and runs the
controlled-Chinese linter self-tests. Chinese README files in `docs/` use
`--mode smooth`: synonym vocabulary findings are advisory, while sentence
length, semicolons, nominalization, empty phrases and marketing remain gates.
The user requires the collaboration policy in `AGENTS.md` verbatim, so that
file uses the same vocabulary treatment without disabling structural rules.
The English default README is not Chinese-lint input. Pure English sentences
in mixed documents are outside the Chinese linter's scope. Existing historical
payload exclusions stay exact and ledger-based.

- Fresh clones expose durable research, scripts, specs and journals without
  force-adding ignored paths.
- Private/session/generated paths remain ignored; tracked exceptions have an
  explicit coordinator disposition.
- Context-manifest paths resolve to their archived locations after task moves.
- Active instructions place every executable verification step on GitHub.
- Historical evidence remains dated, qualified and distinct from current CI.
