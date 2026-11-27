# Java EE 8 (`javaee8`) container launcher contract

Status: proposed by p5, 2026-10-26. This is the follow-up contract that
`javaee-environment-contract-20261026.md` explicitly reserved: "A separate
`javaee8` Servlet/JSP profile is required before claiming legacy javax support.
Its exact deployment/launcher API is a follow-up contract, not an inferred
capability of the Boot pack."

Nothing here is executed. Every Java and HTTP statement below is a source
reading and stays unverified until a fresh named host/device grant runs it.

## Scope of this contract

| Item | Owner |
| --- | --- |
| `lib/javaee_container_launcher.dart`, `test/javaee_container_launcher_test.dart` | p5 (this contract) |
| Process start, live stdout/stderr, exit code, Stop/cancel | p3 (`java_runner.dart`) |
| Tomcat 9 javax pack, JSP/JSTL/ECJ jars, locks and preparation | p4 |
| `JavaWebProfile`/`JavaWebPack`/`JavaWebConfigSnapshot` vocabulary, page, scaffolds | p6 |
| `JavaWebProject` decoder (`lib/java_web_project.dart`) | p3 |
| Database runtime, data, SQL product | SQL owner (deferred, see the appendix) |

This launcher never starts a process. It produces a launch plan and the Java
source for the container. p3's runner owns execution, cancellation and the
bounded lifetime.

## Verified current state (source inspection, no execution)

- `assets/javaee8/` now holds the nine-jar javax pack (Tomcat 9.0.123 embed
  core/el/jasper plus the annotations API, ecj 3.46.100, the Servlet 4.0.1 and
  JSP 2.3.3 APIs, JSTL 1.2.5 and its 1.2.2 API). All nine SHA-256 values match
  `manifest.hashed.json`.
- `pubspec.yaml` declares only `assets/spring_boot/3.5.16/`. It does **not**
  declare `assets/javaee8/`, so the pack is on disk but not bundled. See the
  closure review below.
- p6 declares the javaee8 profile and pack search directories,
  `javaWebPackDirectories` now includes `assets/javaee8`.
- p3's `lib/java_web_project.dart` now exists. This launcher imports it and
  takes a decoded `JavaWebProject` as its only project input.
- This module does not read p6's `java_web_templates.dart`, does not reference
  `JavaWebConfigSnapshot`, `JavaWebPack` or `JavaWebNamespace`, and does not
  parse JAR file names. p6 owns projection only.

## Public API (corrected per root review)

Root accepted the deployment recipe and required one correction: the project
input is p3's `JavaWebProject`, not p6's `JavaWebConfigSnapshot`, and the pack
arrives as verified paths plus explicit metadata rather than as file names to
sniff. The implemented API is:

```dart
import 'java_web_project.dart';

class JavaeeContainerPack {
  const JavaeeContainerPack({
    required this.classpath,        // verified JAR paths, container first
    this.jspSupported = false,      // explicit, declared by p4
    this.jstlSupported = false,
    this.annotationScanning = false,
    this.containerVersion,
  });
  static const JavaeeContainerPack absent;
  bool get isPresent;
  List<String> get missingComponents;
}

abstract final class JavaeeContainerLauncher {
  static const String profileWireName = JavaWebProject.profileJavaee8;
  static const String mainClass = 'qfli.javaee.QfliTomcat9Main';
  static const String sourceFileName = 'QfliTomcat9Main.java';
  static const String sourceRelativeDirectory = 'qfli/javaee';
  static const String loopbackAddress = '127.0.0.1';

  static JavaeeContainerLaunchPlan plan({
    required JavaWebProject config,
    required JavaeeContainerPack pack,
    required String workDirectory,
    List<String> classDirectories = const <String>[],
    List<String> projectJars = const <String>[],
    bool requiresJsp = false,
    String documentDirectoryName = 'webapp',
  });

  static String launcherSource();
}
```

There is one project type and one pack type. There is no second config model,
no projection type and no capability flag derived from a file name.

`JavaeeContainerLaunchPlan` reports `mainClass`, `sourceFileName`, `sourcePath`,
`source`, `arguments`, `classpath`, `workDirectory`, `baseDirectory`,
`contextPath`, `port`, `jspEnabled`, `jstlEnabled`, `assembly` and
`readinessUrl`. `JavaeeContainerAssembly` reports `documentBase`, `webSource`,
`resourcesSource`, `classesDestination`, `libraryDestination`,
`classDirectories` and `libraryJars`, so the caller knows exactly what to lay
out without this module touching the file system.

`webSource` and `resourcesSource` are forwarded from `config.webRootPath` and
`config.resourcesRoot`. This module never re-derives a project layout.

Capabilities come from the pack's declared flags. `jspEnabled` is
`pack.jspSupported`. `jstlEnabled` is `pack.jspSupported && pack.jstlSupported`,
so JSTL is never claimed when the JSP engine itself is absent.

`readinessUrl` is a *configured* address. It is not proof of readiness. Only an
actual HTTP response is, and that check belongs to p3/p6.

## Main class, arguments and readiness

Main class: `qfli.javaee.QfliTomcat9Main`, generated into
`<workDirectory>/qfli/javaee/QfliTomcat9Main.java` so the file matches its
package, and compiled by p3's runner with
`--release 17 -proc:none -encoding UTF-8` and the bundle on the classpath.

Arguments, positional and never shell-quoted because they are passed as argv:

| # | Meaning |
| --- | --- |
| 0 | base directory: unique, writable work root for `setBaseDir` and `work/` |
| 1 | exploded document base: the prepared deployment directory |
| 2 | context path, `/` or a normalized slash-prefixed path. `/` is normalized to `""` inside the source |
| 3 | port, 1-65535 |
| 4 | `true` when JSP is enabled, else `false` |
| 5..n | extra `WEB-INF/classes` directories, mounted as pre-resources |

Classpath order: the bundle's verified paths in the order p4 supplied them,
then the project JARs, then the compiled class directories. Duplicates are
dropped and nothing is reordered. `javax` and `jakarta` never share this
classpath, which the profile check enforces.

## Container recipe (reviewer-fixed)

`addWebapp(contextPath, explodedDocBase)` is mandatory. A bare `addContext`
would skip `WEB-INF/web.xml`, annotation scanning and the default and JSP
servlet initialization, so it is refused. The prepared exploded docBase holds:

- the selected web resources from `webRoot`,
- `WEB-INF/web.xml` from the project when present,
- `WEB-INF/classes`: compiled main classes and `src/main/resources`,
- `WEB-INF/lib`: the project application JARs.

The only context is that docBase. The launcher never calls `addContext` and
never creates an empty `webapps/ROOT`, so the root context is internally empty
apart from the selected deployment.

The connector is created explicitly before `start()`, so Tomcat cannot create a
default one that binds every interface:

```java
// Tomcat names the root context with the empty string. A literal "/" asks for
// a context named "/", which Tomcat refuses.
String rawContextPath = args[2];
String contextPath = "/".equals(rawContextPath) ? "" : rawContextPath;

Tomcat tomcat = new Tomcat();
tomcat.setBaseDir(baseDir);
Connector connector = new Connector("HTTP/1.1");
connector.setPort(port);
connector.setProperty("address", "127.0.0.1");   // loopback only
tomcat.setConnector(connector);
Context context = tomcat.addWebapp(contextPath, docBase);
WebResourceRoot resources = new StandardRoot(context);
resources.addPreResources(new DirResourceSet(
    resources, "/WEB-INF/classes", extraClassesDir, "/"));
context.setResources(resources);

Runtime.getRuntime().addShutdownHook(
    new Thread(() -> shutdown(tomcat), "qfli-javaee8-shutdown"));
try {
    tomcat.start();
    if (!context.getState().isAvailable()) {
        throw new IllegalStateException(
            "context did not become available: " + context.getStateName());
    }
    tomcat.getServer().await();
} finally {
    shutdown(tomcat);        // tomcat.stop() then tomcat.destroy()
}
```

Three lifecycle clauses follow from root review:

- **Root context.** `addWebapp` receives the normalized path, so `/` becomes
  `""`, the form Tomcat uses for the root context. A literal `/` would ask for
  a context named `/`.
- **Availability.** After `start()`, the source checks
  `context.getState().isAvailable()`. The port can be listening while the web
  application failed to start, so a started server is not reported as usable
  until its own context is available. When it is not, the source throws.
- **Shutdown.** A shutdown hook plus a `finally` call `stop()` and then
  `destroy()`, so a normal exit and a failed start both release the listener.
  The source never leaves an invalid context falsely alive.

Usable state stays p3's call. The source prints
`qfli-javaee8-contextState=<state>`, not a readiness assertion of its own.

No `ContextConfig` is added and no `defaultWebXml` is overridden. `addWebapp`
already installs a `ContextConfig` with `Tomcat.DefaultWebXmlListener`, which is
what initialises the default servlet, the JSP servlet and its `*.jsp` mapping.
Overriding `defaultWebXml` with `NO_DEFAULT_XML`, or adding a second
`ContextConfig`, would remove exactly the initialisation this profile needs.

The source also rejects an out-of-range port and a docBase that is not a
directory before Tomcat starts. Unit tests assert the literal `127.0.0.1`, the
`setProperty("address", ...)` call, that `addWebapp` is present, that
`addContext` is absent, and that the connector lines precede `tomcat.start()`,
so none of these guarantees can be dropped silently.

## Capability truth table

Capabilities are declared by the bundle. Nothing is inferred from a file name.

| Declared bundle state | Result |
| --- | --- |
| empty classpath | refused: `packMissing`, missing "Tomcat 9 容器" |
| container only, `jspSupported=false` | planned, `jspEnabled=false`, missing "JSP 引擎" and "JSTL 实现" |
| `jspSupported=true`, `jstlSupported=true` | planned, `jspEnabled=true`, `jstlEnabled=true` |
| `jspSupported=false` but `requiresJsp=true` | refused: `jspMissing` |
| `jstlSupported=true` with `jspSupported=false` | planned, `jspEnabled=false`, `jstlEnabled=false` |
| profile is not `javaee8` | refused: `profile` |

`jspEnabled=true` means "the bundle declares JSP support". It is not a claim
that a JSP page renders.

## Name-based detection removed from this module

An earlier draft of this launcher matched JAR file names such as
`tomcat-embed-core` to decide capabilities. Root rejected that, and the
implemented module no longer parses any file name. The bundle declares its
capabilities. The launcher trusts the declaration and reports it verbatim.

Two consequences live outside this file:

1. p6's `JavaWebPack.javaee8` is `has(['javax.servlet'])`, which matches only a
   JAR whose *file name* contains `javax.servlet`. A genuine Tomcat 9 pack is
   named `tomcat-embed-core-9.0.x.jar` and friends, so `pack.javaee8` stays
   `false` even for a complete pack. p6 may widen that needle, or p4 may ship
   `javax.servlet-api-4.0.1.jar`. Either way it is a presentation concern and
   this module does not depend on it.
2. p3's `JavaWebProject.isLaunchReady` returns false for `javaee8` and
   `launchBlockedReason` returns "profile javaee8 的容器启动器尚未发布，暂时无法启动。"
   That sentence was true before this module existed. p3 now owns flipping it
   for `javaee8`, and that is the only place the "not launchable yet" claim
   should change. This module does not edit p3's file.

## Closure review of the pack (read-only, 2026-10-26)

Checked by reading the JARs as ZIP containers, with no JVM and no execution.

Clean, verified:

- The two API JARs are `scope: compile` and `_selectRuntime` drops compile
  entries, so `javax.servlet-api-4.0.1.jar` and `javax.servlet.jsp-api-2.3.3.jar`
  never reach the run classpath. The 83 duplicate classes between
  `javax.servlet-api` and `tomcat-embed-core`, and the 47 between
  `javax.servlet.jsp-api` and `tomcat-embed-jasper`, are therefore not a
  live defect.
- The JSTL implementation JAR carries no `javax/servlet/jsp/jstl` class, so the
  API and implementation split is clean and both are needed at runtime.
- Its 1501 `com/oracle/wls/shaded/**` classes are relocated Xalan and XSLTC.
  `Ignore-Package` names exactly `org.apache.xpath`, `org.apache.xalan.res`,
  `org.apache.xml.utils`, `org.apache.xpath.jaxp` and `org.apache.xpath.objects`,
  so nothing is left unshaded. The only two tag classes that bind the shaded
  copy (`JSTLXPathFactory`, `JSTLXPathImpl`) live inside the same JAR, and the
  standard XML tag classes carry no unshaded reference.
- The JAR has no `META-INF/services`, so it cannot hijack global JAXP
  `XPathFactory` or `TransformerFactory` discovery.
- Identity is authoritative: `META-INF/maven/org.glassfish.web/javax.servlet.jsp.jstl`
  reports `org.glassfish.web:javax.servlet.jsp.jstl:1.2.5`, matching the
  manifest `mavenPath` and its hash. `javax.servlet.jsp.jstl-api-1.2.2.jar`
  reports `javax.servlet.jsp.jstl:javax.servlet.jsp.jstl-api:1.2.2`.
- Fifteen TLDs, all with distinct URIs. No duplicate URI and no API descriptor.
- Every entry declares `namespace: javax.servlet`. No Jakarta JAR is present.

Blocking:

1. `pubspec.yaml` does not declare `assets/javaee8/`. `JavaEePacks.files` reads
   `assets/javaee8/manifest.hashed.json` through `rootBundle`, so at run time the
   pack is unreachable and the runner refuses with "容器包不可用".
2. The hashed manifest records only the roles `jsp` and `servlet`. Both JSTL JARs
   carry `role: jsp`, so p3 computes `jstlSupported` as false even though JSTL
   1.2.5 and its API are present and on the run classpath. The launcher then
   reports `jstlEnabled=false` and lists JSTL as missing. The launcher is
   correct. The metadata is incomplete.

Smaller:

- `assets/javaee8/licenses/` holds seven directories for nine JARs.
  `javax.servlet.jsp-api-2.3.3.jar` and `javax.servlet.jsp.jstl-1.2.5.jar` have
  none, though both are CDDL/GPL. The current hashed manifest also no longer
  records `licenseFiles`.
- Classes in the JSTL JAR are class file majors 45, 47 and 49, from the shaded
  Xalan. They are reachable only through the XML and XPath tags. Whether the
  runtime loads them is unproven until a first real run.

## p3 handshake: closed in code

The four questions are answered by p3's current `lib/java_runner.dart`, so no
reply is outstanding:

1. `_runJavaee8` calls `JavaeeContainerLauncher.plan` and runs `plan.mainClass`
   with `plan.arguments` and `plan.classpath`.
2. The runner writes `plan.source` to `plan.sourcePath` and copies the assembly.
3. It compiles with an explicit `-classpath plan.classpath`.
4. `_ownedServerResult` owns the process, the port check and the cancellation.

## p4 pack requirements

`assets/javaee/` or `native/javaee/libs/`, declared in `pubspec.yaml`, with a
manifest in the style of `assets/spring_boot/3.5.16/manifest.json`:

- `tomcat-embed-core-9.0.x.jar` (required, javax Servlet 4.0 container)
- `tomcat-embed-el-9.0.x.jar` (EL, needed by Jasper)
- `tomcat-embed-jasper-9.0.x.jar` (JSP)
- `tomcat-annotations-api-9.0.x.jar` (annotation scanning and `web.xml`)
- `ecj-x.y.z.jar` (JSP compiler)
- `jstl-1.2.jar` (JSTL, javax namespace)
- optional `javax.servlet-api-4.0.1.jar` for compilation

Spring 5 is not required and must not be added. Boot 3.5.16 jars must never
appear here, and these jars must never appear on a spring-boot classpath.

Root has granted p4 pure HTTP acquisition only. Workers still get no SDK, JVM,
Flutter or device execution, so this pack stays a packaging deliverable whose
runtime behaviour is unproven until a fresh named grant.

## Deferred: SQL connection model

Deferred by root until the SQL owner publishes a contract. Verified read-only
facts are recorded so no later step re-derives them:

- `LocalMySqlRuntime` launches a bundled Oracle MySQL 8.x `mysqld` with
  `--skip-networking`, over a Unix socket (Windows: `--named-pipe`), inside a
  private temporary directory. There is no TCP listener.
- Access goes through a native bridge (`libqfli_mysql_bridge.so` /
  `qfli_mysql_bridge.dll`, `qfli_mysql_invoke`) that receives the socket path
  and the password.
- The root password is random 32-byte hex, written to `initialized.json` with
  mode 0600, and applied through `--init-file`. No credential is invented here.
- On OHOS, `QfliMysqlRuntime.ets` uses `<filesDir>/mysql/mysql.sock` through
  `libqfli_mysql.so`, ships a MySQL 8.4.6 rawfile bundle, and runs the server
  as an API26 native child process.
- Consequence: JDBC over TCP cannot reach this runtime, because there is no
  TCP listener. A socket-based Connector/J socket factory, and a credential
  channel, would both need the SQL owner's published contract first.

## Not claimed

No JSP rendering, no HTTP response, no container start, no OHOS behaviour and
no JDBC connectivity is claimed by this contract. Those need a fresh grant.

## Reproducible source check (no Dart, no JVM)

Because no worker may run Dart here, the generated Java was checked as text.
Extract the `r'''` block from `lib/javaee_container_launcher.dart` and confirm,
in order: `tomcat.addWebapp(` present and `addContext(` absent,
`String LOOPBACK = "127.0.0.1"` present, `setProperty("address", LOOPBACK)`
present, `new Connector` before `tomcat.addWebapp(`, the address bind before
`tomcat.start()`, `getServer().await()` after `tomcat.start()`,
`NO_DEFAULT_XML` and `new ContextConfig` absent, `0.0.0.0` absent,
`"/WEB-INF/classes"` present, the port and docBase guards present, the package
declaration present, and the Java braces balanced. Every one of those checks
held on 2026-10-26, and again after the root-mandated API correction. This is a
text check, not a compile.
