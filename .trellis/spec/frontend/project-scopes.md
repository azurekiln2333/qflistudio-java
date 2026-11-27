# Home project scopes

## 1. Scope / Trigger

Use when changing Home project scopes or product-specific Home filters in
shared core. Eleven offline products set `StudioProfile.showHomeTabs: false`;
that setting must not remove history or favorite access.

## 2. Signatures

`StudioProfile.showHomeTabs` controls language filter chips only. The private
Home `_scopes` list is `[all, history, favorite]` when `offlineOnly == true`,
otherwise all four scopes including `cloud`. No product-entry changes are needed.

## 3. Contracts

Render the project `TabBar` independently of `showHomeTabs`. Match its tab
count/order to `_projectTabs` and `TabBarView`. Keep the existing All name sort,
History recency order, favorite store updates and cloud/offline filtering.
Search temporarily shows the existing all-project search body.

## 4. Validation & Error Matrix

| Profile | Visible project scopes | Language chips |
| --- | --- | --- |
| Offline-only, showHomeTabs false | All, History, Favorites | Hidden |
| Networked, showHomeTabs false | All, History, Favorites, Cloud | Hidden |
| Networked, showHomeTabs true | All, History, Favorites, Cloud | Existing language-count rule |

## 5. Good / Base / Bad Cases

Good: an offline Java product can open Favorites while hiding its unnecessary
language filters. Base: the networked main product retains Cloud. Bad: reducing
`_scopes` to `[all]` when `showHomeTabs` is false.

## 6. Tests Required

Core `test/home_project_scope_test.dart` verifies three offline labels,
name/recency sorting, live favorite updates, cloud exclusion, hidden language
chips, and cloud access for networked profiles with either flag value.
Use bounded frame pumps for Home's periodic activity work.

## 7. Wrong vs Correct

Wrong: one flag gates both useful project categories and language filters.
Correct: project scopes follow network availability; language chips alone use
`showHomeTabs`.
