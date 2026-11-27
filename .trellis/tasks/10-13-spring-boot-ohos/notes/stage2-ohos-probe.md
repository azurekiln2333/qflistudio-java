# Stage 2 — ohos Probe: Preparation And Blocker

Date: 2026-10-13

Publication privacy update: 2026-11-27. This is historical local evidence, not
a current cloud pass. All new build/test/signing verification must use an
approved GitHub-hosted route under root `AGENTS.md`. Private signing names,
paths and raw error output were removed after an external private backup.
Receipt: `.trellis/tasks/11-26-github-cloud-migration/research/publication-review-20261127.md`.

## Status: probe built and packaged; device run blocked on a pre-existing signing issue

## What Was Done

| Step | Outcome |
| --- | --- |
| 2.1 `tools/spring_boot_probe.dart` | Written; uses `MobileJdk.prepare()` + `OhosJdkProcess.start()` directly |
| 2.2 Asset staging | `lib/spring_boot_bundle.dart` materialises the bundled JARs from Flutter assets; `assets/spring_boot/3.5.16/` declared in `pubspec.yaml` |
| 2.3 Compile path | Probe compiles its sources through the same mobile `javac` module entry the product uses |
| 2.4 Launch + timing | Timestamps JVM launch, first output, and `PROBE_READY`; parses the port |
| 2.5 HTTP | Issues a real `HttpClient` GET to `127.0.0.1:<port>` and requires `PROBE_OK` |
| 2.6 Stop | Cancels and reaps the child |
| 2.7 JSON output | One `QFLI_SPRING_BOOT_PROBE` line with `ok`, `firstOutputMs`, `serverReadyMs`, `port`, `checks` |
| 2.8 Device run | **Blocked** — see below |
| `dart analyze lib tools test` | clean |
| `flutter analyze` | clean |
| `flutter test test/spring_boot_bundle_test.dart` | 4/4 pass |
| `flutter build hap --target-platform ohos-arm64 -t tools/spring_boot_probe.dart` | Dart/ArkTS/asset stages **succeeded**; only `SignHap` failed |

## Verified: The Probe Actually Builds And Packages

The build reached `entry:default@SignHap` and produced
`ohos/entry/build/default/outputs/default/entry-default-unsigned.hap`
(239.5 MB, dominated by the two 47 MB JDK zips).

The packaged output contains the full Spring Boot set:

```
flutter_assets/assets/spring_boot/3.5.16/  ->  28 JARs, 17.46 MB, + manifest.json
```

The historical build reached signing after the Dart, ArkTS and asset stages.
That package evidence does not establish installed runtime correctness. Signing
was the remaining build blocker in this observation.

## Historical blocker: stale OHOS signing material

On 2026-10-13, `entry:default@SignHap` failed with configuration error
`00303107`. The configured PKCS12 store was unavailable. The profile also
referenced an unavailable provisioning profile and certificate. A replacement
signing set existed locally, but the profile still referenced the older set.
User-specific paths, generated signing names and raw error text are omitted.

The original account attributed the mismatch to signing material regenerated
after commit `e45b4f0`. It did not establish a usable replacement credential or
an installed application. At that time, the mismatch blocked signed OHOS
builds for this project, including this probe. This is a dated observation,
not a claim that the current sanitized profile contains those references.

## Current signing boundary

Keep private keys, passwords, provisioning profiles and machine-specific
signing paths outside Git. The signing owner must supply approved credentials
through a secure hosted signing route. Do not restore local signing paths or
passwords to `ohos/build-profile.json5` for publication. Earlier local signing
repair instructions are superseded by this boundary.

An unsigned package does not establish installation or runtime acceptance.
Signing and source-bound installation evidence remain open. No build, signing
or device probe was repeated for the 2026-11-27 privacy update.

## Stage 2 Gate Status: OPEN

No measurement exists yet. The desktop baseline was 1.87 s with JIT; the ohos
Zero interpreter has no JIT and this number must not be extrapolated. Do not
proceed to Stage 3 on the strength of the desktop result.
