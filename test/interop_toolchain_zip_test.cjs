// Hosted production tests for the bounded Java ZIP receiver parser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createHash } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { deflateRawSync, inflateRawSync } = require('node:zlib');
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
const fixturePath = process.env.QFLI_JAVA_ZIP_FIXTURES;
assert.ok(fixturePath && path.isAbsolute(fixturePath), 'workflow must supply QFLI_JAVA_ZIP_FIXTURES');
assert.ok(fs.statSync(fixturePath).isFile(), 'fixture manifest must be a hosted file');
const manifest = JSON.parse(fs.readFileSync(fixturePath, 'utf8'));

const zipPath = path.resolve(__dirname, '../ohos/entry/src/main/ets/interop/JavaToolchainZip.ets');
const zipSource = fs.readFileSync(zipPath);
const ZIP_SOURCE_SHA256 = 'f3809bb9e04742a70886c2e5279cc309da997d11e8ba1adca8a22111e8961355';
assert.equal(createHash('sha256').update(zipSource).digest('hex'), ZIP_SOURCE_SHA256,
  'the accepted ZIP parser source must match the frozen candidate');
const sharedRoot = path.join(coreRoot, CORE_PATH);
const coreNames = ['capability_codec', 'event_writer', 'identity', 'index', 'payload_grants',
  'receiver_host', 'request_codec', 'session_registry', 'strict_json', 'types'];
for (const name of coreNames) {
  const relative = CORE_PATH + '/' + name + '.ets';
  const expected = execFileSync('git', ['-C', coreRoot, 'show', CORE_REF + ':' + relative]);
  assert.deepEqual(fs.readFileSync(path.join(sharedRoot, name + '.ets')), expected,
    'the host test must execute byte-identical accepted Core: ' + name);
}

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const utf8 = value => Buffer.from(value, 'utf8');
const expectedIds = ['nested', 'unicode', 'bom-name', 'hidden', 'empty', 'binary',
  'max-files', 'max-bytes', 'unicode-path-240'];
assert.equal(manifest.schema, 1);
assert.equal(manifest.status, 'generated');
assert.equal(manifest.coreRevision, CORE_REF);
assert.ok(manifest.provenance && typeof manifest.provenance === 'object');
assert.ok(manifest.provenance.writer && typeof manifest.provenance.writer.path === 'string');
assert.ok(typeof manifest.provenance.writer.blob === 'string');
assert.ok(typeof manifest.provenance.writer.sha256 === 'string');
assert.ok(manifest.provenance.protocol && typeof manifest.provenance.protocol.path === 'string');
assert.ok(typeof manifest.provenance.protocol.blob === 'string');
assert.ok(typeof manifest.provenance.protocol.sha256 === 'string');
assert.ok(typeof manifest.provenance.nextLockRevision === 'string');
assert.ok(typeof manifest.provenance.nextLockBlob === 'string');
assert.ok(manifest.provenance.packages && manifest.provenance.packages.archive && manifest.provenance.packages.path);
for (const source of [manifest.provenance.writer, manifest.provenance.protocol]) {
  assert.match(source.blob, /^[0-9a-f]{40}$/);
  assert.match(source.sha256, /^[0-9a-f]{64}$/);
  assert.equal(execFileSync('git', ['-C', coreRoot, 'rev-parse', CORE_REF + ':' + source.path],
    { encoding: 'utf8' }).trim(), source.blob);
  const body = execFileSync('git', ['-C', coreRoot, 'show', CORE_REF + ':' + source.path]);
  assert.equal(sha256(body), source.sha256);
}
assert.ok(manifest.provenance.writer.blob.startsWith('1184bc70'));
assert.ok(manifest.provenance.protocol.blob.startsWith('56001d18'));
assert.equal(manifest.provenance.nextLockRevision.startsWith('ce6de100'), true);
assert.equal(manifest.provenance.packages.archive.version, '4.2.0');
assert.equal(manifest.provenance.packages.path.version, '1.9.1');
assert.match(manifest.provenance.packages.archive.sha256, /^[0-9a-f]{64}$/);
assert.match(manifest.provenance.packages.path.sha256, /^[0-9a-f]{64}$/);
assert.equal(manifest.fixtures, undefined, 'consume only the approved cases schema');
assert.equal(manifest.cases.length, expectedIds.length);
assert.deepEqual(manifest.cases.map(item => item.id).sort(), expectedIds.slice().sort());

const cases = new Map();
for (const item of manifest.cases) {
  assert.equal(typeof item.archiveBase64, 'string', item.id);
  assert.match(item.archiveBase64, /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/, item.id);
  const archive = Buffer.from(item.archiveBase64, 'base64');
  assert.equal(archive.toString('base64'), item.archiveBase64, item.id + ' archive base64 is canonical');
  assert.equal(item.archiveBytes, archive.length, item.id);
  assert.equal(item.archiveSha256, sha256(archive), item.id);
  assert.ok(Array.isArray(item.files), item.id);
  assert.ok(Number.isSafeInteger(item.totalUncompressedBytes) && item.totalUncompressedBytes >= 0, item.id);
  let total = 0;
  for (const file of item.files) {
    assert.equal(typeof file.path, 'string', item.id);
    assert.equal(typeof file.bytesBase64, 'string', item.id);
    assert.match(file.bytesBase64, /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/, item.id);
    const bytes = Buffer.from(file.bytesBase64, 'base64');
    assert.equal(bytes.toString('base64'), file.bytesBase64, item.id + ':' + file.path);
    assert.equal(file.bytes, bytes.length, item.id + ':' + file.path);
    assert.equal(file.sha256, sha256(bytes), item.id + ':' + file.path);
    assert.equal(typeof file.legacyPathAccepted, 'boolean', item.id + ':' + file.path);
    total += bytes.length;
    file.actualBytes = bytes;
  }
  assert.equal(item.totalUncompressedBytes, total, item.id);
  item.archive = archive;
  cases.set(item.id, item);
}

function modules(system = {}) {
  const cache = new Map();
  const sandbox = vm.createContext({ console, TextEncoder, TextDecoder, Uint8Array, ArrayBuffer, DataView,
    Map, Set, Promise, Error, TypeError, Number, String, Boolean, Object, Math, JSON, RegExp, Date, Symbol });
  const load = filename => {
    const full = path.resolve(filename);
    if (cache.has(full)) return cache.get(full).exports;
    assert.ok(full === zipPath || full.startsWith(sharedRoot + path.sep), 'unexpected production module: ' + full);
    const module = { exports: {} };
    cache.set(full, module);
    const transformed = ts.transpileModule(fs.readFileSync(full, 'utf8'), {
      fileName: full.replace(/\.ets$/, '.ts'), reportDiagnostics: true,
      compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS, strict: true },
    });
    assert.deepEqual((transformed.diagnostics || []).filter(item =>
      item.category === ts.DiagnosticCategory.Error), [], 'production ETS must transpile: ' + full);
    const requirePort = name => {
      if (Object.prototype.hasOwnProperty.call(system, name)) return system[name];
      assert.ok(name.startsWith('.'), 'unexpected dependency ' + name);
      const requested = path.resolve(path.dirname(full), name + '.ets');
      const localSharedIndex = path.resolve(path.dirname(zipPath), 'shared/core/index.ets');
      if (full === zipPath && name === './shared/core/index') {
        assert.equal(requested, localSharedIndex);
        return load(path.join(sharedRoot, 'index.ets'));
      }
      return load(requested);
    };
    new vm.Script('(function(require,module,exports){' + transformed.outputText + '\n})',
      { filename: full }).runInContext(sandbox)(requirePort, module, module.exports);
    return module.exports;
  };
  return { zip: load(zipPath), core: load(path.join(sharedRoot, 'index.ets')) };
}

const production = modules();
const decode = production.zip.decodeJavaToolchainZip;
const archiveKind = production.core.ReceiverArchiveKind;

function control() {
  let reason = null;
  const listeners = new Set();
  return {
    value: {
      deadlineMs: 120000,
      stopReason: () => reason,
      onStop: listener => {
        listeners.add(listener);
        if (reason !== null) listener(reason);
        return () => listeners.delete(listener);
      },
    },
    stop: value => {
      if (reason !== null) return;
      reason = value;
      for (const listener of [...listeners]) listener(value);
    },
  };
}

function rawInflate(input, output, preparation) {
  if (preparation.stopReason() !== null) return Promise.reject(new Error('stopped'));
  try {
    // zlib bounds native output to the parser's supplied expected-size-plus-one buffer.
    const result = inflateRawSync(Buffer.from(input), { info: true, maxOutputLength: output.length });
    const bytes = result.buffer;
    if (bytes.length > output.length) throw new Error('zlib_output_exceeded_bound');
    output.set(bytes, 0);
    return Promise.resolve({ inputConsumed: result.engine.bytesWritten, outputWritten: bytes.length });
  } catch (error) {
    return Promise.reject(error);
  }
}

function crc32(bytes) {
  let value = 0xffffffff;
  for (const byte of bytes) {
    value ^= byte;
    for (let bit = 0; bit < 8; bit++) {
      const mask = -(value & 1);
      value = (value >>> 1) ^ (0xedb88320 & mask);
    }
  }
  return (value ^ 0xffffffff) >>> 0;
}

function expectedFiles(item) {
  return item.files.map(file => ({ path: file.path, bytes: file.actualBytes }));
}

function assertFiles(actual, expected) {
  assert.equal(actual.length, expected.length);
  for (let index = 0; index < expected.length; index++) {
    assert.equal(actual[index].path, expected[index].path);
    assert.equal(actual[index].kind, archiveKind.regular);
    assert.deepEqual(Buffer.from(actual[index].bytes), expected[index].bytes);
  }
}

function parseZip(archive) {
  const end = archive.length - 22;
  assert.equal(archive.readUInt32LE(end), 0x06054b50);
  const count = archive.readUInt16LE(end + 10);
  const centralOffset = archive.readUInt32LE(end + 16);
  const entries = [];
  let cursor = centralOffset;
  for (let index = 0; index < count; index++) {
    assert.equal(archive.readUInt32LE(cursor), 0x02014b50);
    const nameLength = archive.readUInt16LE(cursor + 28);
    const extraLength = archive.readUInt16LE(cursor + 30);
    const commentLength = archive.readUInt16LE(cursor + 32);
    const localOffset = archive.readUInt32LE(cursor + 42);
    const compressedSize = archive.readUInt32LE(cursor + 20);
    const decodedSize = archive.readUInt32LE(cursor + 24);
    const localNameLength = archive.readUInt16LE(localOffset + 26);
    const localExtraLength = archive.readUInt16LE(localOffset + 28);
    const dataOffset = localOffset + 30 + localNameLength + localExtraLength;
    entries.push({
      central: Buffer.from(archive.subarray(cursor, cursor + 46)),
      local: Buffer.from(archive.subarray(localOffset, localOffset + 30)),
      name: Buffer.from(archive.subarray(cursor + 46, cursor + 46 + nameLength)),
      compressed: Buffer.from(archive.subarray(dataOffset, dataOffset + compressedSize)),
      decodedSize, cursor, localOffset, compressedSize, nameLength, extraLength, commentLength,
    });
    cursor += 46 + nameLength + extraLength + commentLength;
  }
  return { entries, end, centralOffset };
}

// Rebuild from actual Core97 writer bytes. The member data and all untouched ZIP
// fields remain from that archive; mutations exercise the parser's real wire input.
function rewriteArchive(source, options = {}) {
  const parsed = parseZip(source);
  const selected = options.entries || parsed.entries;
  const locals = [];
  const centrals = [];
  let localOffset = 0;
  for (let index = 0; index < selected.length; index++) {
    const original = selected[index];
    const name = options.names && options.names[index] !== undefined ?
      Buffer.from(options.names[index]) : Buffer.from(original.name);
    const compressed = options.compressed && options.compressed[index] !== undefined ?
      Buffer.from(options.compressed[index]) : Buffer.from(original.compressed);
    const local = Buffer.from(original.local);
    const central = Buffer.from(original.central);
    const crc = options.crc && options.crc[index] !== undefined ?
      options.crc[index] >>> 0 : central.readUInt32LE(16);
    local.writeUInt16LE(name.length, 26);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(compressed.length, 18);
    central.writeUInt16LE(name.length, 28);
    central.writeUInt16LE(0, 30);
    central.writeUInt16LE(0, 32);
    central.writeUInt32LE(crc, 16);
    central.writeUInt32LE(compressed.length, 20);
    central.writeUInt32LE(localOffset, 42);
    locals.push(Buffer.concat([local, name, compressed]));
    centrals.push(Buffer.concat([central, name]));
    localOffset += locals[locals.length - 1].length;
  }
  const centralOffset = localOffset;
  const centralBytes = Buffer.concat(centrals);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(selected.length, 8);
  eocd.writeUInt16LE(selected.length, 10);
  eocd.writeUInt32LE(centralBytes.length, 12);
  eocd.writeUInt32LE(centralOffset, 16);
  return Buffer.concat([...locals, centralBytes, eocd]);
}

function expectCode(promise, code) {
  return assert.rejects(promise, error => {
    assert.equal(error.message, code);
    return true;
  });
}

function expectOneOf(promise, codes) {
  return assert.rejects(promise, error => {
    assert.ok(codes.includes(error.message), error.message);
    return true;
  });
}

function deferred() {
  let resolve;
  const promise = new Promise(yes => { resolve = yes; });
  return { promise, resolve };
}

function zipWant(core, files, purpose, sessionId = 'a'.repeat(32)) {
  const caller = new Map([
    [core.CALLER_BUNDLE_KEY, core.STUDIO_BUNDLE],
    [core.CALLER_UID_KEY, '10'],
    [core.CALLER_TOKEN_KEY, '11'],
    ['protocol', 'qfli-interop/1'],
    ['sessionId', sessionId],
    ['sessionToken', 'b'.repeat(64)],
    ['generation', 1],
    ['expectedReceiverBundle', 'com.azurekiln.qfli.java'],
    ['callerBundle', core.STUDIO_BUNDLE],
    ['bridgeAction', 'fixture.java.runtime.reply'],
    ['language', 'java'],
    ['entry', purpose === 'execute' ? 'Main.java' : ''],
    ['action', purpose === 'execute' ? 'run' : 'analyze'],
    ['stdin', ''],
    ['timeoutMs', '120000'],
    ['files', JSON.stringify(files.map(file => ({ path: file.path, content: Buffer.from(file.bytes).toString('base64') })))],
    ['filesDigest', ''],
    ['purpose', purpose],
    ['extensionRevision', '1'],
    ['stdinPresent', false],
  ]);
  caller.set('filesDigest', sha256(utf8(caller.get('files'))));
  if (purpose === 'execute') {
    caller.set('argvJson', '[]');
    caller.set('optionsJson', '{}');
  }
  const want = { parameters: caller };
  if (purpose === 'execute') {
    want.uri = 'file://fixture/project.zip';
    want.flags = 1;
  }
  return want;
}

const capabilityInput = JSON.stringify({ schema: 1, protocol: 'qfli-toolchain/1', revision: 1,
  language: 'java', languages: ['java'], platforms: {
    android: { actions: [], commands: {}, delivery: 'none', presentation: 'caller', nestedPath: false },
    ohos: { actions: [{ action: 'run', languages: ['java'], engine: 'openjdk-17', mode: 'vm',
      inputs: ['source'], outputs: [], acceptedExtensions: ['.java'] }],
      commands: {}, delivery: 'final', presentation: 'receiver', nestedPath: true },
  } });

async function runActualCoreHost(testContext, archive, requestFiles) {
  const replies = [];
  const materialized = [];
  const stages = [];
  const runtimeRequests = [];
  const timers = new Set();
  let inflaterCalls = 0;
  let runtimeStarts = 0;
  let now = 1000;
  const identity = { bundle: 'com.azurekiln.qfli.java', uid: 20, token: 21, version: '42' };
  const ports = {
    receiverBundle: identity.bundle,
    studioBridgeAction: 'fixture.java.runtime.reply',
    clock: {
      now: () => now,
      epoch: () => 'hosted-fixture',
      schedule: (milliseconds, callback) => {
        const timer = setTimeout(() => { timers.delete(timer); callback(); }, milliseconds);
        timer.unref();
        timers.add(timer);
        return () => { clearTimeout(timer); timers.delete(timer); };
      },
    },
    sha256,
    readOwnIdentity: async () => identity,
    readCapabilities: () => capabilityInput,
    hasInputReadGrant: flags => flags === 1,
    createStage: async binding => {
      const stage = {
        binding, projectRoot: '/project', fresh: true,
        readArchive: async (_uri, flags, preparation) => {
          assert.equal(flags, 1);
          const entries = await decode(new Uint8Array(archive), async (input, output, controlValue) => {
            inflaterCalls++;
            return rawInflate(input, output, controlValue);
          }, preparation);
          stages.push({ entries });
          return entries;
        },
        materialize: async files => {
          materialized.push(files);
        },
        prepareInput: async () => {},
        release: async () => true,
      };
      return stage;
    },
    startRuntime: request => {
      runtimeStarts++;
      runtimeRequests.push(request);
      // Deliberate negative boundary sentinel, not a successful runtime double.
      // These cases test real Core admission/materialization, not Java execution.
      throw new Error('injected_runtime_boundary');
    },
    replyToStudio: async reply => { replies.push(reply); },
    grants: {
      create: async () => { throw new Error('unexpected output grant'); },
      persist: async () => {},
      recover: async () => [],
      revoke: async () => {},
      deleteOwnedData: async () => {},
    },
  };
  const host = production.core.createInteropReceiverHost(ports);
  testContext.after(async () => {
    await host.dispose();
    for (const timer of timers) clearTimeout(timer);
    now++;
  });
  assert.equal(await host.onColdStart(zipWant(production.core, [], 'capabilities')), 'replied');
  assert.equal(replies.length, 1, 'capability handshake must reply once');
  replies.length = 0;
  await host.onReady();
  const accepted = await host.onWarmWant(zipWant(production.core, requestFiles, 'execute'));
  assert.equal(accepted, 'started');
  const terminalReplies = () => replies.filter(reply => reply.parameters.has('resultJson'));
  const until = Date.now() + 5000;
  while (terminalReplies().length === 0 && Date.now() < until) {
    await new Promise(resolve => setTimeout(resolve, 5));
  }
  assert.equal(terminalReplies().length, 1, 'actual Core host must settle its execution terminal');
  const terminal = JSON.parse(terminalReplies()[0].parameters.get('resultJson'));
  assert.equal(terminal.status, 'failed');
  assert.equal(terminal.reason, 'receiver_error');
  assert.equal(terminal.confirmedStop, true, 'the in-memory stage must finish its release');
  return { materialized, stages, replies: terminalReplies(), inflaterCalls, runtimeStarts, runtimeRequests };
}

test('accepted writer cases decode byte-for-byte through the real bounded Node zlib port',
  { timeout: 30000 }, async () => {
    for (const id of ['nested', 'unicode', 'bom-name', 'empty', 'binary', 'max-files', 'max-bytes', 'unicode-path-240']) {
      const item = cases.get(id);
      const active = { count: 0, maximum: 0, calls: [] };
      const inflated = await decode(new Uint8Array(item.archive), async (input, output, preparation) => {
        active.count++;
        active.maximum = Math.max(active.maximum, active.count);
        try {
          const result = await rawInflate(input, output, preparation);
          active.calls.push({ inputConsumed: result.inputConsumed, outputWritten: result.outputWritten });
          return result;
        } finally {
          active.count--;
        }
      }, control().value);
      assert.equal(active.maximum, item.files.length === 0 ? 0 : 1, id + ' inflate must be sequential');
      assert.equal(active.calls.length, item.files.length, id + ' must inflate every member once');
      assertFiles(inflated, expectedFiles(item));
      if (id === 'max-files') assert.equal(inflated.length, 64);
      if (id === 'max-bytes') assert.equal(item.totalUncompressedBytes, 262144);
      if (id === 'unicode-path-240') assert.ok(inflated.some(file => file.path.length === 240));
      if (id === 'empty') {
        assert.ok(inflated.some(file => file.bytes.length === 0));
        assert.ok(active.calls.some(call => call.outputWritten === 0));
      }
      for (const call of active.calls) {
        assert.ok(Number.isSafeInteger(call.inputConsumed) && call.inputConsumed > 0, id);
        assert.ok(Number.isSafeInteger(call.outputWritten) && call.outputWritten >= 0, id);
      }
    }
  });

test('empty ZIP directory record is accepted without calling the inflater', async () => {
  const emptyZip = Buffer.alloc(22);
  emptyZip.writeUInt32LE(0x06054b50, 0);
  const invoked = [];
  const result = await decode(new Uint8Array(emptyZip), async (...args) => { invoked.push(args); },
    control().value);
  assert.deepEqual(Array.from(result), []);
  assert.deepEqual(invoked, []);
});

test('hidden writer case is rejected by the public Core path authority before inflation', async () => {
  const item = cases.get('hidden');
  assert.ok(item.files.some(file => file.path.split('/').some(part => part.startsWith('.'))));
  assert.ok(item.files.some(file => !production.core.validateRelativePath(file.path)));
  const invoked = [];
  await expectCode(decode(new Uint8Array(item.archive), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);
});

test('all member metadata is preflighted before any member is inflated', async () => {
  const source = cases.get('nested').archive;
  const parsed = parseZip(source);
  assert.ok(parsed.entries.length >= 2);
  const mutated = rewriteArchive(source);
  const central = parseZip(mutated).entries[1].cursor;
  mutated.writeUInt16LE(0, central + 10); // second member's method, after the first valid member
  const invoked = [];
  await expectCode(decode(new Uint8Array(mutated), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);
});

test('mutated actual writer archives reject malformed structure, unsafe paths, aliases and size bounds', async () => {
  const source = cases.get('nested').archive;
  const entries = parseZip(source).entries;
  assert.ok(entries.length >= 2);
  const names = entries.map(entry => entry.name);
  const traversalNames = names.slice();
  traversalNames[0] = Buffer.from('../escape');
  const traversal = rewriteArchive(source, { names: traversalNames });
  const invoked = [];
  await expectCode(decode(new Uint8Array(traversal), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const utf8Names = names.slice();
  utf8Names[0] = Buffer.from([0xc0, 0xaf]);
  await expectCode(decode(new Uint8Array(rewriteArchive(source, { names: utf8Names })),
    async (...args) => { invoked.push(args); }, control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const aliasNames = names.slice();
  aliasNames[0] = Buffer.from('_qfli_zip_alias');
  aliasNames[1] = Buffer.from('_qfli_zip_alias/child');
  await expectCode(decode(new Uint8Array(rewriteArchive(source, { names: aliasNames })),
    async (...args) => { invoked.push(args); }, control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const overlap = Buffer.from(source);
  const overlapInfo = parseZip(overlap);
  overlap.writeUInt32LE(overlapInfo.centralOffset - 1, overlapInfo.entries[0].cursor + 42);
  await expectCode(decode(new Uint8Array(overlap), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const localAlias = Buffer.from(source);
  const localAliasInfo = parseZip(localAlias);
  localAlias.writeUInt32LE(localAliasInfo.entries[0].localOffset, localAliasInfo.entries[1].cursor + 42);
  await expectCode(decode(new Uint8Array(localAlias), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const descriptor = Buffer.from(source);
  const descriptorInfo = parseZip(descriptor);
  descriptor.writeUInt16LE(0x0808, descriptorInfo.entries[0].cursor + 8);
  descriptor.writeUInt16LE(0x0808, descriptorInfo.entries[0].localOffset + 6);
  await expectCode(decode(new Uint8Array(descriptor), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  for (const mutation of ['zip64', 'wrong-type-attributes']) {
    const typed = Buffer.from(source);
    const typedInfo = parseZip(typed).entries[0];
    if (mutation === 'zip64') {
      typed.writeUInt16LE(45, typedInfo.cursor + 4);
      typed.writeUInt16LE(45, typedInfo.cursor + 6);
      typed.writeUInt16LE(45, typedInfo.localOffset + 4);
    } else {
      typed.writeUInt32LE(0, typedInfo.cursor + 38);
    }
    await expectCode(decode(new Uint8Array(typed), async (...args) => { invoked.push(args); },
      control().value), 'java_zip_invalid');
    assert.deepEqual(invoked, []);
  }

  const duplicateNames = [Buffer.from('_qfli_duplicate'), Buffer.from('_qfli_duplicate')];
  await expectCode(decode(new Uint8Array(rewriteArchive(source, { names: duplicateNames })),
    async (...args) => { invoked.push(args); }, control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);
  const reversePrefixNames = [Buffer.from('_qfli_prefix/child'), Buffer.from('_qfli_prefix')];
  await expectCode(decode(new Uint8Array(rewriteArchive(source, { names: reversePrefixNames })),
    async (...args) => { invoked.push(args); }, control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const excessiveCount = Buffer.from(source);
  const eocd = excessiveCount.length - 22;
  excessiveCount.writeUInt16LE(65, eocd + 8);
  excessiveCount.writeUInt16LE(65, eocd + 10);
  await expectCode(decode(new Uint8Array(excessiveCount), rawInflate, control().value), 'java_zip_limit');

  const tooLarge = rewriteArchive(source);
  const first = parseZip(tooLarge).entries[0];
  tooLarge.writeUInt32LE(262145, first.cursor + 24);
  tooLarge.writeUInt32LE(262145, first.localOffset + 22);
  await expectCode(decode(new Uint8Array(tooLarge), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_limit');
  assert.deepEqual(invoked, []);

  await expectCode(decode(new Uint8Array(1024 * 1024 + 1), rawInflate, control().value), 'java_zip_limit');

  const trailingArchive = Buffer.concat([source, Buffer.from([0])]);
  await expectCode(decode(new Uint8Array(trailingArchive), async (...args) => { invoked.push(args); },
    control().value), 'java_zip_invalid');
  assert.deepEqual(invoked, []);

  const compressedTail = parseZip(source);
  const tailedMember = Buffer.concat([compressedTail.entries[0].compressed, Buffer.from([0])]);
  await expectOneOf(decode(new Uint8Array(rewriteArchive(source, { compressed: [tailedMember] })),
    rawInflate, control().value), ['java_zip_inflate_result', 'java_zip_inflate_failed']);

  const nonemptyEntry = parseZip(source).entries.find(entry => entry.decodedSize > 0);
  assert.ok(nonemptyEntry, 'the bound mutation needs an actual nonempty compressed member');
  const expansion = Buffer.from(source);
  expansion.writeUInt32LE(nonemptyEntry.decodedSize + 1, nonemptyEntry.cursor + 24);
  expansion.writeUInt32LE(nonemptyEntry.decodedSize + 1, nonemptyEntry.localOffset + 22);
  await expectCode(decode(new Uint8Array(expansion), rawInflate, control().value), 'java_zip_inflate_result');

  const bounded = Buffer.from(source);
  bounded.writeUInt32LE(0, nonemptyEntry.cursor + 24);
  bounded.writeUInt32LE(0, nonemptyEntry.localOffset + 22);
  await expectOneOf(decode(new Uint8Array(bounded), rawInflate, control().value),
    ['java_zip_inflate_failed', 'java_zip_inflate_result']);
});

test('actual inflate detects CRC mismatch and malformed compressed data', async () => {
  const source = cases.get('binary').archive;
  const entry = parseZip(source).entries[0];
  const badCrc = rewriteArchive(source, { crc: [entry.central.readUInt32LE(16) ^ 1] });
  await expectCode(decode(new Uint8Array(badCrc), rawInflate, control().value), 'java_zip_crc_mismatch');

  const compressed = Buffer.alloc(entry.compressedSize, 0xff);
  const invalidDeflate = rewriteArchive(source, { compressed: [compressed] });
  await expectCode(decode(new Uint8Array(invalidDeflate), rawInflate, control().value), 'java_zip_inflate_failed');
});

test('inflater port failures and invalid counters stay distinct from actual zlib success', async () => {
  const source = cases.get('binary').archive;
  await expectCode(decode(new Uint8Array(source), async () => { throw new Error('injected_port_failure'); },
    control().value), 'java_zip_inflate_failed');
  await expectCode(decode(new Uint8Array(source), async () => ({ inputConsumed: 0, outputWritten: 1 }),
    control().value), 'java_zip_inflate_result');
  await expectCode(decode(new Uint8Array(source), async () => ({ inputConsumed: Number.MAX_SAFE_INTEGER, outputWritten: 0 }),
    control().value), 'java_zip_inflate_result');
  await expectCode(decode(new Uint8Array(source), async (_input, output) => ({
    inputConsumed: parseZip(source).entries[0].compressedSize,
    outputWritten: output.length,
  }), control().value), 'java_zip_inflate_result');
  await expectCode(decode(new Uint8Array(source), async (_input, output) => {
    output[output.length - 1] = 0;
    return { inputConsumed: parseZip(source).entries[0].compressedSize, outputWritten: output.length - 1 };
  }, control().value), 'java_zip_inflate_result');
});

for (const reason of ['cancel', 'timeout']) test('held inflate remains owned through ' + reason + ' until the port quiesces', async () => {
  const item = cases.get('binary');
  const stopped = control();
  const gate = deferred();
  let calls = 0;
  let settled = false;
  const pending = decode(new Uint8Array(item.archive), async (input, output, preparation) => {
    calls++;
    await gate.promise;
    if (preparation.stopReason() !== null) throw new Error('port observed stop after quiescence');
    return rawInflate(input, output, preparation);
  }, stopped.value).finally(() => { settled = true; });
  while (calls === 0) await new Promise(resolve => setTimeout(resolve, 0));
  stopped.stop(reason);
  await new Promise(resolve => setTimeout(resolve, 20));
  assert.equal(settled, false, 'stop must not race or abandon an in-flight inflater');
  gate.resolve();
  await expectCode(pending, 'java_zip_stopped');
  assert.equal(calls, 1);
});

test('all members survive mutation of the exact caller ZIP buffer during held real inflate', async () => {
  const item = cases.get('nested');
  assert.ok(item.files.length >= 2, 'a later member must still read the parser-owned archive snapshot');
  const parserInput = new Uint8Array(item.archive);
  const gate = deferred();
  let entered;
  const started = new Promise(resolve => { entered = resolve; });
  const pending = decode(parserInput, async (input, output, preparation) => {
    entered();
    await gate.promise;
    return rawInflate(input, output, preparation);
  }, control().value);
  await started;
  parserInput.fill(0);
  gate.resolve();
  assertFiles(await pending, expectedFiles(item));
});

test('actual Core host materializes only authenticated request.files after ZIP validation', {
  timeout: 30000,
}, async t => {
  const item = cases.get('nested');
  const entry = item.files.find(file => file.actualBytes.length > 0);
  assert.ok(entry, 'the integrity mutation needs an actual nonempty writer file');
  const archiveEntry = parseZip(item.archive).entries.find(member => member.name.equals(utf8(entry.path)));
  assert.ok(archiveEntry, 'select the actual writer member by path, not assumed inventory order');
  const files = [{ path: 'Main.java', bytes: entry.actualBytes }];
  const validArchive = rewriteArchive(item.archive, { entries: [archiveEntry],
    names: [Buffer.from('Main.java')] });
  const result = await runActualCoreHost(t, validArchive, files);
  assert.equal(result.materialized.length, 1);
  assert.equal(result.runtimeStarts, 1, 'accepted bytes must reach the deliberate runtime boundary fault');
  assert.equal(result.materialized[0], result.runtimeRequests[0].files,
    'materialize must receive the actual authenticated request.files object');
  assert.notEqual(result.materialized[0], result.stages[0].entries,
    'Core must materialize its authenticated request snapshot, not parser output');
  assert.notEqual(result.materialized[0][0], result.stages[0].entries[0]);
  assert.notEqual(result.materialized[0][0].bytes, result.stages[0].entries[0].bytes);
  assert.equal(result.materialized[0][0].path, files[0].path);
  assert.deepEqual(Buffer.from(result.materialized[0][0].bytes), files[0].bytes);

  const altered = Buffer.from(files[0].bytes);
  altered[0] ^= 0xff;
  assert.equal(altered.length, files[0].bytes.length);
  assert.notEqual(sha256(altered), sha256(files[0].bytes));
  const mismatch = await runActualCoreHost(t, validArchive, [{ path: files[0].path, bytes: altered }]);
  assert.deepEqual(mismatch.materialized, [], 'Core SHA gate must reject altered request bytes before materialize');
  assert.equal(mismatch.runtimeStarts, 0, 'Core SHA gate must reject before runtime start');
  assert.ok(mismatch.inflaterCalls > 0, 'the actual archive was parsed before authenticated mismatch');
  assert.equal(mismatch.stages.length, 1, 'ZIP parsing must succeed before Core rejects the SHA mismatch');
  assertFiles(mismatch.stages[0].entries, files);

  const alteredArchiveBytes = Buffer.from(files[0].bytes);
  alteredArchiveBytes[0] ^= 0xff;
  assert.equal(alteredArchiveBytes.length, files[0].bytes.length);
  const alteredArchive = rewriteArchive(item.archive, {
    entries: [archiveEntry],
    names: [Buffer.from('Main.java')],
    compressed: [deflateRawSync(alteredArchiveBytes)],
    crc: [crc32(alteredArchiveBytes)],
  });
  const archiveMismatch = await runActualCoreHost(t, alteredArchive, files);
  assert.deepEqual(archiveMismatch.materialized, [],
    'Core SHA gate must reject a CRC-valid archive with altered authenticated bytes');
  assert.equal(archiveMismatch.runtimeStarts, 0);
  assert.ok(archiveMismatch.inflaterCalls > 0);
  assert.equal(archiveMismatch.stages.length, 1, 'the CRC-valid ZIP must decode before Core rejects it');
  assertFiles(archiveMismatch.stages[0].entries, [{ path: files[0].path, bytes: alteredArchiveBytes }]);

  const hidden = cases.get('hidden');
  const rejected = await runActualCoreHost(t, hidden.archive, files);
  assert.deepEqual(rejected.materialized, [], 'a hidden writer path must never reach materialize');
  assert.deepEqual(rejected.stages, [], 'failed parser preflight must not publish entries to Core');
  assert.equal(rejected.inflaterCalls, 0, 'Core must reject the hidden path before raw inflate');
  assert.equal(rejected.runtimeStarts, 0, 'Core must not start a runtime for the hidden archive');
});
