# Java editor debugger provider

## 1. Scope / Trigger

Use when changing `JavaStudioDebugger`, the JDI metadata consumed by it, profile
registration, or the editor acceptance harness. C owns the shared debugger UI and
contract. The direct Java tools debugger remains a separate saved-source route.

## 2. Signatures

`JavaStudioDebugger implements StudioDebugger` imports the actual types from
`package:qfli_studio_core/services/debug_session.dart`. It exposes `displayName`,
`capabilities`, `supportsLanguage` and `Future<DebugSession> launch(request)`.
`javaProfile.debugger` registers this product provider.

The raw `JavaDebugger` supports source-file breakpoints alongside existing binary
class breakpoints. Its source index comes from compiled class metadata, not a
filename-to-class guess. `JavaDebugSession` exposes full thread/stack/variable
snapshots, atomic breakpoint replacement and nullable real target exit status.

The raw `JavaDebugger` constructor accepts optional named
`scratchDirectoryDeleter` with type
`Future<void> Function(Directory directory)?` and default `null`.

## 3. Contracts

- Launch validates the one canonical physical project root and every captured
  document, entry, breakpoint and local JAR before executing user code. Reject
  aliases, escapes, duplicate identities, invalid UTF-16/revisions and unsupported
  documents. The debugger currently requires existing physical source files;
  diagnostics separately permit new unsaved sources beneath an owned parent.
- Freeze exact Java source text, including CRLF and unsaved changes. Compile the
  frozen set in scratch, without saving editor files. Never ignore a non-Java
  captured document while claiming snapshot support; reject it usefully.
- Current capabilities: pause, all three steps, stop-on-entry, document snapshots,
  stack/locals and live output. Complete breakpoint replacement is **paused only**.
  Reject running replacement and stale/foreign tokens before transport dispatch.
- Source breakpoints use actual class-file SourceFile/package/line information,
  including nested and secondary top-level classes. Verified locations must come
  from JDI. External or ambiguous source frames have no navigable location.
- Publish immutable full replacement snapshots; increment revision for output
  changes too. Pause generations identify actual observed stops. Copy locals for
  every exposed frame or provide `localsUnavailableReason`.
- Bounds: 2,000 sources / 16 MiB, 200 breakpoints, 64 threads, 32 frames, 64 locals
  per frame / 200 total, 1,024 UTF-16 units per displayed value, 4,096 per message,
  and a Unicode-safe rolling 64 Ki-unit output tail per stream. Expose truncation.
  String inspection reads bounded JDK backing storage and never invokes target
  methods; unknown layouts/invalid text are unavailable. Object fields are not
  implied by a reference identity display.
- Keep target stdout/stderr separate from helper console diagnostics. Do not
  append cumulative shared snapshots as output deltas.
- Return a starting session before compilation/attach. Stop bypasses inspection
  queues and remains available during startup. Terminal snapshots, `done`, `stop`
  and `dispose` wait for actual worker exit and scratch cleanup; an absent target
  exit code remains null.
- A failed worker cancellation or scratch deletion keeps `done` and the resource
  owner pending, publishes stopping/error and clears only the failed stop Future
  so it can be retried. Keep on-page Stop retry usable. Normal Back must await
  successful cleanup and retain the page/session if cleanup fails; forced app
  teardown is a distinct boundary and cannot supply an interactive retry owner.
- A worker returned after Stop begins retains a joined owner for both stream
  drains across failed cancellation. Stop awaits actual exit and both settled
  drains before deleting scratch or completing `done`; one stream failure is
  reported without bypassing the other stream's EOF or poisoning cleanup retry.
- `scratchDirectoryDeleter` receives only the session-owned scratch directory
  after workers exit and streams settle. Null uses recursive deletion. Always
  verify directory absence after deletion, even when an injected deleter returns
  successfully. A remaining directory is a cleanup failure, not a terminal
  session; preserve ownership, clear the failed stop Future, and allow another
  Stop/dispose attempt.

## 4. Validation & Error Matrix

| Input / state | Required result |
| --- | --- |
| Non-Java language or captured document | Reject before user execution |
| Foreign path, symlink, duplicate identity | Reject before worker launch |
| Dirty Java multi-file sources | Compile exact capture; saved bytes unchanged |
| Secondary/nested class line | Actual source identity and executable line |
| Missing line information | Pending/rejected/unavailable, never guessed verified |
| Running breakpoint replacement | Reject without changing active set |
| Stale token / unknown thread | Reject without backend command |
| Missing locals / unsupported String layout | Explicit unavailable reason |
| Stop during startup / running / pause | Stop actual children and await cleanup |
| Worker cancel or scratch deletion fails | Retain stopping/ownership, report error, expose a retry |
| Scratch deleter returns with directory still present | Fail cleanup verification; keep `done` pending and the same owner retryable |
| Failure before target starts | Failed with useful message and null exit code |

## 5. Good / Base / Bad Cases

Good: dirty CRLF sources contain a secondary class and a nested class; both stop
at real source-file breakpoints while saved invalid source bytes remain unchanged.
Base: ordinary main produces live output and terminates with its real exit code.
Bad: deriving `Main$Nested` solely from a filename, treating a helper disconnect
as cleanup, or showing empty locals when inspection did not succeed.

## 6. Tests Required

Run actual-JDK adapter and legacy direct-page/backend regressions on
GitHub-hosted runners only. Cover dirty
Unicode multi-file sources, source identity, stop-on-entry, all steps, tokens,
atomic replacement, unavailable/truncated values, live output revisions and stop
during compile/running/paused. The final helper must also compile/run on Java17.

Inject cleanup failures only through `JavaDebugger.scratchDirectoryDeleter`, not
broad `IOOverrides`. Keep physical project/root checks and a real packaged-source
JVM session intact. Fail deletion three times: automatic cleanup, Stop, then
dispose. Each failure must retain scratch, stopping state and pending `done`;
assert no terminal state, pause token, frames or published exit code. The fourth
attempt must remove scratch and complete `done`, preserving the cleanup error as
a failed terminal state with actual exit code `0` and stdout `exited`. Verify
attempt counts and idempotent Stop/dispose after success. Also cover a deleter
that returns without deleting: directory verification must fail and keep cleanup
retryable. Never replace real project-directory identity with a fake to make
this regression pass.

`tools/java_studio_debug_smoke.dart` is reused by host and runtime acceptance.
Its host success cannot establish `studioDebuggerDeviceGatePassed`. New helper,
adapter and native-route changes require a newly built, source-bound OHOS run;
old backend-only reports retain their original scope. Device and heavy host work
must use an authorized GitHub-hosted route under the cloud-only policy. Do
not start local JVM/device/emulator probes. If no route exists, leave the
corresponding gate open; historical device reports do not refresh it.

Both runtime-acceptance smoke calls have a report deadline. A timeout does not
cancel their underlying futures: record `cleanupConfirmed:false`, retain the
work directory and fail the gate. The driver must stop the owning app before
removing retained work. Never use the outer catch as permission to delete an
unconfirmed worker's scratch tree.

## 7. Wrong vs Correct

Wrong: advertise dirty-buffer support but silently use saved text for unsupported
captures; expose terminal state as soon as stop is requested. Correct: reject
unsupported captures and hold stopping until actual process/resource cleanup.
Wrong: treat a successful deleter Future as cleanup confirmation, or override all
filesystem calls to inject one deletion failure. Correct: inject only the scratch
deleter, verify removal, and retain the real filesystem and retry owner.
