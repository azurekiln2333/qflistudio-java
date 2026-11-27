# Recovered source provenance and unresolved intent

Date: 2026-11-27. Preservation only. No code in this tree is enabled.
The complete input/disposition mapping is in `disposition.csv`.

## Sources and evidence limits

The exact 124-row authored-only receipt and the unchanged private backups are
identified in [the review](../recovered-source-review.md). Historical source
last-write times and original byte lengths in the ledger come from that receipt.
They are not new hashes or an immutable source commit for the recovered bytes.
The original copy window was 2026-11-27T07:42:31Z–07:42:38Z. Recovery does not
assume a Git commit contains these staging variants. Historical line endings,
mixed indentation, whitespace and EOF layout in verbatim payloads are deliberate
preservation bytes. Do not mechanically reformat them to satisfy a current
source gate. The coordinator must record any exact-path historical exception.
New README/provenance/review text ends in one LF, without a blank EOF line.

The authoritative source-disposition report is
`qfli_studio_core/.trellis/tasks/11-26-github-cloud-workspace-migration/research/java-core-work-review.md`
in the original source workspace. Its dated review compares against published
core `476a30acee21dc486ee2849dd8064a7be665e4d5` (P). Its bounded findings are
carried forward below so a fresh clone retains the decisions without access
to another checkout. This peer did not repeat the history or semantic audit.

The subsequent `core-last.md` ruling accepts P as the migration dependency pin.
The final core bump is follow-up. Old statements that final-core publication
blocks Java migration are superseded, not silently removed from old receipts.

## All 21 core Dart variants

Paths below are relative to `core-work/`, both here and after the original
`build/core-work/` prefix. Every listed file is preserved as a verbatim inert
snapshot. Published comparison paths omit the group component.

| Recovered variant | Core-owner disposition | Provenance and limit |
| --- | --- | --- |
| `animation/lib/editor/retained_editor_host.dart` | **HOLD 1: unresolved** | Related ancestor `665febb`. Snapshot fade starts at 0.94; P starts at 0. Intentional retirement of shallow fade was not established. Preserve the variant without enabling it. |
| `animation/test/retained_editor_animation_test.dart` | Covered candidate | P retains entry/Back/resume, rapid reversal, switching and reduced-motion assertions, with later zero-opacity/frame/API checks. No unique useful scenario identified statically. |
| `content/lib/content/asset_content_repository.dart` | Covered candidate | Cache, concurrent reads, background parse/filter/fallback behavior represented through `72dca42` and `93a45e1`. P blob prefix `d84fc48`. |
| `content/lib/pages/local_content_pages.dart` | **HOLD 2: unresolved** | P's merged page from `3df651c` replaces separate tutorial/example tabs. Complete retained-tab lifecycle/reload equivalence unproved. Snapshot/P blob prefixes `d69578f` / `44e5df2`. |
| `content/test/asset_content_performance_test.dart` | Covered candidate | P has shared-load, parse/error, filter/model and fallback assertions. Snapshot/P blob prefixes `891c95a` / `1d737f5`. |
| `content/test/home_content_repository_test.dart` | **HOLD 3: unresolved** | Snapshot tests separate retained tabs; P tests sharing through the merged page. Replaced lifecycle acceptance remains unaccounted for. P blob prefix `07ca652`. |
| `content/test/local_content_lazy_catalog_test.dart` | Covered candidate | Snapshot blob prefix `7f47816` appears in history including `ef34591` / `30e920d`. P retains lazy/final-item coverage and adds filter/header assertions; P blob prefix `e6769e9`. |
| `content/test/support/content_catalog_fixture.dart` | Duplicate | Core review established matching blob prefix `408f6bc` in P and snapshot, with history including `93a45e1`. Retained anyway as authored provenance. |
| `dialog-cancel/lib/editor/new_file_dialog.dart` | Covered candidate | Dialog-owned controllers and Java suffix behavior represented through `89da310` / `601a176`. Snapshot blob `68aede16958f811c1a163bb74a57658ab31f668f`; P blob `3d3ac8f3a52078befa5de9e9f63c5e871ccb190e`. |
| `dialog-cancel/test/new_file_dialog_test.dart` | Covered candidate | P retains exit-frame pumping, Navigator liveness, suffix normalization and nested Cancel/Add assertions. Snapshot blob `979903fee15eeb0b78e685389432899e3c8a3121`; P blob `455f9d9b34ddbdd531eb201089d5d1c25f6c5f47`. |
| `dialog-cancel/test/retained_editor_test.dart` | Covered candidate | P retains repeated Explorer cancellation, dirty-buffer/live-editor identity and no-file assertions. Snapshot blob `f560750c2314519b7773fda05980998ee473a333`; P blob `2f2fe3377282baa56993e0cebf6594fbb0cffd90`. |
| `editor/lib/app.dart` | Covered candidate | Formatting variant of `a56dc26`; later P retains controller lifetime/host wiring with phone/workbench routing. |
| `editor/lib/editor/editor_page.dart` | Covered candidate | Formatting/equivalent-bracing variant of `a56dc26`; queued opens, restoration, minimize and dirty-confirmed close represented in P. |
| `editor/lib/editor/retained_editor_host.dart` | Covered candidate | Formatting variant of `a56dc26`; reuse, isolated Navigators, minimize/close distinction and Back/restoration remain with later support. |
| `editor/lib/pages/home_page.dart` | Covered candidate | Retained opening from `a56dc26` remains in P. Snapshot predates shared repository cache; do not replace newer Home. |
| `editor/lib/widgets/code_snippet.dart` | Covered candidate | Formatting variant of `a56dc26`; retained import/open behavior represented, with later focus/import handling. |
| `editor/test/retained_editor_test.dart` | Covered candidate | Six authored scenarios represented in P, with later messenger/cancellation/workbench coverage. Not a new executed test result. |
| `filters/lib/pages/home_page.dart` | **HOLD 4: whole file unresolved** | Project-scope/offline/chip area covered. Broader Home file was not fully compared. P blob prefix `f332593` does not prove whole-file supersession. |
| `filters/test/home_project_scope_test.dart` | Covered candidate | Corresponding scope/chip assertions in broader P matrix. History `ad17f35` / `854bd1a`; P blob prefix `7283831`. |
| `restore-layout/lib/editor/retained_editor_host.dart` | **HOLD 5: unresolved** | Restore/session/menu behavior represented through `7768b91`. Whole-file animation equivalence unproved. Snapshot uses 0-to-1 fade, easeOutCubic, 180/140 ms; do not conflate it with animation group's 0.94 floor. Snapshot blob `dea5cc7fc572e66b1bd169a02ca3dfb97576157f`. |
| `restore-layout/test/retained_editor_test.dart` | Covered candidate for reviewed assertions | Safe-rect, FAB overlap, long-name selector and same-controller restore assertions represented through `7768b91`. Exact lineage, complete coverage and visual parity remain unproved. |

Total: **15 covered candidates, one duplicate, five holds**. This is the core
owner's authoritative grouping, not a second interpretation or feature count.
Preservation satisfies neither intent resolution nor runtime/visual acceptance.

### Cited immutable core commits

The core report resolved these full identities and their ancestor relationship
to P. Short IDs in old snapshots are historical citations only.

| Short | Full revision |
| --- | --- |
| `a56dc26` | `a56dc26cdf492c75b6a9a426e87827a9e696a545` |
| `665febb` | `665febbdd685eefe63abf1e7bd3f9a9fab03b0d6` |
| `72dca42` | `72dca4242a63d8cc380c679f0fd05e08d2a7fbec` |
| `93a45e1` | `93a45e1e7ccbf8e0a81d2c50eccabeb737baeb59` |
| `3df651c` | `3df651c20c98898b30bde408030bd722ab7dc981` |
| `ef34591` | `ef345913c4303cacaa568659a66ed74d666639b5` |
| `30e920d` | `30e920df128a78a9d17ee3360bed8bab4f08cc30` |
| `ad17f35` | `ad17f35ac728e19670de1df305bc3e55c3b5172c` |
| `854bd1a` | `854bd1a13ba9a62342581feea1ab4c88e4aa10bb` |
| `89da310` | `89da310050a70b8e651f3a4ae3b82a113b5a4242` |
| `601a176` | `601a176cc6ead3384de9e15de90c34f576f62e58` |
| `7768b91` | `7768b91a3ea3591fc9d0b333cb177d08025277e7` |
| `84f68a7` | `84f68a7dbcc2b97db04a790e25d7390ed51ee6ff` |
| `40d9251` | `40d92517c2411d6f2215a904ebb299281b4802cd` |
| `104dc5f` | `104dc5f07a0a8527d47f2e3c1fb4c33c325e1811` |
| `0d479b4` | `0d479b4954184f84afd3ca682a4e0d295d2fb138` |

## Integration helpers and source notes

The three Python helpers retain their original filenames, with local absolute
roots replaced by non-runnable placeholders. `apply_editor.py` performs copies
before its later anchor assertions and can partially overwrite newer source.
`apply_home_content_cache.py` describes the old two-tab Home integration already
represented by `93a45e1`, then replaced by `3df651c`. `fix_editor_tests.py`
describes bounded frame pumps and messenger isolation already represented in P.
None is an approved patch or a replayable migration command.

Reviewed handoffs/ownership/research notes preserve architecture, lifecycle
reasoning and regression intent. Their local commands, completion labels and
old test totals remain dated source assertions under this tree's non-execution
contract. Four notes have only absolute workstation roots replaced. No modal
word such as “likely”, “may”, “unproved” or its Chinese equivalent was strengthened.

The 86-byte `.dart.fragment` is only a comment that cases were appended to the
real retained-editor fixture. It is kept verbatim but is not missing test code.

## Curated disposition for 16 withheld provenance bodies

These originals remain in private preservation. Their exact receipt paths and
this section as the durable destination appear individually in `disposition.csv`.
No device identifiers, private deployment bodies, expired worker authority or
replayable session directives are copied into the candidate tree.

Paths below are relative to original `build/core-work/`.

| Withheld original | Durable authored intent and reason |
| --- | --- |
| `floating-about/core-ready.txt` | Expired ready/clean-state notice for `104dc5f` with historic 570 core/84 Java totals and one Unix-only skip. Preserve only as attributed historical report. Not current readiness, permission or cloud evidence. |
| `floating-about/pi-about-prompt.txt` | Old worker dispatch: preserve `showQfliAbout(BuildContext)` entry API while moving product identity/version/licenses to a scrollable secondary page with Back/large-text coverage. Dispatch authority and host SDK paths stay private. |
| `floating-about/pi-backup-prompt.txt` | Old worker dispatch: full durable private-data `.qfliz` ZIP with root metadata, identity/path checks, staging/rollback and restart semantics rather than project JSON only. Never republish private application payloads. |
| `floating-about/pi-backup-safety-followup.txt` | Old test assignment: assert original bytes survive injected/multi-root failures and interruptions before/after journaling; reject malicious ZIP paths/symlink ancestors without outside writes. Hook/session directives stay private. |
| `floating-about/pi-floating-prompt.txt` | Old worker dispatch: continuously mounted draggable/collapsible restore control, actual-size clamping, state preservation and root-modal hiding. Historical ownership is not live authority. |
| `floating-about/pi-settings-followup.txt` | Old settings assignment: choose export target first, stream to temporary storage outside input roots, clean cancellation/failure, disable duplicate operations, stage import only and explain restart in a narrow/large-text dialog. |
| `animation-prompt.md` | Old feedback/dispatch: restore short reversible entry/exit motion without remounting live editors or delaying creation; isolate hidden input/focus/semantics and honor reduced motion. Does not resolve HOLD 1's fade choice. |
| `apk-animation-report.md` | Private device/deployment report for historical build 6006 and core `665febb`. Body contains device identities and transient runtime data. It explicitly does not establish animation quality/frame-rate performance. No current artifact/device pass is inferred. |
| `apk-final-prompt.md` | Expired device-specific build/install dispatch for build 6005. Preserve only association with then-reported `ad17f35` / `a56dc26` / `93a45e1`; do not replay deployment or signing instructions. |
| `apk-final-report.md` | Private deployment body for historical build 6005. A later report qualifies its early-frame rendering evidence; preserve no screenshot/process/window data or current launch/visual-quality claim. |
| `apk-prompt.md` | Expired deployment dispatch for the initial release/version increment. Device serials/endpoints and local signing/build setup stay private. Retained intent is avoid downgrade/data loss; no execution authority survives. |
| `content-prompt.md` | Old dispatch: JSON plus model construction, not just UTF-8 decoding, caused first-load UI stalls; share one Home repository and build catalog rows lazily. Home already retained pages. Preserve factory/error/online compatibility and meaningful tail-row tests. |
| `core-ready-notice.md` | Expired cross-product ready/device scheduling notice for `665febb`, citing then-reported 472/84 totals. Private endpoints/deployment/availability state stay private. Fade reported to reach zero does not itself prove retirement intent for HOLD 1. |
| `editor-prompt.md` | Old dispatch: retain live EditorPage/controller/terminal identities on minimize/resume; distinguish explicit close, route child Back first, preserve dirty content across imports and projects, and keep standalone callers compatible. |
| `filters-prompt.md` | Old dispatch: make all/history/favorite scopes independent of `showHomeTabs`, retain language-chip setting and exclude cloud offline. Test real store/filter behavior; do not overwrite concurrent shared-cache/editor work. |
| `plan.md` | Old shared editor/content plan includes private device assignment. Preserve behavior boundaries above: retained live editor, shared parse/cache/lazy rows, disjoint ownership, state/IO tests and honest device-performance limits. Old workflow/SDK/device instructions are not current policy. |

The four `floating-about/commit-*.txt` files are kept verbatim. The core-owner
review established normalized message matches to the cited About/floating/
backup/anchor commits, all ancestors of P. Their historical validation prose
is not a new result. No missing implementation is inferred from these messages.

## Native and probe preservation

- The 42 Termux patch texts retain mail headers, public author attribution,
  original basenames, issue links and hunks. Current
  `native/openjdk/android/termux-patches.lock` cites Termux revision
  `d0f94da1e578a0c9550a84d408bc8ed0003882ec` and per-file Git blob identities.
  This is upstream context, not a new byte-equivalence/security/license pass.
  No patch was applied and no upstream source was downloaded.
- Public `/home/builder/.termux-build/` context in patch 0040 is upstream patch
  explanatory text, not this workspace's raw execution log. It is retained as
  source provenance. Public contributor email headers are not workstation secrets.
- Historical host wrappers/build helpers retain original names. SDK/worktree
  paths are replaced by non-runnable placeholders in eight helpers. They are not
  current native recipes and cannot substitute for checksummed hosted inputs.
- The direct Dart import audit, EntryAbility patch and Java 17 helper probe are
  source fixtures only. The probe's old WSL recipe is superseded by cloud-only
  policy. No helper, harness or compiler ran here.
- Spring probe Java/XML source is kept. Its launch helper has local directory/JDK
  roots replaced. No dependency/classpath/output is bundled and no HTTP call ran.
- Three authored power helpers have device defaults removed and an explicit
  historical non-execution notice. Their generic device temporary paths describe
  code, not copied raw captures. `run_copy_scenario.ps1` can report an uncleared
  snackbar yet continue; `run_scenario.ps1` reports final screen/page booleans
  rather than enforcing every failure. Preserve these limitations rather than
  upgrading them into acceptance tools. Device automation remains unapproved.
- The authored `invalid-unverified/README.md` is retained because it rejects
  scenario/positive-control claims from unverified pages. It contains no account
  value, verification code, login input, raw UI payload or screenshot.
- Two direct acceptance notes are curated historical derivatives. They retain
  scope and the original runtime/device limits while omitting local paths,
  emulator identifiers and generated-output inventories. Their old test/build
  counts remain attributed reports, not current CI passes.

## Remaining decisions

All five core holds require explicit core-owner intent/equivalence disposition
before any feature-level reuse. All private originals remain held. Recovery
neither clears deletion nor requires a final core bump before migration.
Publication review, exact-tree security/content checks, any syntax checks,
source/target parity and clone handoff remain coordinator-owned GitHub gates.
