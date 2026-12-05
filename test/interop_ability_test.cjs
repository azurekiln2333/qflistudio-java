// Production lifecycle and shared-JDK regressions. GitHub host doubles do not
// establish ArkTS compatibility, native scheduling or device focus behavior.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const ts = require(process.env.QFLI_TYPESCRIPT || process.env.QFLI_TYPESCRIPT_PATH || 'typescript');

function load(relativePath, modules, globals = {}) {
  const filename = path.resolve(__dirname, '..', relativePath);
  const compiled = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS },
    reportDiagnostics: true,
  });
  assert.deepEqual(compiled.diagnostics, []);
  const module = { exports: {} };
  vm.runInNewContext(compiled.outputText, {
    module, exports: module.exports,
    require: (name) => {
      assert.ok(Object.hasOwn(modules, name), `Unexpected system import: ${name}`);
      return modules[name];
    },
    console: { error: () => {} },
    ...globals,
  }, { filename });
  return module.exports;
}

function deferred() {
  let resolve;
  const promise = new Promise((complete) => { resolve = complete; });
  return { promise, resolve };
}

const flush = () => new Promise((resolve) => setImmediate(resolve));
const parameters = (id = 'session_first') => ({
  sessionId: id, sessionToken: '1234567890abcdef', callerBundle: 'com.azurekiln.qflistudio',
  'ohos.aafwk.param.callerBundleName': 'com.azurekiln.qflistudio',
  action: 'run', timeoutMs: 5000,
});

function foreground(options = {}) {
  const compile = deferred();
  const reply = deferred();
  const calls = { prepared: [], compiled: [], replies: [], raw: [], released: [], terminated: 0, minimized: 0, logs: [] };
  class Refusal extends Error {
    constructor(code, message) { super(message); this.code = code; }
  }
  const modules = {
    '@kit.AbilityKit': { UIAbility: class {} },
    '@kit.ArkUI': { window: { getLastWindow: async () => ({ minimize: async () => { calls.minimized++; } }) } },
    '@kit.BackgroundTasksKit': { backgroundTaskManager: {
      requestSuspendDelay: () => ({ requestId: 71, actualDelayTime: 10000 }),
      cancelSuspendDelay: (id) => calls.released.push(id),
    } },
    './InteropReceiver': {
      Refusal,
      parseRequest: (source) => {
        if (options.parseFailure) throw new Refusal('bad_request', 'Invalid request');
        return source;
      },
      prepareProject: async (context, request) => {
        calls.prepared.push(request.sessionId);
        return { root: '/project' };
      },
      compileAndRun: async (context, request) => {
        calls.compiled.push(request.sessionId);
        await compile.promise;
        if (options.runFailure) throw new Error('Native failure');
      },
      emit: async (context, request, seq, event, text, exitCode, code) => {
        calls.replies.push({ request, seq, event, text, exitCode, code });
        if (options.waitForReply) await reply.promise;
      },
    },
  };
  const { default: Ability } = load('ohos/entry/src/main/ets/interop/InteropAbility.ets', modules, {
    console: { error: (line) => calls.logs.push(line) },
  });
  const ability = new Ability();
  ability.context = {
    terminateSelf: async () => { calls.terminated++; },
    startAbility: async (want) => { calls.raw.push(want); },
  };
  return { ability, calls, compile, reply };
}

test('foreground pending request survives a busy Want and owns its allowance', async () => {
  const fixture = foreground();
  fixture.ability.onCreate({ parameters: parameters() });
  fixture.ability.onNewWant({ parameters: parameters('session_second') });
  await flush();
  assert.deepEqual(fixture.calls.compiled, []);
  assert.equal(fixture.calls.raw.length, 1);
  assert.equal(fixture.calls.raw[0].parameters.sessionId, 'session_second');
  assert.equal(fixture.calls.raw[0].parameters.sessionToken, '1234567890abcdef');
  assert.equal(fixture.calls.raw[0].action, 'action.system.qfli.interop.event');
  assert.equal(fixture.calls.terminated, 0);
  fixture.ability.onWindowStageCreate({ loadContent: (page, callback) => {
    assert.equal(page, 'pages/InteropIdle');
    callback(undefined);
  } });
  await flush();
  assert.deepEqual(fixture.calls.compiled, ['session_first']);
  assert.deepEqual(fixture.calls.released, []);
  assert.equal(fixture.calls.terminated, 0);
  assert.deepEqual(fixture.calls.logs.filter((line) => line.includes('WINDOW_FAILED')), []);
  fixture.compile.resolve();
  await flush();
  assert.deepEqual(fixture.calls.released, [71]);
  assert.equal(fixture.calls.terminated, 1);
  assert.equal(fixture.calls.minimized, 1);
});

test('foreground idle warm Want routes immediately after the previous request completes', async () => {
  const fixture = foreground();
  fixture.ability.onCreate({ parameters: parameters() });
  fixture.ability.onWindowStageCreate({ loadContent: (page, callback) => callback(null) });
  await flush();
  assert.deepEqual(fixture.calls.prepared, ['session_first']);
  assert.deepEqual(fixture.calls.compiled, ['session_first']);
  assert.deepEqual(fixture.calls.released, []);
  assert.equal(fixture.calls.terminated, 0);
  assert.equal(fixture.calls.minimized, 0);
  fixture.compile.resolve();
  await flush();
  assert.deepEqual(fixture.calls.released, [71]);
  assert.equal(fixture.calls.terminated, 1);
  assert.equal(fixture.calls.minimized, 1);

  fixture.ability.onNewWant({ parameters: parameters('session_warm') });
  assert.deepEqual(fixture.calls.prepared, ['session_first', 'session_warm'],
    'an idle warm Want must dispatch without another window-stage callback');
  await flush();
  assert.deepEqual(fixture.calls.prepared, ['session_first', 'session_warm']);
  assert.deepEqual(fixture.calls.compiled, ['session_first', 'session_warm']);
  assert.deepEqual(fixture.calls.raw, []);
  assert.deepEqual(fixture.calls.replies, []);
  assert.deepEqual(fixture.calls.released, [71, 71]);
  assert.equal(fixture.calls.terminated, 2);
  assert.equal(fixture.calls.minimized, 2);
});

test('foreground analyze without payload replies once without preparing or running a project', async () => {
  const fixture = foreground({ waitForReply: true });
  const request = { ...parameters('session_probe'), action: 'analyze' };
  assert.equal(Object.hasOwn(request, 'payloadUri'), false);
  fixture.ability.onCreate({ parameters: request });
  fixture.ability.onWindowStageCreate({ loadContent: (page, callback) => callback(null) });
  await flush();
  assert.deepEqual(fixture.calls.prepared, []);
  assert.deepEqual(fixture.calls.compiled, []);
  assert.equal(fixture.calls.replies.length, 1);
  const event = fixture.calls.replies[0];
  assert.equal(event.request.sessionId, request.sessionId);
  assert.equal(event.request.sessionToken, request.sessionToken);
  assert.equal(event.request.callerBundle, request.callerBundle);
  assert.equal(event.seq, 1);
  assert.equal(event.event, 'done');
  assert.equal(event.exitCode, 0);
  assert.equal(event.code, undefined);
  assert.deepEqual(fixture.calls.released, []);
  assert.equal(fixture.calls.terminated, 0);
  assert.equal(fixture.calls.minimized, 0);

  fixture.reply.resolve();
  await flush();
  assert.equal(fixture.calls.replies.length, 1);
  assert.deepEqual(fixture.calls.prepared, []);
  assert.deepEqual(fixture.calls.compiled, []);
  assert.deepEqual(fixture.calls.raw, []);
  assert.deepEqual(fixture.calls.released, [71]);
  assert.equal(fixture.calls.terminated, 1);
  assert.equal(fixture.calls.minimized, 1);
});

test('foreground generic error uses sequence one and awaits refusal before release', async () => {
  const fixture = foreground({ runFailure: true, waitForReply: true });
  fixture.ability.onCreate({ parameters: parameters() });
  fixture.ability.onWindowStageCreate({ loadContent: (page, callback) => callback({ code: 0 }) });
  fixture.compile.resolve();
  await flush();
  assert.equal(fixture.calls.replies.length, 1);
  const event = fixture.calls.replies[0];
  assert.equal(event.seq, 1);
  assert.equal(event.event, 'error');
  assert.equal(event.code, 'internal');
  assert.equal(fixture.calls.terminated, 0);
  assert.deepEqual(fixture.calls.released, []);
  fixture.reply.resolve();
  await flush();
  assert.equal(fixture.calls.terminated, 1);
  assert.deepEqual(fixture.calls.released, [71]);
});

test('foreground raw refusal never launches a caller-selected external bundle', async () => {
  const fixture = foreground({ parseFailure: true });
  fixture.ability.onCreate({ parameters: { ...parameters(), callerBundle: 'com.example.other' } });
  fixture.ability.onWindowStageCreate({ loadContent: (page, callback) => callback(null) });
  await flush();
  assert.deepEqual(fixture.calls.raw, []);
  assert.deepEqual(fixture.calls.compiled, []);
  assert.equal(fixture.calls.terminated, 1);
});

test('shared JDK preparation retries after direct failure and shares the channel cache', async () => {
  const handlers = new Map();
  const directories = new Set(['/files/usr/lib/modules']);
  const manifest = { version: 1, id: 'fixture-jdk', libraries: [] };
  let reads = 0;
  const api = load('ohos/entry/src/main/ets/entryability/JavaBridge.ets', {
    '@kit.CoreFileKit': { fileIo: {
      accessSync: (name) => name === '/files/usr/.qfli-jdk-id' || directories.has(name),
      readTextSync: () => manifest.id,
      mkdirSync: (name) => directories.add(name),
    } },
    '@kit.BasicServicesKit': { zlib: {} },
    '@kit.ArkTS': { util: { TextDecoder: { create: () => ({
      decodeWithStream: (bytes) => Buffer.from(bytes).toString('utf8'),
    }) } } },
    '@ohos/flutter_ohos': { MethodChannel: class {
      constructor(messenger, name) { this.name = name; }
      setMethodCallHandler(handler) { handlers.set(this.name, handler); }
    } },
    'libqfli_jdk_layout.so': { getLayout: () => ({ abi: 'arm64-v8a', libraryDirectory: '/libs' }) },
  });
  const context = {
    filesDir: '/files', cacheDir: '/cache',
    resourceManager: { getRawFileContent: async () => {
      reads++;
      if (reads === 1) throw new Error('Temporary resource failure');
      return Buffer.from(JSON.stringify(manifest));
    } },
  };
  const first = api.prepareJdk(context);
  assert.equal(api.prepareJdk(context), first, 'concurrent callers share extraction');
  await assert.rejects(first, /Temporary resource failure/);
  const retry = api.prepareJdk(context);
  assert.notEqual(retry, first, 'a direct interop failure must not poison the cache');
  api.configureJavaChannel({ dartExecutor: { getBinaryMessenger: () => ({}) } }, context);
  const channelResult = new Promise((resolve, reject) => {
    handlers.get('qfli_jvmx/jdk').onMethodCall({ method: 'prepare' }, {
      success: resolve,
      error: (code, message) => reject(new Error(`${code}: ${message}`)),
    });
  });
  const [layout, result] = await Promise.all([retry, channelResult]);
  assert.equal(layout.home, '/files/usr');
  assert.equal(result.get('home'), layout.home);
  assert.equal(result.get('libraryDirectory'), '/libs');
  assert.equal(reads, 2);
  assert.equal(api.prepareJdk(context), retry);
  assert.equal(directories.has('/files/usr/tmp'), true);
});

test('background missing foreground callback is bounded and never launches a runner', async () => {
  const timers = new Map();
  const replies = [];
  let nextId = 0;
  let runners = 0;
  let terminated = 0;
  let disposed = 0;
  const api = load('ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets', {
    '@kit.AbilityKit': { UIAbility: class {} },
    './InteropReceiver': { parseRequest: (source) => source, Refusal: class extends Error {} },
    './InteropBackgroundRunner': {
      BACKGROUND_STUDIO: 'com.azurekiln.qflistudio',
      BackgroundCancelGate: class { arm() {} dispose() { disposed++; } },
      BackgroundEventWriter: class { async send(...event) { replies.push(event); } },
      InteropBackgroundRunner: class { constructor() { runners++; } },
    },
  }, {
    setTimeout: (callback, duration) => { const id = ++nextId; timers.set(id, { callback, duration }); return id; },
    clearTimeout: (id) => timers.delete(id),
  });
  const ability = new api.default();
  ability.context = { terminateSelf: async () => { terminated++; } };
  ability.onCreate({ parameters: parameters() });
  ability.onWindowStageCreate({ getMainWindowSync: () => ({}), loadContent: (page, callback) => callback(null) });
  ability.onForeground();
  assert.equal(runners, 0);
  assert.equal(timers.size, 1);
  const [id, timer] = timers.entries().next().value;
  assert.equal(timer.duration, 8000);
  timers.delete(id);
  timer.callback();
  await flush();
  assert.equal(runners, 0);
  assert.equal(replies.length, 1);
  assert.equal(replies[0][0], 'error');
  assert.equal(replies[0][3], 'internal');
  assert.equal(terminated, 1);
  ability.onDestroy();
  assert.equal(disposed, 1);
  assert.equal(timers.size, 0);
});
