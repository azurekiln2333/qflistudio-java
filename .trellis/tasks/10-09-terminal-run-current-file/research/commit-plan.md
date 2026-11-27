# Task commit scope plan (read-only analysis)

Active task: `.trellis/tasks/10-09-terminal-run-current-file`.
This document is a planning artifact only. **No `git add`, no commit, no index
change, no product edit was performed while producing it.** Two repositories are
involved and both contain extensive pre-existing dirty work from other
workstreams.

Ownership note (coordinator sync): this window owns the two `qfli_studio_core`
product files and the two focused widget tests. Python runner/tests and
compatibility acceptance are owned by another window. Those are excluded here.

## 1. Method

- Task baselines live in
  `qfli_java/.trellis/tasks/10-09-terminal-run-current-file/research/baseline/`
  and were captured from the dirty worktree **before** this task's edits:
  - `baseline/core/editor_page.dart`
  - `baseline/core/terminal_pane.dart`
  - `baseline/java/java_runner.dart`
  - `baseline/java/java_app_test.dart`
- "Task delta" = `baseline -> current worktree` for each owned file.
- "Pre-existing dirty" = `HEAD -> baseline` for each owned file.
- Patch applicability was probed with `git apply --check` and
  `git apply --check --cached` against a clean index (= `HEAD`), and isolated
  buildability was probed with a `git worktree` at `HEAD` plus only the two
  core task files. The worktree was removed afterward; nothing was staged.

## 2. Decisive findings

### 2.1 Baseline is NOT HEAD for the core files; it IS HEAD for the java files

| file | HEAD vs baseline | interpretation |
| --- | --- | --- |
| core `editor_page.dart` | +484 / -279 | baseline already carries a large pre-existing dirty delta |
| core `terminal_pane.dart` | +495 / -43 | baseline already carries a large pre-existing dirty delta |
| java `java_runner.dart` | 0 (identical) | baseline == HEAD |
| java `java_app_test.dart` | 0 (identical) | baseline == HEAD |

So the core task delta is only a slice of an already-dirty file, while the java
task delta is the entire delta from HEAD.

### 2.2 Task-only patch vs the clean index (HEAD) — `git apply --check --cached`

Generated repo-relative LF patches for `baseline -> current` and checked them
against the (clean) index:

| patch | `--check --cached` vs HEAD index |
| --- | --- |
| core `editor_page.dart` (task delta) | **FAIL** — `patch failed: ...711` |
| core `terminal_pane.dart` (task delta) | **FAIL** — `patch failed: ...234` |
| java `java_runner.dart` (task delta) | **PASS** |
| java `java_app_test.dart` (task delta) | **PASS** |

Patch `a`-side blobs: editor `2b570bb`, terminal `59d3a59` — these are the
pre-existing dirty baselines, **not** the HEAD blobs (`661e280...`, `ed7a860...`).

Sanity check: both core task patches apply cleanly onto the baseline content
(`baseline + patch = current`), so the patches are valid task deltas; they
simply cannot land on a clean HEAD without the earlier dirty hunks.

### 2.3 Isolated buildability of the core task delta

`git worktree add --detach <tmp> HEAD`, then overlay only the two current core
files (plus `pubspec.yaml`/`pubspec.lock`/`assets/fonts` for resolution) and run
`dart analyze`:

Result: **56 errors against HEAD.** The task files depend on uncommitted work,
including:

- Untracked new sources at HEAD (`git cat-file -e HEAD:<path>` fails):
  - `lib/editor/editor_fonts.dart`
  - `lib/services/online_program.dart`
  - `lib/services/cloud_sql.dart`
  - `lib/services/task_activity_service.dart`
  - `lib/widgets/retained_page.dart`
- APIs that only exist in dirty/modified files, e.g.
  `SettingsStore.editorFontSize` / `editorTextStyle` / `setEditorFont`,
  `OpenFile.modifiedAt`, `EditorController.saveFile`,
  `CloudSyncService.pushBytes`, `ApiClient.resetTerminal` / `sqlScript` /
  `terminalEvents`, `TerminalEventType`, `CloudSqlOutput`,
  `StudioProfile.documentToolBuilder`, `DocumentToolRequest`,
  `RetainedPage`, `TaskActivityService`, and `SymbolsBar(compact: ...)`.

Conclusion: the two core product files **cannot be built or verified in
isolation from the surrounding uncommitted core work**. A core commit limited to
just these two files would be a non-compiling snapshot of an already-dirty
worktree.

### 2.4 Java repo dirty set

`lib/java_runner.dart` and `test/java_app_test.dart` are dirty, but the rest of
the java repo's dirty set (Android/OHOS resources, `lib/main.dart`,
`pubspec.*`, `native/openjdk/*`, `ohos/*`, untracked `test/startup_test.dart`,
`.trellis/`, `AGENTS.md`, `.gitattributes`) is **unrelated to this task's
delta**. The java task delta touches only the JDK title strings in
`java_runner.dart` and the title/routing assertions in `java_app_test.dart`.

## 3. Recommended commits

Given section 2, a genuinely clean, self-contained commit exists only for the
java repository. The core work cannot be split without either including a large
pre-existing dirty delta or shipping a non-building tree, so it must be
**described honestly as dependent on uncommitted code**, not presented as a
pure task-only commit.

### Repo A — `qfli_java` (can be isolated)

Proposed task commit files:

| file | content | state |
| --- | --- | --- |
| `lib/java_runner.dart` | JDK title simplification: compile title `javac <entry>`, run title `java <mainClass>`, English failure text; drop the `（JDK）` suffix | task delta, applies to HEAD |
| `test/java_app_test.dart` | title assertions updated to `java ...`/`javac ...`; new explicit-Main2-routing case | task delta, applies to HEAD |

Both files' task patches pass `git apply --check --cached` against HEAD, and
baseline == HEAD for them, so this pair is independently stageable. Note it
still depends at build time on the core task work being present, because
`java_runner.dart` imports `qfli_studio_core`; the java-app test passes in the
coordinator's run against the current (dirty) core worktree.

Task-owned research/spec artifacts also live in this repo (untracked):
`.trellis/tasks/10-09-terminal-run-current-file/**` (PRD, design, implement,
research, baselines, screenshots) and `.trellis/spec/**`. These are Trellis
bookkeeping, not product code; committing them is a workflow decision.

### Repo B — `qfli_studio_core` (cannot be isolated)

Task-owned deliverables:

| file | state | notes |
| --- | --- | --- |
| `lib/editor/editor_page.dart` | tracked, dirty (task delta sits on top of pre-existing dirty) | long-press active-file run, gesture owner, preparation silence, English diagnostics |
| `lib/editor/terminal_pane.dart` | tracked, dirty (task delta sits on top of pre-existing dirty) | continuous transcript + inline prompt, silent success, nonzero exit lines, flat session tabs, prompt width cap, close-button 36x36 |
| `test/editor_run_test.dart` | untracked new file | 22 focused widget tests (part) |
| `test/terminal_pane_test.dart` | untracked new file | 22 focused widget tests (part) |

Status: **NOT independently stageable.** See 2.2 and 2.3:

- The task-only patch fails against a clean HEAD index.
- Staging the whole dirty file would pull in the large pre-existing delta
  (editor `+484/-279`, terminal `+495/-43` measured at HEAD vs baseline), which
  belongs to other workstreams.
- The two files do not compile against HEAD without many untracked/modified
  dependencies.

Therefore the honest options are one of:

1. **Defer** the core commit until the surrounding dirty core work is committed
   as its own coherent change set, then commit `editor_page.dart` +
   `terminal_pane.dart` + the two new test files together on top of that.
2. **Bundle** the core task files with the pre-existing core dirty delta in one
   commit, explicitly labeling it as "task work plus pre-existing core edits" —
   not a task-only commit.
3. Keep the two new widget-test files untracked until (1) resolves, so at least
   they are not misrepresented as self-contained.

Recommended: option 1.

## 4. Excluded from this task's scope

### Core repo — pre-existing dirty changes NOT part of this task

All of the following are dirty relative to HEAD but are not owned by this
window and must not be swept into a task commit:

`lib/app.dart`, `lib/community/community_widgets.dart`,
`lib/community/models.dart`, `lib/config/api_config.dart`,
`lib/editor/ai_panel.dart`, `lib/editor/editor_controller.dart`,
`lib/editor/highlight_themes.dart`, `lib/editor/new_file_dialog.dart`,
`lib/editor/open_file.dart`, `lib/editor/symbols_bar.dart`,
`lib/i18n/studio_localizations.dart`, `lib/models/project.dart`,
`lib/pages/**` (audit, auth, community, content tools, file history, git,
highlight settings, home, local content, my posts, online terminal, profile,
quick tools, settings, tasks, terminax terminal), `lib/services/**`
(api_client, app_paths, cloud_sync_service, example_code_store, file_backup,
project_archive_service, project_config, project_templates, recycle_bin,
runner_service, studio_profile), `lib/splash_screen.dart`, `lib/store/**`
(auth_store, project_store, settings_store), `lib/terminal/theme/app_theme.dart`,
`lib/widgets/**` (project_card, project_dialogs, settings_section),
`vendor/re_editor/**`, `pubspec.yaml`, `pubspec.lock`,
`test/experience_test.dart`, `test/service_configuration_test.dart`,
`test/studio_profile_test.dart`, and untracked
`lib/config/agreement_config.dart`, `assets/fonts/`.

Also excluded (other window's Python ownership): any Python runner/tests and
compatibility work referenced in this repo, and untracked test files
`test/content_code_import_test.dart`, `test/task_activity_service_test.dart`.

### Java repo — pre-existing dirty changes NOT part of this task

`android/app/src/main/res/**`, `lib/main.dart`, `native/openjdk/**`,
`ohos/**`, `pubspec.yaml`, `pubspec.lock`, untracked `test/startup_test.dart`,
`.codex/`, `.trae/`, `.gitattributes`, `AGENTS.md`.

## 5. Package / build dependency facts to disclose

- Java task delta is textually clean against HEAD, but `java_runner.dart`
  compiles against the `qfli_studio_core` package; the java suite result the
  coordinator observed was produced against the current dirty core worktree,
  not against HEAD.
- Core task delta is neither stageable nor compilable against HEAD without the
  pre-existing core dirty changes and several untracked sources (section 2.3).
- No commit may claim a clean core task-only change set; the dependency on
  uncommitted code is a fact, not something to paper over.

## 6. Verification performed (read-only)

- `git apply --check --cached`: core editor/terminal task patches FAIL against
  HEAD index; java runner/test task patches PASS.
- `git apply --check` onto baseline copies: all four patches PASS (deltas valid).
- `git worktree HEAD` + two core files + `dart analyze`: 56 errors (core delta
  not isolable).
- Baselines vs HEAD: core files differ substantially; java files identical.

No index, working tree, or product file was modified by this analysis. The
temporary worktree and probe patch files were created outside the repositories
(under `%TEMP%`) and removed.

## Coordinator approval summary

Product implementation and acceptance are complete. No commit or push has been made.

The safely isolated code commit available now is:

- Repository: `D:/MyNewProjects/qfli_java`
- Message: `fix(java): simplify terminal run titles`
- Files: `lib/java_runner.dart`, `test/java_app_test.dart`

The shared-core work and task/spec documentation remain in the working tree until the prerequisite core changes can be assembled into a coherent work-commit batch. This avoids including other windows' existing work or producing a core revision that cannot compile. Phase 3.4 requires a one-shot scope confirmation before any commit; archive/journal auto-commits have not been invoked.
