# Java diagnostic controller fixture correction — 2026-10-24

## Scope and observed failure

Owned files were limited to `test/java_diagnostics_controller_test.dart` and,
only if a useful regression was possible without production seams,
`test/java_runtime_acceptance_test.dart`. No product or common-core file changed.
The actual bounded run in `java-focused-20261023T223104Z/command-0.log` reached
46 passing tests and two failures. Both new README cases expected `pending` to
be false after `pumpWidget` followed by `pump()` without elapsed fake time.

## Change

`EditorAnalysisController` schedules its dispatch with `Timer(debounce, ...)`,
even when debounce is `Duration.zero`. A pump with no duration flushes
microtasks but does not advance the fake clock to execute that timer. The
fixture now asserts the real pending/checking state, then advances one
millisecond past the zero-duration debounce. It retains every original
assertion: analysis is unavailable, not checked/clean, no problems, the actual
`.java` reason is displayed, and no compiler call is made. Both projects with
and without another Java source use the same corrected sequence.

This follows the actual core `test/editor_analysis_test.dart` pattern of
advancing beyond the debounce before inspecting the result. The README provider
guard returns before filesystem awaits, so an additional real-I/O poll is not
needed for this dispatch.

## Acceptance cleanup regression assessment

No change was made to `test/java_runtime_acceptance_test.dart`. The existing
acceptance function injects the diagnostics runner but invokes both real smoke
functions directly. Forcing a zero smoke deadline leaves those underlying
futures running without a cancellation/terminal handle, so a test that deletes
its fixture immediately would itself violate the cleanup contract. Adding a
test-only production smoke override or mirroring the branch in a helper would
not be a useful narrow regression. The newly reviewed retention branch remains
source-reviewed and requires a separately designed controlled smoke/cleanup
test before being claimed as runtime-verified.

## Verification and remaining gate

- Read actual controller/provider implementations and existing core timer tests.
- Read the SDK automated test binding: it calls `elapse(duration)` only when a
  duration is supplied to `pump`, confirming the missing timer dispatch.
- Targeted trailing-whitespace/final-newline check for this untracked test: PASS.
  `git diff --check` does not inspect untracked files, so it is not claimed as
  coverage of the new file.
- Dart format, Flutter tests, JDK and builds: NOT RUN; explicit host grant pending.
- Root must rerun both actual README integration cases and retain their result.
