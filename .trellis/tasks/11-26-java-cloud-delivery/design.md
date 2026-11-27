# Cloud delivery design

Continue the implementation evidence in 11-17-app-package-ci and the native build contract. Own GitHub workflows, reproducible inputs, packaging helpers and cloud validation. Use verified native artifact provenance as packaging input. Ensure artifact expiry has a documented cloud regeneration path.

Cover Windows, Linux, macOS, iOS, Android and OHOS. Preserve the existing package/architecture contract until explicit technical evidence requires revision. Report unsupported runtime and signing states honestly. Keep production secrets in GitHub-managed secret storage, never source control.

Add cloud-only static checks, tests and content checks. Separate Flutter intermediate caches, native deliverables, diagnostic logs and final installers with bounded retention. Validate action pins and SDK sources against official primary documentation during implementation. Existing untracked Python helpers require review before adoption.

Coordinate qflistudio-core manifest paths, workflow checkout paths and script callers. Core owners must supply their final verified input. No local builds, tests, analyzers, dependency downloads or artifact unpacking.

Dependencies: source preservation and planning approval first; final clone handoff waits for cloud evidence. Native and packaging work may iterate before final main is accepted.

