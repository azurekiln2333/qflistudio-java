# Native Startup Contract

## 1. Scope

Read this before changing `lib/main.dart`, the OHOS `EntryAbility`/`Index`
startup UI, or Android launch resources. The reference is the sibling
`qflistudio` shell. OHOS has an ArkUI startup screen; Android and desktop
use the shared Flutter `SplashScreen` after their native launch screen.
Also read this contract before reconciling the OHOS interop abilities, receiver,
shared JDK preparation, manifest or host-contract workflow.

## 2. Signatures

- Channel: `qflistudio/platform`
- Method: `startupProgress`, arguments: `{ "progress": double }`
- Success: null; event: `EVENT_STARTUP_PROGRESS(number)` on the ability event hub.
- OHOS view: `FlutterPage({ viewId, splashScreenView: this.startupSplash })`
- Standalone native refusals: `qflistudio/platform` methods `openAgreement`,
  `openUrl`, and `qflistudio/huawei_account` method `login` return error code
  `OFFLINE_ONLY`, including direct calls with missing or invalid arguments.
- Shared JDK helper: `prepareJdk(context): Promise<JdkLayout>`.
- Background run: `InteropBackgroundRunner.run(hideWindow): Promise<void>`.
- Background events: `com.azurekiln.qfli.interop.background.EVENT`.
- Background cancellation: `com.azurekiln.qfli.interop.background.CANCEL`.
- Event JSON: `protocol`, `sessionId`, `sessionToken`, `seq`, `event`, `text`,
  optional `exitCode` and `code`. One writer owns sequence and terminal state.
- Cloud host transpiler: `QFLI_TYPESCRIPT`; the background harness also accepts
  legacy `QFLI_TYPESCRIPT_PATH`.

## 3. Contracts

Progress is finite and normalized to `[0, 1]`. `EntryAbility` clamps it at the
channel boundary; `StartupSplash` displays `progress * 100`. Subscribe in
`aboutToAppear` and unsubscribe the same handler in `aboutToDisappear`.

On OHOS, call `deferFirstFrame()` before `runApp`. Initialize after the first
framework build, which still runs while engine frame submission is deferred.
Report 0.05 before JDK preparation, 0.25 afterward, and map the three store
completions to `0.25 + progress * 0.75`. Refresh `StudioProfile.current` after
JDK preparation so the first visible home page has the current runtime status.

Match the reference timing: a 160 ms subscription delay, a minimum 1100 ms
display, and 320 ms after local bootstrap. After `ready.value` is true, await
`binding.endOfFrame` before `allowFirstFrame()` in `finally`. `FlutterPage`
removes the native startup UI on its actual `onFirstFrame` callback.

Android must not defer the first Flutter loading frame or use this OHOS event
channel. Android launch/normal backgrounds, Android 12+ splash backgrounds,
and OHOS startup colors are `#F8F9FF` for light and `#111418` for dark.

The standalone Java native entry never dispatches these remote methods to
browser/router/account providers. Register `pages/Index` and `pages/InteropIdle`
in `main_pages`. The exported foreground `InteropAbility` loads only the plain
ArkUI `InteropIdle` page: it owns no Flutter engine and must not load
`FlutterPage`. This status page serves Studio's explicit cross-app Java request;
it does not enable the standalone entry's browser or account channels.
Keep local share, document picker, startup progress, plugins and Java bridge
available. The INTERNET permission remains needed by local loopback JDWP/JDI;
this route policy does not claim a network sandbox for user Java programs.

## 4. Validation And Errors

| Condition | Behavior |
| --- | --- |
| Finite progress outside `[0, 1]` | Clamp before emitting |
| Missing, nonnumeric, NaN, or infinite progress | `INVALID_PROGRESS`; no event |
| Missing native progress handler | Ignore `MissingPluginException`; continue startup |
| Native progress `PlatformException` | Log its code; continue startup |
| Unavailable JDK or unreadable local config | Existing preparation/store fallbacks still enter home |
| Initialization throws | Release the first-frame deferral in `finally` |
| Direct remote agreement/browser/account call | `OFFLINE_ONLY` before provider access; no external launch |
| Direct/shared JDK preparation fails | Clear failed promise; next caller retries |
| Background completed-foreground callback absent | Bounded watchdog refusal; no Java launch |
| Background cancel session/token does not match | Ignore cancellation |
| Background cancellation or timeout | Kill owned child, confirm reaping, then acknowledge |
| Background reaping cannot be confirmed | Internal error; preserve owned scratch and native ownership |
| Late project preparation after cancellation | No compiler launch; clean late scratch only without an owned child |

## 5. Cases

- Good: native OHOS icon/progress remains visible while JDK and stores load,
  then fades over the rendered home page.
- Base: Android displays its Flutter loading screen while initialization runs.
- Bad: a progress handler is unavailable; initialization must still finish.
- Good: a pending foreground request survives a busy second Want; its own delay
  allowance is released only after its terminal callback settles.
- Base: a background analyze probe returns one terminal without a native child.
- Bad: cancellation cannot reap the compiler; keep payload/work/ZIP files and
  report internal failure rather than deleting a live child's inputs.

## 6. Required Verification

`test/startup_test.dart` checks frame deferral through home layout, monotonic
progress reaching 1, missing-handler startup completion, and immediate Android
loading UI. Use temporary path-provider storage for these tests.

`node --test test/native_entry_ability_test.cjs` transpiles the actual EntryAbility
and invokes its channel handlers against system API doubles. Require remote
refusal envelopes with zero provider calls, local bridge/share/picker behavior,
progress validation, the local entry plus plain interop page registry, and the
separate singleton foreground/background manifest actions. These host tests do
not replace ArkTS compilation or installed-HAP native channel checks.

The foreground interop receiver accepts a read-granted ZIP `payloadUri` and a
`sessionToken` from Studio. Preserve the token in its single terminal callback
to `InteropBridgeAbility`. Aggregate stdout and stderr before sending `done` or
`error`: an earlier callback hands the foreground back to Studio and prevents
later callbacks. Share `prepareJdk` with the local channel so both callers use
the extracted JDK home. Export the layout type and clear failed preparation in
`prepareJdk` itself so direct interop callers can retry. Concurrent successful
callers and the Flutter channel share that preparation promise. Retain both
request actions: `action.system.qfli.interop.request` for `InteropAbility` and
`action.system.qfli.interop.background.request` for `InteropBackgroundAbility`.

The foreground compiler and JVM share one request deadline. On timeout, request
native cancellation once and poll for up to five seconds to reap the child.
Delete scratch directories and emit a timeout result only after reaping. If the
child remains owned after that grace period, report an internal cleanup failure
and preserve its scratch directories. Never invent a native exit status.
Drain the bytes present in each output file, honor short reads, and preserve one
streaming UTF-8 decoder per stream. Flush decoder state only after native exit.
`test/interop_receiver_test.cjs` executes the actual receiver with filesystem,
process and clock doubles. It covers final tails larger than 64 KiB, split UTF-8,
short reads, shared deadlines, delayed reaping, unreaped cancellation and compile
failure.

The background transport is a separate UIAbility, not a windowless service.
It waits for window creation and `onDidForeground` before starting its runner.
The completed callback begins an early move to background; the runner reserves
its transient allowance and waits for the shared hide operation before sending
progress or launching Java. A refused move falls back to minimizing. A missing
completed foreground callback has a bounded eight-second refusal. This prevents
a hanging request but does not prove execution on older supported runtimes.
Keep the plain idle page and both ability registrations. Do not add a service
registration for an implementation that is absent.

Background events use ordered common-event messages with the session token.
Cancellation subscriptions are restricted to Studio and require the exact
session/token pair. Subscribe during ability creation and hand off the recorded
cancel without an unsubscribed gap. Share one deadline across subscription,
allowance retries, preparation, compilation and execution. Retry only the
specific stale-background verification failure, never quota failures. Release
the owned allowance and subscriptions on completion. Confirm native reaping
before reporting success or successful cancellation. If it cannot be confirmed,
report an internal error and preserve the child's payload, work and ZIP paths.
Late asynchronous preparation must not launch Java after cancellation.

`test/interop_ability_test.cjs` executes foreground lifecycle, shared JDK retry
and missing-background-foreground-callback regressions. The background harness
`tool/verify_interop_background.cjs` executes production ability/runner lifecycle,
streaming, token matching, cancellation handoff, allowance/deadline and scratch
ownership paths. `.github/workflows/interop-check.yml` runs these with the
foreground/native-entry suites and pinned TypeScript via `QFLI_TYPESCRIPT` on
push, pull request or manual dispatch. These host doubles are not device evidence.

Run Dart analysis, `flutter test --no-pub`, APK/HAP builds and ArkTS checks only
on GitHub-hosted runners. Do not execute verification locally. Cold-start and
background-focus acceptance require a separately authorized GitHub-hosted device
route without obscuring system dialogs. Packaging and widget/host tests alone
do not prove an OHOS device transition.

## 7. Wrong And Correct

Wrong: hide the native startup screen when progress reaches 100 percent or
immediately after `runApp`.

Correct: keep it until the first submitted Flutter frame contains the laid-out
home page. Progress reports initialization work; the engine callback owns removal.

Wrong: resolve interop overlap by restoring the older working receiver, or delete
background scratch merely because cancellation was requested.

Correct: keep the release foreground deadline, decoder and reaping behavior.
Retain the additive background transport and delete its scratch only when
`pid < 0` proves the native child is no longer owned.
