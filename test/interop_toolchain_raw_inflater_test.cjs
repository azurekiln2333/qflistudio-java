// Hosted production tests for the bounded Java OHOS raw-DEFLATE owner.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createHash } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { deflateRawSync, deflateSync, gzipSync, inflateRawSync } = require('node:zlib');
const { test } = require('node:test');

assert.equal(process.env.GITHUB_ACTIONS, 'true');
assert.equal(process.env.RUNNER_ENVIRONMENT, 'github-hosted');
assert.equal(process.platform, 'linux');
assert.ok(process.env.QFLI_TYPESCRIPT, 'workflow must supply the pinned transpiler');
const ts = require(process.env.QFLI_TYPESCRIPT);
assert.equal(ts.version, '4.9.5');
const CORE_REF = '97cad7ed134f6f9f3f1dae00a1a4a51586b4a524';
const CORE_PATH = 'interop/ohos/receiver/v1';
const coreRoot = process.env.QFLI_TOOLCHAIN_CORE_ROOT;
assert.ok(coreRoot && path.isAbsolute(coreRoot), 'workflow must supply the accepted Core checkout');
assert.equal(execFileSync('git', ['-C', coreRoot, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(), CORE_REF);
const sharedRoot = path.join(coreRoot, CORE_PATH);
for (const name of ['capability_codec', 'event_writer', 'identity', 'index', 'payload_grants',
  'receiver_host', 'request_codec', 'session_registry', 'strict_json', 'types']) {
  const relative = CORE_PATH + '/' + name + '.ets';
  assert.deepEqual(fs.readFileSync(path.join(sharedRoot, name + '.ets')),
    execFileSync('git', ['-C', coreRoot, 'show', CORE_REF + ':' + relative]),
    'execute byte-identical accepted Core: ' + name);
}
const etsRoot = path.resolve(__dirname, '../ohos/entry/src/main/ets');
const inflaterPath = path.join(etsRoot, 'interop/JavaToolchainRawInflater.ets');
const zipPath = path.join(etsRoot, 'interop/JavaToolchainZip.ets');
const fixturePath = process.env.QFLI_JAVA_ZIP_FIXTURES;
assert.ok(fixturePath && path.isAbsolute(fixturePath), 'workflow must supply genuine writer fixtures');
const manifest = JSON.parse(fs.readFileSync(fixturePath, 'utf8'));
assert.equal(manifest.schema, 1);
assert.equal(manifest.status, 'generated');
assert.equal(manifest.coreRevision, CORE_REF);
assert.equal(manifest.provenance.nextLockRevision, 'ce6de100593c33f48d326b0a9cb18a7cfcd25e4b');
assert.equal(manifest.provenance.packages.archive.version, '4.2.0');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
for (const source of [manifest.provenance.writer, manifest.provenance.protocol]) {
  const body = execFileSync('git', ['-C', coreRoot, 'show', CORE_REF + ':' + source.path]);
  assert.equal(sha256(body), source.sha256);
  assert.equal(execFileSync('git', ['-C', coreRoot, 'rev-parse', CORE_REF + ':' + source.path],
    { encoding: 'utf8' }).trim(), source.blob);
}
const cases = new Map();
for (const item of manifest.cases) {
  const archive = Buffer.from(item.archiveBase64, 'base64');
  assert.equal(archive.toString('base64'), item.archiveBase64);
  assert.equal(archive.length, item.archiveBytes);
  assert.equal(sha256(archive), item.archiveSha256);
  const files = item.files.map(file => {
    const bytes = Buffer.from(file.bytesBase64, 'base64');
    assert.equal(bytes.toString('base64'), file.bytesBase64);
    assert.equal(bytes.length, file.bytes);
    assert.equal(sha256(bytes), file.sha256);
    return { path: file.path, bytes };
  });
  assert.equal(files.reduce((total, file) => total + file.bytes.length, 0), item.totalUncompressedBytes);
  assert.equal(cases.has(item.id), false);
  cases.set(item.id, { archive, files });
}
assert.deepEqual([...cases.keys()].sort(), ['nested', 'unicode', 'bom-name', 'hidden', 'empty', 'binary',
  'max-files', 'max-bytes', 'unicode-path-240'].sort());

function deferred() {
  let resolve;
  const promise = new Promise(yes => { resolve = yes; });
  return { promise, resolve };
}
function heldCall(t) {
  const entered = deferred();
  const resume = deferred();
  t.after(() => { resume.resolve(); });
  return { entered, resume };
}
function observe(promise) {
  const observed = { settled: false };
  promise.then(() => { observed.settled = true; }, () => { observed.settled = true; });
  return observed;
}
function tick() { return new Promise(resolve => setTimeout(resolve, 0)); }
function expectCode(promise, code) {
  return assert.rejects(promise, error => {
    assert.equal(error.message, code);
    return true;
  });
}
function control() {
  let reason = null;
  return {
    value: { deadlineMs: 120000, stopReason: () => reason, onStop: () => () => {} },
    stop: value => { if (reason === null) reason = value; },
  };
}

/**
 * The SDK boundary retains native buffers from Init. Host zlib performs the
 * bounded raw inflate, writes those buffers, and reports its actual counters.
 * Initialization, pending I/O and confirmed End are distinct states. Descriptors
 * are inputs only; each getter returns a fresh frozen scalar snapshot.
 * This exercises production orchestration, not the OHOS native implementation.
 */
function createZlibMock(options = {}) {
  const state = { instances: [], initCalls: [], inflateCalls: [], snapshotCalls: [], endCalls: [],
    snapshots: [], nativeResults: [], active: 0, maximumActive: 0 };
  const endOutcomes = [...(options.endOutcomes || [])];
  async function operation(instance, phase, details, action) {
    assert.equal(instance.inFlight, null, 'native operations must never overlap on a Zip');
    instance.inFlight = phase;
    state.active++;
    state.maximumActive = Math.max(state.maximumActive, state.active);
    const call = { instance, ...details };
    state[phase + 'Calls'].push(call);
    try {
      const gates = options.gates || {};
      const gate = phase === 'end' && details.attempt > 1 ? gates.endRetry || gates.end : gates[phase];
      if (gate) {
        gate.entered.resolve();
        await gate.resume.promise;
      }
      return action();
    } finally {
      state.active--;
      instance.inFlight = null;
    }
  }
  function updateDescriptor(instance, descriptor) {
    const native = instance.native;
    assert.ok(native && instance.initialized && !instance.ended, 'the stream must remain initialized');
    for (const [field, value] of Object.entries(descriptor)) native[field] = value;
    return native;
  }
  function createZipSync() {
    if (options.createReject) throw new Error('native_create_rejected');
    const instance = { initialized: false, ended: false, inFlight: null, native: null, endAttempts: 0 };
    state.instances.push(instance);
    instance.inflateInit2 = (descriptor, windowBits) => operation(instance, 'init',
      { descriptor: { ...descriptor }, windowBits }, () => {
        assert.equal(windowBits, -15, 'raw DEFLATE must use the actual SDK window-bits API');
        assert.ok(descriptor.nextIn instanceof ArrayBuffer);
        assert.ok(descriptor.nextOut instanceof ArrayBuffer);
        if (options.initReject) throw new Error('native_init_rejected');
        if (options.initStatus !== undefined) return options.initStatus;
        instance.native = { ...descriptor, totalIn: 0, totalOut: 0 };
        instance.initialized = true;
        return 0;
      });
    instance.inflate = (descriptor, flush) => operation(instance, 'inflate',
      { descriptor: { ...descriptor }, flush }, () => {
        const native = updateDescriptor(instance, descriptor);
        assert.equal(flush, 4, 'use the SDK CompressFlushMode.FINISH enum');
        if (options.inflateReject) throw new Error('native_inflate_rejected');
        let result;
        try {
          result = inflateRawSync(Buffer.from(new Uint8Array(native.nextIn, 0, native.availableIn)),
            { info: true, maxOutputLength: native.availableOut });
        } catch {
          throw new Error('native_inflate_rejected');
        }
        const consumed = result.engine.bytesWritten;
        const written = result.buffer.length;
        new Uint8Array(native.nextOut, 0, native.availableOut).set(result.buffer);
        native.availableIn -= consumed;
        native.totalIn += consumed;
        native.availableOut -= written;
        native.totalOut += written;
        state.nativeResults.push({ consumed, written });
        // Trailing compressed input reaches production through truthful counters.
        return options.inflateStatus === undefined ? 1 : options.inflateStatus;
      });
    instance.getZStream = () => operation(instance, 'snapshot', {}, () => {
      if (options.snapshotReject) throw new Error('native_snapshot_rejected');
      if (instance.native === null) return undefined;
      const native = instance.native;
      let snapshot = { availableIn: native.availableIn, totalIn: native.totalIn,
        availableOut: native.availableOut, totalOut: native.totalOut };
      if (options.snapshot) snapshot = options.snapshot(snapshot);
      if (snapshot !== null && typeof snapshot === 'object') Object.freeze(snapshot);
      state.snapshots.push(snapshot);
      return snapshot;
    });
    instance.inflateEnd = descriptor => operation(instance, 'end',
      { descriptor: { ...descriptor }, attempt: ++instance.endAttempts }, () => {
        updateDescriptor(instance, descriptor);
        const outcome = endOutcomes.length === 0 ? 0 : endOutcomes.shift();
        if (outcome instanceof Error) throw outcome;
        if (outcome === 0) {
          instance.initialized = false;
          instance.ended = true;
        }
        return outcome;
      });
    return instance;
  }
  return { state, module: { createZipSync, CompressFlushMode: { FINISH: 4, NO_FLUSH: 0 } } };
}

function modules(zlibModule) {
  const cache = new Map();
  const sandbox = vm.createContext({ console, Uint8Array, ArrayBuffer, DataView, Map, Set, Promise,
    Error, TypeError, Number, String, Boolean, Object, Math, JSON, RegExp, Date, Symbol, TextEncoder, TextDecoder });
  const load = filename => {
    const full = path.resolve(filename);
    if (cache.has(full)) return cache.get(full).exports;
    assert.ok(full === inflaterPath || full === zipPath || full.startsWith(sharedRoot + path.sep),
      'unexpected production module: ' + full);
    const module = { exports: {} };
    cache.set(full, module);
    const transformed = ts.transpileModule(fs.readFileSync(full, 'utf8'), {
      fileName: full.slice(0, -4) + '.ts', reportDiagnostics: true,
      compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS, strict: true },
    });
    assert.deepEqual((transformed.diagnostics || []).filter(item =>
      item.category === ts.DiagnosticCategory.Error), [], 'production ETS must transpile: ' + full);
    const requirePort = name => {
      if (name === '@ohos.zlib') return { default: zlibModule };
      assert.ok(name.startsWith('.'), 'unexpected production dependency: ' + name);
      const requested = path.resolve(path.dirname(full), name + '.ets');
      if ((full === zipPath || full === inflaterPath) && name === './shared/core/index') {
        assert.equal(requested, path.join(etsRoot, 'interop/shared/core/index.ets'));
        return load(path.join(sharedRoot, 'index.ets'));
      }
      return load(requested);
    };
    new vm.Script('(function(require,module,exports){' + transformed.outputText + String.fromCharCode(10) + '})',
      { filename: full }).runInContext(sandbox)(requirePort, module, module.exports);
    return module.exports;
  };
  return { inflater: load(inflaterPath), zip: load(zipPath), core: load(path.join(sharedRoot, 'index.ets')) };
}
function setup(options) {
  const mock = createZlibMock(options);
  const production = modules(mock.module);
  return { ...mock, production, port: production.inflater.createJavaToolchainRawInflater() };
}
function member(bytes = Buffer.from('raw-native-member-'.repeat(64)), spare = 1) {
  const content = Buffer.from(bytes);
  return { content, input: new Uint8Array(deflateRawSync(content)),
    output: new Uint8Array(content.length + spare).fill(0xa5) };
}
function assertUntouched(output) { assert.ok(output.every(byte => byte === 0xa5), 'no caller output is published'); }
function assertDecoded(actual, expected, regularKind) {
  assert.equal(actual.length, expected.length);
  for (const file of expected) {
    const entry = actual.find(item => item.path === file.path);
    assert.ok(entry, 'retain exact writer path: ' + file.path);
    assert.equal(entry.kind, regularKind);
    assert.deepEqual(Buffer.from(entry.bytes), file.bytes);
  }
}

const timeout = { timeout: 10000 };
test('genuine stream end accepts exact and spare output capacities', timeout, async () => {
  for (const spare of [0, 1, 17]) {
    const { port, state } = setup();
    const item = member(Buffer.from('bounded-real-bytes-'.repeat(64)), spare);
    const result = await port.inflateRaw(item.input, item.output, control().value);
    assert.deepEqual({ ...result }, { inputConsumed: item.input.length, outputWritten: item.content.length });
    assert.deepEqual(Buffer.from(item.output.subarray(0, item.content.length)), item.content);
    assertUntouched(item.output.subarray(item.content.length));
    assert.equal(state.snapshots[0].availableOut, spare);
    assert.equal(state.inflateCalls[0].flush, 4);
    assert.equal(state.endCalls.length, 1);
    assert.equal(await port.release(), true);
    assert.equal(state.endCalls.length, 1, 'confirmed teardown needs no second End');
  }
});
test('empty and binary contents preserve exact bytes and the guard', timeout, async () => {
  for (const content of [Buffer.alloc(0), Buffer.from(Array.from({ length: 4096 }, (_, index) => index & 255))]) {
    const { port } = setup();
    const item = member(content);
    const result = await port.inflateRaw(item.input, item.output, control().value);
    assert.equal(result.outputWritten, content.length);
    assert.deepEqual(Buffer.from(item.output.subarray(0, content.length)), content);
    assert.equal(item.output[content.length], 0xa5);
    assert.equal(await port.release(), true);
  }
});
test('subarray copies isolate caller input and publish output only after End', timeout, async t => {
  const init = heldCall(t);
  const end = heldCall(t);
  const { port, state } = setup({ gates: { init, end } });
  const item = member();
  const inputBacking = new Uint8Array(item.input.length + 19).fill(0x6d);
  const input = inputBacking.subarray(7, 7 + item.input.length);
  input.set(item.input);
  const outputBacking = new Uint8Array(item.output.length + 23).fill(0xa5);
  const output = outputBacking.subarray(9, 9 + item.output.length);
  const pending = port.inflateRaw(input, output, control().value);
  observe(pending);
  input.fill(0); // The production input snapshot precedes its first asynchronous call.
  await init.entered.promise;
  const descriptor = state.initCalls[0].descriptor;
  assert.notEqual(descriptor.nextIn, input.buffer);
  assert.notEqual(descriptor.nextOut, output.buffer);
  assert.equal(descriptor.nextIn.byteLength, input.length);
  assert.equal(descriptor.nextOut.byteLength, output.length);
  assert.deepEqual(Buffer.from(descriptor.nextIn), Buffer.from(item.input));
  init.resume.resolve();
  await end.entered.promise;
  assertUntouched(outputBacking);
  assert.deepEqual(Buffer.from(new Uint8Array(descriptor.nextOut, 0, item.content.length)), item.content);
  end.resume.resolve();
  await pending;
  assert.deepEqual(Buffer.from(output.subarray(0, item.content.length)), item.content);
  assertUntouched(outputBacking.subarray(0, 9));
  assertUntouched(outputBacking.subarray(9 + item.content.length));
  assert.equal(await port.release(), true);
});
test('resource and type bounds reject before native creation', timeout, async () => {
  const inputs = [
    [new Uint8Array(1048577), new Uint8Array(8), 'java_raw_inflate_input'],
    [new Uint8Array(8), new Uint8Array(0), 'java_raw_inflate_output'],
    [new Uint8Array(8), new Uint8Array(262146), 'java_raw_inflate_output'],
    ['not-bytes', new Uint8Array(8), 'java_raw_inflate_input'],
    [new Uint8Array(8), new ArrayBuffer(8), 'java_raw_inflate_output'],
  ];
  for (const [input, output, code] of inputs) {
    const { port, state } = setup();
    await expectCode(port.inflateRaw(input, output, control().value), code);
    assert.equal(state.instances.length, 0);
    assert.equal(await port.release(), true);
  }
});
test('the exact decoded-byte cap leaves its supplied guard untouched', timeout, async () => {
  const { port } = setup();
  const item = member(Buffer.alloc(262144, 0x51));
  const result = await port.inflateRaw(item.input, item.output, control().value);
  assert.equal(result.outputWritten, 262144);
  assert.deepEqual(Buffer.from(item.output.subarray(0, 262144)), item.content);
  assert.equal(item.output[262144], 0xa5);
  assert.equal(await port.release(), true);
});
test('sequential members create fresh streams and a failure retires the owner', timeout, async () => {
  const { port, state } = setup();
  for (const text of ['first', 'second-member', 'third']) {
    const item = member(Buffer.from(text.repeat(32)));
    const result = await port.inflateRaw(item.input, item.output, control().value);
    assert.equal(result.outputWritten, item.content.length);
    assert.deepEqual(Buffer.from(item.output.subarray(0, item.content.length)), item.content);
  }
  assert.equal(state.instances.length, 3);
  assert.equal(state.endCalls.length, 3);
  const item = member();
  await expectCode(port.inflateRaw(new Uint8Array([0xff]), item.output, control().value), 'native_inflate_rejected');
  const count = state.instances.length;
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_stream');
  assert.equal(state.instances.length, count);
  assert.equal(await port.release(), true);
});

test('truncated, corrupt, wrapped and output-starved streams fail before publication', timeout, async () => {
  const item = member();
  const invalid = [
    [item.input.subarray(0, item.input.length - 2), item.output.length],
    [new Uint8Array([0xff, 0xff, 0xff]), item.output.length],
    [new Uint8Array(deflateSync(item.content)), item.output.length],
    [new Uint8Array(gzipSync(item.content)), item.output.length],
    [item.input, item.content.length - 1],
    [new Uint8Array(0), item.output.length],
  ];
  for (const [input, capacity] of invalid) {
    const { port, state } = setup();
    const output = new Uint8Array(capacity).fill(0xa5);
    await expectCode(port.inflateRaw(input, output, control().value), 'native_inflate_rejected');
    assertUntouched(output);
    assert.equal(state.endCalls.length, 1);
    assert.equal(await port.release(), true);
  }
});
test('real trailing compressed bytes reach the production counter validation', timeout, async () => {
  const { port, state } = setup();
  const item = member();
  const input = new Uint8Array(Buffer.concat([Buffer.from(item.input), Buffer.from([0x42, 0x43])]));
  await expectCode(port.inflateRaw(input, item.output, control().value), 'java_raw_inflate_result');
  assert.equal(state.nativeResults[0].consumed, item.input.length);
  assert.equal(state.snapshots[0].availableIn, 2, 'the SDK double must not prereject partial consumption');
  assertUntouched(item.output);
  assert.equal(await port.release(), true);
});
test('missing, unsafe and inconsistent scalar snapshots reject before copying', timeout, async () => {
  const malformed = [
    () => undefined,
    () => null,
    ...['availableIn', 'totalIn', 'availableOut', 'totalOut'].map(field => snapshot => {
      const changed = { ...snapshot }; delete changed[field]; return changed;
    }),
    snapshot => ({ ...snapshot, availableIn: -1 }),
    snapshot => ({ ...snapshot, totalIn: 0.5 }),
    snapshot => ({ ...snapshot, availableOut: Infinity }),
    snapshot => ({ ...snapshot, totalOut: Number.MAX_SAFE_INTEGER + 1 }),
    snapshot => ({ ...snapshot, totalIn: NaN }),
    snapshot => ({ ...snapshot, totalOut: String(snapshot.totalOut) }),
    snapshot => ({ ...snapshot, totalIn: snapshot.totalIn - 1 }),
    snapshot => ({ ...snapshot, availableOut: snapshot.availableOut + 1 }),
    snapshot => ({ ...snapshot, availableIn: 1, totalIn: snapshot.totalIn - 1 }),
    snapshot => ({ ...snapshot, totalOut: 262146 }),
  ];
  for (const snapshot of malformed) {
    const { port, state } = setup({ snapshot });
    const item = member();
    await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_result');
    assertUntouched(item.output);
    assert.equal(state.snapshotCalls.length, 1);
    assert.equal(await port.release(), true);
  }
});
test('non-end statuses remain distinct from genuine stream end', timeout, async () => {
  for (const inflateStatus of [0, 2, -2, -5]) {
    const { port, state } = setup({ inflateStatus });
    const item = member();
    await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_stream');
    assertUntouched(item.output);
    assert.equal(state.snapshotCalls.length, 0);
    assert.equal(state.endCalls.length, 1);
    assert.equal(await port.release(), true);
  }
});
test('native factory, inflate and getter rejections preserve cleanup boundaries', timeout, async () => {
  for (const [option, message, ends] of [
    ['createReject', 'native_create_rejected', 0],
    ['inflateReject', 'native_inflate_rejected', 1],
    ['snapshotReject', 'native_snapshot_rejected', 1],
  ]) {
    const { port, state } = setup({ [option]: true });
    const item = member();
    await expectCode(port.inflateRaw(item.input, item.output, control().value), message);
    assertUntouched(item.output);
    assert.equal(state.endCalls.length, ends);
    assert.equal(await port.release(), true);
  }
});

for (const phase of ['init', 'inflate', 'snapshot', 'end']) {
  for (const reason of ['cancel', 'timeout']) {
    test(reason + ' during held ' + phase + ' waits for native completion and teardown', timeout, async t => {
      const gate = heldCall(t);
      const { port, state } = setup({ gates: { [phase]: gate } });
      const item = member();
      const stopped = control();
      const pending = port.inflateRaw(item.input, item.output, stopped.value);
      const observed = observe(pending);
      await gate.entered.promise;
      stopped.stop(reason);
      await tick();
      assert.equal(observed.settled, false);
      assertUntouched(item.output);
      gate.resume.resolve();
      await expectCode(pending, 'java_raw_inflate_stopped');
      assertUntouched(item.output);
      assert.equal(state.endCalls.length, 1);
      assert.equal(state.maximumActive, 1);
      assert.equal(await port.release(), true);
      assert.equal(state.endCalls.length, 1);
    });
  }
  test('shared release during held ' + phase + ' waits without overlapping End', timeout, async t => {
    const gate = heldCall(t);
    const { port, state } = setup({ gates: { [phase]: gate } });
    const item = member();
    const pending = port.inflateRaw(item.input, item.output, control().value);
    observe(pending);
    await gate.entered.promise;
    await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_closed');
    const release = port.release();
    assert.equal(port.release(), release, 'concurrent callers share one cleanup Promise');
    const observed = observe(release);
    await tick();
    assert.equal(observed.settled, false);
    assertUntouched(item.output);
    gate.resume.resolve();
    await expectCode(pending, 'java_raw_inflate_closed');
    assert.equal(await release, true);
    assert.equal(state.maximumActive, 1);
    assert.equal(state.endCalls.length, 1);
    assertUntouched(item.output);
    assert.equal(await port.release(), true);
    assert.equal(state.endCalls.length, 1);
  });
}
test('preexisting stop and stop before the scheduled worker create no native stream', timeout, async () => {
  for (const stopBeforeCall of [true, false]) {
    const { port, state } = setup();
    const item = member();
    const stopped = control();
    if (stopBeforeCall) stopped.stop('cancel');
    const pending = port.inflateRaw(item.input, item.output, stopped.value);
    if (!stopBeforeCall) stopped.stop('timeout');
    await expectCode(pending, 'java_raw_inflate_stopped');
    assert.equal(state.instances.length, 0);
    assertUntouched(item.output);
    assert.equal(await port.release(), true);
  }
});
test('immediate release closes queued work before any native creation', timeout, async () => {
  const { port, state } = setup();
  const item = member();
  const pending = port.inflateRaw(item.input, item.output, control().value);
  observe(pending);
  const release = port.release();
  assert.equal(port.release(), release);
  await expectCode(pending, 'java_raw_inflate_closed');
  assert.equal(await release, true);
  assert.equal(state.instances.length, 0);
  assertUntouched(item.output);
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_closed');
});
test('release before the first decode permanently closes an empty owner', timeout, async () => {
  const { port, state } = setup();
  assert.equal(await port.release(), true);
  const item = member();
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_closed');
  assert.equal(state.instances.length, 0);
});
test('failed End retains the same stream through false and successful release retries', timeout, async () => {
  const { port, state } = setup({ endOutcomes: [new Error('native_end_rejected'), -2, 0] });
  const item = member();
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_status');
  assertUntouched(item.output);
  assert.equal(state.instances[0].initialized, true);
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_stream');
  assert.equal(await port.release(), false);
  assert.equal(state.instances[0].initialized, true);
  assert.equal(await port.release(), true);
  assert.equal(state.instances[0].ended, true);
  assert.equal(state.instances.length, 1);
  assert.equal(state.endCalls.length, 3);
  assert.ok(state.endCalls.every(call => call.instance === state.instances[0]));
  assertUntouched(item.output);
  assert.equal(await port.release(), true);
  assert.equal(state.endCalls.length, 3);
});
test('concurrent retry callers share the held End and its confirmation', timeout, async t => {
  const endRetry = heldCall(t);
  const { port, state } = setup({ endOutcomes: [-2, 0], gates: { endRetry } });
  const item = member();
  await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_status');
  const release = port.release();
  assert.equal(port.release(), release);
  await endRetry.entered.promise;
  const observed = observe(release);
  await tick();
  assert.equal(observed.settled, false);
  assert.equal(state.endCalls.length, 2);
  assert.equal(state.maximumActive, 1);
  endRetry.resume.resolve();
  assert.equal(await release, true);
  assertUntouched(item.output);
  assert.equal(state.endCalls.length, 2);
});
for (const options of [{ initReject: true }, { initStatus: -2 }, { initStatus: null }]) {
  test('uncertain initialization remains owned without speculative End: ' + JSON.stringify(options), timeout,
    async () => {
      const { port, state } = setup(options);
      const item = member();
      await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_status');
      assertUntouched(item.output);
      assert.equal(await port.release(), false);
      assert.equal(await port.release(), false);
      assert.equal(state.inflateCalls.length, 0);
      assert.equal(state.snapshotCalls.length, 0, 'no native absence proof is implemented');
      assert.equal(state.endCalls.length, 0, 'uncertain init must not create a zeroed stream through End');
      assert.equal(state.instances.length, 1);
      await expectCode(port.inflateRaw(item.input, item.output, control().value), 'java_raw_inflate_closed');
    });
}

for (const id of ['nested', 'unicode', 'bom-name', 'empty', 'binary', 'max-files', 'max-bytes', 'unicode-path-240']) {
  test('production parser and owner decode genuine Core writer case ' + id, timeout, async () => {
    const { port, state, production } = setup();
    const item = cases.get(id);
    const decoded = await production.zip.decodeJavaToolchainZip(new Uint8Array(item.archive),
      port.inflateRaw, control().value);
    assertDecoded(decoded, item.files, production.core.ReceiverArchiveKind.regular);
    assert.equal(state.instances.length, item.files.length);
    assert.equal(state.endCalls.length, item.files.length);
    assert.equal(state.maximumActive, item.files.length === 0 ? 0 : 1);
    assert.equal(await port.release(), true);
    assert.equal(state.endCalls.length, item.files.length);
  });
}
test('genuine hidden writer paths fail parser preflight before native creation', timeout, async () => {
  const { port, state, production } = setup();
  await expectCode(production.zip.decodeJavaToolchainZip(new Uint8Array(cases.get('hidden').archive),
    port.inflateRaw, control().value), 'java_zip_invalid');
  assert.equal(state.instances.length, 0);
  assert.equal(await port.release(), true);
});
test('parser cancellation waits for the held production port and stage release', timeout, async t => {
  const inflate = heldCall(t);
  const { port, state, production } = setup({ gates: { inflate } });
  const stopped = control();
  const pending = production.zip.decodeJavaToolchainZip(new Uint8Array(cases.get('nested').archive),
    port.inflateRaw, stopped.value);
  const observed = observe(pending);
  await inflate.entered.promise;
  stopped.stop('cancel');
  await tick();
  assert.equal(observed.settled, false);
  inflate.resume.resolve();
  await expectCode(pending, 'java_zip_stopped');
  assert.equal(await port.release(), true);
  assert.equal(state.endCalls.length, 1);
});
