# Java content batch B — topics 161..220

Author: content author B (exclusive module). Task:
`.trellis/tasks/10-22-offline-ide-completeness` (goal R3: add well over 100
useful, actually-tested Java examples on top of the original 100).

Scope of this batch: **bounded local sandbox work** — temp files, byte buffers,
charsets, regex, `java.time`, math, serialization and pure-JDK crypto. No
network, no GUI, no third-party library, no package download.

## Scope and ownership

| Item | Value |
| --- | --- |
| New file (only product file written) | `qfli_studio_core/tool/java_content/java_topics_io_time.dart` |
| Exported symbol | `const List<JavaTopic> javaIoTimeTopics` |
| Topic ids | 161..220 (60 topics, contiguous, no gaps) |
| Import dependency | `java_topic.dart` only (data-only module, no `dart:io`) |
| Not touched | aggregator `java_topics.dart`, `generate_java_content.dart`, `verify_java_content.dart`, `outline.dart`, assets, tests, other language payloads, other authors' modules |

`java_topics_language.dart` (batch C, ids 221..280) is owned by another author
and is not referenced or modified here. No id or title is duplicated across
`java_topics.dart` (1..100), this module (161..220) and batch C (221..280).

## Topic map

Sandbox filesystem and text I/O (161..169)

| Id | Title | Focus |
| --- | --- | --- |
| 161 | 临时目录与临时文件 | `createTempDirectory`/`createTempFile`, explicit UTF-8, cleanup |
| 162 | 原子替换写文件 | staging file + `ATOMIC_MOVE` + `REPLACE_EXISTING` |
| 163 | 复制文件与保留属性 | `copy`, `COPY_ATTRIBUTES`, `mismatch` |
| 164 | Files.walk 遍历目录树 | lazy Stream, `relativize`, `sorted`, close handle |
| 165 | walkFileTree 与访问者模式 | `SimpleFileVisitor`, `FileVisitResult`, size attrs |
| 166 | 用 mismatch 定位第一处差异 | `-1` vs index vs shorter length |
| 167 | 按行读取与行号输出 | `readAllLines`, blank lines, stream filter |
| 168 | 缓冲流分块复制 | `read` return value, `write(buf,0,n)` |
| 169 | RandomAccessFile 定位读写 | fixed layout header + `seek` + `readFully` |

Byte buffers and binary encoding (170..175)

| Id | Title | Focus |
| --- | --- | --- |
| 170 | ByteBuffer 的四个基本量 | position/limit/capacity, flip/compact/clear |
| 171 | ByteBuffer 视图与字节序 | `order`, `asIntBuffer` sharing bytes |
| 172 | 内存映射文件读取 | `FileChannel.map`, READ_ONLY, why delete fails |
| 173 | DataOutputStream 写二进制协议 | `writeUTF`, exact 24-byte layout |
| 174 | 解析自定义二进制记录 | length prefix + sentinel, `readUnsignedByte` |
| 175 | 手写大小端转换 | shifts/masks, `reverseBytes`, `& 0xFF` |

Charsets and text encodings (176..182)

| Id | Title | Focus |
| --- | --- | --- |
| 176 | Charset 与严格解码 | REPORT vs REPLACE, `CharacterCodingException` |
| 177 | UTF-8 BOM 的识别与剥离 | EF BB BF, U+FEFF, decode-before-strip |
| 178 | 乱码是怎么产生的 | reversible wrong-charset vs lossy `?` |
| 179 | 手写百分号编码 | RFC 3986 unreserved set, UTF-8 bytes first |
| 180 | Base64 编解码 | padding rules, strict decoder |
| 181 | 手写十六进制编解码 | nibble split, odd length, `Character.digit` |
| 182 | Base64 的三种变体 | standard / URL-safe / withoutPadding |

Checksums and digests (183..186)

| Id | Title | Focus |
| --- | --- | --- |
| 183 | CRC32 校验和 | `cbf43926` vector, incremental update |
| 184 | Adler32 与 CRC32 的取舍 | `091e01de` vector, empty = 1, reset |
| 185 | MessageDigest 摘要 | SHA-256/SHA-1 vectors, digest resets |
| 186 | HMAC-SHA256 消息认证 | RFC 4231 vector, key/data sensitivity |

Symmetric crypto and key material (187..191)

| Id | Title | Focus |
| --- | --- | --- |
| 187 | AES-GCM 认证加密 | fixed key/IV, 16-byte tag, tamper rejected |
| 188 | SecureRandom 生成密钥材料 | salt, `nextLong(bound)` (Java 16+/17 API) |
| 189 | PBKDF2 口令派生 | `PBEKeySpec`, salt & iteration sensitivity |
| 190 | 常量时间比较 | XOR accumulate vs `MessageDigest.isEqual` |
| 191 | 重复密钥 XOR 为什么不能用 | keystream reuse, pattern leak |

Compression and serialization (192..200)

| Id | Title | Focus |
| --- | --- | --- |
| 192 | GZIP 压缩与解压 | `1f 8b` magic, must close to flush trailer |
| 193 | 用 ZipOutputStream 打包 | entries, `closeEntry`, `ZipInputStream` |
| 194 | Deflater 与 Inflater 裸压缩 | finished/needsInput loop, `end()` |
| 195 | 序列化基础与魔数 | `aced` magic, new instance, same value |
| 196 | transient 与自定义 writeObject | `defaultWriteObject` + `writeUTF` |
| 197 | Externalizable 完全自定义 | public no-arg ctor is called on read |
| 198 | ObjectInputFilter 白名单 | `!*` catch-all required, maxbytes |
| 199 | record 与序列化 | canonical ctor, `getRecordComponents` |
| 200 | 检查序列化契约 | `ObjectStreamClass`, UID, serialized fields |

Regex (201..207)

| Id | Title | Focus |
| --- | --- | --- |
| 201 | 命名捕获组 | `(?<name>)`, `group("name")`, positions |
| 202 | 贪婪、懒惰与占有量词 | `.++` matches nothing, no backtracking |
| 203 | 零宽断言 | lookahead/lookbehind, `\b`, bounded lookbehind |
| 204 | appendReplacement 重写文本 | `appendTail`, `quoteReplacement` |
| 205 | split 的 limit 参数 | trailing empties, why `-1` for CSV |
| 206 | Pattern 标志位 | MULTILINE vs DOTALL, COMMENTS, LITERAL |
| 207 | 正则转义与 Pattern.quote | `\Q..\E`, double escaping, `$` in replacement |

`java.time` (208..214)

| Id | Title | Focus |
| --- | --- | --- |
| 208 | Instant 与 Duration | total vs part accessors, negative duration |
| 209 | LocalDate、Period 与 ChronoUnit | Jan-31 + 1 month clamps, total days |
| 210 | 时区转换与夏令时空洞 | DST gap pushes 02:30 to 03:30 |
| 211 | DateTimeFormatter 自定义模式 | fixed Locale, `yyyy/MM`, pattern constant |
| 212 | TemporalAdjusters 常用调整 | next vs nextOrSame, last day of month |
| 213 | 用 Clock 注入时间 | `Clock.fixed`, UTC vs Asia/Shanghai date |
| 214 | epoch 秒与毫秒互转 | `1729584000123`, second-level precision loss |

Numbers (215..219)

| Id | Title | Focus |
| --- | --- | --- |
| 215 | 精确运算与溢出检测 | silent wrap vs `addExact`, `abs(MIN_VALUE)` |
| 216 | floorMod 与 floorDiv | `-7 % 3 == -1` vs `floorMod == 2` |
| 217 | 数值稳定性与 hypot | `1e200` oversquare vs scaled hypot |
| 218 | 种子随机数可复现 | seed 42 sequence, Fisher-Yates, not secure |
| 219 | 浮点比较与 -0.0 | NaN != NaN, `==` on -0.0, BigDecimal |

Combined practice (220)

| Id | Title | Focus |
| --- | --- | --- |
| 220 | 沙箱迷你键值存储 | length-prefixed records + CRC32 + Base64 view |

## Authoring rules honoured by every topic

- Complete, formatted `Main.java`: `class Main` on its own line, `main` on its
  own line, every statement on its own 8-space-indented line, no tabs.
- Byte-exact deterministic stdout: no absolute temp paths, no wall-clock time,
  no `HashMap` iteration order, no default locale/time-zone-dependent text, no
  random values printed (only lengths/booleans/equality where randomness is the
  lesson).
- Chinese `summary` / `objective` / `explain` / `concepts` / 3+ `pitfalls`, and
  one concrete exercise per topic whose prompt, hint and answer reference that
  program's own data.
- Text file I/O always passes an explicit `StandardCharsets.UTF_8` so a device
  whose default charset is not UTF-8 still behaves identically.

## OHOS/offline safety review

| Concern | Decision |
| --- | --- |
| Network | none of the programs open a socket, URL or DNS lookup |
| Third-party libraries | none; only `java.base` (+ `javax.crypto` in `java.base`) |
| Desktop GUI / AWT / Font API | not used |
| Non-`java.base` charsets (GBK, etc.) | avoided; only UTF-8/UTF-16/ISO-8859-1/US-ASCII |
| `jdk.charsets`, `jdk.crypto.*` native modules | not required — SunJCE (`AES/GCM`, `HmacSHA256`, `PBKDF2WithHmacSHA256`) and `MessageDigest`/`SecureRandom`/`java.util.zip` ship inside `java.base` of the standard OpenJDK 17 image used by the app, so no optional native libcrypto module is needed |
| Hardware crypto acceleration | not assumed; AES-GCM is a pure-Java fallback when intrinsics are absent |
| Blocking on entropy | `SecureRandom` default is seeded from the platform; no `getInstanceStrong()` call that could block |
| `mmap` (topic 172) | plain `FileChannel.map` on the sandbox temp file; the mapping is released before cleanup so the file really is deleted on Windows and POSIX alike |
| Temp disk usage | every topic (161–220) removes its temp files and directory in a `finally` block; verified zero leftovers on Linux (JVM temp dir) and on Windows (2 runs per temp-using topic) |
| `System.exit` / threads / stdin | none of the programs read stdin, spawn threads or exit explicitly |

## Verification performed

Primary evidence: real **OpenJDK 17.0.20.1** (`javac 17.0.20.1`) inside the WSL
distro `qfli-java-build`, compiling with `--release 17 -encoding UTF-8` and
running on `java 17.0.20.1`.

```
RESEARCH=.trellis/tasks/10-22-offline-ide-completeness/research

# 1. Authoring invariants + emit one <id>/Main.java + <id>/expected.txt per topic
dart run $RESEARCH/verify_io_time_topics.dart --emit $RESEARCH/io-time-emit

# 2. Real JDK 17 compile (--release 17) + run, diffing stdout against expected.txt
wsl -d qfli-java-build bash /mnt/d/MyNewProjects/qfli_java/$RESEARCH/run_j17_io_time.sh \
  /mnt/d/MyNewProjects/qfli_java/$RESEARCH/io-time-emit \
  /mnt/d/MyNewProjects/qfli_java/$RESEARCH/content-b-jdk17-results.tsv

# 3. Locale/time-zone determinism matrix on the same compiled classes
wsl -d qfli-java-build bash /mnt/d/MyNewProjects/qfli_java/$RESEARCH/run_j17_io_time_locale_matrix.sh \
  /mnt/d/MyNewProjects/qfli_java/$RESEARCH/io-time-emit
```

Results (see `content-b-jdk17-results.tsv`, one row per topic):

```
toolchain: javac 17.0.20.1 / openjdk version "17.0.20.1" 2026-08-18
pass=60 fail=0
```

Determinism matrix — every program re-run under four locale/time-zone
combinations, stdout diffed against the authored `output` each time
(`run_j17_io_time_locale_matrix.sh`):

```
-Duser.language=en -Duser.country=US -Duser.timezone=UTC
-Duser.language=zh -Duser.country=CN -Duser.timezone=Asia/Shanghai
-Duser.language=tr -Duser.country=TR -Duser.timezone=Pacific/Kiritimati
-Duser.language=ja -Duser.country=JP -Duser.timezone=Europe/Berlin
variants=4 pass=60 fail=0
```

Authoring-invariant report (`content-b-verification.json`):

```
topics=60 uniqueIds=60 uniqueTitles=60 uniqueBodies=60 uniqueOutputs=60
baseline=100 idOverlap=0 titleOverlap=0 codeOverlap=0
levels=[advanced, beginner, intermediate] minPitfalls=3
allHaveTasks=true hasTbd=false problems=0
```

Static checks on the product module:

```
dart format --output=none --set-exit-if-changed tool/java_content/java_topics_io_time.dart
  -> Formatted 1 file (0 changed)
dart analyze tool/java_content/java_topics_io_time.dart
  -> No issues found!
```

Both `dart run` helpers above are scratch evidence scripts kept under
`research/`; they are not product files and are not imported by the app.

## Integration notes for the aggregator owner

1. Import `java_topics_io_time.dart` and concatenate
   `javaIoTimeTopics` between the 101..160 batch and the 221..280 batch so ids
   stay ascending; `_checkUnique` in `generate_java_content.dart` will then see
   280 unique ids/titles.
2. The generator currently rejects `javaTopics.length > 100` and the content
   test asserts exactly 100 tutorials/examples; both caps must be raised by the
   owner of those files (out of scope for this module).
3. `tool/verify_java_content.dart` compiles the **emitted** payload, so it will
   cover these topics automatically once they are aggregated — no per-module
   verifier wiring is needed.

## Open gates

- Host JDK 17 evidence above is not device evidence. In-app OHOS execution of
  the final bundled payloads (R2/R3 device gate) is still owned by the umbrella
  task and remains unverified here.
