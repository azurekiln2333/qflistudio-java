# Java lifecycle final source review — October 24, 2026

Scope: read-only review of pending Java runtime/debugger/diagnostics lifecycle
changes. Product, core, runner and Git index were not edited. No SDK, JDK,
Flutter, WSL, device, lint, type-check or test process was started. This is source
evidence only; it does not replace the parent's accepted integration window.

Read the task PRD/design/implementation plan, injected check context and relevant
mobile-JDK, analysis/debugger, editor-debugger and retained-editor contracts.

## Findings (fixed)

None. The parent explicitly froze product source for an imminent host window
and limited this review to a research artifact.

## Findings (not fixed)

### P2: Retain late-start stream drainage across cancellation failure

- `lib/java_debugger.dart:354` creates stdout/stderr drain Futures as local
  variables in `_start`'s late-stop branch. The Futures are observed immediately,
  but their awaited join is after `process.cancel()` at line 358.
- If that first cancellation fails, `_start` throws before the join. The child
  remains in `_processes`, and `_initialize` catches the error while stopping.
  The later Stop retry correctly cancels the same child and waits for its actual
  exit (`:969..994`), but it has no reference to these two drain Futures.
- This child never reached `_compile` or `_watch`, so `_targetDone` and
  `_helperDone` cannot supply the missing wait. `_stop` can therefore delete its
  scratch directory (`:1007`) and complete `done` (`:1024`) after actual exit but
  while either drain remains pending. Production desktop pipes allow a bounded
  post-exit drain, so actual exit and stream EOF are deliberately distinct.
- Existing controlled cancellation coverage returns the process before Stop
  and closes both streams with exit; it does not test this delayed-start path
  with independently gated stream completion.
- Minimal fix: retain a joined drain Future per late-started process until the
  cleanup owner has awaited it. Join both streams without early completion on
  one stream failure; observe it immediately, and wait for its settled drainage
  in Stop before scratch deletion and terminal publication. Preserve the failed
  cancellation error and retry ownership. Add a regression that delays native
  start, fails first cancel, acknowledges retry, publishes actual exit while
  holding stream EOF, and proves scratch/done remain owned until EOF.

### P2: A failed stdout collection skips the stderr drain wait in analysis

- `lib/java_diagnostics.dart:485..490` starts and observes both collection
  Futures, which prevents early unhandled errors.
- `_run` then awaits actual exit, stdout and stderr sequentially (`:496..498`).
  If stdout fails, control never awaits stderr. The outer analysis cleanup can
  remove its snapshot after process exit while stderr still drains. An immediate
  `.ignore()` observer consumes an error but does not wait for stream completion.
- This does not fabricate a live-child exit or a clean analysis result; actual
  exit is already awaited and the source/transport error remains reported. It
  nevertheless violates the explicit both-pipe-drain-before-cleanup contract.
- Existing early-transport test fails stderr with an empty stdout and closes the
  stderr stream before awaiting the result, so it cannot expose this ordering.
- Minimal fix: await both collection Futures with `Future.wait` using its normal
  non-eager error behavior before leaving `_run`, while retaining immediate
  error observation and actual-exit ownership. Add a stdout-error regression
  whose stderr EOF is separately gated, asserting the snapshot persists until
  that EOF and the original failure is still returned.

## Other reviewed paths

- Desktop cancellation shares an in-flight/success Future and clears a failed
  Future; termination request and actual exit remain separate waits.
- OHOS monitor/cancel/poll and known-native-exit local-delete failure preserve
  owned streams/scratch/status and permit explicit retry without inventing exit.
- Direct debugger normal Back waits for Stop plus `done`, retains interactive
  retry after failure and distinguishes forced ancestor disposal.
- `_AnalysisControl` retries failed compiler cancellation with one attempt in
  flight, including a compiler returned after cancellation; snapshot cleanup
  remains after actual process exit in the reviewed normal/retry paths.
- Shared debugger preparation captures exact Java dirty texts, rejects invalid
  document/path aliases and maps source locations only to the captured root.
  Shared Stop bypasses the inspection queue; terminal publication follows raw
  `done` and pending event/transport completion.

No additional verified blockers were found in these reviewed paths. This does
not assert that all product behavior or the complete source diff was tested.

## Verification

- Lint: UNRUN under the read-only/no-SDK dispatch boundary.
- Type-check: UNRUN under the same boundary.
- Tests: UNRUN under the same boundary.
- Source review: completed; both findings above remain source-only and unfixed.

Reviewed SHA-256 identities:

| Source | SHA-256 |
| --- | --- |
| `lib/java_debugger.dart` | `9d9e4b4b24dbfb59d0312e09c2d0522db3dc83a28f07d413105e25accf0d7e29` |
| `lib/java_diagnostics.dart` | `7d58f49be53a7a5fd4bc33c321964d4a9091b4622c6f9c538dd085133695847b` |
| `lib/java_studio_debugger.dart` | `86a90674f7fe9d62808b62c3d5a5a06437a289c253013c892754367289fb247b` |
| `lib/java_debugger_page.dart` | `ea4d093860b92ed57f6c2c82fdc83460e6763c97081d6c5dc4e06dfe0de4de97` |
| `lib/ohos_jdk_process.dart` | `f2b83c6cb3665474a7dac436cac59f1b1e55128b334fb3b4002fb5d5bd489ae4` |
| `lib/src/java_process_cancellation.dart` | `5fd097b76a333c4c3be438c54b0feaa5e2235a2079cdee9586f4f011f4e636c6` |

## Authorized repair after terminal window 516

Parent explicitly authorized Java-only source fixes after the integration window
ended terminal/empty with no drift. Both findings above are now source-fixed:

- Retain the late-start worker's joined drainage across a failed cancellation;
  report the actual cancellation/stream error, and have Stop wait for actual exit
  plus both settled drains before scratch deletion. A settled stream failure
  does not permanently poison a later cancellation/cleanup retry.
- Join both analyzer collectors non-eagerly after actual exit, preserving the
  first collection failure while awaiting the other collector. The same
  sequential-await pattern in raw debugger compilation was repaired as well.
- Added three separately gated regressions: analyzer stdout error with stderr
  pending, raw compiler stdout error with stderr pending, and late native start
  with failed first cancellation plus separately released actual exit/stdout EOF/
  stderr EOF. All three new tests are **UNRUN**.
- Repaired the parent's actual analysis findings in the owned debugger fixture:
  interpolation instead of String addition, a `final` IOOverrides subclass and
  the actual `Future<FileSystemEntity>` delete return contract.
- Updated the two relevant existing backend contracts.

Scoped `git diff --check` passed and all six owned source/spec inputs decode as
strict UTF-8. No SDK, JDK, Flutter, WSL, device, lint, type-check or test process
ran, and no core/index/runner/workspace-test changes were made. Formatting and
actual analysis/tests remain the next fresh host gate's responsibility.

Exact source readiness identities are recorded in
`java-lifecycle-source-ready-20261024.json`, status
`SOURCE_READY_TESTS_UNRUN`. The original review identity table above describes
the pre-repair source and is intentionally retained as historical evidence.
