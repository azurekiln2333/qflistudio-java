# JavaEE current-source host gate

This is source preparation for R15. It creates no host/device reservation.
Grants640/676/715 are consumed. Do not replay them. No readiness is captured
while the JavaEE owners are still changing sources or dependency assets.

All author files belong to this new research directory. The tested v2/v3,
existing worker, Windows Job helper, product files and shared core stay unchanged.
`protocol.py` checks the exact read-only helper/observer/inventory hashes before
import. Import, controls and freeze start no child process.

## Selection interface

Copy `selection-template.json` to a new selection file in this directory after
root names the final tests. Required roles are config, bundle, launcher, ui,
template, tools and http. Each role needs at least one explicit existing
`test/*_test.dart` file. The http role must be exactly
`test/java_web_http_test.dart`. Root must review that source's real product-runner
behavior, then set `httpTestsUseProductRunner` to true. The template refuses
freeze until that happens. Additional named files go in `additional` or the
appropriate role. One file can cover several roles. Selection changes require
a fresh freeze/grant, without changing a frozen worker.

Declare every optional formatter target in `formatPaths` before freeze. The
formatter receives only those exact absolute file paths. It never selects
files with a glob, directory scan or git status. Eligible paths are JavaWeb/
JavaEE modules, the Java runner, Spring bundle, tools registration, selected
owned tests and named JavaWeb/JavaEE tool fixtures. Main, debugger, diagnostics
and shared-core paths are rejected. An empty list requests no formatting.
Validation rejects file links, parent reparse links and hard links before any
SDK command. The worker checks those identities again when it builds the exact
formatter arguments. A permitted spelling cannot redirect a write to main.
The report retains every declared pre/post-format file hash. Re-enumeration
allows only those files and their identical resolved-package aliases to change.
Added/deleted inputs or any undeclared change stop the gate before analysis.
Analysis/tests use the exact post-format inventory as their baseline. The final
inventory must match that baseline, with formatter changes reported separately.

The test child receives `QFLI_JAVAEE_HTTP_TESTS=1`. The analysis child does not
receive that override. Reports record only this override, never ambient
environment values. The real HTTP test is root-owned and may use real JVMs.
The normal full app suite can skip that opt-in test. This gate cannot. It
rejects skipped, missing, failed or load-only selected suites and late reporter
errors. Tests use the JSON reporter. Every named file must complete a visible
test. Every started test, including hidden reporter pseudo tests, must complete.
HTTP acceptance relies on the reviewed assertions in that actual file,
not on a displayed address, process creation or an arbitrary local response.

Pure controls are permitted now:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/test_gate.py
```

After stable JavaEE sources/assets, a tested shared-core checkpoint and source
review, root can capture inputs with this source-only command:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/gate.py freeze --selection .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/selection.json --output .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/readiness.json
```

The inventory includes all current Java lib/test/tools files, core lib/tool
files, both package configurations and local configuration presence/bytes.
It resolves all actual packages and binds their libraries, pubspecs and
asset/font trees, including re_editor, Spring and JavaEE8 JARs/manifests/licenses.
The Spring and JavaEE8 locks and JavaEE8 asset manifest must exist. Test fixtures,
optional render font presence/bytes, the explicit selection and this protocol
are bound. Added, removed and modified inputs invalidate the capture. This is
not an SDK, JDK executable or native-binary attestation.

## Bounded execution, only after a new grant

The sole payload is optional exact scoped formatting, analysis of lib/test/tools,
then one serial test invocation for exactly the selected files. No full suite, dependency download,
WSL, native build, device query or installation is selected. Tests can execute
the current product runner's real local Java/HTTP integration.

The fixed total is 180 seconds from ACK start through actual final relay terminal.
The payload has 145 seconds cumulatively, including formatting and its baseline
inventory, with an absolute ACK+157 cutoff. Actual HTTP is estimated at 90 seconds
by its source owner. This leaves 55 seconds for all other payload work. No live
fit claim is made.
Worker cleanup aims to finish by 163. A passing worker starts its final full
inventory only before 164 and returns before 169. At 169 the observer records
failure and waits for its worker's exact terminal and inner cleanup proof.
It never terminates a resumed worker custodian. It aims to finish by 172.
Root has 8 seconds for actual outer
observation, final relay and actual relay observation. ACK and final publisher
each have 4 seconds. The initial inventory before ACK is preparation. The worker
rehashes immediately before any SDK command. Every deadline after ACK uses the
same host monotonic clock. Alternate budgets are rejected.

Each process launch resolves its command, creates its retained Job and opens
its logs before its final admission check. The deadline check immediately
precedes `.start()`. Slow command/Job/log setup cannot admit a late process.
The validation worker must still be before the absolute payload cutoff. ACK
also rechecks its memory point after setup. An expired setup closes its
provably empty, never-created Job without inventing a PID or creation time.
Pure controls advance time during each setup stage and verify that no start
occurs. Those controls do not establish actual Windows scheduling behavior.

Immediately before ACK, the observer reads native memory counters through
`GlobalMemoryStatusEx` and `GetPerformanceInfo`. It records committed bytes,
commit limit, commit headroom, available and total physical bytes, UTC time and
the monotonic sample interval. ACK requires a valid sample no older than two
seconds. This is only a point observation. It guarantees no capacity and sets
no memory safety threshold. Invalid or stale counters refuse ACK. The ACK
message carries the actual recorded counters and sample time as JSON.

A fresh grant is consumed with an exclusive atomic file creation in
`grant-claims/`. The persisted claim binds the exact grant, readiness hash,
source manifest, test/formatter selection, successor and outer PID/creation
identity. Duplicate claims refuse ACK, including concurrent attempts. Failed
or partial claims remain consumed. A claim alone grants no execution authority.
Root must still supply a new grant. No historical grant can be replayed.

A failed/late payload skips the expensive final inventory, records unknown
drift and cannot pass. This preserves cleanup/relay time instead of hashing
again after timeout. A slow filesystem or failed cleanup can still exceed a
target. Keep the failure and actual elapsed time. Fabricated controls do not
prove a live timeout path or guarantee180-second compliance.

Root uses this only after a fresh named grant binds the exact readiness bytes:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/gate.py run --grant NEW_JAVAEE_GRANT --next-owner c-coordinator --granted-total-seconds 180 --readiness .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/readiness.json --readiness-sha256 EXACT_SHA256
```

One observer retains private Jobs for ACK and worker. The worker retains one
private Job for formatting when requested, one for analysis and one for tests. Each root is created suspended,
assigned before resume and identified by a retained handle, PID and creation
FILETIME. Descendants remain in the Job. Cleanup needs actual root terminal,
verified identity, active0 and checked handle closure. A kill request alone
is not proof. A missing inner report from a resumed worker remains HOLD.
Unproven payload cleanup retains the worker and its original handles while
termination/observation is retried. The outer retains the worker's handles
until its matching inner cleanup report and actual terminal are both proven.
HOLD can exceed the window and can remain pending indefinitely. Neither owner
returns or closes a live/unknown Job to manufacture a bounded result. A root
that never existed or failed assignment before any resume uses explicit
no-root/suspended lineage. Only that positively proven case needs no inner
report. It never fabricates a PID or creation time. An assigned root with no
recorded resume result still requires its inner report. A missing flag is not
proof of no execution.
An ACK-only/pre-SDK failure may release only after its actual owned Jobs are
proven terminal. Failed tests can release safely but never become passing tests.

## Root observation and final publication

Keep one `functions.exec` orchestration across short tool polls, outer terminal,
eligibility check, final relay, relay terminal and delivery check. Do not insert
a model turn into the eight-second relay reserve. A pending execution session
must be polled by its original ID. Do not launch another copy after a polling
timeout or stream failure. Retry only a verified terminal failed request.

After the actual run tool exits, root writes a genuine observation JSON:

```json
{
  "toolTerminal": true,
  "exitCode": 0,
  "toolResultId": "ACTUAL_TOOL_RESULT_ID",
  "outerPid": 123,
  "outerCreationFiletime100ns": "ACTUAL_FILETIME",
  "elapsedFromAckSeconds": 120.5
}
```

Those values come from the real completed tool result and recorded identity.
They are not defaults. Call `protocol.release_eligibility(outer, observation)`.
Only `eligible:true` permits a safe final relay. `passed` and elapsed budget
are separate facts. Root then invokes the control-plane-only publisher:

```powershell
python -B .trellis/tasks/10-22-offline-ide-completeness/research/javaee-host-gate/gate.py relay --report ACTUAL_OUTER_JSON --report-sha256 ACTUAL_REPORT_SHA256 --observation ACTUAL_OUTER_OBSERVATION_JSON --output NEW_RELAY_REPORT_JSON
```

The relay checks that its small frozen protocol set still matches the completed
run and that its persisted consumed-grant claim is unchanged. It refuses to
create a new sender after the total window has expired. Root must retain the
proof and coordinate any late control-plane relay separately. It retains the final publisher Job, checks the exact returned channel
event/recipient/sequence and writes `PENDING_ACTUAL_RELAY_TOOL_TERMINAL`. Its
message makes no self-terminal claim and grants no successor. Root must observe
this relay's actual tool terminal, write a second genuine observation with its
PID/creation identity and elapsed ACK time, then call
`protocol.publication_eligibility(relay_report, relay_observation)`.
`delivered:true` needs sender exit0, exact empty Job/closed handles, exact
channel result and actual relay tool exit0. Only then can root confirm delivery
and hand control to the named coordinator. Nothing starts the successor SDK.

Preserve every failed outer, sender log and relay attempt. Relay refuses to
overwrite a report. Before retrying a failed relay, inspect its channel log:
a send might have succeeded even if the final local result failed. Do not
duplicate a delivered message or treat silence as terminal proof.

## Remaining gates

No SDK, JVM, actual HTTP, device or network acquisition is run by preparation.
Host HTTP tests cannot prove installed OHOS, physical ARM64, Java17 selection,
JSP beyond the actual checked route, or qflisql endpoint/authentication.
Source review must check the named HTTP test's exact behavior. Current source
freeze, a new grant, actual payload/timeout evidence and source-bound installed
OHOS acceptance remain open. Never archive the R1-R15 umbrella here.
