# Shared Home project scopes

## Scope and cause

The behavior gap was that offline products set `showHomeTabs: false` to hide
single-language filters, but Home also used that setting to remove history and
favorite scopes and the entire project TabBar. The correct behavior lives in
shared `HomeTab`; no product profile edit or new public option is necessary.

## Ready files

- `lib/pages/home_page.dart`: copied from current actual core, retaining the
  shared content repository cache, retained-editor helper and unrelated changes.
  Project scopes now depend only on `offlineOnly`: three local scopes for offline
  products, plus cloud for networked products. The TabBar always renders outside
  search. Language chips continue honoring `showHomeTabs`. No list/filter/sort,
  refresh, project-open or delete behavior was changed.
- `test/home_project_scope_test.dart`: three focused real-Home widget tests with
  a serialized four-project registry loaded through the real ProjectStore.

## Coverage

- Offline + `showHomeTabs: false` exposes all/history/favorite and no cloud.
- All sorts by name; history preserves recency; favorites show starred local
  projects and react to an awaited persisted store update.
- A starred cloud fixture is excluded from every offline scope.
- Language chips stay hidden when the setting is false.
- Networked products keep cloud with either setting, and chips remain visible
  with the existing true default.
- Tests use bounded frame pumps, `runAsync` for ProjectStore compute/I/O, unmount
  and dispose the real stores before deleting their own fixture directory.

## Checks and integration

Static `git diff --no-index` against current actual core verified that the staged
Home has only the intended scope/TabBar/comment edits. No SDK, formatting, tests,
commits or writes outside the Java workspace were performed, as assigned.

Root should copy both files, run Dart format/analyze and the focused test plus
existing `home_navigation_test.dart`. Root should also update the
`StudioProfile.showHomeTabs` documentation to describe language chips only; this
file is outside this worker's ownership. Root may add its separate active-editor
delete guard after integration. No known behavioral follow-up in this scope.
