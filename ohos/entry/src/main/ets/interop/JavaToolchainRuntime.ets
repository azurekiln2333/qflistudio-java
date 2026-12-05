/** Compile-only Java runtime for the accepted shared receiver contract. */
import { common } from '@kit.AbilityKit';
import { fileIo as fs } from '@kit.CoreFileKit';
import { util } from '@kit.ArkTS';
import { startJava, pollJava, cancelJava } from 'libqfli_jdk_layout.so';
import { prepareJdk } from '../entryability/JavaBridge';
import { isConfirmedJavaToolchainPublicationRollback } from './JavaToolchainPublication';
import {
  ReceiverAction, ReceiverArtifact, ReceiverArtifactAbi, ReceiverArtifactDescriptor,
  ReceiverArtifactRunMode, ReceiverExecutionContext, ReceiverFile, ReceiverGrantRecord,
  ReceiverInputFallback, ReceiverInputOverlay, ReceiverPurpose, ReceiverRequest,
  ReceiverRuntimeHandle, ReceiverRuntimeOutcome, ReceiverRuntimeReason, ReceiverStopOutcome,
  ReceiverStopReason, StdinPolicy, STUDIO_BUNDLE, boundReceiverText, sameBinding,
  validateOwnIdentity, validateProjectRoot, validateRelativePath,
} from './shared/core/index';

const POLL_INTERVAL_MS = 40;
const MAX_STOP_WAIT_MS = 5000;
const MAX_INPUT_FILES = 64;
const MAX_INPUT_BYTES = 262144;
const MAX_ARTIFACT_FILES = 64;
const MAX_ARTIFACT_BYTES = 32 * 1024 * 1024;
const ROOT_DIRECTORY = 'qfli_toolchain_runtime';

type RuntimeStart = (request: ReceiverRequest, execution: ReceiverExecutionContext) => ReceiverRuntimeHandle;

interface CapturedText {
  readonly text: string;
  readonly truncated: boolean;
}

interface OwnedWork {
  readonly root: string;
  inode: string | null;
  removalStarted: boolean;
}

interface RuntimeFile {
  readonly relative: string;
  readonly path: string;
  readonly inode: string;
  readonly size: number;
}

function fail(message: string): never {
  throw new Error(message);
}

function safeNow(now: () => number): number {
  const value = now();
  if (!Number.isSafeInteger(value) || value < 0) fail('clock_unavailable');
  return value;
}

function isWithin(path: string, root: string): boolean {
  return path === root || path.startsWith(root + '/');
}

function validateRequest(request: ReceiverRequest, execution: ReceiverExecutionContext): ReceiverFile[] {
  if (request.legacy || request.purpose !== ReceiverPurpose.execute || request.action !== ReceiverAction.compile ||
      request.language !== 'java' || request.stdinPresent || request.stdinBytes.length !== 0 ||
      request.argv.length !== 0 || request.options.size !== 0 ||
      !request.entry.endsWith('.java') || !validateRelativePath(request.entry) ||
      request.files.length === 0 || request.files.length > MAX_INPUT_FILES ||
      !/^[0-9a-f]{32}$/.test(request.sessionId) || !/^[0-9a-f]{64}$/.test(request.sessionToken) ||
      !Number.isSafeInteger(request.generation) || request.generation < 1 ||
      !Number.isSafeInteger(request.timeoutMs) || request.timeoutMs < 1000 || request.timeoutMs > 120000 ||
      !sameBinding(request, execution.binding) || request.caller.bundle !== STUDIO_BUNDLE ||
      !validateProjectRoot(execution.projectRoot) ||
      !Number.isSafeInteger(execution.deadlineMs) || execution.deadlineMs < 0 ||
      execution.input.stdinPresent || execution.input.bytes.length !== 0 ||
      execution.input.policy !== StdinPolicy.none || execution.input.fallback !== ReceiverInputFallback.eof ||
      execution.input.overlay !== ReceiverInputOverlay.none || !execution.input.eof) {
    fail('unsupported_runtime_request');
  }
  validateOwnIdentity(execution.binding.receiver, request.expectedReceiverBundle);
  const files: ReceiverFile[] = [];
  let total = 0;
  for (const file of request.files) {
    total += file.bytes.length;
    if (!validateRelativePath(file.path) || total > MAX_INPUT_BYTES) fail('invalid_compile_sources');
    const copy: ReceiverFile = { path: file.path, bytes: new Uint8Array(file.bytes) };
    files.push(copy);
  }
  files.sort((left: ReceiverFile, right: ReceiverFile) => left.path < right.path ? -1 : left.path > right.path ? 1 : 0);
  for (let index = 0; index < files.length; index++) {
    for (let previous = 0; previous < index; previous++) {
      if (files[index].path === files[previous].path || files[index].path.startsWith(files[previous].path + '/')) {
        fail('invalid_compile_sources');
      }
    }
  }
  if (!files.some((file: ReceiverFile) => file.path === request.entry)) fail('invalid_compile_sources');
  return files;
}

/** Failed closes retain the exact SDK File owner rather than an unowned numeric fd. */
class RuntimeReaders {
  private readonly opened: fs.File[] = [];
  private readonly onFailure: () => void;

  constructor(onFailure: () => void) { this.onFailure = onFailure; }

  failed(): void { this.onFailure(); }

  open(path: string): fs.File {
    try {
      const file = fs.openSync(path, fs.OpenMode.READ_ONLY | fs.OpenMode.NOFOLLOW);
      this.opened.push(file);
      return file;
    } catch (error) {
      this.failed();
      if (error instanceof Error) throw error;
      throw new Error('runtime_file_open_failed');
    }
  }

  close(file: fs.File): void {
    try {
      fs.closeSync(file);
      const index = this.opened.indexOf(file);
      if (index >= 0) this.opened.splice(index, 1);
    } catch (error) {
      this.failed();
      if (error instanceof Error) throw error;
      throw new Error('runtime_file_close_failed');
    }
  }

  closePending(): void {
    let failed = false;
    const pending: fs.File[] = this.opened.slice();
    for (const file of pending) {
      try { this.close(file); } catch { failed = true; }
    }
    if (failed) fail('runtime_file_close_unconfirmed');
  }
}

/** A read failure preserves its owner until closure can be confirmed or retried. */
function readRegularFile(file: RuntimeFile, checkLive: () => void, readers: RuntimeReaders): Uint8Array {
  const opened = readers.open(file.path);
  try {
    const before = fs.statSync(opened.fd);
    if (!before.isFile() || before.ino.toString() !== file.inode || Number(before.size) !== file.size) {
      fail('runtime_file_changed');
    }
    const buffer = new ArrayBuffer(file.size);
    let offset = 0;
    while (offset < file.size) {
      checkLive();
      const capacity = Math.min(64 * 1024, file.size - offset);
      const chunk = new ArrayBuffer(capacity);
      const count = fs.readSync(opened.fd, chunk, { offset, length: capacity });
      if (!Number.isSafeInteger(count) || count <= 0 || count > capacity) fail('runtime_file_read_failed');
      new Uint8Array(buffer, offset, count).set(new Uint8Array(chunk, 0, count));
      offset += count;
    }
    const after = fs.statSync(opened.fd);
    const current = fs.lstatSync(file.path);
    if (!after.isFile() || !current.isFile() || after.ino.toString() !== file.inode ||
        current.ino.toString() !== file.inode || Number(after.size) !== file.size || Number(current.size) !== file.size) {
      fail('runtime_file_changed');
    }
    checkLive();
    return new Uint8Array(buffer);
  } catch (error) {
    readers.failed();
    if (error instanceof Error) throw error;
    throw new Error('runtime_file_read_failed');
  } finally {
    readers.close(opened);
  }
}

/** Recursion is explicit so no symlink directory is followed by listFileSync. */
function inventory(root: string, expected: readonly ReceiverFile[] | null,
    output: boolean, checkLive: () => void): RuntimeFile[] {
  if (!fs.lstatSync(root).isDirectory()) fail('runtime_directory_invalid');
  const directories: string[] = [''];
  const files: RuntimeFile[] = [];
  let total = 0;
  while (directories.length > 0) {
    checkLive();
    const directory = directories.pop() as string;
    const names = fs.listFileSync(directory.length === 0 ? root : root + '/' + directory);
    for (const name of names) {
      checkLive();
      if (name.indexOf('/') >= 0) fail('runtime_inventory_invalid');
      const relative = directory.length === 0 ? name : directory + '/' + name;
      if (!validateRelativePath(relative)) fail('runtime_inventory_invalid');
      const path = root + '/' + relative;
      const info = fs.lstatSync(path);
      if (info.isDirectory()) {
        if (expected !== null && !expected.some((file: ReceiverFile) => file.path.startsWith(relative + '/'))) {
          fail('runtime_stage_changed');
        }
        directories.push(relative);
      } else if (info.isFile()) {
        const size = Number(info.size);
        const countLimit = output ? MAX_ARTIFACT_FILES : MAX_INPUT_FILES;
        const byteLimit = output ? MAX_ARTIFACT_BYTES : MAX_INPUT_BYTES;
        if (!Number.isSafeInteger(size) || size < 0 || size > byteLimit || files.length >= countLimit) {
          fail('runtime_output_limit');
        }
        total += size;
        if (total > byteLimit) fail('runtime_output_limit');
        if (output && (!relative.endsWith('.class') || size < 8 || !validateRelativePath('classes/' + relative))) {
          fail('runtime_nonclass_output');
        }
        const file: RuntimeFile = { relative, path, inode: info.ino.toString(), size };
        // The SDK exposes ino, not nlink; reject aliases visible in this inventory.
        if (files.some((known: RuntimeFile) => known.inode === file.inode)) fail('runtime_file_alias');
        files.push(file);
      } else {
        fail('runtime_nonregular_file');
      }
    }
  }
  files.sort((left: RuntimeFile, right: RuntimeFile) => left.relative < right.relative ? -1 : left.relative > right.relative ? 1 : 0);
  return files;
}

function compileSources(projectRoot: string, expected: readonly ReceiverFile[], checkLive: () => void,
    readers: RuntimeReaders): string[] {
  const actual = inventory(projectRoot, expected, false, checkLive);
  if (actual.length !== expected.length) fail('runtime_stage_changed');
  const sources: string[] = [];
  for (let index = 0; index < actual.length; index++) {
    const file = actual[index];
    const declared = expected[index];
    if (file.relative !== declared.path || file.size !== declared.bytes.length) fail('runtime_stage_changed');
    const bytes = readRegularFile(file, checkLive, readers);
    for (let offset = 0; offset < bytes.length; offset++) {
      if (bytes[offset] !== declared.bytes[offset]) fail('runtime_stage_changed');
    }
    if (file.relative.endsWith('.java')) sources.push(file.path);
  }
  if (sources.length === 0) fail('invalid_compile_sources');
  return sources;
}

class Utf8Capture {
  private readonly path: string;
  private readonly readers: RuntimeReaders;
  private offset: number = 0;
  private inode: string | null = null;
  private readonly decoder: util.TextDecoder = util.TextDecoder.create('utf-8', { fatal: true });
  private kept: string = '';
  private truncated: boolean = false;
  private finished: boolean = false;

  constructor(path: string, readers: RuntimeReaders) {
    this.path = path;
    this.readers = readers;
  }

  private append(text: string): void {
    if (this.truncated) return;
    const bounded = boundReceiverText(this.kept + text);
    this.kept = bounded.text;
    this.truncated = this.truncated || bounded.truncated;
  }

  drain(): void {
    if (this.finished || !fs.accessSync(this.path)) return;
    const info = fs.lstatSync(this.path);
    const size = Number(info.size);
    if (!info.isFile() || !Number.isSafeInteger(size) || size < this.offset ||
        (this.inode !== null && this.inode !== info.ino.toString())) fail('runtime_output_changed');
    this.inode = info.ino.toString();
    const opened = this.readers.open(this.path);
    try {
      const current = fs.statSync(opened.fd);
      if (!current.isFile() || current.ino.toString() !== this.inode || Number(current.size) < size) {
        fail('runtime_output_changed');
      }
      while (this.offset < size) {
        const capacity = Math.min(4096, size - this.offset);
        const buffer = new ArrayBuffer(capacity);
        const count = fs.readSync(opened.fd, buffer, { offset: this.offset, length: capacity });
        if (!Number.isSafeInteger(count) || count <= 0 || count > capacity) fail('runtime_output_read_failed');
        this.append(this.decoder.decodeToString(new Uint8Array(buffer, 0, count), { stream: true }));
        this.offset += count;
      }
    } finally {
      this.readers.close(opened);
    }
  }

  finish(required: boolean): CapturedText {
    if (!this.finished) {
      if (required && !fs.accessSync(this.path)) fail('runtime_output_missing');
      this.drain();
      this.append(this.decoder.decodeToString(new Uint8Array(0)));
      this.finished = true;
    }
    const result: CapturedText = { text: this.kept, truncated: this.truncated };
    return result;
  }
}

function combineText(stdout: CapturedText, stderr: CapturedText): CapturedText {
  const text = stdout.text + (stderr.text.length === 0 ? '' : (stdout.text.length === 0 ? '' : '\n') + '[stderr]\n' + stderr.text);
  const bounded = boundReceiverText(text);
  const result: CapturedText = { text: bounded.text,
    truncated: stdout.truncated || stderr.truncated || bounded.truncated };
  return result;
}

class JavaCompileRuntime implements ReceiverRuntimeHandle {
  readonly completion: Promise<ReceiverRuntimeOutcome>;
  private readonly context: common.UIAbilityContext;
  private readonly request: ReceiverRequest;
  private readonly execution: ReceiverExecutionContext;
  private readonly files: readonly ReceiverFile[];
  private readonly now: () => number;
  private readonly sha256: (bytes: Uint8Array) => string;
  private stopReason: ReceiverStopReason | null = null;
  private handle: number | null = null;
  private terminalExit: number | null = null;
  private launchMayBeLive: boolean = false;
  private work: OwnedWork | null = null;
  private stdout: Utf8Capture | null = null;
  private stderr: Utf8Capture | null = null;
  private outputFailed: boolean = false;
  private ioFailurePending: boolean = false;
  private readonly readers: RuntimeReaders = new RuntimeReaders(() => { this.ioFailurePending = true; });
  private monitor: Promise<number> | null = null;
  private cleanup: Promise<ReceiverStopOutcome> | null = null;
  private released: boolean = false;
  private publication: Promise<ReceiverGrantRecord> | null = null;
  private publicationSettled: boolean = true;
  private publicationFailed: boolean = false;
  private cancelSent: boolean = false;
  private wake: (() => void) | null = null;

  constructor(context: common.UIAbilityContext, request: ReceiverRequest,
      execution: ReceiverExecutionContext, files: readonly ReceiverFile[],
      now: () => number, sha256: (bytes: Uint8Array) => string) {
    this.context = context;
    this.request = request;
    this.execution = execution;
    this.files = files;
    this.now = now;
    this.sha256 = sha256;
    // No asynchronous preparation or native launch starts before the handle is returned.
    this.completion = Promise.resolve().then(() => this.run());
    this.completion.catch(() => {});
  }

  private checkLive(): void {
    if (this.stopReason === null && safeNow(this.now) >= this.execution.deadlineMs) this.requestStop(ReceiverStopReason.timeout);
    if (this.stopReason !== null) fail('runtime_stopped');
  }

  private requestStop(reason: ReceiverStopReason): void {
    if (this.stopReason === null) this.stopReason = reason;
    if (this.handle !== null && this.terminalExit === null && !this.cancelSent) {
      // A failed request is retryable; it never becomes a stopped receipt.
      try { cancelJava(this.handle); this.cancelSent = true; } catch {}
    }
    if (this.wake !== null) this.wake();
  }

  private async pause(): Promise<void> {
    await new Promise<void>((resolve) => {
      let settled = false;
      const finish = (): void => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        this.wake = null;
        resolve();
      };
      const timer = setTimeout(finish, POLL_INTERVAL_MS);
      this.wake = finish;
    });
  }

  private waitForNative(): Promise<number> {
    if (this.terminalExit !== null) return Promise.resolve(this.terminalExit);
    if (this.monitor !== null) return this.monitor;
    const attempt = Promise.resolve().then(() => this.monitorNative());
    this.monitor = attempt;
    attempt.then(() => { if (this.monitor === attempt) this.monitor = null; },
      () => { if (this.monitor === attempt) this.monitor = null; });
    return attempt;
  }

  private async monitorNative(): Promise<number> {
    if (this.handle === null) fail('runtime_handle_missing');
    let stopDeadline: number | null = null;
    let stopPolls = 0;
    while (this.terminalExit === null) {
      let exit: number | null = null;
      try { exit = pollJava(this.handle); } catch (error) {
        this.ioFailurePending = true;
        if (error instanceof Error) throw error;
        throw new Error('runtime_poll_failed');
      }
      if (exit !== null) {
        if (!Number.isInteger(exit) || exit < 0 || exit > 255) fail('runtime_exit_invalid');
        // Native integer means private descendant drain, supervisor reap and FD close.
        this.terminalExit = exit;
        this.launchMayBeLive = false;
        break;
      }
      try {
        if (this.stdout !== null) this.stdout.drain();
        if (this.stderr !== null) this.stderr.drain();
      } catch {
        this.outputFailed = true;
        this.ioFailurePending = true;
        this.requestStop(ReceiverStopReason.receiverError);
      }
      if (this.stopReason === null && safeNow(this.now) >= this.execution.deadlineMs) this.requestStop(ReceiverStopReason.timeout);
      if (this.stopReason !== null) {
        this.requestStop(this.stopReason);
        if (stopDeadline === null) stopDeadline = safeNow(this.now) + MAX_STOP_WAIT_MS;
        if (safeNow(this.now) >= stopDeadline || stopPolls++ >= MAX_STOP_WAIT_MS / POLL_INTERVAL_MS) {
          fail('runtime_stop_unconfirmed');
        }
      }
      await this.pause();
    }
    if (this.terminalExit === null) fail('runtime_stop_unconfirmed');
    return this.terminalExit;
  }

  private allocateWork(): OwnedWork {
    if (!validateProjectRoot(this.context.cacheDir) || !fs.lstatSync(this.context.cacheDir).isDirectory()) {
      fail('runtime_cache_invalid');
    }
    const base = this.context.cacheDir + '/' + ROOT_DIRECTORY;
    if (isWithin(base, this.execution.projectRoot) || isWithin(this.execution.projectRoot, base)) {
      fail('runtime_stage_overlap');
    }
    // The shared namespace is never recursively removed by a runtime instance.
    if (!fs.accessSync(base)) fs.mkdirSync(base);
    if (!fs.lstatSync(base).isDirectory()) fail('runtime_cache_invalid');
    const prefix = base + '/' + this.request.sessionId + '-' + this.request.generation + '-';
    // mkdtempSync atomically creates the fresh leaf; no preexisting directory is adopted.
    const root = fs.mkdtempSync(prefix + 'XXXXXX');
    const work: OwnedWork = { root, inode: null, removalStarted: false };
    this.work = work;
    const info = fs.lstatSync(root);
    if (!info.isDirectory()) fail('runtime_work_ownership_lost');
    work.inode = info.ino.toString();
    if (!root.startsWith(prefix) || isWithin(root, this.execution.projectRoot) || isWithin(this.execution.projectRoot, root)) {
      fail('runtime_stage_overlap');
    }
    return work;
  }

  private assertOwned(work: OwnedWork): void {
    const info = fs.lstatSync(work.root);
    if (work.inode === null || !info.isDirectory() || info.ino.toString() !== work.inode) {
      fail('runtime_work_ownership_lost');
    }
  }

  private collectArtifacts(work: OwnedWork): ReceiverArtifact[] {
    this.assertOwned(work);
    // Inventory ALL counts and sizes before opening any class payload.
    const files = inventory(work.root + '/classes', null, true, () => this.checkLive());
    if (files.length === 0) fail('runtime_nonclass_output');
    const artifacts: ReceiverArtifact[] = [];
    for (let index = 0; index < files.length; index++) {
      const file = files[index];
      const bytes = readRegularFile(file, () => this.checkLive(), this.readers);
      if (bytes[0] !== 0xca || bytes[1] !== 0xfe || bytes[2] !== 0xba || bytes[3] !== 0xbe) {
        fail('runtime_nonclass_output');
      }
      const digest = this.sha256(bytes);
      if (!/^[0-9a-f]{64}$/.test(digest)) fail('runtime_digest_invalid');
      const path = 'classes/' + file.relative;
      const descriptor: ReceiverArtifactDescriptor = { id: 'java-class-' + (index + 1).toString().padStart(4, '0'), path,
        type: 'java-class', size: bytes.length, sha256: digest,
        abi: ReceiverArtifactAbi.none, runMode: ReceiverArtifactRunMode.vm };
      const artifact: ReceiverArtifact = { path, bytes, descriptor };
      artifacts.push(artifact);
    }
    this.checkLive();
    this.assertOwned(work);
    return artifacts;
  }

  private captured(): CapturedText {
    const empty: CapturedText = { text: '', truncated: false };
    let out = empty;
    let err = empty;
    try { if (this.stdout !== null) out = this.stdout.finish(this.handle !== null); } catch {
      this.outputFailed = true; this.ioFailurePending = true;
    }
    try { if (this.stderr !== null) err = this.stderr.finish(this.handle !== null); } catch {
      this.outputFailed = true; this.ioFailurePending = true;
    }
    return combineText(out, err);
  }

  private outcome(exitCode: number, reason: ReceiverRuntimeReason): ReceiverRuntimeOutcome {
    const text = this.captured();
    const result: ReceiverRuntimeOutcome = { exitCode: this.outputFailed ? 1 : exitCode,
      reason: this.outputFailed ? ReceiverRuntimeReason.receiverError : reason,
      text: text.text, outputTruncated: text.truncated };
    return result;
  }

  private stoppedOutcome(): ReceiverRuntimeOutcome {
    const timedOut = this.stopReason === ReceiverStopReason.timeout;
    return this.outcome(timedOut ? 124 : 130,
      timedOut || this.stopReason === ReceiverStopReason.receiverError ? ReceiverRuntimeReason.receiverError : ReceiverRuntimeReason.close);
  }

  private async run(): Promise<ReceiverRuntimeOutcome> {
    try {
      this.checkLive();
      const layout = await prepareJdk(this.context);
      this.checkLive();
      if (!validateProjectRoot(layout.home) || !validateProjectRoot(layout.libraryDirectory)) fail('runtime_layout_invalid');
      const sources = compileSources(this.execution.projectRoot, this.files, () => this.checkLive(), this.readers);
      const work = this.allocateWork();
      const classes = work.root + '/classes';
      fs.mkdirSync(classes);
      const stdoutPath = work.root + '/javac.stdout';
      const stderrPath = work.root + '/javac.stderr';
      this.stdout = new Utf8Capture(stdoutPath, this.readers);
      this.stderr = new Utf8Capture(stderrPath, this.readers);
      const args: string[] = ['java', '-Xmx256m', '-XX:-UsePerfData', '-Dfile.encoding=UTF-8',
        '-Djava.io.tmpdir=' + layout.home + '/tmp', '-m', 'jdk.compiler/com.sun.tools.javac.Main',
        '--release', '17', '-encoding', 'UTF-8', '-proc:none', '-implicit:none',
        '-classpath', classes, '-d', classes, ...sources];
      this.checkLive();
      this.launchMayBeLive = true;
      let nativeHandle = 0;
      try {
        nativeHandle = startJava(layout.home, layout.libraryDirectory, this.execution.projectRoot,
          '/dev/null', stdoutPath, stderrPath, args);
      } catch (error) {
        // Native Start throws only before the callback launch commit.
        this.launchMayBeLive = false;
        if (error instanceof Error) throw error;
        fail('runtime_start_failed');
      }
      if (!Number.isSafeInteger(nativeHandle) || nativeHandle <= 0 || nativeHandle > 0x7fffffff) {
        fail('runtime_handle_invalid');
      }
      this.handle = nativeHandle;
      if (this.stopReason !== null) this.requestStop(this.stopReason);
      const exit = await this.waitForNative();
      if (this.stopReason !== null) return this.stoppedOutcome();
      this.checkLive();
      this.captured();
      if (this.outputFailed) fail('runtime_output_read_failed');
      if (exit !== 0) return this.outcome(exit, ReceiverRuntimeReason.programExit);
      compileSources(this.execution.projectRoot, this.files, () => this.checkLive(), this.readers);
      const artifacts = this.collectArtifacts(work);
      this.checkLive();
      // This run began in a Promise continuation after the synchronous handle returned.
      this.publicationSettled = false;
      try {
        this.publication = this.execution.publishArtifacts(artifacts);
        await this.publication;
      } catch (error) {
        // Only the Java bridge can attest this exact attempt's completed rollback.
        this.publicationFailed = !(error instanceof Error &&
          isConfirmedJavaToolchainPublicationRollback(error, this.execution.binding, artifacts));
        if (error instanceof Error) throw error;
        throw new Error('runtime_publication_failed');
      } finally {
        this.publicationSettled = true;
      }
      this.checkLive();
      return this.outcome(0, ReceiverRuntimeReason.completed);
    } catch (error) {
      if (this.stopReason === null) this.requestStop(ReceiverStopReason.receiverError);
      if (this.handle !== null && this.terminalExit === null) {
        // Errors never discard an owned native handle or its scratch directory.
        await this.waitForNative();
      }
      if (this.launchMayBeLive) fail('runtime_stop_unconfirmed');
      if (this.stopReason !== ReceiverStopReason.receiverError) return this.stoppedOutcome();
      const outcome = this.outcome(1, ReceiverRuntimeReason.receiverError);
      if (error instanceof Error && outcome.text.length === 0) {
        const text = boundReceiverText(error.message);
        const failed: ReceiverRuntimeOutcome = { exitCode: 1, reason: ReceiverRuntimeReason.receiverError,
          text: text.text, outputTruncated: text.truncated };
        return failed;
      }
      return outcome;
    }
  }

  stopAndRelease(reason: ReceiverStopReason): Promise<ReceiverStopOutcome> {
    if (this.released) {
      const released: ReceiverStopOutcome = { runtimeStopped: true, resourcesReleased: true };
      return Promise.resolve(released);
    }
    this.requestStop(reason);
    if (this.cleanup !== null) return this.cleanup;
    // Publish the shared attempt before invoking cleanup callbacks.
    const attempt = Promise.resolve().then(() => this.release());
    this.cleanup = attempt;
    attempt.then(() => { if (this.cleanup === attempt) this.cleanup = null; },
      () => { if (this.cleanup === attempt) this.cleanup = null; });
    return attempt;
  }

  private async release(): Promise<ReceiverStopOutcome> {
    let stopped = false;
    try {
      // Shared JDK preparation and artifact publication must actually quiesce.
      try { await this.completion; } catch {}
      if (this.handle !== null && this.terminalExit === null) await this.waitForNative();
      stopped = !this.launchMayBeLive && (this.handle === null || this.terminalExit !== null);
      if (!stopped || !this.publicationSettled || this.publicationFailed) {
        return { runtimeStopped: stopped, resourcesReleased: false };
      }
      const failedAttempt = this.ioFailurePending;
      this.ioFailurePending = false;
      this.readers.closePending();
      this.captured();
      if (failedAttempt || this.ioFailurePending) {
        this.ioFailurePending = false;
        return { runtimeStopped: stopped, resourcesReleased: false };
      }
      if (this.work !== null) {
        const work = this.work;
        if (work.removalStarted && !fs.accessSync(work.root)) {
          this.work = null;
        } else {
          this.assertOwned(work);
          work.removalStarted = true;
          fs.rmdirSync(work.root);
          if (fs.accessSync(work.root)) fail('runtime_work_remove_failed');
          this.work = null;
        }
      }
      this.released = true;
      return { runtimeStopped: true, resourcesReleased: true };
    } catch {
      this.ioFailurePending = false;
      return { runtimeStopped: stopped, resourcesReleased: false };
    }
  }
}

export function createJavaToolchainStartRuntime(context: common.UIAbilityContext,
    monotonicNow: () => number, sha256: (bytes: Uint8Array) => string): RuntimeStart {
  return (request: ReceiverRequest, execution: ReceiverExecutionContext): ReceiverRuntimeHandle => {
    const files = validateRequest(request, execution);
    const now = safeNow(monotonicNow);
    if (now >= execution.deadlineMs || execution.deadlineMs - now > request.timeoutMs) fail('runtime_deadline_elapsed');
    return new JavaCompileRuntime(context, request, execution, files, monotonicNow, sha256);
  };
}
