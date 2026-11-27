# Content Tab Loading

## 1. Scope / Trigger

Applies to shared core's `AssetContentRepository`, Home's local tutorial/example
tabs, and their catalog rows. These contracts prevent full catalog parsing and
duplicate repository instances from competing with native tab transitions.
The online tutorial branch remains `TutorialsTab` / `PostListPage`; it does not
use the offline repository.

## 2. Signatures

Core source: `lib/content/asset_content_repository.dart`,
`lib/pages/home_page.dart`, `lib/pages/local_content_pages.dart`, and
`lib/widgets/code_snippet.dart`.

```dart
AssetContentRepository({AssetBundle? bundle});
Future<ContentCatalog> load();
Future<List<TutorialContent>> tutorials({
  ContentFilter filter = const ContentFilter(),
});
Future<List<ExampleContent>> examples({
  ContentFilter filter = const ContentFilter(),
});

// Private parser: a top-level callback, with no widget/bundle capture.
ContentCatalog _parseCatalog(List<String> sources);
```

Home uses one private, lazy `_sharedContentRepository` getter per Home state.
Both `LocalTutorialsTab.repository` and `ExampleCodeTab.repository` receive that
same instance. The current product profile is established before Home is used.

## 3. Contracts

- Start both asset reads with `Future.wait`. Source order is tutorials at index
  `0`, examples at index `1`. Each asset tries `packages/qfli_studio_core/` first,
  followed by its local key: `assets/content/tutorials.json` or
  `assets/content/examples.json`.
- Read assets on the caller isolate. Pass only the two strings to
  `compute(_parseCatalog, sources, debugLabel: 'parse-content-catalog')`.
  The callback runs the complete `ContentCatalog.fromJson`, including JSON
  decoding and typed model construction. Keep its input/result object graphs
  sendable; do not capture an `AssetBundle`, `BuildContext`, or repository.
- `load()` caches its first Future, including failure. Concurrent `load()`,
  `tutorials()`, and `examples()` calls share that parse. Filtering follows the
  full parse and preserves the catalog entries' metadata and ordering.
- Home calls `StudioProfile.current?.contentRepositoryFactory` at most once
  when content is first requested, or creates one `AssetContentRepository`.
  Keep that cache scoped to Home; do not install a global product-independent
  repository. Existing retained pages keep their loading Futures on tab return.
- Tutorial lists flatten chapter/lesson references into row metadata, then use
  `ListView.builder`; each chapter header precedes its lessons. Example row `0`
  is the count; example rows use `items[index - 1]`. Preserve detail navigation
  and the store/auth/settings/examples parameters. Detail pages may retain
  `_ContentList(children: ...)` because their content is already selected.
- `ExampleCodeStore` remains separate from the bundled catalog. Opening a saved
  example retains its custom code in the detail editor; this change does not
  redefine save, restore-default, or content-migration behavior.
- On native platforms, `compute` runs the parser in another isolate. On Flutter
  Web it executes on the current event loop, so this contract does not promise
  background parsing there. Source structure and unit tests alone do not prove
  release-device frame times or the elimination of every visible stall.
- Retained Home tabs use `TickerMode` to stop hidden loading animations. After
  finite navigation, ink and snackbar animations finish, an unfocused example
  catalog/detail or static code/output text must stop requesting Flutter frames.
- Editable `CodeSnippet` owns and disposes its input `FocusNode`. Copy releases
  that focus before writing the current controller text, including an empty
  string. Touching outside also releases focus. Preserve the cursor and editing
  when the input is focused and visible; clearing text alone is not a reason to
  disable the cursor.
- Observe the nearest ancestor `ScrollPosition` and coalesce visibility checks
  after layout. Unfocus a code field when its bounds no longer overlap the
  viewport, including programmatic scrolling. Partially visible fields retain
  focus. Rebind/remove listeners with dependency changes/disposal; do not poll
  with a timer or disable animations globally to hide idle rendering.

## 4. Validation & Error Matrix

| Condition | Required result |
| --- | --- |
| Package key missing, local key valid | Load local asset using the same parser |
| Both keys fail | `ContentAssetException` retains `asset` and both failure details |
| Malformed JSON or invalid document shape | Propagate `ContentFormatException` with its `document` and `message` across `compute` |
| Any later query after a failed load | Observe the cached failure; do not silently replace it with an empty catalog |
| Filter matches no entries | Return an empty typed list; existing page-level missing-content UI applies |
| Future still pending | Existing local tabs show their loading indicator |
| Retained tutorial still loading while examples/detail is visible | Hidden indicator does not schedule frames; resumes when its tab returns |
| Copy empty focused code or scroll the field wholly outside its viewport | Release input focus; stop cursor frames after finite animations |
| Empty or partially visible input remains focused for editing | Preserve normal cursor and text input |

Page-level `FutureBuilder` error rendering is the existing localized
missing-content state. Repository errors must remain observable to callers.
There is no automatic retry/invalidation API on an existing repository.

## 5. Good / Base / Bad Cases

- **Good:** Tutorial and example tabs share one Home repository; both assets
  are read once, parsed together, and filtered for the product afterward.
- **Base:** A standalone local tab can still construct its own default
  repository. A custom product factory remains the content source.
- **Bad:** An `async` method awaits asset I/O and then calls full JSON/model
  parsing on the UI isolate, or each Home tab invokes the factory separately.

## 6. Tests Required

Run these tests and rendering/performance harnesses on GitHub-hosted runners
only. Do not start local apps or device/emulator probes. Keep artifacts on
GitHub and leave device power acceptance open without an authorized cloud route.

Core regression suites:

- `test/asset_content_performance_test.dart`: gate both reads to prove concurrent
  start without elapsed-time thresholds; assert shared Future/catalog identity,
  one read per asset, retained typed fields, parse-error type/details, failed
  Future reuse, and missing-asset fallback diagnostics.
- `test/content_repository_test.dart`: retain successful package/local fallback,
  filtering, aggregate/legacy parsing, and validation coverage.
- `test/home_content_repository_test.dart`: assert one custom factory call,
  identical repository instances for both tabs and after tab return, plus the
  shared default asset repository when no factory exists.
- `test/local_content_lazy_catalog_test.dart`: assert builder-backed catalogs,
  chapter/count indexing, excluded-language rows, scrolling to and opening the
  final entry, and a saved example's custom code remaining editable.
- `test/content_idle_frames_test.dart`: mount the actual `QfliApp` and verify
  Home examples/detail idle rendering, including a retained loading tutorial
  with an animating positive control. Run separately with
  `--dart-define=CONTENT_IDLE_OHOS=true` because `AppTheme` caches its platform
  theme per process.
- `test/code_snippet_idle_frames_test.dart`: count actual requested frames over
  multiple cursor intervals after Copy, outside touch, and fully offscreen
  scrolling; preserve active/partially visible editing and selected output.
  Cover Android and OHOS. A single `hasScheduledFrame == false` sample can miss
  delayed cursor timers.

Java's `test/java_app_test.dart` also verifies the edited detail field reaches
the real runner unchanged as UTF-8, including empty input and malformed string
literals. Empty input must not fall back to the bundled example. See
`../backend/mobile-jdk.md` for compilation-failure exit-code semantics.

Widget tests do not measure native XComponent buffer submissions. A HarmonyOS
redundant-buffer report still needs a release-device power retest; do not equate
the absence of Dart frame requests with proof that a native report is resolved.

Use `tester.runAsync` around real file/isolate waits and bounded condition
polling when needed. Finding no offscreen row alone does not prove lazy Widget
construction: `ListView(children: ...)` also mounts only nearby elements.
Do not use fragile timing assertions as evidence of device performance.

## 7. Wrong vs Correct

```dart
// Wrong: the Future does not move decoding/model construction off the UI isolate.
final tutorials = await loadTutorialAsset();
final examples = await loadExampleAsset();
return ContentCatalog.fromJson(
  tutorialsSource: tutorials,
  examplesSource: examples,
);

// Correct: load assets here; parse the complete catalog in the pure callback.
final sources = await Future.wait([
  _loadString(tutorialAsset),
  _loadString(exampleAsset),
]);
return compute(_parseCatalog, sources, debugLabel: 'parse-content-catalog');
```
