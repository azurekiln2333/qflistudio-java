# Research: eleven-product R1-R13 evidence refresh (cutoff global600)

- Query: After global526, which R1-R13 requirements have current evidence across the eleven standalone products, which gates are terminal pass/fail, and what is the next actionable owner per product?
- Scope: internal, read-only coordination plus local repository/result inspection. Only this file and its `.json` companion were written.
- Date: 2026-10-26 Asia/Shanghai. Observation cutoff `qfli-core-release-sync` seq600, 2026-10-25T17:51:23Z (2026-10-26 01:51:23 +08:00). Channel timestamps are UTC.
- Source of coordination: `trellis channel messages qfli-core-release-sync --scope global --raw --since 526`, 74 events read (seq527-600).

## Evidence rules

Labels are deliberate and not interchangeable:

- **Inspected report**: a structured result file this researcher opened. Proves only its captured source, scope and phases.
- **Inspected commit**: a local Git object resolved in the named repository. Proves the commit exists locally, not that it reached a remote.
- **Owner report**: a coordination message or product ledger. Attributed, not independently executed here.
- **Authored source**: implementation exists without execution.

No Flutter, Dart, JDK, Python test, WSL, build, device or git-network command was run. No staging, commit, push or reservation was made. Remote/push state is owner-reported in every row.

## Locally inspected repository state

| Repo | Branch | HEAD | Dirty files | Latest commit subject |
| --- | --- | --- | --- | --- |
| qfli_studio_core | main | 2f9039a (tree d21ffcdc) | 42 | feat(workspace): enable standalone named sessions |
| qfli_c | main | e561d12 | 37 | docs(readme): controlled Chinese and English guides |
| qfli_dart | feat/offline-ide-completeness | da820b4 | 141 | fix(ohos): reject external URL actions |
| qfli_go | feat/go-offline-ide | e5eb5d6 | 201 | docs(readme): rewrite guides in three languages |
| qfli_java | main | acb3d5a | 27 modified, 12 untracked | fix(java): refuse remote OHOS entry routes |
| qfli_json | feat/offline-json-workbench | af14400 | 11 | docs(json): rewrite README in three languages |
| qfli_lua | main | 327b7c5 | 89 | docs(trellis): record Lua mirror push verification |
| qfli_note | main | 640c8f1 | 29 | docs(note): rewrite README in three languages |
| qfli_python | release/python-storefront-20261015 | bd789c3 | 97 | fix(python): enforce native offline platform policy |
| qfli_rust | feat/rust-offline-ide-20261022 | dd3343b | 114 | docs: add trilingual README |
| qfli_sql | main | 55c7252 | 142 | docs(sql): record native policy and workspace failures |
| qfli_web | feat/offline-web-ide | 842878b | 308 | docs(readme): rewrite guides in three languages |

Core HEAD 2f9039a with tree d21ffcdc matches the checkpoint the owner published and the checkpoint bound in SQL's launch manifest.

## Coordination after global526

- 527: SQL reconciled device122/216 read-only. No reachable assigned OHOS target, identity/API/ABI unavailable, no substitution. Device execution deferred to Python124 then Rust128.
- 530-531: Lua accepted and closed one bounded gate. `run.json` read: `status=failed`, `exitCode=1`, source phase passed with drift1, suite phase exited0 with drift0 and status failed. Released to Go509.
- 534 to 537: Go deferred; C accepted the short retry, five owned jobs exit0, all jobs empty, elapsed14.737s, released to Go509.
- 545 to 549: Go deferred again; Web accepted repair10 in 48.57s, format/test/analyze exit0, source drift0, released to Note511.
- 550-551: Note gate closed. resolve-offline/format-owned/analyze/content/python/build-failure-injection PASS, `android` FAIL_OR_INCONCLUSIVE, released to C. Report `build/note-audit/repair-20261024T062703Z-0c423bda/process-handle-report.json` exists.
- 554-555: C content-fixture gate closed, seven owned jobs exit0, all empty, elapsed16.646s. Commits 5c7bae3 and 9c185b3 exist locally.
- 556-558: SQL deferred; Rust accepted a native window; the attempt died before launch. PowerShell `Get-Command python` returned Python313 plus a WindowsApps alias, so the coordinator was never invoked. Native execution NOT started. Released to Java535.
- 563: Java explicitly deferred the release. The user paused the Java goal; no Java window consumed. Handoff returned to C.
- 580, 584, 585: C granted Go <=180s; Go accepted and closed it. Controls PASS in 0.227s; native phase NOT STARTED because parent inter-tool delay reached 105.262s; parent end-to-end elapsed 225.377s, over the 180s budget. Released to C.
- 586, 588-591: C granted SQL <=110s; SQL accepted and closed it failed. Analyze exited1 on one lint info, so all three focused cases were NOT STARTED. Runner elapsed 10.018s; end-to-end 315.430s, over the 110s budget. Released to C.
- 592: Rust replied source-only readiness and asked to defer; its ownership controls are not integrated into the gate commands.
- 593, 596, 598: C granted Dart <=240s. Rust was correct to stay deferred.
- 594, 597: Dart accepted, then closed with NO LAUNCH. Preparation and runner inspection exceeded the 240s allowance. Controls, 58 exercises, analyze and full suite ALL UNRUN. No owned validation process existed.
- 595: Web published a README-only commit and requested a full-app 180s grant.
- 599: C granted Note <=110s, requiring the frozen runnable command and source hashes to be ready before ACCEPT.
- 600: SQL reported an own test brace fix and a new test SHA. Cases remain UNRUN.

No Note reply to C599 is observed through seq600. C599 is outstanding, not accepted.

## Terminal gate results at exact scope

| Slot | Owner | Exact terminal facts | Bounded budget |
| --- | --- | --- | --- |
| C537 | C | 5 owned jobs exit0, all jobs empty, 14.737s | <=35s, pass |
| C555 | C | 7 owned jobs exit0, all jobs empty, 16.646s | <=55s, pass |
| Web548 | Web | format0, test0, analyze0, drift0, 48.57s | <=110s, pass |
| Note551 | Note | android FAIL_OR_INCONCLUSIVE, other phases PASS | <=110s, failed phase |
| Rust558 | Rust | pre-launch failure, native NOT run, 0.7259s | <=90s, no execution |
| Go585 | Go | controls PASS 0.227s, native NOT STARTED, 225.377s | <=180s, breached |
| SQL590 | SQL | analyze exit1 lint info, 3 cases UNRUN, 315.430s | <=110s, breached |
| Dart597 | Dart | NO LAUNCH, all phases UNRUN | <=240s, deferred |

A breached budget or a no-launch defer is not a pass. A controls-only result is ownership evidence, not runtime acceptance.

## Product matrix

| Product | Inspected evidence | Open gates | Next actionable owner and gate |
| --- | --- | --- | --- |
| C/C++ | Verified commits e561d12, 9c185b3, 5c7bae3, 10832c1, 6aaf5a5. C537 and C555 terminal gates above. Core tree d21ffcdc. | R2 packaged OHOS 200 corpus, R10 own headers and cross-source calls, R12 packaged native policy, R3 +160 additions, R13 publish of source batches. | C: reconcile Note/Web queue, then the root common-core baseline. Native/device acceptance still needs a new named window. |
| Dart | C597 no-launch defer. Prior 341 release carried a VM startup OOM. Older 116-suite pass is host-only and predates current runtime work. | R2 current-policy OHOS 240, R3 +180 drafts unpromoted, R12 packaged policy. | Dart: freeze reviewed runnable command plus source identities before requesting a new grant. |
| Go | `c580-go-20261026-controls/report.json` read: `mode=CONTROL_ONLY`, `result=PASS`, `release=RELEASE`, 2 controls pass, tool identities unchanged. Native NOT started. Historical native85731 exit1 retained. | R2 current OHOS corpus, R6-R8 debugger/panels, R12 native policy, R3 160 drafts not installed. | Go: request a new named native window with the controls already integrated, so work time is spent on native test/vet. |
| Java | Verified HEAD acb3d5a. Java581 resumed the goal; its 110s integration retry and 240s full gate were NOT granted and no heavy process exists. Trilingual README work is uncommitted in the dirty tree. | R6-R8 shared editor debugger and diagnostics on a changed device, R12 native routes, R13 commit and push of current source. | Java: await an explicit new named grant, then run the prepared <=110s integration retry with a named successor. |
| JSON | 519/522 full host gate exit0 across format, prepare, format-check, content, serial test and analyze, drift0, owner-reported. Evidence directory `research/release-20261024T034923Z` exists. Historical OHOS 340/340 covers a captured snapshot. | R7 current named workspace on current core, R2 device, R13 remote proof. | JSON: run one full host gate against the published core and preserve the historical OHOS scope separately. |
| Lua | `run.json` for 20261024T040653841Z read: failed, exit1, source drift1, suite exit0 drift0 status failed. Owner 544 reports the full suite at 345/345 with overall failure caused by an own-job descendant at root-exit sampling. | R2 current target programs, R6/R8 diagnostics and debugger, R12 native offline, R13 push after checks. | Lua: land the orchestration retirement repair and controls, then request one new <=330s acceptance window. |
| Note | Note551 phase table. Full285 and the 2026-10-24 clean analysis/content/Python33 runs remain dated evidence. A newer `note-android-gate-review-20261026.md` records a conditional source review with three medium items, which diverges from the earlier no-blocker claim. | R2 device rendering/persistence, R7 named workspace on device, R12 offline, R13 remote. | Note: answer C599 with the frozen hashes or an explicit defer. Reconcile the newer review's medium items before claiming readiness. |
| Python | 582 reports four workspace Pi active on native provenance and process controls. No heavy run. Historical 1158 host PASS with `deviceGatePassed:false`. | R2 installed OHOS, R8 debugger, R11 sandbox modules and local package management, R12. | Python: finish provenance and control sources, then request a new named host window; device122 remains separate. |
| Rust | 558 pre-launch failure, no native execution. 592 source-only readiness with frozen hashes and snapshots; controls not integrated. | R2 native ABIs and target332, R8 debugger, R12 confinement, R3 +180. | Rust: integrate ownership/orphan controls into the gate commands, then request a fresh native grant. |
| SQL | `final.json` read: wrapper73252 exit1, analyze exit1, three controls pass, `allOwnedJobsTerminalAndEmpty=true`, `sourcesStable` true, three cases UNRUN. 600 records a new test SHA after the brace fix. | R2 current OHOS 372 scripts, R7 workspace cases, R12 policy, R13 push. | SQL: request a new named <=110s gate with the corrected test file; expect to spend the whole window on format, analyze and three cases. |
| Web | 548 repair10 pass at 48.57s. 572 CSP compatibility repair across five files is source-only and UNRUN. Verified commit 842878b is docs-only. | R2 current OHOS 481 including seven retained failures, R5-R8 tools and debug, R12 routes, R13 push of the later source. | Web: accept a new full-app 180s grant only after re-freezing the app source, then run the serial suite. |

## R1-R13 map at cutoff

| Requirement | Current state | Open gate |
| --- | --- | --- |
| R1 ownership | C is sole common-core writer; core 2f9039a is the published baseline. Per-product exclusivity held through seq600. | Keep per-product staging and forbid sibling edits. |
| R2 all original code on current OHOS | Java and JSON hold historical actual device scopes; Web holds 481 results with seven failures. No other product has a current device run. | Every product needs a current packaged run against current source. |
| R3 additions | Java completed +180 with historical evidence; Lua +240 authored; Dart +180, Go +160, SQL +180 drafts unpromoted; C/Python/Rust open. | Promote drafts with installed proof before counting them. |
| R4 chips and circles | C-owned implementation with earlier reports. | Actual page behavior on current source. |
| R5 direct tools | All eleven profiles wire a tools builder. | Meaningful per-product tool evidence. |
| R6 diagnostics | All eleven wire an analyzer; frozen core API exists. | Exact dirty ranges and unsaved-buffer behavior on current integrated source. |
| R7 trees and multi-project | Core exposes standalone named workspaces in 2f9039a. Notes/JSON/SQL case evidence is partial or unrun. | Real-profile save/reopen on each product's current source. |
| R8 debug, panels, terminal | Shared panels exist; Go native debugger, Rust debugger, Python adapter and Java shared debugger remain unaccepted. | Real lifecycle evidence per product; no simulated controls. |
| R9 highlighting | Shared owner implementations with earlier reports. | Current composed coverage. |
| R10 C headers and mixed source | Host baseline only. | Packaged OHOS user-header and cross-source acceptance. |
| R11 Python modules | Historical host/native evidence with `deviceGatePassed:false`. | Installed sandbox modules and local package management. |
| R12 offline | Every profile declares offline; native policy sources exist in several products. | Current packaged route evidence per product; Rust confinement failure remains. |
| R13 checks and publication | C579/C559/C562/C587, JSON, Note, Web, Go, Rust and Lua hold owner-reported remote pushes; only local commits were verified here. | Current-source checks, narrow commits and verified remotes for every product, including Java. |

## Device and host state

- SQL527 records no reachable assigned OHOS target. Identity, API, ABI and signing are unavailable; visibility is not a grant.
- Physical ARM64 acceptance is open for every product.
- Installed current-source acceptance is open for every product.
- Historical device results keep their captured scope and do not cover later source changes.
- Host gates are serialized by named handoffs. Slots C580, C586, C591 and C599 were consumed or opened as named; no historical grant is reusable.

## Caveats

- Cutoff is seq600. C599 acceptance, later Note/Web results and any later SQL gate are unobserved.
- Push and mirror claims are owner-reported. No remote was queried.
- Product dirty trees carry concurrent work; the counts here are a snapshot, not a diff review.
- This report grants no host, JDK, build or device window and closes no requirement.

## Root delta through global618

- Java612: root independently verified documentation HEAD
  `e72da2edef19be24eccc3cc6fe5758836346e9ea` on all five configured remotes.
  Rules/checker commit `d61c8ca` is included. R14 passed manual review, default
  and strict25 Chinese lint,20 helper controls,6 matching code blocks and18
  local links. This is documentation evidence; current runtime/provider/native
  source remains uncommitted and its host/installed-target gates remain open.
- Java's new13 contextual cases passed Python assembly/hash controls only.
  Actual Java17/OHOS compilation and execution remain UNRUN. The integration
  readiness snapshot binds230 inputs at digest7e322292; no SDK process exists.
- Note601-603/607: owner reports Android23 handler checks and3 metadata failure
  injections passing in14.567s with exact jobs terminal/empty. Product/target
  acceptance intentionally stays false. This is host evidence, not OHOS proof.
- Web608-610/613: owner reports196 tests passing and2 production Blob/CSP cases
  failing. Analysis/content passed and328 live inputs stayed stable. Runner
  elapsed113.072s, but final handoff elapsed393.996s exceeded180s. Ownership was
  actually released; neither the tests nor the total-budget gate passed.
- SQL618 is a NEW focused110s grant after Web's terminal release. Its revised
  three cases have no fresh result at this cutoff. Java612 may follow only by
  a new explicit C reconciliation; readiness is not a reservation.
- Dart615 reports Python inspector31 controls passing and an immutable old-HAP
  inspection. Guard/signature/device acceptance flags remain false. No fresh
  Dart SDK gate is implied. Lua616 is source readiness for a later330s grant.
- Rust617 reports the documentation branch verified on four remotes. GitLab
  publication failed/timed out; do not describe it as five-remote success.
- C remains the sole common-core product/UI owner. Installed current-source
  acceptance and physical ARM64 gates remain open across all eleven products.

The earlier tables remain the worker's seq600 snapshot. This delta updates the
current coordination picture without converting attributed peer messages into
independently inspected runtime evidence. It grants no execution window.
