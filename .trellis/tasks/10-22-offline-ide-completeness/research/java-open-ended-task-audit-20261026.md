# Open-ended task audit — 99 generated Java rows

Date: 2026-10-26. Task: `.trellis/tasks/10-22-offline-ide-completeness`.
Owner: this file and `java-open-ended-task-audit-20261026.json` only.
Basis: source and editorial review. No javac, no JVM, no runtime, no SDK, no
WSL, no device, no build, no staging, no commit.

Gates: compile `UNRUN`, runtime `UNRUN`, OHOS `UNRUN`.

## Question

Audit every row that the coverage audit classifies as
`generated_open_ended_instruction`, and compare its live catalog task fields
against the row's own program. Look for five defect kinds: a hidden closed code
answer, an incorrect classification, an inconsistent or incomplete prompt, an
instruction that the runtime or toolchain cannot honour, and the exact content
ids that carry each defect.

## Scope

- 99 rows: topics 2 through 100, the exact ids the coverage audit counts for
  that category.
- Inputs read, all read-only: `research/java-exercise-remaining-contexts-20261024.json`,
  `research/java-contextual-coverage-20261026.json`, `assets/content/tutorials.json`,
  `assets/tutorials/java.json`, `tool/java_content/*.dart`,
  `tool/generate_java_content.dart`.
- Not audited: topic 1 and topics 101 to 280. That includes 60 rows (161 to 220)
  that also carry no authored task but sit in other categories. They belong to
  other owners.

## Root cause, proved from source

The authored Dart topics for these 99 ids carry no `tasks` list at all. The task
text exists only in the generated aggregate asset, and it comes from a fallback
function in `tool/generate_java_content.dart`:

```dart
List<JavaTask> _tasksFor(JavaTopic t) {
  if (t.tasks.isNotEmpty) return t.tasks
  return <JavaTask>[
    JavaTask(
      prompt: '运行示例，观察输出，然后修改程序让结果体现一个新的输入。',
      hint: '改动示例中的常量或数据，重新编译运行，确认输出随之改变。',
      answer:
          '把 ${t.concepts.isEmpty ? '示例数据' : t.concepts.first} 相关的一处取值改成你自己的数据后重新运行。',
    ),
  ]
}
```

Three consequences follow from that one function.

1. The prompt and the hint are constant strings, so 99 rows share one prompt and
   one hint. Only the answer varies, and only through `concepts.first`, which
   yields 90 distinct answers.
2. The doc comment above `_tasksFor` claims a concrete per-topic exercise derived
   from the topic own code. The function never reads the code. It reads one
   concept name. The claim is wrong.
3. The authored source has no task to fix. Editing the Dart topic cannot remove
   the defect, and any regeneration restores it. A content fix must either add
   real per-topic `tasks` or change the fallback.

Verified: 0 of the 99 rows carry an authored task, 99 of 99 aggregate task
hashes equal the inventory task hashes, and the inventory, the aggregate and the
Dart source agree on ids.

## Findings

Severity order: high means the row cannot be completed as written. Medium means
the row can be completed but a check or a fix is missing.

| Code | Severity | Rows | Statement |
| --- | --- | --- | --- |
| NO_INPUT_CHANNEL | high | 99 | The prompt asks for a new input, and no input channel exists |
| TEMPLATE_PROMPT_AND_HINT | high | 99 | One prompt and one hint serve all 99 rows |
| UNEXECUTABLE_TARGET | high | 62 | The answer names a concept that holds no value |
| NO_EXPECTED_OUTPUT | high | 99 | No field states what the changed output should be |
| AUTHORED_VS_GENERATED_DRIFT | high | 99 | The authored Dart topics carry no task at all |
| RUNTIME_RISK | medium | 11 | Running and observing depends on scheduling or a temp dir |
| PLACEHOLDER_TARGET | medium | 99 | The answer says to substitute your own data |
| MISCLASSIFIED_CLOSED_ENDED | medium | 99 | The category says open ended, the task is one determinate edit |
| NAME_BODY_CONTRADICTION | medium | 1 | Topic 084 names a lock order its body does not take |
| TOOLCHAIN_ARGS | medium | 1 | Topic 097 asks for an argument the runner never passes |
| NO_HIDDEN_CLOSED_CODE_ANSWER | none | 99 | No answer contains code |

### NO_INPUT_CHANNEL (99 rows)

The prompt asks the learner to make the result reflect a new input. The catalog
has no channel for it:

- 0 of the 99 rows set the `input` field.
- 0 of all 280 topics set the `input` field.
- 0 of the 99 programs read stdin, so no program can consume an input file.
- `inputFixtures` is an empty object on these tutorials and examples.

The only row that touches an input concept is 097, which reads `args`. The
runner passes no program arguments. So 99 of 99 rows ask for an input the
environment never supplies.

### TEMPLATE_PROMPT_AND_HINT (99 rows)

Evidence: 1 distinct prompt, 1 distinct hint, 90 distinct answers, 90 distinct
first concepts, 99 rows. The generator comment claims a per-topic exercise
derived from the code. The code is never read.

### UNEXECUTABLE_TARGET (62 rows)

The answer asks to change a value related to the first concept. For 62 rows that
concept is a modifier, a declaration form, a control form, a pattern, a failure
mode or a topic tag, so no value of that name exists in the program.

Ids: 3, 4, 6, 7, 8, 9, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 27,
28, 29, 30, 40, 41, 44, 45, 46, 47, 48, 49, 55, 56, 58, 59, 60, 61, 63, 70, 73,
75, 77, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100.

Read in full and confirmed: 21 `abstract`, 23 `static`, 24 `嵌套类`, 70 `并行流`,
77 `竞态`, 83 `volatile`, 84 `死锁`, 100 `综合`. In each case the data the
learner would actually change sits elsewhere in the program.

The other 37 rows split as follows.

- 23 rows name a type or a method: a value exists, but the name is not the value.
  Ids: 26, 39, 43, 50, 51, 53, 54, 57, 62, 64, 65, 66, 67, 68, 69, 71, 74, 76,
  78, 79, 80, 81, 82. For example 50 `Files` is a class and 74 `Files.lines` is
  a method.
- 14 rows name data the program holds, so a value is locatable. Ids: 2, 5, 10,
  31, 32, 33, 34, 35, 36, 37, 38, 42, 52, 72. Even here the answer does not say
  which value, so the row stays incomplete but not impossible.

### NO_EXPECTED_OUTPUT (99 rows)

The prompt asks the learner to observe the output. Neither the hint nor the
answer states what the new output should be. A learner cannot tell a correct
change from a wrong one, and no check exists. Every audited row has between 1
and 5 expected output lines, so the observation is always small, and a one-line
expected change would fit.

### PLACEHOLDER_TARGET (99 rows)

The answer text ends with a request to substitute your own data. That is not a
checkable instruction. Most rows also lose the guarantee that the output changes
at all, because no field records the new value.

### MISCLASSIFIED_CLOSED_ENDED (99 rows)

The category says open ended instruction. The task asks for one determinate edit
with one determinate effect, which is closed ended. The label is wrong in kind.
A better label is `generated_fallback_instruction`, which states the real
provenance, or `authored_task_missing`, which states the real defect.

### RUNTIME_RISK (11 rows)

For these rows the instruction to run the example and observe the output depends
on thread scheduling or on a writable temporary directory.

- 50 writes and deletes a temp file.
- 52 creates and recursively deletes a temp directory.
- 74 reads a temp file through `Files.lines`.
- 76 starts a thread and joins it.
- 77 four threads share a counter.
- 78 threads update an `AtomicInteger`.
- 80 sleeps 500 ms and races it against a 100 ms timeout.
- 81 a concurrent collection is updated by threads.
- 82 threads count down a latch.
- 83 a busy-wait thread runs next to a 100 ms sleep.
- 84 two threads lock two shared monitors.

Case 80 is the sharpest: the expected `timeout` line depends on a wall-clock
margin between a 500 ms sleep and a 100 ms budget. Case 83 spins a busy-wait
thread, which costs CPU on a small device. These are source readings, not
observed behaviour.

### NAME_BODY_CONTRADICTION (1 row)

Topic 084 is titled death lock and avoidance, yet the program is written to avoid
the deadlock. Its method `transferBA` takes `LOCK_A` before `LOCK_B`, so the name
promises a reversed order that the body does not have. A learner following the
title cannot see the failure the lesson names.

### TOOLCHAIN_ARGS (1 row)

Topic 097 asks the learner to change an argument. The observed output is
`Hello, guest` with `count=0`, so no argument reaches the program. The catalog
has no argument fixture and the run model passes none, so the only reachable
path is editing the `guest` literal.

### NO_HIDDEN_CLOSED_CODE_ANSWER (negative finding)

No audited answer contains code. The search covered semicolon, braces,
parentheses, equals, `System.`, `import`, `class` and `new`, and found 0 of 99.
The generator fabricates prose only. Topic 001, which is outside this scope,
does carry a code answer, so the generator is not the source of code answers
generally, and the code-answer risk belongs to the authored rows instead.

## Separation of evidence

Editorial and source findings, all proved by reading files in this worktree:
every finding above except RUNTIME_RISK and TOOLCHAIN_ARGS.

Source-level runtime exposures, argued from the code but not observed:
RUNTIME_RISK and TOOLCHAIN_ARGS. No program was compiled or run, so no
scheduling, filesystem or argument behaviour is measured here. A host run would
still not establish OHOS behaviour.

Compile and runtime evidence in this audit: none.

## Suggested wording

Chinese wording below follows the controlled rules and was linted with
`scripts/ste-lint-zh.py --max-chars 25` before it was recorded here.

### Rule for a replacement prompt

Replace the single template with per-topic wording that names a real value and
states the expected result. Stop asking for a new input on rows that have no
input channel.

### Wording for three rows

Topic 021.

- prompt: 把正文那行改成你自己的标题。
- hint: 改 return 后面的字面量。
- answer: 运行后第二行显示新标题。

Topic 050.

- prompt: 把写入文件的文本换成两行新内容。
- hint: 改 writeString 的第二个参数。
- answer: 输出仍显示 lines=2 和 contains=true。

Topic 097.

- prompt: 把默认名字改成你自己的名字。
- hint: 改 getName 里返回 guest 的字面量。
- answer: 第一行显示 Hello 加你的名字。

### Rule for the remaining rows

For the 62 feature rows, name a value the program holds, not the feature. For
the 23 type rows, name the value the type wraps. For the 14 data rows, name the
identifier and the expected new line. For the 11 runtime-risk rows, state the
risk in the hint, and keep the expected output free of scheduling claims.

## Machine-readable companion

`java-open-ended-task-audit-20261026.json` carries the same findings, the 99
per-row records with task text, concept class, flags, task hashes and aggregate
parity, the exact id lists per class, the input hashes, and the 17 rows read
individually with their conclusions.

## Honest limits

- Nothing ran. Gate fields stay `UNRUN`.
- The concept classes are a curated reading of all 90 distinct concept strings,
  not a measured fact. Three classes cover the 99 rows and none is unclassified.
- 17 rows were read in full. The other 82 were judged from the curated class plus
  mechanical flags, and a row-level check by their future owner may refine them.
- The 60 no-task rows in other categories were not audited.
- No product, core or candidate file was modified. This audit owns two files.
