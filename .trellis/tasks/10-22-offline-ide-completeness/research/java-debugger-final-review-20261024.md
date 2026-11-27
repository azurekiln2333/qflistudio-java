# Java debugger lifecycle review — 2026-10-24

Reviewer: `java_debugger_resume_check` (`trellis-check`). Active umbrella remains
`10-22-offline-ide-completeness`; no cross-product or device gate is closed here.

## Fixed in source

1. Desktop process cancellation cached its first failed Future permanently.
   `lib/src/java_process_cancellation.dart` now shares in-flight/successful
   cancellation, resets failures for retry, and requires the owned process's
   actual exit result with the existing five-second bound. `lib/java_runner.dart`
   retains its Windows taskkill/root-kill behavior and delegates cancellation
   lifetime to that internal helper. Three controlled-process regressions cover
   failed termination requests, concurrent callers, and timeout followed by a
   later actual worker exit.

2. The adapter regression in `test/java_studio_debugger_test.dart` controls a
   compiler worker whose first cancellation fails and whose second cancellation
   only acknowledges the request. It checks that stopping, ownership, and scratch
   persist until actual worker exit and stream closure, then checks terminal
   failure retains the original cleanup failure and no invented target exit.
   Existing raw/backend and adapter retry changes were preserved.

3. Ordinary Back on `JavaDebuggerPage` previously disposed the page immediately,
   including when session cleanup failed. `PopScope` now retains the page and
   session owner while active, shares one current stop attempt with the Stop
   button, and waits for both stop and actual session done before navigation.
   A failed attempt exposes the existing stop retry. Duplicate Back requests do
   not issue duplicate stop attempts. A page with no session navigates normally.
   Real pushed-route regressions cover no-active Back, first-stop failure,
   deferred acknowledgement, and separately deferred actual completion.

4. `OhosJdkProcess._monitor` previously swallowed failed cleanup, unconditionally
   marked an unconfirmed native child stopped, permanently failed `exitCode`, and
   removed its output directory. Later `cancel()` could not retry the child.
   The internal transport now retains its PID, file handles, streams, directory,
   and pending exit until native poll confirms an actual terminal status and local
   cleanup succeeds. Failed cancellation/monitor Futures reset for retry;
   cancellation waits are bounded to five seconds. The first monitor/cleanup
   failure is preserved exactly once as a stderr stream error. On recovery,
   `exitCode` returns the actual native status, rather than a fabricated status or
   a permanently cached transport error. Explicit failed cleanup still throws to
   the cancel caller. A confirmed native exit is retained across local cleanup
   retries without another native kill/poll.

5. Mock-channel transport regressions cover failed native cancel and cleanup poll,
   a subsequent explicit failed cancel, concurrent retry sharing, acknowledgement
   without exit, actual native status 137, preserved output/original stream error,
   and retained/deleted scratch. A separate real-filesystem deletion fault test
   retains status 23 until local cleanup succeeds, with one native poll and no
   native cancellation after reaping. Raw debugger stream result Futures now have
   immediate error observers while waiting for actual process exit; later awaits
   still propagate their errors. The parent owns the equivalent diagnostics and
   mobile-JDK listeners.

## Child source scope

- `lib/src/java_process_cancellation.dart` (new)
- `lib/java_runner.dart`
- `lib/java_debugger.dart` (immediate stream-Future observers; preserve parent changes)
- `lib/java_debugger_page.dart`
- `lib/ohos_jdk_process.dart`
- `test/java_process_cancellation_test.dart` (new)
- `test/java_studio_debugger_test.dart` (controlled cancellation regression/helper)
- `test/java_debugger_page_test.dart`
- `test/ohos_jdk_process_test.dart`

No common-core, native bridge, SDK, device, staging, or commit changes were made.
Source freeze was sent to the parent after the above edits. The parent may format
and validate these files in its next explicit serial host window.

## Remaining boundaries and recommendations

- A forced ancestor/root unmount cannot preserve a disposed page's retry UI. The
  existing dispose fallback still requests best-effort backend stop. Ordinary
  user Back now waits for actual cleanup. Applications that forcibly remove the
  root while cleanup fails need an owner above the removed subtree; that is not
  claimed by this direct-page fix.
- Sync `.trellis/spec/backend/java-analysis-debug.md` to describe normal-Back
  ownership retention and the forced-unmount boundary. Sync `mobile-jdk.md` to
  describe confirmed-native-status exit semantics, original transport stream
  errors, and retryable local cleanup. These docs are left to the parent so its
  current spec edits are not overwritten.
- Run formatting, analysis, and tests on the frozen current bytes. Start with
  `test/java_process_cancellation_test.dart`, `test/ohos_jdk_process_test.dart`,
  and `test/java_debugger_page_test.dart`. Then include the real-JDK raw debugger,
  studio adapter, and direct-page JVM regressions in an agreed host window.
- New transport/provider/UI bytes still require a new source-bound OHOS run.
  Historical Java235, helper19, and earlier device reports do not validate them.

## Verification at handoff

- `git diff --check` on the owned tracked paths: pass (line-ending notices only).
- Formatting/lint/type-check: not run by this child; no current SDK grant.
- New and affected tests: authored, not run by this child.
- SDK/JDK/Flutter/Dart/WSL/build/device processes launched by this child: none.
  Python329 was a historical consumed/released grant; no old window was reused.
  The parent coordinates the next current host grant and terminal/release.

This is a source-review handoff, not a passing quality gate or device acceptance.
