# OHOS bounded ZIP parser: hosted receipt

Date: 2026-12-05. **The exact PR candidate passed all 11 ZIP-parser cases
within the 68/68 hosted JavaScript suite. The actual accepted Core writer
generated nine fixtures, and a fresh isolated ArkTS fixture compiled the
production parser.** PR 2 merged into main at `2026-12-05T05:31:07Z`. The
specified main Cloud checks, Java OHOS interop, Application packages and Cloud
evidence runs subsequently completed successfully. [P][R][S][O]

This receipt accepts bounded hosted parsing and isolated compiler reachability.
Device/runtime ports, caller identity, URI grants, product-adapter activation,
production signing, Next execution and release acceptance remain outside it.
The product capability still advertises OHOS `actions=[]`. [C][T][H]

## Immutable source boundaries

| Boundary | Exact identity |
| --- | --- |
| Repository / PR | `azurekiln2333/qflistudio-java`, PR `2` |
| PR source head | `6de8342ff4e92d4ded600076c34f6c8bd107e0e4` |
| Actual PR test checkout | `c02fb73d097d60cc65f82141cd13deb899cd1220` |
| PR base / first test-merge parent | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| PR test-merge tree | `1c2111d700e528b52a6ba04471089bde9cdb5b34` |
| Main merge commit | `caade073d38a9cd347a916ca05982c7e4ad80a6d` |
| Dedicated accepted Core | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| Unchanged product Core pin | `8e031313ffc8d531c5a6b4d131f721f35da04c86` |
| Immutable Next lock source | `ce6de100593c33f48d326b0a9cb18a7cfcd25e4b` |

The commit API records the test merge's parents as the base followed by the
PR head. Cloud source log S `133–136` and OHOS log O `141–144` record that
actual checkout. It is distinct from both the API PR head and the later main
merge. The isolated compiler DTO identifies the test checkout. [M][S][O]

| Pinned Java source | Git blob | Bytes |
| --- | --- | --- |
| `ohos/entry/src/main/ets/interop/JavaToolchainZip.ets` | `074add812666aaf14c141d5dbb8db8061b9b659d` | `13744` |
| `test/interop_toolchain_zip_test.cjs` | `23ddc4fadd0cf5c31b601666c2a3e3b30ff86453` | `35593` |
| `tools/ci_ohos_zip_writer_fixture.py` | `c37e7f0962aed57825e5113276f20000b2ebbf19` | `30810` |
| `tools/ci_ohos_runtime_compile.py` | `04b53d4cbce6fd3cb8a3a1f4f22220333289c9b8` | `23261` |

The hosted test requires parser SHA-256
`33289bc946013862e25208584385d64c80f9d0125eec81a11a72b377ea6e0f70`
before registering the parser cases. It executes that production ETS through
TypeScript `4.9.5` and requires byte-identical accepted Core receiver files.
These are source-enforced conditions of the successful hosted command. [T]

## Actual writer fixtures and dependency provenance

Cloud checks run `47430407628`, job `145381874279`, executed on
GitHub-hosted `ubuntu-24.04`. S `4084`, at
`2026-12-04T21:42:02.7552188Z`, prints:

| Printed writer field | Observed value |
| --- | --- |
| `schema` / `status` | `1` / `generated` |
| `coreRevision` | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| `cases` | `9` |
| `outputBytes` | `409324` |
| `outputSha256` | `9e01527d496d52df5826c828dd3521b6fbf6ce1be75925d4de63ba9525d9195a` |
| `sourceSnapshotsUnchanged` | `true` |

The output is the complete generated JSON fixture manifest, not one ZIP file.
Its nine IDs are `nested`, `unicode`, `bom-name`, `hidden`, `empty`, `binary`,
`max-files`, `max-bytes` and `unicode-path-240`. The helper copies accepted
Core `lib/interop/interop_zip.dart` blob
`1184bc70cf4303146155314b781875ffe793ca8a` and protocol blob
`56001d18e5ba40aba3922d8e6e4bf17ed8fdb68f` into a private runner package.
Its Dart driver invokes the actual `writePayloadZip` once per fixture. [W]

The helper pins Dart `3.11.5` and reads Next `pubspec.lock` blob
`b89785796b2605d337249cde78936d1049636f34` at the immutable revision above.
The source specifies these published package archive identities: [W]

| Package | Version | Published archive SHA-256 |
| --- | --- | --- |
| `archive` | `4.2.0` | `ace891da0862b0e4cabbb064ee3fd87b2728b898949fdb366d83fe98342c9f19` |
| `path` | `1.9.1` | `75cca69d1490965be98c73ceaea117e8a04dd21217b37b292c9ddbec0d955bc5` |

The successful generator requires the actual private resolution to match the
Next lock, including transitive identities. It verifies package-config roots
and the private cache. It independently hashes published archives and compares
their library/pubspec bytes with the executable cache. Before/after snapshots
protect the copied Core, driver, metadata, resolved package sources, inputs and
Dart executable. These reviewed guards completed before `status=generated`.
The detailed provenance and snapshot reports remain artifact-only. They were
not independently read as artifact payloads. [W][S]

## Hosted parser result and exact acceptance scope

S `4068` runs `node --test test/*.cjs`. S `4137–4147` names all 11 successful
ZIP-parser cases. S `4153–4160`, at
`2026-12-04T21:42:23.9787698Z–21:42:23.9789298Z`, reports `tests 68`,
`pass 68`, `fail 0`, `cancelled 0`, `skipped 0`, `todo 0`, and
`duration_ms 21190.968485`. The 11 parser cases are part of that 68-case
suite, not an additional 68-case result. [S]

| Log lines | Passing parser coverage |
| --- | --- |
| `4137` | Eight admitted actual-writer fixtures decode byte-for-byte through bounded Node zlib |
| `4138` | Empty ZIP directory record returns no entries without inflater calls |
| `4139` | The actual hidden-name writer fixture fails Core path authority before inflation |
| `4140` | Every member's metadata is preflighted before the first inflate |
| `4141` | Mutated actual-writer archives reject invalid structure, unsafe paths, aliases and size bounds |
| `4142` | Actual inflate detects CRC mismatch and malformed compressed data |
| `4143` | Port failures, invalid counters and guard overwrite fail distinctly |
| `4144–4145` | Held inflate stays owned through cancel and timeout until port quiescence |
| `4146` | All members survive mutation of the exact caller buffer during held inflate |
| `4147` | Actual Core materializes authenticated `request.files` after ZIP validation |

The parser is a bounded in-memory ZIP32 reader. Source limits are a `1 MiB`
archive, `64` files, `262144` total decoded bytes and `720` UTF-8 name bytes.
It snapshots the complete caller archive. It checks the EOCD, exact central
directory span, UTF-8 names, public Core paths, duplicate/prefix aliases,
matching local/central metadata and contiguous nonoverlapping local spans
before inflation. It admits the actual writer's method-8, UTF-8 regular-file
shape. It rejects extra/comment fields, descriptors, ZIP64 and trailing data.
Each member has exact input/output counters, a one-byte output guard and CRC32.
The inflater promise remains owned through settlement. [Z][T]

The positive port calls real Node `inflateRawSync` with
`maxOutputLength=output.length` and returns the engine's consumed-input count.
Its execution is hosted Linux, not OHOS zlib. Cancel/timeout and invalid-port
cases deliberately hold or fault this adapted boundary. The Core integration
case executes the actual accepted host with in-memory identity, grant and stage
ports. A deliberate runtime-boundary exception ends the admitted path. It
proves Core's authenticated object reaches `materialize`, plus mismatch
rejection before materialization. It does not execute Java or establish OS
identity, filesystem or grant semantics. [T]

## Fresh isolated ArkTS compilation

Application run `47430407557`, OHOS job `145382979169`, step `20`,
**Compile the production Java runtime in a fresh ArkTS fixture**, succeeded
at `2026-12-04T21:49:46Z–21:50:06Z` on GitHub-hosted `ubuntu-24.04`.
O `4190` records `CompileArkTS`; O `4199` records
`BUILD SUCCESSFUL in 14 s 616 ms`; O `4201` records
`34 executed, 0 up-to-date`. O `4203` prints: [J][O]

| Printed compiler field | Observed value |
| --- | --- |
| `status` | `passed` |
| `sourceRevision` | `c02fb73d097d60cc65f82141cd13deb899cd1220` |
| `runtimeSource.bytes` | `28657` |
| `runtimeSource.sha256` | `f4d75df86a91e2dac0fa4d88fa1c4afca577e3d3e80744a0f6e50b2a10a02e70` |
| `abcSha256` | `b12d427fc6795c69d30786cb2d4b5e12c9530b6c26db01fe954cff4ba9bb69d8` |
| `hapSha256` | `601e69e2310aa05822b59654cedbdaaf0f958a116dee861f0d03f1fbb56e40bd` |
| `productUnchanged` / `deviceExecution` | `true` / `false` |

`runtimeSource` describes `JavaToolchainRuntime.ets`, not the ZIP parser.
The exact helper separately stages byte-identical `JavaToolchainZip.ets`.
Its generated Ability imports the parser and contains typed
`decodeProductionArchive` calling `decodeJavaToolchainZip`. The helper requires
those three names in fresh `PANDA` ABC output inside a unique HAP entry,
matched against a fresh compiler output. It rechecks staged source, entry
binding, accepted receiver, dependencies and protected product snapshots.
The successful command establishes completion of these source guards. [H]

The printed HAP/ABC hashes identify the isolated fixture output. O `4195`
records `No signingConfig found for product default`. The expanded
`compile-result.json` remains artifact-only and was not fetched. This evidence
does not identify a signed product or execute the compiled Ability method. [O][H]

## PR and main workflow results

| Revision / event | Workflow | Run ID / attempt | Conclusion |
| --- | --- | --- | --- |
| PR head `6de8342…` / `pull_request` | Cloud checks | `47430407628` / `1` | `completed/success` |
| PR head `6de8342…` / `pull_request` | Java OHOS interop | `47430407571` / `1` | `completed/success` |
| PR head `6de8342…` / `pull_request` | Application packages | `47430407557` / `1` | `completed/success` |
| Main `caade073…` / `push` | Cloud checks | `47484234427` / `1` | `completed/success` |
| Main `caade073…` / `push` | Java OHOS interop | `47484234353` / `1` | `completed/success` |
| Main `caade073…` / `push` | Application packages | `47484234392` / `3` | `completed/success` |
| Main `caade073…` / `workflow_run` | Cloud evidence | `47486649888` / `1` | `completed/success` |

All four main run APIs identify full source revision
`caade073d38a9cd347a916ca05982c7e4ad80a6d`. Application packages reached
final success at `2026-12-05T06:00:17Z`; Cloud evidence reached success at
`06:00:38Z`. Android job `145562085225` failed in attempt 1, and job
`145565840960` failed in attempt 2. Their primary logs record Maven HTTP 429
responses for Kotlin `2.0.21` dependencies at A1 `3428` and A2 `3430`.
Attempt-3 Android job `145567870129` completed successfully at `06:00:17Z`.
The final run's attempt number does not mean every platform reran in attempt 3.
This table records exact workflow outcomes, not a new device or release gate.
[R][A1][A2][AJ]

## Artifact envelopes and retained limits

The following PR artifact metadata was read without fetching payloads. Each
reported `expired=false`; the table preserves its API expiry. Artifact names
bind the synthetic checkout, while `workflow_run.head_sha` binds the distinct
PR head. These digests identify envelopes, not individual ZIP/HAP/APP/ABC files.
[A]

| Exact artifact name | ID / bytes | Envelope SHA-256 | Expiry UTC |
| --- | --- | --- | --- |
| `cloud-source-checks-c02fb73d097d60cc65f82141cd13deb899cd1220-1` | `15890698833` / `57504` | `6cdc06a7e4e085cc850ae30b98fba4ffc7424924c409ae1fb526e64b76725925` | `2026-12-18T21:42:24Z` |
| `packages-ohos-c02fb73d097d60cc65f82141cd13deb899cd1220-1` | `15892584380` / `267461902` | `7cd34785fc97ad08c3ef23ef503d7e329fe97b9654cddce0ee51c57423a9cc14` | `2026-12-18T21:50:07Z` |
| `package-evidence-ohos-c02fb73d097d60cc65f82141cd13deb899cd1220-1` | `15892464374` / `79729` | `4f0e8e1731e82796513b33b1a9c50a2bf76fd9b1e19ce5eeb58587fdf0209e50` | `2026-12-18T21:50:11Z` |

Accepted evidence ends at actual Core-writer fixture generation, the bounded
hosted parser/Core-admission suite, isolated ArkTS compiler reachability and
the named PR/main workflow conclusions. OHOS native raw-DEFLATE semantics,
native/JLI process behavior, identity/grants, installed-product activation,
device cleanup, Next UID API29/actual 16 KiB execution, signer-set equality,
central production signing and release promotion remain unaccepted here.
The product Core pin and OHOS `actions=[]`, `commands={}`, `delivery=none`
remain unchanged. [C][H][T]

## Primary coordinates and frozen handoff

API paths are read-only GETs below
`https://api.github.com/repos/azurekiln2333/qflistudio-java/`. Log locators
count newline-split responses from 1. Raw logs and artifact payloads were not
saved to the workspace.

- **[P]** `pulls/2`: closed/merged, exact head/base/main merge and merge time.
- **[M]** `git/commits/c02fb73d097d60cc65f82141cd13deb899cd1220`: parents/tree.
- **[R]** `actions/runs/{47430407628,47430407571,47430407557,47484234427,47484234353,47484234392,47486649888}`: exact source/event/attempt/outcome.
- **[S]** `actions/jobs/145381874279/logs`: one read, `4248` response lines. Checkout `133–136`, writer `4084`, parser cases `4137–4147`, total `4153–4160`.
- **[O]** `actions/jobs/145382979169/logs`: one read, `4481` response lines. Checkout `141–144`, fixture compile/results `4190–4203`.
- **[J]** `actions/jobs/{145381874279,145382979169}`: runner, intervals and step metadata.
- **[A1]** `actions/jobs/145562085225/logs`: one read, HTTP 429 at `3428`, `3437`, `3443`.
- **[A2]** `actions/jobs/145565840960/logs`: one read, HTTP 429 at `3430`, `3439`, `3445`.
- **[AJ]** `actions/runs/47484234392/attempts/{1,2,3}/jobs?per_page=100`, filtered to `Package / android`.
- **[A]** `actions/runs/{47430407628,47430407557}/artifacts?per_page=100`: envelope metadata only. No artifact `/zip` endpoint.
- **[Z][T][W][H]** Exact-head tracked source paths in the source table, respectively parser, hosted test, writer helper and compiler helper. Read through Git objects at `6de8342ff4e92d4ded600076c34f6c8bd107e0e4`; blob/size metadata came from `git ls-tree -l`.
- **[C]** Exact-head `toolchain/capabilities.json` and `tools/ci_app_package.py`; matching `.github/workflows/cloud-checks.yml` binds the generated fixture to `QFLI_JAVA_ZIP_FIXTURES` and the hosted suite.

Only `.trellis/tasks/12-03-cross-app-toolchains/research/ohos-zip-parser-hosted.md`
is this author's candidate edit. Main owns Git, task/spec/workflow integration
and the push gate. No local validation, build, test, analyzer, syntax/content
check, installation, artifact/SDK download or WSL operation ran. Peer files,
`icon/`, Herdr, watchdog and `p6` were untouched. Receipt frozen for review.
