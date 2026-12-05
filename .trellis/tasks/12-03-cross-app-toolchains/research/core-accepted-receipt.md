# Accepted external Core source and remaining Java gates

Date: 2026-12-04. This receipt supersedes the missing-Core-receipt status in
the earlier source-only integration and producer notes. It does not authorize
a Java dependency pin wave or accept device execution.

## Immutable owner receipt

- Repository: `azurekiln2333/qflistudio-core`.
- Accepted implementation: `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`,
  PR 5 merged at `2026-12-04T02:46:20Z` from head
  `552f57d416fb63e03f598b2da5f467275d46752f`.
- Archived receipt commit: `d45a0415cc66f6a1a6b455c81235efbbeb464103`.
- Receipt path: `.trellis/tasks/archive/2026-12/12-03-cross-app-toolchains/research/accepted-merge-receipt.md`.
- Receipt blob: `5da314cd7c215c78ec9eb5e05e557833b28ea54f`.

The original receipt was committed at
`0fff0893c8faee2d2a6f72d5c703d5d9acdbe74a`, blob
`2adbaa469ba2178c3a903ff133572d4a7ddf1ad5`, under the active task path.
The archive changes its location and adds maintenance history. Use the accepted
implementation merge above for executable source, not either receipt commit.
Main read the archived blob through GitHub's contents API on 2026-12-04.

The completed primary API/log inventory binds main/push attempt 1 Core run
`47254204593` to nine successful jobs and consumer run `47254204633` to two
successful jobs at the accepted merge. Genuine ArkTS job `144777261962`
used tools `26.0.0.821`, embedded SDK `26.0.0.105` / API `26`, and Node
`24.14.1`. Contract job `144777261819` passed 28 generation/synchronization
tests and 152 production receiver tests. Consumer jobs `144777261710` and
`144777262098` succeeded. Main read the committed owner receipt and its Git
blob identity; no artifact was downloaded or locally validated.

## Producer and source provenance

The accepted producer is `tool/interop/canonicalize_capabilities.dart`, blob
`a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd`. It is unchanged from producer
source `03fc46d09481cb5003e9447cc251a56507ab5046` included in the merge.
Its canonical UTF-8 output has no terminal LF. The digest output is exactly
64 lowercase hexadecimal ASCII bytes with no terminal LF. The separate
receiver `CORE-SOURCE.sha256` file does have a terminal LF.

The exported Dart barrel is
`package:qfli_studio_core/interop/interop_toolchain.dart`. The OHOS barrel
`interop/ohos/receiver/v1/index.ets` exports
`createInteropReceiverHost(ports: ReceiverPorts)` and the receiver's types.
These are accepted source/API coordinates, not Java integration evidence.

The owner receipt records 10 receiver source files under
`interop/ohos/receiver/v1`. Canonical `CORE-SOURCE-MANIFEST.json` digest:
`075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de`.
The distinct compiler staging `receiver-sources.json` digest is
`fb1537c447835a96bb7095f599299727ad903556eb969726662a2c0e35405909`.
Both bind the accepted implementation merge. These values come from the
owner receipt and completed hosted inventory; they were not reconstructed here.

## Remaining ownership and gates

| Gate | Current disposition |
| --- | --- |
| External Core source/producer acceptance | Received at the immutable identities above. |
| Java Core dependency wave | Not authorized by this receipt. Preserve `8e031313ffc8d531c5a6b4d131f721f35da04c86`. |
| Java Android canonical adapter | Integrated and hosted-accepted at `dbf3fceca11b9941c8adebd4b20be4a1cfb0b2bc` using a dedicated accepted producer checkout. See [the exact hosted receipt](core-producer-hosted.md). |
| Java shared OHOS receiver | Not integrated. Require exact accepted shared bytes, the real port adapter and platform identity/lifecycle evidence. |
| Next UID runtime | Next owner must supply accepted API 29 and actual 16 KiB x86_64 execution, harness/catalog and direct output receipts. Host/snapshot/package checks do not satisfy this gate. |
| Candidate/gate/promotion | Accepted uploader/verifier pins and same-run/attempt evidence are absent. Java still emits a development candidate. |
| Central Stage C and signing | Release owner retains the integration and production-signing gates. |

Release recorded this external Core acceptance at
`849fae887fca746059b0b2d0cc55ca0e38bd5e7d` in its signing task. That record
is bound by `validation.md` blob
`3b79b05575dfa763b5274dbaf234c0bc188e44e7` and the task's
`externalCoreSourceAcceptance` entry. The central owner confirmed those
identities directly. The record
explicitly leaves Stage C, pin-wave authorization, Next UID, uploader/verifier
and production signing pending. No runtime, grant, identity, signing or
release-promotion acceptance is inferred from the Core source receipt.
