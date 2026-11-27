# Cloud evidence and remaining delivery gates

Refreshed through the GitHub API on 2026-11-27. No artifacts were downloaded
to this workstation. Historical results below do not validate the migration
candidate that is being implemented.

| Workflow | Run ID | Revision | Conclusion | Scope |
| --- | --- | --- | --- | --- |
| Native OpenJDK | 44166620205 | 41cbb8c502e86b4300394359eb0509f4dd42ba0f | success | Android/OHOS, arm64-v8a and x86_64 |
| Verify OHOS artifacts | 44169728170 | 18b8c661c3681756a85bce8666fbcc280d033117 | success | Published OHOS native inputs |
| Java foreground interop | 44713004619 | 60d97c783f29da767fafe503980812101f6aa61f | success | Release-branch Node host contracts, not device validation |
| Core core-check | 45689025146 | 476a30acee21dc486ee2849dd8064a7be665e4d5 | success, reported by core owner | Core Ubuntu analysis/tests/screenshots and pinned SDK setup, not Java packaging |

Native artifact metadata for run 44166620205 remains unexpired:

| Artifact name | Artifact ID | Expires at (UTC) |
| --- | --- | --- |
| native-android-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367735489 | 2026-12-01 20:25:30 |
| native-android-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14368115439 | 2026-12-01 20:28:23 |
| native-ohos-arm64-v8a-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14365932630 | 2026-12-01 20:18:37 |
| native-ohos-x86_64-41cbb8c502e86b4300394359eb0509f4dd42ba0f | 14367425051 | 2026-12-01 20:19:57 |

The prior workflows retained these artifacts for 14 days. Their existence
does not prove that local generated inputs or guest-only WSL files are
redundant. Regeneration and consumption must be proven on hosted runners.

## Migration validation pending

- The published baseline has no main-branch Flutter check/intermediate or
  six-platform installer workflow evidence.
- The Android three-ABI contract is blocked by missing armeabi-v7a native
  recipes and the current two-ABI Gradle configuration. A two-ABI APK cannot
  be labelled a successful three-ABI universal package.
- Core 476a30acee21dc486ee2849dd8064a7be665e4d5 is a provisional immutable
  input. The core owner has not accepted its final migration revision.
- The coordinated SDK baseline is Flutter-OHOS tag 3.41.10-ohos-1.0.1,
  revision adaf911c35c9136a7d18fc424d714c9ec7724e60.
- OHOS signing material and machine-specific paths were removed from the
  working copy of build-profile.json5 after an external private backup.
  Existing published history is unchanged. Previously published credentials
  require owner-side revocation or rotation before production signing.
- Unsigned IPA/HAP, ad-hoc macOS packages and unsigned desktop installers
  must retain their actual signing classification. No production signing
  or device installation success has been established.

Replace or supplement this section with the exact candidate revision,
workflow IDs, job conclusions, artifact names, expiration and signing state
after publication through the shared push gate.
