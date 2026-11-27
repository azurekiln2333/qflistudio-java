import { UIAbility, Want } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';
import { BusinessError } from '@kit.BasicServicesKit';
import { parseRequest, Refusal } from './InteropReceiver';
import { BACKGROUND_STUDIO, BackgroundCancelGate, BackgroundEventWriter, InteropBackgroundRunner } from './InteropBackgroundRunner';

/** Milliseconds since the ability was created; diagnostics never carry data. */
let abilityStartedAt: number = Date.now();

function trace(stage: string, detail: string = ''): void {
  // Lifecycle and timing only. No session token, no payload, no source text.
  console.error(`QFLI_BG_LIFECYCLE ${stage} t=${Date.now() - abilityStartedAt} ${detail}`);
}

/** Opt-in transport. It never opens the existing foreground receiver. */
export default class InteropBackgroundAbility extends UIAbility {
  private pendingWant: Want | null = null;
  private runner: InteropBackgroundRunner | null = null;
  private windowReady: boolean = false;
  private foreground: boolean = false;
  private mainWindow: window.Window | null = null;
  /** Subscribed in onCreate so a cancel from the launch window is not lost. */
  private gate: BackgroundCancelGate = new BackgroundCancelGate();
  private gateTimer: number = -1;
  /** Bounded wait for the foreground transition that unlocks outbound starts. */
  private static readonly FOREGROUND_GATE_MS: number = 8000;
  /** True while an early return to the background is in flight. */
  private leavingPromise: Promise<void> | null = null;
  /** True once this ability has left the foreground on its own. */
  private leftForeground: boolean = false;

  onCreate(want: Want): void {
    abilityStartedAt = Date.now();
    trace('onCreate');
    this.pendingWant = want;
    this.armCancelGate(want);
    this.armGate();
  }

  onNewWant(want: Want): void {
    trace('onNewWant', `pending=${this.pendingWant !== null} runner=${this.runner !== null}`);
    if (this.runner !== null || this.pendingWant !== null) {
      // A refusal needs the same foreground window as the run itself: a
      // startAbility issued here, while the process is still transitioning,
      // fails with 16200001 and the caller waits forever.
      this.refuseLater(want, '已有后台任务正在运行', 'internal');
    } else {
      this.pendingWant = want;
      this.armCancelGate(want);
      this.armGate();
      this.startPending();
    }
  }

  /**
   * Subscribes to cancellation before the run may start.
   *
   * Studio publishes a stop as soon as the user asks for one, which can be
   * earlier than the foreground transition that lets this ability run. The
   * gate records that exact cancel and hands it to the runner.
   */
  private armCancelGate(want: Want): void {
    const parameters = want.parameters;
    if (parameters === undefined) return;
    const sessionId = parameters['sessionId'];
    const sessionToken = parameters['sessionToken'];
    if (typeof sessionId !== 'string' || typeof sessionToken !== 'string') return;
    this.gate.arm(sessionId, sessionToken);
  }

  /**
   * Reports an undeliverable request instead of dropping it.
   *
   * The foreground transition is a prerequisite for a run. If it never
   * completes, the wait is bounded and the waiting request is refused and
   * terminated rather than left unanswered.
   */
  private armGate(): void {
    if (this.gateTimer >= 0) clearTimeout(this.gateTimer);
    this.gateTimer = setTimeout(() => {
      this.gateTimer = -1;
      if (this.runner !== null || this.pendingWant === null) return;
      const want = this.pendingWant;
      this.pendingWant = null;
      // Own request abandoned before it could start. End the ability unless a
      // newer request arrived while this refusal was in flight.
      this.refuseLater(want, '系统未进入前台，后台运行未开始', 'internal').finally(() => this.finishIfIdle());
    }, InteropBackgroundAbility.FOREGROUND_GATE_MS);
  }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    // Window creation precedes the foreground lifecycle. An already-running
    // Java process can still be classified as background here, so requesting
    // a transient allowance now fails with 9900002. Wait for both callbacks.
    //
    // Diagnostic build: the page is loaded to test one unproven hypothesis.
    // A UIAbility whose window stage never loads content has no visible
    // window, so the transient task service may still count the process as
    // background even though onDidForeground fired. The foreground receiver
    // loads this same idle page and its allowance succeeds. This is not a
    // proven cause yet: the allowance log decides it.
    this.windowReady = true;
    this.mainWindow = windowStage.getMainWindowSync();
    windowStage.loadContent('pages/InteropIdle', (error: BusinessError | null) => {
      // Success has been observed as a BusinessError whose code is 0, so only a
      // non-zero code counts as a failure. A null or undefined error is a
      // success too.
      if (error !== null && error !== undefined && Number(error.code) !== 0) {
        console.error(`QFLI_BG_CONTENT_FAILED codeType=${typeof error.code} code=${`${error.code}`} message=${`${error.message}`}`);
      } else {
        trace('contentLoaded');
      }
    });
    trace('onWindowStageCreate');
    this.startPending();
  }

  onForeground(): void {
    // The compatibility level of this app (5.1.0) is below the API that
    // introduced onDidForeground, so that callback is not guaranteed. This
    // callback has existed since API 9 and proves the transition is in
    // progress, so it re-arms the wait instead of unlocking it: reserving the
    // transient allowance earlier was measured to fail with 9900002 because
    // the process is still classified as background at that moment. The wait
    // stays bounded, so a missing onDidForeground ends in an explicit refusal
    // rather than a request that is never answered.
    trace('onForeground');
    if (this.pendingWant !== null) this.armGate();
  }

  onDidForeground(): void {
    // API 20 calls this after the foreground transition has completed. The
    // new transport already requires API 20 for subscribeToEvent.
    trace('onDidForeground', `windowReady=${this.windowReady}`);
    this.foreground = true;
    if (this.runner !== null) {
      // A busy singleton can be foregrounded by a second request. Its refusal
      // must not leave the first background run holding a blank foreground.
      if (this.runner.canMinimize()) this.leaveForeground().catch(() => {});
    }
    // Leave the foreground before the allowance is requested. Measured cost of
    // requesting first was 425 ms of visible window, most of it the retry loop;
    // the transient service accepts a request made from onBackground.
    this.leaveEarly();
    this.startPending();
  }

  /**
   * Returns to the background as soon as the window exists.
   *
   * The user-visible cost of this transport is the window itself: a phone has no
   * documented way to start another app without one. What is under our control
   * is how long it stays. Moving away before the allowance is requested cut the
   * focused time from 425 ms to the time the platform needs to hide the window.
   */
  private leaveEarly(): void {
    if (!this.windowReady) return;
    this.beginBackground().catch(() => {});
  }

  /**
   * Leaves the foreground at most once at a time.
   *
   * The runner asks for the window to be gone before it reports progress, and
   * the early attempt starts from the same lifecycle callback. Sharing one
   * in-flight call keeps that from becoming two platform requests, the second
   * of which fails with 16000065 and falls back to a pointless minimize.
   */
  private beginBackground(): Promise<void> {
    if (this.leftForeground) return Promise.resolve();
    if (this.leavingPromise !== null) return this.leavingPromise;
    const attempt = this.leaveForeground().finally(() => {
      if (this.leavingPromise === attempt) this.leavingPromise = null;
    });
    this.leavingPromise = attempt;
    return attempt;
  }

  onBackground(): void {
    trace('onBackground');
    this.foreground = false;
  }

  private startPending(): void {
    if (!this.windowReady || !this.foreground || this.runner !== null) return;
    const want = this.pendingWant;
    this.pendingWant = null;
    if (want === null) return;
    if (this.gateTimer >= 0) clearTimeout(this.gateTimer);
    this.gateTimer = -1;
    trace('startPending');
    this.handle(want);
  }

  onDestroy(): void {
    trace('onDestroy');
    if (this.gateTimer >= 0) clearTimeout(this.gateTimer);
    this.gateTimer = -1;
    this.runner?.dispose();
    this.runner = null;
    this.gate.dispose();
    this.gate = new BackgroundCancelGate();
    this.pendingWant = null;
    this.windowReady = false;
    this.foreground = false;
    this.leavingPromise = null;
    this.leftForeground = false;
    this.mainWindow = null;
  }

  private allowed(want: Want): boolean {
    // The claimed callerBundle is validated by the shared parser, but it is
    // never accepted as proof of the actual system caller identity.
    return want.parameters?.['ohos.aafwk.param.callerBundleName'] === BACKGROUND_STUDIO;
  }

  private handle(want: Want): void {
    if (!this.allowed(want) || want.parameters === undefined) {
      // A request whose caller identity is not the allowlisted bundle must
      // not disappear without a word.
      this.refuseLater(want, '调用方不被认可', 'caller_not_allowed').finally(() => this.finishIfIdle());
      return;
    }
    try {
      const request = parseRequest(want.parameters);
      const runner = new InteropBackgroundRunner(this.context, request, this.gate);
      this.gate = new BackgroundCancelGate();
      this.runner = runner;
      trace('runStart', `action=${request.action} timeoutMs=${request.timeoutMs}`);
      runner.run(() => this.ensureBackground()).finally(() => this.finish());
    } catch (error) {
      const failure = error as Error;
      const code = failure instanceof Refusal ? failure.code : 'internal';
      this.refuse(want, failure.message, code).finally(() => this.finishIfIdle());
    }
  }

  /**
   * Returns this ability to the background after its foreground callback.
   *
   * `moveAbilityToBackground` is the documented way to leave the foreground
   * without the minimize-to-desktop behaviour: minimizing sent the user to the
   * launcher, because the platform does not return to the caller
   * (`shouldBackToCaller:false` in the window server trace). The window is only
   * a fallback for a runtime that refuses the move with 16000061 or 16000065.
   */
  private leaveForeground(): Promise<void> {
    trace('backgroundBefore');
    return this.context.moveAbilityToBackground().then(() => {
      // The platform's onBackground callback can arrive a frame later, so the
      // success itself is the signal the runner must not hide the window twice.
      this.leftForeground = true;
      trace('backgroundDone', 'move');
    }, (failure: BusinessError) => {
      console.error(`QFLI_BG_MOVE_FAILED code=${failure.code} message=${failure.message}`);
      return this.minimize();
    });
  }

  /**
   * Guarantees the window is gone before the run reports progress.
   *
   * An early return that failed (16000061 unsupported, 16000065 not top) would
   * otherwise leave the receiver in front of the user for the whole run, so the
   * runner's own hide step keeps its meaning instead of trusting the early
   * attempt.
   */
  private ensureBackground(): Promise<void> {
    if (!this.foreground) return Promise.resolve();
    return this.beginBackground();
  }

  private minimize(): Promise<void> {
    // onDidForeground has arrived. This fallback may be part of the early
    // move; the runner awaits the same operation before publishing progress.
    const mainWindow = this.mainWindow;
    if (mainWindow === null) return Promise.reject(new Error('后台窗口尚未就绪'));
    trace('minimizeBefore');
    return mainWindow.minimize().then(() => {
      this.leftForeground = true;
      trace('minimizeDone');
    }, (failure: BusinessError) => {
      console.error(`QFLI_BG_MINIMIZE_FAILED code=${failure.code} message=${failure.message}`);
      throw failure as Error;
    });
  }

  private async refuse(want: Want, message: string, code: string): Promise<void> {
    if (!this.allowed(want) || want.parameters === undefined) return;
    await this.sendRefusal(want, message, code);
  }

  /**
   * Sends a refusal and never ends the ability.
   *
   * A refusal can answer a second request while a first request still owns the
   * process, so ending here would terminate a pending or running request. The
   * caller ends the ability through finishIfIdle when it owns no request.
   */
  private async refuseLater(want: Want, message: string, code: string): Promise<void> {
    await this.sendRefusal(want, message, code);
  }

  /**
   * Ends the ability only when no request still owns it.
   *
   * A request waiting for the foreground transition or a running request keeps
   * the process alive. This is the correct guard for a refusal that is not the
   * answer to the request the ability is working on.
   */
  private finishIfIdle(): void {
    if (this.runner === null && this.pendingWant === null) this.finish();
  }

  private async sendRefusal(want: Want, message: string, code: string): Promise<void> {
    const parameters = want.parameters;
    if (parameters === undefined) return;
    const sessionId = parameters['sessionId'];
    const sessionToken = parameters['sessionToken'];
    if (typeof sessionId !== 'string' || !/^[A-Za-z0-9_-]{8,64}$/.test(sessionId) ||
        typeof sessionToken !== 'string' || !/^[A-Za-z0-9]{16,64}$/.test(sessionToken)) return;
    try {
      await new BackgroundEventWriter(sessionId, sessionToken).send('error', message, 127, code);
    } catch (error) {
      console.error('QFLI_BACKGROUND_REFUSAL_FAILED');
    }
  }

  private finish(): void {
    this.context.terminateSelf().catch(() => {
      // The system may already be destroying this ability.
    });
  }
}
