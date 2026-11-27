# Application data backup

## 1. Scope / Trigger

Settings application backup is shared by all products. It replaces the old
single-project JSON action; ProjectArchiveService remains a separate utility.

## 2. Signatures

Core provides `AppBackupService.exportToFile(destination)`, `exportAll()`,
`readInfoAsync(bytes)`, `prepareImport(bytes)` and `applyPendingRestore()`.
`AppPrivateRoots.resolve(storagePath)` identifies durable private roots.
`AppBackupCodec.exportFile(roots:, info:, destination:)` streams ZIP output in
an isolate. `AppRestoreGate.requireRestart()` blocks Home after a cold restore.

## 3. Contracts

- Export ZIP files with suffix `.qfliz` and root `app_info.json`. Metadata records
  format/version, active StudioProfile identity, creation time and source root
  mapping. Store primary data under `data/`, extra roots under `private_<key>/`.
- Android files and app_flutter are separate private roots; OHOS files/flutter
  is already inside files. Desktop Documents and AppPaths HOME/current-directory
  fallbacks are not private roots. Never infer the parent of app support as an
  unrestricted backup root.
  Mobile provider failure must reject a partial-root export; retry after the
  provider recovers. Ordinary startup with no restore traces skips this check.
- Include hidden files, binary resources, empty directories, runtime files and
  user directories named usr. Only the backup mechanism's own top-level control
  directories and temporary probes are excluded. Preserve Unix executable modes.
- Preserve link entities without following their targets. Validate canonical
  entry paths and link ancestors before extraction, then create links last.
- Prepare validates and stages only. Retained editors, store write queues and
  background processes remain live; never exchange live data from Settings.
  Resolve provider paths and product identity on the main isolate, then parse,
  checksum and stage in a worker isolate. Extract one member at a time and
  release its content. Serialize preparation across Settings page instances.
- Apply only before Store.load in AppBootstrap. A completed restore requires a
  new process before Home, because native runtime preparation may already have
  cached paths before shared bootstrap. Incomplete recovery also blocks Home.
- Keep transaction control files separate from user payload (including user
  journal.json). Persist the operation plan before destructive moves. On failure
  or interruption recover originals; never delete the only recovery copy.
  Atomically replace journals. Recovery precedes pending-marker validation and
  checks that every recorded transaction root is available at its recorded path.
  Recover planned/rename-before-journal/partially-rolled-back states from disk;
  a committed transaction is handled and must not re-enter a deleted payload.
- Rebase explicit private paths in projects.json and backup/recycle metadata;
  preserve external project references. Do not replace arbitrary JSON strings.
  Metadata rebasing does not require projects.json. Propagate rewrite failures
  to transaction rollback; never treat a truncated write as a parsing problem.

## 4. Validation & Error Matrix

| Condition | Required result |
| --- | --- |
| Invalid ZIP, metadata, format, product or checksum | Reject before live mutation. |
| Absolute member path, dot segment, invalid root, duplicate or link ancestor | Reject before staging can escape. |
| Prepare succeeds | Current data unchanged; pending archive applies next launch. |
| Second root exchange fails | Restore originals for every affected root. |
| Rollback fails | Retain originals, payload and journal; block Home. |
| No pending restore | Normal bootstrap loads stores, including existing fallback users. |

## 5. Good / Base / Bad Cases

Good: export settings, projects, binary resources and history; import to a new
private sandbox; close/reopen to apply and reopen once more to initialize the
restored environment. Base: no import, ordinary startup. Bad: refresh stores
after overwriting their files while hidden editors still auto-save.

## 6. Tests Required

Use core app_backup*, app_private_roots*, app_restore_gate* tests. Cover binary
round trip, two roots, empty directories, source-path rebasing, malicious members,
checksum errors, mid-swap failure, interruption before/after a move, and user
journal.json. Unix permission/link integration must run on a Unix target; a
Windows pass does not establish chmod behavior on Android or OHOS.

## 7. Wrong vs Correct

Wrong: Settings calls immediate importAll then ProjectStore.refresh.
Correct: Settings calls prepareImport; bootstrap applies before stores load and
shows the restart gate. Wrong: delete an old backup before checking its journal.
Correct: recover an interrupted transaction before starting another.
