# Java native and diagnostics final source review — 2026-10-23

## Scope and evidence boundary

Reviewer: dispatched `trellis-check`, assigned Java diagnostics, native offline
entry, runtime acceptance and `build_ohos_audit.ps1` only. Read the injected full
hook artifact, `check.jsonl` references, PRD, design and implementation ledger.
No common-core, debugger backend/adapter/page, shared index or Git staging edits.
No Flutter/Dart/JDK/WSL/build/device command was started by this reviewer: Java
has not received the explicit serialized host or device window.

## Findings fixed

1. `lib/java_diagnostics.dart`: `_activeChecks` previously indexed normalized
   path spelling while accepted Windows project identities are case-insensitive.
   Requests for the same physical root using different casing could keep the
   previous compilation alive. The key now uses the existing `_pathIdentity`
   function both for cancellation and identity-checked removal. Project paths
   and diagnostic source mappings retain their actual spelling.
   `test/java_diagnostics_test.dart` now has controlled-process cases for both
   ordinary replacement and Windows case-alias replacement. They require actual
   cancellation of the first check, an unavailable second toolchain result,
   untouched saved source and an empty scratch directory. The controlled runner
   is explicitly released even when an assertion/deadline fails.

2. `tools/java_runtime_acceptance.dart`: the new studio debugger smoke previously
   had neither a deadline nor a cleanup-error boundary. An exception from its
   `dispose()`/scratch cleanup reached the outer catch while `cleanupSafe` stayed
   true, allowing deletion of the work tree without confirmed worker cleanup.
   It now uses `debuggerTimeout`; any smoke/deadline/cleanup exception records a
   failed `studioDebugger` section with `cleanupConfirmed: false`, sets
   `cleanupSafe: false` and retains the work directory. The note tells the driver
   to stop the app before removing retained work. A deadline does not claim to
   cancel the underlying smoke future.

## Reviewed paths and behavior

- The public analyzer rejects unsupported active language/extension, invalid or
  aliased physical roots, foreign captures, duplicate identities, invalid UTF-16
  or revisions, and a missing/stale active capture before javac. The raw analyzer
  reports no Java sources as unavailable. It overlays dirty Java text by platform
  identity while preserving saved javac filename spelling, copies local JARs,
  uses `-proc:none`, and obtains UTF-16 positions from JSR-199. Source-level errors
  remain successful analysis; unavailable/tool failures cannot become clean.
- `test/java_diagnostics_controller_test.dart` uses real `EditorController`,
  `EditorAnalysisController` and `EditorProblemsBar` for README-active projects,
  both with and without Java sources. Its assertions require unavailable state
  and zero compiler calls. These are authored, still pending execution.
- Actual `EntryAbility.ets` handlers reject `openAgreement`, `openUrl` and Huawei
  `login` with `OFFLINE_ONLY`; Account Kit and browser/router execution are absent
  from that entry. Startup progress, picker/share, plugins and Java bridge remain
  wired. Only `pages/Index` is registered. The handler-double test is behavioral
  host coverage; its historical 4/4 result is not an ArkTS or target-runtime pass.
- Native acceptance calls nothing on a host or without a valid source binding.
  It requires actual PlatformException `OFFLINE_ONLY` envelopes, probes both URL
  methods with an empty URL, and dispatches login only after both refusals pass.
  A success-shaped map, missing method, unrelated platform error or timeout fails.
- The audit builder captures EntryAbility/route/module hashes only for the exact
  runtime-acceptance target, supplies the source binding defines, and rechecks
  native inputs after building. It requires a fresh signed-output HAP, inspects
  x86_64 ELF inputs and packaged JDK asset hashes, then restores the profile and
  process environment. The external driver must install that exact reported HAP
  and correlate the build/runtime reports. Defines alone attest no native bytes.

## Verification and outstanding gates

- `git diff --check` over assigned tracked paths: **PASS** (exit 0; only the
  repository's expected LF-to-CRLF notices).
- Lint/type-check: **NOT RUN**, explicit serial host slot pending.
- Dart/Flutter provider, controller and runtime tests: **NOT RUN** in this review.
  Format the touched Dart files, then execute focused and full owner gates.
- The runtime smoke failure/retained-directory branch is source-reviewed; a
  controlled smoke cleanup-failure regression is still recommended before
  treating that branch as runtime-verified. No production/test-only public API
  was added merely to inject a smoke implementation during this narrow review.
- Root owns the separately scheduled Node handler and PowerShell parser checks;
  record their actual current results alongside this report when available.
- ArkTS/HAP compilation, fresh source-bound OHOS adapter/native-route execution,
  normal-main restoration and physical ARM64 evidence remain open. Historical
  backend-only device results do not close the new gates.
- Spec sync recommendation for root: document the case-insensitive cancellation
  identity and the acceptance cleanup-failure/deadline retention rule in the
  existing Java analysis/editor-debugger contracts. No spec file was changed by
  this reviewer outside its assigned ownership.

The current task remains in progress. This source review does not constitute a
final lint, test, package or device approval.
