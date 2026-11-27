# Java EE environment independent review

Review date: 2026-10-26. Reviewer: Java binding review.
Scope: R15 and `javaee-environment-contract-20261026.md`.
This is a source/documentation review, not runtime acceptance.
Only this report is reviewer-owned. Product fixes stay with their assigned Pi.

## Final focused source observation: 2026-10-26T06:04Z

This section supersedes every earlier repair status below. Product lifecycle
control flow is clear for the focused F01/F02 review. Two mechanical issues
remain in the observed source and were sent to root for narrow owner repairs.
This is not a compiler, test, host runtime or OHOS acceptance result.

| File | Observed SHA-256 |
| --- | --- |
| `lib/java_runner.dart` | `c413379dbbe5712dfa40c31a5a2f3dcd776572fc479371a51e8c75e55f3d5b38` |
| `lib/java_web_project.dart` | `84e8838f1f2bc751e22e8786087a116d6f103be7a8ef0d3164a6ff085bbe1942` |
| `lib/java_web_environment_page.dart` | `da515c100dc4ab6eba52473fd64e683b3173d77ada09560d2f20740b73391b7b` |
| `lib/java_web_templates.dart` | `ed7c8a523b24c938a52050f44c417be4c8de17f8169e212674eb75c6c96007fa` |
| `test/java_web_runner_test.dart` | `e349c8608d3b55b8e8dc09d307455e7ea58656ce94a6503fc538556650afac65` |
| `test/java_web_environment_page_test.dart` | `0860fc7c98febc6096450d4df04301aa88c67080fb603db450b879f6a300f33d` |

### Source repairs observed

- F01: The timed-out waiter sets `retired` at runner line 694. Its finally
  releases the gate only when the call is not retired at lines 833-840. The
  predecessor hook releases a retired gate at lines 700-714. The focused test
  now starts B and C before awaiting B's refusal at test lines 839-848. It
  asserts C stays blocked while A remains pending, then observes C's launch
  after A is released. This covers the original three-caller interleaving in
  source. Its actual execution remains UNRUN.
- F02: A replacement now joins `owned.done` even when the old process is already
  terminal at runner lines 726-732. That Future joins both pipe settlements and
  records failed deployment deletion at lines 795-804. Real Web starts return
  raw pipes at lines 1030-1037 and 1052-1057. Each pipe is wrapped once. Its
  typed `StreamSubscription<String>` at line 1085 is cancelled before settlement
  at lines 1095-1097. Output consumers can cancel forwarding without stopping
  the owned drain. Pending deployment paths have an explicit serialized retry
  consumer at lines 113-129, subject to M01 below.
- F03: Page inspect, probe and scaffold apply now use a shared pending-operation
  count. Every operation decrements its own count in finally independently of
  the target revision. Stale results still fail the revision/destination guard.
  Apply writes the captured `plan.projectRoot`, and only refreshes the matching
  on-screen target. Nested apply-to-inspect operations retain separate counts.
- F04: The page fake declares ready pack capabilities explicitly. A separate
  empty-pack test retains the unavailable expectation. Delayed inspect, probe
  and apply cases cover target changes. The page directly imports the one real
  `java_web_project.dart` decoder. No missing import was found in that path.
- The main-source physical guard runs before source collection. Boot rejects
  JSP files from webRoot and all four default classpath static locations.
  Existing resource/webRoot physical guards remain present. The main-source
  link fixture now calls `markTestSkipped` with the exact failure reason when
  link creation is unavailable. It no longer silently passes that branch.

### M01: Static cleanup retry calls an instance helper

At the observed runner hash, static `_retryWebCleanup` at lines 123-125 calls
instance `_removeOutput` at line 1773. A static method cannot access an instance
member without a receiver. This is a definite compile-visible local blocker.
The helper reads only its Directory argument. Root was asked to make that
helper static, or otherwise use one consistent receiver. Reviewer left product
files unchanged. Actual analysis must verify the repaired source.

### M02: Held-cancellation fixture uses a broadcast callback

At test lines 1305-1308, `_FakeServer(holdRawCancel: ...)` installs the held
Future in `StreamController.broadcast(onCancel: ...)`. The broadcast callback
has a void contract and discards that Future. It cannot delay the subscription's
cancel Future. The test at lines 1043-1086 therefore does not establish the
intended held cancellation and can fail its pending-teardown assertion.

Root received the exact local repair: use a single-subscription controller with
an asynchronous onCancel only for the held-cancellation fake. Preserve ordinary
broadcast fixtures. The Web path already subscribes eagerly. Root will review
the exact fixture edit and run the actual gate. No fixture repair is claimed
by this report.

### Correction to the intermediate cancellation inference

An intermediate review treated `unawaited(subscription.cancel())` in the old
generic drain as sufficient evidence of early completion. That inference was
withdrawn after reading the installed Dart sources without executing the SDK.
`_BufferingStreamSubscription._sendDone` waits for its cancellation Future before
delivering onDone. The generic drain's controller onCancel returns the underlying
cancel Future. Therefore that expression alone did not prove a lifecycle defect.
The independent replacement-drain bypass was concrete and is repaired above.
The current Web-owned drain makes the cancellation join explicit.

### Final verification boundary

Only this report was changed by reviewer. Product analysis, type checking,
tests, Java17 execution, HTTP execution and installed OHOS validation remain
UNRUN by reviewer. No SDK, JVM, WSL, device, network, staging, commit or push
operation was performed. The old grant640 was not replayed.

An unavailable directory-link fixture must remain a reported skip. A gate that
requires no skips must reject it rather than count physical containment as
verified. The opt-in real HTTP tests also require their dedicated enabled host
gate. Historical host/device results do not cover these source hashes. The
remaining pinned-pack/JDBC/current-OHOS gates stay with their owners.

## Historical focused source observation: 2026-10-26T05:12Z

This section supersedes all earlier repair-status sections. No product source
was changed. No SDK, JVM, device or network command was run.

| File | Observed SHA-256 |
| --- | --- |
| `lib/java_runner.dart` | `5d42fd9e423e874342a095f0bb4c84155405cb418ba15e8e54b2fb1b3f54c637` |
| `lib/java_web_project.dart` | `84e8838f1f2bc751e22e8786087a116d6f103be7a8ef0d3164a6ff085bbe1942` |
| `lib/java_web_environment_page.dart` | `9ee0757d649c889af36c4671e4f78a5d09cb3b306041d988ad98d7731c760d1e` |
| `lib/java_web_templates.dart` | `3ea1f58f6cd885aa72c0254e9ab8a5f1fcbc3a7a7b9931f8e65db5f47e652fe8` |
| `test/java_web_runner_test.dart` | `491d752dfa695c1659f77bbbfa29582ada2da7a58fdc3d94b43df243ae60585d` |
| `test/java_web_environment_page_test.dart` | `7141c025451113797194245b8c9bbab8344a3a89e85dfbf88bf7df23507b8bf3` |

### Verified source repairs

Both profiles now use the JDK's writable temp directory for bundle materializing
(`java_runner.dart:354`, `:482`, `:772`). Boot passes an explicit root-context
override (`:441`). Boot refuses JSP files in webRoot (`:334`). Both profiles
validate physical resource/webRoot directory targets (`:340`, `:470`, `:800`).
P6 now binds the plan to its destination and writes `plan.projectRoot`
(`java_web_environment_page.dart:495`, `:513`, `:526`). Editing the path discards
reports/plans. Stale inspect/probe results are rejected. These are source facts,
not executed test/runtime results. P4 remains independently owned and unfrozen.

### F01: Three callers can still bypass the pending-start mutex

`lib/java_runner.dart:624-637` publishes each independent gate as the new tail.
Consider A stalled in its process factory. B waits on A and publishes gateB.
C waits on gateB and publishes gateC. When B times out, the map points to C,
so B cannot restore A. B nevertheless completes gateB at line 637. C then enters
its own process factory while A still owns a pending start. The two-caller
refusal does not preserve the predecessor for a third waiter.

Retain predecessor settlement in the published tail even when a queued caller
retires. Add a three-caller delayed-start control. The current owner/queue map
still uses textual projectRoot rather than one physical/case-aware identity.

### F02: Cleanup still does not join both pipes or retain a cleanup retry

`lib/java_runner.dart:689-703` waits for a completer signaled only by stdout.
Stderr is not joined. The five-second timeout explicitly proceeds without that
stdout settlement. The server owner is already removed at lines 694-697.
`_webStdout` calls onClosed during cancellation before its returned subscription
cancel Future settles (`:1006-1009`).

A failed deletion adds a string to pendingWebCleanup, but that set has no retry
consumer. The returned cancel still succeeds (`:727-729`). A second Stop cannot
rerun deletion because exitCode has already settled. This does not satisfy the
existing retryable cleanup contract. Track/join both owned collectors and keep
the cleanup owner until removal succeeds. Test stderr retained after stdout,
stdout cancellation with delayed settlement, and failed deletion followed by
a successful retry. No output listener also leaves this completer untouched,
adding a five-second delay to ordinary cancellation fixtures.

### F03: Editing the project during inspect/probe permanently leaves busy true

Core `lib/widgets/tool_widgets.dart:283-314` builds an editable TextField.
The Java project field supplies no disabling wrapper (`java_web_environment_page.dart:578-583`).
While inspect is pending, an edit increments revision (`:372`). The stale result
returns at `:412`, and finally refuses to clear busy at `:430`. During probe,
the same edit causes return at `:449` without clearing busy or a finally block.
Check, probe and plan controls stay disabled. No newer operation owns that busy
state, so this is a permanent UI lock, not merely a hidden stale response.

Retire the operation's busy ownership when its target is invalidated, or prevent
editing during that operation. Add delayed inspect/probe fixtures that edit A
to B and verify the page can inspect B afterward.

Apply correctly retains A's immutable write destination. However its completion
still updates the current view and calls inspect without a revision guard
(`:527-542`). A late A completion can show success/error in B and start a B
inspection. Guard completion UI by the captured revision/destination as well.

### F04: Focused page fixtures contradict their current empty pack

`test/java_web_environment_page_test.dart:47` always returns
`JavaWebPack.empty()`. Its old jars field is no longer used. Tests at `:82-99`
still expect configured-ready status and a present Boot3.5.16 pack. The current
status getter returns a missing-profile-components message for that empty pack.
These assertions cannot pass against the observed implementation. Give the
positive fake explicit capabilities and retain a separate empty-pack control.
Existing fake operations complete immediately, so they do not cover F03.

### Remaining narrow source boundaries

The new physical guard covers resource/web roots, not mainSourceRoot. Main
collection occurs first at `java_runner.dart:302`. Its selected top directory
can itself be a symlink (`:1072-1093`), so external main sources still enter
compilation. Validate that physical source root before collection.

The JSP refusal covers webRoot only. Boot also serves classpath static trees
(`:785-790`). `src/main/resources/static/index.jsp` is copied but never checked
by the refusal. Keep JSP source out of those static locations too, and add the
negative response/source control. This is an unexecuted source-path inference.

## Earlier follow-up: 2026-10-26T04:45Z

This historical section superseded the initial R01-R07 observation. Product files
remain read-only. No SDK/JVM/device command or product test was executed.

| Source | Reviewed SHA-256 |
| --- | --- |
| `lib/java_runner.dart` | `c40a2e81581e9de9490c7be957fe944ce59d6c50d1776640c8156c68eb033158` |
| `lib/java_web_project.dart` | `84e8838f1f2bc751e22e8786087a116d6f103be7a8ef0d3164a6ff085bbe1942` |
| `lib/javaee_container_launcher.dart` | `6a4b118c31a449028332be00e22d254c45cf6a4439396a2f24ebddacd00525a9` |
| `lib/java_web_templates.dart` | `c143f7ce45564f78161528ac444afd5c9dbca0953ad7ef29b2e22fc53ee4dcf4` |
| `lib/java_web_environment_page.dart` | `298cdd853ff6f9f5643178a4e36f5d1e7c5c933543b51dcc7818fc6b340d2b38` |
| `test/java_web_http_test.dart` | `b7d5d0093e7cf45254d51b2e8dfab518fc99849994b7b23c8a6a87ef4ab0a8fe` |
| `test/java_web_runner_test.dart` | `33a75b20ecdcbdc9409497df68340f67e40c0c07f5472973af9e0862f9c32fb2` |

P4's bundle file is still being finalized. It is not declared frozen or accepted
by this review. No later bytes are covered by the identities above.

### Previous findings: source status

| Finding | Current source observation |
| --- | --- |
| R01 | One real decoder is imported by the environment page and runner. Both runtime dispatches exist. The page gives the editor Run path instead of pretending to own another process. |
| R02 | Writer now rejects lexical traversal/link ancestors and exclusively creates files. Ordinary overwrite/traversal controls are present. Cross-project plan binding remains C05 below. |
| R03 | JSP links/form use the servlet context expression and mapped `/hello`. Health URI construction handles root. Config root precedence remains C06. |
| R04 | UI probe now has a total time/byte budget, disables redirects and labels results only as reachability. Host HTTP assertions independently require the real application nonce. |
| R05 | UI now consumes p4 capability APIs. Runtime namespace inspection uses ZIP entries and refuses combined javax/jakarta Servlet content. Final pack validation belongs to p4's frozen gate. |
| R06 | Pack implementation/assets changed. Final pinned closure and Java17 bytecode/runtime evidence remain outside this source review. |
| R07 | P4 now verifies materialized hashes and separates profiles/database groups. Final cache/retry behavior remains under its owner review. Runtime deployment ownership remains C01. |

Two initial type blockers were sent immediately and are now repaired in the
observed source: the page lacked its decoder import, and the runner assigned
request-only redirect properties to HttpClient. No additional definite type
blocker was identified by this read-only pass. Actual analysis is still UNRUN.

### C01: Deployment cleanup precedes pipe settlement and loses retry ownership

Runner `_ownedServerResult`, lines 632-662, marks the server terminal, removes
it from the owner map and deletes deployRoot in `handle.exitCode.whenComplete`.
Neither stdout nor stderr EOF is joined. `cancel` awaits only native cancel and
that exit Future. `_removeOutput`, lines 1473-1478, swallows deletion failure.
The static server's replacement-cancel callback also holds only raw cancel.

An exited process with pending pipes therefore loses its deployment owner before
output settlement. A failed deployment deletion can still produce successful
Stop, with no cleanup retry owner. Keep separate actual-exit, both-pipe and
deployment-cleanup state. Publish terminal ownership only after all settle.
Retain a retryable owner on cleanup failure. A regression must hold stderr open
after root exit and verify deployment survives, then verify failed deletion can
be retried. Keep the existing final-output regression: stdout no longer closes
prematurely merely because the exit Future completes.

### C02: Start serialization explicitly expires into overlapping launch

Runner lines 583-588 wait for the previous start with
`timeout(..., onTimeout: () {})`, then proceed. A delayed first native start is
still live when the second crosses this gate. Replacing the map entry does not
cancel or terminally settle the first start. Reject/retain the queued launch on
deadline instead of treating elapsed time as a release. Test a retained first
factory Future and prove a second factory is never entered before settlement.
Use one physical Windows-case-aware project identity for this queue and server
map. The current keys use only normalized textual projectRoot.

### C03: Runtime resource roots are only lexically contained

`JavaWebProject.load/fromJson` normalizes absolute paths without resolving or
rejecting root/config aliases. `_copyTree` lists its supplied source Directory.
`followLinks:false` applies to descendants, not a symlink passed as that source
root. A project whose webRoot or `src/main/resources` itself is a link to an
outside directory is copied into deployment. Main-source-root aliases and entry
ownership have the same lexical-only boundary.

Validate physical owned identities before compilation/copy. Reject escaping
links and aliases, or resolve them against one owned canonical root. Add a
fixture with the root resource/web directory linked outside and verify rejection
before copying or launching. This is a runtime boundary, separate from the now
improved scaffold writer.

### C04: Boot webRoot is exposed as static content without a JSP guard

`_runSpringBoot` copies the complete webRoot and adds it to Spring static
locations. It does not reject JSP/JSPX/JSPF. Its dependency pack is the JSON/Web
Boot line. The verified JSP path is the separate Tomcat9 profile. This places a
Boot webRoot's JSP source in the static resource search path rather than proving
JSP compilation. The source exposure is an inference from the configured static
handler, not an executed HTTP result.

Refuse unsupported Boot JSP before launch or exclude it from static serving.
Require an actual negative HTTP control proving JSP source is never returned.
Do not solve this by describing JSP as supported merely because its file exists.

### C05: Scaffold plan can be applied to a different project

The page keeps report A while its project text is editable. `_planScaffold`
combines report A's existingPaths/package with the current path B.
`_applyScaffold` again reads the current text and writes the unbound plan there.
Inspection results have no project revision check, either. Exclusive creation
prevents ordinary overwrites but does not prevent files being created in B
using an A-derived plan.

Bind inspection and the plan to an immutable root identity/revision. Invalidate
both when the project path changes. Check identity again before applying.
Add an A-to-B edit control and a delayed A inspection completing after B is
selected. Neither may enable an A plan for B.

### C06: JSON root context does not override saved Boot properties

Boot command arguments include `--server.servlet.context-path` only when the
config context is not `/`. A resource with `server.servlet.context-path=/old`
therefore wins when JSON config explicitly selects root. UI and probes show `/`
while the application remains under `/old`. Pass the root override explicitly,
and test JSON root against conflicting saved properties.

### Real HTTP acceptance source assessment

The dedicated HTTP test meaningfully exercises the product runner with real
compiler/JVM/HTTP paths. It verifies an instance nonce, Boot JSON and decoded
form fields, classpath resource bytes, legacy Servlet/XML deployment, exact JSP
expression/JSTL output, static bytes, source preservation, occupied-port refusal,
Stop/port release and a fresh deployment serving revised bytes.

Its finally owner awaits cancellation, exit and both output completions before
deleting the project. Unknown startup ownership or a failed Stop/drain retains
that project. Those assertions are useful. No runtime pass is inferred here.
They use authored fixtures rather than the generated scaffolds, so they do not
close scaffold correctness. They also do not cover C01's delayed-EOF/failed
cleanup path, C02's retained start or C03's alias boundary. The tests explicitly
state host-only scope and skip unless the dedicated environment flag is enabled.

## Initial observation retained for traceability

The following initial R01-R07 text is historical. Use the current follow-up above
for repair status. Its earlier identities are not the current implementation.

## Initial result

Implementation is still in progress. Do not publish complete Java EE support.
Boot 3/Jakarta and Tomcat 9/javax require separate dependency/deployment profiles.
qflisql owns the database. No embedded replacement database is proposed.

Current blocking findings are R01-R07 below. They describe observed source,
not an instruction to preserve a temporary implementation. Recheck the final
source identities before acceptance. No SDK, JVM, WSL, build, device, dependency
download, product test, staging, commit or push was performed by this reviewer.

## Source observation

The following identities were observed around 2026-10-26T03:32Z-03:35Z.
Other owners were writing concurrently. This is not a frozen release manifest.

| File | Observed SHA-256 |
| --- | --- |
| `lib/java_web_environment_page.dart` | `8ec245dcab562b733a1db8491f399e8b79877c49727643601014ee1580e2ec9e` |
| `lib/java_web_templates.dart` | `36b7363f80f4627fb6be60d847e3147b6c21d2e493b0633394d091e5e8de20a5` |
| `test/java_web_templates_test.dart` | `97ddc5e272dac17f6df5be66e8951be8d55d34fbb785d23da356580fc4d1abee` |
| `test/java_web_environment_page_test.dart` | `d6690b4bdc8568b535f342e89cfab295d17e38191e2ca5bab449a0234c95f570` |
| `tools/javaee8.lock.json` | `d5d0e6729afdb7b11d8c791d3fd486c79c9f9157ac4b2c0d4845c483cde5a287` |
| `tools/prepare_javaee_packs.py` | `08bfed9f11dc282246e7a55b4e0bb8dba12fb8b350e7d40236b549c387bd298a` |

`lib/java_web_project.dart` and the Tomcat launcher were absent at observation.
The ordinary runner did not yet select the new packs or deploy web resources.
These are integration gates, not evidence that the owners will omit them.

Earlier transient p6 defects were superseded in the next observed source:
the duplicate JSON decoder, `servlet`/`jsp` wire profiles, JDK HttpServer used
as a Servlet substitute, empty Java package, ignored webRoot and missing Boot
loopback property. Their replacement is source progress only. It has not been
compiled or run by this reviewer.

## Findings requiring owner fixes

### R01: Real decoder and runtime are not connected

`FileSystemJavaWebProjectSource.readConfig`, page lines 79-94, reports an
existing config as `decoder-pending`. The page does not import the p3 decoder.
Run and Stop remain disabled at lines 520-527. `serverControlAvailable` is false.
Do not ship placeholder branches as a completed environment.

Import the one `JavaWebProject` decoder when it lands. Route web execution
through the product runner and the assigned launcher. Preserve ordinary Java
execution. Do not use a servlet class as a JVM main entry: JavaEE8 deployment
loads servlet classes through the container and descriptor/annotations.

### R02: Scaffold writes lack containment and exclusive creation

`buildJavaWebScaffold` inserts user webRoot into file/directory paths.
The page validates only port range and a leading context slash before planning.
`writeScaffold`, page lines 162-179, concatenates those paths with projectPath.
It does not reject `..`, absolute/drive/UNC paths or symlink escapes.
An entered webRoot such as `../outside` can write beyond the project.

`exists()` followed by `writeAsString()` is also an overwrite race. A file
created after the check can be truncated. Earlier files can be written before
a later conflict is detected. Existing tests cover the in-memory plan, not
the filesystem writer.

Validate all planned targets against the canonical owned root before writes.
Reject escaping links and ambiguous aliases. Use exclusive file creation.
Preflight the whole plan and retain explicit partial-write failure ownership.
Add real filesystem controls for traversal, links, file/directory conflicts,
case aliases on Windows and a destination appearing after planning.

### R03: Health URL construction is wrong at the root context

The snapshot localAddress ends in `/` for the root context. The page's
`probeHealth` appends `/health`, producing `http://127.0.0.1:8080//health`.
The JavaEE8 JSP also substitutes `/` before `/health` and `/form`.
That emits protocol-relative `//health` and `//form` browser targets, not
same-origin root paths. Its current web.xml maps only `/hello`, so the JSP's
health/form routes are absent even for a non-root context.

Build paths from a normalized context prefix. Use JSP context-path expressions
or matching mapped routes. Test `/` and `/demo` independently. Verify GET health,
GET servlet, root welcome JSP and form POST through the actual deployment.

### R04: Probe is neither fully bounded nor evidence of the owned server

Page lines 147-158 bound connection/header phases separately. They do not
bound `response.drain()`. A server that sends headers and never ends its body
can keep the page busy. Automatic redirects are enabled. The method accepts
an unrestricted address string, so a redirect can leave loopback.

Any 200-399 response sets `httpProven`. A different process already occupying
the configured port can therefore be mistaken for the intended service.
No expected body, run identity or owned-process check is required.

Constrain scheme/host/port to the configured loopback target. Disable redirects
or validate every hop. Bound elapsed time and response bytes across all phases.
Close the client in every path. Bind readiness to the owned run and expected
response. Distinguish a mere local response from validated application readiness.
Reset proof after config changes, Stop, exit, restart and failed probes.

### R05: Pack listing does not describe embedded API contents reliably

`JavaWebPack.fromJarNames` looks for `jakarta.servlet` and `javax.servlet` in
filenames. The existing Tomcat embedded-core JAR contains Servlet API classes
without either string in its filename. `spring-jdbc` is not a JDBC driver.
One Jasper/API/JSTL filename is not a complete JSP runtime. `canServe(javaee8)`
currently needs only the javax flag. These produce misleading missing/support
states and do not validate the selected pack's transitive closure.

Consume p4's verified profile manifest and roles instead of substring guesses.
Keep package inventory, compiler availability, server readiness and JDBC
connectivity as distinct facts. Detect mixed Servlet namespaces even if both
sets are present. Allow Java SE `javax.sql` and `javax.xml`: those names do not
identify a legacy Servlet dependency.

### R06: Dependency lock is not yet a reproducible supported closure

The observed JavaEE8 lock has an empty artifacts list and unresolved versions/
hashes. The preparer independently selects highest matching versions for
Tomcat and ECJ. This does not itself establish a coherent Tomcat patch set,
Java 17 class compatibility or agreement between lock, assets and runtime.
The new script and declarative lock also name different JSTL coordinates.

Resolve exact versions once, then freeze the final closure and hashes before
publishing. Keep Tomcat core/EL/Jasper/annotations on one release. Follow the
selected Jasper POM for ECJ, then check all packaged classes can load on Java17.
Derive the MyBatis core/Spring pair from its selected starter parent POM.
Verify the complete final manifest and representative classes, not only archive
names. Keep runtime downloads absent. Recheck the preparer's total deadline
around reads/retries rather than treating a per-socket timeout as a total budget.

### R07: Extraction integrity/lifecycle remains a runtime gate

The observed existing `SpringBootBundle.materialise` caches one result globally,
independent of targetDirectory. A nonempty existing file is trusted without
matching its manifest hash. Manifest names reject `/` but not `\\`, drive syntax,
dot segments or duplicate identities. No new complete profile-aware extractor
was present at observation.

Require safe manifest basenames and immutable verified bytes. Verify cached
files or use a verified content-addressed cache. Publish only a complete pack.
Retry interrupted extraction without trusting partial/corrupt files. Retain
deployment and bundle ownership while any process or stream still uses them.

## Primary documentation and compatibility conclusions

References were read on 2026-10-26. They establish upstream contracts, not local
asset presence or product/runtime success. URLs are preserved as code for the
next source reviewer.

1. Spring Boot 3.5, Servlet web applications, "JSP Limitations":
   `https://docs.spring.io/spring-boot/3.5/reference/web/servlet.html#web.servlet.embedded-container.jsp-limitations`
   Executable JAR packaging does not support JSP. Embedded Tomcat/Jetty JSP
   support has deployment constraints. Do not infer an exploded-classpath
   prohibition from that executable-JAR limitation. This product uses real
   classes/JAR files, but must still supply a real web document root, Jasper,
   compiler, resources and classloader configuration and prove rendering.

2. Spring Boot 3.5 system requirements:
   `https://docs.spring.io/spring-boot/3.5/system-requirements.html`
   Boot 3.5 requires Java17+ and its embedded Tomcat10.1 line uses Servlet6.
   It does not turn Tomcat9 javax classes into Jakarta classes.

3. MyBatis Spring Boot starter requirements and setup:
   `https://mybatis.org/spring-boot-starter/mybatis-spring-boot-autoconfigure/`
   Starter3.0 supports Boot3.2-3.5 and Java17+. The starter expects a DataSource
   and supplies mapper/session auto-configuration. Driver/JAR availability
   alone does not create a database endpoint, credentials or usable DataSource.

4. Tomcat9-to10 migration guide:
   `https://tomcat.apache.org/migration-10.html`
   Servlet/JSP APIs changed from javax to jakarta and require recompilation/
   migration. Use isolated profiles rather than a mixed classpath. Tomcat
   Servlet/JSP support is not full Java EE or Jakarta EE platform certification.

5. Tomcat9 embedded API:
   `https://tomcat.apache.org/tomcat-9.0-doc/api/org/apache/catalina/startup/Tomcat.html`
   `addWebapp` processes web.xml, fragments and ServletContainerInitializers.
   The low-level `addContext` path does not install equivalent default web
   behavior. The empty context path represents the root context. Request a
   connector explicitly before starting an embedded server.

6. Tomcat9 Jasper requirements:
   `https://tomcat.apache.org/tomcat-9.0-doc/jasper-howto.html`
   Jasper uses its compiler path and needs writable work/scratch space. Test
   actual JSP compilation, not only static HTML carrying a .jsp suffix.

7. Apache Tomcat9 Maven source descriptors:
   `https://raw.githubusercontent.com/apache/tomcat/9.0.x/res/maven/tomcat-embed-jasper.pom`
   `https://raw.githubusercontent.com/apache/tomcat/9.0.x/res/maven/tomcat-embed-core.pom`
   The Jasper closure includes core, EL and ECJ. Core declares the annotations
   API dependency. Freeze the descriptors of the selected release, since this
   branch is mutable. Add the javax JSTL API/implementation when JSTL is claimed.

8. Java17 DriverManager:
   `https://docs.oracle.com/en/java/javase/17/docs/api/java.sql/java/sql/DriverManager.html`
   JDBC driver discovery and `getConnection` are separate steps. Connection
   acceptance requires qflisql's actual published protocol/auth/lifecycle.

## Smallest valid legacy deployment proposal

Use the JavaEE8 profile solely for Tomcat9 Servlet4/JSP2.3/EL3 semantics.
Package one pinned Tomcat core/EL/Jasper/annotations set and its compatible ECJ.
Include javax JSTL only with its complete API/implementation and a real tag test.
Do not add Spring5, an EAR/EJB/JTA platform or an embedded database.

Copy webRoot to a private exploded document root. Place compiled main classes
and classpath resources under WEB-INF/classes. Place application libraries under
WEB-INF/lib. Keep the container libraries with the launcher, outside that app
library directory. Preserve web.xml, static files and JSPs. Keep test/output
trees out of main compilation. Do not alter project sources.

The launcher should create private base/work directories, map `/` to Tomcat's
empty root context, create a connector, bind its address to 127.0.0.1, and call
`addWebapp(context, docBase)`. Start the container and retain its lifecycle owner.
Use actual HTTP proof for readiness. Stop must wait for real exit and both pipe
drains before removing deployment/work directories. A failed cleanup retains a
retry owner. The exact public launcher contract remains the parent/p5 decision.

## Required acceptance cases

All cases below remain UNRUN by this reviewer. Run them through the product
runner under a fresh host grant. Repeat installed-OHOS cases with independently
recorded source/asset/runtime/target identities.

| Area | Required positive case | Discriminating negative/control |
| --- | --- | --- |
| Config | Single p3 decoder round-trip for both profiles, root and `/demo` | Unsupported schema/type/profile, path/namespace escape, duplicate canonical identities |
| Main scope | Compile main multi-file sources and local app JARs | Broken `src/test/java`, target/build/cache classes must not enter main scope |
| Boot controller | GET health returns expected JSON using shipped Jackson | Remove required JSON class and require explicit startup/response failure |
| Form | POST UTF-8, space, literal plus and repeated fields to a mapped route | GET-only/unknown routes must not imitate a successful form submission |
| Resources | Classloader reads properties, XML mapper and a binary fixture | Missing resource fails usefully without modifying the project |
| Static content | Fetch copied static UTF-8 text and binary bytes | WEB-INF content remains private |
| Servlet | Real javax HttpServlet, web.xml route and annotation-scanned route | A javax source must not succeed by silently using the Jakarta pack |
| JSP | Render an expression containing a request value | Raw `<%` source, missing Jasper/ECJ and invalid JSP must fail |
| JSTL | Render a real tag with expected repeated output when claimed | API-only or implementation-only closure must not count as JSTL support |
| Classpath | Load application classes/resources without duplicate container APIs | Wrong Servlet namespace and incompatible class version must fail explicitly |
| Readiness | Exact owned run returns expected health payload, both contexts | Occupied port, unrelated 200, redirect, stalled headers/body, oversized body, early exit |
| Stop/restart | Stop releases port and confirmed process/pipe/deployment owners | Stop during javac/start/probe, first cancel failure, retained pipe, cleanup failure/retry |
| Duplicate Run | Existing owned run is stopped or a second launch is rejected | No second live server after rapid repeated Run |
| Scaffold | Fresh user-confirmed project with exclusive contained writes | No write before confirmation, traversal/link escape, racing destination, partial failure |
| Offline pack | Every final JAR hash/size/class role matches locked manifest | Corrupt cache, missing JAR, partial extraction, mixed profile and runtime download |
| JDBC | Discover exact driver independently of connectivity | Missing SQL contract stays unavailable, never a fake successful database check |

## Verification boundary

Product lint/type checks/tests: NOT RUN. The parent requires a fresh named host
grant for SDK/JVM/Flutter work. Consumed grants were not replayed.
Official documentation and actual source paths were reviewed. This report's
controlled-Chinese check passed with zero findings using
`python scripts/ste-lint-zh.py <report>`. The line whitespace check passed.
No product fixes or public API decisions were made by reviewer.
