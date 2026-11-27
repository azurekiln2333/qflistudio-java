# Independent Java EE host-gate review

Review date: 2026-10-26. Reviewer: `/root/javaee_http_acceptance`.
Scope: read-only review of the new gate. Product implementation, shared core,
database integration, SDK execution and source freeze are outside this review.

Current C866 narrow decision: **SOURCE APPROVED** for the newly frozen
deadline-admission repair recorded at the end of this report. READY865 remains
deferred. This review permits preparing a new READY. It authorizes no execution.

Earlier decision: **SOURCE APPROVED** for the repaired identities below.
The initial revision needed repair. Two independently reproduced defects blocked
its use. The author and root received both findings. The author repaired them.

## Reviewed initial identities

| File | SHA-256 |
| --- | --- |
| `javaee-host-gate/protocol.py` | `bd3038f4dbf4ecdd62b3be99b5c592128e4fa2895db5676b622b2b856fff5d3b` |
| `javaee-host-gate/worker.py` | `2038b08f88b37277b2701d5044342b8db2b73e239f30fafb33279c3d0572c30a` |
| `javaee-host-gate/gate.py` | `6a04621c9cbb2be45b604c0bfba2c88db71e2e0a96ecaf97918c085e6751242f` |
| `javaee-host-gate/test_gate.py` | `25479f5f2e2f841aaceb88a4a7c0143a38ed037584efa6d11d7fa263d1eab1ec` |
| `javaee-host-gate/README.md` | `8cfc4a634d8a7273cf67fc20480d87937904dccb29f922248d29937fa71bc602` |

Paths in this table are relative to this report's directory. The pinned
read-only Windows Job, integration and inventory helpers were inspected and
left unchanged.

## Finding 1: live worker custodian can be destroyed

Severity: blocking. In the initial `gate.run`, `wait_owned` returns at ACK+169
even when the worker remains live. The outer `finally` then calls
`protocol.close_jobs`. That function calls `terminate()` on any nonempty worker
Job, then closes its handles. The worker owns the only retained handles for its
payload Jobs. Terminating it before obtaining its inner cleanup report destroys
that custodian. The existing missing-report check correctly returns HOLD, but
does not preserve the owner needed to inspect and retry inner cleanup.

Pure reproduction used the existing `FakeFlowControls` fixtures. The ACK fake
wrote an exact accepted delivery event. A second `FakeJob(44, running=True)`
represented the live worker. No worker report existed. All process creation,
waiting, handle closure and channel commands were patched to fakes.

Observed result:

```json
{"simulationOnly":true,"sdkStarted":false,"osProcessesStarted":false,
 "exitCode":1,"workerTerminated":true,"workerHandlesClosed":true,
 "innerReport":null}
```

Required repair: retain the actual worker and its handles while its inner
cleanup remains unproven. Do not rely on the pinned `close_owned_job` for this
case: that helper closes unconfirmed handles before raising. Add an outer
live-worker control and failed-cleanup retry control. A simulated control
cannot establish actual Windows nested-Job timeout behavior.

## Finding 2: formatter can reach a protected file through an alias

Severity: blocking ownership violation. The initial `validate_selection`
validates the spelling `lib/javaee_alias.dart` and permits its resolved target
anywhere inside the repository. A real temporary symlink from that path to
`lib/main.dart` passed validation. The worker explicitly resolves each formatter
argument, so the resulting formatter target is the protected `lib/main.dart`.
The later inventory transition can detect the change only after the write.

Pure reproduction created the required temporary selected-test files, a
temporary `lib/main.dart`, and that symlink. It called
`validate_selection(value, temporary_repo)` with
`formatPaths = ["lib/javaee_alias.dart"]`.

Observed result: validation accepted the alias and its actual formatter target
resolved to temporary `lib/main.dart`. No formatter or SDK command ran. No
product file was changed.

Required repair: reject physical aliases before SDK execution. Validate the
resolved identity against the exact declared target, including parent aliases
and the host's case rules. Add a discriminating filesystem control.

## Additional reporter hardening observation

A fabricated stream can add an HTTP `testStart` without a matching `testDone`
to otherwise passing events and retain a successful global `done`. The initial
parser accepts that stream. It checks one completed test per file, but does not
check completion of every started test. This is a reproduced parser behavior,
not an observed real Flutter failure or a third runtime blocker. The author
accepted the recommendation to reject unfinished starts and add a control.

## Controls and reviewed positive behavior

Executed:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/test_gate.py
```

Result: **39/39 passed**, 1.292 seconds of reported test time, exit 0. These are
dictionary, temporary-filesystem and fake-Job controls. The independent two
reproductions also completed without starting an OS child through the gate.

The reviewed positive paths bind explicit selected suites and the real HTTP
test filename. The test child sets `QFLI_JAVAEE_HTTP_TESTS=1`. The formatter
transition binds declared files and matching package aliases. Reporter checks
reject missing suites, skips, failed visible tests, load-only execution and
late error events. Release predicates distinguish cleanup eligibility from
validation success. Final publication requires a separate actual relay tool
terminal observation and an exact sender delivery event. None of these checks
starts the successor automatically.

## Empirical limits and pending work

This review did not run Flutter, Dart tooling, JVMs, HTTP services, network
acquisition, a Windows Job, a device command or a publisher. It did not freeze
source or consume a host grant. No source, grant or device readiness follows
from the controls. Grants 640, 676 and 715 remain consumed.

Author repairs and independent source re-review are complete. A fresh source
freeze, new host grant, actual HTTP/form/resource/JSON/JSP/Stop/restart acceptance,
actual timeout cleanup evidence and installed OHOS acceptance remain open.
qflisql endpoint/authentication and physical ARM64 acceptance remain independent.

## Final repaired identities and independent verification

| File | SHA-256 |
| --- | --- |
| `javaee-host-gate/protocol.py` | `470c01aa617521c6fb42f0ed05eeeedb38493ab4434387f2a5ae14dd9eaafafe` |
| `javaee-host-gate/worker.py` | `310324e30c048018d335bb5f067b6075f6f8e3a1af94c09f0a0a29e01fef9b27` |
| `javaee-host-gate/gate.py` | `39ae2bb0bfe37ab37b688413477b3fee3e27c3cd003c91647db7808f9ce900c0` |
| `javaee-host-gate/test_gate.py` | `fa32aaeab4e629119959ebf2e1522b6ff8b0b1d6d0059ad631bc948a58df6f35` |
| `javaee-host-gate/README.md` | `3691c2f417030406a35161e03bf0a18b61bee190477f17010a4d491ab8aec6c5` |

All five hashes were independently read from disk. The reviewer reran the
same pure-control command against the repaired Python checkpoint:
**54/54 passed**, 1.355 seconds of reported test time, exit 0.

The repaired custodian flow retains the same worker Job and process handles
through HOLD until both actual terminal state and matching inner cleanup proof
exist. Failed payload termination retains its owner and permits another cleanup
attempt. Partial handle closure retries the original remaining handle. A
deadline failure cannot authorize killing the resumed custodian or releasing an
unknown Job. Such HOLD can outlast the window and cannot restore budget success.

The no-execution exception requires a genuinely absent root or a suspended root
that failed assignment before any resume. An assigned root with a missing
`resumed` flag still requires its inner report. The controls discriminate these
states. A worker that retires before SDK execution may prove safe cleanup with
its actual PID/creation identity, explicit retired status and empty command/Job
lists. It preserves unknown source identities and cannot pass validation.

Formatter validation now rejects file symlinks, parent reparse aliases and hard
links before SDK execution. The worker checks the same exact source identities
when building formatter arguments. Real temporary filesystem controls cover the
original alias reproduction. Reporter controls now reject every unfinished
started test, including hidden pseudo tests.

Admission records a fresh native memory point without a capacity guarantee.
Exclusive grant-claim creation admits one caller and retains failed/partial
claims. The claim binds readiness, source manifest, selection, successor and
outer process identity. Controls include concurrent claim attempts and stale
memory rejection. The relay retains exact delivery/actual-tool-terminal checks
and starts no new sender after its total window expires. Final README wording
matches these source rules and keeps actual runtime gates open.

This approval covers source and pure controls only. It grants no host or device
window and proves no live Windows timeout, actual HTTP, Java17 or OHOS result.
Root must wait for stable product inputs and the final shared-core checkpoint,
then freeze once and obtain a new grant. The reviewer changed only this report
during the independent gate review. The author changed the gate code.

## Reopened review: actual C DEFER866

The reviewer read raw global channel event 866 through the Trellis channel CLI.
Its author is `c-coordinator`. Its timestamp is
`2026-10-26T06:52:39.875Z`. C deferred READY865/protocol863 before any grant,
ACK or SDK execution. Java holds no reservation.

C identified a concrete admission gap after the previous expiry checks. Job
creation, log opening and command resolution occur before `.start`. Those setup
operations can consume the remaining deadline. The repair must resolve the
command first, finish setup, then check the deadline immediately before every
affected `.start`. Expiry must close an honestly unstarted Job through its
no-root cleanup path. A synchronous call still cannot guarantee hard completion
by a deadline. A late result must not become passing execution.

Before awaiting the author's frozen revision, the reviewer reread the pinned
Windows Job and cleanup helper contracts. Their hashes remain
`9648d98dc7fba26a0cdeaa3427491038e1d4b312fed4ea8a0f699c3692218359` and
`08b718a3adf915b9d766f3f03996dcc52c82fd89c7cd7ce771165e3b1aaddfa9`.
An absent process produces no PID, creation time or exit code. Its empty-Job
claim still requires a successful active-process query. A created suspended
root retains its real process identity. Failed assignment does not imply a
resumed root. Missing resume evidence after assignment remains uncertain.
The generic cleanup helper closes unproven handles on failure and cannot
replace the gate's retained-custody cleanup.

This reopened review waited for root-relayed frozen hashes. It inspected only
the new admission diff and its meaningful pure controls. No unstable author
edits, SDK, product/core edits, grant claims or additional agent are authorized.

### C866 repaired checkpoint and decision

Root relayed the frozen identities after the author stopped writing. The
reviewer verified all five identities before reading the admission changes.

| File | SHA-256 |
| --- | --- |
| `javaee-host-gate/protocol.py` | `470c01aa617521c6fb42f0ed05eeeedb38493ab4434387f2a5ae14dd9eaafafe` |
| `javaee-host-gate/gate.py` | `748261a209c6aa0c3f2917c36437d838bdc8194900e28e807fa31d44b77a3c9c` |
| `javaee-host-gate/worker.py` | `68b75d0c983cb92a260901078cb5757bb0cd768b25d84b2ecb80fad5ca8c76cb` |
| `javaee-host-gate/test_gate.py` | `8565f1facc13981f3b2c2ec17df848c76e3012c15ef5be59164074abecab3e12` |
| `javaee-host-gate/README.md` | `6498e1f6a99c396f971485adcde3dfda61a3bbc8f1be9c531bb152d0ce6590d4` |

The protocol hash is unchanged. The reviewer examined the new admission checks,
their tests and the corresponding README paragraph. Commands are resolved
before Job/log setup completes. The final deadline checks immediately precede
`.start` for the worker payload, ACK, validation worker and final relay. ACK
also checks the memory point again after setup. Expiry returns a failed result
without starting the prepared owner. The unchanged no-root cleanup path closes
the provably empty Job while preserving absent PID and creation-time fields.
It does not request termination of a nonexistent process.

The reviewer independently ran the pure-control command again. Result:
**59/59 passed**, 1.499 seconds of reported test time, exit 0. The five new test
methods cover twelve delayed-setup cases:

| Path | Setup stages that advance the clock | Cases |
| --- | --- | --- |
| Worker payload | Job creation, stdout log, stderr log | 3 |
| Worker command | Selected-file command assembly | 1 |
| ACK | Command resolution, Job creation, log | 3 |
| Validation worker | Job creation, log | 2 |
| Final relay | Command resolution, Job creation, log | 3 |

The controls assert that `.start` was not called. Allocated unstarted Jobs must
close with terminal/active0 evidence. Their records contain no invented PID,
creation time or termination request. The command-only worker expiry allocates
no payload Job. Expired ACK/validation paths start no worker. Expired relay
paths record no delivery or final publication.

Decision: **SOURCE APPROVED for C866's repaired admission gap**. No concrete
C866 blocker remains in these frozen bytes. Root may prepare a new READY after
the product/core inputs stabilize. READY865 cannot be reused. A new grant and
actual SDK/tool-terminal evidence remain required. Synchronous native calls and
real Windows scheduling still have no hard completion guarantee from these
controls. Actual late observations retain their elapsed/budget outcome.

This reopened pass changed only this report. It started no SDK, JVM, Windows
Job, device action or publisher. It claimed no grant and spawned no agent.
