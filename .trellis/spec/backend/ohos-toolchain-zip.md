# OHOS Java Toolchain ZIP Contract

## 1. Scope / Trigger

Apply this contract to `JavaToolchainZip.ets`, its raw-inflate port, the future
`ReceiverProjectStage` adapter, and the hosted writer/parser fixtures. The
parser imports the public receiver index from accepted Core
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`. Product Core remains
`8e031313ffc8d531c5a6b4d131f721f35da04c86`.

The parser returns an in-memory inventory. It does not extract files, release
grants, or activate the product receiver. OHOS capabilities remain `actions: []`
and `delivery: "none"`. Validation follows
[Cloud-only Delivery](../guides/cloud-only-delivery.md).

## 2. Signatures

```ts
export interface JavaRawInflateResult {
  readonly inputConsumed: number;
  readonly outputWritten: number;
}
export type JavaRawInflate = (
  input: Uint8Array, output: Uint8Array, control: ReceiverPreparationControl
) => Promise<JavaRawInflateResult>;

export async function decodeJavaToolchainZip(
  archive: Uint8Array, inflateRaw: JavaRawInflate,
  control: ReceiverPreparationControl
): Promise<readonly ReceiverArchiveEntry[]>;

export interface JavaToolchainRawInflater {
  readonly inflateRaw: JavaRawInflate;
  release(): Promise<boolean>;
}
export function createJavaToolchainRawInflater(): JavaToolchainRawInflater;
```

`tools/ci_ohos_zip_writer_fixture.py --core <accepted-checkout> --output <json>`
creates genuine writer fixtures on a hosted runner. The parser suite consumes
that file through `QFLI_JAVA_ZIP_FIXTURES`, with the accepted source checkout
selected by `QFLI_TOOLCHAIN_CORE_ROOT`.

## 3. Contracts

| Boundary | Required behavior |
| --- | --- |
| Encoded input | At most 1 MiB; copy the input before the first asynchronous inflate |
| Decoded inventory | At most 64 entries and 262144 bytes, checked before inflate and after actual output |
| ZIP profile | ZIP32, one disk, version 20, method 8, UTF-8 flag `0x0800` only |
| Producer attributes | DOS creator/version 20 and external attributes `0x01a40000` |
| Metadata | No encryption, data descriptor, ZIP64, extras, comments, prefix or trailing bytes |
| Names | Fatal UTF-8 decoding preserves BOM; Core `validateRelativePath` remains authoritative |
| Name bounds | Core allows at most 240 UTF-16 units; encoded name guard is 720 bytes |
| Paths | Reject duplicate paths, hidden components and file/ancestor conflicts in either order |
| Layout | Local and central names/flags/method/time/CRC/sizes agree; local spans exactly cover the pre-directory region |
| Inflate | Sequential bounded buffers, genuine raw-DEFLATE stream end, exact counters and CRC32 |
| Returned inventory | Exact paths and bytes with `ReceiverArchiveKind.regular` |

The encoded 1 MiB cap is a Java resource profile, not a new Core wire limit.
All metadata and total declared sizes must pass before the first inflate call.
Opaque binary contents remain valid. No text decoding applies to file payloads.

For each member, allocate only `declaredSize + 1` output bytes. The last byte
starts as a guard. Require nonnegative safe-integer counters, full compressed
input consumption, output length equal to the declared size, an unchanged
guard, and matching CRC32. No-progress, dictionary, truncated stream, wrapper
format, extra compressed tail and output exhaustion are not stream end.

The raw-inflate port owns its native stream, honors the original preparation
control, never writes beyond output, and retains neither caller buffer after
settlement. Success requires native teardown. Every result waits for native
I/O to settle. On error, a stage-owned release handle may retain the native
stream and private buffers for cleanup retry. The stage must require its
confirmed release before releasing the lease. Caller buffers never remain
aliased to retained native state.
The parser awaits the actual port Promise and
checks the original `control.stopReason()` between operations; it never races
native work against cancellation.

The platform inflater owns exact-size private ArrayBuffers. Initialize a fresh
`zlib.Zip` with those buffers and their capacities, using `inflateInit2(...,
-15)`. Call `inflate` once with an empty typed `ZStream` and
`zlib.CompressFlushMode.FINISH`. Require `STREAM_END`, then read the fresh
scalar snapshot from `getZStream`. Verify safe-integer counters, conservation
of both supplied capacities and full input consumption. Unused output
capacity is valid: the parser deliberately supplies one guard byte.

Only `inflateEnd` returning `OK` confirms initialized-stream teardown. Copy
actual output into the caller view after that confirmation and a final stop
check. Retain both private buffers and the Zip owner across failed teardown.
Sequential successful members may create fresh streams; concurrent calls,
calls after failure and calls after release are inadmissible. `release()`
latches closure synchronously, shares an in-flight cleanup attempt and awaits
the worker before retrying teardown. The worker never awaits release.

An initialization rejection alone proves no cleanup. Never use an error
message or a generic undefined return as a native absence receipt. The
[source study](../../tasks/12-03-cross-app-toolchains/research/ohos-raw-inflate-design.md)
separates genuine scheduled observation from unqueued native work. Preserve
unconfirmed initialization ownership unless that stronger proof exists.

The future stage follows Core's `ReceiverProjectStage` contract. `readArchive`
returns this inventory without extracting files. Core checks paths, kind,
count, length and SHA against authenticated request files before calling
`materialize(request.files)`. The materializer receives those authenticated
files, not the archive-entry objects.

## 4. Validation & Error Matrix

| Condition | Parser result |
| --- | --- |
| Invalid ZIP metadata, layout, UTF-8 or Core path | `java_zip_invalid` |
| Encoded, count or decoded resource cap exceeded | `java_zip_limit` |
| Original preparation control reports a stop | `java_zip_stopped` |
| Port rejects after its own quiescence | `java_zip_inflate_failed`, or stopped if control reports stop |
| Missing/unsafe/mismatched counters or damaged guard | `java_zip_inflate_result` |
| Actual output CRC differs | `java_zip_crc_mismatch` |

No parser error authorizes filesystem deletion or grant release. Those
confirmations belong to the stage and platform ports.

## 5. Good / Base / Bad Cases

- Good: genuine Core writer bytes with nested paths, Unicode/BOM names, empty
  files or opaque binary contents, including exact count/byte boundaries.
- Base: a file-only DOS20 archive with method-8 raw DEFLATE and exact inventory.
- Bad: genuine writer output containing `.hidden`, a valid archive with bytes
  that differ from authenticated request files, or a stream with trailing
  compressed data. The writer's ability to encode a name does not admit it.

## 6. Tests Required

The hosted writer invokes actual `writePayloadZip` from immutable Core. Its
dependency lock authority is Next `ce6de100593c33f48d326b0a9cb18a7cfcd25e4b`, whose
committed lock selects `archive` 4.2.0. The helper verifies resolved package
identity and source bytes in isolated hosted storage; Core's different lock
is not a substitute. Do not manufacture successful ZIP fixtures in the tests.

`test/interop_toolchain_zip_test.cjs` transpiles production ETS, loads exact
accepted Core modules and uses real bounded host zlib. Assert malformed
metadata is rejected before inflate, exact counters/CRC/bounds, held stop
quiescence, and snapshot isolation by mutating the exact passed Uint8Array.
Actual Core tests clear the initial capability reply, wait for the execution
terminal, and prove no materialize/runtime call for valid ZIPs whose hashes
disagree with authenticated files.

`test/interop_toolchain_raw_inflater_test.cjs` exercises the production owner
with a retained-buffer SDK double backed by real bounded host zlib. The
double returns fresh scalar counters and preserves initialized native state
until End. Cover sequential entries, spare output capacity, caller subarrays,
exact consumed input, malformed counters, held native calls, stop during End,
immediate and concurrent release, failed teardown retries and uncertain init.
Parser integration consumes the same genuine Core writer fixtures. These
checks prove orchestration with a host engine, not OHOS native execution.

`ci_ohos_runtime_compile.py` copies unchanged production sources into a fresh
fixture, binds its Ability to the manifest entry, and requires fresh HAP/ABC
and parser/call-site symbols. It verifies product source/output snapshots are
unchanged. This proves isolated SDK compilation, not actual inflater behavior
or installed-product reachability. See the
[hosted receipt](../../tasks/12-03-cross-app-toolchains/research/ohos-zip-parser-hosted.md).

## 7. Wrong vs Correct

Wrong: require UNIX `S_IFREG` and reject the real writer's DOS attributes.
Correct: accept only the reviewed DOS20 `0644 << 16` profile.

Wrong: extract ZIP entries before the host authenticates their inventory.
Correct: decode in memory, then materialize only Core's authenticated files.

Wrong: infer native buffer ownership or stream teardown from a declaration
probe or hosted Node zlib fixture. Correct: keep actual OHOS raw-inflate and
stage behavior as separate implementation and runtime acceptance gates.
