# OHOS interop release reconciliation review

## Initial read-only decision - 2026-11-27

READY for the coordinator's scoped preservation, stash and fast-forward. No ancestry blocker was found. This is not final runtime or cloud acceptance.

- Reviewed main: `18b8c661c3681756a85bce8666fbcc280d033117`.
- Reviewed release: `60d97c783f29da767fafe503980812101f6aa61f`.
- `git rev-list --left-right --count main...release/studio-v5.0.5-interop` returned `0 1`; merge-base equals main.
- Local and GitHub release heads matched. The release worktree was clean.
- Coordinator reports backups of all eight OHOS files, `pending-ohos.patch` and `all-refs.bundle`.
- No implementation files, Git state, CI workflows or other repositories were changed by this peer. No local verification programs were executed.

## Preservation and reapply blockers

Retain the pending background transport. It is additive user work, not superseded by the foreground-only release.

The eight OHOS paths are:

1. `ohos/entry/src/main/ets/entryability/JavaBridge.ets`
2. `ohos/entry/src/main/ets/interop/InteropAbility.ets`
3. `ohos/entry/src/main/ets/interop/InteropReceiver.ets`
4. `ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets`
5. `ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets`
6. `ohos/entry/src/main/ets/pages/InteropIdle.ets`
7. `ohos/entry/src/main/module.json5`
8. `ohos/entry/src/main/resources/base/profile/main_pages.json`

Concrete integration hazards:

- Three shared implementation files diverge: `JavaBridge`, `InteropAbility` and `InteropReceiver`. Do not resolve by taking either side wholesale. Reconcile on the release baseline while retaining both background files and their manifest registration.
- `InteropIdle.ets` is currently untracked but becomes tracked in the release. Its working content exactly matches release blob `5395aa5333e41631f26a9ad50bab30c737bfa6cc`. Reapplying an include-untracked stash can report an existing-file collision here even though the content matches. Inspect partial application before proceeding; do not blindly retry or overwrite.
- Both versions register the same two pages. Keep that registry and the plain ArkUI page. The background ability is the additional manifest entry.
- Preserve the three untracked `tool/verify_*background*` text files separately from generated device evidence. `output/device-bg/` is not source and must not enter Git.

## Release behavior that must survive reconciliation

| Owner | Required release behavior missing or weaker in pending working copy |
| --- | --- |
| `JavaBridge.prepareJdk` | Exported layout type and failed-preparation cache reset inside the shared helper, including direct interop callers rather than only Flutter channel callers. |
| `InteropAbility` | Busy guard includes a pending Want; owned suspend-delay cancellation; generic exception normalization; sequence 1 refusal; allowlisted raw callback target. Do not restore raw payload-URI diagnostic logging. |
| `InteropReceiver` | Integer timeout, UTF-8 stdin byte cap, NUL/control-character checks and callback-action validation. |
| `InteropReceiver.compileAndRun` | Shared compiler/JVM deadline; cancel followed by bounded native polling; preserve scratch when reaping cannot be confirmed. |
| `InteropReceiver.OutputTail` | Honor actual short reads, drain final output, preserve decoder state across UTF-8 fragments and flush only after native exit. |
| Release tests/spec | Keep `test/interop_receiver_test.cjs`, the two-page native-entry assertion and foreground contract documentation. Coordinator imports the existing interop workflow. |

## Background reconciliation and cloud acceptance blockers

- Retain common-event streaming, ordered sequence/token envelopes, cancellation authentication, the early-cancel subscription handoff, bounded foreground gate, scoped transient allowance and the move-to-background path with its existing fallback. These behaviors are absent from the release commit.
- `InteropBackgroundRunner.run` calls `cleanUp()` even when `stopAndReap()` returns false. The harness currently expects payload deletion in that case. Preserve owned scratch until native exit is confirmed and change the regression to assert that invariant; an internal error alone does not make deletion safe.
- `tool/verify_interop_background.md` claims an `InteropBackgroundService` appService transport and corresponding checks. No such implementation or manifest registration exists in the reviewed source; the executable harness exercises the UIAbility/runner path. Document actual behavior rather than inventing or importing a new service.
- The background harness reads `QFLI_TYPESCRIPT_PATH`; the release workflow/native host tests use `QFLI_TYPESCRIPT`. Align the harness input or give the CI peer its explicit required variable. Background host coverage is not wired into the release workflow yet.
- Add cloud regressions for the reconciled production ability/runner, shared parsing and JDK retry, plus native reaping/scratch ownership. Keep foreground receiver coverage intact. Do not treat transpilation with system doubles as ArkTS compilation or device scheduling/focus evidence.
- The background ability starts work only after its window-ready and `onDidForeground` gates. The watchdog refusal is the existing compatibility fallback, not proof that all supported runtimes can execute this transport.
- Review the device helper for portable parameters and remove private device examples before publication. Do not execute it during this migration or publish its raw outputs.
- Separately, the inherited tracked `ohos/build-profile.json5` contains machine-specific signing material configuration. Coordinator/privacy ownership must review it before publication. No values are copied here and this peer will not edit that out-of-scope file.

## Resolution handoff - 2026-11-27

Coordinator integrated release `60d97c7` and applied scoped stash `7157534e50b7ae29acbfc7bad1a7b8b904f4fce2`, then authorized implementation and transferred ownership of `.github/workflows/interop-check.yml` to this peer.

READY for the coordinator to mark all four index conflicts resolved. All four working files were read back and contain no conflict markers. No Git writes were performed; unmerged index entries remain intentionally for coordinator handling.

- `JavaBridge.ets`: resolved exactly to release behavior, including exported layout and direct-caller retry/cache reset.
- `InteropAbility.ets`: kept release pending/busy guard, callback action/token, sequence 1, exception normalization and allowance release. Removed stash-only payload-URI diagnostics. Also accept null/undefined/code-zero content callbacks as success.
- `InteropReceiver.ets`: kept release parsing, shared compiler/run deadline, timeout reaping, UTF-8 drainage and short-read handling. Only its stale source-folder comment changes to `qflistudio-core`; no package/import name changes.
- `module.json5`: retained foreground action and restored the background singleton/action. Existing identical idle page and two-page registry remain untouched.
- Both background source files remain. Their lifecycle comments now describe the actual early background move. The runner skips scratch cleanup when native reaping is unconfirmed; a PID guard also protects cleanup reached through late preparation callbacks.

### Focused regressions and cloud wiring

- Added `test/interop_ability_test.cjs`: pending foreground request vs busy Want, owned allowance lifetime, generic failure/refusal ordering, restricted raw callback target, shared direct/channel JDK retry/cache and bounded missing-foreground refusal.
- Extended `test/interop_receiver_test.cjs`: shared request/path validation, integer timeout, UTF-8 stdin cap, NUL/control rejection, callback action and payload-free probe.
- Extended `test/native_entry_ability_test.cjs`: real manifest entries, distinct singleton actions, source existence and absence of a claimed service extension.
- Strengthened `tool/verify_interop_background.cjs`: shared TypeScript environment key, production unconfirmed-reaping scratch assertions, event identity/terminal ownership and surrogate-safe queued-output chunks. Existing cancellation, subscription handoff, deadlines and lifecycle checks remain.
- Updated `.github/workflows/interop-check.yml`: push/PR/manual coverage; manifest/background harness path filters; all three host test files plus background harness; pinned transpiler through `QFLI_TYPESCRIPT`.
- Updated `native-startup.md` with executable foreground/background contracts, failure matrix, assertion points and cloud-only verification.
- Replaced inaccurate background service documentation with the implemented UIAbility contract. Device helper requires explicit tool/device arguments and no longer includes a private target example or writes its target into the summary. It remains a manual recipe, not a locally authorized check.

### Coordinator candidate paths

Mark resolved without replacing these working copies:

- `ohos/entry/src/main/ets/entryability/JavaBridge.ets` (content matches release)
- `ohos/entry/src/main/ets/interop/InteropAbility.ets`
- `ohos/entry/src/main/ets/interop/InteropReceiver.ets`
- `ohos/entry/src/main/module.json5`

Include the owned additions/updates:

- `ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets`
- `ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets`
- `test/interop_ability_test.cjs`
- `test/interop_receiver_test.cjs`
- `test/native_entry_ability_test.cjs`
- `tool/verify_interop_background.cjs`
- `tool/verify_interop_background.md`
- `tool/verify_background_device.ps1`
- `.github/workflows/interop-check.yml`
- `.trellis/spec/frontend/native-startup.md`
- `.trellis/tasks/11-26-github-cloud-migration/interop-review.md`

### Remaining gates

No source-marker blocker remains. Only text/metadata/diff inspection was performed. No builds, tests, analyzers, syntax checks, dependency installation, artifact downloads or device execution ran locally. The new and retained checks have NOT been executed for these uncommitted changes. Coordinator must publish through the push gate and record the exact interop workflow run ID/conclusion. ArkTS/HAP compilation, real system authorization/scheduling/focus and older-runtime compatibility remain separate cloud/device gates. Exclude `output/device-bg/` and all raw private evidence. The tracked signing configuration remains coordinator/privacy ownership, not modified by this peer.
