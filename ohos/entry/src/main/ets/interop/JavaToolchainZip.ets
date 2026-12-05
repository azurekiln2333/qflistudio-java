/** Bounded in-memory ZIP32 reader for the Java OHOS receiver stage. */
import {
  ReceiverArchiveEntry, ReceiverArchiveKind, ReceiverPreparationControl, validateRelativePath,
} from './shared/core/index';

const MAX_ARCHIVE_BYTES = 1024 * 1024;
const MAX_FILES = 64;
const MAX_DECODED_BYTES = 262144;
// A valid Core path has at most 240 UTF-16 units, hence at most 720 UTF-8 bytes.
const MAX_NAME_BYTES = 720;
const EOCD_BYTES = 22;
const CENTRAL_HEADER_BYTES = 46;
const LOCAL_HEADER_BYTES = 30;
const ZIP_VERSION = 20;
const UTF8_FLAG = 0x0800;
const DEFLATE_METHOD = 8;
const DOS_REGULAR_ATTRIBUTES = 0x01a40000;
const UTF8_CONTINUATION_MASK = 0xc0;
const UTF8_CONTINUATION_VALUE = 0x80;
const OUTPUT_GUARD = 0xa5;

const ERROR_INVALID = 'java_zip_invalid';
const ERROR_LIMIT = 'java_zip_limit';
const ERROR_STOPPED = 'java_zip_stopped';
const ERROR_INFLATE_FAILED = 'java_zip_inflate_failed';
const ERROR_INFLATE_RESULT = 'java_zip_inflate_result';
const ERROR_CRC = 'java_zip_crc_mismatch';

const LOCAL_SIGNATURE = 0x04034b50;
const CENTRAL_SIGNATURE = 0x02014b50;
const EOCD_SIGNATURE = 0x06054b50;

export interface JavaRawInflateResult {
  readonly inputConsumed: number;
  readonly outputWritten: number;
}

/**
 * Inflates one raw-DEFLATE member into the supplied bounded buffer.
 *
 * Success requires raw-DEFLATE STREAM_END with exact consumed/written counters,
 * not a zlib/gzip wrapper, dictionary request or exhausted-output approximation.
 * The implementation must detect nonprogress, honor the original control and
 * never write beyond output or retain either buffer after settlement.
 * Success requires confirmed native teardown. Every settlement requires all
 * native I/O to have quiesced and neither caller buffer to remain referenced.
 * A port may reject with teardown unconfirmed only while a stage-owned release
 * handle retains the native stream and private buffers for cleanup retry. The
 * stage must confirm that handle's release before releasing its lease. The
 * parser never races this Promise against cancellation or owns native cleanup.
 */
export type JavaRawInflate = (input: Uint8Array, output: Uint8Array,
  control: ReceiverPreparationControl) => Promise<JavaRawInflateResult>;

interface JavaZipEntry {
  readonly nameBytes: Uint8Array;
  readonly path: string;
  readonly crc32: number;
  readonly modifiedTime: number;
  readonly modifiedDate: number;
  readonly compressedSize: number;
  readonly decodedSize: number;
  readonly localOffset: number;
  localEnd: number;
  dataOffset: number;
}

function fail(code: string): never {
  throw new Error(code);
}

function invalid(): never { return fail(ERROR_INVALID); }
function limit(): never { return fail(ERROR_LIMIT); }
function stopped(): never { return fail(ERROR_STOPPED); }
function inflateFailed(): never { return fail(ERROR_INFLATE_FAILED); }
function inflateResult(): never { return fail(ERROR_INFLATE_RESULT); }
function crcMismatch(): never { return fail(ERROR_CRC); }

function checkControl(control: ReceiverPreparationControl): void {
  if (control.stopReason() !== null) stopped();
}

function ensureRange(bytes: Uint8Array, offset: number, length: number): number {
  if (!Number.isSafeInteger(offset) || !Number.isSafeInteger(length) || offset < 0 || length < 0 ||
      offset > bytes.length || length > bytes.length - offset) invalid();
  return offset + length;
}

function readU16(bytes: Uint8Array, offset: number): number {
  ensureRange(bytes, offset, 2);
  return bytes[offset] | (bytes[offset + 1] << 8);
}

function readU32(bytes: Uint8Array, offset: number): number {
  ensureRange(bytes, offset, 4);
  return bytes[offset] + bytes[offset + 1] * 0x100 + bytes[offset + 2] * 0x10000 +
    bytes[offset + 3] * 0x1000000;
}

function copyBytes(bytes: Uint8Array, offset: number, length: number): Uint8Array {
  const end = ensureRange(bytes, offset, length);
  const copy = new Uint8Array(length);
  copy.set(bytes.subarray(offset, end));
  return copy;
}

function bytesEqual(left: Uint8Array, right: Uint8Array): boolean {
  if (left.length !== right.length) return false;
  for (let index = 0; index < left.length; index++) {
    if (left[index] !== right[index]) return false;
  }
  return true;
}

function isContinuation(value: number): boolean {
  return (value & UTF8_CONTINUATION_MASK) === UTF8_CONTINUATION_VALUE;
}

function appendCodePoint(result: string, codePoint: number): string {
  if (codePoint <= 0xffff) return result + String.fromCharCode(codePoint);
  const adjusted = codePoint - 0x10000;
  return result + String.fromCharCode(0xd800 + (adjusted >>> 10), 0xdc00 + (adjusted & 0x3ff));
}

/** Decode exactly, without stripping a leading U+FEFF or repairing bytes. */
function decodeUtf8Name(bytes: Uint8Array): string {
  let result = '';
  let offset = 0;
  while (offset < bytes.length) {
    const first = bytes[offset];
    let width = 0;
    let codePoint = 0;
    if (first <= 0x7f) {
      width = 1;
      codePoint = first;
    } else if (first >= 0xc2 && first <= 0xdf) {
      width = 2;
      codePoint = first & 0x1f;
    } else if (first >= 0xe0 && first <= 0xef) {
      width = 3;
      codePoint = first & 0x0f;
    } else if (first >= 0xf0 && first <= 0xf4) {
      width = 4;
      codePoint = first & 0x07;
    } else {
      invalid();
    }
    if (offset + width > bytes.length) invalid();
    for (let index = 1; index < width; index++) {
      const next = bytes[offset + index];
      if (!isContinuation(next)) invalid();
      codePoint = (codePoint << 6) | (next & 0x3f);
    }
    if ((width === 2 && codePoint < 0x80) ||
        (width === 3 && codePoint < 0x800) ||
        (width === 4 && codePoint < 0x10000) ||
        (codePoint >= 0xd800 && codePoint <= 0xdfff) || codePoint > 0x10ffff) invalid();
    result = appendCodePoint(result, codePoint);
    offset += width;
  }
  return result;
}

function validateName(path: string, previous: readonly JavaZipEntry[]): void {
  if (!validateRelativePath(path)) invalid();
  for (const entry of previous) {
    if (entry.path === path || entry.path.startsWith(path + '/') || path.startsWith(entry.path + '/')) {
      invalid();
    }
  }
}

function addDecodedSize(total: number, size: number): number {
  if (!Number.isSafeInteger(size) || size < 0 || size > MAX_DECODED_BYTES) limit();
  const next = total + size;
  if (!Number.isSafeInteger(next) || next > MAX_DECODED_BYTES) limit();
  return next;
}

function parseCentralDirectory(bytes: Uint8Array, control: ReceiverPreparationControl): JavaZipEntry[] {
  checkControl(control);
  if (bytes.length < EOCD_BYTES) invalid();
  const eocdOffset = bytes.length - EOCD_BYTES;
  if (readU32(bytes, eocdOffset) !== EOCD_SIGNATURE) invalid();
  if (readU16(bytes, eocdOffset + 4) !== 0 || readU16(bytes, eocdOffset + 6) !== 0 ||
      readU16(bytes, eocdOffset + 8) !== readU16(bytes, eocdOffset + 10) ||
      readU16(bytes, eocdOffset + 20) !== 0) invalid();
  const count = readU16(bytes, eocdOffset + 10);
  if (count > MAX_FILES) limit();
  const centralSize = readU32(bytes, eocdOffset + 12);
  const centralOffset = readU32(bytes, eocdOffset + 16);
  if (centralOffset > eocdOffset || centralSize > eocdOffset - centralOffset ||
      centralOffset + centralSize !== eocdOffset) invalid();

  const entries: JavaZipEntry[] = [];
  let decodedTotal = 0;
  let cursor = centralOffset;
  for (let index = 0; index < count; index++) {
    checkControl(control);
    ensureRange(bytes, cursor, CENTRAL_HEADER_BYTES);
    if (readU32(bytes, cursor) !== CENTRAL_SIGNATURE) invalid();
    if (readU16(bytes, cursor + 4) !== ZIP_VERSION || readU16(bytes, cursor + 6) !== ZIP_VERSION ||
        readU16(bytes, cursor + 8) !== UTF8_FLAG || readU16(bytes, cursor + 10) !== DEFLATE_METHOD ||
        readU16(bytes, cursor + 34) !== 0 || readU16(bytes, cursor + 36) !== 0 ||
        readU32(bytes, cursor + 38) !== DOS_REGULAR_ATTRIBUTES) invalid();
    const modifiedTime = readU16(bytes, cursor + 12);
    const modifiedDate = readU16(bytes, cursor + 14);
    const crc32 = readU32(bytes, cursor + 16);
    const compressedSize = readU32(bytes, cursor + 20);
    const decodedSize = readU32(bytes, cursor + 24);
    const nameLength = readU16(bytes, cursor + 28);
    const extraLength = readU16(bytes, cursor + 30);
    const commentLength = readU16(bytes, cursor + 32);
    if (nameLength === 0 || nameLength > MAX_NAME_BYTES || extraLength !== 0 || commentLength !== 0) invalid();
    const memberEnd = ensureRange(bytes, cursor + CENTRAL_HEADER_BYTES, nameLength);
    if (memberEnd > eocdOffset) invalid();
    const nameBytes = copyBytes(bytes, cursor + CENTRAL_HEADER_BYTES, nameLength);
    const path = decodeUtf8Name(nameBytes);
    validateName(path, entries);
    decodedTotal = addDecodedSize(decodedTotal, decodedSize);
    const entry: JavaZipEntry = { nameBytes, path, crc32, modifiedTime, modifiedDate, compressedSize, decodedSize,
      localOffset: readU32(bytes, cursor + 42), localEnd: 0, dataOffset: 0 };
    entries.push(entry);
    cursor = memberEnd;
  }
  if (cursor !== centralOffset + centralSize) invalid();
  return entries;
}

function validateLocalHeaders(bytes: Uint8Array, entries: JavaZipEntry[], centralOffset: number,
    control: ReceiverPreparationControl): void {
  const ordered: JavaZipEntry[] = entries.slice();
  for (const entry of entries) {
    checkControl(control);
    const localOffset = entry.localOffset;
    if (localOffset >= centralOffset) invalid();
    ensureRange(bytes, localOffset, LOCAL_HEADER_BYTES);
    if (readU32(bytes, localOffset) !== LOCAL_SIGNATURE ||
        readU16(bytes, localOffset + 4) !== ZIP_VERSION || readU16(bytes, localOffset + 6) !== UTF8_FLAG ||
        readU16(bytes, localOffset + 8) !== DEFLATE_METHOD ||
        readU16(bytes, localOffset + 10) !== entry.modifiedTime ||
        readU16(bytes, localOffset + 12) !== entry.modifiedDate ||
        readU16(bytes, localOffset + 26) !== entry.nameBytes.length || readU16(bytes, localOffset + 28) !== 0) invalid();
    if (readU32(bytes, localOffset + 14) !== entry.crc32 ||
        readU32(bytes, localOffset + 18) !== entry.compressedSize ||
        readU32(bytes, localOffset + 22) !== entry.decodedSize) invalid();
    const localName = copyBytes(bytes, localOffset + LOCAL_HEADER_BYTES, entry.nameBytes.length);
    if (!bytesEqual(localName, entry.nameBytes)) invalid();
    const dataOffset = localOffset + LOCAL_HEADER_BYTES + entry.nameBytes.length;
    if (dataOffset > centralOffset || entry.compressedSize > centralOffset - dataOffset) invalid();
    entry.dataOffset = dataOffset;
    entry.localEnd = dataOffset + entry.compressedSize;
  }
  ordered.sort((left: JavaZipEntry, right: JavaZipEntry): number => left.localOffset - right.localOffset);
  if (ordered.length === 0) {
    if (centralOffset !== 0) invalid();
    return;
  }
  if (ordered[0].localOffset !== 0) invalid();
  for (let index = 1; index < ordered.length; index++) {
    if (ordered[index].localOffset !== ordered[index - 1].localEnd) invalid();
  }
  if (ordered[ordered.length - 1].localEnd !== centralOffset) invalid();
}

function crc32(bytes: Uint8Array, control: ReceiverPreparationControl): number {
  let value = 0xffffffff;
  for (let index = 0; index < bytes.length; index++) {
    if ((index & 0x0fff) === 0) checkControl(control);
    value ^= bytes[index];
    for (let bit = 0; bit < 8; bit++) {
      const mask = -(value & 1);
      value = (value >>> 1) ^ (0xedb88320 & mask);
    }
  }
  return (value ^ 0xffffffff) >>> 0;
}

function validCounter(value: number): boolean {
  return Number.isSafeInteger(value) && value >= 0;
}

async function inflateEntry(entry: JavaZipEntry, bytes: Uint8Array, inflateRaw: JavaRawInflate,
    control: ReceiverPreparationControl): Promise<Uint8Array> {
  checkControl(control);
  const compressed = copyBytes(bytes, entry.dataOffset, entry.compressedSize);
  const output = new Uint8Array(entry.decodedSize + 1);
  output[entry.decodedSize] = OUTPUT_GUARD;
  let result: JavaRawInflateResult;
  try {
    result = await inflateRaw(compressed, output, control);
  } catch {
    if (control.stopReason() !== null) stopped();
    inflateFailed();
  }
  checkControl(control);
  if (result === null || result === undefined || !validCounter(result.inputConsumed) ||
      !validCounter(result.outputWritten) || result.inputConsumed !== entry.compressedSize ||
      result.outputWritten !== entry.decodedSize || output[entry.decodedSize] !== OUTPUT_GUARD) {
    inflateResult();
  }
  const content = copyBytes(output, 0, entry.decodedSize);
  if (crc32(content, control) !== entry.crc32) crcMismatch();
  checkControl(control);
  return content;
}

/**
 * Decode and validate the Java payload without touching the filesystem.
 *
 * All ZIP metadata, names, declared sizes and local-data spans are validated
 * before the first raw-inflate call. Core performs the second authenticated
 * inventory check and supplies the resulting files to materialize().
 */
export async function decodeJavaToolchainZip(archive: Uint8Array, inflateRaw: JavaRawInflate,
    control: ReceiverPreparationControl): Promise<readonly ReceiverArchiveEntry[]> {
  checkControl(control);
  if (archive.length > MAX_ARCHIVE_BYTES) limit();
  const bytes = new Uint8Array(archive);
  const entries = parseCentralDirectory(bytes, control);
  const eocdOffset = bytes.length - EOCD_BYTES;
  const centralOffset = readU32(bytes, eocdOffset + 16);
  validateLocalHeaders(bytes, entries, centralOffset, control);

  const result: ReceiverArchiveEntry[] = [];
  let decodedTotal = 0;
  for (const entry of entries) {
    checkControl(control);
    const content = await inflateEntry(entry, bytes, inflateRaw, control);
    decodedTotal = addDecodedSize(decodedTotal, content.length);
    const file: ReceiverArchiveEntry = { path: entry.path, bytes: content, kind: ReceiverArchiveKind.regular };
    result.push(file);
  }
  checkControl(control);
  return result;
}
