# p3 生命周期与物理边界修复报告

对象：`lib/java_runner.dart`、`lib/java_web_project.dart`。
测试：`test/java_web_runner_test.dart`、`test/java_web_project_test.dart`。
状态：源码冻结候选。运行、编译、设备全部 **UNRUN**。本轮无 SDK 许可，未调用 Flutter、Dart、javac、Java 或设备命令。
只读检查：`_dart_struct_check.py` 四个文件全部通过。中文契约注释通过 `ste-lint-zh.py`，两档均为 0 违规。

## 一、本轮修复的已证实缺陷

### 1. 抽干只追踪 stdout
原实现只用 stdout 的 `onClosed` 完成 `drained`。stderr 未并入，删除部署目录时 stderr 仍可能有未读字节。
修复：新增 `_webPipe`。启动时对 stdout 与 stderr 各订阅一次。`settled` 为两条管道收尾的合取。删除在 `settled` 之后。

### 2. 5 秒超时未等 EOF 即继续
原实现用 `drained.future.timeout(5s, onTimeout: (){})`，到期后照常删除。
修复：删除等待 `settled`。`_drainAfterExit` 自身把收尾限制在退出后 2 秒，因此 `settled` 必定结束。

### 3. 所有者登记早于抽干解除
原实现先 `_ownedWebServers.remove`，再等抽干。
修复：改为 `finishOwnership()`，先 `await settled`，再解除登记。登记保留到管道真正收尾。

### 4. `onCancel` 早于 `subscription.cancel()` 结算即报关闭
原实现在 `close()` 内立即触发 `onClosed`，随后才返回未结算的取消 Future。
修复：`close()` 改为异步。先 `await subscription.cancel()`，再关闭控制器。

### 5. 无人监听 stdout 时永不复位，每次付 5 秒
原实现的订阅建在 `onListen` 内。无人监听则永不触发 `onClosed`，每次退出都等满 5 秒。
修复：`_webPipe` 在构造时即订阅，不依赖监听者。无人监听也能收尾，无需 5 秒等待。
无人监听时保留行数上限 2000，管道仍照常抽干。

### 6. 取消只写入不可重试的集合
修复：新增公开静态方法 `retryWebCleanup()`。它串行重试 `_pendingWebCleanup` 中每个目录。删除成功后从集合删除。返回集合是否已空。

### 7. 主源码树未做物理包含检查
原实现先 `collectWebMainJavaFiles`，后无包含检查。`src/main/java` 若是符号链接指向项目外，就会编译外部源码。
修复：在收集之前调用 `_escapedProjectRoot`，范围含 `mainSourceRoot`。越界则拒绝。

### 8. Boot 的 JSP 拒绝只看自定义 webRoot
Boot 默认还服务 `src/main/resources` 下四个默认静态目录：`META-INF/resources`、`resources`、`static`、`public`。
修复：新增 `_bootPublishedJspLocation`。它扫描自定义 `webRoot` 与四个默认目录。任一含 `.jsp`、`.jspx` 或 `.jspf` 即拒绝。

## 二、编译阻断修复
上一轮编辑引用 `webStartWait` 但未声明。本轮补上字段与构造参数，默认 60 秒，可注入。该参数支撑三调用者回归测试。

## 三、反例：`finally` 争抢释放（本轮关键）
上一轮的延时释放与 `finally` 直接矛盾。
`finally` 无条件 `gate.complete()`，因此超时分支的延时立即失效。
后果：B 超时后，C 仍立即启动，而 A 仍在运行。三调用者缺陷未修。
修复：新增 `retired` 标志。超时分支置真。
`finally` 只在未退位时完成并删除自己的尾节点。
退位者的尾节点由前驱完成钩子释放。
钩子在释放尾节点的同时，仅当它仍是当前发布者时才删除。
新增断言：在 A 未结束、B 已拒绝时，C 不得启动。
测试在释放 A 前捕获启动计数，释放后再断言计数升为 2。

## 四、保留的已验证行为
移动端临时目录对两个画像均生效。根上下文路径显式覆盖。`webRoot` 与 `resourcesRoot` 的物理包含检查保留。

## 五、测试
`test/java_web_runner_test.dart` 新增四组用例。

- 三调用者的启动锁：A 占用。B 超时，得到拒绝。C 仍排在 A 之后，只在 A 结束后启动。
- 默认静态目录中的 JSP 得到拒绝。
- 自定义 webRoot 中的 JSP 仍得到拒绝。
- 主源码根越界的项目得到拒绝。链接夹具需真实创建。
- 退出码只在管道收尾后完成。
- stderr 并入抽干并可见。
- 持有的原始取消 Future 未结算时，收尾保持未完成。

链接夹具的处理已改为诚实记录。本机未授予目录链接权限时，用例调用 `markTestSkipped` 并给出确切理由。不再提前 `return` 而无标记。夹具可用时，用例先断言链接真实存在。该链接必须解析到项目外。然后断言守卫拒绝。因此该用例永远不会在未验证时静默通过。

`_FakeServer` 的 stderr 由空流改为真实控制器，并新增 `emitError`。构造函数可注入一个持有的原始取消 Future。

## 七、上一轮判断的更正（Web 双包装）
上一轮报告称：关闭原始管道先于取消。收尾可能早于底层取消。该判断过度。
Dart SDK 的 `_sendDone` 会等待取消 Future。所以仅凭 `unawaited` 关闭不能证明原始管道提前结算。
保留的部分：Web 路径此前把管道包装两层。`_startWebProcess` 先包一层，`_webPipe` 再包一层。
现已修正：`_startWebProcess` 返回原始管道。`_webPipe` 只包一层，并归属 Web 路径。
`settled` 等待原始订阅取消后再完成。这是有用的加固，不是因为早结算证据。

### 独立成立的缺陷：替换进程绕过收尾
`_OwnedJavaWebServer` 新增 `done`，覆盖退出、两条管道收尾、部署目录删除。
`_ownedServerResult` 先赋值 `done`，再把服务器登记入表。
替换启动改为无条件 `await owned.done`。
旧判断 `!owned.terminal` 会跳过“已终止但仍在抽干”的服务器。该服务器仍拥有部署树，因此会与清理重叠。
新增回归：持有的原始取消未结算时，收尾保持未完成。
保留注入参数 `webDrainWindow`，默认 2 秒。

## 八、两个机械修正确认
夹具修正：`_FakeServer` 在持有模式改用单订阅 `StreamController`。
广播控制器的 `onCancel` 返回 `void`，因此运行时直接丢掉返回的 Future。持有效果因此永远观察不到。
单订阅控制器的 `onCancel` 返回 `FutureOr<void>`，取消时会等待。普通假进程仍用广播。
编译修正：`_retryWebCleanup` 是静态方法，却调用了实例方法 `_removeOutput`。
`_removeOutput` 只用它的参数，不读任何实例状态。因此改为 `static Future<bool>`。
实例调用点全部保持有效。没有新增抽象。

## 九、未验证项
Java 17 编译、Spring Boot 与 javaee8 运行、HTTP 响应、OHOS 设备：全部 **UNRUN**。
下一道门是真实 SDK 许可。本轮不含推测性功能。