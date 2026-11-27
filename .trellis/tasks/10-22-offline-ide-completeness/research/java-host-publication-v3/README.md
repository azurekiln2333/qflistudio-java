# Full-suite observer v3 preparation

This revision supports one explicit suite: `full`. It does not generalize the
JDK17 or contextual-exercise gates. Those require separate Linux process-group,
fixture-count and source-identity review. No script here authorizes execution.

The v2 observer, worker, Windows Job helper and pinned JDK probe are read-only
dependencies. Their exact SHA-256 values are hard-coded in `run_full.py` and
checked before import/use. Existing v2 reports and readiness remain untouched.
The source inventory binds both those files and this observer/tests/protocol.
It resolves every Java package_config entry and hashes each actual package
library, pubspec and asset/font tree. This includes the resolved re_editor
override and the actual Java/core declared assets, not just their URI strings.
It also binds the Spring Boot lock, actual manifest/JAR bytes, test fixtures,
and presence/bytes of the two external render fonts. Re-enumeration detects
added, removed and changed files. Asset/font trees are a superset of today's
declared assets. These identities do not attest SDK executables/native binaries.
The legacy `sourceCount` field counts file and resolution/presence identities.

## Fixed scope and timing

The selected suite is explicit in CLI arguments, readiness, outer report and
worker report. All must equal `full`. The actual unchanged worker selects one
serial current app `flutter test --no-pub --concurrency=1 --reporter=expanded`
command. It does not select analysis, core suites, native handler JS tests,
Python controls, WSL probes, builds or device commands. It does not format code.

Require a fresh named grant covering240 seconds. ACK publisher has4 seconds.
The worker has a210-second cumulative execution deadline. Its existing cleanup
reserve remains within the observer's229-second hard worker wait. The observer aims
to return by232 seconds. Root retains8 seconds for actual terminal observation,
release-gate evaluation and the final channel relay. The229/232/240-second
limits use the outer ACK-start clock. The210-second budget starts inside the
unchanged worker after ACK and the second hash check. The229-second outer hard
wait still bounds it. Caller-provided alternate budgets are rejected.

The observer retains private Jobs and handles for ACK publisher and worker.
It records root PID, creation FILETIME and terminal/active-process proof for
both, then checks CloseHandle results. Worker internal Job evidence remains
required. Missing reports, mismatched worker PID, live descendants or missing
cleanup proof mean HOLD even when a timeout signal was sent.

The observer never publishes final RELEASE and never grants a successor.
Root must observe its actual tool exit and call
`release_eligibility(report, observation, suite='full')` before final handoff.
Use the genuine tool result ID, exact outer PID/creation identity, actual exit
code and actual ACK-to-observation elapsed time. A pending session or failed
observation is not exit evidence. Re-poll the same handle after observation
timeouts. Do not launch another copy of an unobserved live request.

Safe cleanup and passing tests are separate facts. A failed suite can release
after complete terminal proof. Source drift, test failure, nonzero process exit
or a240-second overrun cannot be a passing bounded gate. Preserve the failed
run and request a new grant only after a source-ready repair and re-freeze.

## Preparation only

From Java root, pure controls and freeze do not launch any child process:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v3/test_protocol.py
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v3/run_full.py freeze --suite full --output .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v3/readiness.json
```

Independent review must precede a new READY. Publish exact readiness SHA-256,
source count and canonical manifest SHA-256. A new grant must bind those values.
Current integration715/721 authorizes no full-suite rerun.

Only after the new grant, replace these placeholders and run one invocation:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v3/run_full.py run --suite full --grant NEW_FULL_GRANT --next-owner c-coordinator --granted-total-seconds 240 --readiness .trellis/tasks/10-22-offline-ide-completeness/research/java-host-publication-v3/readiness.json --readiness-sha256 PINNED_READINESS_SHA256
```

Root keeps the same active `functions.exec` orchestration across short polling,
terminal observation and final relay. Require the final channel sender to return
terminal exit0 before claiming delivery. Do not start any successor automatically.

## Remaining proof

The dictionary controls prove release decisions only. They do not prove live
timeout/forced cleanup/publisher controls. Full current app tests, exact-helper
actual Java17, all contextual exercises and new source-bound installed OHOS
acceptance remain independently open until their actual runs succeed.
