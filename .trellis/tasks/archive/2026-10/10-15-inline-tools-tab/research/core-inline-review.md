# Research: Core inline tools tab compatibility and tests

- Query: Review the existing four-file inline tools-tab implementation, preserve existing callers, and identify concrete compatibility or test fixes.
- Scope: internal
- Date: 2026-10-15

## Findings

### Files found

| Path | Responsibility |
| --- | --- |
| `D:/MyNewProjects/qfli_studio_core/lib/services/studio_profile.dart` | Optional product-level inline tools builder contract. |
| `D:/MyNewProjects/qfli_studio_core/lib/pages/quick_tools_page.dart` | `FunctionsTab` selects inline product content or its legacy terminal/content-tool list. |
| `D:/MyNewProjects/qfli_studio_core/lib/pages/home_page.dart` | Shared shell passes its existing project store and terminal navigation callback into the tools tab. |
| `D:/MyNewProjects/qfli_studio_core/test/studio_profile_test.dart` | Widget coverage for inline content, terminal callback, fallback content, and builder precedence. |
| `D:/MyNewProjects/qfli_sql/lib/sql_workbench_page.dart` | An external direct `FunctionsTab` caller that omits a store. |
| `D:/MyNewProjects/qfli_studio_core/lib/pages/local_content_pages.dart` | Current tutorial/example titles are the page labels without a product prefix. |

### Source compatibility issue: required store breaks SQL

The original reviewed `FunctionsTab` constructor requires `store` at `quick_tools_page.dart:13`, but the SQL workbench constructs `FunctionsTab` without that argument at `sql_workbench_page.dart:1394`. Its two callbacks already capture `widget.store` for the terminal and content routes. Consequently, changing the shared constructor to require a store causes a compile failure in SQL even though SQL does not use inline tools.

A search for both `FunctionsTab(` and `QuickToolsTab(` across Dart files under `D:/MyNewProjects` found this SQL caller, the core shell, the class constructor, and core tests. The Java integration was being implemented concurrently, so final consumer verification should include its added tests.

The agreed minimal fix is staged in `core-inline-patch/lib/pages/quick_tools_page.dart`:

1. Change the constructor to `this.store` and the field to `ProjectStore?`.
2. Resolve the explicit widget builder before the profile builder, as the existing implementation does.
3. Assert `inlineTools == null || store != null`, with a clear diagnostic explaining that inline tools require a `ProjectStore`.
4. Pass `store!` only into the inline-builder branch.
5. Preserve the legacy list, callbacks, `ContentToolsPage`, terminal wrapper, and deprecated alias.

This keeps legacy source compatibility without manufacturing a second project store or editing the SQL product. The inline-builder contract still requires callers opting into that feature to supply the actual store. The assertion provides a debug diagnostic; the non-null assertion also prevents calling the inline builder with an invalid store in release mode.

### Existing implementation otherwise follows the requested boundary

- `studio_profile.dart:135` adds an optional callback; existing const profiles remain valid.
- `studio_profile.dart:137` documents that the product returns content inside the shared scaffold and owns the terminal card in that mode.
- `quick_tools_page.dart:31` resolves widget builder first and profile builder second; the fallback list still uses the existing terminal and optional content-tool callbacks.
- `home_page.dart:218` supplies the existing shell store and profile builder. Its terminal callback still pushes `TerminaxTerminalPage(store: widget.store)` at `home_page.dart:221`.
- `quick_tools_page.dart:79` leaves the old `ContentToolsPage`/`toolsPageBuilder` route available for products that still use it.

No terminal implementation changes are needed for this feature. The route already shares the sandbox and profile terminal-command delegate. Core's `test/terminal_manager_delegate_test.dart:33` separately exercises delegate propagation into the app terminal.

### Test gaps and staged fixes

The original inline test at `studio_profile_test.dart:111` renders sentinel content and passes the terminal callback into a real button. It checks both sentinel presence and one callback invocation. This is useful coverage for the shell-to-product callback handoff.

The original fallback tests at lines 149 and 175 check the legacy list with and without a content callback, but their helper always passes a store. They therefore cannot catch the SQL constructor regression.

The test named "widget builder takes precedence over profile builder" at line 191 originally constructed a profile with no inline builder. It can pass even if the implementation incorrectly chooses the profile first, so it does not prove precedence.

`core-inline-patch/test/studio_profile_test.dart` is a complete staged replacement containing:

- A legacy call that entirely omits `store`, renders both entries, taps each one, and checks both callbacks.
- A profile builder with `PROFILE_BUILDER_CARD` and a widget builder with `WIDGET_BUILDER_CARD`; the test requires only the widget sentinel to appear.
- The existing inline terminal-callback and fallback tests.
- Two corrected tutorial/example title expectations, matched to `local_content_pages.dart:70` and `local_content_pages.dart:168` (`l10n.tutorial` and `l10n.examples`). These changes repair stale assertions without changing those pages.

The parent session reported 13 passing targeted core tests and one failure in the old tutorial title expectation before these staged fixes. This researcher did not execute tests or builds, and the staged files still need formatting and the parent's validation pass after copying.

### Related specs

- `qfli_java/.trellis/tasks/10-15-inline-tools-tab/prd.md`: inline shell content, terminal retained, no nested product scaffold, and unchanged behavior for other products.
- `qfli_studio_core/.trellis/spec/frontend/index.md`: frontend guideline entry point; most general guideline pages are placeholders.
- `qfli_studio_core/.trellis/spec/frontend/component-guidelines.md`: shared terminal behavior is owned by existing terminal components; no new terminal UI is needed.
- `qfli_studio_core/.trellis/spec/guides/cross-layer-thinking-guide.md`: identify all consumers when changing a component contract.
- `qfli_studio_core/.trellis/spec/guides/code-reuse-thinking-guide.md`: reuse the shell route and existing terminal implementation.

### References and versions

Only local source and task/spec files were used. Both package manifests require Dart SDK `^3.11.5`. No external documentation or network access was needed.

## Caveats / Not Found

- No Git commands were used, so this is a review of current file contents, not a claim that all four files are the only dirty paths.
- The core package is outside this agent's writable workspace. The complete Dart replacements are review artifacts under the task research directory; the actual core files were not modified.
- Python writes into `.trellis` were denied by the sandbox; `apply_patch` successfully created the requested research artifacts after the parent created the research directory.
- The product builder can omit its terminal card; the generic shell cannot infer whether an arbitrary returned widget contains one. The Java wiring tests must verify the real product terminal card.
- No real-device terminal or keyboard checks were performed; this feature only changes how the existing route is reached.
