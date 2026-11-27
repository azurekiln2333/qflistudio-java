# Research: Minimal shared tools architecture in core

- Query: Determine existing shared JSON tools, reusable grid components, package exports, and the smallest architecture that makes common tools appear in every product through shared `FunctionsTab`.
- Scope: internal
- Date: 2026-10-15

## Findings

### Existing implementation and public access

| Path | What already exists |
| --- | --- |
| `qfli_studio_core/lib/pages/content_tools_pages.dart:8` | Public `JsonToolPage` with initial text and optional apply callback. |
| `qfli_studio_core/lib/pages/content_tools_pages.dart:37` | JSON format operation; buttons at lines 77 and 84 expose formatting and validation. The page also displays structure. |
| `qfli_studio_core/lib/services/structured_content_service.dart:20` | Public `JsonDocumentService.analyze`, `JsonAnalysis`, and node-label helper using `dart:convert`. |
| `qfli_studio_core/lib/pages/content_tools_pages.dart:169` | Public Markdown edit/preview page. |
| `qfli_studio_core/lib/pages/content_tools_pages.dart:279` | Public SQL page, requiring the product's native SQL bridge for execution. |
| `qfli_studio_core/lib/pages/quick_tools_page.dart:111` | Private `_QuickToolTile`: a full-width `Card`/`ListTile`, not the grouped grid used by Java. |
| `qfli_java/lib/java_tools_page.dart:7` | Java-only card metadata (`JavaToolDefinition`) and grouping enum. |
| `qfli_java/lib/java_tools_widgets.dart:10` | Java-only theme tokens, section heading, grid card, result row, and clipboard helper. |
| `qfli_java/lib/java_tools_extra.dart` | Pure Dart Base64, form-URL codec, digests, regex display model, color conversion, and UUID implementation. |
| `qfli_java/lib/java_tools.dart:509` | Timestamp conversion/format helpers, currently mixed with Java-specific helpers. |

Core has no `qfli_studio_core.dart` package barrel. Its only root-level Dart files are `app.dart` and `splash_screen.dart`; a search of export declarations found only the shell platform export. Named public classes under `lib/` are already available through ordinary package imports, e.g. `package:qfli_studio_core/pages/content_tools_pages.dart`. A new barrel is optional; no extra export is required to reuse the existing JSON page.

No general-purpose core tool-card, grouped tool-grid, or common-tools catalog was found. Project cards, forum cards, settings sections, and private statistics grids serve different data and interaction models. The Java card components are the closest source to extract while preserving the current design.

### Common tools versus language-owned tools

The following existing pages and pure calculations are broadly reusable after removing Java-specific UI/API wording: Base64, URL encoding, digests, timestamp, color, UUID, and a clearly identified Dart-regex tester. Most implementations can move intact into core and be covered by the existing meaningful unit tests.

The following remain Java-owned: primitive widths/complements and integer tools, Java string/text-block literals, Java type/reference tables, and JSON-to-POJO/record generation. `JavaJsonToolPage` is a Java code generator; it does not replace core's generic `JsonToolPage`. Both can exist under different labels without duplicated JSON-format implementations.

Some extraction details require an explicit contract:

- `java_tools_extra.dart:48` implements Java form encoding: spaces become `+` and the unreserved set is `A-Za-z0-9-_.*`. A generic URL tool should label this as form encoding; changing it to URI component encoding would change behavior and requires separate tests.
- `java_tools_extra.dart:451` already states that regex execution uses Dart `RegExp`, which differs from Java regex. A shared tool should name its dialect accurately.
- `java_tools_extra.dart:97` provides pure Dart MD5/SHA-1/SHA-256 and byte variants used by UUID. Preserve the shared digest/UUID dependency instead of duplicating hashes.
- `java_tools_pages.dart:612` currently describes Base64 as the Java Base64 API. Shared pages need neutral descriptions.
- SQL execution depends on `qfli_sql/native` (`structured_content_service.dart:66`) and should not be advertised as a universally working common tool without a suitable host capability. Generic JSON is entirely local and has no such bridge dependency.

### Minimal architecture for all products

The shared `FunctionsTab` should own composition of common sections. Registering common pages only in Java's `toolsTabBuilder` or `javaTools` list cannot satisfy "all products without editing each product".

The current inline-builder contract returns an entire independently scrolling body. Java's body is a `CustomScrollView`; the legacy body is a `ListView`. Appending a common grid outside either widget introduces competing scroll containers or unbounded layout unless composition is redesigned. A second inner scaffold also conflicts with the current PRD.

Recommended next-phase shape:

1. Extract neutral `StudioToolDefinition`, `StudioToolSection`, a reusable card/section heading, and `StudioToolsGrid` into core. Keep action callbacks capable of opening routes or invoking the shell terminal callback.
2. Introduce a profile contribution that supplies typed product sections (or slivers), rather than a whole scroll body. The shared grid owns one `CustomScrollView` and appends common sections at a single composition point.
3. Keep the common catalog in core and have `FunctionsTab` include it automatically. Its generic JSON entry reuses `JsonToolPage` directly.
4. For profiles without product-section contributions, convert the existing terminal and optional content-tool route callbacks into a default section, then render the core common sections. Existing products gain the common tools without profile edits. Preserve each existing product's route and label.
5. Migrate Java's new inline integration to contribute its language sections; remove generic duplicates there after the shared catalog takes ownership. Its terminal action remains connected to the same shell callback.
6. Retain the old `toolsPageBuilder` route and optional legacy `FunctionsTab` constructor for callers such as SQL. Introduce the section API as an optional capability rather than another required parameter.

The product-neutral common sections should not depend on a `ProjectStore` because all their calculations are local text/number operations. This lets direct legacy callers without a store receive common tools too. Product sections may receive the actual store only when their own tools require it.

An alternative is a sliver contribution API that preserves more product-specific layout. It still requires core to own the one scrolling body, and is less convenient than typed sections when all cards should share the same geometry. Do not keep two duplicate registries or make each product copy a common catalog.

### Validation that proves the shared behavior

- A core test with `StudioProfile.current == null` should render a common card and navigate to its working detail page.
- A legacy profile with no product inline contribution should retain terminal and content callbacks and also show common cards.
- A direct `FunctionsTab` call omitting store should work for common tools and the legacy callbacks.
- A Java contribution should show its language tools, common tools once each, and one terminal card using the shared grid.
- Reuse existing pure-tool tests after extraction; add cases only for real semantic gaps or behavior changes such as URL dialect selection.

### Related specs

- `qfli_studio_core/.trellis/spec/guides/code-reuse-thinking-guide.md`: search first and create a single owner for shared calculations and UI.
- `qfli_studio_core/.trellis/spec/guides/cross-layer-thinking-guide.md`: preserve consumer contracts and document the composition boundary.
- `qfli_studio_core/.trellis/spec/frontend/component-guidelines.md`: preserve the existing shared terminal route and input behavior.
- `qfli_java/.trellis/tasks/10-15-inline-tools-tab/prd.md`: Stage 1 explicitly preserves other products. Automatically adding common groups is a separate next-stage acceptance change and should not be silently mixed into the compatibility patch.

### References and versions

Only local code/spec/manifests were used. Both packages require Dart SDK `^3.11.5`. Core currently declares no crypto dependency; Java's digest implementation is self-contained. No network, new dependency, external documentation, or build was used for this research.

## Caveats / Not Found

- This architecture is a next-stage proposal; no common-tool extraction or profile-section API has been implemented by this researcher.
- The Java files were being edited concurrently. File names and ownership remain accurate, but exact Java line numbers may shift.
- Public direct package imports are available today; no package-wide barrel or public shared tool-grid export was found.
- Making common sections appear automatically changes every product's tools UI, which should be recorded in that stage's requirements. It is distinct from Stage 1's unchanged legacy behavior requirement.
