Content worker implementation is complete in this staging directory. No SDK
commands, commits, pushes, product-source edits, or sibling-core writes were
performed by this worker. No Trellis task was created. All paths below are
relative to `<historical-java-core-work>/content/` and preserve the
destination paths under `<historical-core-root>/`.

**Files to integrate**

- `lib/content/asset_content_repository.dart`
- `lib/pages/local_content_pages.dart`
- `test/asset_content_performance_test.dart` (new)
- `test/local_content_lazy_catalog_test.dart` (new)
- `test/home_content_repository_test.dart` (new; depends on Home integration below)
- `test/support/content_catalog_fixture.dart` (new; required by all three tests)

The coordinator's current core copies already appeared to contain the content
implementation during the final read-only review. If the libraries were copied
early, also copy these finalized regression tests and their support fixture.
The remaining observed library differences were formatting only.

**Behavior and compatibility**

`_loadCatalog()` starts both `_loadString()` operations with `Future.wait` and
passes the two strings to the top-level `_parseCatalog()` through Flutter
`compute`. The entire `ContentCatalog.fromJson()` call runs in that callback:
JSON decoding and construction of every nested typed model both move off the
native UI isolate. AssetBundle already offloads UTF-8 decoding for large assets;
that was not the missing work. Flutter's existing web compute behavior applies
on web. No public API, dependency, asset-key fallback, or network path changed.
The existing per-instance `_catalogFuture` caches both results and errors.

Tutorial catalogs flatten chapter/header and lesson references into inexpensive
row metadata, then construct each row in `ListView.builder`. Example catalogs
use index zero for the count and subsequent indices for examples. The shared
width/padding wrapper retains its original children constructor for details.
Grouping, summaries, filtering, navigation and editable saved-example behavior
remain in their existing owners. No detail-page behavior was refactored.

`ExampleCodeStore` already reads/writes files asynchronously; its small custom
JSON/migration path was inspected and left unchanged. Home already retains
visited pages using `RetainedPage` and `_pages`. The duplicate parse problem was
the two separately created repositories on first visits, not an assertion that
every repeat visit reloads the assets.

**Home integration for the coordinator only**

Do not replace the editor worker's Home file with a content-owned copy. Add
these imports to its final `lib/pages/home_page.dart` if absent:

```dart
import '../content/asset_content_repository.dart';
import '../content/content_repository.dart';
```

Inside `_HomePageState`, retain one lazily created repository for that Home
instance. The nullable field/getter form below also matches the integration
observed in the coordinator's core copy:

```dart
ContentRepository? _contentRepository;

ContentRepository get _sharedContentRepository => _contentRepository ??=
    StudioProfile.current?.contentRepositoryFactory?.call() ??
    AssetContentRepository();
```

Replace only the two existing `repository:` argument expressions in
`_buildPage()` with `_sharedContentRepository`. The relevant branches become:

```dart
2 => offline
    ? LocalTutorialsTab(
        language: profile!.id,
        store: widget.store,
        auth: widget.auth,
        settings: widget.settings,
        repository: _sharedContentRepository,
      )
    : TutorialsTab(auth: widget.auth),
3 => ExampleCodeTab(
  language: profile!.id,
  store: widget.store,
  auth: widget.auth,
  settings: widget.settings,
  examples: _examples,
  repository: _sharedContentRepository,
),
```

The existing offline condition and the online `TutorialsTab` / `PostListPage`
branch remain intact. The supplied custom factory takes precedence, is invoked
once on the first local-content access, and its repository is passed to both
tabs. A null factory uses one Home-scoped asset repository. Standalone tab
fallbacks remain available. `StudioProfile.current` is documented as set once
before `runApp`, so no profile-change invalidation is introduced. The repository
interface has no disposal contract.

**Regression coverage**

- A completion barrier proves both asset reads start before either finishes.
  Concurrent `load()`, `tutorials()` and `examples()` share the same catalog
  objects, cache the future, and read each package asset exactly once. The test
  also checks full nested lesson/exercise/example metadata and language/product
  filtering after the actual compute parse.
- Invalid JSON and invalid entry shapes for either document preserve the direct
  parser's `ContentFormatException` type, document and message. Concurrent and
  repeated callers observe the cached failure. Missing-asset fallback preserves
  `ContentAssetException` and both key-specific diagnostics.
- Long catalogs assert builder delegates (absence of an offscreen Element alone
  would not detect eagerly constructed widgets), correct filtered row counts,
  initial visible headings/summaries and absent tail rows. `scrollUntilVisible`
  reaches the later chapter and final lesson/example, then opens the matching
  detail. A saved custom tail example loads into the editable code field.
- Home tests verify a custom factory is invoked once across both retained tabs
  and revisits, and a null factory supplies the same asset repository to both.

**Coordinator verification commands**

The worker reviewed source, regression assertions and integration boundaries,
and checked the staged library diff for whitespace errors. SDK formatting,
analysis and tests have deliberately not been run by this worker. Run these
sequentially with the coordinator's configured SDK, after integrating both
workers and the Home change:

```powershell
Set-Location '<historical-core-root>'
dart format lib/content/asset_content_repository.dart lib/pages/local_content_pages.dart lib/pages/home_page.dart test/asset_content_performance_test.dart test/local_content_lazy_catalog_test.dart test/home_content_repository_test.dart test/support/content_catalog_fixture.dart
flutter analyze --no-pub
flutter test --no-pub test/asset_content_performance_test.dart test/local_content_lazy_catalog_test.dart test/home_content_repository_test.dart
flutter test --no-pub test/content_repository_test.dart test/content_code_import_test.dart test/java_inline_run_test.dart test/java_content_test.dart test/java_content_render_test.dart test/python_content_test.dart test/python_content_render_test.dart test/structured_content_test.dart test/home_navigation_test.dart
flutter test --no-pub
Set-Location '<historical-java-root>'
flutter analyze --no-pub
flutter test --no-pub
```

No elapsed-millisecond thresholds or device-performance claims were added.
The Home test uses bounded real-I/O polling and fake-time animation pumps,
following existing tests, so isolate/asset operations can finish under the
widget test binding. Existing import/demo/network tests are preserved for the
coordinator's full-suite run. Device/release validation remains the
coordinator's acceptance gate in `../plan.md`.
