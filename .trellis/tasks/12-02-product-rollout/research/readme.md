# README facts and preservation

Date: 2026-12-02
Task: `.trellis/tasks/12-02-product-rollout`

## Product identity and source facts

- The app title is `QFLIJVMX`. `lib/main.dart` sets it through
  `StudioProductCatalog.jvmx`, Android declares `android:label="QFLIJVMX"`,
  and the HarmonyOS app string is `QFLIJVMX`.
- `lib/main.dart` creates a Java-only offline profile with Java templates,
  compiler diagnostics, a debugger, Java tools and built-in terminal commands.
- `lib/java_runner.dart` compiles project Java source, reads `input.txt`, and
  runs `javac` and `java` commands. `lib/java_diagnostics.dart` supports
  diagnostics on editor buffers.
- `lib/java_debugger_page.dart` implements the local debugger. The Java tool
  pages inspect class files and JAR files, convert text and numbers, and create
  Java classes from JSON.
- `android/app/build.gradle.kts` limits packaged Android ABIs to `arm64-v8a`
  and `x86_64`. The user approved these two Android architectures on
  2026-12-02. Do not list ARMv7 as current support.
- Desktop execution uses a host JDK. Mobile packages use the native OpenJDK
  runtime described in `native/openjdk/README.md`.
- Android's main manifest has no INTERNET permission. HarmonyOS declares
  INTERNET and READ_PASTEBOARD permissions in
  `ohos/entry/src/main/module.json5`.
- User READMEs do not use screenshots. The repository provides app icons.

## Release evidence

On 2026-12-02, `gh release view native-build-inputs-v1 --repo
azurekiln2333/qflistudio-java --json name,tagName,isPrerelease,assets,url,publishedAt`
reported one prerelease, published 2026-11-16. Its assets were
`native-build-sources-v1.tar.gz`, `native-build-dependencies-v1.tar.gz`,
`input-provenance.json`, and `SHA256SUMS`. The release did not contain app
installers. Keep this statement dated and check GitHub release metadata before
making later release claims.

## Development information moved

The previous English, Simplified Chinese, and Traditional Chinese README files
all contain the developer sections below. `docs/development.md` retains their
technical facts and acceptance records in English. Their translations carried
the same facts; they are not repeated as archived copies.

| Previous section | Preserved information |
| --- | --- |
| Features | Templates, source collection, JAR paths, standard input, diagnostics, debugger, tools and offline behavior |
| Repository layout and setup | Shared-core path dependency, Dart SDK pin, native patch paths and cloud-only policy |
| Desktop and mobile JDK | JDK lookup order, JDK 17 bytecode target, OpenJDK 17.0.20, Android HotSpot, HarmonyOS Zero and ABI matching |
| Multiple sources, JARs and input | Recursive scan rules, entry-class selection, 60-second timeout and 512 KiB output limit |
| Checks, tests and cloud delivery | Historical test results, workflow and artifact policy, signing states and six-platform proposal |
| Java EE environment | Runtime profiles, local binding, disabled database dependencies and JDBC state |
| Verification and pending items | Dated host/device results, ARM64 and API 28 coverage, and historical acceptance items |
| License | GPL v3.0 and third-party notices |

The original README snapshot is commit `e38420d`, dated 2026-11-27. It listed
three Android ABIs and recorded missing `armeabi-v7a` native inputs. The
development document labels that package proposal and the associated pending
items as historical. Current product scope lists `arm64-v8a` and `x86_64`.

The current prerelease predates that README snapshot. Its source/dependency
archives are not application installers. No installer is described as
currently published.

## Validation boundary

Do not run local content lint, builds, tests or validation harnesses. GitHub
Actions checks only `docs/README.zh-CN.md` and `docs/README.zh-TW.md` with the
Chinese-smooth linter mode. English `README.md` is excluded from Chinese lint.
Review translated facts and relative links manually. The localization guide
records the hosted command and required source-checker option.
