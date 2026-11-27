# Java task-prose audit, 2026-10-26

Source-only audit of the 73 **code-bearing** rows in the frozen inventory
`java-exercise-remaining-contexts-20261024.json`, cross-checked against the live
catalog task fields in `assets/tutorials/java.json`.

This is a reading result. It is not a compile result and not a run result.

## Scope correction

An earlier version of this report called these rows "73 prose-only rows". That
label was wrong, and it is withdrawn here.

The selection is `remaining95` minus batch a minus batch i. Every row in
`remaining95` has category `remaining_code_bearing`, so every selected row
carries a `primary_source` program. This report covers code-bearing rows.

The real prose-only set is the 73 ids whose category is `prose_only` in
`all280`. That list equals `reconciliation.prose_only_ids`:

- 174, 175, 176, 180, 183, 184, 185, 191, 192, 195, 196, 197, 202, 204, 211,
  213, 214, 215, 216, 217, 218, 221, 222, 223, 224, 225, 226, 228, 229, 230,
  231, 233, 234, 235, 236, 237, 238, 239, 241, 242, 243, 244, 245, 246, 247,
  248, 249, 250, 251, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263,
  264, 265, 266, 268, 269, 270, 271, 272, 274, 275, 278, 279, 280.

This report does **not** cover those rows. A real prose-only audit is not yet
done. Do not read the findings here as prose-only defects, and do not read the
row count here as prose-only coverage.

## Scope

- Rows audited: 73, all category `remaining_code_bearing`, each with a program
  source.
- Selection: `remaining95` minus the batch-a ids (001, 101, 102, 103, 104, 105,
  106, 108, 109, 110) and the batch-i ids (203, 205, 206, 208, 209, 210, 212,
  219, 227, 232, 240, 267).
- Row ids: 111, 113, 114, 116 through 173 (with the inventory gaps), 177, 178,
  179, 181, 182, 186, 188, 189, 190, 193, 194, 198, 199, 200, 201.
- Excluded: the 10 batch-a rows and the 12 batch-i rows. Both batches are
  frozen and out of scope here.

## Inputs and binding

| Input | Path | sha256 |
| --- | --- | --- |
| Frozen inventory | `research/java-exercise-remaining-contexts-20261024.json` | `d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d` |
| Live catalog | `assets/tutorials/java.json` | `e9b89f7488bde9afb75c870eb3c450cb94234aa075e61160b8a737d8f1732732` |

The live catalog sha equals the bound value in
`java-current-catalog-binding-20261024.json`, so the catalog read here is the
one already bound to retained OHOS acceptance. No new device work ran.

### Frozen versus live

For these 73 code-bearing rows the audit compared every row on three levels:

1. `task` (prompt, hint, answer) versus the live `tasks[0]` object: 73 of 73
   equal.
2. `primary_source` versus the live lesson `code`: 73 of 73 equal.
3. Drifted ids: none.

So the defects below already exist in the live catalog. They are not
inventory-only transcription noise. No candidate file was edited to produce
this result.

## Method

Each row was read in full: title, prompt, hint, answer, the program source, and
the recorded `prerequisites_completeness_gaps`. A deterministic pass then
cross-checked the reading:

- prose-code detector: answer contains `;` or `{`.
- symbol check: identifiers in the answer that the program never declares.
- import check: types used in the answer with no import and no local definition.
- prompt-intent check: prompt uses 观察, 预测, 说明, 解释, 写一个方法, 写出,
  统计 or 输出.
- numeric-claim check: `== N`, `// N`, `N 次`, 仍是 N, 都等于 N.

The deterministic pass marks candidates. Every row was then judged by hand, and
rows whose claim depended on program mechanics (113, 116, 128, 139, 142, 149,
157, 165, 193, 198, 200) were re-read against the full source before a finding
was recorded.

## Evidence boundary

- No `javac`. No `java`. No JVM. No SDK. No WSL. No build. No device.
- Every `execution` object in the inventory stays `UNRUN` for compile, runtime
  and OHOS.
- A finding says "the answer would not compile as written" because a symbol is
  undeclared or a type does not match. That is a reading of the text, not a
  compiler error log.
- A finding says "the answer conflicts with the program" because the program
  text contradicts the claim. That is still editorial, not execution.

## Result summary

- 73 code-bearing rows audited.
- Every one of those rows received at least one editorial finding.
- Row severity: 44 high, 15 medium, 14 low.
- Finding instances by severity: 49 high, 25 medium, 80 low (154 total).
- 66 of 73 answers carry Java fragments that no program compiles or preserves.
- 0 frozen/live drift.

### What these findings are and are not

- They are readings of the prompt, hint and answer text of code-bearing rows.
- They are not compile results, runtime results or OHOS results.
- They are not a claim that 73 of 73 prose-only rows are defective. The 73
  prose-only rows are a different set and are not audited here.
- A row with an editorial finding may still be correct once its program runs.

### Findings by code

| Code | Count | Meaning |
| --- | --- | --- |
| `PROSE_CODE_FRAGMENT` | 66 | Answer carries a Java fragment with no compiled program behind it |
| `ANSWER_CONTRADICTS_PROGRAM` | 31 | Answer conflicts with the program's mechanics, types or later steps |
| `MISSING_SYMBOL` | 15 | Answer names a variable, type or method the program does not declare |
| `ANSWER_INCOMPLETE` | 6 | Answer covers one branch or half of the requested change |
| `MISSING_IMPORT` | 5 | Answer needs a type that is neither imported nor declared |
| `NO_OBSERVATION_EXECUTION` | 5 | Answer computes a value and prints nothing |
| `UNANSWERED_OBSERVATION` | 5 | Prompt asks to observe, predict or explain and the answer does not |
| `UNVERIFIED_NUMERIC_CLAIM` | 5 | Answer asserts a specific number fixed to one fixture |
| `ANSWER_AMBIGUOUS_ORDER` | 4 | Result depends on an order or base the answer never fixes |
| `PROSE_CLAIM_UNVERIFIED` | 3 | Answer asserts unverifiable behaviour or message text |
| `ALREADY_SATISFIED` | 2 | The program already produces the requested result |
| `NO_DISCRIMINATING_FIXTURE` | 2 | The fixture cannot show the requested effect |
| `RETURN_IN_VOID` | 2 | Answer returns a value from `main` or from the wrong return type |
| `TITLE_PROMPT_CONFLICT` | 2 | Title or method name contradicts the prompt or answer |
| `PLACEHOLDER` | 1 | Answer contains a literal `...` placeholder |

## Representative findings

Highest-risk class: the answer cannot be dropped into the program at all.

- Row 122. Answer uses `Node` and `node`, neither declared. The program holds
  `Deque<String>`. Code: `MISSING_SYMBOL`.
- Row 123. Answer uses `arr`. The program has no such name. Code:
  `MISSING_SYMBOL`.
- Row 154. Answer calls `fromMemory()`, which does not exist. The program
  defines `fromCache`, `fromDisk` and `fromNetwork`.
- Row 181. Answer contains a literal `builder.append(...)` placeholder.
- Row 114. Answer returns an `int` from `search()`, which returns
  `List<Integer>`, and gives no `-1` path.
- Row 182. Answer puts `return` inside `main`, which is `void`.

Answer conflicts with the program's own behaviour:

- Row 116. Answer indexes `buildTable(a, ...)[a.length()][a.length()]`, but `a`
  is a method parameter, not a `main` local. The prompt also asks what the value
  means and gets no explanation.
- Row 124. Sorting `numbers` descending in place breaks the later
  `binarySearch`, which assumes ascending order.
- Row 128. The program already prints `windowSize=2`. The answer repeats an
  existing result instead of adding work.
- Row 142. The answer reuses the `log` list that an earlier pipeline already
  filled, so the printed log changes.
- Row 147. `value % 2 == 1` is false for negative odd values, and the fixture
  holds only positive values.
- Row 165. The existing `dirs.add` runs before any return, so `src/main` is
  listed and then skipped. The answer does not fix placement.
- Row 171. Shrinking the buffer to 10 bytes leaves three `putInt` calls, which
  overflows the buffer.
- Row 194. The program deflates with a zlib wrapper. Switching only the
  inflater to `nowrap` makes the pair inconsistent.
- Row 198. The program already runs `Main$*;maxbytes=8` on the small `Safe`
  object, while the prompt calls it a large object.

Prose that promises an observation and never delivers it:

- Row 118 (observe whether match positions change), 127 (predict the cache after
  the third `put`), 169 (read the header back and verify), 139, 140, 148, 164
  (compute a value and print nothing).

Editorial contradictions in the title:

- Row 125. Title says `List.copyOf`, which is unmodifiable, but the prompt
  requires the caller to sort the result.
- Row 131. The method stays `maxWindow` while the exercise asks for window
  minima.

## Per-row results

Every row below carries at least one finding. `Field` names where the problem
sits. Row numbers drop the `java-tutorial-` prefix.

### High severity (44 rows)

| Row | Verdict | Finding codes | Field |
| --- | --- | --- | --- |
| 113 | `claim-overstated` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 114 | `does-not-compile-in-place` | PROSE_CODE_FRAGMENT, RETURN_IN_VOID, ANSWER_INCOMPLETE | answer |
| 116 | `out-of-scope-symbol` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, UNANSWERED_OBSERVATION | answer, prompt |
| 117 | `wrong-shape` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 119 | `does-not-compile-in-place` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 120 | `assumption-unguarded` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 121 | `prompt-answer-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, prompt |
| 122 | `missing-types` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 123 | `missing-variable` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 124 | `later-step-invalidated` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 129 | `output-polarity-conflict` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 132 | `missing-variable` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 133 | `missing-context` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 134 | `tie-break-dropped` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 135 | `result-type-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 136 | `inconsistent-threshold` | ANSWER_CONTRADICTS_PROGRAM | code |
| 137 | `ordering-dropped` | ANSWER_CONTRADICTS_PROGRAM | code |
| 138 | `result-type-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 141 | `fixture-cannot-discriminate` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, NO_DISCRIMINATING_FIXTURE | answer, code |
| 142 | `log-reuse-conflict` | PROSE_CODE_FRAGMENT, UNANSWERED_OBSERVATION, ANSWER_CONTRADICTS_PROGRAM | answer, prompt, code |
| 144 | `missing-variable` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 147 | `negative-parity-gap` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 149 | `mapping-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 151 | `out-of-scope-and-type` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, MISSING_IMPORT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 153 | `redeclaration-collision` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 154 | `missing-method` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer, code |
| 155 | `stale-label` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 156 | `reference-vs-copy` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, prompt |
| 159 | `missing-locals-and-signature` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 160 | `out-of-scope-symbol` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 162 | `stale-read-and-portability` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 166 | `scope-and-base` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, MISSING_IMPORT, ANSWER_AMBIGUOUS_ORDER | answer, prompt |
| 171 | `overflow-conflict` | ANSWER_CONTRADICTS_PROGRAM, PROSE_CLAIM_UNVERIFIED | prompt, answer |
| 172 | `capacity-not-updated` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer |
| 173 | `reader-only-and-unbounded` | PROSE_CODE_FRAGMENT, MISSING_IMPORT, ANSWER_INCOMPLETE, ANSWER_CONTRADICTS_PROGRAM | answer |
| 177 | `statement-instead-of-method` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, prompt |
| 181 | `placeholder-in-answer` | PROSE_CODE_FRAGMENT, PLACEHOLDER, ANSWER_INCOMPLETE | answer |
| 182 | `out-of-scope-symbol` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL, RETURN_IN_VOID | answer |
| 188 | `helper-absent` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 190 | `missing-method` | PROSE_CODE_FRAGMENT, MISSING_SYMBOL | answer |
| 193 | `wrong-entry-object` | MISSING_IMPORT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 194 | `peer-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 198 | `prompt-object-mismatch` | PROSE_CODE_FRAGMENT, ANSWER_CONTRADICTS_PROGRAM | answer, code |
| 199 | `marker-dropped` | ANSWER_CONTRADICTS_PROGRAM | answer |

### Medium severity (15 rows)

| Row | Verdict | Finding codes | Field |
| --- | --- | --- | --- |
| 111 | `answer-incomplete` | PROSE_CODE_FRAGMENT, ANSWER_INCOMPLETE | answer |
| 118 | `observation-missing` | PROSE_CODE_FRAGMENT, UNANSWERED_OBSERVATION | answer, prompt |
| 125 | `title-contradicts-prompt` | PROSE_CODE_FRAGMENT, TITLE_PROMPT_CONFLICT | answer, title |
| 127 | `prediction-missing` | PROSE_CODE_FRAGMENT, UNANSWERED_OBSERVATION | answer, prompt |
| 128 | `already-satisfied` | PROSE_CODE_FRAGMENT, ALREADY_SATISFIED | answer, code |
| 131 | `name-contradicts-result` | PROSE_CODE_FRAGMENT, TITLE_PROMPT_CONFLICT | answer, title |
| 157 | `already-satisfied` | PROSE_CODE_FRAGMENT, ALREADY_SATISFIED | answer, code |
| 163 | `unverified-number` | PROSE_CODE_FRAGMENT, UNVERIFIED_NUMERIC_CLAIM | answer |
| 167 | `missing-imports` | PROSE_CODE_FRAGMENT, MISSING_IMPORT, ANSWER_AMBIGUOUS_ORDER | answer |
| 168 | `unverified-number` | PROSE_CODE_FRAGMENT, UNVERIFIED_NUMERIC_CLAIM | answer |
| 169 | `readback-missing` | PROSE_CODE_FRAGMENT, UNANSWERED_OBSERVATION | answer, prompt |
| 170 | `unverified-number` | PROSE_CODE_FRAGMENT, UNVERIFIED_NUMERIC_CLAIM | answer |
| 178 | `unverified-number` | PROSE_CODE_FRAGMENT, UNVERIFIED_NUMERIC_CLAIM | answer |
| 179 | `decode-only` | PROSE_CODE_FRAGMENT, ANSWER_INCOMPLETE | answer |
| 189 | `answer-incomplete` | ANSWER_INCOMPLETE, UNVERIFIED_NUMERIC_CLAIM | answer |

### Low severity (14 rows)

| Row | Verdict | Finding codes | Field |
| --- | --- | --- | --- |
| 126 | `no-observation` | PROSE_CODE_FRAGMENT, NO_OBSERVATION_EXECUTION | answer |
| 139 | `no-observation` | PROSE_CODE_FRAGMENT, NO_OBSERVATION_EXECUTION | answer |
| 140 | `no-observation` | PROSE_CODE_FRAGMENT, NO_OBSERVATION_EXECUTION | answer |
| 143 | `prose-fragment-only` | PROSE_CODE_FRAGMENT | answer |
| 145 | `fixture-cannot-discriminate` | PROSE_CODE_FRAGMENT, NO_DISCRIMINATING_FIXTURE | answer, code |
| 146 | `tie-break-undefined` | PROSE_CODE_FRAGMENT, ANSWER_AMBIGUOUS_ORDER | answer |
| 148 | `no-observation` | PROSE_CODE_FRAGMENT, NO_OBSERVATION_EXECUTION | answer |
| 150 | `prose-fragment-only` | PROSE_CODE_FRAGMENT | answer |
| 158 | `prose-fragment-only` | PROSE_CODE_FRAGMENT | answer |
| 164 | `no-observation` | PROSE_CODE_FRAGMENT, NO_OBSERVATION_EXECUTION | answer |
| 165 | `listing-order-undefined` | PROSE_CODE_FRAGMENT, ANSWER_AMBIGUOUS_ORDER | answer, code |
| 186 | `message-text-unverified` | PROSE_CLAIM_UNVERIFIED | answer |
| 200 | `needs-second-compilation` | PROSE_CODE_FRAGMENT, PROSE_CLAIM_UNVERIFIED | answer |
| 201 | `prose-fragment-only` | PROSE_CODE_FRAGMENT | answer |


## Priorities

1. Repair the 44 high rows first. These carry missing symbols, wrong return
   types and conflicts with later program steps.
2. Repair the 15 medium rows next. These include the two already-satisfied
   exercises and the two title contradictions.
3. Give each of the 66 prose-code answers a real home. A full method body, or a
   program that compiles and prints the result.
4. Require a byte-exact expected stdout for every repaired row.
5. Until a named host grant runs that program, keep the compile, runtime and
   OHOS gates at UNRUN.

## 结论

本轮只读源码与文字。
没有编译，也没有启动。
73 行代码题已读过。
73 行纯文字题尚未读过。
目录与归档没有差异。
66 行答案带 Java 片段。
31 行答案与程序冲突。
15 行答案引用不存在的名字。
先修高危 44 行。
执行门仍为 UNRUN。

## Provenance

- JSON companion: `research/java-prose-task-audit-20261026.json`, sha256
  `4c99a0207fce3ec6151d14caa7adecd7b15d410aa657a6296885f2749508e0ed`.
- The JSON keeps verbatim catalog quotes. Those quotes carry `;` characters, so
  the Chinese lint rule flags them. The quotes stay unaltered so the evidence
  stays exact. The report prose and the JSON prose values carry no semicolon.
- Inventory read at sha256
  `d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d`.
- Live catalog read at sha256
  `e9b89f7488bde9afb75c870eb3c450cb94234aa075e61160b8a737d8f1732732`.
- No candidate, product, core, lib, test, tools or README file was edited.
- No staging or commit happened.
