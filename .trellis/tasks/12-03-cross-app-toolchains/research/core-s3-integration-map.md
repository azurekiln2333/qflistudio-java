# Core S3 source-only integration map

Current receipt, 2026-12-04: accepted external Core implementation and producer
evidence is recorded in [core-accepted-receipt.md](core-accepted-receipt.md).
Java pin-wave authorization and integration remain open. The source review
below retains its original cutoff and historical missing-receipt statements.

Date: 2026-12-03. Task: `12-03-cross-app-toolchains`.

**HELD: the reviewed Core source is not an accepted green dependency pin.**
The green merged Core pin and the thin Dart producer contract are absent.
This note persists the completed read-only review. It authorizes no wiring,
capability change, pin update, runtime availability or release promotion.

## 1. Immutable source and preserved dependency

| Record | Exact identity and scope |
| --- | --- |
| Core source review | `009fbc3c23860780f9383a4c994fa95b3334b6b8`, PR #5, `feat(interop): add shared OHOS receiver lifecycle and grants`. The commit object exists in `E:/MyNewProjects/Temp/qflistudio-core-toolchains-20261203`. API observations below came from `git show <SHA>:<path>`, not uncommitted Core files. |
| Frozen contract authority | Next `2ceb001003b4185b01544242116bb7fb0d07e1e4`, design blob `8117175f49c174d190b340e29d4851a4bc8dba34`. This note adds no wire value or token grammar. |
| Java review source | `5b60124ce9902a415894b3a904028add0c91e090`. APK inspector files had peer-owned uncommitted work during that review. Their function names below are integration seams, not immutable line-number claims for those edits. |
| Java persistence cutoff | `9c846b958b073be2601621be6ca6db28444611ce`. No source review was repeated to create this document. |
| Existing accepted product Core pin | `8e031313ffc8d531c5a6b4d131f721f35da04c86`, in `tools/ci_app_package.py:46-48`. Preserve it. The source-review SHA does not replace it. |
| Accepted S3 merge / green receipt | Absent at this cutoff. No Core CI result or accepted merge is asserted here. |

All Core paths and line ranges in section 2 and section 4 refer to the exact
Core review commit above. Java source observations retain the review cutoff.
Existing Android driver/asset hosted passes are separate from Core S3 acceptance
and do not satisfy the missing shared-producer or OHOS platform gates.

## 2. Exact Core API boundary

### Capability API

The public import is
`package:qfli_studio_core/interop/interop_toolchain.dart`.
The barrel exports capabilities, JSONL, catalog, commands and protocol at
`lib/interop/interop_toolchain.dart:8-12`.

| Source | Reviewed behavior |
| --- | --- |
| `lib/interop/interop_capabilities.dart:97-169` | `ToolchainCapabilities.decode(List<int> utf8Bytes)` validates the complete document, canonicalizes it, applies the 16 KiB canonical-byte ceiling and calculates SHA-256 over those canonical bytes. |
| `lib/interop/interop_capabilities.dart:172-190` | `sha256` is the digest string. `canonicalUtf8` returns a defensive byte copy. `profile(String platform)` returns one isolated platform profile and rejects an unknown platform. |
| `lib/interop/interop_capabilities.dart:194-215` | A profile exposes immutable actions/commands plus delivery, presentation and nestedPath. `action(name)` returns the declared descriptor or null. |
| `lib/interop/toolchain_catalog.dart:1-4,31-32,61-67` | Product lookups supply identity only. A catalog row supplies neither installed support nor an Ability route or accepted suffix. |

The minimum packaging boundary is a **Core-owned thin Dart producer** over this
API. Core assigned that producer, but its entry point, invocation and output
contract are not present in the reviewed handoff. Do not invent a CLI path,
flags, JSON envelope or token rules for it.

The required producer handoff must identify its immutable source and hosted
runtime requirements. It must define how Java obtains canonical capability
bytes, their digest and the platform projection. It must also define failure
behavior and how the producer is bound to the exact accepted Core checkout.
These are required contract topics, not an existing output schema.

Pass the original capability input bytes to Core before any lossy JSON decode.
Do not discard duplicate keys or numeric lexemes in Python first. Do not make a
second Java capability validator authoritative. Keep Java's independent JDK,
ELF, archive and package inventory checks; they are not capability grammar.

### OHOS public receiver API

`interop/ohos/receiver/v1/index.ets:1-19` exports the typed contracts and shared
host/codec helpers. The Java adapter should import that public surface rather
than internal state modules.

- `createInteropReceiverHost(ports)` constructs the host
  (`receiver_host.ets:351-353`).
- The host exposes `onColdStart`, `onWarmWant`, `requestCancel`, `onReady`,
  `dispose`, `publishArtifactGrant` and `sweepGrants`
  (`types.ets:229-237`).
- `ReceiverPorts` supplies receiver identity, fixed Studio callback routing,
  clock/hash/capability reads, real input-grant checks, staging, synchronous
  runtime-handle creation and output-grant operations (`types.ets:208-224`).
- `ReceiverRuntimeHandle.completion` and
  `stopAndRelease(reason): Promise<ReceiverStopOutcome>` are different fences.
  Stop outcome contains both `runtimeStopped` and `resourcesReleased`
  (`types.ets:112-126`).

## 3. Proposed disjoint Java ownership after the gates

These are proposed units for main to assign. This note changes none of them.

| Unit / proposed owner | Java paths | Minimum integration boundary |
| --- | --- | --- |
| Packaging adapter | `tools/ci_java_toolchain_assets.py`, `tools/ci_java_toolchain_assets_tests.py` | Replace independent capability authority at `_load_capabilities` / `validate_capabilities` with consumption of the accepted Core producer. Use its exact canonical bytes/digest when staging capabilities and recording identity. Preserve verified JDK/native inventories. Current seams are `assets.py:628-637,903-925,984-1043`. |
| Main: authored capability input | `toolchain/capabilities.json` | Retain the single dual-platform input. OHOS remains actions `[]`, commands `{}`, delivery `none`, nestedPath `false` until a reviewed Java adapter supports an action. Do not infer actions from Android or the catalog. |
| Main: pin and hosted producer wiring | `tools/ci_app_package.py`, `.github/workflows/app-package.yml`, `.github/workflows/cloud-checks.yml` | Preserve the existing pin now. After acceptance, provide the exact Core checkout and producer runtime in the hosted jobs. The reviewed Android extension job at `app-package.yml:99-148` has no Core checkout/Dart producer setup. |
| Main: generated receiver source | `ohos/entry/src/main/ets/interop/shared/core/**` | Import byte-identical shared source and provenance from the accepted Core commit. Never hand-edit generated receiver modules. See section 4. |
| p2 candidate: Java foreground adapter | Proposed `ohos/entry/src/main/ets/interop/JavaToolchainAdapter.ets`; existing `ohos/entry/src/main/ets/interop/InteropAbility.ets` and `InteropReceiver.ets` | Implement Java-owned OS/runtime ports. Delegate revision-1 authentication/session/grant policy to the shared host. Preserve legacy decoding/execution behind the authenticated Ability front door. |
| p2 candidate: adapter regressions | Proposed `test/interop_toolchain_receiver_test.cjs`; existing `test/interop_ability_test.cjs` and `test/interop_receiver_test.cjs` | Exercise production adapter/Ability paths and retain legacy regressions. Keep doubles separate from genuine SDK/device evidence. |
| Separate native-stop unit, only if assigned | `ohos/entry/src/main/cpp/jdk_process.cpp`, `ohos/entry/src/main/cpp/types/libqfli_jdk_layout/index.d.ts` | Establish the required bounded stop/reap/resource fence. Existing direct-PID operations do not prove descendant termination. |
| Main: OHOS hosted gate | `.github/workflows/interop-check.yml` | Add exact-Core source drift checking and adapter checks to the existing pull-request workflow. |
| Reserved for p5 / handoff required | `tools/ci_java_toolchain_apk.py`, `tools/ci_java_toolchain_apk_tests.py` | Inspector currently calls capability checks through `assets.py`. Coordinate any shared-authority change only after p5 releases these paths. |

Existing runtime/setup seams are
`ohos/entry/src/main/ets/entryability/JavaBridge.ets:38-94` and
`ohos/entry/src/main/cpp/jdk_process.cpp:76-164`. Reuse them only within their
proven behavior. A need to change them requires an explicit ownership handoff.

The OHOS capability-resource filename/output contract remains held with the
producer handoff. Its existing resource root is
`ohos/entry/src/main/resources/rawfile/`; this note freezes no new filename.

Exclude `InteropBackgroundAbility.ets`, `InteropBackgroundRunner.ets`, their
experimental cancellation transport, unrelated source changes and `icon/`.
Do not merge the background transport into a negotiated foreground fallback.

## 4. Exact generated destination and provenance

Core's source set is exactly `interop/ohos/receiver/v1/**`. At the reviewed
commit it contains `capability_codec.ets`, `event_writer.ets`, `identity.ets`,
`index.ets`, `payload_grants.ets`, `receiver_host.ets`, `request_codec.ets`,
`session_registry.ets`, `strict_json.ets` and `types.ets`.

The existing Core tool is `tool/interop/sync_ohos_receiver.py`:

- `SOURCE_PATH` is `interop/ohos/receiver/v1` and `DESTINATION_PATH` is
  `interop/shared/core` (`:19-23`).
- To reach the proposed Java destination, its consumer root must be Java's
  `ohos/entry/src/main/ets`, **not the Java repository root**.
- The resulting destination is
  `ohos/entry/src/main/ets/interop/shared/core/`.
- Use an explicit full accepted Core commit for `--core-ref`. The tool reads
  immutable Git blobs, not a dirty source directory (`:60-82`). The reviewed
  `009fbc3c...` SHA is not an accepted sync pin.
- `CORE-SOURCE-MANIFEST.json` records schema, sourceRevision, sourcePath and
  sorted source paths with byte lengths/SHA-256. It excludes its own metadata.
  `CORE-SOURCE.sha256` contains the manifest-byte digest plus LF (`:85-102`).
- `--check` reports missing, modified and unexpected files without repair.
  `--sync` refuses unexpected files and never deletes them (`:125-152`).

Future generation/checking runs only on GitHub-hosted runners. No copy, sync,
checker or provenance generation was executed for this research note.

## 5. Held OHOS platform and runtime requirements

### Actual caller identity and self version

Core normalizes the OS Want fields named by
`interop/ohos/receiver/v1/identity.ets:3-24`. Pure normalization cannot prove
that an adapter received them from the OS.

The Java integration still needs evidence from its pinned OHOS SDK/runtime
(`tools/ci_app_package.py` records SDK `26.0.0.821`, API `26`) for:

1. Actual system-populated caller bundle, UID and access token on both cold
   `onCreate` and warm `onNewWant` paths.
2. Authentication before pending/busy state changes, URI access, cancel or reply.
3. Trusted own bundle/UID/token and installed `BundleInfo.versionCode` lookup.
   Return the version as the required canonical decimal string, not a caller
   field or a hard-coded source version.

Current `InteropAbility.ets:27-47` stores/checks Wants before legacy parsing.
`InteropReceiver.ets:148-217` is the legacy decoder and trusts the claimed
caller bundle. Neither proves OS provenance. Do not substitute lifecycle
`IPCSkeleton` identity or `want.bundleName` for the original caller. The exact
SDK extraction/self-identity APIs remain unverified in this review.

Preserve legacy behavior after the authentication gate. Route negotiated
requests through the shared host. Its registry is the revision-1 authority;
do not add an adapter-owned competing queue/generation/cancel state machine.
The shared decoder's legacy branch is not a replacement for Java's legacy
compile/run executor (`request_codec.ets:213-239`).

### Input staging and real URI grants

`ReceiverPorts.hasInputReadGrant` must apply the pinned SDK's real grant bit
(`types.ets:216-218`). No numeric flag is guessed here. The adapter must create
fresh session-owned storage, copy the granted URI and inventory bounded archive
entries without extracting unvalidated links (`types.ets:139-150`). Core compares
paths, counts and bytes before materialization
(`receiver_host.ets:175-198`). Keep OHOS's 64-file/256 KiB input policy separate
from Android's complete-snapshot limits (`request_codec.ets:12-13`).

OS URI grant visibility, scoped creation/revocation and restart behavior remain
platform gaps. Output grants need real adapter ports for create, persist,
recover, revoke and owned-data deletion (`types.ets:199-207`). Core enforces the
900,000 ms lifetime and monotonic-epoch recovery policy
(`payload_grants.ets:7,30-62,137-170`), but injected ports are not OS proof.
The adapter must supply a real monotonic clock/epoch, not invent continuity.

### Java start, descendants and cleanup

`startRuntime` must return its stop handle synchronously before asynchronous
JDK preparation/launch (`types.ets:219-220`). Cancellation/deadline intent must
fence a late launch. `JavaBridge.ets:87-94` supplies asynchronous JDK preparation,
not that full session fence.

`jdk_process.cpp:76-164` forks, tracks, signals and reaps a direct PID.
`cancelJava(pid)` returning does not prove termination. `pollJava(pid)` observing
that child's exit does not prove its descendants stopped. A bounded descendant
stop/reap and runtime-resource confirmation remains absent from this handoff.
Do not manufacture `runtimeStopped=true` or `resourcesReleased=true` from a
successful callback, token match, kill request or direct-PID exit alone.

The Core host releases the input stage only after runtime stop and resource
release, and retains its slot when cleanup is unconfirmed
(`receiver_host.ets:255-289`). Preserve that fence. A failed stop must not delete
files still in use or admit another execution as though cleanup succeeded.

### Compile artifacts and fixed replies

Current Java `InteropReceiver.ets:449-535` compiles/runs via the JDK and reports
text. Its compile-only path emits completion then cleans temporary output;
it does not publish revision-1 typed artifact grants. The future Java adapter
must supply real class bytes/descriptors and call the shared artifact publisher.
Core rejects successful compile without a required typed output
(`receiver_host.ets:316-326`). Do not enable OHOS compile from the existing text
success alone.

Replies must use the fixed Studio destination/action from the Java platform
adapter (`types.ets:210-222`). Core bounds terminal text and constructs the
closed result (`event_writer.ets:12-32,63-85`). A caller-selected callback route
is not an adapter port. Actual Ability routing/native boolean/grant behavior
still needs genuine OHOS evidence.

## 6. Concrete post-green sequence

1. Main obtains the full accepted merged Core SHA and its exact-source successful
   required workflow/job receipts. Record the API/source receipt separately from
   OHOS device and release acceptance. Do not substitute PR source `009fbc3c...`.
2. Receive Core's producer contract: actual entry point, invocation, hosted
   dependency setup, byte/digest/profile outputs, failures and exact-source
   binding. Until then, do not add a Java CLI wrapper or duplicate grammar.
3. Main assigns the disjoint packaging, generated-copy, Java receiver and native
   stop units. Wait for p5's inspector handoff before changing inspector/tests.
4. Integrate producer bytes through the packaging seam. Compare generated
   capabilities, embedded manifest projection, hashes and final APK bytes in
   hosted tests. Keep native/JDK integrity checks and the frozen vector cases.
5. Sync/check the exact shared receiver subtree and provenance on a hosted
   runner. Keep Java platform/runtime code outside the generated destination.
6. Implement the authenticated Ability front door and Java ports after the
   actual SDK identity/version/grant interfaces are established. Keep legacy
   foreground regressions and experimental background behavior independent.
7. Prove early/late cancel, readiness/deadline, fresh archive staging, explicit
   empty versus absent stdin, source-free class execution, output grants and
   real stop/cleanup fences. Host doubles, genuine SDK compilation and actual
   OS/device execution are distinct evidence sets.
8. Change OHOS capability declarations only for reviewed, implemented actions.
   Main records the accepted Core pin/producer/source provenance and runs all
   affected PR gates. Next-UID API29/actual-16-KiB, release verifier and central
   signing/promotion receipts remain separate gates.

## 7. Blocking receipt matrix

| Held item | Required resolution | Current boundary |
| --- | --- | --- |
| Accepted green merged Core pin | Main receives exact merge SHA plus required hosted successes. | Preserve `8e031313ffc8d531c5a6b4d131f721f35da04c86`. |
| Core thin Dart producer | Core supplies reviewed entry point and output/invocation contract. | No guessed flags/schema and no Java capability reimplementation. |
| OHOS identity/version provenance | Inspect exact SDK/runtime APIs and establish cold/warm OS behavior. | Shared normalizers and static app metadata are not proof. |
| Real input/output grants and epoch | Establish SDK grant operations, persistence, restart expiry and monotonic continuity. | Pure Core grant state does not supply OS ports. |
| Descendant stop/resource fence | Establish bounded real termination/reap and owned-resource release. | Direct-PID kill/poll is insufficient. |
| Java OHOS action/artifact integration | Complete adapter, typed outputs, hosted regressions and platform receipts. | Current OHOS action profile stays empty. |
| Next/release acceptance | Main receives the separate immutable runtime/verifier/signing receipts. | Source review and package creation imply no availability or promotion. |

## 8. Change and execution boundary

This unit owns only this research document. Main owns staging, commits, pins and
workflows. No source, generated receiver copy, implementation or dependency pin
changed. No local build, test, analyzer, formatter, syntax checker, installation,
download, WSL session or Git write ran. Preserve all peer changes and `icon/`.
