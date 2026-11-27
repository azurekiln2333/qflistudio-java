# batch G 报告（ID 167 168 169 170 172 173 177 178 179 182）

## 范围

本批在 `research/java-exercise-batch-g/` 内新建文件。不改 app、core、README、v1 与其它批次。
`.gitignore:119` 忽略 `research/`。`git status` 不显示这些文件属于预期。

## 运行状态

- Java 17 编译：UNRUN
- Java 17 运行：UNRUN
- OHOS 设备验证：UNRUN
- `javaValidityProved`：false
- `hostGatePassed`：false
- `ohosGatePassed`：false

本批只做程序集完整性、哈希绑定与负例对照。这些校验不证明代码可编译，也不证明列出的 stdout 正确。

## 目录内容

- `build_batch_g.py`：从权威快照取原始源码，套用声明式的唯一精确替换，写出 10 个 `Main.java` 与 `manifest.json`。
- `cases/java-exercise-{167,168,169,170,172,173,177,178,179,182}/Main.java`：10 个完整 Java 17 程序。
- `manifest.json`：每个用例的原始源码、原始答案、候选答案、哈希、断言、预期 stdout 与决策。
- `validate_batch_g.py`：384 项纯 Python 完整性校验，全部通过。
- `selftest_validate_batch_g.py`：干净副本加 19 个负例对照，全部检出。
- `wording-repairs-zh.md`：受控中文记录本批的措辞与答案修复。

## 闸门结果

```
validate_batch_g.py      checks run: 384   ALL INTEGRITY CHECKS PASSED
selftest_validate_batch_g.py  selftest OK: clean baseline plus 19 negative controls
ste-lint-zh.py           硬违规 0（限长 40 与 25 各跑一次）
```

## 原文与候选答案

原始答案一律保留在 `originalAnswerFragment` 与 `candidateTaskRepairs.originalAnswer`，并附 SHA-256。
需要改写时，候选答案放在 `candidateTaskRepairs.answer`，`appliedToCore` 恒为 false。

以下 5 个用例记录了候选答案，原因是原始任务答案不是可编译片段或与主源码流程冲突。

| 用例 | 原因 | 候选答案 |
| --- | --- | --- |
| 168 | 原答案把说明句混进代码 | `byte[] buffer = new byte[4];` |
| 170 | 原答案在已读过的缓冲上会越界 | 三次读取后打印剩余量 |
| 172 | 原答案用说明句描述写入与读取 | 三条读取语句 |
| 178 | 原答案把结论写进答案 | `String text = "grade A+";` |
| 179 | 原答案把说明句附在代码后面 | 加号解码分支 |

其余 5 个用例的原始答案可直接作为语句或表达式出现在源码中，因此 `answerProvenance` 为 raw。

## 逐例要点

- **167 按行读取与行号输出**：补上 Map 与 TreeMap 导入。另建空白行夹具定义首个分词的取值。不改读取日志，因此 `lines=3` 与 `errors=1` 保持不变。
- **168 缓冲流分块复制**：缓冲区由 8192 改为 4。新增读取计数，断言 32 字节需要 8 次完整读取。该计数只对本批声明的普通文件夹具成立。
- **169 RandomAccessFile 定位读写**：在 rw 句柄内先 seek(0) 再改写头部。另开只读句柄复核头部、int、long 与文件长度，不改动读指针。
- **170 ByteBuffer 四个基本量**：在独立的三字节缓冲上每次读取后打印剩余量。越界读单独放在带标签的负例。原有四步轨迹不变。
- **172 内存映射文件读取**：载荷由 24 字节扩到 36 字节，每条记录增加校验位。守卫由 8 改为 12。补一条 8 字节截断记录证明守卫生效。
- **173 DataOutputStream 二进制协议**：读写两端同时改为 int 长度加 UTF-8 字节。补 70000 字节往返、负长度与截断三种探测。载荷长度由 24 变 26。
- **177 UTF-8 BOM 识别与剥离**：答案直接插入 main，withBom 已在作用域。补 0、1、2 字节输入与非首位 BOM 的断言。
- **178 乱码产生原因**：文本字面量换为纯 ASCII。断言两种编码长度都为 8 且字节相同。
- **179 手写百分号编码**：解码端加加号分支，编码端把空格写成加号。字面加号仍编码为 %2B。补畸形转义回退断言。
- **182 Base64 三种变体**：新增类级方法承载原始 return 表达式。与 JDK 的 URL 编码器逐字节比对，并断言填充符保留。

## 遗留

预期 stdout 全部为预测值，未经运行确认。是否与真实输出一致，只能由后续受控 Java 17 运行确定。
