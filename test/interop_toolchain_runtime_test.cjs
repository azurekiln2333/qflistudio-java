// Hosted production runtime tests. Successful compilation always uses real JDK17.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createHash } = require('node:crypto');
const { spawn, spawnSync, execFileSync } = require('node:child_process');
const { setTimeout: delay } = require('node:timers/promises');
const { test } = require('node:test');

assert.equal(process.env.GITHUB_ACTIONS, 'true');
assert.equal(process.env.RUNNER_ENVIRONMENT, 'github-hosted');
assert.equal(process.platform, 'linux');
assert.ok(process.env.QFLI_TYPESCRIPT, 'workflow must supply the pinned transpiler');
const ts = require(process.env.QFLI_TYPESCRIPT);
assert.equal(ts.version, '4.9.5');
const CORE_REF = '97cad7ed134f6f9f3f1dae00a1a4a51586b4a524';
const coreRoot = process.env.QFLI_TOOLCHAIN_CORE_ROOT;
assert.ok(coreRoot && path.isAbsolute(coreRoot));
assert.equal(execFileSync('git', ['-C', coreRoot, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(), CORE_REF);
const javaHome = process.env.JAVA_HOME;
assert.ok(javaHome && path.isAbsolute(javaHome));
const java = path.join(javaHome, 'bin/java');
assert.ok(fs.statSync(java).isFile());
const jdkVersion = spawnSync(java, ['-version'], { encoding: 'utf8' });
assert.equal(jdkVersion.status, 0);
assert.ok(jdkVersion.stderr.includes('version "17.') || jdkVersion.stderr.includes('version "17"'),
  'the real compiler runtime must be JDK 17');
const etsRoot = path.resolve(__dirname, '../ohos/entry/src/main/ets');
const sharedRoot = path.join(etsRoot, 'interop/shared/core');
const runtimePath = path.join(etsRoot, 'interop/JavaToolchainRuntime.ets');
const publicationPath = path.join(etsRoot, 'interop/JavaToolchainPublication.ets');
for (const name of ['capability_codec', 'event_writer', 'identity', 'index', 'payload_grants',
  'receiver_host', 'request_codec', 'session_registry', 'strict_json', 'types']) {
  const expected = execFileSync('git', ['-C', coreRoot, 'show',
    CORE_REF + ':interop/ohos/receiver/v1/' + name + '.ets']);
  assert.deepEqual(fs.readFileSync(path.join(sharedRoot, name + '.ets')), expected,
    'the test must execute byte-identical accepted Core: ' + name);
}
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const utf8 = text => Buffer.from(text, 'utf8');
const BUNDLE = 'com.azurekiln.qfli.java';
const BRIDGE = 'fixture.java.runtime.reply';

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  promise.catch(() => {});
  return { promise, resolve, reject };
}

async function waitUntil(predicate, message, milliseconds = 15000) {
  const deadline = Date.now() + milliseconds;
  while (!predicate()) {
    assert.ok(Date.now() < deadline, message);
    await delay(10);
  }
}

async function pending(promise, message) {
  let settled = false;
  promise.then(() => { settled = true; }, () => { settled = true; });
  await delay(65);
  assert.equal(settled, false, message);
}

function productionModules(system) {
  const cache = new Map();
  const sandbox = vm.createContext({ console, setTimeout, clearTimeout, TextEncoder, TextDecoder,
    Uint8Array, ArrayBuffer, Map, Set, Promise, Error, TypeError, Number });
  const load = filename => {
    const full = path.resolve(filename);
    if (cache.has(full)) return cache.get(full).exports;
    assert.ok(full === runtimePath || full === publicationPath || full.startsWith(sharedRoot + path.sep), full);
    const module = { exports: {} };
    cache.set(full, module);
    const transformed = ts.transpileModule(fs.readFileSync(full, 'utf8'), {
      fileName: full.replace(/\.ets$/, '.ts'), reportDiagnostics: true,
      compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS, strict: true },
    });
    assert.deepEqual((transformed.diagnostics || []).filter(item => item.category === ts.DiagnosticCategory.Error), [],
      'production ETS must transpile: ' + full);
    const requirePort = name => {
      if (Object.prototype.hasOwnProperty.call(system, name)) return system[name];
      assert.ok(name.startsWith('.'), 'unexpected dependency ' + name);
      return load(path.resolve(path.dirname(full), name + '.ets'));
    };
    new vm.Script('(function(require,module,exports){' + transformed.outputText + '\n})',
      { filename: full }).runInContext(sandbox)(requirePort, module, module.exports);
    return module.exports;
  };
  return { runtime: load(runtimePath), publication: load(publicationPath), core: load(path.join(sharedRoot, 'index.ets')) };
}

function capabilityInput() {
  // Private host fixture only. Product OHOS capabilities remain unchanged.
  return JSON.stringify({ schema: 1, protocol: 'qfli-toolchain/1', revision: 1,
    language: 'java', languages: ['java'], platforms: {
      android: { actions: [], commands: {}, delivery: 'none', presentation: 'caller', nestedPath: false },
      ohos: { actions: [{ action: 'compile', languages: ['java'], engine: 'openjdk-17', mode: 'artifact',
        inputs: ['source'], outputs: ['java-class'], stdinPolicy: 'none', acceptedExtensions: ['.java'] }],
        commands: {}, delivery: 'final', presentation: 'receiver', nestedPath: true },
    } });
}

function makeWant(core, files, options = {}) {
  const purpose = options.purpose || 'execute';
  const executing = purpose === 'execute';
  const payload = executing ? JSON.stringify(files.map(file =>
    ({ path: file.path, content: Buffer.from(file.bytes).toString('base64') }))) : '[]';
  const parameters = new Map([
    [core.CALLER_BUNDLE_KEY, core.STUDIO_BUNDLE], [core.CALLER_UID_KEY, '10'], [core.CALLER_TOKEN_KEY, '11'],
    ['protocol', 'qfli-interop/1'], ['sessionId', options.sessionId || 'a'.repeat(32)],
    ['sessionToken', 'b'.repeat(64)], ['generation', options.generation || 1],
    ['expectedReceiverBundle', BUNDLE], ['callerBundle', core.STUDIO_BUNDLE], ['bridgeAction', BRIDGE],
    ['language', 'java'], ['entry', executing ? files.find(file => file.path.endsWith('.java')).path : ''],
    ['action', executing ? 'compile' : 'analyze'], ['stdin', ''], ['stdinPresent', false],
    ['timeoutMs', '120000'], ['files', payload], ['filesDigest', sha256(utf8(payload))],
    ['purpose', purpose], ['extensionRevision', '1'],
  ]);
  if (executing) { parameters.set('argvJson', '[]'); parameters.set('optionsJson', '{}'); }
  return executing ? { parameters, uri: 'file://fixture/project.zip', flags: 1 } : { parameters };
}

function fixture(t, sources = { 'Main.java': 'public class Main {}' }, options = {}) {
  const base = process.env.RUNNER_TEMP;
  assert.ok(base && path.isAbsolute(base));
  const root = fs.mkdtempSync(path.join(base, 'java-runtime-host-'));
  const project = path.join(root, 'project');
  const cache = path.join(root, 'cache');
  fs.mkdirSync(project); fs.mkdirSync(cache);
  const files = Object.entries(sources).map(([name, text]) => ({ path: name, bytes: utf8(text) }));
  for (const file of files) {
    const target = path.join(project, file.path);
    fs.mkdirSync(path.dirname(target), { recursive: true }); fs.writeFileSync(target, file.bytes);
  }
  const events = [];
  const records = new Map();
  const openFiles = new Map();
  const faults = { remove: 0, read: 0, close: 0, poll: 0, cancel: 0 };
  let nextHandle = 0x60000000;
  let clockOffset = 0;
  let runtime;
  let publicationFiles = null;
  const calls = { prepare: 0, starts: [], cancels: [], polls: [], removed: [], publications: [], opened: [] };
  const now = () => Math.floor(performance.now()) + clockOffset;
  const workRoots = () => {
    const directory = path.join(cache, 'qfli_toolchain_runtime');
    return fs.existsSync(directory) ? fs.readdirSync(directory).map(name => path.join(directory, name)) : [];
  };
  const io = {
    OpenMode: { READ_ONLY: fs.constants.O_RDONLY, NOFOLLOW: fs.constants.O_NOFOLLOW },
    accessSync: name => fs.existsSync(name),
    mkdirSync: (name, recursive = false) => fs.mkdirSync(name, { recursive }),
    mkdtempSync: template => {
      assert.ok(template.endsWith('XXXXXX')); return fs.mkdtempSync(template.slice(0, -6));
    },
    lstatSync: name => fs.lstatSync(name),
    statSync: value => typeof value === 'number' ? fs.fstatSync(value) : fs.statSync(value),
    listFileSync: name => fs.readdirSync(name),
    openSync: (name, mode) => {
      calls.opened.push(name);
      const file = { fd: fs.openSync(name, mode), path: name }; openFiles.set(file.fd, file); return file;
    },
    closeSync: value => {
      assert.equal(typeof value, 'object', 'production close must use the retained SDK File object');
      const fd = typeof value === 'number' ? value : value.fd;
      assert.ok(openFiles.has(fd), 'close must retain the original SDK File owner');
      assert.equal(openFiles.get(fd), value);
      if (faults.close > 0) { faults.close--; throw new Error('injected_before_effect_close'); }
      fs.closeSync(fd); openFiles.delete(fd);
    },
    readSync: (fd, buffer, { offset, length }) => {
      if (faults.read > 0) { faults.read--; throw new Error('injected_before_effect_read'); }
      return fs.readSync(fd, new Uint8Array(buffer), 0, Math.min(length, options.shortRead || length), offset);
    },
    rmdirSync: name => {
      assert.ok(name.startsWith(cache + path.sep + 'qfli_toolchain_runtime' + path.sep));
      assert.ok([...records.values()].every(record => record.reported),
        'scratch must survive until native terminal/drain confirmation');
      assert.equal(openFiles.size, 0, 'runtime readers must close before deletion');
      if (faults.remove > 0) { faults.remove--; throw new Error('injected_before_effect_remove'); }
      events.push('runtime.remove'); calls.removed.push(name); fs.rmSync(name, { recursive: true });
    },
  };
  const native = {
    startJava: (home, libraries, cwd, input, output, error, args) => {
      assert.equal(home, javaHome); assert.equal(libraries, path.join(javaHome, 'lib'));
      assert.equal(cwd, project); assert.equal(input, '/dev/null'); assert.equal(args[0], 'java');
      assert.equal(args[args.indexOf('-m') + 1], 'jdk.compiler/com.sun.tools.javac.Main');
      assert.equal(args[args.indexOf('--release') + 1], '17');
      assert.equal(args[args.indexOf('-encoding') + 1], 'UTF-8');
      assert.ok(args.includes('-proc:none') && args.includes('-implicit:none'));
      assert.ok(args.includes('-Djava.io.tmpdir=' + javaHome + '/tmp'));
      const expectedSources = files.filter(file => file.path.endsWith('.java')).map(file => project + '/' + file.path).sort();
      assert.deepEqual(Array.from(args).slice(-expectedSources.length), expectedSources);
      const inputFd = fs.openSync(input, 'r'); const outFd = fs.openSync(output, 'w'); const errFd = fs.openSync(error, 'w');
      let child;
      try {
        const environment = { ...process.env, JAVA_HOME: javaHome, CLASSPATH: '' };
        delete environment.JDK_JAVA_OPTIONS; delete environment.JAVA_TOOL_OPTIONS; delete environment._JAVA_OPTIONS;
        child = spawn(java, Array.from(args).slice(1), { cwd, detached: true,
          env: environment,
          stdio: [inputFd, outFd, errFd] });
      } finally { fs.closeSync(inputFd); fs.closeSync(outFd); fs.closeSync(errFd); }
      const handle = nextHandle++;
      assert.notEqual(handle, child.pid, 'bridge handles must not be OS PIDs');
      const exited = deferred();
      const record = { handle, child, cwd, output, error, args: Array.from(args), exited: exited.promise,
        exit: null, spawnError: null, reported: false, drainHeld: !!options.holdDrain, transformed: false };
      records.set(handle, record); calls.starts.push(record); events.push('native.start');
      if (options.stopAtStart) process.kill(child.pid, 'SIGSTOP');
      child.once('error', failure => { record.spawnError = failure; exited.resolve(); });
      child.once('exit', (code, signal) => {
        record.exit = signal === 'SIGKILL' ? 137 : code; events.push('native.exit'); exited.resolve();
      });
      return handle;
    },
    pollJava: handle => {
      const record = records.get(handle); assert.ok(record); calls.polls.push(handle);
      if (faults.poll > 0) { faults.poll--; throw new Error('injected_poll'); }
      if (record.spawnError) throw record.spawnError;
      if (record.exit === null || record.drainHeld) return null;
      assert.equal(record.reported, false, 'known terminal handles must not be polled again');
      if (!record.transformed && options.afterExit) { record.transformed = true; options.afterExit(record); }
      record.reported = true; events.push('native.terminal'); return record.exit;
    },
    cancelJava: handle => {
      const record = records.get(handle); assert.ok(record); calls.cancels.push(handle); events.push('native.cancel');
      assert.equal(record.reported, false, 'known terminal handles must not be cancelled again');
      if (faults.cancel > 0) { faults.cancel--; throw new Error('injected_cancel'); }
      if (record.exit === null) {
        try { process.kill(-record.child.pid, 'SIGKILL'); } catch (error) { if (error.code !== 'ESRCH') throw error; }
      }
    },
  };
  const modules = productionModules({
    '@kit.AbilityKit': { common: {} }, '@kit.CoreFileKit': { fileIo: io },
    '@kit.ArkTS': { util: { TextDecoder: { create: (label, decoderOptions) => {
      const decoder = new TextDecoder(label, decoderOptions);
      return { decodeToString: (bytes, flags) => decoder.decode(bytes, flags) };
    } } } },
    'libqfli_jdk_layout.so': native,
    '../entryability/JavaBridge': { prepareJdk: async () => {
      calls.prepare++; events.push('prepare'); if (options.preparationGate) await options.preparationGate.promise;
      return { home: javaHome, libraryDirectory: path.join(javaHome, 'lib'), java, javac: path.join(javaHome, 'bin/javac') };
    } },
  });
  const { core } = modules;
  const capabilities = core.decodeReceiverCapabilities(capabilityInput(), sha256);
  const want = makeWant(core, files);
  const correlation = core.decodeCorrelation(want, BUNDLE, BRIDGE); assert.ok(correlation);
  const request = core.decodeAuthenticatedRequest(want, correlation, capabilities, sha256);
  const binding = { ...correlation, receiver: { bundle: BUNDLE, uid: 20, token: 21, version: '42' } };
  const execution = { binding, projectRoot: project, deadlineMs: now() + 120000,
    input: { stdinPresent: false, bytes: new Uint8Array(), policy: core.StdinPolicy.none,
      fallback: core.ReceiverInputFallback.eof, overlay: core.ReceiverInputOverlay.none, eof: true },
    previewReady: () => assert.fail('compile must not signal preview readiness'),
    publishArtifacts: async artifacts => {
      assert.ok(runtime, 'publication must follow the synchronous handle return');
      events.push('publish.begin'); calls.publications.push(artifacts); publicationFiles = artifacts;
      if (options.publicationGate) await options.publicationGate.promise;
      events.push('publish.end');
      const time = now();
      return { id: 'direct-fixture-grant', binding, uri: 'file://fixture/classes.zip',
        size: artifacts.reduce((count, file) => count + file.bytes.length, 0),
        sha256: sha256(Buffer.concat(artifacts.map(file => Buffer.from(file.bytes)))),
        files: artifacts.map(file => file.descriptor), createdAtMs: time, expiresAtMs: time + 900000, epoch: 'host-boot' };
    },
  };
  const startRuntime = (req = request, context = execution) => {
    const preparations = calls.prepare;
    runtime = modules.runtime.createJavaToolchainStartRuntime({ cacheDir: cache }, now, sha256)(req, context);
    assert.ok(runtime && runtime.completion && typeof runtime.stopAndRelease === 'function');
    assert.equal(calls.prepare, preparations, 'prepare must begin after the synchronous stop handle exists');
    return runtime;
  };
  t.after(async () => {
    options.preparationGate?.resolve(); options.publicationGate?.reject(new Error('fixture_cleanup'));
    for (const record of records.values()) {
      record.drainHeld = false;
      if (record.exit === null) {
        try { process.kill(-record.child.pid, 'SIGKILL'); } catch (error) { if (error.code !== 'ESRCH') throw error; }
      }
    }
    await Promise.all([...records.values()].map(record => record.exited));
    for (const file of openFiles.values()) { try { fs.closeSync(file.fd); } catch {} }
    openFiles.clear();
    if (runtime) await Promise.race([runtime.completion.catch(() => {}), delay(1000)]);
    assert.ok(root.startsWith(base + path.sep + 'java-runtime-host-'));
    fs.rmSync(root, { recursive: true, force: true });
  });
  return { ...modules, root, project, cache, files, request, binding, execution, start: startRuntime, now,
    calls, records, events, workRoots, faults, openFiles,
    advance: milliseconds => { clockOffset += milliseconds; }, artifacts: () => publicationFiles, handle: () => runtime };
}

function successful(outcome) {
  assert.equal(outcome.exitCode, 0); assert.equal(outcome.outputTruncated, false);
}

function stopOutcome(outcome, stopped = true, released = true) {
  assert.equal(outcome.runtimeStopped, stopped); assert.equal(outcome.resourcesReleased, released);
}

test('real javac compiles nested UTF8 sources and never runs main, then publishes exact usable classes',
  { timeout: 30000 }, async t => {
    const f = fixture(t, {
      '说明.txt': 'declared non-Java input',
      'p/Helper.java': 'package p; public class Helper { public static String value() { return "真实类字节"; } }',
      'p/Main.java': 'package p; public class Main { static { if (Boolean.parseBoolean("true")) throw new RuntimeException("MAIN_MUST_NOT_RUN"); } public static void main(String[] a) { throw new AssertionError("MAIN_MUST_NOT_RUN"); } public static class Nested {} }',
      '目录/名字.java': 'package 目录; public class 名字 { public static String 值() { return "中文😀"; } }',
    }, { shortRead: 7 });
    const handle = f.start(); successful(await handle.completion);
    assert.equal(f.calls.starts.length, 1, 'compile must not launch the compiled main');
    const artifacts = f.artifacts();
    assert.deepEqual(Array.from(artifacts, file => file.path),
      ['classes/p/Helper.class', 'classes/p/Main$Nested.class', 'classes/p/Main.class', 'classes/目录/名字.class']);
    const work = f.workRoots()[0]; assert.ok(fs.existsSync(work));
    for (const [index, artifact] of artifacts.entries()) {
      const bytes = Buffer.from(artifact.bytes);
      assert.equal(bytes.readUInt32BE(0), 0xcafebabe); assert.equal(bytes.readUInt16BE(6), 61);
      assert.equal(artifact.descriptor.id, 'java-class-' + String(index + 1).padStart(4, '0'));
      assert.equal(artifact.descriptor.path, artifact.path); assert.equal(artifact.descriptor.size, bytes.length);
      assert.equal(artifact.descriptor.sha256, sha256(bytes)); assert.equal(artifact.descriptor.type, 'java-class');
      assert.equal(artifact.descriptor.abi, 'none'); assert.equal(artifact.descriptor.runMode, 'vm');
      assert.deepEqual(fs.readFileSync(path.join(work, artifact.path)), bytes);
    }
    const inspected = execFileSync(path.join(javaHome, 'bin/javap'),
      ['-classpath', path.join(work, 'classes'), 'p.Helper', '目录.名字'], { encoding: 'utf8' });
    assert.match(inspected, /java\.lang\.String value\(\)/); assert.match(inspected, /java\.lang\.String 值\(\)/);
    const copiedClasses = path.join(f.root, 'copied-classes'); fs.mkdirSync(copiedClasses);
    for (const artifact of artifacts) {
      const target = path.join(copiedClasses, artifact.path.slice('classes/'.length));
      fs.mkdirSync(path.dirname(target), { recursive: true }); fs.writeFileSync(target, artifact.bytes);
    }
    const polls = f.calls.polls.length;
    stopOutcome(await handle.stopAndRelease('completed'));
    assert.equal(fs.existsSync(work), false); assert.equal(f.calls.polls.length, polls); assert.equal(f.calls.cancels.length, 0);
    // A separate test-only runner consumes copied artifacts after runtime cleanup.
    // Neither it nor its source enters the accepted request or the project stage.
    const runnerSource = path.join(f.root, 'RuntimeArtifactConsumer.java');
    const runnerClasses = path.join(f.root, 'consumer-classes'); const emptySources = path.join(f.root, 'empty-sources');
    fs.mkdirSync(runnerClasses); fs.mkdirSync(emptySources);
    fs.writeFileSync(runnerSource, 'public class RuntimeArtifactConsumer { public static void main(String[] a) { System.out.print(p.Helper.value() + "|" + 目录.名字.值()); } }');
    execFileSync(path.join(javaHome, 'bin/javac'), ['--release', '17', '-encoding', 'UTF-8', '-proc:none',
      '-sourcepath', emptySources, '-classpath', copiedClasses, '-d', runnerClasses, runnerSource], { cwd: f.root });
    const actualOutput = execFileSync(java, ['-Dfile.encoding=UTF-8', '-classpath',
      runnerClasses + path.delimiter + copiedClasses, 'RuntimeArtifactConsumer'], { cwd: f.root, encoding: 'utf8' });
    assert.equal(actualOutput, '真实类字节|中文😀');
    assert.equal(f.calls.starts.length, 1, 'the production runtime still invoked only its compiler');
  });

test('real compile accepts a class without main', { timeout: 30000 }, async t => {
  const f = fixture(t, { 'Only.java': 'public final class Only { public int answer() { return 42; } }' });
  const handle = f.start(); successful(await handle.completion);
  assert.deepEqual(Array.from(f.artifacts(), file => file.path), ['classes/Only.class']);
  assert.equal(f.calls.starts.length, 1);
  stopOutcome(await handle.stopAndRelease('completed'));
});

test('real diagnostics survive failed compile without publishing or running a class', { timeout: 30000 }, async t => {
  const f = fixture(t, { 'Broken.java': 'public class Broken { void broken( { }' });
  const handle = f.start(); const outcome = await handle.completion;
  assert.notEqual(outcome.exitCode, 0); assert.equal(outcome.reason, 'program_exit');
  assert.match(outcome.text, /Broken\.java/); assert.match(outcome.text, /error/);
  assert.equal(f.calls.publications.length, 0); assert.equal(f.calls.starts.length, 1);
  stopOutcome(await handle.stopAndRelease('completed'));
});

for (const reason of ['cancel', 'timeout']) test(reason + ' during blocked JDK preparation cannot launch late',
  { timeout: 10000 }, async t => {
    const gate = deferred(); const f = fixture(t, undefined, { preparationGate: gate }); const handle = f.start();
    await waitUntil(() => f.calls.prepare === 1, 'preparation must be reached');
    if (reason === 'timeout') f.advance(120001);
    const stopping = handle.stopAndRelease(reason);
    await pending(stopping, 'preparation must quiesce before stop confirmation');
    assert.equal(f.calls.starts.length, 0); assert.deepEqual(f.workRoots(), []);
    gate.resolve(); stopOutcome(await stopping);
    assert.equal((await handle.completion).exitCode, reason === 'timeout' ? 124 : 130);
    assert.equal(f.calls.starts.length, 0, 'late preparation completion must remain fenced');
  });

for (const reason of ['cancel', 'timeout']) test(reason + ' waits for actual child exit and native drain before scratch removal',
  { timeout: 30000 }, async t => {
    const f = fixture(t, undefined, { stopAtStart: true, holdDrain: true });
    const handle = f.start();
    await waitUntil(() => f.calls.starts.length === 1, 'real compiler child must launch');
    const record = f.calls.starts[0];
    assert.equal(record.exit, null);
    const work = f.workRoots()[0]; assert.ok(fs.existsSync(work));
    if (reason === 'timeout') f.advance(120001);
    const stopping = handle.stopAndRelease(reason);
    await record.exited;
    assert.equal(record.exit, 137, 'the stopped real JVM must be killed by the native shim');
    await pending(stopping, 'OS child exit alone cannot fabricate the native drain receipt');
    assert.ok(fs.existsSync(work)); assert.equal(f.calls.removed.length, 0);
    assert.equal(f.calls.publications.length, 0); assert.equal(record.reported, false);
    record.drainHeld = false;
    stopOutcome(await stopping);
    assert.equal((await handle.completion).exitCode, reason === 'timeout' ? 124 : 130);
    assert.equal(fs.existsSync(work), false); assert.equal(f.calls.cancels.length, 1);
    assert.ok(f.events.indexOf('native.terminal') < f.events.indexOf('runtime.remove'));
  });

test('failed native cancellation retries while the real compiler remains owned', { timeout: 30000 }, async t => {
  const f = fixture(t, undefined, { stopAtStart: true, holdDrain: true });
  const handle = f.start();
  await waitUntil(() => f.calls.starts.length === 1, 'real child must launch');
  f.faults.cancel = 1;
  const stopping = handle.stopAndRelease('cancel');
  await waitUntil(() => f.calls.cancels.length >= 2, 'cancel failure must remain retryable');
  const record = f.calls.starts[0]; await record.exited;
  await pending(stopping, 'retrying cancellation must still await the native terminal receipt');
  assert.ok(fs.existsSync(f.workRoots()[0])); record.drainHeld = false;
  stopOutcome(await stopping); assert.equal((await handle.completion).exitCode, 130);
});

test('held publication retains runtime scratch and blocks stop until the copy actually settles',
  { timeout: 30000 }, async t => {
    const gate = deferred(); const f = fixture(t, undefined, { publicationGate: gate }); const handle = f.start();
    await waitUntil(() => f.calls.publications.length === 1, 'real artifacts must reach publication');
    const work = f.workRoots()[0]; const polls = f.calls.polls.length;
    await pending(handle.completion, 'completion must await the active grant copy');
    const stopping = handle.stopAndRelease('cancel');
    await pending(stopping, 'stop must not race the active publication');
    assert.ok(fs.existsSync(work)); assert.equal(f.calls.removed.length, 0);
    gate.resolve(); stopOutcome(await stopping);
    assert.equal(fs.existsSync(work), false); assert.equal(f.calls.polls.length, polls);
    assert.equal(f.calls.cancels.length, 0, 'the known terminal compiler must not be cancelled');
    assert.ok(f.events.indexOf('publish.end') < f.events.indexOf('runtime.remove'));
  });

test('publication rejection retains ownership and does not publish or remove again', { timeout: 30000 }, async t => {
  const gate = deferred(); const f = fixture(t, undefined, { publicationGate: gate }); const handle = f.start();
  await waitUntil(() => f.calls.publications.length === 1, 'publication must start after real compilation');
  gate.reject(new Error('grant_copy_rejected'));
  const outcome = await handle.completion; assert.equal(outcome.reason, 'receiver_error');
  const work = f.workRoots()[0];
  stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
  stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
  assert.ok(fs.existsSync(work)); assert.equal(f.calls.publications.length, 1); assert.equal(f.calls.removed.length, 0);
});

test('local remove failure retries after known exit without re-kill, re-poll or duplicate publication',
  { timeout: 30000 }, async t => {
    const f = fixture(t); const handle = f.start(); successful(await handle.completion);
    const work = f.workRoots()[0]; const polls = f.calls.polls.length; f.faults.remove = 1;
    stopOutcome(await handle.stopAndRelease('completed'), true, false);
    assert.ok(fs.existsSync(work)); assert.equal(f.calls.publications.length, 1);
    stopOutcome(await handle.stopAndRelease('completed'));
    stopOutcome(await handle.stopAndRelease('completed'));
    assert.equal(fs.existsSync(work), false); assert.equal(f.calls.removed.length, 1);
    assert.equal(f.calls.polls.length, polls); assert.equal(f.calls.cancels.length, 0);
  });

for (const fault of ['read', 'close']) test('a transient ' + fault + ' failure retains owner and releases only on retry',
  { timeout: 30000 }, async t => {
    const gate = deferred(); const f = fixture(t, undefined, { preparationGate: gate });
    const handle = f.start();
    await waitUntil(() => f.calls.prepare === 1, 'prepare must begin');
    f.faults[fault] = 1; gate.resolve();
    const outcome = await handle.completion;
    assert.equal(outcome.reason, 'receiver_error'); assert.notEqual(outcome.exitCode, 0);
    assert.equal(f.calls.starts.length, 0, 'source read/close failure must precede native launch');
    if (fault === 'close') assert.equal(f.openFiles.size, 1, 'failed close must retain its exact File object');
    stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
    assert.equal(f.openFiles.size, 0);
    stopOutcome(await handle.stopAndRelease('receiver_error'));
    assert.equal(f.calls.publications.length, 0);
  });

test('a transient native poll failure keeps the stop result unconfirmed until a later attempt',
  { timeout: 30000 }, async t => {
    const f = fixture(t, undefined, { stopAtStart: true, holdDrain: true });
    f.faults.poll = 2; const handle = f.start();
    const completion = handle.completion.then(value => ({ value }), error => ({ error }));
    await waitUntil(() => f.calls.starts.length === 1, 'real child must launch');
    const record = f.calls.starts[0]; await record.exited;
    assert.ok((await completion).error, 'both failed poll attempts must remain visible');
    const stopping = handle.stopAndRelease('receiver_error');
    await pending(stopping, 'held native drain must retain the root after monitor failure');
    assert.ok(fs.existsSync(f.workRoots()[0])); record.drainHeld = false;
    stopOutcome(await stopping, true, false);
    stopOutcome(await handle.stopAndRelease('receiver_error'));
    assert.equal(f.calls.removed.length, 1);
  });

test('real javac producing 65 classes fails the artifact count bound before publication',
  { timeout: 30000 }, async t => {
    const nested = Array.from({ length: 64 }, (_, index) => 'static class C' + index + ' {}').join(' ');
    const f = fixture(t, { 'Many.java': 'public class Many { ' + nested + ' }' });
    const handle = f.start(); const outcome = await handle.completion;
    assert.equal(f.calls.starts[0].exit, 0, 'the actual compiler must successfully emit the excessive output');
    assert.equal(fs.readdirSync(path.join(f.workRoots()[0], 'classes')).length, 65);
    assert.equal(outcome.reason, 'receiver_error'); assert.notEqual(outcome.exitCode, 0);
    assert.equal(f.calls.publications.length, 0);
    assert.equal(f.calls.opened.some(name => name.startsWith(path.join(f.workRoots()[0], 'classes') + path.sep)), false);
    stopOutcome(await handle.stopAndRelease('receiver_error'));
  });

test('postcompiler filesystem fault exceeding 32MiB is rejected before any class payload is opened',
  { timeout: 30000 }, async t => {
    let actualClass;
    const f = fixture(t, undefined, { afterExit: record => {
      assert.equal(record.exit, 0, 'first obtain an actual successful javac result');
      const classes = record.args[record.args.indexOf('-d') + 1];
      actualClass = path.join(classes, 'Main.class');
      assert.equal(fs.readFileSync(actualClass).readUInt32BE(0), 0xcafebabe);
      // Deliberate OS/filesystem fault injection after real compilation.
      fs.truncateSync(actualClass, 32 * 1024 * 1024 + 1);
    } });
    const handle = f.start(); const outcome = await handle.completion;
    assert.equal(f.calls.starts[0].exit, 0); assert.equal(fs.statSync(actualClass).size, 33554433);
    assert.equal(outcome.reason, 'receiver_error'); assert.notEqual(outcome.exitCode, 0);
    assert.equal(f.calls.publications.length, 0); assert.equal(f.calls.opened.includes(actualClass), false);
    stopOutcome(await handle.stopAndRelease('receiver_error'));
  });

test('actual long UTF8 compiler diagnostics are bounded in bytes and marked truncated',
  { timeout: 30000 }, async t => {
    const declarations = Array.from({ length: 60 }, (_, index) => '不存在类型' + index + ' 字段' + index + ';').join('\n');
    const f = fixture(t, { 'Broken.java': 'public class Broken {\n' + declarations + '\n}' });
    const handle = f.start(); const outcome = await handle.completion;
    assert.notEqual(outcome.exitCode, 0); assert.equal(outcome.reason, 'program_exit');
    assert.ok(fs.statSync(f.calls.starts[0].error).size > 4096, 'diagnostic bytes must really exceed the bound');
    assert.ok(Buffer.byteLength(outcome.text, 'utf8') <= 4096); assert.equal(outcome.outputTruncated, true);
    assert.doesNotThrow(() => new TextDecoder('utf-8', { fatal: true }).decode(utf8(outcome.text)));
    assert.equal(f.calls.publications.length, 0);
    stopOutcome(await handle.stopAndRelease('completed'));
  });

test('zero-byte real terminal streams are accepted without manufacturing diagnostics', { timeout: 30000 }, async t => {
  const f = fixture(t); const handle = f.start(); const outcome = await handle.completion;
  successful(outcome); assert.equal(outcome.text, '');
  assert.equal(fs.statSync(f.calls.starts[0].output).size, 0);
  assert.equal(fs.statSync(f.calls.starts[0].error).size, 0);
  stopOutcome(await handle.stopAndRelease('completed'));
});

test('a missing post-launch output file is an error and its runtime root stays owned',
  { timeout: 30000 }, async t => {
    const f = fixture(t, undefined, { afterExit: record => fs.unlinkSync(record.error) });
    const handle = f.start(); const outcome = await handle.completion;
    assert.equal(f.calls.starts[0].exit, 0); assert.equal(outcome.reason, 'receiver_error');
    assert.notEqual(outcome.exitCode, 0); assert.equal(f.calls.publications.length, 0);
    const work = f.workRoots()[0];
    stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
    assert.ok(fs.existsSync(work));
    assert.equal((await handle.completion).reason, 'receiver_error');
  });

for (const suffix of ['split-sequence', 'truncated-tail']) test('fatal UTF8 validation rejects ' + suffix + ' after real compiler exit',
  { timeout: 30000 }, async t => {
    // Corrupt only the OS output boundary after the real compiler has exited.
    // The truncated-tail case proves that a display bound cannot skip decoding.
    const bytes = suffix === 'split-sequence' ?
      Buffer.concat([Buffer.alloc(4095, 0x61), Buffer.from([0xe2, 0x82, 0xff])]) :
      Buffer.concat([Buffer.alloc(8192, 0x61), Buffer.from([0xc3])]);
    const f = fixture(t, undefined, { afterExit: record => fs.writeFileSync(record.output, bytes) });
    const handle = f.start(); const outcome = await handle.completion;
    assert.equal(f.calls.starts[0].exit, 0); assert.equal(outcome.reason, 'receiver_error');
    assert.notEqual(outcome.exitCode, 0); assert.equal(f.calls.publications.length, 0);
    stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
    assert.ok(fs.existsSync(f.workRoots()[0]));
  });

test('a transient output reader failure after native exit retains scratch before successful retry',
  { timeout: 30000 }, async t => {
    const f = fixture(t, undefined, { afterExit: record => {
      fs.writeFileSync(record.output, 'output-port retry bytes'); f.faults.read = 1;
    } });
    const handle = f.start(); const outcome = await handle.completion;
    assert.equal(f.calls.starts[0].exit, 0); assert.equal(outcome.reason, 'receiver_error');
    assert.equal(f.calls.publications.length, 0); const work = f.workRoots()[0];
    stopOutcome(await handle.stopAndRelease('receiver_error'), true, false);
    assert.ok(fs.existsSync(work)); const polls = f.calls.polls.length;
    stopOutcome(await handle.stopAndRelease('receiver_error'));
    assert.equal(fs.existsSync(work), false); assert.equal(f.calls.polls.length, polls);
    assert.equal((await handle.completion).reason, 'receiver_error');
  });

async function corePublicationFixture(t, options = {}) {
  const f = fixture(t, { 'pkg/Only.java': 'package pkg; public class Only { public int answer() { return 42; } }' });
  const gate = deferred(); const replies = []; const copied = []; const grants = []; const timers = [];
  const grantOperations = { revokeStarted: [], revoked: [], deleteStarted: [], deleted: [] };
  const recoveredGrants = [];
  if (options.recoveredArtifacts) {
    const root = path.join(f.root, 'recovered-grant-1'); fs.mkdirSync(root);
    for (const artifact of options.recoveredArtifacts) {
      const target = path.join(root, artifact.path); fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, artifact.bytes);
    }
    const container = Buffer.concat(options.recoveredArtifacts.map(file => Buffer.from(file.bytes)));
    const target = path.join(root, 'payload.bin'); fs.writeFileSync(target, container);
    const id = 'retained-java-grant-1'; const uri = 'file://' + target;
    const binding = { ...f.binding, caller: { ...f.binding.caller }, generation: f.binding.generation + 100,
      receiver: { ...f.binding.receiver, token: f.binding.receiver.token + 1 } };
    const createdAtMs = f.now();
    const record = { id, uri, binding, size: container.length, sha256: sha256(container),
      files: Array.from(options.recoveredArtifacts, artifact => ({ ...artifact.descriptor })),
      createdAtMs, expiresAtMs: createdAtMs + 900000, epoch: 'host-boot' };
    fs.writeFileSync(path.join(root, 'read-grant.active'), id);
    fs.writeFileSync(path.join(root, 'record.json'), JSON.stringify(record));
    const grant = { id, uri, root, record }; grants.push(grant); recoveredGrants.push(grant);
  }
  const findGrant = record => {
    const grant = grants.find(value => value.id === record.id && value.uri === record.uri); assert.ok(grant); return grant;
  };
  let stages = 0;
  let copiesStarted = 0;
  const clock = { now: f.now, epoch: () => 'host-boot', schedule: (milliseconds, callback) => {
    const scheduled = { milliseconds, callback, active: true, timer: null };
    scheduled.timer = setTimeout(() => {
      if (!scheduled.active) return;
      scheduled.active = false; callback();
    }, milliseconds);
    scheduled.timer.unref(); timers.push(scheduled);
    return () => { scheduled.active = false; clearTimeout(scheduled.timer); };
  } };
  const ports = {
    receiverBundle: BUNDLE, studioBridgeAction: BRIDGE, clock, sha256,
    readOwnIdentity: async () => f.binding.receiver,
    readCapabilities: capabilityInput, hasInputReadGrant: flags => flags === 1,
    createStage: async binding => {
      const stage = ++stages;
      fs.mkdirSync(f.project, { recursive: true });
      return {
        binding, projectRoot: f.project, fresh: true,
        readArchive: async () => f.files.map(file => ({ ...file, kind: f.core.ReceiverArchiveKind.regular })),
        materialize: async files => {
          for (const file of files) {
            const target = path.join(f.project, file.path); fs.mkdirSync(path.dirname(target), { recursive: true });
            fs.writeFileSync(target, file.bytes); assert.deepEqual(fs.readFileSync(target), Buffer.from(file.bytes));
          }
        },
        prepareInput: async input => {
          assert.equal(input.policy, 'none'); assert.equal(input.eof, true); assert.equal(input.bytes.length, 0);
        },
        release: async () => {
          assert.equal(f.calls.removed.length, stage, 'Core must confirm each runtime cleanup before deleting its stage');
          assert.equal(f.openFiles.size, 0); f.events.push('stage.release');
          fs.rmSync(f.project, { recursive: true }); return true;
        },
      };
    },
    startRuntime: (request, execution) => f.start(request, execution),
    replyToStudio: async reply => { f.events.push('reply'); replies.push(reply); },
    grants: {
      recover: async () => {
        if (options.rejectBeforeCreate) { f.events.push('grant.recover.failed'); throw new Error('stale_session'); }
        f.events.push('grant.recover'); return recoveredGrants.map(grant => grant.record);
      },
      create: async (_binding, files) => {
        const sequence = ++copiesStarted;
        f.events.push('grant.copy.begin'); await (options.copyGates?.[sequence - 1] || gate).promise;
        assert.ok(fs.existsSync(f.project)); assert.ok(fs.existsSync(f.workRoots()[0]));
        const grantRoot = path.join(f.root, 'retained-grant-' + sequence);
        const id = 'retained-java-grant-' + sequence;
        const target = path.join(grantRoot, 'payload.bin'); const uri = 'file://' + target;
        grants.push({ id, uri, root: grantRoot }); fs.mkdirSync(grantRoot);
        for (const artifact of files) {
          const target = path.join(grantRoot, artifact.path); fs.mkdirSync(path.dirname(target), { recursive: true });
          const bytes = Buffer.from(artifact.bytes); fs.writeFileSync(target, bytes);
          assert.equal(sha256(fs.readFileSync(target)), artifact.descriptor.sha256); copied.push(target);
        }
        // Test-only grant container; its hash and URI point to real retained bytes.
        const container = Buffer.concat(files.map(file => Buffer.from(file.bytes)));
        fs.writeFileSync(target, container);
        fs.writeFileSync(path.join(grantRoot, 'read-grant.active'), id);
        f.events.push('grant.copy.end');
        return { id, uri, size: container.length, sha256: sha256(container) };
      },
      persist: async record => {
        const grant = findGrant(record);
        grant.record = record;
        fs.writeFileSync(path.join(grant.root, 'record.json'), JSON.stringify(record)); f.events.push('grant.persist');
      },
      revoke: async record => {
        const grant = findGrant(record);
        f.events.push('grant.revoke.begin'); grantOperations.revokeStarted.push(record);
        const revokeGate = options.revokeGates?.get(record.id) || options.revokeGate;
        if (revokeGate) await revokeGate.promise;
        if (options.expireFailure === 'revoke') {
          f.events.push('grant.revoke.failed');
          // Accepted Core propagates this port error without rollback evidence.
          throw new Error('stale_session');
        }
        fs.unlinkSync(path.join(grant.root, 'read-grant.active')); f.events.push('grant.revoke');
        grantOperations.revoked.push(record);
      },
      deleteOwnedData: async record => {
        const grant = findGrant(record);
        f.events.push('grant.delete.begin'); grantOperations.deleteStarted.push(record);
        if (options.deleteGate) await options.deleteGate.promise;
        if (options.expireFailure === 'delete') {
          f.events.push('grant.delete.failed');
          throw new Error('stale_session');
        }
        fs.rmSync(grant.root, { recursive: true }); f.events.push('grant.delete'); grantOperations.deleted.push(record);
      },
    },
  };
  // Execute the production bridge around the actual Core host and real grant I/O.
  const bridge = f.publication.createJavaToolchainPublicationBridge(ports.grants);
  ports.grants = bridge.grants;
  const bridgedStart = bridge.wrapStartRuntime(ports.startRuntime);
  ports.startRuntime = options.foreignCleanup ? (request, execution) => bridgedStart(request, {
    ...execution,
    publishArtifacts: async files => {
      // Fault injection after real accepted Core creates and persists its own record.
      // All data belongs to this case; the same ID never identifies a foreign lease.
      const record = await host.publishArtifactGrant(execution.binding, files);
      const foreign = { ...record, binding: { ...record.binding, caller: { ...record.binding.caller },
        receiver: { ...record.binding.receiver } }, files: Array.from(record.files, file => ({ ...file })) };
      if (options.foreignCleanup === 'receiver-token') foreign.binding.receiver.token++;
      else if (options.foreignCleanup === 'generation') foreign.binding.generation++;
      else if (options.foreignCleanup === 'artifact-digest') foreign.files[0].sha256 = '0'.repeat(64);
      else assert.fail('unknown foreign cleanup injection');
      await bridge.grants.revoke(foreign); await bridge.grants.deleteOwnedData(foreign);
      f.events.push('foreign.rollback'); throw new Error('stale_session');
    },
  }) : bridgedStart;
  if (options.recoveredCleanup) ports.startRuntime = (request, execution) => bridgedStart(request, {
    ...execution,
    publishArtifacts: async files => {
      // Fault-injected adapter: create actual current output, then mistakenly
      // clean an older recovered grant instead of this attempt's owned output.
      const createdAtMs = f.now();
      const created = await bridge.grants.create(execution.binding, files, createdAtMs, createdAtMs + 900000);
      const foreign = recoveredGrants[0].record; assert.equal(created.id, foreign.id);
      assert.notEqual(created.uri, foreign.uri);
      await bridge.grants.revoke(foreign); await bridge.grants.deleteOwnedData(foreign);
      f.events.push('recovered.rollback'); throw new Error('stale_session');
    },
  });
  const host = f.core.createInteropReceiverHost(ports);
  t.after(async () => {
    gate.resolve(); options.revokeGate?.resolve(); options.deleteGate?.resolve();
    for (const held of options.copyGates || []) held?.resolve();
    for (const held of options.revokeGates?.values() || []) held.resolve();
    await host.dispose();
    for (const timer of timers) clearTimeout(timer.timer);
  });
  assert.equal(await host.onColdStart(makeWant(f.core, f.files, { purpose: 'capabilities' })), 'replied');
  replies.length = 0; f.events.length = 0;
  await host.onReady();
  if (options.recoveredCleanup) await host.sweepGrants();
  return { ...f, host, gate, replies, copied, grants, recoveredGrants, grantOperations, copiesStarted: () => copiesStarted,
    begin: generation => host.onWarmWant(makeWant(f.core, f.files, { generation })),
    fireDeadline: () => {
      // Core subtracts a fresh clock read from the admitted request deadline.
      // The held create has not armed its separate 900000ms grant TTL yet.
      const deadlines = timers.filter(timer => timer.active && timer.milliseconds >= 0 && timer.milliseconds <= 120000);
      assert.equal(deadlines.length, 1); const deadline = deadlines[0];
      f.advance(120001); deadline.active = false; clearTimeout(deadline.timer);
      f.events.push('watchdog.fire'); deadline.callback();
    },
    fireGrantExpiry: grant => {
      const expiries = timers.filter(timer => timer.active && timer.milliseconds > 120000);
      assert.equal(expiries.length, 1); const expiry = expiries[0];
      assert.ok(grant.record); f.advance(Math.max(0, grant.record.expiresAtMs - f.now() + 1));
      expiry.active = false; clearTimeout(expiry.timer); f.events.push('grant.ttl.fire'); expiry.callback();
    } };
}

test('actual Core host waits for real grant copy, runtime cleanup, and stage release before its terminal reply',
  { timeout: 30000 }, async t => {
    const f = await corePublicationFixture(t);
    const { gate, replies, copied } = f;
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'real classes must reach the Core grant port');
    assert.equal(replies.length, 0); assert.ok(fs.existsSync(f.project)); assert.ok(fs.existsSync(f.workRoots()[0]));
    assert.equal(f.calls.removed.length, 0);
    gate.resolve(); await waitUntil(() => replies.length === 1, 'terminal reply must follow all cleanup fences');
    const result = JSON.parse(replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'completed'); assert.equal(result.exitCode, 0); assert.equal(result.confirmedStop, true);
    assert.ok(replies[0].parameters.has('artifactGrantJson')); assert.equal(copied.length, 1);
    assert.ok(fs.existsSync(copied[0]), 'published bytes must outlive both input and runtime roots');
    assert.equal(fs.existsSync(f.project), false); assert.deepEqual(f.workRoots(), []);
    assert.ok(f.events.indexOf('grant.copy.end') < f.events.indexOf('runtime.remove'));
    assert.ok(f.events.indexOf('runtime.remove') < f.events.indexOf('stage.release'));
    assert.ok(f.events.indexOf('stage.release') < f.events.indexOf('reply'));
  });

for (const reason of ['cancel', 'timeout']) test('actual Core ' + reason + ' during held grant copy expires it before confirmed cleanup and frees the slot',
  { timeout: 30000 }, async t => {
    const f = await corePublicationFixture(t);
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'real compiler output must reach the held Core copy');
    const work = f.workRoots()[0]; assert.ok(fs.existsSync(work));
    assert.equal(f.calls.starts[0].reported, true); assert.equal(f.calls.starts[0].exit, 0);
    if (reason === 'cancel') {
      assert.equal(await f.host.requestCancel(makeWant(f.core, f.files, { purpose: 'cancel' })), 'cancel_requested');
    } else f.fireDeadline();
    await pending(f.handle().completion, 'Core publication remains owned until copy and rollback settle');
    assert.equal(f.replies.length, 0); assert.equal(f.calls.removed.length, 0);
    assert.equal(f.events.includes('stage.release'), false); assert.ok(fs.existsSync(f.project));
    f.gate.resolve();
    await waitUntil(() => f.replies.length === 1, 'confirmed cancellation must finish after actual grant expiration');
    assert.equal(f.grants.length, 1); assert.equal(fs.existsSync(f.grants[0].root), false);
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, reason === 'cancel' ? 'cancelled' : 'timed_out');
    assert.equal(result.exitCode, reason === 'cancel' ? 130 : 124); assert.equal(result.confirmedStop, true);
    assert.equal(f.replies[0].parameters.has('artifactGrantJson'), false);
    assert.equal(fs.existsSync(work), false); assert.equal(fs.existsSync(f.project), false);
    assert.equal(f.calls.cancels.length, 0, 'the confirmed terminal compiler must not be cancelled again');
    for (const [before, after] of [['grant.copy.end', 'grant.persist'], ['grant.persist', 'grant.revoke'],
      ['grant.revoke', 'grant.delete'], ['grant.delete', 'runtime.remove'],
      ['runtime.remove', 'stage.release'], ['stage.release', 'reply']]) {
      assert.ok(f.events.indexOf(before) >= 0 && f.events.indexOf(before) < f.events.indexOf(after), before + ' before ' + after);
    }
    await delay(0);
    assert.equal(await f.begin(2), 'started', 'confirmed grant rollback must not leave the Core slot permanently busy');
    await waitUntil(() => f.replies.length === 2, 'a second real compile must complete in the released slot');
    const next = JSON.parse(f.replies[1].parameters.get('resultJson'));
    assert.equal(next.status, 'completed'); assert.equal(next.confirmedStop, true);
    assert.equal(f.calls.starts.length, 2); assert.equal(f.calls.removed.length, 2);
    assert.ok(f.replies[1].parameters.has('artifactGrantJson')); assert.equal(fs.existsSync(f.copied[1]), true);
  });

for (const operation of ['revoke', 'delete']) test('failed Core grant ' + operation + ' during cancel retains ownership despite stale_session error text',
  { timeout: 30000 }, async t => {
    const f = await corePublicationFixture(t, { expireFailure: operation });
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'the real compiler must reach Core publication');
    const work = f.workRoots()[0];
    assert.equal(await f.host.requestCancel(makeWant(f.core, f.files, { purpose: 'cancel' })), 'cancel_requested');
    f.gate.resolve(); await waitUntil(() => f.replies.length === 1, 'failed rollback must report an unconfirmed stop');
    assert.ok(f.events.includes('grant.' + operation + '.failed'));
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'transport_failed'); assert.equal(result.reason, 'stop_unconfirmed');
    assert.equal(result.confirmedStop, false); assert.equal(f.replies[0].parameters.has('artifactGrantJson'), false);
    assert.ok(fs.existsSync(work)); assert.ok(fs.existsSync(f.project)); assert.ok(fs.existsSync(f.grants[0].root));
    assert.equal(fs.existsSync(path.join(f.grants[0].root, 'read-grant.active')), operation === 'revoke');
    assert.equal(f.calls.removed.length, 0); assert.equal(f.events.includes('stage.release'), false);
    assert.equal(await f.begin(2), 'busy', 'unconfirmed grant cleanup must retain the active slot');
    assert.equal(f.calls.starts.length, 1);
  });

for (const operation of ['revoke', 'delete']) test('held actual grant ' + operation + ' blocks stop and scratch release until its I/O settles',
  { timeout: 30000 }, async t => {
    const rollbackGate = deferred();
    const f = await corePublicationFixture(t, { [operation + 'Gate']: rollbackGate });
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'the actual compiler must enter Core grant creation');
    const work = f.workRoots()[0];
    assert.equal(await f.host.requestCancel(makeWant(f.core, f.files, { purpose: 'cancel' })), 'cancel_requested');
    f.gate.resolve();
    await waitUntil(() => f.events.includes('grant.' + operation + '.begin'), 'the real rollback port must be entered');
    const stopping = f.handle().stopAndRelease('cancel');
    await pending(f.handle().completion, 'pending rollback I/O cannot become a publication receipt');
    await pending(stopping, 'stop must await the real rollback I/O');
    assert.equal(f.replies.length, 0); assert.equal(f.calls.removed.length, 0);
    assert.ok(fs.existsSync(work)); assert.ok(fs.existsSync(f.project)); assert.ok(fs.existsSync(f.grants[0].root));
    assert.equal(fs.existsSync(path.join(f.grants[0].root, 'read-grant.active')), operation === 'revoke');
    rollbackGate.resolve(); stopOutcome(await stopping);
    await waitUntil(() => f.replies.length === 1, 'settled rollback permits Core to confirm cleanup');
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'cancelled'); assert.equal(result.confirmedStop, true);
    assert.equal(fs.existsSync(f.grants[0].root), false); assert.equal(fs.existsSync(work), false);
    assert.ok(f.events.indexOf('grant.delete') < f.events.indexOf('runtime.remove'));
    assert.ok(f.events.indexOf('runtime.remove') < f.events.indexOf('stage.release'));
    assert.ok(f.events.indexOf('stage.release') < f.events.indexOf('reply'));
  });

test('Core publication rejected before create keeps the real runtime root and active slot owned',
  { timeout: 30000 }, async t => {
    const f = await corePublicationFixture(t, { rejectBeforeCreate: true });
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.replies.length === 1, 'unknown pre-create failure must produce an unconfirmed stop');
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'transport_failed'); assert.equal(result.reason, 'stop_unconfirmed');
    assert.equal(result.confirmedStop, false); assert.ok(f.events.includes('grant.recover.failed'));
    assert.equal(f.copiesStarted(), 0); assert.equal(f.grants.length, 0);
    assert.equal(f.calls.starts[0].exit, 0); assert.equal(f.calls.starts[0].reported, true);
    assert.ok(fs.existsSync(f.workRoots()[0])); assert.ok(fs.existsSync(f.project));
    assert.equal(f.calls.removed.length, 0); assert.equal(f.events.includes('stage.release'), false);
    assert.equal(await f.begin(2), 'busy'); assert.equal(f.calls.starts.length, 1);
  });

for (const mismatch of ['receiver-token', 'generation', 'artifact-digest']) test('same-ID ' + mismatch + ' cleanup cannot attest the actual publication attempt',
  { timeout: 30000 }, async t => {
    const f = await corePublicationFixture(t, { foreignCleanup: mismatch });
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'real class files must enter actual Core publication');
    const work = f.workRoots()[0]; f.gate.resolve();
    await waitUntil(() => f.replies.length === 1, 'foreign cleanup cannot confirm the owned runtime release');
    assert.ok(f.events.includes('grant.persist')); assert.ok(f.events.includes('foreign.rollback'));
    assert.equal(f.grants.length, 1); assert.equal(fs.existsSync(f.grants[0].root), false);
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'transport_failed'); assert.equal(result.reason, 'stop_unconfirmed');
    assert.equal(result.confirmedStop, false); assert.equal(f.replies[0].parameters.has('artifactGrantJson'), false);
    assert.ok(fs.existsSync(work)); assert.ok(fs.existsSync(f.project)); assert.equal(f.calls.removed.length, 0);
    assert.equal(f.events.includes('stage.release'), false); assert.equal(await f.begin(2), 'busy');
    assert.equal(f.calls.starts.length, 1);
  });

test('an old retained grant TTL cleanup cannot veto a different session confirmed rollback and cleanup',
  { timeout: 45000 }, async t => {
    const secondCopy = deferred(); const oldRevoke = deferred();
    const f = await corePublicationFixture(t, { copyGates: [undefined, secondCopy],
      revokeGates: new Map([['retained-java-grant-1', oldRevoke]]) });
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'the first real compiler must publish its grant');
    f.gate.resolve(); await waitUntil(() => f.replies.length === 1, 'the first session must fully release its runtime and stage');
    const first = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(first.status, 'completed'); assert.equal(first.confirmedStop, true);
    const oldGrant = f.grants[0]; assert.ok(oldGrant.record); assert.ok(fs.existsSync(oldGrant.root));
    assert.equal(f.calls.removed.length, 1); assert.deepEqual(f.workRoots(), []);
    await delay(0);
    const untilOldExpiry = oldGrant.record.expiresAtMs - f.now() - 60000;
    assert.ok(untilOldExpiry > 0); f.advance(untilOldExpiry);
    assert.equal(await f.begin(2), 'started');
    await waitUntil(() => f.copiesStarted() === 2, 'a second real compile must reach its independently held copy');
    const secondWork = f.workRoots()[0]; assert.ok(fs.existsSync(secondWork));
    f.fireGrantExpiry(oldGrant);
    await waitUntil(() => f.grantOperations.revokeStarted.includes(oldGrant.record), 'actual Core TTL must enter the old grant revoke port');
    assert.equal(f.grantOperations.revoked.includes(oldGrant.record), false);
    assert.equal(await f.host.requestCancel(makeWant(f.core, f.files, { purpose: 'cancel', generation: 2 })), 'cancel_requested');
    secondCopy.resolve();
    await waitUntil(() => f.replies.length === 2, 'the new session must finish without awaiting unrelated retained-output expiry');
    const cancelled = JSON.parse(f.replies[1].parameters.get('resultJson'));
    assert.equal(cancelled.status, 'cancelled'); assert.equal(cancelled.exitCode, 130); assert.equal(cancelled.confirmedStop, true);
    assert.equal(f.replies[1].parameters.has('artifactGrantJson'), false);
    assert.equal(f.calls.removed.length, 2); assert.equal(fs.existsSync(secondWork), false);
    assert.equal(fs.existsSync(f.project), false); assert.deepEqual(f.workRoots(), []);
    const current = f.grants[1]; assert.ok(current.record);
    assert.ok(f.grantOperations.revoked.includes(current.record)); assert.ok(f.grantOperations.deleted.includes(current.record));
    assert.equal(fs.existsSync(current.root), false);
    assert.equal(f.grantOperations.revoked.includes(oldGrant.record), false);
    assert.equal(f.grantOperations.deleted.includes(oldGrant.record), false);
    assert.ok(fs.existsSync(path.join(oldGrant.root, 'read-grant.active')));
    oldRevoke.resolve();
    await waitUntil(() => f.grantOperations.deleted.includes(oldGrant.record), 'old TTL cleanup must finish independently after its own I/O resumes');
    assert.equal(fs.existsSync(oldGrant.root), false);
    assert.equal(f.replies.length, 2); assert.equal(f.calls.removed.length, 2);
  });

test('a nonempty recovered foreign grant with the same ID cannot attest a new attempt rollback',
  { timeout: 45000 }, async t => {
    const seed = fixture(t, { 'pkg/Only.java': 'package pkg; public class Only { public int answer() { return 42; } }' });
    const completed = seed.start(); successful(await completed.completion);
    const actualClasses = seed.artifacts(); assert.equal(actualClasses.length, 1);
    stopOutcome(await completed.stopAndRelease('completed'));
    const f = await corePublicationFixture(t, { recoveredArtifacts: actualClasses, recoveredCleanup: true });
    assert.ok(f.events.includes('grant.recover')); assert.equal(f.recoveredGrants.length, 1);
    const recovered = f.recoveredGrants[0]; assert.ok(fs.existsSync(recovered.root));
    assert.notEqual(recovered.record.binding.receiver.token, f.binding.receiver.token);
    assert.equal(await f.begin(1), 'started');
    await waitUntil(() => f.copiesStarted() === 1, 'the new real compiler must produce its own grant data');
    const work = f.workRoots()[0]; f.gate.resolve();
    await waitUntil(() => f.replies.length === 1, 'foreign recovered cleanup must leave an unconfirmed stop');
    assert.ok(f.events.includes('recovered.rollback')); assert.equal(f.grants.length, 2);
    const current = f.grants.find(grant => grant !== recovered); assert.ok(current);
    assert.equal(current.id, recovered.id); assert.notEqual(current.uri, recovered.uri);
    assert.ok(f.grantOperations.revoked.includes(recovered.record));
    assert.ok(f.grantOperations.deleted.includes(recovered.record)); assert.equal(fs.existsSync(recovered.root), false);
    assert.ok(fs.existsSync(path.join(current.root, 'read-grant.active')));
    const result = JSON.parse(f.replies[0].parameters.get('resultJson'));
    assert.equal(result.status, 'transport_failed'); assert.equal(result.reason, 'stop_unconfirmed');
    assert.equal(result.confirmedStop, false); assert.equal(f.replies[0].parameters.has('artifactGrantJson'), false);
    assert.ok(fs.existsSync(work)); assert.ok(fs.existsSync(f.project)); assert.equal(f.calls.removed.length, 0);
    assert.equal(f.events.includes('stage.release'), false); assert.equal(await f.begin(2), 'busy');
    assert.equal(f.calls.starts.length, 1);
  });
