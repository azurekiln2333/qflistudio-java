# Java Cross-App Toolchain Implementation Plan

Date: 2026-12-03  
Owner: Java repository research only  
Target: `.trellis/tasks/12-03-cross-app-toolchains/research/java-toolchain-plan.md`

## Recommendation

Implement the Java extension as one small Android-only vertical slice first: a real Android PIE request driver, real `java`/`javac` CLI adapters, a pure Android application module with one universal two-ABI APK, and an inventory/provenance checker. Keep the existing Java editor APK, its package identity and strict JDK checks unchanged. Keep the new OHOS revision-1 profile unavailable until Core publishes the shared receiver implementation and its green S3 API receipt.

Do not report capability from a JSON declaration alone. Android `compile` and `run` become available only after the real driver passes the Next-UID, two-APK hosted gate. Leave OHOS `actions` and `commands` empty with `delivery: none` until the negotiated adapter is integrated and passes its gate. The legacy OHOS Java compile/run path and payload-free `analyze` probe remain intact.

## Frozen inputs and dependency state

| Input | Immutable identity / state | Use |
|---|---|---|
| Next cross-app contract | `qflistudio-next` Amendment 2 commit `9e74ae678acf87573700161c38bc83e4aa09334f`; `.trellis/tasks/12-02-cross-app-toolchains/design.md` blob `e791debc8f9518009ba3b412461cce8ca1244cae`; review receipt blob `a0fff24a642f63771d6c7be473492423150f9fc8` | Normative contract. Amendment 2 supersedes the Android request-parser and Next-owned project-snapshot boundaries from Amendment 1. Amendment 1's OHOS, capabilities and release semantics remain in force. The contract commit does not prove hosted implementation acceptance. |
| Core S3 API and implementation | **Pending green S3 commit and API receipt** | Required before importing the shared receiver/capability codec or claiming OHOS revision 1. Keep a dependency placeholder in task planning; do not invent a SHA. |
| Next S4 API and implementation | **Pending green S4 commit and API receipt** | Required before enabling discovery, foreign-directory launch, PATH, capability routing or the reusable runtime gate. Keep a dependency placeholder; do not invent a SHA. |
| Release gate implementation pins | **Pending reviewed implementation receipts** | The Next contract adopts release record shapes, but it does not prove its reusable gate or verifier passed. Do not treat examples as live pins or results. |
| Existing Java product/Core input | Preserve current app-package `CORE_COMMIT` `8e031313ffc8d531c5a6b4d131f721f35da04c86` in `tools/ci_app_package.py:46-49` until the main coordinator approves a reviewed replacement. This existing product-build pin is not an S3 green receipt. | Prevent cross-app work from silently changing the accepted Java editor build input. |
| Existing Android runtime inputs | Keep `native/openjdk/ci/inputs.lock.json`, the Android JDK build recipe, staging checks and exact ABI inventories immutable unless a separate reviewed change is required. Native provenance binds the runtime source and recipe. | Both Java products and the extension must use the same pinned OpenJDK source/build inputs and the exact same per-ABI runtime bytes. |
| Java source baseline | Read-only working source snapshot at research time; re-read the coordinator-selected SHA before implementation. | A local checkout SHA is not a hosted acceptance pin. |

The design fixes Java's extension ID as `com.azurekiln.qfli.java.toolchain`, while the existing language app remains `com.azurekiln.qfli.jvmx` and the OHOS bundle remains `com.azurekiln.qfli.java` (Next design §2, lines 42-72). Do not rename either existing application identity.

## Smallest implementation units and dependencies

### U0 — Pin/API handoff gate (coordinator-owned)

Before any cross-app source depends on new APIs, record the actual reviewed Core S3 green SHA/API receipt and Next S4 green SHA/API receipt. Record a release-gate implementation pin only after the reusable workflow/verifier receipts are reviewed. The Next contract SHA above remains the immutable design input, not a substitute for these implementation receipts.

Until U0 passes, Java can prepare independent source and host fixtures against the frozen wire contract. It cannot claim negotiated OHOS support, real Next discovery/launch, or release eligibility.

### U1 — Native Java driver and command wrappers (Java owner)

Add a JNI-free Android NDK PIE request driver under `native/toolchain/android/`. Build the contract entry as `libqfli_toolchain.so` for `arm64-v8a` and `x86_64`. It reads the bounded Next-owned request envelope, validates session/lease and project paths, launches the pinned JDK, emits bounded UTF-8 JSONL, reports typed compile artifacts, drains child output and exits only after cleanup. It must not load Flutter, JNI or the language app's UI.

Add two genuine PIE CLI adapters in the same native unit, with command names `java` and `javac` and ABI-specific files such as `libqfli_java_command.so` and `libqfli_javac_command.so`. The `javac` adapter translates the public CLI contract to the shipped JDK compiler module; the `java` adapter invokes the shipped Java launcher with the documented JDK environment. Their grammar and argument boundaries must match the existing terminal delegate. They are separate from the request protocol. Neither an FFI/JNI shared library nor a renamed JDK `.so` counts as a driver or command.

Suggested source/build boundary:

- `native/toolchain/android/driver.c` (or C++ if the reviewed design requires it): request protocol and action dispatch.
- `native/toolchain/android/command.c`: shared argv-safe CLI adapter, selected by a compile-time command identity or verified `argv[0]`.
- `native/toolchain/android/CMakeLists.txt`: NDK targets and Android PIE linker options.
- `native/toolchain/android/README.md`: inputs, generated output names and host/Android test split.
- Extend `tools/ci_native_inputs.py` only if the contract requires new immutable runtime artifact members. Prefer compiling Java-specific PIE files from pinned repository sources in the hosted package job and consuming the existing strictly verified JDK staged files without changing their paths or hashes.

Treat compiler output as a typed `java-class` artifact (or a deterministic class archive if that is what the receiver/Next API accepts); do not execute source during `compile`. `run` may compile an entry as part of the action or run a compatible prior class artifact only where the frozen contract and negotiated profile permit it. Never run an old artifact after a fresh compile failure. Keep output paths, files and symlinks confined to the request-owned project/output roots.

#### Amendment 2 Android request parsing

The driver must implement Next design §6.1 as amended, not treat all JSON numbers as doubles and not reuse the stricter capability-document parser. Parse valid JSON syntax while preserving numeric token form. Reject invalid JSON, invalid Unicode, duplicate decoded keys at any depth, unknown top-level request keys and unknown lease keys before correlation. The allowed top-level keys are exactly the §6.1 request fields. Validate the structural correlation envelope and closed lease before emitting any JSONL: protocol, session ID and lease must be present and correctly typed; `longVersionCode` remains a string matching `^[1-9][0-9]{0,18}$`, with numeric value no greater than `9223372036854775807`. Do not parse the version string through floating point or accept zero, leading zero, exponent, sign, whitespace or overflow.

After a valid envelope and lease establish correlation, emit `accepted` first. Then validate semantic fields and action-specific options. A missing or wrong-type semantic field, including `action`, `entry`, `timeoutMs`, `stdinPresent` or `argv`, becomes a correlated error; unknown nested options are semantic errors. Integer fields require an integer JSON lexical token and the declared range. Tokens such as `1000.5`, `1000.0` and `1e3` must remain distinguishable and fail semantically after `accepted`; never round, truncate, or coerce them into integers or strings. Invalid numeric syntax such as NaN/Infinity is pre-accept. Capability JSON retains its independent canonicalization/no-floats rules; do not apply those rules to the request envelope.

Validate `entry` as a canonical relative regular project path, maximum 240 UTF-8 bytes. Reject absolute or drive-prefixed paths, colon, backslash, U+0000..U+001F, U+007F, empty / `.` / `..` path segments, symlinks and root escapes. Apply the same path constraints to snapshot members. If request bytes or the lease cannot be safely correlated, emit no stdout/JSONL, write one fixed caller-independent UTF-8 stderr diagnostic ending in LF within 4096 bytes, exit 2, and perform no action. If structure and lease are trusted but semantics are invalid, emit the correlated `accepted` and exactly one structured failure terminal; never start work before semantic validation completes.

#### Amendment 2 Next-owned project snapshot

Project staging belongs to Next, not the Java PIE. Before launching the driver, Next materializes the complete required input into a fresh private per-run snapshot and sets request `projectRoot` and child cwd to that snapshot. Capture current unsaved editor text plus every required relative source, dependency, asset and package-configuration file, preserving relative layout. Resolve local package references into inventoried snapshot files or reject preparation. Do not silently follow references into the live editor workspace, another run, or an uninventoried external directory; do not resolve packages or download over the network. Materialize SAF/content inputs under the existing project policy before snapshotting rather than treating provider URIs as filesystem paths.

Enforce Android snapshot host ceilings before copying or allocating: 33,554,432 decoded bytes total, at most 4096 regular files, at most 64 path components including the filename, and at most 240 UTF-8 bytes per relative path. A smaller budget is valid. Create only required directories; exclude separately inventoried SDK/assets from these project limits. Reject incomplete, oversized, changed or unsafe captures instead of truncating or running a partial project. Keep generated output, `HOME` and `TMPDIR` in distinct writable session locations. A source-editing action writes a separate result for explicit post-completion import rather than mutating the snapshot.

Next owns and seals the snapshot against cooperating application components after validation and before spawn. Editor saves, watchers, cache refresh, later sessions and ordinary cleanup must not replace or retarget active snapshot members. Retain the snapshot and SDK/assets leases through actual process-tree exit and stdout/stderr/resource cleanup. A cancellation request, view detach, or early terminal frame alone does not release them. Runtimes may reopen an entry by its validated staged path for relative imports, but must retain the snapshot lease and confine all file operations. Where supported, bind compile output to a reserved regular file descriptor and hash/report that same descriptor before promotion. Path traversal must work through search-only system ancestors such as `/data` and `/data/user`: do not require listing/read permission on ancestors, while still enforcing final-file ownership, mode, root confinement and no-follow rules. This is a cooperating-component lease, not a hostile same-UID sandbox or kernel-enforced immutability guarantee.

Keep the existing per-installed-extension package snapshot/launch lease separate from this new per-run project snapshot. The Android requester's `lease` still identifies the trusted installed package/version/ABI/manifest snapshot; it is not the project input snapshot. Neither lease may be inferred from mutable workspace paths or an owner-provided manifest hash.

### U2 — Pure Android extension APK and canonical inventories (Java owner; Core codec dependency)

Add `:toolchain` as a separate Android application module. Keep Flutter only in the existing `:app` module. The extension manifest must have no launcher/activity, service, receiver, provider, or permission; remove dependency-injected permissions. Set `android:hasCode="false"` when the final module contains only native/data content. Use legacy JNI packaging so the two ABI native directories are installed under `nativeLibraryDir`.

Candidate files:

- `android/settings.gradle.kts`: include `:toolchain` without changing `:app` identity or Flutter source.
- `android/toolchain/build.gradle.kts`: pure Android module, dedicated application ID, pinned SDK/NDK and ABI filters.
- `android/toolchain/src/main/AndroidManifest.xml`: only the frozen protocol/version/language/actions/commands/assets/manifest metadata; no exported component or permission.
- `toolchain/capabilities.json`: the sole Java capability input, containing the complete schema-1 document with both `android` and `ohos` profiles.
- Generated `android/toolchain/src/main/assets/qfli-toolchain/capabilities.json` and `manifest.json`, plus declared JDK/assets resources. Generate with the exact Core S3 codec/sync tool after its receipt exists; do not invent a Java-only parallel canonicalizer.
- `android/toolchain/src/main/jniLibs/arm64-v8a/` and `x86_64/` are build outputs, not committed binaries. Populate them in the hosted job with the PIE driver/wrappers and the exact corresponding runtime files from the verified Native OpenJDK input.

Start with Android descriptors for only `compile` and `run` using the actual bundled JDK adapter. Keep the legacy `analyze` action out of the visible actions: `qfli-java` currently returns probe success without reading/compiling source, and Next design §3.2/§11 explicitly prohibits treating it as source analysis. Keep the OHOS profile empty until U5. Do not declare `java`, `javac`, `jar`, `javap` or `jshell` as public commands unless each mapped file is a real PIE adapter with its own hosted parser/exec-path gate.

The schema, metadata and inventory must match Next design §§3-5 (lines 131-526): one canonical document, exact platform keys, closed types, whole-document rejection, seven metadata keys, complete both-ABI native inventory, actual PIE/shared/data classification, resource hashes and host-capped limits. Inventory the JDK binaries and libraries from exact staged bytes; do not replace the present strict product hash comparisons with a broader allowlist.

### U3 — Host contract fixtures and package inspection (Java owner)

Add host-only fixtures and deterministic checks without running them locally:

- `test/fixtures/java_toolchain/`: a nested/multi-file `Hello` program, a separately compiled entry/source pair, a Unicode package/file case, an argument/UTF-8/stdin program, a compile-error source, an output-file case and a small invalid-request corpus. Include duplicate decoded keys at nested levels, unknown envelope/lease keys, invalid syntax/Unicode, unsafe request-file ownership, invalid lease version strings, forbidden `entry` path characters/segments, and valid JSON fractional/exponent tokens in integer semantic fields. Fixtures must assert the protocol distinction: pre-correlation invalid envelope/lease produces empty stdout and fixed bounded stderr with exit 2; correlated semantic errors emit `accepted` followed by one failure terminal, without a child process or file mutation. Include snapshot fixtures for unsaved text overriding saved content, nested relative dependencies/assets/package config, cross-root references, symlinks, byte/file/depth/path limits, changes during capture, separate SDK accounting, snapshot retention through process/stream cleanup, and search-only ancestor traversal.
- `tools/ci_java_toolchain.py`: CI entry points for NDK build orchestration, capability/resource synchronization invocation, manifest/asset/native inventory verification, candidate staging and provenance/checksum writing. Keep it separate from existing product package code where possible; call existing shared identity/hash helpers rather than duplicating or weakening them.
- `tools/ci_java_toolchain_tests.py`: Python-standard-library tests for closed metadata, artifact-member cardinality, canonical paths, fixture declarations, digest binding, dual-ABI inventories, output caps, exact artifact naming and run/attempt field presence.
- `test/java_toolchain_contract_test.dart` or native host harness tests for request/event/command semantics where the existing hosted Flutter/native CI can exercise them. Do not fold cross-app cases into the existing legacy `test/interop_receiver_test.cjs` assertions in a way that changes their meaning.

Package inspection must reject missing or extra ABIs, wrong ELF machine, a shared object mislabeled as PIE, a PIE mislabeled as shared, missing dependencies, bad 16 KiB `PT_LOAD` alignment, APK zip-alignment failure, missing manifest/capability fields, resource/hash mismatches, permission/components, or any extension JDK byte differing from the same-run verified runtime inventory. Use `zipalign -c -P 16 4`; preserve the current Java editor package's exact two-ABI check and saved native SHA-256 comparisons.

### U4 — Build provenance and candidate/gate/promotion handoff (Java producer + Next/release owners)

Extend the existing Java producer rather than creating a second ambiguous release source. Keep the current `android` application output and `.github/release-artifacts.json` Android/OHOS entries unchanged. Add the separate `androidToolchain` entry with exactly the four frozen fields: `workflow`, `artifact`, `files`, `applicationId`.

Required Java entry values from Next design §13.1 (lines 1291-1338):

```json
"androidToolchain": {
  "workflow": "app-package.yml",
  "artifact": "qfli-toolchain-java-android",
  "files": ["packages/qfli-toolchain-java-*-android-arm64-x64.apk"],
  "applicationId": "com.azurekiln.qfli.java.toolchain"
}
```

The final APK member is `packages/qfli-toolchain-java-<version>-android-arm64-x64.apk`. Keep the ordinary application APK's current selector and filename independent. Produce `toolchain-provenance.json` and `SHA256SUMS` with the extension APK; record full source SHA, repo/workflow, run ID and attempt, version, application ID, exact two ABIs, APK/manifest/capability hashes, runtime source/input identities and signing state. Record the exact artifact ID/API digest and the candidate job ID/attempt from the upload step itself.

Implement the adopted §13.2.1 three-job flow only after its reviewed reusable gate/verifier inputs exist:

1. `toolchain_candidate` builds and uploads `qfli-toolchain-java-android-candidate-<runId>-<runAttempt>`.
2. `toolchain_gate` directly needs candidate and invokes the reviewed Next reusable workflow at a full reviewed `nextSha`; its candidate identity comes only from direct job outputs.
3. `toolchain_promote` directly needs candidate and gate, re-verifies the same attempt and promotes the original candidate APK/provenance/checksum members unchanged to `qfli-toolchain-java-android`, then uploads a separate promotion receipt.

Use the Next contract's package-check, API 29 x86_64 and actual 16 KiB x86_64 profiles. Test signing uses one ephemeral common debug key for Next, instrumentation and the candidate copy. Do not promote the test-signed APK. Do not make workflow-dispatch overrides, artifact-name/latest lookups, stale-attempt outputs or Core/Next SHA guesses authoritative. A rerun builds a fresh candidate and repeats the whole gate. An immutable final-name conflict requires a new workflow run. Central signing remains in `qflistudio-release`; producer debug/unsigned output is not official signing.

Do not call the new candidate a release success until the whole producer run and same attempt complete successfully and the records pass the approved verifier. The current accepted app-package pin and product packaging checks remain separate from these new gates.

### U5 — OHOS negotiated Java adapter (Java owner after Core S3 receipt)

Keep current legacy implementations and transfer behavior in `ohos/entry/src/main/ets/interop/InteropReceiver.ets`, `InteropAbility.ets`, `InteropBackgroundAbility.ets` and `InteropBackgroundRunner.ets` intact. Do not merge experimental background semantics into the new foreground profile.

After Core S3 provides the shared receiver source and API, copy/synchronize its exact bytes into the Java OHOS source tree using the reviewed Core command and commit the generated SHA/provenance record. Add a Java-specific adapter, for example `ohos/entry/src/main/ets/interop/JavaToolchainAdapter.ets`, that maps negotiated revision-1 `compile`/`run` to the existing `prepareJdk()` and process APIs in `ohos/entry/src/main/ets/entryability/JavaBridge.ets`. Route only authenticated, negotiated revision-1 requests to the adapter. Leave the payload-free `analyze` probe and old Java decoder unchanged. Share Core path/session/sequence/final/busy/cancellation logic; keep only JDK execution and Java artifact mapping in the language adapter.

Add generated capability resources only from `toolchain/capabilities.json`. Enable OHOS actions only after the shared source digest matches Core, receiver identity/wire gates pass, and actual adapter behavior is covered. The current OHOS HAP/APP package success is not evidence for revision-1 interop.

### U6 — Hosted execution acceptance and final availability

The following gates are release blockers, not optional follow-ups:

- Host fixtures: driver request/event parser, command grammar parity with the terminal delegate, source/artifact behavior, error and output bounds, malformed paths, exit/terminal agreement and checksums.
- Package job: pure manifest, no permission/launcher component, package identity, both ABI inventories, PIE/shared classification, dependencies, 16 KiB ELF segment and APK zip alignment checks, exact Core-generated resources, exact same-runtime-input hashes, provenance and narrow artifact cardinality.
- Next reusable Android gate: install Next and the separate extension; start the extension PIE from Next's app process; assert the running driver UID equals Next's UID and executable path is the extension's installed native directory; verify dynamic dependencies, assets, finite input/output, compile artifact, run result, cancellation and cleanup. Run API 29+ and a real 16 KiB x86_64 profile. Shell/run-as execution, extension-self tests, `canExecute()`, or a successful APK build do not satisfy this gate.
- Amendment 2 request parser: hostile structural envelope/lease cases fail before correlation; duplicate keys and unknown envelope keys are rejected at any depth; semantic numeric fraction/exponent spellings survive parsing and fail after `accepted`; integer grammar/ranges, lease version lexical grammar, canonical `entry` UTF-8 path rules, no-follow access and no-side-effect ordering pass hosted tests.
- Amendment 2 snapshot gate: capture unsaved editor input and all selected relative dependencies; enforce 32 MiB/4096-file/64-component/240-byte Android ceilings without counting leased SDK/assets; block source-to-workspace or package-reference escapes; preserve cooperating-component snapshot bytes through edit/update/cancel races; retain leases until process and streams actually clean up; prove ordinary final-file checks through search-only ancestors. Do not claim hostile same-UID protection.
- OHOS: preserve old wire tests; add shared-source byte/hash, capability negotiation, caller identity, ZIP/input, Java compile/run, final-only delivery, artifact grant and honest cancellation tests. Keep any device-only gap explicitly pending.
- Release verifier: same repository/workflow/source SHA/run/attempt, direct artifact IDs/digests, exact candidate/final member hashes, both probes, signatures/attestations and promotion member identity. Only central release signing can establish official signing.

## Java repository ownership map

| Boundary | Files | Owner |
|---|---|---|
| Driver and wrappers | `native/toolchain/android/**` | Java native owner |
| Pure extension module | `android/settings.gradle.kts`, `android/toolchain/**` | Java Android owner |
| Canonical Java source declarations | `toolchain/capabilities.json` | Java owner writes content; Core owns schema/codec/synchronization API |
| Java OHOS adapter | `ohos/entry/src/main/ets/interop/JavaToolchainAdapter.ets`; narrowly scoped negotiated routing only after S3 | Java OHOS owner |
| Host fixtures/checks | `test/fixtures/java_toolchain/**`, `tools/ci_java_toolchain.py`, `tools/ci_java_toolchain_tests.py`, focused test file | Java CI owner |
| Producer workflow and release selector | `.github/workflows/app-package.yml`, `.github/release-artifacts.json`, narrowly scoped `tools/ci_app_package.py` integration | Java package owner; main coordinator controls shared Git/release integration |
| Core shared code and receipt | Core-owned `lib/interop/`, `interop/ohos/`, catalog and generated-source contract | Core owner; Java consumes only reviewed green pin |
| Next discovery/supervision/reusable gate | Next-owned Android/Kotlin/native and reusable workflow files | Next owner; Java supplies candidate and tests, does not edit Next sources |
| Central signing/verifier | `qflistudio-release` | Release owner only |

## Contract and source citations

Frozen contract reference: `qflistudio-next` Amendment 2 commit `9e74ae678acf87573700161c38bc83e4aa09334f`.

- Amendment 2 design source: `.trellis/tasks/12-02-cross-app-toolchains/design.md`, Git blob `e791debc8f9518009ba3b412461cce8ca1244cae`. Review record: `.trellis/tasks/12-02-cross-app-toolchains/research/amendment2-review-receipt.md`, Git blob `a0fff24a642f63771d6c7be473492423150f9fc8`. Amendment 2 narrows its changed surface to Android request parsing and Next-owned per-run project snapshots; the receipt confirms capability, OHOS, runtime and release semantics remain unchanged.
- `design.md` §2 and §2.1 (lines 45-133): IDs, pure APK shape, two ABIs, 16 KiB alignment, exact runtime identity, mandatory Next-UID two-APK gate.
- `design.md` §3 (lines 134-343): one canonical dual-profile document, closed schema, Java operation boundaries, probe-only legacy `analyze`.
- `design.md` §§4-5 (lines 344-529): installed manifest, inventories, trust and installed-package leases.
- `design.md` §6.1 and §6.1.1 (lines 532-628): request parser correlation/semantic boundary, Java request fields, private project snapshot, byte/file/path ceilings and lease lifetime. These Amendment 2 boundaries supersede the request handling described by Amendment 1; distinguish the package snapshot lease from the per-run project snapshot.
- `design.md` §§6.2-6.3 (lines 629-763): environment/adapters and JSONL event contract.
- `design.md` §§7-9 (lines 764-898): typed class artifacts, command/PATH semantics and honest process cleanup.
- `design.md` §§10-12 (lines 899-1362): preview ownership, unchanged additive OHOS negotiation, and bounded artifact grants.
- `design.md` §13.1 (lines 1365-1499): Java artifact selector, APK path and application ID.
- `design.md` §13.2.1 (lines 1500-1620) and §13.3 (lines 1621-1659): unchanged candidate/gate/promotion bindings and hosted release gates.
- `implement.md` at Amendment 2 commit, blob `fcd808d3917857a0b98220f04ae64ec35d1a2fd2`: S3 (lines 84-231), S4 (233-351), S5 (353-441), S6 (443-479), S7 (481-497), file ownership (507-520), and acceptance matrix including A37-A41 (522-569). The Java row at `implement.md:403` keeps Android actions contingent on a real PIE and preserves legacy OHOS compile/run.

Java repository evidence to preserve: `android/app/build.gradle.kts` retains `com.azurekiln.qfli.jvmx` and `arm64-v8a`/`x86_64`; `native/openjdk/stage.ps1` and `.github/workflows/native-build.yml` already stage/build both ABIs and check Android ELF alignment; `tools/ci_app_package.py` and `tools/ci_native_inputs.py` validate same-recipe native inputs; `lib/mobile_jdk.dart` defines the existing JDK launch environment; and the OHOS receiver/bridge files above implement the legacy Java path. Existing rollout research `.trellis/tasks/archive/2026-12/12-02-product-rollout/research/android-abi.md` and `hosted-packages.md` records that current product ABI/hash/signing gates are strict and must remain so.

## Evidence boundary

This is a source-backed implementation plan, not proof of a driver, extension APK, shared Core API, Next S4 runtime, emulator result, release-gate verifier, or official signature. No local build, test, lint, installation, dependency restore, artifact download, emulator or WSL operation was performed. Main owns design/implementation artifacts, source edits, Git operations and promotion approvals.
