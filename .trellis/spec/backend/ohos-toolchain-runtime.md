# OHOS Java Toolchain Runtime Contract

## 1. Scope / Trigger

Apply this contract when changing `JavaToolchainRuntime.ets`,
`JavaToolchainPublication.ets`, or their shared receiver boundary. Both modules
consume the public Core receiver index from accepted implementation
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`. The separate product Core pin remains
`8e031313ffc8d531c5a6b4d131f721f35da04c86`.

This adapter compiles Java source. Product `toolchain/capabilities.json` keeps
OHOS `actions: []` and `delivery: "none"`. A compiled module does not activate
an Ability, authenticate callers, implement an archive stage, or prove device
execution. Native ownership follows [Mobile JDK](./mobile-jdk.md). All validation
follows [Cloud-only Delivery](../guides/cloud-only-delivery.md).

## 2. Signatures

```ts
declare function createJavaToolchainStartRuntime(
  context: common.UIAbilityContext,
  monotonicNow: () => number,
  sha256: (bytes: Uint8Array) => string
): (request: ReceiverRequest, execution: ReceiverExecutionContext) => ReceiverRuntimeHandle;

declare function createJavaToolchainPublicationBridge(ports: ReceiverGrantPorts): JavaToolchainPublicationBridge;

declare function isConfirmedJavaToolchainPublicationRollback(
  error: Error, binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[]
): boolean;
```

Use accepted Core `ReceiverRequest`, `ReceiverExecutionContext`,
`ReceiverRuntimeHandle`, `ReceiverRuntimeOutcome` and `ReceiverStopOutcome`.
The handle returns synchronously. Its `completion` reports
`{ exitCode, reason, text, outputTruncated }`. Its
`stopAndRelease(reason)` resolves `{ runtimeStopped, resourcesReleased }`.
Completion alone does not release resources. `JavaToolchainPublicationBridge`
provides `grants` and `wrapStartRuntime(start)` for the same receiver host.

## 3. Contracts

### Admission and sources

The factory validates and copies source bytes before returning the handle.
JDK preparation and publication start in a later Promise continuation. Supply a
monotonic clock returning nonnegative safe-integer milliseconds and a SHA-256
function returning 64 lowercase hexadecimal characters.

| Boundary | Required value |
| --- | --- |
| Request | Nonlegacy `purpose=execute`, `action=compile`, `language=java` |
| Entry | Valid relative `.java` path present in the supplied files |
| Invocation | Empty `argv` and `options`; absent stdin with zero bytes |
| Execution input | `stdinPresent=false`, zero bytes, `policy=none`, `fallback=eof`, `overlay=none`, `eof=true` |
| Binding | Core `sameBinding(request, execution.binding)`; Studio caller bundle; validated receiver identity |
| Correlation | 32 lowercase hexadecimal session ID, 64 lowercase hexadecimal token, positive safe-integer generation |
| Deadline | Timeout `1000..120000` ms; safe-integer deadline still in the future and at most one timeout away |
| Input inventory | `1..64` files, at most `262144` bytes, valid relative paths, no duplicate or file/ancestor paths |
| Stage | Valid absolute `projectRoot`; complete inventory matches copied request paths, sizes and bytes |

Sort the copied inventory. Check the real stage before launch and again after
successful compilation. Read regular files with `NOFOLLOW`; compare opened
inode/size with inventory and final path metadata. Reject symlinks, special
files and inode aliases visible within the inventory. The selected SDK exposes
`ino`, not `nlink`; this is not complete external-hardlink detection.

### Work, compiler and native fence

Before creating work, reject overlap in either direction between the input
stage and `<cacheDir>/qfli_toolchain_runtime`. Atomically create a fresh leaf
`<sessionId>-<generation>-XXXXXX` with `mkdtempSync`. Capture its returned path
and inode as the deletion owner. Never adopt an existing leaf. Retain an
allocation whose inode could not be captured. Remove only that captured leaf,
after checking ownership; retain the shared namespace, input stage and JDK.

Invoke the real module compiler through `startJava`, with `/dev/null` stdin:

```text
java -Xmx256m -XX:-UsePerfData -Dfile.encoding=UTF-8
  -Djava.io.tmpdir=<prepared-home>/tmp
  -m jdk.compiler/com.sun.tools.javac.Main
  --release 17 -encoding UTF-8 -proc:none -implicit:none
  -classpath <fresh-leaf>/classes -d <fresh-leaf>/classes <all staged .java paths>
```

Do not run a compiled main class. Preserve the native opaque handle until an
integer `pollJava` result confirms the private descendant drain, supervisor reap
and control close. A child exit or cancel request alone is insufficient. Share
the monitor and stop attempt. Poll at 40 ms; a stop wait is bounded by 5000 ms
and its poll count. Failure retains ownership instead of inventing an exit.

Drain stdout and stderr through fatal streaming UTF-8 decoding, including bytes
beyond the 4096-byte display bound. Finish the decoder after native termination.
Existing empty terminal streams are valid; missing streams are errors. Retain
the exact `fs.File` owner when close fails. A failed read/close/poll attempt
cannot report resources released. Later safe cleanup can retry without
re-polling or cancelling an already cached terminal handle.

### Artifacts and publication

Inventory all output counts and sizes before opening class payloads: `1..64`
regular `.class` files, at least 8 bytes each, at most `33554432` bytes total,
with `CAFEBABE` magic. Sort paths and publish exact bytes with typed descriptors:
`id=java-class-0001` onwards, `path=classes/<relative>`, `type=java-class`,
`size=bytes.length`, lowercase SHA-256, `abi=none`, `runMode=vm`.

Reserve a publication attempt before calling the actual Core publisher. Match
its create call by original files-array identity and full binding. Copy caller,
receiver bundle/UID/token/version, session/token/generation, descriptor values,
created grant ID/URI/size/hash and timestamps. Core reconstructs the record and
descriptors; correlate the first record by complete values, then retain its
exact identity and epoch. Mutation, ambiguous matches and repeated create do
not provide cleanup evidence.

Only positively completed actual revoke **and** delete for that attempt can
produce the private rollback marker. Require rejection, no cleanup failure and
zero pending I/O **for that attempt**. The guard consumes the marker once for
the same binding and files array. Recovered or previously observed records
cannot attest a new attempt. An older retained output's TTL cleanup is
independent and cannot veto the current attempt's confirmed rollback.

A plain publication rejection, including `Error('stale_session')`, retains the
runtime leaf and receiver slot. Do not retry publication or infer rollback from
error text, grant ID, cancellation, or process exit. A confirmed rollback
permits local cleanup; it does not convert cancellation/error into success.
Core must confirm runtime cleanup and stage release before its terminal reply.

## 4. Validation & Error Matrix

| Condition | Required result / retained owner |
| --- | --- |
| Unsupported request, stdin, binding or deadline | Synchronous validation error; no native launch |
| Changed stage or overlapping work namespace | `runtime_stage_changed` / `runtime_stage_overlap`; fail before unsafe use |
| Native start throws before launch commit | No live callback; preserve any allocated leaf for safe cleanup |
| Invalid handle or unconfirmed native stop | No fabricated terminal fence; retain process/scratch ownership |
| javac exits nonzero | Actual exit and `program_exit` diagnostics; no publication |
| Excess output, nonclass bytes or invalid digest | `runtime_output_limit`, `runtime_nonclass_output` or `runtime_digest_invalid`; no publication |
| Missing, malformed or unreadable terminal stream | Error outcome; resources remain unreleased while I/O is unconfirmed |
| Failed close or leaf removal | `{ resourcesReleased: false }`; retain the File/leaf and permit safe cleanup retry |
| Unknown publication rejection or failed revoke/delete | Retain the leaf and slot even if native execution has stopped |
| Foreign/recovered same-ID record or mutated descriptor/epoch | No rollback marker; retain current ownership |
| Exact rejected publication has confirmed rollback | Consume one marker; allow cleanup after actual I/O settles |
| Old grant TTL revoke remains pending | It supplies no current receipt and does not block a different confirmed attempt |

## 5. Good/Base/Bad Cases

- Good: nested and UTF-8 Java sources compile to usable Java 17 classes, with
  actual output copied before runtime and stage removal. No `main` is required.
- Base: empty terminal streams and no stdin remain valid; ordinary cleanup
  releases the private leaf once and preserves the shared JDK.
- Bad: 65 class files or oversized bytes fail before class-payload reads.
- Bad: an incomplete UTF-8 suffix beyond the display bound still fails decoding.
- Bad: a recovered same-ID grant is cleaned while current data remains live;
  that cleanup cannot free the current runtime or slot.

## 6. Tests Required

Run only through GitHub-hosted workflows.
`node --test test/interop_toolchain_runtime_test.cjs` requires Linux,
`GITHUB_ACTIONS=true`, `RUNNER_ENVIRONMENT=github-hosted`, `QFLI_TYPESCRIPT`
pointing to TypeScript `4.9.5`, an actual JDK 17 `JAVA_HOME`, and
`QFLI_TOOLCHAIN_CORE_ROOT` at the exact accepted Core SHA. Compare synced Core
bytes with committed sources before executing the production ETS.

Assert real javac outputs/diagnostics, bounds before reads, preparation and
native-drain cancellation, retained File owners, strict UTF-8, cleanup retry
without duplicate kill/poll/publication, actual Core publication order, held and
failed revoke/delete, same-ID mismatches, recovered records and overlapping old
TTL cleanup. Failure injection supplements real compiler and grant I/O.

The [bounded hosted receipt](../../tasks/12-03-cross-app-toolchains/research/ohos-runtime-zip-hosted.md)
records PR head `7d79d0f55e21df41c0092c79cf81cdd6df238ff5`, synthetic checkout
`36989653f5c8ea36dff5467bdf3e2b6e90d66c11`:

| Evidence | Exact hosted result | Acceptance boundary |
| --- | --- | --- |
| Runtime suite | Run `47398829039`, job `145271432616`, 35/35 pass | Actual production ETS/Core with Linux-adapted ports and real JDK 17 |
| Fresh ArkTS fixture | Run `47398829212`, OHOS job `145272270324`, real `CompileArkTS` success | Separate unsigned fixture; protected product unchanged; Ability method compiled, not invoked |
| Selected SDK ZIP declarations | Same OHOS job, 29 tests pass, API 26 | Declaration/readback evidence; no archive parser or inflate execution |

The isolated compiler gate stages production runtime/publication/JavaBridge,
shared receiver and real dependencies. Require fresh ABC/HAP, entry binding and
runtime symbols, with product snapshots unchanged. Keep constructor fields
outside parameter lists, rethrow only narrowed `Error` values, preserve branded
Error identity, and type returned object literals explicitly for ArkTS.

These results do not prove OHOS native/N-API/JLI or proc behavior, caller
identity, grants, ZIP staging, installed-product activation, device cleanup,
signing, release promotion, all Application jobs, or final main acceptance.

## 7. Wrong vs Correct

Wrong: test `error.message === 'stale_session'`, match only a grant ID, or wait
for every bridge operation globally before deleting the current runtime leaf.
Correct: use the private one-use rollback receipt for this exact attempt; leave
unrelated retained-output expiry independent.

When a reviewed adapter supplies actual platform ports, wire both bridge seams
into one typed host configuration. `ReceiverPorts` fields are readonly:

```ts
const bridge = createJavaToolchainPublicationBridge(platformPorts.grants);
const runtime = createJavaToolchainStartRuntime(context, monotonicNow, sha256);
const ports: ReceiverPorts = {
  receiverBundle: platformPorts.receiverBundle,
  studioBridgeAction: platformPorts.studioBridgeAction,
  clock: platformPorts.clock, sha256: platformPorts.sha256,
  readOwnIdentity: platformPorts.readOwnIdentity,
  readCapabilities: platformPorts.readCapabilities,
  hasInputReadGrant: platformPorts.hasInputReadGrant,
  createStage: platformPorts.createStage,
  replyToStudio: platformPorts.replyToStudio,
  grants: bridge.grants,
  startRuntime: bridge.wrapStartRuntime(runtime),
};
const host = createInteropReceiverHost(ports);
```

Wrapping only `startRuntime` cannot observe actual grant rollback. Wrapping
only grant ports cannot bind rollback to the runtime's exact publication.
Neither this example nor the compile fixture authorizes changing the empty
product OHOS action list.
