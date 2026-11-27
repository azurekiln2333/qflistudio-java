# Java content batch C — topics 221..280

Author: content author C (exclusive module). Task:
`.trellis/tasks/10-22-offline-ide-completeness` (goal R3: add well over 100
useful Java examples on top of the original 100; Java target 180 new pairs).

## Scope and ownership

| Item | Value |
| --- | --- |
| New file (only file written in the product) | `qfli_studio_core/tool/java_content/java_topics_language.dart` |
| Exported symbol | `const List<JavaTopic> javaLanguageTopics` |
| Topic ids | 221..280 (60 topics, contiguous, no gaps) |
| Import dependency | `java_topic.dart` only (data-only module, no `dart:io`) |
| Not touched | aggregator `java_topics.dart`, generator, verifier, assets, tests, any other language payload |

Id ranges 101..220 belong to the other Java content authors; this module never
declares an id outside 221..280 so the aggregator can concatenate the modules
without collision.

## Topic map

Object contracts and core semantics (221..228)

| Id | Title | Focus |
| --- | --- | --- |
| 221 | equals 与 hashCode 契约 | only-equals class loses HashSet dedup |
| 222 | compareTo 与 equals 一致性 | TreeSet drops elements whose compareTo is 0 |
| 223 | 防御性复制 | `List.copyOf` snapshot, copy-on-write update |
| 224 | 不可变对象设计 | final fields + unmodifiable view + copy |
| 225 | == 与 equals 的边界 | string pool, runtime concat, intern, Integer cache |
| 226 | 哈希冲突的代价 | colliding hashCode still correct, just slower |
| 227 | Comparator 链式比较 | comparingInt / reversed / thenComparing |
| 228 | 继承下的 equals 对称性 | instanceof parent vs typed child |

Generics (229..236)

| Id | Title | Focus |
| --- | --- | --- |
| 229 | 有界类型参数 | `Basket<T extends Number>` |
| 230 | PECS 通配符 | `List<? super T>` sink, `List<? extends T>` source |
| 231 | 泛型方法的类型推断 | inference + explicit type witness |
| 232 | 递归泛型边界 | `T extends Comparable<T>` |
| 233 | 类型擦除与桥方法 | same runtime class, `Method.isBridge` |
| 234 | 堆污染与 @SafeVarargs | raw write, `ClassCastException` at read |
| 235 | 泛型数组的替代方案 | `Array.newInstance` with `Class<T>` token |
| 236 | 自类型泛型构建器 | `T extends QueryBuilder<T>` fluent builder |

Reflection (237..242)

| Id | Title | Focus |
| --- | --- | --- |
| 237 | Class 元数据枚举 | declared fields/methods/ctors, sorted output |
| 238 | 反射创建实例与调用私有方法 | private ctor + `setAccessible` |
| 239 | 反射读写字段与修饰符 | `Modifier`, instance vs static field |
| 240 | 动态代理 | `Proxy` + `InvocationHandler` call log |
| 241 | 反射读取泛型签名 | `ParameterizedType` from field signatures |
| 242 | 反射与 record | `getRecordComponents`, canonical ctor |

Annotations (243..248)

| Id | Title | Focus |
| --- | --- | --- |
| 243 | 自定义注解入门 | `@Retention(RUNTIME)` + `@Target(METHOD)` |
| 244 | 注解元素的类型与默认值 | enum/array elements and defaults |
| 245 | 注解驱动的校验框架 | `@NotBlank` + `@Range` mini validator |
| 246 | 可重复注解 | `@Repeatable` + container + `getAnnotationsByType` |
| 247 | @Inherited 的继承规则 | class annotation inherits, method one does not |
| 248 | 注解保留策略的差异 | SOURCE/CLASS/RUNTIME visibility |

Records and sealed types (249..254)

| Id | Title | Focus |
| --- | --- | --- |
| 249 | record 紧凑构造器 | validation + normalization |
| 250 | record 的自定义访问器 | overridden accessor, derived methods |
| 251 | record 实现接口 | `implements` + `List.copyOf` for collections |
| 252 | 密封接口 + record 实现 | `permits`, `instanceof` pattern matching |
| 253 | non-sealed 打开扩展 | sealed tree with an open branch |
| 254 | record 作为 Map 键 | value semantics as composite key |

Design patterns (255..270)

| Id | Title | Focus |
| --- | --- | --- |
| 255 | 模板方法模式 | final skeleton + hook method |
| 256 | 装饰器模式 | stacked wrappers, order matters |
| 257 | 适配器模式 | legacy signature adapted to new interface |
| 258 | 命令模式与撤销 | command objects + undo stack |
| 259 | 状态模式 | state objects, terminal self-loop |
| 260 | 访问者模式 | double dispatch, two visitors |
| 261 | 责任链模式 | approval chain with fallback |
| 262 | 原型模式与深拷贝 | shallow vs deep `clone` |
| 263 | 享元模式 | glyph cache, intrinsic/extrinsic state |
| 264 | 虚拟代理 | lazy real object creation |
| 265 | 组合模式 | file/dir tree, recursive size |
| 266 | 桥接模式 | abstraction × renderer dimensions |
| 267 | 迭代器模式 | custom `Iterable`/`Iterator`, exhaustion |
| 268 | 空对象模式 | default user instead of null |
| 269 | 反射驱动的依赖注入 | recursive constructor resolution |
| 270 | 规格模式 | `and/or/not` specification composition |

Algorithms (271..280)

| Id | Title | Focus |
| --- | --- | --- |
| 271 | 快速排序与分区 | Lomuto partition with printed states |
| 272 | 归并排序与合并 | stable merge, printed sub-array merges |
| 273 | 堆与 Top-K | bounded min-heap |
| 274 | 二分查找的上下界 | lower/upper bound + count |
| 275 | 链表反转与快慢指针 | reverse, middle, cycle detection |
| 276 | LRU 缓存实现 | `LinkedHashMap` access order |
| 277 | 并查集 | path compression + union by size |
| 278 | Dijkstra 最短路径 | priority queue + stale-entry skip |
| 279 | 回溯法与剪枝 | N-queens solutions + permutations |
| 280 | 编辑距离与最长递增子序列 | 2D edit distance, O(n²) LIS |

Existing 100 topics already cover: basics, control flow, OOP, collections,
exceptions, files, functional/streams, basic concurrency, five patterns
(singleton/factory/builder/strategy/observer), bubble+binary search, DP intro,
DFS/BFS, immutability, sealed+instanceof basics, hand-written JSON, MVC.
This batch deliberately goes one layer deeper and does not repeat any of those
titles, code bodies or outputs.

## Authoring rules honoured (same as the original 100)

- `code` is a complete, formatted multi-line `Main.java`: `public class Main`
  on its own line, `main` on its own line, body indented by 8 spaces, no tabs,
  no TODO/FIXME/placeholder/省略 markers.
- `output` is byte-exact stdout for the program. Every program is deterministic:
  no `Random`, no clock, no `HashMap`/`HashSet` iteration in output, no threads,
  no files, no network, no external libraries, no `System.identityHashCode`,
  no default `Object.toString`.
- Chinese `summary`, `objective`, `explain`, `concepts`, `pitfalls` and one
  concrete `JavaTask` (prompt/hint/answer) per topic. Exercises are specific to
  the lesson's own code, not generic filler.
- Java 17 API only: records, sealed/permits/non-sealed, `instanceof` pattern
  matching, switch expressions, `List.of`/`copyOf`. No preview features
  (no record patterns, no switch pattern matching, no preview `--enable-preview`).

## Verification (independent of the product pipeline)

Scratch tool (not a product file):
`research/verify_language_topics.dart` —

```
dart run .trellis/tasks/10-22-offline-ide-completeness/research/verify_language_topics.dart
```

It checks ids 221..280 are exactly the 60 authored ids, no duplicate title or
code body, no title/body/id collision with the original 100, every required
field non-empty, the code-shape rules above, then compiles **each** topic with
`javac --release 17 -encoding UTF-8` and runs it with
`java -Dfile.encoding=UTF-8`, diffing stdout against `output`.

Result (2026-10-22, see `content-c-verification.json`):

```
topics=60 runPassed=60 runFailed=0
baseline=100 titleOverlap=0 idOverlap=0 codeOverlap=0
ids=221..280 uniqueIds=60 uniqueTitles=60 uniqueBodies=60
Main.class major.minor = 61.0 (61.x == Java 17)
```

All 60 topics are `advanced` (no beginner/basic lesson is repeated from the
original 100).

### Real JDK 17 execution (WSL `qfli-java-build`)

A JDK 17 toolchain does exist in the WSL distro `qfli-java-build`:
`/usr/lib/jvm/java-17-openjdk-amd64`, `openjdk version "17.0.20.1"`,
`javac 17.0.20.1` — the same 17.0.20 family as the OpenJDK 17.0.20 Zero build
shipped in the OHOS app.

```
dart run .trellis/tasks/10-22-offline-ide-completeness/research/verify_language_topics.dart \
  --emit .trellis/tasks/10-22-offline-ide-completeness/research/j17-emit
wsl -d qfli-java-build bash \
  /mnt/d/MyNewProjects/qfli_java/.trellis/tasks/10-22-offline-ide-completeness/research/run_j17.sh \
  /mnt/d/MyNewProjects/qfli_java/.trellis/tasks/10-22-offline-ide-completeness/research/j17-emit
```

`run_j17.sh` compiles each emitted `Main.java` with the real JDK 17 `javac`,
records `javap` major version, runs it with the real JDK 17 `java`, and compares
stdout to the authored `output`. Raw evidence:
`research/content-c-jdk17-results.tsv` — `javac 17.0.20.1`,
`openjdk version "17.0.20.1"`, **60/60 `OK`, `classmajor=61`, 0 failures**.

### Host JDK (secondary)

The Windows host has only JDK 24.0.2 and JDK 25 (JAVA_HOME=jdk-25, DevEco JBR
25). The `--release 17` run on JDK 24 was the first pass and agrees with the
real-17 result: same 60/60, same class major 61.

Extra javac `-Xlint:all` sweep over the 60 programs reports exactly two
warnings, both intentional:

- `id=221` — "class overrides equals but not hashCode": this warning *is* the
  lesson (the `Broken` class is the counter-example).
- `id=276` — "serializable class LruCache has no serialVersionUID": the LRU
  lesson extends `LinkedHashMap`, which is `Serializable`. Left as-is because
  the subclass-inheriting-LRU trick is the canonical teaching form.

## Integration notes for the aggregator / generator owner

Writing the aggregate is explicitly outside this author's boundary. When the
Java integration owner concatenates the modules:

1. `import 'java_topics_language.dart';` in `java_topics.dart` and append
   `...javaLanguageTopics` after the original 100 (or merge by id) so the
   catalogue order stays 1..280.
2. `tool/generate_java_content.dart::_checkUnique` currently throws above 100
   topics — raise the cap to the final total and keep the id/title uniqueness
   checks.
3. `_writeLegacy` chunks by 20, giving 14 chapters for 280 topics — confirm the
   legacy reader handles more than five chapters.
4. `test/java_content_test.dart` hard-codes 100 tutorials/examples and
   `hasLength(100)` in several places, plus the migration test expects exactly
   100 Java records; update those to the final count.
5. `tool/verify_java_content.dart` iterates `javaTopics`, so it will cover the
   new ids after the import; it cross-checks tutorial/example/legacy records
   against the authored source, so the emission must be regenerated first.
6. Keep the aggregate write serialised with the other content owners (see
   `design.md`: "Serialize aggregate JSON writes with other owners").
