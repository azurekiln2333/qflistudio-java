const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const os = require('node:os');
const assert = require('node:assert/strict');
function loadTypeScript() {
  const candidates = [process.env.QFLI_TYPESCRIPT, process.env.QFLI_TYPESCRIPT_PATH, 'typescript'];
  for (const root of [process.env.DEVECO_HOME, 'D:/ProgramFiles/Huawei/DevEco Studio', 'C:/Program Files/Huawei/DevEco Studio']) {
    if (root) candidates.push(path.join(root, 'tools/ohpm/node_modules/typescript/lib/typescript.js'));
  }
  for (const candidate of candidates) {
    if (!candidate) continue;
    try { return require(candidate); } catch (_) {}
  }
  throw new Error('Set QFLI_TYPESCRIPT to the pinned TypeScript module on the GitHub runner.');
}
const ts = loadTypeScript();
const interopDirectory = path.resolve(__dirname, '../ohos/entry/src/main/ets/interop');
const source = fs.readFileSync(path.join(interopDirectory, 'InteropBackgroundRunner.ets'), 'utf8');
const js = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS } }).outputText;
const text = '开始🙂结束\n'.repeat(900);

/**
 * File seam for checks that never copy or build a payload.
 * A cleanup of a path that was never created must stay silent, so a logged
 * cleanup failure always means a real one.
 */
const cleanupSeam = {
  accessSync: p => fs.existsSync(p),
  statSync: p => fs.statSync(p),
  unlinkSync: p => { if (fs.existsSync(p)) fs.unlinkSync(p); },
  rmdirSync: p => { if (fs.existsSync(p)) fs.rmSync(p, { recursive: true, force: true }); },
  mkdirSync: p => fs.mkdirSync(p, { recursive: true })
};

async function scenario(name, options = {}) {
  const cacheDir = fs.mkdtempSync(path.join(os.tmpdir(), 'qfli-background-test-'));
  const events = [], children = new Map(), killed = [], released = [], removed = [];
  let subscriber = null, unsubscribed = false, hidden = false, started = 0, polls = 0, allowanceCalls=0;
  const request = {sessionId:'backgroundtest01', sessionToken:'backgroundtoken0123456789', language:'java', entry:'Main.java', action: options.action || 'run', stdin:'', timeoutMs: options.timeout || 5000, callerBundle:'com.azurekiln.qflistudio', bridgeAction:'event', payloadUri:'file://test'};
  const cancel = (token = request.sessionToken) => subscriber.callback({event:'com.azurekiln.qfli.interop.background.CANCEL', data:JSON.stringify({sessionId:request.sessionId,sessionToken:token})});
  const commonEventManager = {
    createSubscriberSync(info) { assert.equal(info.publisherBundleName, request.callerBundle); subscriber = {info}; return subscriber; },
    async subscribeToEvent(sub, callback) { sub.callback = callback; },
    unsubscribe(sub) { assert.equal(sub, subscriber); unsubscribed = true; },
    publish(event, payload, callback) {
      assert.equal(event, 'com.azurekiln.qfli.interop.background.EVENT');
      assert.equal(payload.bundleName, request.callerBundle);
      const eventData = JSON.parse(payload.data);
      assert.equal(eventData.protocol,'qfli-interop/1');
      assert.equal(eventData.sessionId,request.sessionId);
      assert.equal(eventData.sessionToken,request.sessionToken);
      assert.ok(eventData.text.length <= 4096);
      assert.ok(Buffer.byteLength(eventData.text, 'utf8') <= 4096);
      if(eventData.event==='done'||eventData.event==='error') {
        assert.equal(children.size,options.unreapable?1:0,'terminal ownership must match confirmed native exit');
        if(options.unreapable) {
          assert.equal(eventData.event,'error');
          assert.equal(eventData.code,'internal');
        }
      }
      events.push(eventData);
      if (options.cancelPreparing && eventData.event === 'accepted') setTimeout(cancel, 10);
      setTimeout(() => callback(undefined), 1);
    }
  };
  const native = {
    startJava(home, libs, root, input, output, error, args) {
      assert.ok(hidden, 'the UI must be hidden before compiling');
      const pid = ++started;
      const isCompile = args.includes('jdk.compiler/com.sun.tools.javac.Main');
      fs.writeFileSync(output, isCompile ? '' : text);
      fs.writeFileSync(error, isCompile && options.compileFailure ? 'compiler error\n' : '');
      children.set(pid, {exit:isCompile && options.compileFailure ? 42 : 0, hang: options.hangCompile && isCompile, killed:false});
      if (options.cancelCompile && isCompile) {
        setTimeout(() => cancel('wrongtoken'), 5);
        setTimeout(cancel, 65);
      }
      return pid;
    },
    pollJava(pid) {
      polls++;
      const child = children.get(pid);
      assert.ok(child, 'only live owned PID may be polled');
      if (child.hang && !child.killed) return null;
      children.delete(pid);
      return child.killed ? 137 : child.exit;
    },
    cancelJava(pid) {
      assert.ok(children.has(pid));
      killed.push(pid);
      // An unkillable child models a native cancel the receiver cannot confirm.
      if (!options.unreapable) children.get(pid).killed = true;
    }
  };
  const fileIo = {
    OpenMode: {CREATE:1, WRITE_ONLY:2, TRUNC:4, READ_ONLY:0},
    accessSync:p=>fs.existsSync(p), statSync:fs.statSync,
    mkdirSync:(p)=>fs.mkdirSync(p,{recursive:true}),
    rmdirSync:p=>{
      removed.push(p);
      assert.equal(children.size,0,'owned scratch must survive until the native child is reaped');
      if(fs.existsSync(p))fs.rmSync(p,{recursive:true});
    },
    unlinkSync:fs.unlinkSync,
    openSync:(p,mode)=>({fd:fs.openSync(p,mode ? 'w' : 'r')}), closeSync:f=>fs.closeSync(f.fd),
    writeSync:(fd,data)=>fs.writeSync(fd,data), readTextSync:p=>fs.readFileSync(p,'utf8'),
    readSync:(fd,buffer,opts)=>fs.readSync(fd,new Uint8Array(buffer),0,opts.length,opts.offset)
  };
  const receiver = {
    PROTOCOL:'qfli-interop/1',
    Refusal:class extends Error {},
    async prepareProject(ctx, req) {
      if (options.cancelPreparing) await new Promise(r=>setTimeout(r,80));
      const root = `${ctx.cacheDir}/qfli_interop/in/${req.sessionId}`;
      fs.mkdirSync(root,{recursive:true});
      const entry = `${root}/Main.java`;
      fs.writeFileSync(entry,'class Main {}');
      return {root,entry,sources:[entry]};
    },
    mainClassOf:()=> 'Main'
  };
  const imports = {
    '@kit.BasicServicesKit':{commonEventManager},
    '@kit.BackgroundTasksKit':{backgroundTaskManager:{
      requestSuspendDelay(){
        allowanceCalls++;
        if(allowanceCalls<=(options.allowanceFailures||0)) {
          const error=new Error(options.quotaFailure ? 'Transient task verification failed. Daily quota exhausted.' :
            'Transient task verification failed. Request is not allow after the preset time of entering background.');
          error.code=9900002;
          throw error;
        }
        return {requestId:71,actualDelayTime:options.allowance || 10000};
      },
      cancelSuspendDelay:id=>released.push(id)
    }},
    '@kit.CoreFileKit':{fileIo},
    '@kit.ArkTS':{util:{TextDecoder:{create:()=>{const decoder = new TextDecoder();return {decodeToString:(bytes,opts)=>decoder.decode(bytes,opts)}}}}},
    'libqfli_jdk_layout.so':native,
    '../entryability/JavaBridge':{prepareJdk:async()=>({home:'/jdk',libraryDirectory:'/libs'})},
    './InteropReceiver':receiver
  };
  const exports = {};
  vm.runInNewContext(js,{require:id=>{assert.ok(imports[id],id);return imports[id]},exports,console,setTimeout,clearTimeout,TextDecoder,ArrayBuffer,Uint8Array,Promise,Error,Date,Math,JSON});
  const runner = new exports.InteropBackgroundRunner({cacheDir},request);
  if(options.cancelAllowance) setTimeout(cancel,20);
  const begin=Date.now();
  await runner.run(async()=>{hidden=true});
  await new Promise(r=>setTimeout(r,options.cancelPreparing ? 120 : 5));
  const terminals=events.filter(e=>e.event==='done'||e.event==='error');
  assert.equal(terminals.length,1,'exactly one terminal event');
  assert.deepEqual(events.map(e=>e.seq),events.map((_,i)=>i+1));
  assert.equal(children.size,options.unreapable?1:0,
    options.unreapable?'the unconfirmed child is still tracked, never reported as reaped':'all native children reaped');
  assert.deepEqual(released,options.quotaFailure||options.cancelAllowance||options.allowanceFailures>4 ? [] : [71],'acquired transient allowance released once');
  assert.equal(unsubscribed,true);
  const payloadRoot = `${cacheDir}/qfli_interop/in/${request.sessionId}`;
  const workRoot = `${cacheDir}/qfli_interop/background_work/${request.sessionId}`;
  assert.equal(fs.existsSync(payloadRoot),Boolean(options.unreapable),'payload ownership follows confirmed native exit');
  if(options.unreapable){
    // An internal result is not permission to delete a live child's files.
    assert.equal(fs.existsSync(workRoot),true,'unconfirmed child retains its work directory');
    assert.deepEqual(removed,[],'no scratch path is removed before reaping');
    assert.equal(terminals[0].event,'error');
    assert.equal(terminals[0].code,'internal');
    assert.equal(terminals[0].exitCode,127);
    assert.ok(killed.length>0,'an unconfirmed child is still signalled');
  }
  else if(options.action==='analyze'){
    // A probe answers from the receiver itself: no compiler, no program.
    assert.equal(terminals[0].event,'done');
    assert.equal(terminals[0].exitCode,0);
    assert.equal(started,0);
  }
  else if(options.quotaFailure||options.allowanceFailures>4){assert.equal(started,0);assert.equal(terminals[0].exitCode,127);assert.equal(allowanceCalls,options.quotaFailure?1:5);}
  else if(options.cancelAllowance){assert.equal(started,0);assert.equal(terminals[0].code,'cancelled');assert.equal(allowanceCalls,1);assert.equal(hidden,false);}
  else if(options.compileFailure){assert.equal(started,1);assert.equal(terminals[0].exitCode,42);assert.equal(terminals[0].code,'compile_failed');}
  else if(options.cancelCompile||options.cancelPreparing){assert.equal(terminals[0].code,'cancelled');assert.equal(terminals[0].exitCode,130);assert.equal(started,options.cancelCompile?1:0);}
  else if(options.deadlineBeforeStart){
    // Retrying a stale foreground state consumed the caller's whole deadline.
    assert.equal(terminals[0].code,'timeout');
    assert.equal(terminals[0].exitCode,124);
    assert.equal(started,0,'a run with too little time left never launches');
    assert.ok(terminals[0].text.includes('剩余运行时间不足'),'the caller deadline is named as the cause');
  }
  else if(options.hangCompile||options.allowance===2000){
    assert.equal(terminals[0].code,'timeout');
    assert.equal(terminals[0].exitCode,124);
    assert.ok(Date.now()-begin<2500);
    if(options.allowance===2000) assert.ok(terminals[0].text.includes('额度不足'),'a short granted allowance is named as the cause');
  }
  else{assert.equal(terminals[0].event,'done');assert.equal(terminals[0].exitCode,0);assert.equal(started,2);assert.equal(events.filter(e=>e.event==='stdout').map(e=>e.text).join(''),text);}
  if(options.hangCompile) assert.ok(killed.length>0,'hanging compiler killed');
  if(options.allowance===4500) assert.ok(events.some(e=>e.text.includes('额度限制')));
  if(options.allowanceFailures===2&&!options.cancelAllowance&&!options.quotaFailure) assert.equal(allowanceCalls,3);
  fs.rmSync(cacheDir,{recursive:true});
  console.log(`PASS ${name}: ${events.length} events, ${started} native processes, ${polls} polls`);
}

async function abilityLifecycle() {
  const abilitySource = fs.readFileSync(path.join(interopDirectory, 'InteropBackgroundAbility.ets'), 'utf8');
  const compiled = ts.transpileModule(abilitySource, {compilerOptions:{target:ts.ScriptTarget.ES2021,module:ts.ModuleKind.CommonJS}}).outputText;
  let minimized=0, runners=0, destroyed=0, terminated=0, resolveRun, appForeground=false, moved=0, moveWorks=true;
  const replies=[];
  class FakeAbility {onForeground() {}}
  class FakeRunner {
    constructor(context,request,gate){runners++;if(gate!==undefined)assert.equal(typeof gate.fired,'function','the ability must hand its early cancel gate to the runner');}
    async run(hide){assert.ok(appForeground,'transient allocation requires the foreground lifecycle');await hide();await new Promise(resolve=>{resolveRun=resolve;});}
    canMinimize(){return true;}
    dispose(){destroyed++;}
  }
  class FakeWriter {async send(...event){replies.push(event);}}
  const FakeGate = class {
    constructor(){this.armed=null;this.closed=0;this.cancelled=false;}
    arm(sessionId,sessionToken){this.armed={sessionId,sessionToken};}
    fired(){return this.cancelled;}
    close(){this.closed++;}
    dispose(){this.closed++;}
  };
  const imports={
    '@kit.AbilityKit':{UIAbility:FakeAbility},
    './InteropReceiver':{parseRequest:source=>source,Refusal:class extends Error{}},
    './InteropBackgroundRunner':{BACKGROUND_STUDIO:'com.azurekiln.qflistudio',BackgroundEventWriter:FakeWriter,InteropBackgroundRunner:FakeRunner,BackgroundCancelGate:FakeGate}
  };
  const exports={};
  vm.runInNewContext(compiled,{require:id=>imports[id],exports,console,Promise,Error,setTimeout,clearTimeout});
  const ability=new exports.default();
  ability.context={
    terminateSelf:async()=>{terminated++;},
    moveAbilityToBackground:()=>{ moved++; if(!appForeground) return Promise.reject(Object.assign(new Error('not foreground'),{code:16000065})); if(!moveWorks) return Promise.reject(Object.assign(new Error('unsupported'),{code:16000061})); return Promise.resolve(); }
  };
  const want={parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'lifecycletest01',sessionToken:'lifecycletoken0123456789'}};
  ability.onCreate(want);
  let contentLoaded = 0;
  ability.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{minimized++;}}),loadContent:(page,callback)=>{contentLoaded++;assert.equal(page,'pages/InteropIdle','the background entry loads the idle page');if(callback)callback(null);}});
  assert.equal(contentLoaded,1,'the window must load its idle page');
  assert.equal(moved,0,'window creation must not leave the foreground before the transition completes');
  assert.equal(runners,0,'retained background process must not request an allowance during window creation');
  ability.onForeground();
  assert.equal(runners,0,'onForeground alone does not guarantee the completed transition');
  assert.equal(moved,0,'onForeground must not move to the background either');
  appForeground=true;
  ability.onDidForeground();
  assert.equal(moved,1,'the completed transition leaves the foreground at once');
  assert.equal(runners,1,'the run starts from the same callback');
  assert.equal(minimized,0,'a supported move never minimizes the window');
  await new Promise(resolve=>setTimeout(resolve,0));
  // The runner asks for the window to be gone before it reports progress. An
  // earlier successful move already did that, so the second platform request
  // must not appear: it would fail with 16000065 and then minimize anyway.
  assert.ok(moved<=1,'the runner reuses the in-flight move instead of repeating it');
  assert.equal(minimized,0,'the runner must not fall back to minimize after a successful move');
  ability.onDidForeground();
  assert.ok(moved>=2,'an existing runner returns a re-foregrounded window to background');
  await new Promise(resolve=>setTimeout(resolve,0));
  ability.onBackground();
  ability.onNewWant(want);
  ability.onDidForeground();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(runners,1,'busy singleton does not replace the active runner');
  assert.ok(moved>=3,'busy singleton re-entry returns the foreground');
  assert.equal(replies.length,1,'busy request receives a refusal');
  assert.equal(terminated,0,'busy refusal does not terminate active work');
  resolveRun();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(terminated,1);
  ability.onDestroy();
  assert.equal(destroyed,1,'destruction disposes the runner');
  const untrusted=new exports.default();
  untrusted.context=ability.context;
  untrusted.onCreate({parameters:{callerBundle:'com.azurekiln.qflistudio'}});
  untrusted.onWindowStageCreate({getMainWindowSync:()=>({minimize:()=>assert.fail('untrusted caller must not run')}),loadContent:(page,cb)=>{if(cb)cb(null);}});
  untrusted.onDidForeground();
  assert.equal(runners,1,'self-declared identity cannot create a runner');
  // An identity the allowlist rejects must still be answered, not dropped.
  const repliesBefore=replies.length;
  let foreignTerminations=0;
  const foreign=new exports.default();
  foreign.context={terminateSelf:async()=>{foreignTerminations++;},moveAbilityToBackground:()=>Promise.resolve()};
  foreign.onCreate({parameters:{'ohos.aafwk.param.callerBundleName':'com.example.attacker',sessionId:'foreignsession01',sessionToken:'foreigntoken0123456789'}});
  foreign.onWindowStageCreate({getMainWindowSync:()=>({minimize:()=>assert.fail('a foreign caller must not run')}),loadContent:(page,cb)=>{if(cb)cb(null);}});
  foreign.onDidForeground();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(runners,1,'a foreign caller never creates a runner');
  assert.equal(replies.length,repliesBefore+1,'a rejected caller receives an error event, never silence');
  assert.equal(replies[replies.length-1][3],'caller_not_allowed','the refusal names the rejected identity');
  assert.equal(foreignTerminations,1,'a rejected caller terminates its own ability exactly once');
  foreign.onDestroy();
  // The manifest skill action is what lets Studio's bridge accept the event.
  const receiver=fs.readFileSync(path.join(interopDirectory,'InteropReceiver.ets'),'utf8');
  assert.match(receiver,/const BRIDGE_ACTION = 'action\.system\.qfli\.interop\.event'/,'the send path must name the action Studio declares');
  assert.match(receiver,/action: BRIDGE_ACTION/,'the event Want must carry the action');
  assert.equal(/abilityName: 'InteropBridgeAbility',\s*parameters:/.test(receiver),false,'an event without an action is refused by the platform');
  const warm=new exports.default();
  warm.context=ability.context;
  warm.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{minimized++;}}),loadContent:(page,cb)=>{if(cb)cb(null);}});
  warm.onBackground();
  appForeground=false;
  warm.onNewWant(want);
  assert.equal(runners,1,'onNewWant while background must wait for onDidForeground');
  appForeground=true;
  warm.onDidForeground();
  assert.equal(runners,2);
  assert.ok(moved>=4,'a re-foregrounded ability leaves the foreground again');
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(minimized,0,'no fallback minimize is needed on this runtime');
  resolveRun();
  await new Promise(resolve=>setTimeout(resolve,0));
  warm.onDestroy();
  console.log('PASS ability lifecycle: foreground-gated allocation, move-based return, no double hide, background re-entry, singleton, disposal, identity');
}

/** A content callback is success for null, undefined and a zero code. */
async function contentCallbackShapes() {
  const abilitySource = fs.readFileSync(path.join(interopDirectory, 'InteropBackgroundAbility.ets'), 'utf8');
  const compiled = ts.transpileModule(abilitySource, {compilerOptions:{target:ts.ScriptTarget.ES2021,module:ts.ModuleKind.CommonJS}}).outputText;
  const shapes = [
    { label: 'null', tick: cb => cb(null) },
    { label: 'undefined', tick: cb => cb(undefined) },
    { label: 'code 0', tick: cb => cb({ code: 0, message: '' }) },
    { label: 'code string 0', tick: cb => cb({ code: '0', message: '' }) }
  ];
  for (const shape of shapes) {
    let runners=0, minimized=0, resolveRun;
    const failures=[];
    class FakeAbility {}
    class FakeRunner {
      constructor(){runners++;}
      async run(hide){await hide();await new Promise(resolve=>{resolveRun=resolve;});}
      canMinimize(){return true;}
      dispose(){}
    }
    class FakeWriter {async send(){}}
    class FakeGate {constructor(){this.cancelled=false;}arm(){}fired(){return false;}close(){}dispose(){}}
    const imports={
      '@kit.AbilityKit':{UIAbility:FakeAbility},
      './InteropReceiver':{parseRequest:source=>source,Refusal:class extends Error{}},
      './InteropBackgroundRunner':{BACKGROUND_STUDIO:'com.azurekiln.qflistudio',BackgroundEventWriter:FakeWriter,InteropBackgroundRunner:FakeRunner,BackgroundCancelGate:FakeGate}
    };
    const moduleExports={};
    vm.runInNewContext(compiled,{require:id=>imports[id],exports:moduleExports,console:{error:(line)=>failures.push(`${line}`),log:()=>{}},Promise,Error,setTimeout,clearTimeout});
    const ability=new moduleExports.default();
    ability.context={terminateSelf:async()=>{},moveAbilityToBackground:()=>Promise.resolve()};
    ability.onCreate({parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'contentshape01',sessionToken:'contentshapetoken012345'}});
    ability.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{minimized++;}}),loadContent:(page,cb)=>shape.tick(cb)});
    ability.onDidForeground();
    const contentFailure = failures.filter(line=>line.indexOf('QFLI_BG_CONTENT_FAILED')>=0);
    assert.equal(contentFailure.length,0,`${shape.label} must not be reported as a content failure`);
    assert.equal(runners,1,`${shape.label} still starts the run`);
    await new Promise(resolve=>setTimeout(resolve,0));
    resolveRun();
    await new Promise(resolve=>setTimeout(resolve,0));
  }
  // A non-zero code is reported as a failure and must not stop a run that can
  // still proceed, because the allowance decides whether it runs.
  let contentRunners=0, contentResolve;
  const contentFailures=[];
  class CAbility {}
  class CRunner {constructor(){contentRunners++;}async run(){await new Promise(r=>{contentResolve=r;});}canMinimize(){return true;}dispose(){}}
  class CGate {constructor(){}arm(){}fired(){return false;}close(){}dispose(){}}
  const cImports={
    '@kit.AbilityKit':{UIAbility:CAbility},
    './InteropReceiver':{parseRequest:source=>source,Refusal:class extends Error{}},
    './InteropBackgroundRunner':{BACKGROUND_STUDIO:'com.azurekiln.qflistudio',BackgroundEventWriter:class{async send(){}},InteropBackgroundRunner:CRunner,BackgroundCancelGate:CGate}
  };
  const cExports={};
  vm.runInNewContext(compiled,{require:id=>cImports[id],exports:cExports,console:{error:l=>contentFailures.push(`${l}`),log:()=>{}},Promise,Error,setTimeout,clearTimeout});
  const broken=new cExports.default();
  broken.context={terminateSelf:async()=>{},moveAbilityToBackground:()=>Promise.resolve()};
  broken.onCreate({parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'contentshape02',sessionToken:'contentshapetoken012345'}});
  broken.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{}}),loadContent:(page,cb)=>cb({code:100001,message:'load failed'})});
  broken.onDidForeground();
  const reported=contentFailures.filter(line=>line.indexOf('QFLI_BG_CONTENT_FAILED')>=0);
  assert.equal(reported.length,1,'a non-zero content code is reported');
  assert.ok(reported[0].indexOf('codeType=number')>=0,'the content failure records the code type');
  assert.equal(contentRunners,1,'a content failure does not by itself stop the run');
  contentResolve();
  await new Promise(resolve=>setTimeout(resolve,0));
  console.log('PASS content callback shapes: null, undefined, code 0 and string 0 are success; non-zero is reported');
}

/** A pending request must survive a refusal aimed at a second request. */
async function pendingBusyRefusal() {
  const abilitySource = fs.readFileSync(path.join(interopDirectory, 'InteropBackgroundAbility.ets'), 'utf8');
  const compiled = ts.transpileModule(abilitySource, {compilerOptions:{target:ts.ScriptTarget.ES2021,module:ts.ModuleKind.CommonJS}}).outputText;
  const replies=[];
  let runners=0, terminated=0, minimized=0, resolveRun, startedRequests=[];
  class FakeAbility {}
  class FakeRunner {
    constructor(context,request){runners++;startedRequests.push(request.sessionId);}
    async run(hide){await hide();await new Promise(resolve=>{resolveRun=resolve;});}
    canMinimize(){return true;}
    dispose(){}
  }
  class FakeWriter {async send(...event){replies.push(event);}}
  class FakeGate {constructor(){this.cancelled=false;}arm(){}fired(){return this.cancelled;}close(){}dispose(){}}
  const imports={
    '@kit.AbilityKit':{UIAbility:FakeAbility},
    './InteropReceiver':{parseRequest:source=>source,Refusal:class extends Error{}},
    './InteropBackgroundRunner':{BACKGROUND_STUDIO:'com.azurekiln.qflistudio',BackgroundEventWriter:FakeWriter,InteropBackgroundRunner:FakeRunner,BackgroundCancelGate:FakeGate}
  };
  const moduleExports={};
  vm.runInNewContext(compiled,{require:id=>imports[id],exports:moduleExports,console,Promise,Error,setTimeout,clearTimeout});
  const ability=new moduleExports.default();
  ability.context={terminateSelf:async()=>{terminated++;},moveAbilityToBackground:()=>Promise.resolve()};
  const a={parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'requesta0001',sessionToken:'requestatoken0123456789'}};
  const b={parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'requestb0001',sessionToken:'requestbtoken0123456789'}};
  // A waits for the foreground transition: pending, no runner, no window yet.
  ability.onCreate(a);
  assert.equal(runners,0,'A waits, no runner yet');
  // B arrives while A is still pending. It is busy, so it is refused.
  ability.onNewWant(b);
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(replies.length,1,'B receives a refusal');
  assert.equal(replies[0][3],'internal','the refusal names the busy state');
  assert.equal(runners,0,'refusing B must not start a run');
  assert.equal(terminated,0,'refusing B must not terminate the process that still holds A');
  // A still owns the request: both callbacks now start it exactly once.
  ability.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{minimized++;}}),loadContent:(page,cb)=>{if(cb)cb(null);}});
  assert.equal(runners,0,'A still needs the completed foreground transition');
  ability.onDidForeground();
  ability.onDidForeground();
  assert.equal(runners,1,'A starts once even after a duplicate foreground callback');
  assert.deepEqual(startedRequests,['requesta0001'],'the started request is A, never B');
  // The window leaves the foreground through the move API, never by minimizing
  // it to the desktop: minimizing stranded the user outside Studio.
  assert.equal(minimized,0,'a supported move never minimizes the window');
  await new Promise(resolve=>setTimeout(resolve,0));
  resolveRun();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(terminated,1,'the ability ends after A completes');
  console.log('PASS pending then busy: B refused, process kept, A starts on both foreground callbacks');
}

/** A cancel published before the run may start must still stop it. */
async function earlyCancel() {
  const compiledRunner = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS } }).outputText;
  let subscriber = null, unsubscribed = 0, armed = null;
  const commonEventManager = {
    createSubscriberSync(info) {
      assert.equal(info.publisherBundleName, 'com.azurekiln.qflistudio', 'only Studio may cancel');
      // A vm context builds its own Array, so compare the contents, not the
      // prototype.
      assert.equal(info.events.join(','), 'com.azurekiln.qfli.interop.background.CANCEL');
      subscriber = {};
      return subscriber;
    },
    subscribeToEvent(sub, callback) { sub.callback = callback; return Promise.resolve(); },
    unsubscribe(sub) { assert.ok(sub, 'unsubscribe needs a handle'); unsubscribed++; }
  };
  const imports = {
    '@kit.AbilityKit': {},
    '@kit.BasicServicesKit': { commonEventManager, BusinessError: class extends Error {} },
    '@kit.BackgroundTasksKit': { backgroundTaskManager: {} },
    '@kit.CoreFileKit': { fileIo: cleanupSeam },
    '@kit.ArkTS': { util: {} },
    'libqfli_jdk_layout.so': { startJava() {}, pollJava() { return null; }, cancelJava() {} },
    '../entryability/JavaBridge': { prepareJdk: async () => ({}) },
    './InteropReceiver': { PROTOCOL: 'qfli-interop/1', Refusal: class extends Error {}, prepareProject: async () => ({}), mainClassOf: () => 'Main' }
  };
  const moduleExports = {};
  vm.runInNewContext(compiledRunner, { require: id => imports[id], exports: moduleExports, console, Promise, Error, setTimeout, clearTimeout, Date, Math, JSON });
  const Gate = moduleExports.BackgroundCancelGate;
  assert.ok(Gate, 'the runner must expose the early cancel gate');
  const gate = new Gate();
  gate.arm('earlycancel0001', 'earlycanceltoken0123456789');
  assert.ok(subscriber !== null, 'the gate subscribes during onCreate, not after the run starts');
  assert.equal(gate.fired(), false);
  // Cancels for another session or token are not an instruction for this one.
  subscriber.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: 'earlycancel0001', sessionToken: 'wrongtoken0123456789ab' }) });
  assert.equal(gate.fired(), false, 'a cancel with the wrong token is ignored');
  subscriber.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: 'othersession0001', sessionToken: 'earlycanceltoken0123456789' }) });
  assert.equal(gate.fired(), false, 'a cancel for another session is ignored');
  subscriber.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: 'earlycancel0001', sessionToken: 'earlycanceltoken0123456789' }) });
  assert.equal(gate.fired(), true, 'a matching cancel is recorded before the run exists');
  // The runner consumes the recorded cancel and never starts work.
  const Session = moduleExports.InteropBackgroundRunner;
  const request = { sessionId: 'earlycancel0001', sessionToken: 'earlycanceltoken0123456789', language: 'java', entry: 'Main.java', action: 'run', stdin: '', timeoutMs: 5000, callerBundle: 'com.azurekiln.qflistudio', bridgeAction: 'event', payloadUri: 'file://test' };
  const events = [];
  const runner = new Session({ cacheDir: fs.mkdtempSync(path.join(os.tmpdir(), 'qfli-early-')) }, request, gate);
  const original = commonEventManager.publish;
  commonEventManager.publish = (name, payload, callback) => { events.push(JSON.parse(payload.data)); setTimeout(() => callback(undefined), 1); };
  let minimized = 0;
  try {
    await runner.run(async () => { minimized++; });
  } finally {
    commonEventManager.publish = original;
  }
  assert.equal(minimized, 0, 'an already cancelled request never returns the window to background');
  const terminal = events.filter(e => e.event === 'done' || e.event === 'error');
  assert.equal(terminal.length, 1, 'exactly one terminal event');
  assert.equal(terminal[0].event, 'error', 'a cancelled request is never reported as done');
  assert.equal(terminal[0].code, 'cancelled', 'the terminal event names the cancellation');
  assert.ok(unsubscribed >= 1, 'both the early subscription and the run subscription are released');
  console.log('PASS early cancel: subscribed during onCreate, matching token honoured, wrong token ignored, no work started');
}

/** Builds a gate sandbox whose subscribe promise the test resolves by hand. */
function gateSandbox() {
  const compiledRunner = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS } }).outputText;
  const created = [], unsubscribed = [], pending = [], published = [];
  const commonEventManager = {
    createSubscriberSync(info) {
      assert.equal(info.publisherBundleName, 'com.azurekiln.qflistudio');
      const subscriber = { info };
      created.push(subscriber);
      return subscriber;
    },
    subscribeToEvent(sub, callback) {
      sub.callback = callback;
      return new Promise((resolve, reject) => pending.push({ sub, resolve, reject }));
    },
    unsubscribe(sub) { assert.ok(sub, 'unsubscribe needs a handle'); unsubscribed.push(sub); },
    publish(event, payload, callback) {
      published.push(JSON.parse(payload.data));
      setTimeout(() => callback(undefined), 1);
    }
  };
  const imports = {
    '@kit.AbilityKit': {},
    '@kit.BasicServicesKit': { commonEventManager, BusinessError: class extends Error {} },
    '@kit.BackgroundTasksKit': { backgroundTaskManager: {} },
    '@kit.CoreFileKit': { fileIo: cleanupSeam },
    '@kit.ArkTS': { util: {} },
    'libqfli_jdk_layout.so': { startJava() {}, pollJava() { return null; }, cancelJava() {} },
    '../entryability/JavaBridge': { prepareJdk: async () => ({}) },
    './InteropReceiver': { PROTOCOL: 'qfli-interop/1', Refusal: class extends Error {}, prepareProject: async () => ({}), mainClassOf: () => 'Main' }
  };
  const moduleExports = {};
  vm.runInNewContext(compiledRunner, { require: id => imports[id], exports: moduleExports, console, Promise, Error, setTimeout, clearTimeout, Date, Math, JSON });
  return { moduleExports, created, unsubscribed, pending, commonEventManager, published };
}

/** close() that finishes before the subscription does must not leak it. */
async function closeDuringSubscribe() {
  const { moduleExports, created, unsubscribed, pending } = gateSandbox();
  const gate = new moduleExports.BackgroundCancelGate();
  gate.arm('closesubscribe01', 'closesubscribetoken0123456');
  assert.equal(created.length, 1, 'the gate subscribes during onCreate');
  const owned = created[0];
  // A cancel that arrives before close is recorded, while the subscribe is
  // still pending: the gate is genuinely subscribed at this point.
  owned.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: 'closesubscribe01', sessionToken: 'closesubscribetoken0123456' }) });
  assert.equal(gate.fired(), true, 'a cancel before close is recorded');
  // Close while subscribeToEvent is still pending. No real unsubscribe may run
  // yet: the platform has not accepted the subscription, so the handle is not
  // live and releasing it now would leak the late acceptance.
  gate.close();
  assert.equal(unsubscribed.length, 0, 'close before the subscribe settles does not release a handle that does not exist yet');
  // The platform now accepts the subscription. The late acceptance is effective
  // and must be released once, by the settle handler, not before.
  pending[0].resolve();
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(unsubscribed.length, 1, 'the accepted subscription is released exactly once after it settles');
  assert.equal(unsubscribed[0], owned, 'the released handle is the one the gate created');
  // A cancel after close is not recorded; the caller no longer owns this gate.
  owned.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: 'closesubscribe01', sessionToken: 'closesubscribetoken0123456' }) });
  assert.equal(gate.fired(), true, 'a closed gate keeps the earlier verdict and does not flip');
  gate.dispose();
  assert.equal(unsubscribed.length, 1, 'closing again does not release the handle twice');
  console.log('PASS close during subscribe: late acceptance released exactly once, no leak, no double release');
}

/** A cancel published while the runner subscribes must still stop the run. */
async function cancelDuringHandoff() {
  const { moduleExports, created, unsubscribed, pending, published } = gateSandbox();
  const gate = new moduleExports.BackgroundCancelGate();
  gate.arm('handoffcancel01', 'handoffcanceltoken01234567');
  const early = created[0];
  // The gate subscription is accepted before the run starts, as onCreate does.
  pending[0].resolve();
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(gate.fired(), false, 'nothing cancelled yet');
  const request = { sessionId: 'handoffcancel01', sessionToken: 'handoffcanceltoken01234567', language: 'java', entry: 'Main.java', action: 'run', stdin: '', timeoutMs: 5000, callerBundle: 'com.azurekiln.qflistudio', bridgeAction: 'event', payloadUri: 'file://test' };
  const runner = new moduleExports.InteropBackgroundRunner({ cacheDir: fs.mkdtempSync(path.join(os.tmpdir(), 'qfli-handoff-')) }, request, gate);
  let minimized = 0;
  const running = runner.run(async () => { minimized++; });
  await new Promise(resolve => setTimeout(resolve, 0));
  // The runner's own subscribe is pending; the gate is still truly subscribed,
  // so a cancel sent now must reach it.
  const runnerPending = pending[pending.length - 1];
  assert.ok(runnerPending, 'the runner subscribes for cancellation');
  assert.equal(unsubscribed.length, 0, 'the gate stays subscribed until the runner subscription is live');
  early.callback({ event: 'com.azurekiln.qfli.interop.background.CANCEL', data: JSON.stringify({ sessionId: request.sessionId, sessionToken: request.sessionToken }) });
  assert.equal(gate.fired(), true, 'the still-subscribed gate records the cancel during the handoff');
  runnerPending.resolve();
  await running;
  const terminal = published.filter(e => e.event === 'done' || e.event === 'error');
  assert.equal(terminal.length, 1, 'exactly one terminal event');
  assert.equal(terminal[0].event, 'error', 'a cancel during handoff is never reported as done');
  assert.equal(terminal[0].code, 'cancelled', 'the terminal event names the cancellation');
  assert.equal(minimized, 0, 'a cancel during handoff prevents the window from being hidden');
  assert.ok(unsubscribed.indexOf(early) >= 0, 'the early gate subscription is released after the runner takes over');
  assert.ok(unsubscribed.length >= 2, 'the runner subscription is released too');
  console.log('PASS cancel during handoff: gate stayed subscribed, cancel honoured after the runner subscribes');
}

/** A queued output chunk must be delivered before the terminal event. */
async function terminalKeepsQueuedOutput() {
  const { moduleExports, published } = gateSandbox();
  const writer = new moduleExports.BackgroundEventWriter('writertest0001', 'writertoken0123456789ab');
  const chunk = `${'x'.repeat(1023)}😀${'输'.repeat(2000)}`;
  const first = writer.send('stdout', chunk);
  const finish = writer.send('done', '完成', 0);
  await Promise.all([first, finish]);
  const kinds = published.map(e => e.event);
  assert.ok(kinds.indexOf('stdout') >= 0, 'a queued non-terminal chunk is still published');
  assert.equal(kinds[kinds.length - 1], 'done', 'the terminal event is last');
  const output = published.filter(e => e.event === 'stdout');
  const delivered = output.map(e => e.text).join('');
  assert.equal(delivered, chunk, 'the queued output is delivered in full, not truncated');
  for (const event of output) {
    assert.ok(Buffer.byteLength(event.text, 'utf8') <= 4096, 'each event fits the byte budget');
    assert.doesNotMatch(event.text, /[\uD800-\uDBFF]$/, 'a chunk never ends with half a surrogate pair');
    assert.doesNotMatch(event.text, /^[\uDC00-\uDFFF]/, 'a chunk never starts with half a surrogate pair');
  }
  assert.equal(published.filter(e => e.event === 'done').length, 1, 'exactly one terminal event');
  const sequences = published.map(e => e.seq);
  for (let i = 1; i < sequences.length; i++) {
    assert.equal(sequences[i], sequences[i - 1] + 1, 'sequence numbers stay contiguous');
  }
  console.log('PASS terminal keeps queued output: chunk fully delivered before the terminal event');
}

/** The capability probe must answer without copying, compiling or launching. */
async function probeWithoutNativeWork() {
  const compiledRunner = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2021, module: ts.ModuleKind.CommonJS } }).outputText;
  const published = [], unsubscribed = [];
  let prepared = 0, started = 0, minimized = 0, allowanceReleased = 0;
  const commonEventManager = {
    createSubscriberSync(info) {
      assert.equal(info.publisherBundleName, 'com.azurekiln.qflistudio', 'only Studio may cancel');
      return { info };
    },
    subscribeToEvent(sub, callback) { sub.callback = callback; return Promise.resolve(); },
    unsubscribe(sub) { assert.ok(sub, 'unsubscribe needs a handle'); unsubscribed.push(sub); },
    publish(event, payload, callback) { published.push(JSON.parse(payload.data)); setTimeout(() => callback(undefined), 1); }
  };
  const imports = {
    '@kit.AbilityKit': {},
    '@kit.BasicServicesKit': { commonEventManager, BusinessError: class extends Error {} },
    '@kit.BackgroundTasksKit': { backgroundTaskManager: {
      requestSuspendDelay: () => ({ requestId: 91, actualDelayTime: 10000 }),
      cancelSuspendDelay: id => { assert.equal(id, 91, 'the owned allowance is the one released'); allowanceReleased++; }
    } },
    '@kit.CoreFileKit': { fileIo: {
      accessSync: p => fs.existsSync(p), statSync: p => fs.statSync(p), unlinkSync: p => fs.unlinkSync(p),
      mkdirSync: p => fs.mkdirSync(p, { recursive: true }),
      rmdirSync: p => { if (fs.existsSync(p)) fs.rmSync(p, { recursive: true, force: true }); }
    } },
    '@kit.ArkTS': { util: {} },
    'libqfli_jdk_layout.so': { startJava() { started++; return 1; }, pollJava() { return null; }, cancelJava() {} },
    '../entryability/JavaBridge': { prepareJdk: async () => { throw new Error('a probe must not prepare the JDK'); } },
    './InteropReceiver': {
      PROTOCOL: 'qfli-interop/1', Refusal: class extends Error {},
      prepareProject: async () => { prepared++; return {}; }, mainClassOf: () => 'Main'
    }
  };
  const moduleExports = {};
  vm.runInNewContext(compiledRunner, { require: id => imports[id], exports: moduleExports, console, Promise, Error, setTimeout, clearTimeout, Date, Math, JSON });
  // Studio's handshake sends no payload: the probe answers from the app itself,
  // so a missing URI must not turn an installed app into an error.
  const request = { sessionId: 'probewithout0001', sessionToken: 'probewithouttoken0123456', language: 'java', entry: 'Main.java', action: 'analyze', stdin: '', timeoutMs: 5000, callerBundle: 'com.azurekiln.qflistudio', bridgeAction: 'event', payloadUri: '' };
  const cacheDir = fs.mkdtempSync(path.join(os.tmpdir(), 'qfli-probe-'));
  const runner = new moduleExports.InteropBackgroundRunner({ cacheDir }, request);
  try {
    await runner.run(async () => { minimized++; });
  } finally {
    fs.rmSync(cacheDir, { recursive: true, force: true });
  }
  assert.equal(prepared, 0, 'a probe copies no payload');
  assert.equal(started, 0, 'a probe launches no native process');
  assert.equal(minimized, 1, 'a probe still releases the foreground it took');
  assert.equal(allowanceReleased, 1, 'the probe releases its allowance once');
  const terminals = published.filter(e => e.event === 'done' || e.event === 'error');
  assert.equal(terminals.length, 1, 'a probe has exactly one terminal event');
  assert.equal(terminals[0].event, 'done', 'an installed app answers the probe with done');
  assert.equal(terminals[0].exitCode, 0, 'an installed app answers the probe with exit 0');
  assert.equal(terminals[0].text, '能力探测完成', 'the probe note never claims that a program ran');
  assert.deepEqual(published.map(e => e.seq), published.map((_, index) => index + 1), 'probe sequence numbers stay contiguous');
  assert.equal(unsubscribed.length, 1, 'the cancellation subscription is released');
  console.log('PASS capability probe: no payload copy, no native launch, one done with exit 0');
}

/** Destruction before the run starts must release the early subscription. */
async function disposeBeforeRun() {
  const { moduleExports, created, unsubscribed, pending, published } = gateSandbox();
  const gate = new moduleExports.BackgroundCancelGate();
  gate.arm('disposeearly0001', 'disposeearlytoken0123456');
  assert.equal(created.length, 1, 'the gate subscribes during onCreate');
  pending[0].resolve();
  await new Promise(resolve => setTimeout(resolve, 0));
  const request = { sessionId: 'disposeearly0001', sessionToken: 'disposeearlytoken0123456', language: 'java', entry: 'Main.java', action: 'run', stdin: '', timeoutMs: 5000, callerBundle: 'com.azurekiln.qflistudio', bridgeAction: 'event', payloadUri: 'file://test' };
  const cacheDir = fs.mkdtempSync(path.join(os.tmpdir(), 'qfli-dispose-'));
  const runner = new moduleExports.InteropBackgroundRunner({ cacheDir }, request, gate);
  // The ability is destroyed between onCreate and the foreground transition.
  runner.dispose();
  assert.deepEqual(unsubscribed, [created[0]], 'the early gate subscription is released exactly once');
  assert.equal(published.length, 0, 'a destroyed ability publishes no event');
  assert.equal(gate.fired(), false, 'destruction is not a cancellation');
  fs.rmSync(cacheDir, { recursive: true, force: true });
  console.log('PASS dispose before run: the early gate subscription is released exactly once');
}

/** A runtime without the move API must still leave the foreground. */
async function moveFallback() {
  const abilitySource = fs.readFileSync(path.join(interopDirectory, 'InteropBackgroundAbility.ets'), 'utf8');
  const compiled = ts.transpileModule(abilitySource, {compilerOptions:{target:ts.ScriptTarget.ES2021,module:ts.ModuleKind.CommonJS}}).outputText;
  let minimized=0, moved=0, runners=0, resolveRun;
  class FakeAbility {}
  class FakeRunner {
    constructor(){runners++;}
    async run(hide){await hide();await new Promise(resolve=>{resolveRun=resolve;});}
    canMinimize(){return true;}
    dispose(){}
  }
  class FakeWriter {async send(){}}
  const FakeGate = class { arm(){} fired(){return false;} close(){} dispose(){} };
  const imports={
    '@kit.AbilityKit':{UIAbility:FakeAbility},
    './InteropReceiver':{parseRequest:source=>source,Refusal:class extends Error{}},
    './InteropBackgroundRunner':{BACKGROUND_STUDIO:'com.azurekiln.qflistudio',BackgroundEventWriter:FakeWriter,InteropBackgroundRunner:FakeRunner,BackgroundCancelGate:FakeGate}
  };
  const exports={};
  vm.runInNewContext(compiled,{require:id=>imports[id],exports,console,Promise,Error,setTimeout,clearTimeout});
  const ability=new exports.default();
  ability.context={
    terminateSelf:async()=>{},
    // 16000061 is "Operation not supported", the documented refusal for a
    // runtime that cannot move an ability to the background.
    moveAbilityToBackground:()=>{ moved++; return Promise.reject(Object.assign(new Error('unsupported'),{code:16000061})); }
  };
  const want={parameters:{'ohos.aafwk.param.callerBundleName':'com.azurekiln.qflistudio',sessionId:'movefallback001',sessionToken:'movefallbacktoken0123'}};
  ability.onCreate(want);
  ability.onWindowStageCreate({getMainWindowSync:()=>({minimize:async()=>{minimized++;}}),loadContent:(page,cb)=>{if(cb)cb(null);}});
  ability.onForeground();
  ability.onDidForeground();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(runners,1,'the run still starts');
  assert.ok(moved>=1,'the move was attempted first');
  assert.ok(minimized>=1,'a refused move falls back to minimizing the window');
  resolveRun();
  await new Promise(resolve=>setTimeout(resolve,0));
  ability.onDestroy();
  console.log('PASS move fallback: 16000061 falls back to minimize so the window never stays')
;
}

(async()=>{
  await scenario('success with streamed Unicode');
  await scenario('compiler failure blocks Java launch',{compileFailure:true});
  await scenario('wrong cancel token ignored then real native cancellation',{cancelCompile:true,hangCompile:true});
  await scenario('total deadline also kills hanging compiler',{hangCompile:true,timeout:1100});
  await scenario('unconfirmable child never claims success',{hangCompile:true,timeout:1100,unreapable:true});
  await scenario('capability probe skips compile and launch',{action:'analyze'});
  await scenario('insufficient transient allowance refuses before launch',{allowance:2000});
  await scenario('shorter transient budget is reported',{allowance:4500});
  await scenario('exhausted caller deadline never launches',{allowanceFailures:2,timeout:1100,deadlineBeforeStart:true});
  await scenario('cancel during preparation prevents late native launch',{cancelPreparing:true});
  await scenario('delayed system foreground state recovers within bounded retry',{allowanceFailures:2});
  await scenario('quota verification failure is never retried',{allowanceFailures:2,quotaFailure:true});
  await scenario('stale foreground retry is bounded to one second',{allowanceFailures:20});
  await scenario('cancellation aborts foreground synchronization wait',{allowanceFailures:2,cancelAllowance:true});
  await earlyCancel();
  await closeDuringSubscribe();
  await cancelDuringHandoff();
  await terminalKeepsQueuedOutput();
  await contentCallbackShapes();
  await pendingBusyRefusal();
  await abilityLifecycle();
  await moveFallback();
  await probeWithoutNativeWork();
  await disposeBeforeRun();
})().catch(error=>{console.error(error);process.exitCode=1});
