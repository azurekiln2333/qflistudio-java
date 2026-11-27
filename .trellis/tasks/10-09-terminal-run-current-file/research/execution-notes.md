## Plan review and baseline (2026-10-09)

The user requested the concrete terminal/Run behavior, authorized task creation, then explicitly directed the coordinator to open a right Herdr pane and direct pi. The final bounded plan was presented. The user replied that pi had recovered, resolving the remaining provider issue; continue within the originally requested scope. No additional feature decisions remain.

Before implementation: `flutter test --no-pub test/java_app_test.dart` passed all 14 tests. File snapshots in research/baseline preserve the pre-existing edits to both shared-core files and the Java runner/test.

Implementation ownership: pi-terminal owns shared core terminal_pane.dart, editor_page.dart and focused new shared-core tests. The main coordinator owns Java runner titles/test updates, task/spec artifacts and final validation. Neither side may revert or commit unrelated baseline changes.

## Implementation handoff and checks

Pi DeepSeek wrote the initial changes in both shared editor files. Java title updates and the real Main -> Main2 -> Main regression were delegated to java_titles; its 15 java_app_test tests, changed-file analysis/format and whitespace checks passed.

For the remaining work, pi-terminal exclusively owns terminal_pane.dart visual cleanup. The independent trellis-check agent terminal_check exclusively owns editor_page.dart accessibility/default-profile fixes and the two focused shared-core widget suites. The coordinator owns task/spec records and the rendering harness, then coordinates full-scope verification. All agents are instructed to preserve the pre-task snapshots and unrelated work and not commit.

After the original pi session repeatedly returned HTTP 502 without applying the visual cleanup, the coordinator started a fresh session in the same right pane using /new and the same deepseek-v4.1-flash model. The old pi session is retained; all saved code stays in place. The new brief is bounded to four visual/online-status fixes and references the existing task contract. No additional planning approval is required or requested.

## Final acceptance and ownership

After the user explicitly restated that pi should execute while the main session coordinates, the coordinator reopened pi in the existing right pane and delegated all remaining source/test fixes and checks. Pi completed 22 focused widget tests, targeted analysis/formatting and five rendered screenshots. The coordinator inspected all final PNGs and the actual test cleanup code; no diagnostic cleanup tolerance remains. Java full verification remains 20 passing tests and clean lib/test analysis.

The Python coordinator at wA:p1 explicitly confirmed that the Java window owns the four shared core editor/terminal files; Python only owns its runner/tests and compatibility acceptance. The Python window independently reported that the existing continuous-terminal and gesture implementation meets its requirements. No Python code was touched here.

The user also requested 10 retries for Codex and pi. Both global settings were updated with backups and rechecked; pi reloaded/restarted and its 3/10 retry indicator demonstrated the new agent-level limit. See retry-settings.md.

The final code is verified in the shared working tree. Commit scope is pending Phase 3.4: Java's two-file delta applies to HEAD, while the core task delta depends on earlier uncommitted changes. No index staging, commit, push, archive or journal auto-commit has been performed.
