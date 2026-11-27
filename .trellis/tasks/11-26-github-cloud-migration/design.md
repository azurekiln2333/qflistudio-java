# Migration design

## Ownership and sequence

This repository owns Java only. Source coordinator: Herdr w5W:p1. Destination coordinator: w6P:p1. Other products retain their own coordinators. The parent owns final integration. Children own Git preservation, cloud delivery, and clone/handoff. Existing task 11-17-app-package-ci remains historical evidence and must not lose progress.

## Source preservation

Query live heads from every configured remote. Inventory local branches, detached worktrees, stashes and untracked files. Preserve source and durable progress before ordinary reviewed merges. Never use force-push or an ours merge to conceal unique work. Remote failures remain open evidence gaps.

Classify Trellis files by purpose. Preserve tasks, archives, accepted research conclusions, specs, journals, workflow/scripts and reusable project rules after reviewing machine state and credentials. Exclude sessions, PID files, logs, caches, raw screenshots and reproducible binaries. Preserve useful conclusions from excluded evidence as text. A clean status does not prove ignored source is preserved.

## Cloud contract

Git holds source, recipes, pinned input manifests and checksums. GitHub Actions produces native inputs, required Flutter intermediates, checks and six-platform packages. Verified native artifacts feed packaging. Record retention and regeneration so expiry does not defeat a fresh clone. Diagnostic logs are not successful binaries.

Each platform needs actual run evidence, checksums, provenance and signing state. Retain existing architecture requirements unless a separately reviewed change is necessary. Unsigned IPA/HAP outputs do not prove production installation. Signing credentials stay outside Git and remain explicit gates if unavailable.

## Destination contract

Use GitHub origin only. After preservation and cloud validation, update a clean clone with fast-forward-only pull. Compare full commit IDs, tree IDs, tracked-file contents and durable Trellis inventories. Volatile Git metadata and excluded build caches are outside equality.

Core coordinator confirmed target sibling qflistudio-core. Keep package name qfli_studio_core; use ../qflistudio-core and explicit application overrides for ../qflistudio-core/vendor/re_editor and ../qflistudio-core/vendor/xterm. Dependency overrides in the core package do not propagate to the application. Coordinate CI checkout paths and script callers in the same change. Pin Java migration workflows to accepted GitHub core main commit `476a30acee21dc486ee2849dd8064a7be665e4d5`. Keep that pin through Java migration acceptance; bumping `CORE_REF` after the final core push is a follow-up, not a blocker. Resolve the application lock on GitHub and inspect its package-specific path blocks and logged digest before preserving the generated lock text in Git.

Track persistent rules prohibiting local builds, tests, analyzers, dependency hydration, emulators and artifact downloads. Permit source editing, read-only Git/source inspection and GitHub control commands. Ensure both Codex and Pi receive the policy through repository instructions.

## Rollback and cleanup

Record pre-merge heads and worktree ownership. Abort an unpushed conflicted merge normally. Use follow-up commits or reviewed reverts after publication; never rewrite shared main.

Do not delete the old checkout until the destination acknowledges verification. Identify registered WSL distributions and VHD paths before ordinary directory cleanup. Shared distributions require owner coordination. Never recursively remove a build directory containing a registered VHD or unique source.
