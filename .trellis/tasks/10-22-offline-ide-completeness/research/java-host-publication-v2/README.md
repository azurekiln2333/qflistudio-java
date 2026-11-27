# Java integration publication protocol v2

This preparation does not run any SDK, JDK, WSL, build or device process.
The controls use fabricated dictionaries and fake Job implementations. They
prove decision and call-order logic only. No real process is created.
READY612 and grant640 were retired in global641. Never replay either grant.

## Execution boundary

`run_java_host_window.py` retains the existing suite commands, optional formatting
guards, exact retained Windows handles and Linux cleanup rules. It no longer has
a channel publisher. Its terminal evidence is `WORKERS_TERMINAL_PENDING_OUTER`.
It cannot observe its own exit and never claims final release.

`run_integration.py run` is restricted to the integration suite. It rechecks the
externally pinned readiness document and every frozen source before ACK. Drift
retires the attempt without SDK execution. A new grant is still mandatory.

The observer publishes ACK under a private Windows Job, then launches the worker
in the same invocation under another retained Job. ACK allows four seconds. The
worker has an 85-second cumulative execution budget and its existing cleanup
reserve. The observer allows 99 seconds before cleanup and aims to return by
102 seconds. It never sends a final release or grants a successor window.

The root must observe the actual observer command's tool terminal. A yielded
session, polling timeout, missing handle or pending report is not terminal.
The root then supplies that observation to `release_eligibility` and publishes
the final handoff within the remaining eight seconds of the 110-second budget.
The release must name the successor and retain the actual worker/ACK identities.
A test failure can release safely after proven cleanup. Missing proof means HOLD.
An overrun must be reported as an overrun even when all processes later exit.

No script can prove its own final exit while sending a message. The explicit
root observation is required to break that ordering problem. Root must not
describe this source-only preparation as live process-control validation.

## Source-only preparation

From the Java repository root:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v2/test_protocol.py
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v2/run_integration.py freeze --output .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v2/readiness.json
```

Publish the printed readiness SHA-256, source count and manifest SHA-256 in a
new readiness request. Hashes bind the worker, unchanged Windows Job helper,
integration source set, observer, controls and this protocol. Re-freeze after
any source repair. Do not re-freeze or prepare inside an accepted window.

## Future approved command

Replace placeholders only after a fresh named grant binds the new readiness:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v2/run_integration.py run --grant NEW_GRANT --next-owner c-coordinator --readiness .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v2/readiness.json --readiness-sha256 PINNED_READINESS_SHA256
```

The root's `functions.exec` orchestration must remain active across the launch,
short polling and final relay. It must inspect every tool result. Once the
observer tool returns an actual exit code, root reads the printed `outer.json`.
Root passes an observation dictionary containing `toolTerminal: true`, actual
`exitCode`, actual `toolResultId`, matching `outerPid` and
`outerCreationFiletime100ns`, plus actual `elapsedFromAckSeconds`.

The gate rejects missing or invalid elapsed time, a worker PID or successor
that disagrees with the retained Job, and any observer self-terminal, release
or successor claim. Terminal records require nonzero PID/creation/handle
identities, an actual exit code, and integer active-process count zero.
Test success additionally requires actual outer, worker and validation exit
codes zero. Proven cleanup can permit a failed-test handoff with `passed: false`.

Call `release_eligibility(report, observation)`. Only `eligible: true` permits
the final channel message. Include test success separately from cleanup success.
Require the final channel CLI to return terminal exit zero before claiming
delivery. If the final CLI fails or times out, retain that handle, re-poll it,
and report HOLD until its actual terminal state is known. Do not duplicate an
unobserved live publication or launch any successor automatically.

## Gates still unrun

Actual observer/Job timeout and publisher controls, SDK analysis, integration
tests, full serial app suite, exact-helper Java17, contextual exercises,
source-bound HAP installation and OHOS/physical ARM64 acceptance remain unrun
for this revision. Synthetic decision controls cannot close those gates.
