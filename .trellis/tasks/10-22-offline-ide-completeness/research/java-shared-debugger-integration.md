# Java editor debugger integration

## Change boundary

The Java tools debugger already uses a real JDI backend and passed its own OHOS
acceptance. The new shared `StudioProfile.debugger` contract is not registered by
Java, so editor debugging still lacks a product provider. C owns the common
gutter, panels, controller, workspace and UI. Java changes only its backend,
product adapter, profile registration and corresponding tests/harness.

Use the real types in core `lib/services/debug_session.dart` (commit f8edb04),
and the normative `.trellis/spec/frontend/offline-debugger.md`. Do not change
core files or treat its in-flight UI as accepted. Preserve the direct tools page.

## Backend and adapter behavior

- Add `JavaStudioDebugger` in `lib/java_studio_debugger.dart`, register it in
  `lib/main.dart`, and reuse `JavaDebugger` rather than create another transport.
- Validate physical project ownership, every exact document snapshot, entry and
  breakpoint before execution. Reject unsupported documents and aliases instead
  of silently running disk content. Keep source files unchanged.
- Extend Java-owned JDI metadata where necessary: source-file breakpoint mapping
  for secondary/nested classes, real thread identity, actual verified locations,
  inspection bounds and output origin. Existing class breakpoints remain usable.
- Expose all supported pause/steps/stack/variables/live output. Breakpoint complete
  replacement must be atomic at the advertised capability. Paused replacement
  is acceptable if running replacement is explicitly rejected; never publish a
  partial replacement as success.
- Publish complete immutable revisioned snapshots with real per-pause tokens,
  copied frame locals or explicit unavailable reasons, bounded Unicode output and
  truthful truncation. Reject stale tokens and unknown threads before dispatch.
- Return the session promptly, keep Stop usable during startup, and publish a
  terminal state only after actual raw worker exit and scratch cleanup. Preserve
  failures and nullable target exit status.

## Validation

Meaningful actual-JDK tests cover dirty CRLF/Unicode multi-file programs, nested
and secondary source breakpoints, all supported steps and locals, root isolation,
path/document rejection, stale commands, atomic replacement, output revisions and
stop during startup/running/paused. Rerun existing backend/direct-tools regressions
and complete Java analysis/tests after integration. Extend the OHOS acceptance
harness for this adapter, but target execution requires a newly agreed window.
Prior Java target evidence remains valid only for its previously tested scope.

## Device and umbrella gates

Java released its device window at global119. Web released its subsequent window
to Lua121 at global163; exact target was disconnected at handoff. Java performs no
device command or takeover. Queue and all other products remain independent.
All-product curriculum/OHOS and common editor integration gates remain open.
