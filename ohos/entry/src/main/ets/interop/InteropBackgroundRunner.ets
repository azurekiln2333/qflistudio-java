/** Independent background transport. The foreground receiver is unchanged. */
import { common } from '@kit.AbilityKit';
import { commonEventManager, BusinessError } from '@kit.BasicServicesKit';
import { backgroundTaskManager } from '@kit.BackgroundTasksKit';
import { fileIo as fs } from '@kit.CoreFileKit';
import { util } from '@kit.ArkTS';
import { startJava, pollJava, cancelJava } from 'libqfli_jdk_layout.so';
import { prepareJdk } from '../entryability/JavaBridge';
import { InteropRequest, prepareProject, mainClassOf, PROTOCOL, Refusal } from './InteropReceiver';

export const BACKGROUND_STUDIO = 'com.azurekiln.qflistudio';
export const BACKGROUND_EVENT = 'com.azurekiln.qfli.interop.background.EVENT';
export const BACKGROUND_CANCEL = 'com.azurekiln.qfli.interop.background.CANCEL';
const POLL_MS = 50;
const CLEANUP_RESERVE_MS = 2500;
const MAX_OUTPUT_BYTES = 128 * 1024;
const MAX_TEXT_UNITS = 1024;

interface BackgroundEvent {
  protocol: string;
  sessionId: string;
  sessionToken: string;
  seq: number;
  event: string;
  text: string;
  exitCode?: number;
  code?: string;
}

interface CancelRequest {
  sessionId: string;
  sessionToken: string;
}

/**
 * Records a cancellation that arrives before the run can subscribe.
 *
 * The ability may only start the run after the foreground transition, but
 * Studio publishes the cancel as soon as the user taps stop, so a cancel sent
 * in that window would otherwise reach no subscriber and be lost. This gate
 * subscribes during onCreate, keeps the matching cancellation, and hands it to
 * the runner when it starts. Only the exact session and token are recorded.
 */
export class BackgroundCancelGate {
  private subscriber: commonEventManager.CommonEventSubscriber | null = null;
  private sessionId: string = '';
  private sessionToken: string = '';
  private cancelled: boolean = false;
  /** Set when close() is called; recording then stops. */
  private closed: boolean = false;
  /** Set once the platform accepted the subscription. */
  private live: boolean = false;
  /** Set once the owned subscription was released, so it is released once. */
  private released: boolean = false;

  /** Arms the gate for one session. Unknown identity is never recorded. */
  arm(sessionId: string, sessionToken: string): void {
    if (!/^[A-Za-z0-9_-]{8,64}$/.test(sessionId) || !/^[A-Za-z0-9]{16,64}$/.test(sessionToken)) return;
    this.sessionId = sessionId;
    this.sessionToken = sessionToken;
    if (this.subscriber !== null) return;
    try {
      const subscriber = commonEventManager.createSubscriberSync({
        events: [BACKGROUND_CANCEL],
        publisherBundleName: BACKGROUND_STUDIO,
      });
      this.subscriber = subscriber;
      // A subscription only exists once the platform accepts it. A close that
      // arrives before this settles must wait, or the handle would be released
      // while the late acceptance still registers it, and it would leak.
      commonEventManager.subscribeToEvent(subscriber, (data) => this.receive(data)).then(() => {
        this.live = true;
        this.releaseIfClosed();
      }).catch((error: BusinessError) => {
        console.error(`QFLI_BACKGROUND_EARLY_SUBSCRIBE_FAILED ${error.code}`);
        this.live = true;
        this.releaseIfClosed();
      });
    } catch (error) {
      console.error(`QFLI_BACKGROUND_EARLY_SUBSCRIBER_FAILED ${(error as BusinessError).code}`);
    }
  }

  /** True when the caller already asked to stop before the run started. */
  fired(): boolean {
    return this.cancelled;
  }

  /**
   * Stops recording and releases the owned subscription exactly once.
   *
   * The real unsubscribe waits for the subscribe promise to settle, so a close
   * that arrives first cannot leak the handle when the platform accepts it
   * afterwards. The caller keeps this gate subscribed until the runner's own
   * subscription is live, then closes it: a cancel in that gap is still read.
   */
  close(): void {
    this.closed = true;
    this.releaseIfClosed();
  }

  /** Releases the gate after the ability is destroyed. */
  dispose(): void {
    this.close();
  }

  private releaseIfClosed(): void {
    if (!this.closed || !this.live || this.released) return;
    this.released = true;
    const subscriber = this.subscriber;
    this.subscriber = null;
    if (subscriber === null) return;
    try {
      commonEventManager.unsubscribe(subscriber);
    } catch (error) {
      console.error('QFLI_BACKGROUND_EARLY_UNSUBSCRIBE_FAILED');
    }
  }

  private receive(data: commonEventManager.CommonEventData): void {
    if (this.closed || this.cancelled) return;
    if (data.event !== BACKGROUND_CANCEL || typeof data.data !== 'string' || data.data.length > 512) return;
    try {
      const request = JSON.parse(data.data) as CancelRequest;
      if (request.sessionId === this.sessionId && request.sessionToken === this.sessionToken) {
        this.cancelled = true;
      }
    } catch (error) {
      // An invalid cancellation is not an instruction to stop another session.
    }
  }
}

/**
 * True only for the single rejection the device actually reported.
 *
 * The code is documented as a number, so Number(code) also accepts a numeric
 * string that may arrive from another layer. The wording stays exactly the
 * documented one: no other 9900002 cause is retried, because a quota or any
 * other verification failure must stop immediately rather than be guessed at.
 */
function isStaleBackgroundRejection(failure: BusinessError): boolean {
  if (Number(failure.code) !== 9900002) return false;
  return `${failure.message}`.includes('after the preset time of entering background');
}

class BackgroundFailure extends Error {
  code: string;
  exitCode: number;

  constructor(code: string, message: string, exitCode: number = 127) {
    super(message);
    this.code = code;
    this.exitCode = exitCode;
  }
}

/** One producer owns sequence numbers and the single terminal event. */
export class BackgroundEventWriter {
  private seq: number = 0;
  private terminal: boolean = false;
  private pending: Promise<void> = Promise.resolve();
  private sessionId: string;
  private sessionToken: string;

  constructor(sessionId: string, sessionToken: string) {
    this.sessionId = sessionId;
    this.sessionToken = sessionToken;
  }

  send(kind: string, text: string, exitCode?: number, code?: string): Promise<void> {
    if (this.terminal) return Promise.resolve();
    const terminal = kind === 'done' || kind === 'error';
    // Marked before the publish runs so a later send cannot append after the
    // terminal event. A publication already queued keeps running: its whole
    // text must reach the caller before the terminal event is sent.
    if (terminal) this.terminal = true;
    const operation = this.pending.catch(() => {}).then(() => this.publish(kind, text, terminal, exitCode, code));
    this.pending = operation;
    return operation;
  }

  private async publish(kind: string, text: string, terminal: boolean, exitCode?: number, code?: string): Promise<void> {
    // 1024 UTF-16 units fit within 4096 UTF-8 bytes. JSON escaping still stays
    // below 8 KiB, well within the common-event 64 KiB data budget.
    // No terminal check belongs here: send() already refuses new events after
    // the terminal one, and a queued publication must not be cut short.
    let offset = 0;
    do {
      let end = Math.min(text.length, offset + MAX_TEXT_UNITS);
      if (end < text.length && end > offset) {
        const last = text.charCodeAt(end - 1);
        if (last >= 0xD800 && last <= 0xDBFF) end--;
      }
      const payload: BackgroundEvent = {
        protocol: PROTOCOL,
        sessionId: this.sessionId,
        sessionToken: this.sessionToken,
        seq: ++this.seq,
        event: kind,
        text: text.substring(offset, end),
        exitCode: exitCode,
        code: code,
      };
      await new Promise<void>((resolve, reject) => {
        const timer = setTimeout(() => {
          reject(new BackgroundFailure('transport_failure', '后台结果发送超时'));
        }, 1000);
        commonEventManager.publish(BACKGROUND_EVENT, {
          bundleName: BACKGROUND_STUDIO,
          data: JSON.stringify(payload),
        }, (error: BusinessError) => {
          clearTimeout(timer);
          if (error) reject(new BackgroundFailure('transport_failure', '后台结果发送失败'));
          else resolve();
        });
      });
      offset = end;
      // A diagnostic is bounded; a terminal event must never be split.
    } while (!terminal && offset < text.length);
  }
}

/** Streams UTF-8 without cutting multi-byte sequences at file-read boundaries. */
class BackgroundOutput {
  private offset: number = 0;
  private decodedBytes: number = 0;
  private decoder: util.TextDecoder = util.TextDecoder.create('utf-8');
  private path: string;
  truncated: boolean = false;

  constructor(path: string) {
    this.path = path;
  }

  read(): string {
    if (!fs.accessSync(this.path)) return '';
    const size = fs.statSync(this.path).size;
    if (size <= this.offset) return '';
    if (this.decodedBytes >= MAX_OUTPUT_BYTES) {
      this.truncated = true;
      this.offset = size;
      return '';
    }
    const length = Math.min(size - this.offset, 4096, MAX_OUTPUT_BYTES - this.decodedBytes);
    const buffer = new ArrayBuffer(length);
    const file = fs.openSync(this.path, fs.OpenMode.READ_ONLY);
    let read = 0;
    try {
      read = fs.readSync(file.fd, buffer, { offset: this.offset, length: length });
    } finally {
      fs.closeSync(file);
    }
    this.offset += read;
    this.decodedBytes += read;
    return this.decoder.decodeToString(new Uint8Array(buffer, 0, read), { stream: true });
  }

  hasMore(): boolean {
    return fs.accessSync(this.path) && fs.statSync(this.path).size > this.offset;
  }

  finish(): string {
    return this.decoder.decodeToString(new Uint8Array(0), { stream: false });
  }
}

export class InteropBackgroundRunner {
  private context: common.UIAbilityContext;
  private request: InteropRequest;
  private events: BackgroundEventWriter;
  private subscriber: commonEventManager.CommonEventSubscriber | null = null;
  private delayId: number = -1;
  private timer: number = -1;
  private pid: number = -1;
  private stopped: BackgroundFailure | null = null;
  private pendingReject: ((error: BackgroundFailure) => void) | null = null;
  private finished: boolean = false;
  private projectRoot: string;
  private work: string;
  private early: BackgroundCancelGate | null;

  constructor(context: common.UIAbilityContext, request: InteropRequest,
      early: BackgroundCancelGate | null = null) {
    this.context = context;
    this.request = request;
    this.early = early;
    this.events = new BackgroundEventWriter(request.sessionId, request.sessionToken);
    this.projectRoot = `${context.cacheDir}/qfli_interop/in/${request.sessionId}`;
    this.work = `${context.cacheDir}/qfli_interop/background_work/${request.sessionId}`;
  }

  /** Called after onDidForeground; the early background move may be in flight. */
  async run(hideWindow: () => Promise<void>): Promise<void> {
    let failure: BackgroundFailure | null = null;
    const startedAt = Date.now();
    // The gate was armed in onCreate, before this callback could run, so a
    // cancel published during the launch window is answered here instead of
    // being lost. It is consumed before any work starts.
    const early = this.early;
    this.early = null;
    if (early !== null && early.fired()) {
      this.stopped = new BackgroundFailure('cancelled', '后台运行已停止', 130);
    }
    try {
      this.timer = setTimeout(() => this.stop('timeout', '后台编译运行超时', 124), this.request.timeoutMs);
      this.subscriber = commonEventManager.createSubscriberSync({
        events: [BACKGROUND_CANCEL],
        publisherBundleName: BACKGROUND_STUDIO,
      });
      const subscriber = this.subscriber;
      const subscription = commonEventManager.subscribeToEvent(subscriber, (data) => this.receiveCancel(data));
      subscription.then(() => {
        if (this.finished || this.subscriber !== subscriber) {
          try {
            commonEventManager.unsubscribe(subscriber);
          } catch (error) {
            console.error('QFLI_BACKGROUND_LATE_UNSUBSCRIBE_FAILED');
          }
        }
      }).catch(() => {});
      await this.guard(subscription);
      // The runner's own subscription is live now. The early gate stayed
      // subscribed until this point, so a cancel published while this await
      // was pending was recorded by it. One check reads that cancel, then the
      // gate is closed in the finally below.
      if (early !== null && early.fired()) this.stop('cancelled', '后台运行已停止', 130);
      this.checkStopped();
      const allowance = await this.reserveAllowance();
      this.delayId = allowance.requestId;
      const budget = Math.min(this.request.timeoutMs - (Date.now() - startedAt),
        allowance.actualDelayTime - CLEANUP_RESERVE_MS);
      if (budget < 1000) {
        // Two unrelated causes can leave too little time. Name the one that
        // actually bound the run instead of blaming the system every time.
        const granted = allowance.actualDelayTime - CLEANUP_RESERVE_MS;
        const remaining = this.request.timeoutMs - (Date.now() - startedAt);
        throw new BackgroundFailure('timeout', remaining < granted
          ? '剩余运行时间不足，任务尚未开始' : '后台执行额度不足，请稍后重试', 124);
      }
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this.stop('timeout', '后台编译运行超时', 124), budget);
      // The ability waits for onDidForeground before calling run(). Its early
      // move may already be in flight. Reserve the allowance, then await that
      // same hide operation before progress or native work can start.
      await this.guard(hideWindow());
      await this.guard(this.events.send('accepted', '已接收后台运行请求'));
      if (allowance.actualDelayTime - CLEANUP_RESERVE_MS < this.request.timeoutMs) {
        await this.guard(this.events.send('progress', `系统后台额度限制为 ${Math.floor(budget / 1000)} 秒`));
      }
      if (this.request.action !== 'analyze') {
        await this.execute();
      }
      this.checkStopped();
    } catch (error) {
      failure = this.stopped ?? this.failure(error as Error);
    } finally {
      if (this.timer >= 0) clearTimeout(this.timer);
      this.timer = -1;
      // Success and cancellation acknowledge only a reaped child. If reaping
      // cannot be confirmed, report the failure without deleting owned files.
      const reaped = await this.stopAndReap();
      if (!reaped) failure = new BackgroundFailure('internal', '无法确认后台进程已退出');
      this.finished = true;
      if (reaped) this.cleanUp();
      try {
        if (failure === null) {
          await this.events.send('done', this.request.action === 'compile' ? '编译完成'
            : this.request.action === 'analyze' ? '能力探测完成' : '运行完成', 0);
        } else {
          await this.events.send('error', failure.message, failure.exitCode, failure.code);
        }
      } catch (error) {
        console.error(`QFLI_BACKGROUND_RESULT_FAILED ${(error as Error).message}`);
      }
      this.release();
      // The early gate stayed subscribed until the runner's own subscription
      // was live; it is released here for every path, including a stop that
      // happened before any work began.
      if (early !== null) early.close();
    }
  }

  cancel(): void {
    this.stop('cancelled', '后台运行已停止', 130);
  }

  canMinimize(): boolean {
    return this.delayId >= 0;
  }

  private async reserveAllowance(): Promise<backgroundTaskManager.DelaySuspendInfo> {
    // 9900002 covers several distinct causes and a retry must only apply to
    // the one the device reported: "not allow after the preset time of entering
    // background". Quota exhaustion and every other verification failure stop
    // immediately, so a retry never bypasses a limit.
    const startedAt = Date.now();
    for (let attempt = 0; attempt < 5; attempt++) {
      this.checkStopped();
      try {
        const allowed = backgroundTaskManager.requestSuspendDelay('Java 后台编译运行', () => {
          this.stop('timeout', '系统即将暂停后台任务', 124);
        });
        console.error(`QFLI_BG_ALLOWANCE ok attempt=${attempt} elapsed=${Date.now() - startedAt} delay=${allowed.actualDelayTime}`);
        return allowed;
      } catch (error) {
        const failure = error as BusinessError;
        // The code crosses layers, so its runtime type is recorded rather than
        // assumed. A string code would have silently skipped every retry under
        // a strict numeric comparison.
        const staleBackground = isStaleBackgroundRejection(failure);
        console.error(`QFLI_BG_ALLOWANCE attempt=${attempt} elapsed=${Date.now() - startedAt} ` +
          `codeType=${typeof failure.code} code=${`${failure.code}`} ` +
          `message=${`${failure.message}`} stale=${staleBackground}`);
        if (!staleBackground || attempt === 4) {
          throw new BackgroundFailure('internal', `${failure.message}（code=${`${failure.code}`}）`);
        }
        await this.guard(new Promise<void>((resolve) => setTimeout(resolve, 250)));
      }
    }
    throw new BackgroundFailure('internal', '后台执行额度申请失败');
  }

  /** Destruction may interrupt an await; stop the native child synchronously. */
  dispose(): void {
    this.cancel();
    this.release();
    // An ever-unstarted run still holds the gate subscription, which must not
    // outlive the ability that armed it.
    const early = this.early;
    this.early = null;
    if (early !== null) early.close();
  }

  private async execute(): Promise<void> {
    await this.guard(this.events.send('progress', '正在准备项目'));
    const preparation = prepareProject(this.context, this.request);
    // If platform decompression outlives a cancellation, remove its late files
    // when it settles. It can never proceed to compilation after guard rejects.
    preparation.then(() => {
      if (this.finished) this.cleanUp();
    }).catch(() => {
      if (this.finished) this.cleanUp();
    });
    const project = await this.guard(preparation);
    const layout = await this.guard(prepareJdk(this.context));
    this.checkStopped();
    fs.mkdirSync(this.work, true);
    const classes = `${this.work}/classes`;
    fs.mkdirSync(classes, true);
    await this.guard(this.events.send('progress', '正在编译 Java'));
    const compilerExit = await this.process(layout.home, layout.libraryDirectory, project.root, '/dev/null', 'javac',
      ['java', '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-d', classes].concat(project.sources));
    if (compilerExit !== 0) throw new BackgroundFailure('compile_failed', `编译失败（退出码 ${compilerExit}）`, compilerExit);
    if (this.request.action === 'compile') return;
    this.checkStopped();
    const stdinPath = `${this.work}/stdin.txt`;
    const input = fs.openSync(stdinPath, fs.OpenMode.CREATE | fs.OpenMode.WRITE_ONLY | fs.OpenMode.TRUNC);
    try {
      fs.writeSync(input.fd, this.request.stdin);
    } finally {
      fs.closeSync(input);
    }
    const mainClass = mainClassOf(fs.readTextSync(project.entry), this.request.entry);
    await this.guard(this.events.send('progress', '正在运行 Java'));
    const exitCode = await this.process(layout.home, layout.libraryDirectory, project.root, stdinPath, 'java',
      ['java', '-Dfile.encoding=UTF-8', '-Dstdout.encoding=UTF-8', '-Dstderr.encoding=UTF-8', '-classpath', classes, mainClass]);
    if (exitCode !== 0) throw new BackgroundFailure('run_failed', `程序退出码 ${exitCode}`, exitCode);
  }

  private async process(home: string, libraries: string, root: string, input: string,
      label: string, args: string[]): Promise<number> {
    this.checkStopped();
    const outputPath = `${this.work}/${label}.out`;
    const errorPath = `${this.work}/${label}.err`;
    this.pid = startJava(home, libraries, root, input, outputPath, errorPath, args);
    const output = new BackgroundOutput(outputPath);
    const errors = new BackgroundOutput(errorPath);
    let exitCode: number | null = null;
    while (exitCode === null) {
      this.checkStopped();
      exitCode = pollJava(this.pid);
      if (exitCode !== null) this.pid = -1;
      await this.forward(output, 'stdout');
      await this.forward(errors, 'stderr');
      if (exitCode === null) await this.guard(new Promise<void>((resolve) => setTimeout(resolve, POLL_MS)));
    }
    while (output.hasMore() || errors.hasMore()) {
      this.checkStopped();
      await this.forward(output, 'stdout');
      await this.forward(errors, 'stderr');
    }
    const finalOutput = output.finish();
    const finalError = errors.finish();
    if (finalOutput.length > 0) await this.guard(this.events.send('stdout', finalOutput));
    if (finalError.length > 0) await this.guard(this.events.send('stderr', finalError));
    if (output.truncated || errors.truncated) {
      await this.guard(this.events.send('progress', '输出已达 128 KiB，后续输出已省略'));
    }
    return exitCode;
  }

  private async forward(output: BackgroundOutput, kind: string): Promise<void> {
    const text = output.read();
    if (text.length > 0) await this.guard(this.events.send(kind, text));
  }

  private receiveCancel(data: commonEventManager.CommonEventData): void {
    if (data.event !== BACKGROUND_CANCEL || typeof data.data !== 'string' || data.data.length > 512) return;
    try {
      const request = JSON.parse(data.data) as CancelRequest;
      if (request.sessionId === this.request.sessionId && request.sessionToken === this.request.sessionToken) this.cancel();
    } catch (error) {
      // An invalid cancellation is not an instruction to stop another session.
    }
  }

  private stop(code: string, message: string, exitCode: number): void {
    if (this.finished || this.stopped !== null) return;
    this.stopped = new BackgroundFailure(code, message, exitCode);
    if (this.pid >= 0) {
      try {
        cancelJava(this.pid);
      } catch (error) {
        console.error('QFLI_BACKGROUND_CANCEL_FAILED');
      }
    }
    if (this.pendingReject !== null) this.pendingReject(this.stopped);
  }

  private checkStopped(): void {
    if (this.stopped !== null) throw this.stopped;
  }

  private guard<T>(operation: Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      const rejectStopped = (failure: BackgroundFailure): void => reject(failure);
      this.pendingReject = rejectStopped;
      operation.then((value: T) => {
        if (this.pendingReject === rejectStopped) this.pendingReject = null;
        if (this.stopped !== null) reject(this.stopped);
        else resolve(value);
      }).catch((error: Error) => {
        if (this.pendingReject === rejectStopped) this.pendingReject = null;
        reject(error);
      });
      if (this.stopped !== null) rejectStopped(this.stopped);
    });
  }

  private async stopAndReap(): Promise<boolean> {
    if (this.pid < 0) return true;
    const child = this.pid;
    try {
      cancelJava(child);
      const deadline = Date.now() + 1000;
      while (Date.now() < deadline) {
        if (pollJava(child) !== null) {
          this.pid = -1;
          return true;
        }
        await new Promise<void>((resolve) => setTimeout(resolve, POLL_MS));
      }
    } catch (error) {
      console.error('QFLI_BACKGROUND_REAP_FAILED');
    }
    return false;
  }

  private failure(error: Error): BackgroundFailure {
    if (error instanceof BackgroundFailure) return error;
    if (error instanceof Refusal) return new BackgroundFailure(error.code, error.message);
    return new BackgroundFailure('internal', error.message || '后台运行失败');
  }

  private cleanUp(): void {
    // Late preparation callbacks also use this method. A still-owned native
    // child keeps its payload, work directory and ZIP until exit is confirmed.
    if (this.pid >= 0) return;
    for (const path of [this.projectRoot, this.work]) {
      try {
        if (fs.accessSync(path)) fs.rmdirSync(path);
      } catch (error) {
        console.error('QFLI_BACKGROUND_CLEANUP_FAILED');
      }
    }
    try {
      if (fs.accessSync(`${this.projectRoot}.zip`)) fs.unlinkSync(`${this.projectRoot}.zip`);
    } catch (error) {
      console.error('QFLI_BACKGROUND_ZIP_CLEANUP_FAILED');
    }
  }

  private release(): void {
    if (this.timer >= 0) clearTimeout(this.timer);
    this.timer = -1;
    if (this.subscriber !== null) {
      try {
        commonEventManager.unsubscribe(this.subscriber);
      } catch (error) {
        console.error('QFLI_BACKGROUND_UNSUBSCRIBE_FAILED');
      }
      this.subscriber = null;
    }
    if (this.delayId >= 0) {
      try {
        backgroundTaskManager.cancelSuspendDelay(this.delayId);
      } catch (error) {
        console.error('QFLI_BACKGROUND_RELEASE_FAILED');
      }
      this.delayId = -1;
    }
  }
}
