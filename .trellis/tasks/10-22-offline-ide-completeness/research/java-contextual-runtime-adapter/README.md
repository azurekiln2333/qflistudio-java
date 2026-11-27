# java-contextual-runtime-adapter

纯 Python 的规范化加载器，覆盖 V1、V2 与 A–I 三种清单格式。
本模块只读文件与算哈希。它不编译、不运行 Java，也不改动任何受审输入。
本目录由本批新建，未触碰 probe、V1、V2、candidates、core 与 product。

## 文件

- `adapter.py`：加载器与拒绝规则，含命令行入口。
- `test_adapter.py`：35 个纯测试，全部使用临时合成夹具。

## 运行

```
python adapter.py                 # 打印一份只读快照摘要
python adapter.py --strict-flags  # 另要求每个用例的 required flags 完整
python test_adapter.py            # 干净基线加 35 个判别测试
```

退出码 0 表示快照一致。退出码 1 表示检出漂移并已拒绝。

## 覆盖的来源

| 来源 | 清单 | 源路径基准 | 特定字段 |
| --- | --- | --- | --- |
| batch-a 至 batch-h | `java-exercise-batch-*/manifest.json` | 清单所在目录 | `requiredExecution`、`source` 为路径 |
| batch-i | `java-exercise-batch-i/manifest.json` | 清单所在目录 | `source` 为内联源码、`javacArgs`、`status` |
| v1 | `java-exercise-semantic-cases/manifest.json` | research 根目录 | `expected-compile-rejection`、`expectedCompileExit` 为 `nonzero` |
| v2 | `java-exercise-v2/manifest.json` | 清单所在目录 | 用例数组与 `negativeControls` 分开 |

`source` 字段若含换行或以 `import` / `public` 等开头，就按内联源码处理。
内联格式的文件位置由 `cases/<caseId>/Main.java` 推出。
内联清单里的 `source` 等于文件正文去掉末尾一个换行。

## 每个用例的输出

`case_to_run_spec()` 输出后续受限运行器所需的最小字段。

- `caseId`、`topicId`、`topicIndex`、`role`、`controlKind`
- `sourcePath`、`sourceSha256`、`sourceBytesLength`、`sourceBytes`（精确字节）
- `expectedStdout`、`expectedStdoutSha256`、`expectedStdoutLength`（精确字节）
- `expectedOutcome`、`expectedCompileExit`、`expectedRuntimeExit`、`expectedCompilerCode`
- `requiredFlags`：`javaMajor`、`javacMajor`、`compileFlags`、`runtimeAssertions`、`stdoutComparison`、`hostDoesNotEstablishOhos`、`boundedCleanupRequired`、`complete`
- `manifest`、`manifestSha256`
- `executionStatus` 恒为 `UNRUN`，`observed` 恒为 `None`

`expectedOutcome` 取值：`compile-ok+runtime-ok`、`compile-reject`、`runtime-negative-demonstration`。

## 会拒绝的输入

拒绝时抛出 `AdapterError`，带首个错误码与完整问题列表。

- `MISSING_MANIFEST`：清单不存在。
- `MISSING_SOURCE`：源文件不存在。
- `STALE_SOURCE_HASH`：文件哈希与记录不符，或 stdout 哈希与字节不符。
- `EMBEDDED_SOURCE_DRIFT`：内联源码文本与文件正文不符。
- `DUPLICATE_POSITIVE_TOPIC`：两个正向用例占用同一主题。
- `MALFORMED_STATUS`：状态、`kind`、编译退出码或运行退出码不在允许集合。
- `INVENTED_SUCCESS`：出现 `hostGatePassed` / `ohosGatePassed` / `javaValidityProved` 为真，或记录了实际运行输出。
- `COUNT_MISMATCH`：声明的用例数与实际不符。
- `COVERAGE_DRIFT`：覆盖集合与 `remaining95` 不一致，或控制用例独占某条剩余主题，或 V1 正向落入剩余清单。
- `INVENTORY_DRIFT`：清单未列 `remaining95`，或其 `execution` 非 `UNRUN`，或仍列 `unresolved_inventory_ids`。
- `INVALID_SOURCE_PATH`：源路径为绝对路径或含 `..`。
- `INCOMPLETE_FLAGS`：仅在 `--strict-flags` 下，某用例的必填标志不完整。

## 覆盖与控制

覆盖只由 batch-a 至 batch-i 与 v2 的正向用例构成，必须正好等于 `remaining95`（当前 95 条）。
V1 的 13 个正向用例在剩余清单之外，单独检查，不得混入覆盖计数。

两个控制用例单独保留，不计入覆盖：

- v1 `java-exercise-252-missing-return`：`compile-negative`，预期 `nonzero`，并带稳定诊断码。
- v2 `java-exercise-v2-171-negative`：`runtime-negative`，预期编译与运行都为 0。

控制不得成为某条剩余主题的唯一用例。V1 控制与 V2 控制各自与同主题的正向用例共存时，重复检查只看正向用例。

## 诚实边界

本模块不输出 `stable` 或 `passed` 字段。快照的 `kind` 恒为 `SOURCE_ONLY_UNRUN`。
所有用例的 `executionStatus` 恒为 `UNRUN`。`snapshotDigest` 只是输入的纯哈希，用于后续比对漂移。
状态属于可变输入。一旦上游改动，加载器检出并拒绝，绝不据此编造稳定结论。

`--strict-flags` 会指出 batch-i 缺少 `requiredExecution` 字段。默认不加该开关时，该缺口记为 `requiredFlags.complete = false`，不伪造缺失字段。