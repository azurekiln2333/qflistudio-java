/**
 * Bounded raw-DEFLATE owner for the Java OHOS receiver stage.
 *
 * Each successful member uses a fresh Zip and private, exactly sized buffers.
 * Only confirmed native teardown permits copying actual output into the caller
 * view. Failed teardown retains the Zip and private buffers for serialized
 * release retries. An unconfirmed init stays retained without attempting End.
 * These SDK/upstream mechanics are not evidence of device execution.
 */
import zlib from '@ohos.zlib';
import { ReceiverPreparationControl } from './shared/core/index';
import { JavaRawInflate, JavaRawInflateResult } from './JavaToolchainZip';

const MAX_INPUT_BYTES = 1024 * 1024;
const MAX_OUTPUT_BYTES = 262145;
const RAW_WINDOW_BITS = -15;
const OK = 0;
const STREAM_END = 1;

const ERROR_INPUT = 'java_raw_inflate_input';
const ERROR_OUTPUT = 'java_raw_inflate_output';
const ERROR_STOPPED = 'java_raw_inflate_stopped';
const ERROR_STREAM = 'java_raw_inflate_stream';
const ERROR_STATUS = 'java_raw_inflate_status';
const ERROR_RESULT = 'java_raw_inflate_result';
const ERROR_CLOSED = 'java_raw_inflate_closed';

// initialized includes a failed End: init is confirmed, teardown is not.
// uncertain init has no recovery receipt and must not be Ended speculatively.
type NativeOwnership = 'none' | 'uncertain' | 'initialized';

export interface JavaToolchainRawInflater {
  readonly inflateRaw: JavaRawInflate;
  release(): Promise<boolean>;
}

function fail(message: string): never {
  throw new Error(message);
}

function checkControl(control: ReceiverPreparationControl): void {
  if (control.stopReason() !== null) fail(ERROR_STOPPED);
}

function validCount(value: number): boolean {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
}

function readCounters(snapshot: zlib.ZStream, inputLength: number,
    outputCapacity: number): JavaRawInflateResult {
  if (snapshot === null || snapshot === undefined) fail(ERROR_RESULT);
  const availableIn = snapshot.availableIn;
  const totalIn = snapshot.totalIn;
  const availableOut = snapshot.availableOut;
  const totalOut = snapshot.totalOut;
  if (availableIn === undefined || totalIn === undefined || availableOut === undefined || totalOut === undefined) {
    fail(ERROR_RESULT);
  }
  if (!validCount(availableIn) || !validCount(totalIn) || !validCount(availableOut) || !validCount(totalOut) ||
      availableIn > inputLength || totalIn > inputLength ||
      availableOut > outputCapacity || totalOut > outputCapacity ||
      availableIn + totalIn !== inputLength || availableOut + totalOut !== outputCapacity ||
      availableIn !== 0 || totalIn !== inputLength) {
    fail(ERROR_RESULT);
  }
  // The parser's declared-size-plus-one guard normally leaves spare capacity.
  // Genuine STREAM_END and conservation, not exhausted output, define success.
  const result: JavaRawInflateResult = { inputConsumed: totalIn, outputWritten: totalOut };
  return result;
}

class BoundedRawInflater implements JavaToolchainRawInflater {
  readonly inflateRaw: JavaRawInflate;
  private zip: zlib.Zip | null = null;
  private privateInput: ArrayBuffer | null = null;
  private privateOutput: ArrayBuffer | null = null;
  private ownership: NativeOwnership = 'none';
  private closed: boolean = false;
  private failed: boolean = false;
  private worker: Promise<JavaRawInflateResult> | null = null;
  private releasePending: Promise<boolean> | null = null;

  constructor() {
    // The parser passes this member as an unbound callback.
    this.inflateRaw = (input: Uint8Array, output: Uint8Array,
      control: ReceiverPreparationControl): Promise<JavaRawInflateResult> => this.inflate(input, output, control);
  }

  private checkLive(control: ReceiverPreparationControl): void {
    checkControl(control);
    if (this.closed) fail(ERROR_CLOSED);
  }

  private inflate(input: Uint8Array, output: Uint8Array,
      control: ReceiverPreparationControl): Promise<JavaRawInflateResult> {
    if (this.closed || this.worker !== null) return Promise.reject(new Error(ERROR_CLOSED));
    if (this.failed) return Promise.reject(new Error(ERROR_STREAM));
    try {
      if (!(input instanceof Uint8Array)) fail(ERROR_INPUT);
      if (!(output instanceof Uint8Array)) fail(ERROR_OUTPUT);
      const inputLength = input.byteLength;
      const outputCapacity = output.byteLength;
      if (inputLength > MAX_INPUT_BYTES) fail(ERROR_INPUT);
      if (outputCapacity === 0 || outputCapacity > MAX_OUTPUT_BYTES) fail(ERROR_OUTPUT);
      this.checkLive(control);
      // Snapshot only the input view, before scheduling any native work.
      const privateInput = new ArrayBuffer(inputLength);
      const privateOutput = new ArrayBuffer(outputCapacity);
      new Uint8Array(privateInput).set(input);
      this.privateInput = privateInput;
      this.privateOutput = privateOutput;
      const attempt = Promise.resolve().then(() => this.run(output, inputLength, outputCapacity, control));
      this.worker = attempt;
      attempt.then(() => {
        if (this.worker === attempt) this.worker = null;
      }, () => {
        this.failed = true;
        if (this.worker === attempt) this.worker = null;
      });
      return attempt;
    } catch (error) {
      this.failed = true;
      this.clearNative();
      return Promise.reject(error instanceof Error ? error : new Error(ERROR_STREAM));
    }
  }

  private async run(output: Uint8Array, inputLength: number, outputCapacity: number,
      control: ReceiverPreparationControl): Promise<JavaRawInflateResult> {
    // Local output remains readable after End clears the class ownership fields.
    // Failed End leaves those fields intact after this Promise settles.
    const privateOutput = this.privateOutput;
    let result: JavaRawInflateResult | null = null;
    let failure: Error | null = null;
    try {
      // release() or a delayed deadline can win before this scheduled worker.
      this.checkLive(control);
      const privateInput = this.privateInput;
      if (privateInput === null || privateOutput === null) fail(ERROR_RESULT);
      const zip = zlib.createZipSync();
      this.zip = zip;
      const descriptor: zlib.ZStream = { nextIn: privateInput, availableIn: inputLength,
        nextOut: privateOutput, availableOut: outputCapacity };
      this.checkLive(control);
      this.ownership = 'uncertain';
      const initStatus = await zip.inflateInit2(descriptor, RAW_WINDOW_BITS);
      // Record positive initialization before a stopped/closed check can throw.
      if (initStatus === OK) this.ownership = 'initialized';
      this.checkLive(control);
      if (initStatus !== OK) fail(ERROR_STATUS);

      const inflateDescriptor: zlib.ZStream = {};
      const inflateStatus = await zip.inflate(inflateDescriptor, zlib.CompressFlushMode.FINISH);
      this.checkLive(control);
      if (inflateStatus !== STREAM_END) fail(ERROR_STREAM);

      // One fresh scalar snapshot, after inflate. Never mutate a descriptor.
      const snapshot = await zip.getZStream();
      this.checkLive(control);
      result = readCounters(snapshot, inputLength, outputCapacity);
    } catch (error) {
      failure = error instanceof Error ? error : new Error(ERROR_STREAM);
    }

    // A stop never skips cleanup of a positively initialized stream. Rejected
    // native calls have settled before this uncancelled End attempt begins.
    try { this.checkLive(control); } catch (error) {
      failure = error instanceof Error ? error : new Error(ERROR_STREAM);
    }
    const released = await this.endOwned();
    this.checkLive(control);
    if (!released) fail(ERROR_STATUS);
    if (failure !== null) throw failure;
    if (result === null || privateOutput === null) fail(ERROR_RESULT);
    // No await separates the final live check from the caller-visible copy.
    output.set(new Uint8Array(privateOutput, 0, result.outputWritten));
    return result;
  }

  private clearNative(): void {
    this.ownership = 'none';
    this.zip = null;
    this.privateInput = null;
    this.privateOutput = null;
  }

  /** Called only by the serial worker, or release after that worker settles. */
  private async endOwned(): Promise<boolean> {
    if (this.ownership === 'none') {
      this.clearNative();
      return true;
    }
    // No speculative End after an init rejection or non-OK init status.
    if (this.ownership !== 'initialized') return false;
    const zip = this.zip;
    if (zip === null) return false;
    try {
      const descriptor: zlib.ZStream = {};
      const status = await zip.inflateEnd(descriptor);
      if (status !== OK) return false;
      this.clearNative();
      return true;
    } catch {
      // Retain the exact Zip and private buffers for the next release attempt.
      return false;
    }
  }

  release(): Promise<boolean> {
    // Latch synchronously, and publish one cleanup attempt before scheduling it.
    this.closed = true;
    if (this.releasePending !== null) return this.releasePending;
    const attempt = Promise.resolve().then(() => this.settleRelease());
    this.releasePending = attempt;
    attempt.then(() => {
      if (this.releasePending === attempt) this.releasePending = null;
    }, () => {
      if (this.releasePending === attempt) this.releasePending = null;
    });
    return attempt;
  }

  private async settleRelease(): Promise<boolean> {
    const worker = this.worker;
    if (worker !== null) {
      try { await worker; } catch {}
    }
    // The worker never awaits release. Its End cannot overlap this retry.
    return this.endOwned();
  }
}

/** Sequential successful members share this owner; a failure retires it. */
export function createJavaToolchainRawInflater(): JavaToolchainRawInflater {
  return new BoundedRawInflater();
}
