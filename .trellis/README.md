# Portable Trellis knowledge

This tree contains versioned project workflow, configuration, agents, scripts,
specs, task plans and archives, authored research, fixtures and journals.
Root AGENTS.md governs every entry. See
[cloud-only delivery](spec/guides/cloud-only-delivery.md) before using recipes.

## Current execution boundary

Effective 2026-11-27, all executable verification runs on GitHub-hosted runners.
Do not run local builds, tests, analyzers, formatters, content/syntax checks or
research harnesses. Do not install/restore dependencies, download artifacts,
start WSL/emulators or touch devices here. Keep cloud artifacts on GitHub.

Historical local paths, grants, SDK commands, result files and journals retain
their original context. They are not current execution permission or evidence
that later source passes CI. Historical source snapshots and proposed patches
are research, not alternate current production source. Leave explicit missing,
failed, skipped, expired and signing/device gates open.

## Preserved and excluded material

Portable durable text remains tracking-eligible. Do not blanket-ignore research,
scripts, specs, tasks or journals. Local identity, runtime/session pointers,
template management state, secrets, caches, binaries, screenshots, raw device
reports/logs and generated run/grant state stay excluded.

The 2026-11-27 scoped cleanup moved reviewed generated/private evidence without
deleting it. Original paths, backup paths, byte lengths and reasons are in
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/trellis-excluded/manifest-20261127-trellis.csv`.
Old relative references to those raw files remain historical citations into
that backup. Curated findings, source fixtures, recipes, hashes and unresolved
gates remain in the repository. This backup is private machine-local storage,
not a clone dependency and not a cloud verification substitute.

Only the main coordinator owns Git staging, commits, branch reconciliation and
the shared push gate. Peers report exact candidate/exclusion paths. Session
helpers have automatic Git commits disabled in config.yaml.
