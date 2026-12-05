# OHOS process lifecycle hosted receipt

Date: 2026-12-04. Task: `12-03-cross-app-toolchains`.

**The Linux process probe passed all 16 cases, the selected OHOS SDK package
build succeeded, and all 12 PR checks succeeded at the source below.** Actual
OHOS runtime execution remains a separate acceptance gate.

## Recorded source revision

| Item | Exact value |
| --- | --- |
| Branch head source | `8df9fc22ae78f2b847f8c85e44f82eff5d8504d9` (`feat(ohos): fence Java process descendants`) |
| Actual checked-out commit | `8415388ec9033c035c8cda40083fd46c06657d30` |
| Pull-request base | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| Source and checkout tree | `bbdf75286a1e5e9aaab997535b1b325c6f8cf4fe` |

The completed p3 log/API handoff identifies the actual checkout in the Cloud
and OHOS jobs and confirms equal trees for the source head and synthetic merge.
The base is a separate commit; no equality with the base tree is asserted.
Main independently read all 12 successful PR check conclusions at this head.

## Hosted receipts

| Workflow | Run | Job | Result |
| --- | --- | --- | --- |
| Cloud checks | `47269629080`, attempt `1` | source contracts `144828765699` | success; 16 process cases in `7.980s` |
| Application packages | `47269629119`, attempt `1` | OHOS `144828845030` | success |
| Application packages | `47269629119`, attempt `1` | final macOS `144828845022` | success; `05:20:48Z` to `05:30:41Z` |
| Java OHOS interop | `47269630530`, attempt `1` | host contracts `144828769419` | success |

All times are UTC on 2026-12-04. The OHOS job used API `26`, SDK release
`26.0.0.821`, and target `ohos-arm64`. Hvigor logged `BUILD SUCCESSFUL` at
`04:59:17Z`. This covers the production native source in the selected SDK build.
The complete Application packages run succeeded at `05:30:41Z`; Android, iOS,
OHOS, Linux, Windows, macOS and the Android extension candidate succeeded.
Cloud checks also completed successfully, including Flutter analysis and tests.

## What the hosted runs establish

- The production control header compiled with C++17, warnings as errors,
  pthreads and `QFLI_JDK_PROCESS_TESTING=1`. The N-API-free probe executed real
  fork/exec trees. Every case reported `ok:true` and cleanup `ECHILD`.
- Coverage includes exact numeric handles, stale/exhausted handles, setup and
  launch-gate failures, stdio descriptor collisions, callback entry markers,
  descriptor inventory before exec, cancellation, escaped descendants, and
  two overlapping invocations during parent death.
- The escaped-descendant fixture requires the same original zombie root to
  remain pinned through pending poll and cancel. It permits completion only
  after test-owned detached-child cleanup. A fresh helper also proves that the
  host process stays outside subreaper mode.
- Production `jdk_process.cpp`, `jdk_process_control.h` and the N-API type
  declaration passed source review. The probe and Python wrapper passed an
  independent source review, including the marker-before-inventory correction.

## Preserved limits

| Boundary | Status |
| --- | --- |
| Linux process-tree execution and SDK compile | Covered on hosted runners by the receipts above. |
| Actual OHOS `/proc` visibility and `prctl` behavior | Open; Linux execution and OHOS compilation do not prove them. |
| N-API runtime and in-process JLI execution | Open; the Linux probe uses the production control header with a test callback. |
| OHOS app descendant cleanup and cold/warm delivery | Open; requires an authorized hosted target-runtime route. |
| Full containment or cleanup after arbitrary host death | Not promised by the implementation. |
| Core integration | Not performed by this unit; existing Java Core pin remains unchanged. |

A successful terminal poll requires the private supervisor's adopted-child
drain, root reap, explicit `ECHILD`, parent supervisor reap and control close.
An escaped live descendant keeps the invocation pending. Linux proves this
control behavior for the fixture trees; it supplies no OHOS device result.

## Next checks

1. Use an authorized GitHub-hosted target-runtime route to establish OHOS
   process visibility, N-API/JLI behavior and descendant cleanup.
2. Keep `ohos-platform-identity.md` caller identity gates open until the same
   installed package supplies their runtime receipts.
3. Complete Core integration, Next UID execution and release verification
   separately before claiming cross-app availability.

Evidence was read through GitHub metadata and log stdout. Build artifacts
remain on GitHub. The task remains in progress; this receipt is not a release
promotion or production-signing receipt.
