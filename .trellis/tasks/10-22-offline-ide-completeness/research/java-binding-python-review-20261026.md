# Java local artifact-binding Python review — 2026-10-26

Reviewer: native `trellis-check`, scoped to the two Python files below.

Status: **PASS for the local validator and synthetic controls only**.

## Findings fixed

- `tools/verify_java_ohos_binding.py`: the verifier checked the declared build
  target but did not compare it with the captured input manifest's target.
  A reproduced control captured `lib/source.dart`, updated the build/runtime
  manifest digests, and still received `artifactBindingValid: true` while
  `build.target` named `tools/java_runtime_acceptance.dart`.
- Added an exact manifest/build target equality guard after current-input
  validation. The new regression rehashes a valid alternate-entry manifest and
  both report references, so neither the existing digest checks nor a missing
  source can explain its rejection.
- Added controls for an entry outside the Java repository, a remote package
  root URI, and a package library outside its package root. These confirm the
  existing path-resolution boundaries.

## Verified behavior

- Uses actual `.dart_tool/package_config.json` package roots, including the
  nonconventional core location, local `re_editor` override and asset-only
  package in the synthetic fixture.
- Re-enumerates the input set before accepting a manifest. Added, changed and
  removed source/dependency/plugin/asset inputs are rejected.
- Checks nonce shape/equality and manifest association, actual HAP size/hash, packed
  Java bundle, ELF64 x86_64 headers, staged native-library bytes and JDK assets.
- Requires every named runtime capability and cleanup flag. Overall success
  cannot hide a failed capability.
- Always leaves `installedPackageProven`, `deviceIdentityProven` and
  `signatureAcceptanceProven` false. Requires separate install evidence.
- Configuration files are hashed as opaque bytes. Reports contain identities,
  paths, sizes and hashes, not signing-key/certificate/store contents.
- Uses only the Python standard library. It starts no process and opens no
  network connection. `urllib.request` is used only for `url2pathname`.

## Verification

- Before repair: `python -B -m unittest discover -s test -p
  test_java_ohos_binding.py -v` — **20/20 PASS**.
- After repair: the same command — **24/24 PASS**, 1.632 seconds test time.
- Python AST parsing of both files — PASS.
- Scoped `git diff --check` — PASS.
- No Python lint/type-check configuration was found. Ruff, mypy and pyright
  are not installed. No separate linter or type checker was claimed.

## Findings not fixed / scope limits

- The builder and Dart acceptance target were read only. Their integration,
  actual package production and current Dart analysis remain parent-owned
  gates. This review ran no SDK, JVM, WSL, build or device command.
- The validator trusts locally retained builder/runtime reports as evidence
  inputs. Its output associates these artifacts; it is not a reproducible-build
  or independent execution attestation.
- Signature acceptance, exact-target installation, launch and report pull
  remain unproven. No real HAP or device result was produced by these tests.
- The old source-input readiness capture must be regenerated before an actual
  build: the verifier hashes its own source, which changed in this review.

## Commit boundary

The two Python files are suitable for a narrow standalone utility/test commit.
They do not import pending Dart/native code and add no automatic launch path.
Old build reports without the new binding fields fail closed. Do not include
the unverified builder/Dart/native changes merely to publish this utility.

No staging or commit was performed by this reviewer.

## Final file identities

| File | SHA256 |
| --- | --- |
| `tools/verify_java_ohos_binding.py` | `f22d766e10559f28e0b874f93eb8764d56dc140e514d152c5926fb5a41bedd2b` |
| `test/test_java_ohos_binding.py` | `1ccc8dd0714cdaf6d36a87a7a8455233be9339f79303963d7395c8612c9e4291` |
