# Android Java request driver: hosted source receipt

Date: 2026-12-03. Source cutoff: `d27e9ad993f816486ffb67fb4094b2a0a0ef434e`.

**PASS: the production C++ request driver and Java helper passed their hosted
fixtures. Android extension packaging and Next-UID runtime acceptance remain
pending.** This receipt records source and GitHub-hosted log evidence. No build,
test, analyzer, linter, dependency installation or artifact download ran locally.

## Immutable runs and execution scope

Both runs are `Cloud checks`, event `pull_request`, attempt 1. Each run finished
with all three jobs successful: `Workflow and packaging contracts`,
`Flutter / tests` and `Flutter / analysis`.

| PR head source reference | Run | Source-contract job | Conclusion |
| --- | --- | --- | --- |
| [`971c6b07dcb462972c53e53528614a5c333f05eb`](https://github.com/azurekiln2333/qflistudio-java/commit/971c6b07dcb462972c53e53528614a5c333f05eb) | [47068885173](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47068885173) | [144122897671](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47068885173/job/144122897671) | success |
| [`d27e9ad993f816486ffb67fb4094b2a0a0ef434e`](https://github.com/azurekiln2333/qflistudio-java/commit/d27e9ad993f816486ffb67fb4094b2a0a0ef434e) | [47071935145](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47071935145) | [144133281437](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47071935145/job/144133281437) | success |

The source jobs checked out GitHub's PR merge revisions. Their checkout logs
report `f6161bb` merging `971c6b07...` and `a3393ec` merging `d27e9ad99...`, both
into base `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33`. The table names the PR
heads and their successful PR checks; it does not assert a separate branch-head
checkout. The linked source references make the reviewed code reproducible.

Commit `971c6b07...` introduced `driver.cpp`, `session.hpp`, the compile-guarded
host launcher, the driver fixtures and the workflow gate. The
[workflow at the source cutoff][workflow] compiles the actual production
`native/toolchain/android/driver.cpp` with C++17 and strict warnings. It separately
compiles `host_java_launcher.cpp` as a sibling named `libqfli_java.so`, with
`QFLI_HOSTED_TEST_BUILD` and an absolute hosted Java 17 executable compiled in.
The [host launcher][host-launcher] preserves the driver's arguments and execs
that executable. The production driver has no runtime launcher override.

This gate exercises the real request orchestration with a hosted JDK on Linux
x86_64. It supplies no Android-installed runtime, foreign app UID, API 29 device,
actual 16 KiB device profile or confirmed descendant-cleanup receipt.

## Observed fixture results

The source-job logs contain the following `Ran N tests` results. Every listed
suite passed. Asset staging was added by the second source reference.

| Suite | `971c6b07...` | `d27e9ad99...` | Scope |
| --- | ---: | ---: | --- |
| Native I/O | 9 | 9 | Descriptor paths, request ownership and file hashes |
| Child process | 10 | 10 | Startup, streams, exit, signal and timeout handling |
| Request protocol | 39 | 39 | Syntax, correlation, lease and semantic boundaries |
| Event writer | 15 | 15 | UTF-8 streams, event order and output budgets |
| Real Java helper | 19 | 19 | Real compilation and source-free class identity |
| Actual request driver | 16 | 16 | End-to-end native driver with hosted Java 17 |
| NDK selection / PIE inspection fixtures | 14 | 14 | Tool selection and ELF acceptance rules |
| Verified JDK staging / capability inventories | Not present | 24 | Repository-owned asset preparation fixtures |

The 14 NDK/PIE cases test selection and inspection logic. They are not a
two-ABI Android build receipt. The 24 inventory cases exercise Java-owned
fixtures. They do not establish integration with Core's shared canonical
generator. The hosted results remain attached to the runs above; this receipt
does not relocate artifacts or raw logs.

## Driver and helper contracts reviewed

The following source observations use the immutable driver unit at
`971c6b07...` and the asset unit at `d27e9ad99...`.

| Boundary | Source evidence and behavior |
| --- | --- |
| Admission | [`driver.cpp:216`][driver-admission] reads the owned request and validates the structural envelope and compiled-ABI lease before `accepted`. Pre-admission rejection writes the fixed diagnostic to stderr and exits 2. |
| Snapshot | [`driver.cpp:26`][driver-session] separates roots, checks cwd identity and inventories the complete project snapshot. It rechecks that inventory around child invocation. |
| Runtime selection | [`driver.cpp:119`][driver-runtime] reads finite stdin, selects the installed sibling `libqfli_java.so`, hashes `qfli-toolchain.jar`, creates separate home/tmp directories and checks the helper digest before invocation. |
| Environment | [`session.hpp:182`][session-environment] sets `JAVA_HOME` and `QFLI_JAVA_HOME` to `<assetsRoot>/jdk`, and `LD_LIBRARY_PATH` to the installed native directory. Only PATH and the listed Android bootstrap variables are inherited. |
| Asset layout | [`ci_java_toolchain_assets.py:808`][asset-layout] inventories the common helper and ABI-specific files under `jdk/`, with exact native link targets matching the runtime environment. |
| Compile-only | [`driver.cpp:164`][driver-compile] emits real `java-class` artifacts with actual sizes and SHA-256, then `done(0)`. A failed compilation returns `compile_failed` before user code runs. |
| Source-free execution | [`driver.cpp:184`][driver-class] obtains the helper-validated binary identity, strips its exact path suffix to derive a class root inside the snapshot, and adds only inventoried project `lib/` or `libs/` JARs. |
| Class identity | [`QfliToolchain.java:467`][class-identity] validates class magic/release, constant-pool `this_class`, Java binary identifiers, matching path suffix, public static main and the absence of trailing data. The `class-main` path validates the complete snapshot before opening the class. |
| Dependency confinement | The [Java helper][java-helper] rejects project JAR manifest `Class-Path` entries. Its helper fixtures cover external JAR references, snapshot symlinks and aggregate limits. |
| Failure terminal | [`driver.cpp:227`][driver-errors] translates semantic, output-limit, signal, I/O and internal failures into a correlated error terminal. The [event writer][events] reserves terminal capacity and prevents a second terminal. |

The reviewed bounds are explicit in [request.hpp][request], [io.hpp][io],
[events.hpp][events], the [driver][driver-runtime] and the [Java helper][java-helper].

| Input or output | Bound |
| --- | --- |
| Request | 64 KiB; mode 0600 under an owner-UID directory of mode 0700 |
| Complete project snapshot | 32 MiB, 4096 regular files |
| Relative entry/member path | 240 UTF-8 bytes, 64 components |
| Stdin | 1 MiB, finite EOF before user execution |
| Argv | 64 items, 16 KiB total, 4096 bytes per item |
| Timeout | 1000–120000 ms |
| Text and transport | 4096-byte text chunks; 128 KiB retained text; 64 KiB frame; 1 MiB serialized JSONL; 8192 events |
| Class artifacts | 64 files, 32 MiB total, typed `java-class`, ABI `none`, run mode `vm` |

## Concrete runtime regression evidence

The [16 actual-driver fixtures][driver-tests] include these observable cases:

- `test_source_free_prefixed_class_snapshot_loads_in_snapshot_sibling` stages
  only `complete/prefix/app/Entry.class` and `Sibling.class`. It asserts there
  is no `.java` in the snapshot, runs the prefixed entry and receives
  `SNAPSHOT_SIBLING`.
- `test_rejects_this_class_path_mismatch_before_execution` places
  `app/Main.class` bytes at `prefix/app/Wrong.class`. The driver emits
  correlated `bad_request` and no user stdout.
- `test_rejects_invalid_class_internal_name` changes constant-pool identity
  `app/Main` to `app/-ain`. The driver emits correlated `bad_request`.
- `test_rejects_traversal_entry_after_correlation` requests
  `../outside/Main.class`. It receives exactly two events and creates no home
  directory.
- `test_external_sibling_class_is_not_loaded_outside_project_snapshot` keeps
  Main in `run-root/app/` and Sibling only outside the snapshot. The program
  produces `NoClassDefFoundError`, exits with `done(1)` and never prints
  `EXTERNAL_LOADED`.
- Failed compilation never runs an otherwise valid entry or its static marker.
  Compile-only returns a real class file whose reported digest matches its
  bytes. UTF-8 argv, binary stdout/stderr, finite stdin and a nonzero user exit
  survive the complete driver path.
- Unsafe request parent/file modes and opposite or unsupported ABIs reject
  before acceptance. Escaped NUL in entry or argv rejects after correlation.
- An ordinary `System.exit(137)` produces `done(137)`. Actual SIGKILL produces
  `error(run_failed, 137)`. Timeout produces `error(timeout, 124)`.

The [19 helper fixtures][helper-tests] independently cover complete-source
compilation, source-free prefixed roots, `this_class` mismatch, unsafe binary
names, manifest classpaths, symlinks and aggregate snapshot byte/file limits.

The [24 asset fixtures][asset-tests] cover native hash/machine mismatches,
cross-run provenance, foreign ABIs, unsafe ZIP paths/links/hidden ELF, duplicate
and conflicting destinations, local-header corruption, CRC/encryption/trailing
bytes, exact JDK links, real PIE/alignment inspection, symlinked input/output
and limits enforced before writes.

The [process implementation][process] uses a close-on-exec startup pipe for
`prctl`, descriptor setup, cwd and exec failures. `startup_failed` and
`signalled` remain distinct from a numeric user exit. Children stay in Next's
supervised process group. Driver timeout and terminal output do not acknowledge
termination of the complete descendant tree.

## Pending integration and preserved history

| Gate | Receipt state |
| --- | --- |
| Core S3 | Shared canonical generator/API receipt pending. Java-owned inventory fixtures do not satisfy that shared integration gate. |
| Next UID | API 29 and actual 16 KiB runtime harnesses unavailable at this receipt cutoff. Foreign-UID launch and complete descendant cleanup remain unproved. |
| Extension packaging | Extension APK packaging acceptance remains pending. No extension APK member checksum or signing conclusion is recorded here. |
| Release classifier | Coordinator reports accepted classifier revision `3ae0f5b7` green. Its contract adapter from member names to safe paths/directories is still pending; the classifier pass does not supply that adapter. |
| Release payload identity | A raw CLI artifact digest is not `payloadSha256`. Candidate, gate and promotion still require the reviewed immutable payload record and common source/run/attempt binding. |
| Handoff | The main coordinator sent the source receipt to Next. That handoff contains no availability claim. |
| Historical scope | Baseline53 stays **FAILED**. ARMv7 stays deferred. |

The older [Application packages run 47057789689][old-package-run] has PR head
`7e0ecf79a00f1bbc36880658282776752b7e7478`. Its product Android
[job 144090038822][old-android-job] failed during Gradle classpath dependency
resolution. The failed log records Maven Central HTTP 429 `Too Many Requests`,
including Kotlin `2.0.21` dependencies. The job's actual source checkout was
`e107eb5c37470d0138cb15853280e973214cc9d1`; this is distinct from the PR head.
The targets, Windows, iOS, macOS, OHOS and Linux jobs all succeeded.

That failed product Android package remains a separate record. It establishes
neither a pass nor a failure for the pending extension APK packaging gate.

[workflow]: https://github.com/azurekiln2333/qflistudio-java/blob/d27e9ad993f816486ffb67fb4094b2a0a0ef434e/.github/workflows/cloud-checks.yml
[host-launcher]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/host_java_launcher.cpp
[driver-admission]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L216
[driver-session]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L26
[driver-runtime]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L119
[session-environment]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/session.hpp#L182
[asset-layout]: https://github.com/azurekiln2333/qflistudio-java/blob/d27e9ad993f816486ffb67fb4094b2a0a0ef434e/tools/ci_java_toolchain_assets.py#L808
[driver-compile]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L164
[driver-class]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L184
[class-identity]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/java/QfliToolchain.java#L467
[java-helper]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/java/QfliToolchain.java
[driver-errors]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/driver.cpp#L227
[request]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/request.hpp
[io]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/io.hpp
[events]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/events.hpp
[driver-tests]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/tools/ci_java_toolchain_driver_tests.py
[helper-tests]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/tools/ci_java_toolchain_jdk_tests.py
[asset-tests]: https://github.com/azurekiln2333/qflistudio-java/blob/d27e9ad993f816486ffb67fb4094b2a0a0ef434e/tools/ci_java_toolchain_assets_tests.py
[process]: https://github.com/azurekiln2333/qflistudio-java/blob/971c6b07dcb462972c53e53528614a5c333f05eb/native/toolchain/android/process.hpp
[old-package-run]: https://github.com/azurekiln2333/qflistudio-java/actions/runs/47057789689
[old-android-job]: https://github.com/azurekiln2333/qflistudio-java/actions/runs/47057789689/job/144090038822
