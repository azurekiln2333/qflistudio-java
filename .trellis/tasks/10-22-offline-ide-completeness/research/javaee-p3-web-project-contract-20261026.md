# p3 项目解码器契约（JavaEE 环境）

状态：已实现，2026-10-26。权威 schema 见 `javaee-environment-contract-20261026.md`。

## 归属

p3 独占 `lib/java_web_project.dart`、`lib/java_runner.dart` 与新增的运行器测试。
本契约不含 `main.dart`、核心库、SQL、兄弟应用与 p6 页面改动。

## 文件与入口

配置文件固定为 `.qfli-java-web.json`。
入口只有三个：`JavaWebProject.load`、`JavaWebProject.fromJson`、`toJson`。
`load` 无配置文件时返回 null。有配置文件但内容不合法时抛出 `JavaWebProjectException`。

```dart
static Future<JavaWebProject?> load(String projectPath)
static JavaWebProject fromJson(Object? json, {required String projectRoot})
Map<String, Object?> toJson()
```

普通 Java 项目没有该文件。它的运行路径与今天完全一致。

## schema

```json
{
  "schemaVersion": 1,
  "profile": "spring-boot",
  "mainClass": "example.Application",
  "port": 8080,
  "contextPath": "/",
  "webRoot": "src/main/webapp",
  "database": false
}
```

`profile` 只接受 `spring-boot` 与 `javaee8`。
`mainClass` 可省略。省略时按入口源文件推导入类名。
`port` 省略时为 8080。`contextPath` 省略时为 `/`。`webRoot` 省略时为 `src/main/webapp`。
`database` 省略时为 `false`。

## 不可变字段

`projectRoot`、`schemaVersion`、`profile`、`mainClass`、`port`、`contextPath`、`webRoot`、`database`。
类标注 `@immutable`，并实现 `==` 与 `hashCode`。

## 派生取值

- `localAddress`：`http://127.0.0.1:$port$contextPath`。它是配置地址，不是已验证地址。
- `packageName`：`mainClass` 的包部分。无主类时为空串。
- `mainSourceRoot`：`<项目>/src/main/java`。
- `resourcesRoot`：`<项目>/src/main/resources`。
- `webRootPath`：`webRoot` 在项目内的绝对路径。
- `databaseEnabled`：`database` 的命名别名。
- `usesJakartaNamespace`：`spring-boot` 为真。
- `usesJavaxNamespace`：`javaee8` 为真。
- `isLaunchReady`：已知画像都为真。它不代表容器包已就绪。
- `launchBlockedReason`：已知画像返回 null。容器包缺失由运行器报告。

## 拒绝码

每个拒绝都带稳定的 `code` 与一句 `message`。

| code | 触发条件 |
| --- | --- |
| `invalid-project-path` | 项目路径为空 |
| `invalid-config-entry` | 同名路径不是普通文件 |
| `unreadable-config` | 文件无法读取 |
| `malformed-json` | 内容不是合法 JSON |
| `config-not-object` | 根不是 JSON 对象 |
| `unsupported-schema-version` | `schemaVersion` 不是 1 |
| `unsupported-profile` | `profile` 不是两个已知值 |
| `invalid-main-class` | 类名不合法或含义不明确 |
| `invalid-port` | 端口不是 1 到 65535 的整数 |
| `invalid-context-path` | 不是斜杠开头的安全路径 |
| `invalid-web-root` | 不是项目内的相对路径 |
| `invalid-database` | `database` 不是 JSON 布尔值 |

## 检查规则

`mainClass` 按点号切段。每段必须是合法 Java 标识符，且不是关键字。
类名不得含空白、`/`、`\`、`:`、`;`。前后空格一律拒绝，不做静默修剪。
`port` 必须是整数。布尔值、字符串、小数一律拒绝。端口 0 拒绝，因为它是临时分配。
`contextPath` 必须以 `/` 开头。它不得含 `..`、`?`、`#`、空白与反斜杠。
`contextPath` 会折叠重复斜杠，并去掉末尾斜杠。根路径保持 `/`。
`webRoot` 会统一成 `/` 分隔。它必须是项目内相对路径，且必须落在项目内。
`database` 必须是 JSON 布尔值。`"true"`、`1`、`null` 一律拒绝。
猜测会静默改变 classpath。猜测也会改变启动时是否建数据源。

## 运行器接入

仅当 `load` 返回非 null 时进入 Web 运行路径。
Web 路径编译 `src/main/java`，排除 `src/test`、`target`、`build`、`out`。
资源侧把 `src/main/resources` 复制到临时部署目录，原文件不动。
classpath 由部署目录、项目 `lib` 与 `libs` 下的 JAR、以及 Boot 依赖包组成。
Boot 依赖包只对已选择加入的 Web 项目生效。普通运行不加载它。
启动参数固定为 `--server.address=127.0.0.1`、`--server.port=<port>`。
`--server.servlet.context-path` 总是显式传出，不因根路径而省略。
根路径时传空值，即 `--server.servlet.context-path=`。
省略会让项目自带的 `application.properties` 旧值生效。此时 UI 报根路径，服务却在旧路径。
服务只绑定回环地址。部署目录只在所属进程终止后清理。
同一项目重复运行时先停掉已持有的服务，再启动新的服务。

依赖组按项目的 `database` 取值向 p4 请求。
调用形式为 `materialiseProfile(profile, includeDatabase: <bool>)`。
默认请求 `includeDatabase: false`，因此只含健康检查的应用不接数据源。
运行器不注入任何自动配置排除项。用户的源码与自己 `lib`、`libs` 下的 JAR 优先保留。

## 启动前守门

启动前以独占方式绑定回环端口。绑定失败即拒绝启动，并报出端口号。
其他进程占用该端口时，本项目不会得到启动成功的结论。
同一项目的启动串行化。并发 Run 不会争抢停止旧进程的窗口。
等待时限可注入，默认 60 秒。超时则拒绝本次启动，不抢同一项目根。
拒绝者交出队列位置，尾节点保持未完成，直到前驱真正结束。
释放由前驱完成钩子运行，`finally` 不释放已退位的尾节点。
因此第三个调用者仍排在前驱之后，不会趁隙启动。

## 地址报告

先输出 `本地地址（配置）：<address>`。它只是配置。
收到回环响应且所属进程仍存活时，再输出 `本地地址（可响应）`。
该行不说成已验证。端口上任何进程都可能回答，所以措辞保持保守。
探测关闭重定向。重定向属于请求级参数，不属于客户端级。
一次探测的预算覆盖连接、响应头与整个响应体。

## 输出收尾

进程退出只停止就绪报告，不关闭输出流。
程序可能在管道送达前退出。此时关闭会丢掉最后几行。
输出流在底层管道结束时关闭。底层带 2 秒收尾窗口，窗口可注入。
Web 路径只包一层管道。原始管道由 `_startWebProcess` 直接返回。
抽干归 Web 路径所有。控制台路径不变，仍用 `_drainAfterExit`。
进程终止后等两条管道都收尾，再删除部署目录。
`settled` 等待原始订阅取消后再完成。
stdout 与 stderr 在启动时各订阅一次，不依赖外部监听者。
因此无人监听时也会抽干管道。收尾也不依赖监听者。
监听者取消只停止转发，不停止抽干。
每个服务器持有 `done`，覆盖退出、两条管道收尾、部署目录删除。
替换启动无条件等待旧服务器的 `done`。这包括已终止但仍在抽干的情况。
登记只在 `done` 存在后才发布，因此不会连接到未初始化的收尾。
删除失败不当作成功。失败路径记入 `pendingWebCleanup`。
`retryWebCleanup` 可重试删除。重试串行，成功后从集合删除。

## 命名空间隔离

classpath 不得同时含 javax Servlet 与 jakarta Servlet 的容器 API。
运行器读取 JAR 的归档条目名，不依据文件名推断。
`spring-boot` 与 `javaee8` 两条路径都会检查，两侧同时出现时拒绝启动。

## 容器包

`javaee8` 的容器包由 p4 提供。运行器读取 `JavaEePacks` 发布的包。
classpath 与能力标志都来自该包的哈希清单。运行器不从文件名推断能力。
容器启动源码与 argv 由 p5 的 `JavaeeContainerLauncher.plan` 生成。
运行器只负责进程、输出、取消与清理。
包缺失时按拒绝码报告，不伪造空包。

## 堆预算

Web 进程固定带 `-Xms16m`、`-Xmx256m`、`-XX:+UseSerialGC`。
这与编译策略一致。服务默认堆从机器推导。该默认值可能超出设备余量。

## 依赖包缓存位置

两个依赖包都解压到同一个缓存根。
缓存根为 `<JDK 临时目录>/qfli-javaee-packs`。
JDK 临时目录未知时才回退到平台临时目录。
移动运行时不能用平台临时目录。它常解析到不可写的 `/tmp`。
依赖提供方的签名带 `targetDirectory`，不得忽略该参数。
UI 列出包内容时只读元数据，不解压。

## 静态资源

Boot 只复制 `src/main/resources` 到部署目录的 `classes`。
`webRoot` 存在文件时，部署目录的 `webapp` 追加到静态位置。
`spring.web.resources.static-locations` 是替换而非追加，所以四个默认位置逐个重写。
`webRoot` 无文件时不传该参数，Boot 默认行为不变。
Boot 不声明 JSP 能力。以下位置含 `.jsp`、`.jspx` 或 `.jspf` 时直接拒绝。
位置包括自定义 `webRoot` 与 `src/main/resources` 下的四个默认静态目录。
四个默认目录为 `META-INF/resources`、`resources`、`static`、`public`。
拒绝原因：Boot 无 Jasper，静态处理器会把 JSP 原文当文件公开。
`src/main/resources` 与 `webRoot` 的物理路径必须落在项目内。
主源码树的物理路径也必须落在项目内。该检查在收集源码之前运行。
顶层目录若是符号链接并指向项目外，则拒绝。不得编译外部源码。

## 未声明的能力

本契约不声称 Boot3 或 Tomcat9 等价于完整 Java EE 平台认证。
本契约不涉及数据库本身。数据库由 qflisql 外部提供。
以上均为源码结论。编译、运行与设备验证仍为 UNRUN。

## 验收测试

真实 JVM 与 HTTP 验收文件为 `test/java_web_http_test.dart`。该文件由原生代理编写。
p3 不生成、不修改、不重复该文件。
它默认跳过。用 `QFLI_JAVAEE_HTTP_TESTS=1` 启用后运行。
它不注入编译器、进程或探测。它覆盖 Boot 的 JSON、表单、资源与 Spring 静态位置。
它也会覆盖真实的 `javaee8` Servlet、JSP、JSTL、静态资源、停止、重启与端口冲突。
它需要主机 JDK 17 或更新。宿主机测试不计入设备结论。

p3 自己的测试为 `test/java_web_project_test.dart` 与 `test/java_web_runner_test.dart`。
它们全部注入编译器、进程、依赖包与端口检查，不启动 JVM。
它们验证有限堆标志、端口守门、启动串行化与地址措辞。

## p6 对接

p6 直接 `import 'package:qfli_java/java_web_project.dart'`。
页面读取 `load` 的返回对象，或捕获 `JavaWebProjectException` 的 `code` 与 `message`。
页面不得重复实现解码，也不得自行推导默认值。
