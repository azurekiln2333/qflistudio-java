# Java analysis boundaries and native offline entry (2026-10-23)

## Change and scope

The JSON family's read-only audit identified a real false-clean path: a README
could be the active editor document, Java discarded it, and an empty source set
returned successful analysis. The shared controller then rendered a clean status.
The repair is Java-owned; shared editor, Problems, workspace and grammar files
are unchanged.

`JavaDiagnosticAnalyzer.analyze` now rejects unsupported language/active extension,
noncanonical or physically aliased paths, foreign documents, duplicate capture
identities, invalid UTF-16/revisions, and a missing or stale active snapshot before
starting any compiler. Other supported owned open-file captures may be non-Java;
only Java text is compiled. New unsaved Java paths are accepted beneath an existing
physical owned ancestor. Raw `analyzeProject` also rejects empty Java source sets
with an unavailable reason, validates physical captures, and merges Windows path
identities before overlaying dirty text. Exact UTF-16/CRLF text, compile-only JSR199,
`-proc:none`, isolated scratch output and source preservation remain in place.

Native `EntryAbility` now returns `OFFLINE_ONLY` for `openAgreement`, `openUrl`,
and Huawei `login`, including direct method-channel calls which bypass Flutter UI.
Account Kit and browser/router execution have been removed from that entry point.
`main_pages.json` only registers `pages/Index`; the old AgreementReader source is
not deleted or rewritten. Startup progress, system share, picker delegation,
plugin registration and the Java bridge remain wired.

The existing `ohos.permission.INTERNET` permission is retained: Java JDI uses a
local `SocketListen` connector bound to `127.0.0.1` and an ephemeral port, and the
target JDWP argument explicitly connects to `127.0.0.1:<port>`. Removing the socket
permission would risk the previously verified offline debugger. This repair
blocks the product's remote platform/account routes; it does not claim to impose
a network security policy on arbitrary Java programs written by the user.

## Behavioral evidence

- `node --test test/native_entry_ability_test.cjs`: **4/4 PASS**, no skips. The
  harness transpiles the actual EntryAbility file, instantiates its exported
  class, configures its real channel handlers, and invokes them with OHOS API
  stubs. It verifies remote/account rejection without external actions; finite
  startup progress and invalid inputs; local share/picker/Java registration and
  launch colors; and removal of the remote page from the native route registry.
  This is host behavior coverage, not an ArkTS compiler or OHOS runtime claim.
- Negative control: the same harness was rerun with `git show HEAD:.../EntryAbility.ets`
  supplied in memory instead of the edited native source. It failed the remote
  route test (`undefined` response code versus required `OFFLINE_ONLY`) while
  the other three tests passed. No source file was replaced for this probe.
- Direct Dart formatter completed for the provider and regression sources.
- New real-provider regressions cover unsupported active files, wrong language,
  missing/stale/duplicate/invalid captures, physical links, raw empty projects,
  and real clean Java with another non-Java buffer. Existing real compiler
  regression still pins exact dirty Unicode error offsets. A Windows-specific
  real compiler regression covers duplicate case aliases and dirty overlays
  while retaining the saved Java filename casing required by javac.
- New shared-controller integration regressions open actual README files through
  `EditorController.openPath`, with and without another Java document, feed the
  actual Java provider into `EditorAnalysisController` and render
  `EditorProblemsBar`; unsupported state must remain unchecked and visibly
  unavailable, with zero compiler starts.

## Pending serialized checks

No Flutter, WSL, ArkTS build or device command has been started in this batch.
The host build/test slot is held by another coordinator; the Java root requested
an explicit bounded window. Once granted, run the focused diagnostics/controller
tests and scoped analysis, then update this evidence with actual results. Native
compilation remains a separate gate until its authorized build slot. No hdc,
daemon, emulator, signing or runtime-profile changes were made.
