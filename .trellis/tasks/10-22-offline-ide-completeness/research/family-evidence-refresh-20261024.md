# Research: Eleven-product evidence refresh

- Query: Which original R1-R13 requirements have current evidence across all eleven standalone products, and which host, package, OHOS, integration and publication gates remain open?
- Scope: internal; read-only product/core inspection and existing reports, with this research file as the only output.
- Date: 2026-10-24 (Asia/Shanghai). Latest directly inspected coordination event: global `qfli-core-release-sync` seq419, 2026-10-23T23:08:01.170Z.

## Findings

### Evidence rules and source scope

The source request remains the original attachment referenced by this task's `prd.md`. Preserve all eleven products and all R1-R13 requirements. This refresh supersedes stale entries in `cross-product-evidence-20261022.md`; it does not close the umbrella task or replace product-owned acceptance reports.

Evidence labels below are deliberate:

- **Machine report/log**: an existing structured result or execution log inspected during this research. It proves only its captured source/runtime/platform and completed items.
- **Owner report**: a product ledger or coordination statement; retain that attribution where the underlying execution was not independently inspected.
- **Authored source**: current implementation or regression exists, without implying execution, publication or installed-target acceptance.

No Flutter, Dart, JDK, WSL, build, device or git command was run by this researcher. No source, spec, shared index or coordination ledger was changed.

### Product matrix

All paths in this report are relative to `D:/MyNewProjects/` unless stated otherwise.

| Product | Strongest evidence inspected or attributed | Remaining acceptance and source drift |
| --- | --- | --- |
| C/C++ | **Machine reports:** `qfli_c/native/build/native-curriculum-20261022.json` and corresponding `native-curriculum-20261022-relative.json`: native200/200 and portable200/200. Portable report explicitly records `hostOnly:true`. **Owner report global417:** actual native offline-policy positive/negative controls4PASS. | These are host results. Actual packaged OHOS corpus, user-owned headers and mixed source calls remain open. Planned +160 additions remain open. Native policy source controls do not prove ArkTS/HAP/device behavior. |
| Dart | **Machine report:** `qfli_dart/.trellis/tasks/10-22-offline-ide-completeness/research/portable-production-baseline.json`: production portable policy240 checked,0fail, host only. Analyzer wiring uses actual frozen shared types. | +180 drafts remain unpromoted. Latest inspected expansion retry `.dart_tool/host-window-20261023/expansion-b.log` contains VM out-of-memory, so it is not a completed pass. Current runtime/security/lifecycle changes need their own completed gate. Historical signed HAP does not cover newer native-policy changes. |
| Go | **Machine report:** `qfli_go/.trellis/tasks/10-22-go-curriculum-ohos/research/catalog-native-neutral-cwd.json`: exhaustive364/364, `deviceExecution:false`, source identity recorded (`dc2a647d...`). **Authored source/owner review:**160 expansion drafts now exist; installed assets still120. **Owner report global414:** two earlier SDK cancellation checks and scoped analysis passed; native handle85731 failed and was retained. | Earlier claim that no expansion was authored is stale. Drafts are not promoted/tested installed content. Initializer/Helper failures in native debugger work, real FFI integration and target reruns remain open. No new device claim. |
| Java | **Machine reports:** historical `java-ohos-x64-catalog-final.json`280 programs/1120 mirrored assertions and `java-ohos-x64-runtime-acceptance.json` document actual OHOS x86_64 execution. Current host capture `research/java-focused-20261023T223104Z/report.json` records46PASS/2FAIL without source drift; diagnostics28, direct debugger UI10, runtime/native acceptance8 passed. | Both current failures were README pending-state fixtures; fixture correction was authored but unrun at inspection. Runner cancellation retries, Stop/Back ownership and new shared debugger adapter changes require current execution. Historical backend/device evidence does not cover those changes. New exact-helper JDK17, full app/analysis, shared content integration and source-bound HAP/target gates remain open. Parent owns these fixes and checks. |
| JSON | **Machine report:** `qfli_json/.trellis/tasks/10-22-offline-json-ide/research/ohos-harness-final-result.json`: platformOHOS,340 runner passes,340 tutorial/lesson entries,440 answers and16tools, no failures. Associated acceptance evidence binds a160-file snapshot/HAP and ordinary UI screenshots. **Owner report:** later legacy multi-root consumer1/1 plus analysis passed; commit567513f. | Actual OHOS result is meaningful for its captured snapshot. It does not cover later standalone named-workspace changes. Global419 ACCEPTED a new bounded real-profile save/reopen gate; no terminal result was inspected. No remote publication proof found. |
| Lua/Script | **Machine evidence:** prior1282 host locations all matched terminal-line/status checks;482 exact output matches and800 original outputs omit a final LF. **Authored source:**+240 Lua entries. Latest bounded source/focused `qfli_lua/build/offline-ide-audit/final-verification/20261023T224253822Z-6c3990bff49f4b629912a2c35ff96ba6/run.json` has both phases exit0, `treeEmpty:true`; `focused/focused.stdout.log` ends125 tests passed. | Latest successful focused gate is not a complete1282 rerun, package build or device run. Preserve output-normalization scope rather than calling all1282 byte-exact. Current native/HAP/OHOS gates remain open. Global413 corrected its crossed queue handoff and released to C. |
| Note | **Owner ledger:** current host export inventory244 =2 built-ins+220examples+22lessons;16 renderer-audit tests await fresh execution. Earlier actual shared consumer cases4PASS. **Owner report global418:** collector24 Python regressionsPASS; Android source-binding/stale-class corrections ready. Native offline commit82092c1 actual-handler3groups passed. | Historical consumer4 does not prove real standalone named Home save/reopen. New noteProfile regression is authored/unrun. Current renderer/export gate, Android compile, audit HAP and actual OHOS remain open. No remote; production signing files reported missing. |
| Python | **Machine report:** `qfli_python/.trellis/tasks/10-22-python-content-ohos/research/python-content-originals-host.json`:1158PASS/0FAIL, zero asset mismatches, `deviceGatePassed:false`; original120mains+186answers represented. Actual `qfli_python/build/python-current-focused-tests.log` ends28passed (protocol11, realFFI4, content13). Native28/28 is separate evidence. | Scoped analysis exit1/10info was retained; later fixes were authored. `10-22-python-offline-debugger/research/product-adapter.md` records further product-adapter changes after the28pass run: failed Stop/dispose retry/arena behavior and4 regressions remain unrun. +180 is not authored. Saved historical module HAP cannot establish the changed FFI; fresh source-bound packaging and device execution required. |
| Rust | **Machine report:** `qfli_rust/build/offline-ide-audit/host-after-repairs.json`:166topics/332 programs/23Cargo,332 passed, desktop only. Native ordinary14 and analysis14 passed. **Owner trace review:** initial line9 stop is valid, followed by10/11; earlier failure was an incorrect harness assumption. | Full debugging is still unaccepted; retained trace exit134 is not a pass. FS cwd/temp identity repairs need rebuild/rerun. Compiler include/environment confinement gaps remain explicit.41 adapter tests authored; newest8 unrun. Crucially, current production `main.dart` does not register the Rust debugger provider. +180 not authored. |
| SQL | **Owner ledger:**126topics/246answers/372scripts (SQLite120/360 plus MySQL6/12).180drafts/540scripts host passed but remain unpromoted. Earlier isolated272PASS/2OracleSKIP. Native offline fix6999b0d was published to5 mirrors per owner evidence. | New workspace consumer2cases yielded0PASS/2FAIL; final fixture change unrun. Historical HAP predates native policy. Actual OHOS372 remains open. Host draft success is not installed content expansion. |
| Web | **Machine report:** `qfli_web/.trellis/tasks/10-22-standalone-offline-ide/research/ohos-481-final.json`:481results,474PASS/7FAIL. Host481passed under captured versions. Latest focused32PASS/4FAIL retained. Native offline actual-handler source harness13groups/93URLvectors/116dispatches passed. **Machine publication checkpoint:** `web-push-checkpoint.json` records5 verified mirrors at `e0f81a56230ec27890b67eb9ac0c1df71a805c71`, branch `feat/offline-web-ide`. | Seven OHOS repairs need a fresh actual browser/native/device run; focused failures remain open. Source handler harness is not ArkTS/HAP/device acceptance. Publication evidence now exists, superseding earlier no-push summaries, but excludes later changes. |

### Shared integration and source patterns

All eleven current `lib/main.dart` files register `isOffline:true`, a `codeAnalyzer` and `toolsTabBuilder`. Representative exact locations:

| Product | Analyzer | Direct tools | Offline | Shared debugger registration |
| --- | --- | --- | --- | --- |
| C | `qfli_c/lib/main.dart:34` | `:39` | `:42` | absent |
| Dart | `qfli_dart/lib/main.dart:35` | `:34` | `:37` | absent |
| Go | `qfli_go/lib/main.dart:39` | `:42` | `:37` | `:40` |
| Java | `qfli_java/lib/main.dart:35` | `:38` | `:41` | `:36` |
| JSON | `qfli_json/lib/main.dart:37` | `:38` | `:30` | absent |
| Lua | `qfli_lua/lib/main.dart:46` | `:50` | `:39` | `:47` |
| Note | `qfli_note/lib/main.dart:38` | `:43` | `:33` | absent |
| Python | `qfli_python/lib/main.dart:29` | `:31` | `:33` | `:30` |
| Rust | `qfli_rust/lib/main.dart:37` | `:45` | `:35` | absent despite authored adapter |
| SQL | `qfli_sql/lib/main.dart:42` | `:41` | `:30` | absent |
| Web | `qfli_web/lib/main.dart:38` | `:40` | `:31` | absent |

Registration is wiring evidence only. It does not prove useful tool transformations, precise diagnostics, actual offline route handling or complete debug lifecycle. Missing debugger registration is only actionable where a supported product backend/adapter is actually intended; it is not a blanket requirement for every language.

**Standalone saved-workspace capability now exists as authored current core source.** The older statement that standalone products cannot expose this capability is stale:

- `qfli_studio_core/lib/services/studio_profile.dart:115` defaults `supportsSavedWorkspaces` totrue; field at`:199`.
- `qfli_studio_core/lib/workspace/saved_workspace.dart:24` exposes a capability helper separately from main-product identity.
- `qfli_studio_core/lib/pages/home_page.dart:333` uses it for the named workspace scope.
- `qfli_studio_core/lib/editor/file_explorer.dart:333` and`:1301` gate saved-workspace behavior/actions.

C explicitly delegated this narrow four-file work to JSON at global407. Source existence is not tested or published acceptance. JSON419's real-profile test had started when inspected; retain its result as pending.

The frozen analyzer API remains the real core contract in `lib/services/code_analysis.dart` and `StudioProfile.codeAnalyzer`. Exact unsaved text, UTF-16 half-open offsets, physical root ownership, honest unavailable reasons and stale-result rejection remain required. A registered provider does not prove every item in R6.

### Common-core current gate and ownership

C remains the sole common-core integrator; child ownership does not authorize Java or this researcher to edit shared files/index. Published baseline e025805 is **owner-reported**, not independently checked through git here. Main global395/396 reported selector/dialog improvements with focused3, related40 and scoped4analysis passing; composed final candidate/publication remains separate.

The latest directly inspected C candidate gate is **not green**:

- Global415 accepted a bounded gate; global416 explicitly TERMINAL/RELEASED it to JSON.
- `qfli_studio_core/build/core-c-v4-window-report.json` and global416 report tests exit124, analysis exit0, elapsed94.432s.
- Actual `build/core-c-v4-tests.log` ends at+259/-1 while loading another suite. It does not contain a completed full-suite success.
- Global417 identifies actual tested checkpoint `976845f6668f` (supersedes earlier announced tree0667c4ec...),259PASS/1 fixture FAIL before89s test budget. The fixture chose `.py` without configured document extensions; test repair remains separate. Owner says all four prior C325 failures and queued orphan cases now passed; scoped34-file analysis and native4 positive/negative controls passed.
- Tail suites and final selector/dialog coverage were not reached. Do not turn analysis success or repaired earlier failures into a full gate pass.

### R1-R13 acceptance map

| Requirement | Current interpretation and open gate |
| --- | --- |
| R1 Trellis/ownership | Active task and scoped ledgers exist. Preserve C common-core integration and per-product ownership; do not stage sibling changes. |
| R2 all original code on current OHOS | Current actual evidence exists for captured Java and JSON snapshots. Web actual481 includes7fails. Other products retain host/source/package evidence and open current OHOS gates. |
| R3 >100 additions after baseline | Java+180 exists with historical host/device evidence. Lua+240 authored; Dart+180 and Go+160 drafts; SQL+180 drafts host-tested/unpromoted. C/Python/Rust expansion remains open. Do not waive original-OHOS-first sequencing. |
| R4 chips/circles | C-owned implementation/earlier commits reported; final composed candidate gate incomplete. Actual page behavior remains required, beyond catalog counts. |
| R5 useful direct tools | All eleven profile builders are wired. Each product still needs meaningful tool/runtime evidence at its actual scope. |
| R6 diagnostics | All eleven providers wired; frozen real core API exists. Exact dirty ranges, unavailable honesty and current integrated/editor/OHOS evidence remain product-specific. |
| R7 tree/multiple projects | Earlier legacy multi-root tests do not cover standalone named Home workspaces. New shared capability exists; JSON419 and Note source tests need terminal/current results. |
| R8 debug/panels/terminal | Shared contract/UI and several providers exist; current composed core gate incomplete. Java/Python/Go/Rust new adapter, cancellation and target gates remain open as above. No fake backend inference. |
| R9 highlighting | Shared owner has implementations/reports, but current final candidate and representative product/editor coverage must be retained. |
| R10 C headers/mixed source | Host baseline is useful; actual current packaged OHOS user-header/cross-source acceptance remains open. |
| R11 Python modules/packages | Existing host/native/module evidence does not replace current installed sandbox/module/package and changed-FFI gate. |
| R12 offline | Every profile declares offline. Native source handler tests exist in several products; current packaged routes/device evidence and recorded Rust compiler confinement gaps remain independent. |
| R13 thorough checks/publication | Preserve failed/time-limited gates. Verified historical pushes exist for selected products; newer dirty source requires current checks, narrow commits and actual mirror verification. Java or host-only success cannot close family scope. |

### Device and host coordination

Latest inspected device owner statement was SQL global331: target`[Empty]`, no mutation. SQL122 reservation, then Python124/Rust128 were recorded; no newer usable target proof was found in this research. Historical Java OHOS x86_64 results remain valid at their captured scope. Pura90's removed6.1.1 image remains blocked; do not restart/reset emulator or daemon. Physical ARM64 all-product acceptance remains open.

Latest directly inspected heavy-host chain: Lua413 terminal/release -> C415 accept -> C416 terminal/release -> JSON419 accept -> Note -> ready Web. Java409 requested a later retry. A separate user handoff mentions Python329 releasing Java266 at04:04:12Z; this researcher holds no execution reservation and explicitly deferred the offered window to the parent/next ready owner. Queue snapshots become stale; require the actual named current terminal handoff and explicit acceptance before launching. This report never grants a host or device window.

### Files found and used

- `qfli_java/.trellis/tasks/10-22-offline-ide-completeness/prd.md` — complete source requirements R1-R13 and eleven-product acceptance boundary.
- Same task `research/cross-product-evidence-20261022.md`, `continuation-20261023.md`, `continuation-20261024.md` — earlier survey, current Java executed/source-only distinction, parent-owned remaining gates.
- `qfli_c/.trellis/tasks/10-22-offline-standalone-ide/research/acceptance.md` — C baseline, native policy and target gaps.
- `qfli_dart/.trellis/tasks/10-22-offline-ide-completeness/research/portable-production-baseline.json` — machine host portable production-policy result.
- `qfli_go/.trellis/tasks/10-22-standalone-ide-completeness/research/acceptance.md` and `10-22-go-curriculum-ohos/research/go-product-integration-source-review-20261023.md` — current Go adapters/content/security gaps.
- `qfli_json/.trellis/tasks/10-22-offline-json-ide/research/ohos-harness-final-result.json` — actual captured target catalog/tool outcomes.
- `qfli_lua/.trellis/tasks/10-22-offline-ide-completeness/research/requirements-evidence.md` — Lua/Script inventory and scope; bounded run/log path listed above is latest executed focused evidence.
- `qfli_note/.trellis/tasks/10-22-offline-note-completeness/research/acceptance-ledger.md` and `note-audit-continuation-20261023.md` — renderer/export/Android/signing gates.
- `qfli_python/.trellis/tasks/10-22-offline-language-apps/research/unified-requirements-ledger.md`, `10-22-python-offline-debugger/research/product-adapter.md` — Python family scope and post-test product changes.
- `qfli_rust/.trellis/tasks/10-22-offline-ide-completeness/research/acceptance.md`, `progress-2026-10-23.md` — Rust executed host result, harness correction and unclosed confinement/debug gates.
- `qfli_sql/.trellis/tasks/10-22-offline-ide-completeness/research/requirements-evidence.md` — SQL installed/draft inventory, workspace failures and current target gap.
- `qfli_web/.trellis/tasks/10-22-standalone-offline-ide/research/acceptance-ledger.md`, `ohos-481-final.json`, `web-push-checkpoint.json` — Web retained target failures and verified publication checkpoint.
- `qfli_studio_core/build/core-c-v4-tests.log`, `core-c-v4-analyze.log`, `core-c-v4-window-report.json` — incomplete candidate gate and successful scoped analysis.
- `D:/MyNewProjects/qfli-core-release-sync.md` — historical ownership/API/device ledger; global channel events405-419 provide later observed coordination.

### Related specs and external references

- Java `.trellis/workflow.md` and `.trellis/spec/frontend/index.md` — workflow and registered frontend conventions.
- Java `.trellis/spec/backend/java-catalog-audit.md` — independent280/1120 inventory, realJava17, exact source/output preservation, scoped generation, target/runtime/package distinctions.
- Java `.trellis/spec/backend/java-editor-debugger.md` — real shared provider, dirty snapshot containment, capabilities, terminal cleanup/retry ownership and independent source-bound target gate.
- Core `.trellis/spec/frontend/offline-debugger.md` — optional provider/capability model, honest missing data and actual stop/cleanup.
- Core `.trellis/tasks/10-22-offline-editor-analysis/design.md` — normative frozen analyzer contract referenced by current ownership ledger.
- No new external documentation was fetched. Captured version evidence includes embedded/hostJava17, historical HarmonyOS7/API26/x86_64 and per-product runtime identities; use each original machine report for exact versions/hashes. No current runtime version is inferred from a filename or an old package.

## Caveats / Not Found

- Reports and source can change concurrently. Findings are a dated observation through global419, not a final release audit.
- Some counts/commits are explicitly owner-reported. No git status, commit reachability, mirror state or latest package identity was independently checked by this researcher.
- No fresh device availability/signing/runtime probe was run. Historical live-target/signing notes do not prove a current usable window.
- JSON419 host result, subsequent Note/Web gates, current parent Java retries and final C publication were not yet available at this observation point.
- Do not mark any unresolved original requirement complete, shrink to Java-only scope, or substitute host/source/package proof for actual current OHOS acceptance.

## Addendum: current evidence through global450

- Query: What changed after the initial global419 observation, and what concrete original-goal work remains unhandled across all eleven products?
- Scope: internal, read-only owner messages and existing result/log files; no SDK/JDK/build/device/process action or new host/device grant.
- Date: 2026-10-24. Latest directly inspected event: global450, 2026-10-24T01:41:15.570Z (October24,09:41:15 Asia/Shanghai).

This addendum supersedes conflicting current-status statements in the initial global419 snapshot above. Earlier failures remain retained evidence. All11 products and the original Java PRD R1-R13 remain in scope; the umbrella is still active.

### New executed evidence and exact boundaries

1. **JSON's actual-profile named Home test now passes.** Initial JSON420 attempt exited1 before saving: the toolbar Tooltip hit-test finder found0. It was retained and the fixture was repaired. The later report `qfli_json/.trellis/tasks/10-22-offline-json-ide/research/named-20261023T233005Z/result.json` records format/test/analyze exit0, terminal:true, exit0, elapsed13.481s, all phase trees empty. Actual `test.log` ends1/1PASS for real JSON Home save/reopen after app reconstruction; global435 explicitly released to C. This is actual-profile worktree proof, not a full JSON suite, native/HAP/device pass or proof that the dependencies are published.

2. **C's repaired frozen-v4 tail gate passes71 tests, and its exact composed checkpoint is now published.** `qfli_studio_core/build/core-c-v4-tail-tests.log` ends `00:42 +71: All tests passed!`; `core-c-v4-tail-analyze.log` says No issues found. Global437 bound six suites to checkpoint `f6913564b966`; global438 reports both phases exit0, elapsed52.282s and explicit terminal/release. Owner global444/446 then reports committed/published `36697b04836a9dc6178f96071eca010f1685218c`, exact tree `f6913564b96692619c4c56e45d16b39ddb4d59b8`, with four remote refs verified. The owner binds earlier259PASS and34-file analysis to unchanged product source (only spec8lines and fixture6lines changed). Retain both captured runs and that identity explanation; no single full-suite completion footer is invented. The first page/host/debug/terminal checkpoint is no longer an unpublished blocker. Same-ID metadata and standalone Home/capability publication remain a separate next batch.

3. **Shared publication advanced independently.** Owner global427 reports four remote exact refs verified at `43d145d1ae649cfa2c8db576cf7a42729cfdcde8`, comprising API offline boundary04a4b9a, conditional importer rollbackcd42224 and owner `.h` grammar/symbols43d145d. These are narrow published changes, not the full editor/Home/assets/tools candidate. Global436 separately says C native offline policy-onlye8dbd6b is committed; ArkTS/HAP/device remains open. `qfli_c/.trellis/tasks/10-22-offline-standalone-ide/research/c-offline-platform-verification-20261024.json` and its policy note retain actual host positive/negative controls and `deviceGatePassed:false`. No git or remote query was run by this researcher.

4. **Named-workspace source capability exists, and its narrow publication dependency is now prepared.** Global421 explains that C's frozen first checkpoint deliberately excludes main Home/catalog/points/tools WIP. Global449 supplies an artifacts-only six-hunk Home candidate plus exact `lib/workspace/saved_workspaces_tab.dart` against published36697b0. Manifest `qflistudio/.trellis/tasks/10-23-studio-release-ux-workspaces/.artifacts/home-named-workspace-dependency-20261024/manifest.json` was read; it explicitly records `runtime_candidate_pass:false`. It subsumes JSON's Home hunk: compose only JSON's other three authorized capability paths (profile/helper/explorer) alongside this Home mapping, preserving independent cloud policy. JSON435 proves the broader captured dirty worktree, not this smaller isolated composition. C446 owns next integration/validation/publication; no whole Home WIP staging is implied.

5. **Note audit16 and the complete244 host export passed, but the later full suite failed.** Global425/428 and `qfli_note/build/note-audit/host-20261023T231423Z-afb72e6b/process-handle-report.json` record audit16PASS, complete244 baseline-first host export, elapsed10.781203s, no drift/errors and explicit terminal/release. Subsequent `build/note-audit/final-20261023T233911Z-824d7ea1/process-handle-report.json` records offline resolution/owned formattingPASS, full-tests exit1/FAIL_OR_INCONCLUSIVE and analyze/content/AndroidUNRUN. The actual `full-tests.stdout.log:335` completes **284PASS/1FAIL**; this was not merely an uncompleted timeout. Its sole failure is the real Note named-workspace test at `test/note_named_workspace_test.dart:86:20`: tap found0 hit-testable widgets (`full-tests.stdout.log:305`). Owner447 confirms the fixture tapped before drawer animation reached hit-testable state; zero-pump/300ms/scoped-button wait repair is authored/unrun. This is not proof of a missing shared capability or an independently established product defect. Owner447 also found package_config/local.properties build-binding gaps and assigned source-only repairs before fresh HAP. Global441 released to Web with all owned jobs terminal/empty. No new OHOS acceptance.

6. **Web's latest attempt did not start tests or analysis.** Global430 accepted Note425; global431/432 released to JSON after the worker failed to find PowerShell `Get-FileHash`. Actual `qfli_web/.trellis/tasks/10-22-standalone-offline-ide/research/web-runtime-repair6-result.json` has formatExit0, testExit:null, analyzeExit:null, sourceSnapshotsIdentical:null. The owner repaired the wrapper source to use .NET SHA256 and requested a later retry. This is a runner failure; it neither replaces the retained32PASS/4FAIL focused product result nor refreshes the seven actual-OHOS failures.

7. **Go now has eight active real-profile workspace cases authored, none executed.** Global433 and `qfli_go/.trellis/tasks/10-22-go-curriculum-ohos/research/go-saved-workspace-source-handoff-20261024.md` bind thirteen inspected files and acknowledge the dirty shared capability. Tests cover actual Go Home/save/manage/disk-card-editor reconstruction/legacy/missing members without profile identity bypass; all remain source-only. The shared saved-workspace spec still describes main-only entry and needs owner reconciliation. Go explicitly declined an immediate host window while native opaque-owner/method and callback provenance source review remains open.

8. **Lua's post125 initialization-cleanup repair and actual-profile workspace regression are authored, still unrun.** The appended October24 review in `qfli_lua/.trellis/tasks/10-22-offline-ide-completeness/research/static-quality-gate.md` records two new regressions and product repair preserving original initialization errors while returning an incompletely cleaned stopping session to the real editor controller. The controller dependency is now included in published C36697b0; current standalone capability/Home remains separately unpublished. Global448 adds real luaProfile Home/two-owner/dirty-buffer/cursor/retained-switch/save/reconstruction/expansion regression source. The125PASS/analysis0 checkpoint predates these changes; full1282 remains open. Lua443 requested a later<=5min bounded host gate, followed by separately scheduled build/device checks.

9. **Java's current runnable catalog is now byte-bound to its retained actual OHOS result.** `qfli_java/.trellis/tasks/10-22-offline-ide-completeness/research/java-current-catalog-binding-20261024.json` records280 logical programs/1120 occurrences with exact UTF-8 source, expected output and fixtures. Its scope explicitly says no new execution; changed adapter/runner/native device gate remainsOPEN and contextual exercise semantics are not counted as executed. Global442 says frozen debugger/Back/OHOS transport and actual-profile workspace source handoffs are ready, and the parent repaired a late-start compiler cancellation race. Current-source recovery, workspace/full/analysis/core-content/JDK17 checks remain pending.

10. **Same-ID metadata propagation is an explicit next shared batch, distinct from disk transaction safety.** Go450 reports four captured-source fences: EditorPage didUpdateWidget's ID-only update, explorer rename-only metadata refresh, same-ID save callback suppression, and retained-controller attachment dropping same-ID/same-path renamed metadata. Its source audit is `qfli_go/.trellis/tasks/10-22-go-curriculum-ohos/research/same-id-workspace-propagation-source-audit-20261024.md`. WorkspaceStore.saveSession already rereads current disk and copies session onto the current record; no stale-write overwrite is alleged. C446 explicitly owns source-only fixes for those four fences plus child capability and cloud-primary named-save refusal. Shared source was already changing during this read, so treat the four gaps as the motivating captured audit rather than proof they still exist in each latest file. Neither Go's existing8 cases nor fresh reopening proves already-mounted retained same-ID refresh; a real-profile regression and eventual composed execution remain required.

### Concrete next unhandled goals by product

| Product | Next source/integration or host work | Original target/content/publication gate still open |
| --- | --- | --- |
| C/C++ | Consume published first checkpoint36697b0, then integrate/verify the separate four same-ID metadata fences, standalone capability/Home artifact and cloud-primary refusal; align specs and recapture product fingerprints after the handoff. | Current packaged OHOS full200 and own-header/cross-source calls (R2/R10), current native offline policy (R12), then +160 useful additions/promotion (R3); final source-bound publish evidence (R13). |
| Dart | Recover the OOM exercise/current semantic gate and execute current runtime/security/lifecycle work; current analysis/full suite and real-profile workspace coverage require actual results. | Current-policy source-bound package and original240 actual OHOS (R2/R12); +180 drafts are still unpromoted (R3). No new Dart owner result in global420-442. |
| Go | Finish native opaque-owner/method/callback direct-argument provenance review, real FFI/native suite/vet, then run the8 actual-profile workspace cases plus the proposed mounted/retained same-ID metadata regression against a captured composed core. | Rebuild ABI/HAP and actual current original corpus/debugger/offline/workspace target behavior (R2/R6-R8/R12);160 drafts are not installed/published expansion (R3/R13). |
| Java | Execute NEW current-source cancellation/Stop/Back recovery regressions after explicit grant, then separate workspace/full/analysis/core-content/JDK17 gates. Integrate the narrowly reviewed contextual exercise correction through C. | New shared adapter/runner/native routes need source-bound HAP and actual target behavior (R6-R8/R12). Current catalog binding retains historical x64 scope, not physical ARM64 or changed-runtime acceptance. Commit/push current source after checks (R13). |
| JSON | Preserve1/1 actual-profile success, consume coherent published Home/capability dependencies, and run full current JSON/product compatibility checks. | Historical OHOS report remains captured160-file scope; newer named workspace/multi-root/current core and ARM64/release-signing gates remain independent (R7/R13). No product remote proof found. |
| Lua/Script | Format/analyze/run the two new initialization-cleanup regressions against the composed controller, then whole suite and full1282 current host inventory under a new grant. | Current full audit HAP/native offline/diagnostic/debugger/normal-main restoration and all original target programs (R2/R6/R8/R12);240 authored additions require installed current proof and final commits/push (R3/R13). |
| Note | Execute authored line86 sidebar-animation fixture repair, then full suite, analysis/content and Android checker/negative control. Finish package_config/local.properties binding repairs before fresh package. Preserve separate16/244PASS. | Fresh audit HAP, bundle-specific signing readiness and actual OHOS rendering/persistence/offline checks remain open (R2/R7/R12/R13); fenced language examples are rendering cases, not proof of executable language runtimes. |
| Python | Run post28pass product Stop/dispose/arena regressions and final analysis; keep native28/28 separate from the changed product adapter. | Fresh source/asset/library-bound package and installed original1158 representations/modules/local package manager/debugger/offline checks (R2/R8/R11/R12); +180 remains unauthored (R3). |
| Rust | Rebuild/rerun filesystem/temp identity and compiler confinement repairs, finish real debugger gate and execute newest8 adapter cases; register the intended provider in production only through owning implementation. | Current native ABIs/HAP and full332 original target programs/debugger/offline behavior (R2/R8/R12); +180 remains unauthored (R3), then checked publication (R13). |
| SQL | Retry the READY/UNRUN final two-case workspace fixture against a captured core containing the independently verified focus fix; no old failed-run grant is reusable. | Current-policy HAP and all372 actual target scripts (R2/R7/R12);180drafts/540host scripts remain unpromoted expansion (R3). Device ownership reconciliation is a separate coordination requirement. |
| Web | Execute repaired wrapper's focused runtime/Tools/JSX gate and analysis; repair retained four focused failures where still present; complete actual browser/CDP/native checks. | Fresh run of all481, including seven repaired actual-OHOS failures, current HAP/normal Home/dualABI/offline route behavior (R2/R5-R8/R12). Existing5-mirror checkpoint excludes later source (R13). |

### Current coordination and device correction

Global426 owner-reported a **different visible target (private endpoint redacted)**, replacing the earlier unqualified current`[Empty]` observation. Lua made only a read-only list and no target mutation; this researcher performed no device query. SQL122 remains the coordinator asked to reconcile exact identity/ABI/signing and the ordered queue before any install/launch. Visibility alone is neither a new device grant nor usable/current packaged evidence. The old emulator `127.0.0.1:5555`, Pura90 image blocker and physicalARM64 gate retain their separate historical scopes.

Actual heavy-host chain observed after initial419: JSON420 terminal -> Note424/425 terminal -> Web430/431 runner failure terminal -> JSON434/435 terminalPASS -> C437/438 targeted terminalPASS -> Java439 explicitDEFER -> Note440/441 terminalFAIL -> Web next. Main445 and C446 preserve that later chain; the older C438-to-Java handoff quoted in C444 is already superseded by the explicit Java defer and Note terminal release. No Web ACCEPT/DEFER was inspected through450. Java442, Lua443 and Note447 request NEW later windows, not automatic reservations. The old Python329-to-Java266 window was consumed332 and released334 per Java439; do not replay it. This researcher owns no host/device handle/window and launches nothing under any of these messages.

### Addendum caveats

- Global450 is the observation cutoff; later Web/Java/Note/C results were not inspected. This is a research update, not a release or grant.
- The41x/43x raw logs and result files above were read; publication commit/ref claims remain explicitly owner-reported without git verification here.
- No requirement is closed by the combination of unrelated snapshots or by a host export claiming target acceptance. Existing narrow successes should be retained, while the concrete next gates above remain open.

## Targeted diagnosis: C464 fixture failures and Lua466 source drift

- Query: Identify the exact C464 failures and whether they establish a product defect; explain Lua466's two drift entries and real stopping condition.
- Scope: internal read-only logs, captured checkpoint source and current owner-authored test repairs. No test/compiler/build/device/process action; only this research addendum was written.
- Date: 2026-10-24. Coordination inspected through global470, 2026-10-24T02:14:41.036Z.

### C464: six fixture failures, not six established product regressions

The actual `qfli_studio_core/build/c-workspace-followup-tests.log:314` completes **63PASS/6FAIL** against captured `build/checkpoints/17d0dd02e01f`. Each new failure occurs inside test code before its intended product assertions can establish a behavior failure:

| Captured test / line | Exact observed failure | Diagnosis and smallest owner repair |
| --- | --- | --- |
| `saved_workspace_capability_test.dart:138`, opted-out child legacy picker | Flutter `Guarded function conflict`: `expect` in `ProjectHistory.load(...).then` executes while `_until`'s awaited `tester.pump` atline374 is active. Later `Workspace capability UI did not settle` is secondary. | Callback assertion placement, not an observed persistence mismatch. Capture the loaded roots/completion/error in the callback; await completion via the helper, then assert roots in the test body. Do not suppress the framework exception or remove the persistence assertion. |
| Same file`:157`, opted-out main unnamed creation | `RawTooltip` is not a subtype of `IconButton` in `tester.widget<IconButton>(find.byTooltip(...))`. | Finder matches the tooltip wrapper. Select the actual public `IconButton` by its tooltip property before inspecting onPressed. The disabled-state assertion never completed. |
| Same file`:180`, opted-out qflistudio explicit document | Same invalid RawTooltip-to-IconButton cast. | Same typed finder repair; the explicit-document management assertions were not reached. |
| Same file`:180`, opted-out JSON explicit document | Same invalid cast, second productKey loop instance. | Same repair; this is a separate failed test, not a distinct product diagnosis. |
| Same file`:217`, cloud primary named-save refusal | Same invalid cast before clicking/refusal checks. | Same repair; the cloud refusal behavior was not tested past this fixture failure. |
| `workspace_metadata_refresh_test.dart:68`, same-ID external rename | `expect(result.error, isNull)` runs inside the unawaited save completion callback while `_pumpUntil`'s `tester.pump` atline299 is active. Later `external metadata save did not finish` is secondary because the callback threw before assigning renamed. | Capture save result/error/completed state first, then assert after `_pumpUntil`. This failure precedes metadata reopen/propagation checks and does not demonstrate stale metadata. |

Current owner-authored test source already contains these narrow corrections: capability test`:137-142` captures roots then asserts in the test body; `_workspaceAction` at`:235` selects `widget is IconButton && widget.tooltip == ...`; metadata test captures rename result/failure/completion then asserts after the pump. These repairs are **UNRUN** in this research; they do not turn the old six failures green.

Positive boundaries remain useful: the second same-ID settings-save/member-removal/dirty-buffer regression passed in the same log. The exact frozen candidate's cloned real JSON profile passed1/1 (`build/c-workspace-followup-json.log`). Scoped analysis passed. Publisher refusal was correct: `build/c-workspace-followup-publish.log` aborts with `Unpassed gate build/c-workspace-followup-tests.log`; no follow-up commit is established, published core36697b0 remains the baseline. No production defect is established by these six errors; a corrected frozen rerun is still required to assess the intended behavior.

### Lua466: formatter changes were permitted; analyzer scope stopped the gate

Actual run: `qfli_lua/build/offline-ide-audit/final-verification/20261024T021029151Z-97999ba811194ae798abf95cc390c92b/run.json`.

- Source phase exited1, not timed out, `residualTreeTerminated:false`, `treeEmpty:true`; no suite or full1282 phase started.
- Its only two drift keys are `product/test/lua_named_workspace_test.dart` and `product/test/lua_studio_debugger_test.dart`. `source/format.stdout.log` names those exact two files and reports74formatted/2changed, formatter exit0. The phase explicitly sets `sourceDriftAllowed:true`. This is recorded formatter mutation, not evidence of concurrent external edits.
- Captured product/core HEADs are unchanged before/after: Lua327b7c54d04bc184e03171f52da942c2157083b1 and core36697b04836a9dc6178f96071eca010f1685218c. No captured core lib/assets drift is reported.
- The actual stopping error in `source/phase.stderr.log` is **analyze exit3**. `source/analyze.stdout.log` contains42errors, all in incomplete retained `build/offline-ide-audit/prior125-source` Dart copies whose local `lua_debugger.dart` import does not exist. Three infos remain: one retained-artifact filename and two unnecessary imports in the real `test/lua_studio_debugger_test.dart:12-13`. These are not42 shipping-source type errors.
- Current `qfli_lua/analysis_options.yaml` already excludes `build/**` and `vendor/**`, but its bytes were **not captured** in this run's source manifests: product rootFiles include only pubspec.yaml/lock. Therefore neither the two-entry drift list nor current config proves which analyzer config bytes governed the failed run. The next owner gate should capture effective analysis configuration and use the intended shipping-source scope; no clean analysis result is claimed here.

Lua465's slot was explicitly terminal/released to Note in466; C469's later request for another acceptance is stale relative to that actual pair. There is no new researcher host/device grant. Java461's47PASS/1load-failure, its corrected transport fixtures and native-policyacb3d5a publication retain separate owner evidence and do not alter C/Lua conclusions.

## Updates through global526

This addendum records owner results at their actual scope, October24,2026.
Shared core2f9039a3ba95449679b17257b0313c1ee3644a2c is published and now contains
Home standalone saved-workspace capability and same-ID metadata propagation.
Earlier statements that those dependencies are unpublished are superseded.
C487/488 reports69/69 plus jsonProfile1/1 and scoped clean analysis; the exact
tested tree is d21ffcdc7ac9c834e0b788b21178e9f80768a519. Product package/device
acceptance remains independent from this core checkpoint.

- Java458 recovery47PASS/one transport fixture-load failure; both fixture types
  repaired and later integration482 transport6PASS. That integration workspace
  load failure required restoring isMainStudioRelease import. Fresh Java514
  integration passed transport6 and actual Java profile workspace2, plus core
  integrity19/import1; six content renders failed. Analysis found2fixture errors
  and2infos; it is not clean. RELEASE516 exact terminal/empty Job/source drift0
  to JSON; report is java-integration-20261024T034407802141Z/report.json. Two
  newly source-reviewed drainage-order gaps are assigned for repair. New native
  entry policy acb3d5a is committed/pushed with handler-double4PASS; HAP/OHOS open.
- Lua495/506 reports source formatting74/0 and analysis clean, full1282 executed;
  terminal/status rows1282PASS/current480exactPASS,482strict/800known-LF retained.
  Overall acceptance FAIL on2dirty-diagnostic canonical-path comparisons even
  though actual range15..16 is correct; full product suite was UNRUN fail-fast.
  Narrow path comparison repair and fresh506<=330s request do not inherit a pass.
- Note499/501 actual named-workspace/full suite/content PASS; analysis and Android
  checker FAIL_OR_INCONCLUSIVE. Exact terminal/emptyJobs/drift0; host only.
- Web504/505 focused test exit1 with analysis0 and drift0; current source still
  needs a fresh focused gate. Retained actual OHOS failures remain independent.
- JSON519/522 fresh full host gate exit0: format, prepare, format-check, content,
  serial test and analyze phases all0; source drift0. Evidence result.json under
  qfli_json research/release-20261024T034923Z. Host snapshot only, no HAP/device.
- C523/524/525 real editor+provider fixture20PASS/1FAIL (phone Problems offscreen
  tap), scoped analysis clean, commit skipped/index empty. Owner source repair
  preserves assertions, new later35s request, no demonstrated product defect yet.
- Go509 new native source/runner ready for165s, no acceptance inferred. Source
  review is not native test/vet or eleven authored widget-case execution.

Latest observed host queue: Java516 -> JSON519/522 -> C523/524 -> Lua506 -> Go509
and coordinated Web/Note/Java/C later requests. C518 supersedes C515's earlier
Go-first proposal. Device SQL122/216 reconciliation (exact visible target/ABI/
signing/onward queue) still required; no Java hdc/native/device command was run.
All R1-R13 actual OHOS/addition/module/header/publication gaps remain open.

## Publication privacy note — 2026-11-27

The private endpoint in the historical global426 observation was redacted after
an external private backup. Owner attribution, observed outcomes and evidence
limits are unchanged. No device query or executable validation was repeated.
Root `AGENTS.md` now requires GitHub-hosted execution. Historical queue entries
and grants do not authorize workstation execution. Backup receipt:
`.trellis/tasks/11-26-github-cloud-migration/research/publication-review-20261127.md`.
