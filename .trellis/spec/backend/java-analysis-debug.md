# Java analysis and local debugging

## 1. Scope / Trigger

Apply when changing `java_diagnostics.dart`, `java_debugger.dart`, runner process
transport, or their Java-only tools page. Common editor scheduling, Problems,
underline rendering and stale-snapshot checks belong to shared core.

## 2. Signatures

`JavaDiagnosticAnalyzer implements CodeAnalyzer` and exposes
`Future<CodeAnalysisResult> analyze(CodeAnalysisRequest request)`. Import the
frozen types from `package:qfli_studio_core/services/code_analysis.dart`.

`JavaDebugger.launch({required String projectPath, required String entryFile,
Map<String,String> unsavedBuffers = const {}, List<JavaBreakpoint> breakpoints
= const [], List<String> arguments = const []})` returns `JavaDebugSession`
immediately. A session exposes `ready`, `done`, `events`, `vmInfo`,
`setBreakpoint`, `removeBreakpoint`, `pause`, `resume`, `stepInto`, `stepOver`,
`stepOut`, `variables({frame = 0})`, `stackTrace`, `terminate`, and idempotent
`stop`. A breakpoint contains stable `id`, binary `className`, and one-based
`line`.

## 3. Contracts

- Analyze exact UTF-16 dirty document text, including CRLF, in an isolated copy
  of the project. Map diagnostics back to absolute owned source paths with
  half-open `startOffset`/`endOffset`. Use the trusted JSR-199 helper to obtain
  javac offsets; do not infer offsets from display columns.
- Compile with Java 17 compatibility and `-proc:none`. Analysis never invokes
  user main, annotation processors, remote resolution or writes user sources.
  Preserve local lib/libs JAR support. A new check cancels the previous check
  for the same root.
- Source errors are completed analysis with diagnostics. Infrastructure,
  cancellation, timeout and unreadable-JAR failures must provide a nonnull
  `unavailableReason`; an empty diagnostic list alone cannot mean success.
- The shared adapter must validate Java language/active extension, physical root
  ownership, unique document identities and the active snapshot's exact revision
  before compiling. An unsupported README is unavailable even when other Java
  sources compile cleanly. An empty raw Java-source set is also unavailable.
  Preserve saved filename casing when applying case-insensitive Windows captures.
  Cancellation also keys the physical root by that same Windows-insensitive
  identity, so changing only its spelling cannot create a second live check.
- Debugging intentionally runs a saved or supplied snapshot. JDI helper and
  target use the same bounded runner/native bridge. Bind only loopback with an
  ephemeral listener; use atomic ordered command files on OHOS, whose stdin is
  EOF. Never advertise external attach or network access.
- Variable inspection reads primitive/String values or reference identity;
  never invoke user `toString`. Stop remains available during compile/attach,
  cancels owned processes, drains bounded output, then removes temporary state.
- The trusted helper maps compiled classes to sources with actual class-file
  `SourceFile` and line metadata. For package names, reconstruct the javac AST
  from identifier and member-select nodes; do not use
  `CompilationUnitTree.getPackageName().toString()`, which escapes non-ASCII
  identifiers even though binary class names retain them. Match classes by the
  reconstructed binary package plus `SourceFile`. Preserve the empty package
  and reject ambiguous keys or invalid package trees instead of guessing. The
  direct Java debugger page uses saved project files and says so explicitly. It
  does not claim access to editor dirty buffers. Only controls supported by the
  actual session state are actionable. Normal Back awaits successful Stop and
  actual `done`, keeping the route available to retry after failure. Forced
  ancestor teardown requests best-effort Stop; it cannot retain interactive UI.
- Desktop process cancellation shares one in-flight Future and a successful
  terminal result. Reset its cache after failure: a timed-out or failed request
  must permit another Stop against the same owned worker. Await its actual exit
  after the termination request; acknowledgement alone cannot release scratch.
- Compiler cancellation retains its snapshot until actual exit and stream
  drainage. A late-started compiler uses the same cleanup owner. Failed cancel
  attempts retry after 100 ms, with one attempt in flight; disposing completed
  analysis cancels the retry timer. Never let a failed cancel unwind into
  snapshot deletion while its process still runs.
- Observe stdout/stderr collection Futures immediately with `.ignore()` when
  awaiting exit first, then await those original Futures to propagate transport
  failures after real exit. This prevents early unhandled errors without turning
  failed transport into clean diagnostics.
- Join both stdout/stderr collectors without eager error completion after actual
  exit. A failure in one pipe must not skip waiting for the other pipe before
  deleting its snapshot. The debugger also retains both drains for a worker
  returned after Stop begins: failed cancellation must not lose those Futures,
  and a retry waits for their settled drainage before terminal publication.

## 4. Validation & Error Matrix

| Condition | Required behavior |
| --- | --- |
| Dirty path outside root | Unavailable/failure, no source write |
| javac source error | Diagnostic on exact submitted buffer |
| Missing/broken JDK or helper | Unavailable with actual reason |
| Non-Java active file, missing/stale active snapshot | Unavailable before javac; never checked/clean |
| Compiler timeout/output/source budget | Cancel owned check and report failure |
| Invalid package tree or duplicate `(package, SourceFile)` identity | Fail source indexing explicitly; never guess a class-to-source mapping |
| Unicode package source and matching class file | Preserve javac identifier spelling so entry lookup and source breakpoints resolve |
| Scratch deleter returns but leaves its directory | Keep cleanup unconfirmed, report failure, retain `done` and ownership for retry |
| Unsupported JDI or attach failure | Actual error, no fake paused/clean state |
| Stop during startup | Cancel late-started owned children too |
| Descendant retains pipe after root exit | Bounded post-exit drainage |
| Consumer pauses stream | Preserve buffered bytes within drain deadline |
| Cancellation fails, or worker exits after an earlier timeout | Keep ownership; retry the same worker; never reuse a permanently failed Future |
| Compiler starts after cancellation; first native cancel fails | Keep snapshot and exit wait, retry owned cleanup, then report cancelled |

## 5. Good/Base/Bad Cases

Good: an unsaved CRLF buffer after an emoji produces a javac UTF-16 range while
saved bytes stay unchanged. Good: a real breakpoint stops before a statement,
locals change after stepping, continue produces actual stdout and exit status.
Base: clean compilation returns empty diagnostics and no unavailable reason.
Bad: no compiler or no JDI is reported as success from packaged filenames.

## 6. Tests Required

Run diagnostics and debugger tests on GitHub-hosted runners against a real
JDK; test dirty
multi-file snapshots, Unicode offsets, cancellation, limits and no execution.
Run the real-JVM widget route test for breakpoint/locals/step/output and source
preservation. Keep a Unicode-package case executable end to end: a package such as
`示例` must resolve the entry class, bind a real source breakpoint, report the
Unicode binary class/source location, expose stack and locals, step, and finish
with actual output and cleanup. Also cover duplicate `(package, SourceFile)` keys
and an invalid package tree without fallback guessing. Unit/UI passes do not prove
OHOS. The in-app runtime acceptance target remains required for each ABI, but do
not start a local device/emulator probe or build. Keep that gate open until an
authorized GitHub-hosted route produces the source-bound evidence. Keep raw reports
off the workstation.
Exercise the unsupported README through real `EditorController.openPath` and
`EditorAnalysisController`; Problems must show unavailable and never clean.
Advance the widget fake clock beyond the analysis debounce before asserting its
completed state; a bare pump is not evidence that a timer-dispatched check ran.
The controlled cancellation regression must prove concurrent deduplication,
failure-to-retry and a later real exit after the first timeout.
Separately gate actual exit and both pipe EOFs. Cover a stdout failure with
stderr still pending, and a late native start whose first cancellation fails;
snapshot/terminal ownership must remain until both stream collectors settle.
Inject scratch deletion through `JavaDebugger.scratchDirectoryDeleter`, not broad
`IOOverrides`: exercise real project-directory checks and a real JVM session,
make the first three deletions fail and the fourth succeed, and assert that each
failed retry leaves the session stopping, `done` pending, and scratch present.
Assert that the project remains a real directory, the successful retry confirms
scratch removal, and the terminal result preserves the actual exit code and output.
Also make the injected deleter return while leaving scratch present; cleanup must
still fail verification and remain retryable. Preserve these assertions when
refactoring the regression harness.

The native standalone `EntryAbility` rejects `openAgreement`, `openUrl` and Huawei
`login` with `OFFLINE_ONLY` before external actions. Preserve startup progress,
picker/share and the Java bridge. The old remote Agreement page is not registered.
Test the actual handlers with host stubs and compile/package them separately.
JDI uses loopback sockets; the retained INTERNET permission is not a claim that
arbitrary user-authored Java programs are network-sandboxed.

## 7. Wrong vs Correct

Wrong: parse javac's tab-expanded column as a Dart string index, or return clean
when the compiler could not start. Correct: use compiler source offsets and
separate unavailable results. Wrong: keep a backend-only debugger and claim the
feature is accessible. Correct: wire a direct tools card to real session actions
and verify it through the user interface and actual target runtime.
