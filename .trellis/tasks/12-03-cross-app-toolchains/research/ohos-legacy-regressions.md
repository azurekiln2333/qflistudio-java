# OHOS legacy regression inventory

Date: 2026-12-03. Source cutoff:
`f9eaf74879724430519b9e4aef2bd01b3b175a0b`.

**Source-only receipt: preserve the legacy foreground behavior and keep the
experimental background transport separate.** Test definitions below are not
new test results, genuine ArkTS compilation or device evidence. No run ID or
green conclusion is asserted. Core `009fbc3c23860780f9383a4c994fa95b3334b6b8`
remains source-only; accepted merged Core/producer and platform receipts remain
pending.

The p4 pane had been reset when this note was assigned. This inventory uses
main's completed-review receipt and read-only source inspection. It changes no
implementation and does not repeat the Core integration or official identity map.

## Foreground lifecycle and reply ownership

All foreground source paths below are under
`ohos/entry/src/main/ets/interop/`.

| Behavior at the cutoff | Source and actual test boundary |
| --- | --- |
| Cold start parks the Want, then dispatches after window-stage creation. | `InteropAbility.ets:27-32,49-64`. `test/interop_ability_test.cjs:86-111`, `foreground pending request survives a busy Want and owns its allowance`, asserts no compilation before the window callback and dispatches only the first session afterward. |
| An idle warm singleton routes immediately through `handle`, without waiting for another window-stage callback. | `InteropAbility.ets:35-46`. **Gap:** the foreground lifecycle tests do not directly exercise this idle-warm route. Their warm Want is the busy case. |
| Busy refusal preserves the first pending/running request and its allowance. | `InteropAbility.ets:35-40,94-106,160-167`. The test at `test/interop_ability_test.cjs:86-111` checks the second session's refusal, the first session's eventual dispatch, no premature termination and release of allowance `71` once. It directly covers pending-busy, not every active-running busy timing. |
| Await the reply attempt before allowance release and termination. | `InteropAbility.ets:108-132,154-157` awaits execution/refusal. `InteropReceiver.ets:322-349` awaits `startAbility`. `test/interop_ability_test.cjs:113-130`, `foreground generic error uses sequence one and awaits refusal before release`, holds the mocked refusal pending and checks release/termination only after settlement. This does not prove delivery: production `emit` catches/logs platform send failures. |
| Raw refusal excludes a caller-selected external bundle. | `InteropAbility.ets:170-193`; `test/interop_ability_test.cjs:132-140`. This tests claimed-bundle filtering, not OS caller authentication. |

## Compile, run and probe behavior

Source is `ohos/entry/src/main/ets/interop/InteropReceiver.ets`.

| Behavior to retain | Source and existing coverage |
| --- | --- |
| Collect every `.java` member from the copied project and compile that source list. | `:278-310` appends all Java paths to `project.sources`; `:477-480` passes the list to `jdk.compiler/com.sun.tools.javac.Main`. **Coverage limit:** `test/interop_receiver_test.cjs:11-127` uses one supplied Main source and mocked native starts. It does not prove real multi-source compilation. |
| Compile-only needs no main method and never starts a run child. | `:499-503` returns before main-class derivation at `:511-512`. `test/interop_receiver_test.cjs:240-247`, `compile-only requests return one done event without a run child`, checks one child and one done. Its fixture is `class Main {}` (`:12`), but the compiler result is mocked; this is not a real javac no-main receipt. |
| Failed compilation retains diagnostics and never runs user code. | `:491-497`; `test/interop_receiver_test.cjs:232-238`, `compiler diagnostics are retained and a failed compile never runs main`, checks one child and `compile_failed`. |
| Legacy `analyze` is payload-free discovery/probe-only. It returns done without preparing the JDK or launching Java. | Parser `:194-204` does not require `payloadUri` for analyze. Foreground `InteropAbility.ets:108-111` replies before project preparation. Direct receiver `:452-455` replies before `prepareJdk`. `test/interop_receiver_test.cjs:131-152` covers parser acceptance without the URI. **Gap:** no direct foreground analyze-execution test asserts no project copy/JDK preparation/native child and one done. Background probe execution tests do not close that foreground gap. This is not a semantic-analysis capability. |

## UTF-8, draining, deadlines and reaping

`test/interop_receiver_test.cjs` executes production orchestration against
filesystem/process doubles. Its `startAbility` double requires zero owned
children before a terminal callback (`:108-112`). It does not run the native JDK.

| Existing test | Assertion scope and source |
| --- | --- |
| `final output drains beyond 64 KiB without splitting UTF-8` (`:163-175`) | Retains the trailing Unicode text, no replacement character, one correlated terminal and both mocked children reaped. Source `InteropReceiver.ets:353-398`. |
| `short reads and UTF-8 bytes split between polls keep the exact text` (`:177-185`) | Two-byte reads preserve exact reconstructed output. |
| `incomplete final UTF-8 is flushed once after native exit` (`:187-191`) | Final incomplete bytes produce the expected replacement character only at decoder completion. |
| `compiler timeout kills and reaps before its one terminal callback` (`:193-204`) | One cancel, one reaped child, exit `124`, retained post-stop compiler tail, then scratch cleanup. Source `:408-433,483-489`. |
| `run uses the remaining compile budget and retains post-cancel output` (`:206-217`) | The run does not receive a new timeout budget. Source `:460,483,504-507,522-528` shares one deadline across compilation/run. **Limit:** the legacy deadline starts inside `compileAndRun`; cold pending wait and earlier project copy are not included. |
| `unreaped cancellation fails within its grace period and retains scratch` (`:219-230`) | After the 5-second stop-wait bound, the helper rejects without a terminal callback or scratch removal and retains the mocked live child. Source `:420-427`. |

Output source drains available file bytes and retains string tails. The names
`OUTPUT_TAIL_BYTES` and `MAX_EVENT_TEXT` do not establish revision-1 UTF-8 byte
ceilings: retention/final aggregation use string slicing (`:353-398,540-554`).
Native PID reaping is not proof of descendant-tree termination or successful
resource cleanup. `cleanUp` logs removal failures (`:558-570`).

**No explicit foreground user-cancel route exists at this cutoff.**
`InteropAbility.ets` exposes no matching cancel handler/subscription;
`InteropReceiver.ets:408-433` invokes cancel for timeout. The test name
“unreaped cancellation” refers to this timeout stop path, not a foreground
user-cancel control protocol.

## Separate opt-in background transport

Do not merge background behavior into the legacy foreground route.

- `ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets:15-26,32-50,78-88,91-149,184-194`
  owns its own pending state, early cancel gate and foreground-readiness wait.
  The wait uses an **8,000 ms gate**, rearmed by `onForeground`; this is not a
  promise that all launch handling fits one absolute eight-second deadline.
- `test/interop_ability_test.cjs:192-232` checks the missing
  `onDidForeground` path: no runner, an error, termination and gate disposal.
- `tool/verify_interop_background.cjs:201-313` exercises background lifecycle,
  busy singleton, warm re-entry and refusal before runner construction.
  Its scenarios at `:751-774` cover streaming, compiler failure, cancellation,
  deadline/allowance failure, early-cancel handoff, disposal and probe behavior.
- `tool/verify_interop_background.cjs:627-684`, `probeWithoutNativeWork`, asserts
  no project preparation or native process and one probe done/exit `0`.
  Its JDK-preparation double throws if invoked. This is **background** coverage.

## Authentication ordering gaps

- **Foreground:** `InteropAbility.ets:27-40` stores the cold Want and processes
  busy state before parsing. `InteropReceiver.ets:148-217` validates the claimed
  `callerBundle`, not OS bundle/UID/token. `InteropAbility.ets:170-193` likewise
  filters the claim for raw refusal. Existing tests do not prove authentication
  before pending/busy mutation.
- **Background:** `InteropBackgroundAbility.ets:211-232` checks the system
  `callerBundleName` before constructing a runner, but `:32-50,62-88` has already
  stored the Want, armed its early cancel gate and set the timer. It does not
  establish the complete OS bundle/UID/token binding before those effects.
  The tests at `tool/verify_interop_background.cjs:270-287` prove no runner for
  self-declared/foreign callers, not absence of earlier state/subscription effects.

Authentication-before-state remains work for the reviewed shared receiver
integration. Preserve legitimate legacy decoding/results after that gate;
do not preserve the current trust gap as a compatibility guarantee.

## Hosted and platform receipt boundary

`.github/workflows/interop-check.yml:3-23,29-48` has pull-request coverage and
runs these production-source handlers with Node `24.14.1`, TypeScript `4.9.5`
and system doubles. This note records the definitions, not their execution.

Still pending: direct idle-warm foreground and payload-free foreground-probe
regressions, accepted Core/producer receipt, exact pinned SDK26 provenance,
actual OS caller overwrite/types on cold/warm delivery, real grants, native
JDK execution and confirmed descendant stop. The official identity receipt
`ohos-platform-identity.md` was committed as `44ad704`; it was not modified.

Only this research document was written. No implementation, Git operation,
local validation, build, test, lint, installation, download or WSL session ran.
Main owns commits. Preserve all peer changes and `icon/`.
