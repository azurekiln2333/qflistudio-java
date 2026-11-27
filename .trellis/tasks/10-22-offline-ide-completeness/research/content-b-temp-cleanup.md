# Temp-file cleanup evidence — content batch B (topics 161-220)

Scope: confirm that no Java program in
`qfli_studio_core/tool/java_content/java_topics_io_time.dart` accumulates
files in the OS temp directory, and that topic 172 (memory-mapped read) really
deletes its mapped file.

## Change summary

| Topic | Before | After |
| --- | --- | --- |
| 161, 162, 163, 166, 167, 168, 169, 220 | explicit `Files.delete(...)` tail (skipped on exception) | `try { ... } finally { cleanup(dir); }` |
| 164 (`qfli-walk-`), 165 (`qfli-visit-`) | leaked the whole temp tree | `try/finally` + `cleanup(dir)` |
| 172 (`qfli-mmap-`) | mapped file intentionally left behind | mapping scoped to a helper, `System.gc()` after it returns, `DELETE_ON_CLOSE` on the channel, `cleanup(dir)` in `finally` |

Shared helper injected per program (no new dependencies, `java.base` only):

```java
static void cleanup(Path root) {
    try (Stream<Path> walk = Files.walk(root)) {
        walk.sorted(Comparator.reverseOrder()).forEach(Main::deleteIfPossible);
    } catch (IOException error) {
        root.toFile().deleteOnExit();
    }
}

static void deleteIfPossible(Path path) {
    try {
        Files.deleteIfExists(path);
    } catch (IOException error) {
        path.toFile().deleteOnExit();
    }
}
```

Printed output is unchanged for all 60 topics: the `output:` blocks contain no
path, timestamp or delete-result values, so cleanup is invisible to the lesson.

### Why topic 172 needs more than `DELETE_ON_CLOSE`

`DELETE_ON_CLOSE` relies on POSIX unlink semantics: on Linux/OHOS the directory
entry disappears at `open`, so the file cannot accumulate even while mapped. On
Windows the file is only removed when the last handle closes, and a live
`MappedByteBuffer` keeps a section open, so both the file and its parent
directory survive — measured directly:

| Variant (Windows, JDK 25 running `--release 17` bytecode) | file deleted | dir deleted | leftovers after JVM exit |
| --- | --- | --- | --- |
| `DELETE_ON_CLOSE` only, mapping inside the `try` | no | no | +1 per run |
| `deleteOnExit` on dir, mapping inside the `try` | no | no | +1 per run |
| `sun.misc.Unsafe.invokeCleaner` (reflection) | yes | yes | 0, but JDK 24+ prints 3 deprecation WARNINGs to stderr |
| mapping scoped to a helper + one `System.gc()` | yes | yes | 0 |

Chosen: helper scope + `System.gc()` + `DELETE_ON_CLOSE` + `deleteOnExit`
fallback. It is warning-free, needs no reflection, and degrades gracefully: if a
future VM does not unmap on GC, `deleteOnExit` still registers the file and the
program prints nothing about it.

## Commands and results

```bash
# 1. static checks + emit one Main.java per topic
dart run .trellis/tasks/10-22-offline-ide-completeness/research/verify_io_time_topics.dart \
  --emit .trellis/tasks/10-22-offline-ide-completeness/research/io-time-emit
# topics=60 uniqueIds=60 uniqueTitles=60 uniqueBodies=60 baseline=100
# idOverlap=0 titleOverlap=0 codeOverlap=0 ... problems=0

# 2. compile + run on real JDK 17 (WSL qfli-java-build)
wsl -d qfli-java-build bash .../run_j17_io_time.sh .../io-time-emit .../content-b-jdk17-results.tsv
# toolchain: javac 17.0.20.1 / openjdk version "17.0.20.1" 2026-08-18
# pass=60 fail=0

# 3. locale/timezone matrix (en_US/UTC, zh_CN/Asia-Shanghai, tr_TR/Pacific-Kiritimati, ja_JP/Europe-Berlin)
wsl -d qfli-java-build bash .../run_j17_io_time_locale_matrix.sh .../io-time-emit
# variants=4 pass=60 fail=0

# 4. leftovers in the JVM temp dir after the sweeps
wsl -d qfli-java-build bash .../check_no_temp_leftovers.sh
# demo/atomic/copy/walk/visit/mismatch/lines/buffer/raf/mmap/store -> leftovers=0
# RESULT: no leftovers from batch B programs
```

Windows cross-check (host JDK 25, `javac --release 17`): each of the 11
temp-using topics (161-169, 172, 220) was run twice and the count of
`%TEMP%\qfli-*` directories was compared before/after.

```
 161 demo      before=0  after=0  OK
 162 atomic    before=0  after=0  OK
 163 copy      before=0  after=0  OK
 164 walk      before=14 after=14 OK
 165 visit     before=14 after=14 OK
 166 mismatch  before=0  after=0  OK
 167 lines     before=0  after=0  OK
 168 buffer    before=0  after=0  OK
 169 raf       before=0  after=0  OK
 172 mmap      before=18 after=18 OK
 220 store     before=0  after=0  OK
```

(The non-zero `before` counts are stale directories from the earlier
`DELETE_ON_CLOSE`-only probes; they were removed afterwards. The important
signal is `before == after`.)

## Reproduce

```bash
dart run .../verify_io_time_topics.dart --emit .../io-time-emit
wsl -d qfli-java-build bash .../run_j17_io_time.sh .../io-time-emit .../content-b-jdk17-results.tsv
wsl -d qfli-java-build bash .../run_j17_io_time_locale_matrix.sh .../io-time-emit
wsl -d qfli-java-build bash .../check_no_temp_leftovers.sh
```
