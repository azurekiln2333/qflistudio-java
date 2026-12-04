# OHOS runtime fixture and ZIP SDK: bounded hosted receipt

Date: 2026-12-04. **Frozen scoped receipt for PR head
`7d79d0f55e21df41c0092c79cf81cdd6df238ff5`: the selected-SDK declaration
suite passed 29 tests, a fresh isolated ArkTS fixture compiled the production
runtime, and the current hosted runtime suite passed 35/35 tests.** These are
three distinct evidence classes, not product/device/main acceptance.

Application packages run `47398829212` is **not accepted as whole-run green**.
At the single scoped jobs-API observation completed by `2026-12-04T18:57:17Z`,
OHOS had succeeded, macOS had succeeded, and iOS remained `queued` with null
conclusion. No subsequent polling was performed. Pi3 supplied exact primary
success locators; this author independently read each cited job log once.

## 1. Source, checkout and job identities

| Boundary | Exact identity |
| --- | --- |
| Repository / event | `azurekiln2333/qflistudio-java`, PR `2`, `pull_request` |
| Run/API PR head | `7d79d0f55e21df41c0092c79cf81cdd6df238ff5` |
| Actual OHOS / interop checkout | `36989653f5c8ea36dff5467bdf3e2b6e90d66c11` |
| PR base / first synthetic-merge parent | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| Head and synthetic-merge tree | `4f2f7e9be02ec3ff2600d82dc228e2dc3e9e5822` |
| Dedicated accepted Core | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| Unchanged product Core | `8e031313ffc8d531c5a6b4d131f721f35da04c86` |
| Application run / attempt | [47398829212](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47398829212) / `1` |
| OHOS job | [145272270324](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47398829212/job/145272270324), `Package / ohos`, `completed/success` |
| Interop run / attempt | [47398829039](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47398829039) / `1`, `completed/success` |
| Interop job | [145271432616](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47398829039/job/145271432616), `host-contracts`, `completed/success` |

Both evidence jobs use GitHub-hosted `ubuntu-24.04`. OHOS ran
`18:35:09Z–18:42:01Z`; interop ran `18:32:51Z–18:33:44Z`, on 2026-12-04.
OHOS checkout log line `141` and interop line `128` explicitly say that the
head was merged into the base above. The commit API confirms those parents.
This is a **synthetic PR test merge**, not a merge into main. The fixture DTO's
`sourceRevision` is the actual checkout, not the distinct API PR head. [J][M][O][I]

The single Apple-job snapshot records iOS job `145272270401` as `queued`,
`conclusion=null`, `completed_at=null`; macOS job `145272270547` as
`completed/success`, completed `18:55:33Z`. The Application run API itself
returned `status=queued`, `conclusion=null`. No all-jobs/all-checks success,
final-main result or completion of the overall Application run is inferred. [R][J]

## 2. Actual ZIP-SDK declarations and 29-test result

OHOS step `15`, **Inspect bounded in-memory inflate declarations in the
restored SDK**, succeeded during API interval `18:36:43Z–18:36:44Z`. The log
at `18:36:43.9771312Z` shows the actual hosted commands:

```text
python -B tools/ci_ohos_zip_sdk_probe.py --sdk-home "$HOS_SDK_HOME" \
  --report build/app-package/ohos/reports/ohos-zip-sdk.json
python -B tools/ci_ohos_zip_sdk_probe_tests.py
```

The report path is the fixed output selected by the workflow; primary evidence
for the observed report is the printed JSON at O line `773`, timestamp
`18:36:45.0201053Z`. Step `16` prints bounded declaration reports. The ZIP
report has `schema=1`, `status=success`, `publicStatus="not_inferred"`, and
source root `default/openharmony/ets`. Its SDK is **API 26**; “29” below is
the test count, not an API version. SDK metadata `default/sdk-pkg.json` is
`322` raw bytes with SHA-256
`285eded3340dc45d56395792eea52cbc60cfb62cfcb7abed923a0505fac05724`.
[O:691–746,773]

| Fixed restored declaration file | Raw bytes | Raw SHA-256 | Match / absence records |
| --- | --- | --- | --- |
| `default/openharmony/ets/api/@ohos.zlib.d.ts` | `115574` | `83768187d310956097d2dae7f8450ce21d09e8fa2446ebad074b4d9d9cb9afdd` | `23 / 0` |
| `default/openharmony/ets/kits/@kit.BasicServicesKit.d.ts` | `4177` | `8be30e3c6424bf78d19cc342893f2a2b44e0aeb323f36253a4b0ab1be5f32e46` | `2 / 0` |

Match counts include scopes, fields, constants and exports. They do not mean
23 executed functions. The actual zlib source ranges establish:

| Source lines in `@ohos.zlib.d.ts` | Observed declaration |
| --- | --- |
| `1086` | `createZipSync(): Zip` |
| `1206`, `1215` | `interface Zip`; `getZStream(): Promise<ZStream>` |
| `1495` | `inflateInit2(strm: ZStream, windowBits: number): Promise<ReturnStatus>` |
| `1661` | `inflate(strm: ZStream, flush: CompressFlushMode): Promise<ReturnStatus>` |
| `1558` | `inflateEnd(strm: ZStream): Promise<ReturnStatus>` |
| `492`, `500`, `524` | `interface ZStream`; optional `nextIn` / `nextOut`: `ArrayBuffer` |
| `508`, `516`, `532`, `540` | Optional `availableIn`, `totalIn`, `availableOut`, `totalOut`: `number` |
| `322`, `330`, `338`, `378–379` | `OK=0`, `STREAM_END=1`, `NEED_DICT=2`, `BUF_ERROR=-5` |
| `257`, `289`, `2316` | `NO_FLUSH=0`, `FINISH=4`, `export default zlib` |

Attached `inflateInit2` documentation at `1483–1484` preserves the window
ranges, including **Raw Deflate `[-15, -1]`**. The methods/buffer declarations
retain `@since 12`; `BUF_ERROR` retains `@since 23`. These are unevaluated
SDK documentation, not measured native inflater behavior. Missing local
`@systemapi` / `@permission` tags do not establish public status or permission
eligibility. The report preserves parent scope, annotations and numbered
excerpts within a `2 MiB` input / `64 KiB` report budget. [O:773]

The actual kit shape is **not** a guessed direct module re-export. Source line
`45` imports `zlib` from `@ohos.zlib`; grouped export line `60` exports that
same local binding. The report records `bindingForm=default_import_grouped_export`,
`sameBindingIdentity=true`, module `@ohos.zlib`, imported `default`, exported
`zlib`, and the original import line range. [O:773]

The suite prints `Ran 29 tests in 0.653s` at `18:36:44.9433276Z`, then `OK`
at `18:36:44.9433467Z` (O `744–746`). Of these, **three are selected-SDK
cases**, with the other 26 belonging to the declaration fixture suite. All
three selected cases explicitly print `... ok` at O `713–715`:

- `test_selected_sdk_raw_metadata_identities_and_exact_excerpt_readback`
- `test_selected_sdk_requires_memory_inflate_methods_buffers_and_counters`
- `test_selected_sdk_requires_status_flush_constants_and_exact_kit_export`

Their timestamps are `18:36:44.3665132Z–18:36:44.3669750Z`. The selected
cases require the restored `HOS_SDK_HOME`, with no fixture fallback. This is
bounded declaration and readback evidence only: no ZIP parser/staging,
raw-DEFLATE invocation, native buffer/counter semantics, cancellation,
I/O-quiescence or device behavior is established. [T][O]

## 3. Actual fresh ArkTS fixture compilation

OHOS step `19`, the ordinary product build/inspection, succeeded first. Step
`20`, **Compile the production Java runtime in a fresh ArkTS fixture**, then
succeeded during API interval `18:41:19Z–18:41:36Z`. Its actual command group
starts at O `4006`, `18:41:19.6653762Z`, invoking
`python -B tools/ci_ohos_runtime_compile.py`. [J][O]

The **separate fixture** reports:

| Primary log locator | Observed result |
| --- | --- |
| O `4181`, `18:41:34.8435774Z` | `Finished :entry:default@CompileArkTS... after 8 s 533 ms` |
| O `4190`, `18:41:34.8444173Z` | `BUILD SUCCESSFUL in 11 s 831 ms` |
| O `4192`, `18:41:34.8445179Z` | `34 tasks in total: 34 executed, 0 up-to-date` |
| O `4194`, `18:41:36.1100411Z` | Final printed compiler receipt below |

| Printed compiler-receipt field | Observed value |
| --- | --- |
| `status` | `passed` |
| `sourceRevision` | `36989653f5c8ea36dff5467bdf3e2b6e90d66c11` |
| `runtimeSource.bytes` | `28657` |
| `runtimeSource.sha256` | `f4d75df86a91e2dac0fa4d88fa1c4afca577e3d3e80744a0f6e50b2a10a02e70` |
| `abcSha256` | `f87b8bb2c1515969a794c8149e32387db0560d2378239d1f51ad879493d0bb42` |
| `hapSha256` | `9c89ab1cd681609d02778d80564d6291118bdcb6124e6eb074c38e867295ae6a` |
| `productUnchanged` | `true` |
| `deviceExecution` | `false` |

The ABC and HAP hashes identify the **isolated fixture's** compiled output,
not the collected application HAP/APP. They do not identify a signed package.
The fixture build itself logs `No signingConfig found for product default`
at O `4186`. The product build has its own separate warnings at `3989` and
`3998`. [O]

The exact-head helper makes this a compiler-reachability gate rather than a
copy of a stale product HAP. Its source-enforced boundaries are distinct from
the concise printed DTO observed above: [H]

- Use a new project and compiler-state directories in hosted runner scratch.
  Refuse pre-existing fixture `entry/build` or `.hvigor` output.
- Stage the accepted Core ArkTS fixture configuration and byte-identical
  production `JavaToolchainRuntime.ets`, `JavaToolchainPublication.ets`,
  `JavaBridge.ets`, shared receiver and real product dependency copies.
- Bind the accepted fixture manifest's `CompileContractAbility` source entry
  to the generated Ability. Its typed `compileProductionRuntime` call site
  imports both factories and wraps `createJavaToolchainStartRuntime` with
  `createJavaToolchainPublicationBridge`.
- Invoke the restored SDK compiler. Require a unique HAP `ets/modules.abc`,
  `PANDA` bytecode, matching fresh compiler ABC output, and required runtime,
  publication, JavaBridge and Ability/call-site symbols.
- Check the manifest/entry binding, staged sources/dependencies and live shared
  receiver around compilation. Snapshot protected product source,
  dependencies, builds, packages and intermediates; fail on mutation.

The successful enclosing command and printed `productUnchanged=true` establish
that those guards completed. The expanded `compile-result.json`, individual
source/dependency snapshots and entry-binding DTO were **not fetched**. This
receipt does not pretend they were independently read as artifact payloads.
The Ability method was compiled, **not invoked on OHOS**. Reaching the module
inside this fixture does not wire it into the application entry or prove
product adapter activation, N-API/JLI execution, native process semantics,
identity/grants or runtime cleanup on OHOS.

## 4. Current 35-case hosted suite: independently confirmed

Interop run `47398829039`, job `145271432616`, step `9`, **Exercise the Java
compile runtime with the hosted JDK 17**, succeeded during
`18:33:09Z–18:33:41Z`. Its log at I `480` runs
`node --test test/interop_toolchain_runtime_test.cjs`. I `486–520` names the
35 passing cases. I `521–528`, at `18:33:41.5153191Z–18:33:41.5156334Z`,
reports `tests 35`, `pass 35`, `fail 0`, `cancelled 0`, `skipped 0`,
`todo 0`, duration `31971.587572ms`. [I][J]

The current log covers real hosted JDK17 nested/UTF-8 compilation and usable
class outputs, compilation without main, failed diagnostics, cancellation and
timeout ownership/drain, retained scratch on I/O or publication faults,
artifact-count/byte bounds, bounded/fatal UTF-8, and actual Core host/publication
ordering with grant-copy/revoke/delete and correlation adversaries. The
fixture executes the production ETS through the pinned host transpiler and
byte-identical accepted Core, but adapts OS/native/filesystem/grant ports on
Linux. Real `javac` children are hosted Linux processes, not OHOS native/JLI
execution. Some cases deliberately hold or fault those adapted ports. [I][N]

This is a **fresh result at `7d79d0f…` / synthetic merge `36989653…`**. The
prior 35-case result associated with
`31e83ea7193e46ee1ad05f2d25b3280ee588fc41` and run `47393940263` remains
separate historical evidence; no earlier log/result was reused as this pass.
The separate preceding 22-case legacy host suite at I `340–347` is also not
part of the 35-case count.

## 5. Artifact metadata and acceptance ceilings

Only the two relevant OHOS artifact-envelope metadata rows were read. Both
reported `expired=false`; their API expiry is 14 days after the named times.
Their names bind synthetic checkout/attempt while API `workflow_run.head_sha`
binds the distinct PR head. These digests are **envelope** SHA-256 values,
not fixture/product HAP, APP or ABC hashes. [A]

| Exact artifact name | ID / bytes | Envelope SHA-256 | Expiry UTC |
| --- | --- | --- | --- |
| `packages-ohos-36989653f5c8ea36dff5467bdf3e2b6e90d66c11-1` | `15877221394` / `267461938` | `0760c1bb13ac8234aea521db0e7e8f899af81f1d6c4098929632720cdad5a3a9` | `2026-12-18T18:41:36Z` |
| `package-evidence-ohos-36989653f5c8ea36dff5467bdf3e2b6e90d66c11-1` | `15874054189` / `79430` | `578741d2c0675396d5577ed20dfca032e484e9afecfe7ae55c05f0391667054e` | `2026-12-18T18:41:44Z` |

Accepted here: selected-SDK declaration observation/readback, actual fresh
isolated ArkTS compilation with the printed fixture hashes and unchanged
product boundary, and the current 35-case hosted runtime suite.

Not accepted here: a real ZIP stage/raw-DEFLATE execution, OHOS buffer or
process behavior, caller identity/URI grant behavior, installed-product adapter
activation, product or device runtime, Next UID API29/actual 16 KiB execution,
production signing/signer-set equality, release promotion, all Application
jobs/checks, or main. No UI/default/feature or product pin change is authorized
by this receipt.

## 6. Primary coordinates and frozen handoff

Endpoints are read-only GETs under
`https://api.github.com/repos/azurekiln2333/qflistudio-java/`.
Log line locators count newline-split responses from 1. No raw logs, SDKs or
artifact payloads were saved to the workspace.

- **[O]** `actions/jobs/145272270324/logs` — one read, `4472` response lines.
  ZIP commands/tests `691–746`, printed ZIP report `773`, fixture command
  `4006–4007`, fixture compile/final DTO `4181–4194`.
- **[I]** `actions/jobs/145271432616/logs` — one read, `560` response lines.
  Checkout `128–131`, current runtime command `480`, cases `486–520`, summary
  `521–528`.
- **[J]** `actions/jobs/145272270324`, `actions/jobs/145271432616`, and the
  one scoped jobs inventory `actions/runs/47398829212/jobs?per_page=100`.
- **[R]** `actions/runs/47398829212` and `actions/runs/47398829039`.
- **[M]** `git/commits/36989653f5c8ea36dff5467bdf3e2b6e90d66c11` and
  `git/commits/7d79d0f55e21df41c0092c79cf81cdd6df238ff5`.
- **[A]** `actions/runs/47398829212/artifacts?per_page=100`, filtered to the
  two named OHOS envelopes. No `/zip` or other artifact payload request.
- **[H]** Exact-head `contents/tools/ci_ohos_runtime_compile.py`, blob
  `91d91b0096808ce8f121945a08bba3cd453e7d61`.
- **[T]** Exact-head `contents/tools/ci_ohos_zip_sdk_probe_tests.py`, blob
  `80e55608b1ce8a9c2c757272801dd00a4f1f4ed4`; probe source blob
  `8da681fbda56be50088ff5ad282f51506d7f44b7`.
- **[N]** Exact-head `contents/test/interop_toolchain_runtime_test.cjs`, blob
  `17900b0ff38b94df81bc1ce33fe87fe90cd29849`. Runtime/publication source blobs
  are `03af4a1f10987385eda537c1a881514c433d9e5d` and
  `e7cbd0f136bb597f9d17f1a860e23a38096e8465`.
  Contents metadata queries use
  `?ref=7d79d0f55e21df41c0092c79cf81cdd6df238ff5`; local source reading was
  limited to relevant tracked helpers/tests and the matching workflow step.
  No local validation ran.

Authorship environment confirmed `PI_PROVIDER=newapi`,
`PI_MODEL=gpt-6.1-sol`, latest session thinking setting `max`.
Only `.trellis/tasks/12-03-cross-app-toolchains/research/ohos-runtime-zip-hosted.md`
is this turn's candidate edit. Main exclusively owns Git/workflows. No Git or
task-state writes, local build/test/analyzer/syntax/content validation,
installation, download, artifact payload fetch or WSL operation was performed.
Peer files, `icon/`, watchdog tab `w6P:t2` and `p6` were left untouched.
Receipt frozen for main/P4 review at the exact identities above.
