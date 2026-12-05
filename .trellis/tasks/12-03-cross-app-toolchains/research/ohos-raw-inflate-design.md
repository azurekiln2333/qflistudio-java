# OHOS raw inflate: selected API and ownership design

Date: 2026-12-05. Scope: the production `JavaRawInflate` port for the bounded
Java ZIP parser. Recommended design: private exact-sized buffers, one native
`FINISH` call, and a stage-owned object with retryable release. This records
source evidence and a proposed contract. It does not record native execution.
The current source integration retains uncertain initialization ownership.
It does not implement the stronger absence-query recovery described below.

## Selected SDK evidence

Repository `azurekiln2333/qflistudio-java`, PR head
`7d79d0f55e21df41c0092c79cf81cdd6df238ff5`, synthetic checkout
`36989653f5c8ea36dff5467bdf3e2b6e90d66c11`. GitHub-hosted run
`47398829212`, successful OHOS job `145272270324`, log line `773`, printed the
actual declaration report. The report was read again on 2026-12-05 through
`GET repos/azurekiln2333/qflistudio-java/actions/jobs/145272270324/logs`.
The earlier scoped receipt is [ohos-runtime-zip-hosted.md](ohos-runtime-zip-hosted.md).

The restored SDK metadata identifies API 26, version `26.0.0.105`. The fixed
declaration file is `default/openharmony/ets/api/@ohos.zlib.d.ts`, 115574
bytes, SHA-256
`83768187d310956097d2dae7f8450ce21d09e8fa2446ebad074b4d9d9cb9afdd`.

| SDK source line | Actual declaration |
| --- | --- |
| 1086 | `createZipSync(): Zip` |
| 1215 | `getZStream(): Promise<ZStream>` |
| 1495 | `inflateInit2(strm: ZStream, windowBits: number): Promise<ReturnStatus>` |
| 1661 | `inflate(strm: ZStream, flush: CompressFlushMode): Promise<ReturnStatus>` |
| 1558 | `inflateEnd(strm: ZStream): Promise<ReturnStatus>` |
| 500, 524 | `nextIn?: ArrayBuffer`, `nextOut?: ArrayBuffer` |
| 508, 516, 532, 540 | Optional `availableIn`, `totalIn`, `availableOut`, `totalOut`: `number` |
| 322, 330, 338, 378 | `OK=0`, `STREAM_END=1`, `NEED_DICT=2`, `BUF_ERROR=-5` |
| 257, 289 | `NO_FLUSH=0`, `FINISH=4` |

The factory is synchronous. Every stream operation above is asynchronous.
SDK lines 1483-1484 document raw DEFLATE window bits `[-15,-1]`; use `-15`.
The methods, fields, `OK`, `STREAM_END`, `NEED_DICT` and flush constants carry
`@since 12`, `@atomicservice` and `SystemCapability.BundleManager.Zlib`.
`BUF_ERROR` carries `@since 23`. The namespace also records
`@crossplatform [since 12]`. The report observes no attached `@systemapi` or
`@permission` tags and keeps `publicStatus=not_inferred`. Tag absence does
not decide runtime eligibility.

Direct import `import zlib from '@ohos.zlib'` is evidenced. The kit's
`default/openharmony/ets/kits/@kit.BasicServicesKit.d.ts` imports that default
binding at line 45 and exports the same binding at line 60. Its SHA-256 is
`8be30e3c6424bf78d19cc342893f2a2b44e0aeb323f36253a4b0ab1be5f32e46`.
Production can compare only `OK` and `STREAM_END`; all other statuses and
rejections fail. This avoids accessing `BUF_ERROR` on the project's minimum
SDK18. The existing build profile targets SDK24.

## Immutable upstream implementation evidence

Read-only GitHub contents API observations use repository
`openharmony/bundlemanager_bundle_framework`, commit
`7865b761797896f384e9465298014cdb541cb73e`. All paths below are relative to
`interfaces/kits/js/zip/napi/`. These sources are not identified as the
native binary shipped with the selected SDK or an installed device.

| Path and lines | Observed implementation |
| --- | --- |
| `class_zip/zip_entity.h:26-28` | A new entity has no `z_stream`. The entity stores a `unique_ptr<z_stream>`. |
| `class_zip/zip_n_exporter.cpp:116-128,307-340` | `getZStream` returns a new counters object. It omits buffers. Without an entity stream, its Promise completes with `undefined`. |
| `common/common_func.cpp:125-177,180-220,253-314` | Input descriptors update only supplied members. Buffer fields become native addresses. Reusing old buffer or counter fields resets native state. |
| `common/napi_value.cpp:199-204` | `ToArrayBuffer` obtains the existing ArrayBuffer address through N-API. It does not copy bytes. |
| `class_zip/zip_n_exporter.cpp:1602-1654` | Initialization allocates a new stream and swaps it into the entity only after successful native initialization. |
| `class_zip/zip_n_exporter.cpp:1707-1756` | `inflate` runs in an asynchronous worker. Negative native statuses reject the Promise, including `BUF_ERROR`. |
| `class_zip/zip_n_exporter.cpp:1759-1806` | `inflateEnd` runs in an asynchronous worker. Negative results reject. The wrapper does not clear the entity's stream pointer. |
| `common/napi_async_context.h:29-49` | The asynchronous context retains the Zip receiver. It has no separate input/output buffer references. |
| `common/napi_async_work_promise.cpp:38-71` | Worker execution precedes result completion. Completion resolves or rejects, then deletes the work and context. |
| `common/napi_async_work_promise.cpp:74-100` | Promise creation, work creation or queue failure returns an empty N-API value. The call does not return a normal scheduled Promise. |

Additional source: `openharmony/third_party_zlib`, commit
`9e0e6dcf4ab8d33f214a7732f6b679c6e23254f0`. `zlib.h:467-481` documents
single-call inflation with `FINISH`, complete input and sufficient output.
`zlib.h:510-519` distinguishes genuine stream end from no progress or
insufficient output. `inflate.c:1155-1164` frees the window and state on
successful end and clears the state pointer. These are separate source
identities, not a proven native dependency pairing for the selected SDK.

## Smallest concrete port

Use a fresh Zip for each member. Keep its lifecycle in a stage-owned object.
The object must retain a failed stream until release is confirmed.

1. Check the original `ReceiverPreparationControl`. Copy the caller's input
   view into an exact-sized private buffer. Allocate a private output buffer
   with exactly the caller output view's byte length. Native receives neither
   caller buffer nor a backing buffer that exceeds the supplied view.
2. Call `inflateInit2` with those private ArrayBuffers, their actual
   available lengths and `-15`. Require `OK`. Do not call `getZStream` first:
   the upstream fresh instance has no stream yet.
3. Call `inflate({}, FINISH)` once. The empty typed descriptor preserves
   native pointers and counters. Require genuine `STREAM_END`. Other
   resolved values and rejections fail. One call provides a finite caller
   progress bound without a continuation loop or added output capacity.
4. Await a fresh `getZStream`. Require four present nonnegative safe integer
   counters. Check `totalIn + availableIn == inputLength` and
   `totalOut + availableOut == outputCapacity`. Require full input
   consumption and keep `totalOut <= outputCapacity`. Return native totals,
   not declared ZIP sizes.
5. Await `inflateEnd({})` on every initialized path. Require `OK` before
   treating native resources as released. Serialize all operations.
6. Recheck the original control after each await. If stopped, finish awaited
   teardown before exposing the failure. Copy only `totalOut` bytes to the
   caller output after confirmed end and a final control check.

The parser supplies expected decoded size plus one guard byte. Private output
must retain this exact cap. Copying only bytes actually written preserves
the caller's guard on valid input. The parser independently requires exact
declared counters and CRC. `OK`, a full output buffer, or matching declared
size never substitutes for `STREAM_END`.

Cancellation must not race native calls. A stop notification cannot establish
that a pending worker has stopped touching its buffers. One native call
bounds caller retries; it does not establish an interruptible native runtime
or a maximum worker duration.

## Initialization rejection and release

For the inspected upstream implementation, a rejected initialization of a
fresh exclusively owned Zip has no successful entity swap. Specifically,
`zip_n_exporter.cpp:1630-1635` checks the native result before storing the
new stream. The inspected zlib `inflate.c:173-211` exits before allocation
for version/structure checks, returns on allocation failure, and frees its
allocated state if reset fails. The temporary top-level stream is also
destroyed on the wrapper's negative-result path.

The current implementation treats rejected or unsuccessful initialization
as uncertain ownership. It retains the exact Zip and private buffers and
keeps release retryable. It does not infer release from initialization
rejection or attempt an absence-query recovery in this unit.

Separate unimplemented recovery design: after the operation settles, a
successfully scheduled `getZStream` Promise that fulfills with `undefined`
establishes no entity-owned stream under this source implementation. It
requires a fresh Zip with no other calls or writers. The getter must actually
return a Promise: an empty direct return from scheduling failure is not a
fulfilled no-stream observation. The declaration's `Promise<ZStream>` type
does not express either runtime edge case. A rejected query, missing Promise,
`null` result or malformed object cannot confirm release. A stream snapshot
would require awaited end. This recovery must query before attempting end:
the end descriptor setter creates a zeroed entity stream when none exists
(`common_func.cpp:162-164`), destroying the original absence evidence. This
source-derived mechanism is not an implemented or accepted recovery path.

After an end rejection, retain the exact Zip and private buffers. Reject the
caller operation with no remaining native access to caller buffers. Expose
retryable, serialized stage release and report `resourcesReleased=false`.
Block another inflation from replacing the retained stream. A later end
returning `OK` confirms release. A rejected end, repeated stream error,
numeric counter snapshot or garbage collection does not confirm release.
The inspected API exposes no independent state-release query or forced
dispose primitive. Retry provides another attempt, not guaranteed recovery.

The parser's original comment requires teardown before every settlement.
End rejection makes that literal contract incompatible with bounded failure
and retained cleanup ownership. The production seam must explicitly permit
failed settlement after caller-buffer detachment while the stage retains
the native owner. Stage cleanup must wait for `resourcesReleased=true`.
Keeping the operation Promise unresolved is not a release mechanism.

## Hosted checks and acceptance ceiling

Main has added the real owner source and concrete typed owner/probe call to
`tools/ci_ohos_runtime_compile.py`. This is source integration; hosted
verification is pending. Keep selected-SDK declaration checks distinct from
the fresh import/compile gate.

Hosted doubles should model native state separately from input descriptors
and return new counter snapshots. Cover genuine end, raw mode, trailing or
truncated input, output cap, malformed counters, non-end statuses, rejection,
stop during pending work, held teardown, retry release, caller subarray
bounds, and conservative ownership retention after failed initialization.
Failed initialization must not assert the unimplemented absence-query
recovery. These tests exercise production control flow, not OHOS native code.

The selected SDK declaration suite passed 29 tests in the cited historical
job. No test or compiler was run for this research edit. Upstream source
supports the proposed mechanics. An authorized hosted OHOS execution route
must separately establish native buffer/counter behavior, raw stream end,
initialization failure recovery and post-end quiescence. No device, product
activation, signing, current CI or main acceptance follows from this note.

Only this new research file is assigned to this author. No Git writes, local
validation, dependency/SDK installation, artifact download or WSL operation
was performed. Main owns staging and cloud delivery.
