# Background interop execution checks

## Cloud-only host verification

`.github/workflows/interop-check.yml` runs the production foreground and
background contracts on GitHub-hosted runners. Do not execute these checks on
the migration workstation. The workflow installs its pinned TypeScript version
in runner temporary storage and sets `QFLI_TYPESCRIPT`.

The runner commands are:

```sh
node --test test/native_entry_ability_test.cjs test/interop_receiver_test.cjs test/interop_ability_test.cjs
node tool/verify_interop_background.cjs
```

The background harness also accepts the legacy `QFLI_TYPESCRIPT_PATH` setting.
It does not install dependencies. It transpiles the production ArkTS ability and
runner with isolated system and native-process doubles. Coverage includes:

- streamed Unicode, bounded event chunks, contiguous sequences and one terminal;
- queued output delivered before the terminal event, including surrogate pairs;
- compiler failure without a Java launch;
- authenticated cancellation and the early-subscription handoff;
- cancellation during preparation without a late native launch;
- shared deadlines, allowance limits and bounded retries for stale background state;
- quota failures without retry;
- native cancellation and reaping before successful/cancelled completion;
- retained payload and work directories when native reaping is unconfirmed;
- an analyze probe without payload copying, JDK preparation or native execution;
- lifecycle gating, singleton refusal, background re-entry and disposal;
- a missing foreground callback producing a bounded refusal, not a hanging run;
- separate manifest actions for foreground and background abilities;
- shared receiver validation and JDK retry/cache behavior.

Host doubles do not establish ArkTS type checking, system event authorization,
HarmonyOS scheduling, installed-HAP execution or device focus behavior. Those
remain separate acceptance gates. A workflow file is not a passing cloud run.

## Actual transports

`InteropAbility` is the foreground transport. It loads the plain ArkUI
`InteropIdle` page without a Flutter engine, retains foreground ownership during
compilation/execution and sends one aggregated terminal callback through Studio's
`InteropBridgeAbility`.

`InteropBackgroundAbility` is the opt-in background transport. It also has a
window and waits for both window creation and `onDidForeground`. After the
completed foreground callback it starts its early move back to the background.
The runner reserves a scoped transient allowance and waits for the shared hide
operation before sending common-event progress or starting compilation. A
refused move falls back to minimizing the window. This path must not be described
as windowless or focus-free. No `InteropBackgroundService` implementation or
appService manifest entry is present in this repository.

The ability's foreground watchdog refuses a pending request after eight seconds
without a completed transition. The module supports older runtimes than the
`onDidForeground` callback and newer common-event subscription API. The bounded
refusal prevents silence; it does not guarantee background execution on every
supported runtime.

The runner retries only error `9900002` whose message identifies the stale
preset-background-time rejection. It uses at most five attempts separated by
250 ms. Other verification failures, including quota exhaustion, stop at once.
Synchronization time counts against the caller deadline. Cancellation interrupts
asynchronous preparation and retry waits. The runner releases subscriptions and
its allowance when it finishes. An unconfirmed native child produces an internal
error and retains owned scratch rather than claiming cancellation succeeded.

## Device evidence boundary

`tool/verify_background_device.ps1` is retained as a manual device recipe, not a
step in the migration host workflow. Do not run it locally during this migration.
Any future device execution requires a separately authorized GitHub-hosted route
with device access. It requires an explicit device target and tool path. It can
create private UI layouts and log captures; keep its output outside Git and
publish only sanitized conclusions.

The helper checks the UIAbility path: bounded receiver focus, return to Studio,
a granted transient allowance, terminal done/exit zero and expected program
stdout. It does not prove a windowless extension. It refuses a locked device and
never unlocks it or enters credentials. Current migration edits carry no fresh
device result.

The native cancellation API kills the owned JVM PID. It does not guarantee
termination of subprocesses created by Java `ProcessBuilder`.
