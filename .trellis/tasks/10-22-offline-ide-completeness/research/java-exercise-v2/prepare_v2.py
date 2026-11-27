"""Prepare source-ready Java exercise v2 corrections for topics 147, 171, 181.

Read-only against the shared core checkout. Writes only new files under this
directory (research/java-exercise-v2). Runs no Java, Dart, SDK, WSL, build or
device command. Every compile/runtime/OHOS field stays UNRUN.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import textwrap

V2 = Path(__file__).resolve().parent
RESEARCH = V2.parent
TOPICS = [147, 171, 181]


def find_core() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "qfli_studio_core"
        if (candidate / "assets" / "tutorials" / "java.json").is_file():
            return candidate
    raise SystemExit("Cannot locate qfli_studio_core sibling checkout")


CORE = find_core()
FROZEN = RESEARCH / "java-exercise-remaining-contexts-20261024.json"


def sha(value) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_replace(source: str, old: str, new: str) -> str:
    require(old and source.count(old) == 1, "missing/repeated anchor: " + repr(old[:120]))
    return source.replace(old, new, 1)


def method_text(source: str, signature: str, indent: str = "    ") -> str:
    start = indent + signature
    require(source.count(start) == 1, "missing/repeated method: " + signature)
    begin = source.index(start)
    closing = source.find("\n" + indent + "}", begin)
    require(closing >= 0, "missing closing brace: " + signature)
    return source[begin:closing + len(indent) + 2]


def replace_method(source: str, signature: str, replacement: str, indent: str = "    ") -> str:
    old = method_text(source, signature, indent)
    return unique_replace(source, old, textwrap.indent(replacement, indent))


def read_text(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def block_sha256(text: str, topic: int) -> str:
    lines = text.splitlines(True)
    starts = [i for i, line in enumerate(lines) if re.match(r"\s*id: " + str(topic) + r",", line)]
    require(len(starts) == 1, f"topic {topic} id anchor drift")
    start = starts[0]
    end = next(i for i in range(start + 1, len(lines)) if re.match(r"\s*id: \d+,", lines[i]))
    return sha("".join(lines[start:end]))


# ---------------------------------------------------------------------------
# Recorded guards from the frozen v1 research snapshot.
# ---------------------------------------------------------------------------
frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
rows = {row["topic"]: row for row in frozen["remaining95"] if row["topic"] in TOPICS}
require(sorted(rows) == TOPICS, "frozen snapshot missing a target topic")
observed = {item["path"].replace("\\", "/"): item["sha256_before"] for item in frozen["source_observation"]}

core_files = {
    "assets/tutorials/java.json": "assets/tutorials/java.json",
    "assets/content/tutorials.json": "assets/content/tutorials.json",
    "tool/java_content/java_topics_collections.dart": "tool/java_content/java_topics_collections.dart",
    "tool/java_content/java_topics_io_time.dart": "tool/java_content/java_topics_io_time.dart",
}
current_hashes = {}
for rel in core_files:
    current_hashes[rel] = sha((CORE / rel).read_bytes())

# ---------------------------------------------------------------------------
# Authoring payloads.
# ---------------------------------------------------------------------------
REQUIRE_HELPER = textwrap.dedent(
    """\
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    """
)

NEW_FIELDS = {
    147: {
        "prompt": (
            "把输入改成 `List.of(-3, -2, -1, 0, 1)`。"
            "保留奇数。"
            "计算奇数的平方。"
        ),
        "answer": (
            "values.stream().<Integer>mapMulti((value, out) -> { "
            "if (value % 2 != 0) { out.accept(value * value); } }).collect(Collectors.toList());"
        ),
    },
    171: {
        "prompt": (
            "把 numbers 缓冲区改成 10 字节。写入 7 和 9。再写两个填充字节。"
            "调用 flip。创建 IntBuffer 视图。观察 position 和 remaining。"
            "观察 viewLimit 和 firstTwo。确认尾部两字节不在视图内。"
        ),
        "hint": (
            "先写满 10 字节。再调用 flip。"
            "IntBuffer 的 limit 是剩余字节数除以 4 向下取整。最后两字节不进入视图。"
        ),
        "answer": textwrap.dedent(
            """\
            ByteBuffer numbers = ByteBuffer.allocate(10).order(ByteOrder.BIG_ENDIAN);
            numbers.putInt(7).putInt(9).put((byte) 0).put((byte) 0);
            System.out.println("position=" + numbers.position());
            numbers.flip();
            System.out.println("remaining=" + numbers.remaining());
            IntBuffer view = numbers.asIntBuffer();
            System.out.println("viewLimit=" + view.limit());
            System.out.println("firstTwo=" + view.get() + "," + view.get());
            System.out.println("tail=" + numbers.get(8) + "," + numbers.get(9));
            """
        ).rstrip("\n"),
    },
    181: {
        "prompt": (
            "增加独立的 toHexSpaced(byte[] data) 方法。"
            '输出格式类似 "51 46 4c 49"。保留原来的紧凑十六进制编解码。'
        ),
        "hint": (
            "按下标处理每个字节。第一个字节之后先追加一个空格。"
            "用 Character.forDigit 追加高位字符。再追加低位字符。"
        ),
        "answer": textwrap.dedent(
            """\
            static String toHexSpaced(byte[] data) {
                StringBuilder builder = new StringBuilder();
                for (int i = 0; i < data.length; i++) {
                    if (i > 0) builder.append(' ');
                    int value = data[i] & 0xFF;
                    builder.append(Character.forDigit((value >>> 4) & 0xF, 16));
                    builder.append(Character.forDigit(value & 0xF, 16));
                }
                return builder.toString();
            }
            """
        ).rstrip("\n"),
    },
}

# ---------------------------------------------------------------------------
# Fixture assembly.
# ---------------------------------------------------------------------------
MAIN_147_TAIL = (
    '        System.out.println("viaStream=" + Stream.of(1, 2, 3).mapMulti((Integer value, java.util.function.Consumer<Integer> out) -> out.accept(value * 2)).collect(Collectors.toList()));\n'
    '    }'
)

MAIN_147_EXERCISE = "\n".join([
    "        values = List.of(-3, -2, -1, 0, 1);",
    "        List<Integer> squares = values.stream().<Integer>mapMulti((value, out) -> { if (value % 2 != 0) { out.accept(value * value); } }).collect(Collectors.toList());",
    '        require(squares.equals(List.of(9, 1, 1)), "exercise147 negative odd squares");',
    '        System.out.println("squares=" + squares);',
    '        System.out.println("exercise147=OK");',
])

MAIN_147_TAIL_NEW = MAIN_147_TAIL.replace("\n    }", "\n" + MAIN_147_EXERCISE + "\n    }")

OLD_171_BLOCK = "\n".join([
    "        ByteBuffer numbers = ByteBuffer.allocate(12).order(ByteOrder.BIG_ENDIAN);",
    "        numbers.putInt(7).putInt(9).putInt(11);",
    "        numbers.flip();",
    "        IntBuffer view = numbers.asIntBuffer();",
    '        System.out.println("viewLimit=" + view.limit());',
    '        System.out.println("firstTwo=" + view.get() + "," + view.get());',
    '        System.out.println("viewPosition=" + view.position());',
])

NEW_171_BLOCK = "\n".join([
    "        ByteBuffer numbers = ByteBuffer.allocate(10).order(ByteOrder.BIG_ENDIAN);",
    "        numbers.putInt(7).putInt(9).put((byte) 0).put((byte) 0);",
    '        require(numbers.position() == 10, "position before flip");',
    '        System.out.println("position=" + numbers.position());',
    "        numbers.flip();",
    '        require(numbers.remaining() == 10, "remaining after flip");',
    '        System.out.println("remaining=" + numbers.remaining());',
    "        IntBuffer view = numbers.asIntBuffer();",
    '        require(view.limit() == 2, "view limit");',
    '        System.out.println("viewLimit=" + view.limit());',
    "        int first = view.get();",
    "        int second = view.get();",
    '        require(first == 7 && second == 9, "view values");',
    '        System.out.println("firstTwo=" + first + "," + second);',
    '        require(!view.hasRemaining(), "view exhausted");',
    '        require(numbers.remaining() - view.limit() * Integer.BYTES == 2, "two tail bytes outside view");',
    '        require(numbers.get(8) == 0 && numbers.get(9) == 0, "tail bytes");',
    '        System.out.println("tail=" + numbers.get(8) + "," + numbers.get(9));',
    '        System.out.println("exercise171=OK");',
])

TO_HEX_SPACED = NEW_FIELDS[181]["answer"]

HELPER_INSERT = "public class Main {\n" + textwrap.indent(REQUIRE_HELPER.rstrip("\n"), "    ") + "\n"

OLD_181_MAIN_TAIL = "\n".join([
    '            System.out.println("bad=IllegalArgumentException");',
    "        }",
    "    }",
])

NEW_181_MAIN_TAIL = "\n".join([
    '            System.out.println("bad=IllegalArgumentException");',
    "        }",
    '        require(toHexSpaced(new byte[0]).isEmpty(), "empty input");',
    '        require(toHexSpaced(new byte[] {0}).equals("00"), "leading zero byte");',
    '        require(toHexSpaced(new byte[] {(byte) 0xFF}).equals("ff"), "negative byte");',
    "        String spaced = toHexSpaced(data);",
    '        require(spaced.equals("51 46 4c 49"), "spaced QFLI");',
    '        require(!spaced.startsWith(" ") && !spaced.endsWith(" "), "no edge spaces");',
    '        require(new String(fromHex(toHex(data)), StandardCharsets.UTF_8).equals("QFLI"), "compact roundtrip");',
    '        System.out.println("exercise181=OK");',
    "    }",
])

EXPECTED = {
    147: (
        "repeated=[2, 20, 4, 40, 6, 60]\n"
        "pairs=[v1, v2, v3, v4, v5, big5, v6, big6]\n"
        "count=8\n"
        "viaStream=[2, 4, 6]\n"
        "squares=[9, 1, 1]\n"
        "exercise147=OK\n"
    ),
    171: (
        "big=01020304\n"
        "little=04030201\n"
        "position=10\n"
        "remaining=10\n"
        "viewLimit=2\n"
        "firstTwo=7,9\n"
        "tail=0,0\n"
        "exercise171=OK\n"
    ),
    181: (
        "hex=51464c49\n"
        "upper=51464C49\n"
        "decoded=QFLI\n"
        "byteLen=4 hexLen=8\n"
        "chineseHex=e4b8ad\n"
        "odd=IllegalArgumentException\n"
        "bad=IllegalArgumentException\n"
        "exercise181=OK\n"
    ),
}

ASSERTIONS = {
    147: [
        "the original primary program still prints repeated, pairs, count and viaStream",
        "values [-3,-2,-1,0,1] maps to [9, 1, 1] with %2 != 0",
        "the old %2 == 1 predicate would drop negative odds",
    ],
    171: [
        "position is 10 before flip, so no overflow happened",
        "remaining is 10 after flip",
        "IntBuffer limit is 2, so only two ints are addressable",
        "view reads 7 then 9 and then exhausts",
        "two trailing filler bytes stay outside the IntBuffer view",
    ],
    181: [
        "empty input returns an empty string",
        "leading-zero byte 0 renders as 00",
        "negative byte -1 renders as ff",
        "QFLI renders as 51 46 4c 49 with no leading or trailing space",
        "the compact toHex/fromHex round trip still returns QFLI",
    ],
}

NEGATIVE_171 = textwrap.dedent(
    """\
    import java.nio.BufferOverflowException;
    import java.nio.ByteBuffer;
    import java.nio.ByteOrder;

    public class Main {
        static void require(boolean condition, String message) {
            if (!condition) {
                throw new AssertionError(message);
            }
        }

        public static void main(String[] args) {
            ByteBuffer numbers = ByteBuffer.allocate(10).order(ByteOrder.BIG_ENDIAN);
            numbers.putInt(7).putInt(9);
            int before = numbers.position();
            boolean thrown = false;
            try {
                numbers.putInt(11);
            } catch (BufferOverflowException expected) {
                thrown = true;
            }
            require(thrown, "third putInt must overflow before flip");
            require(before == 8, "two ints fill eight bytes");
            require(numbers.position() == 8, "failed write does not advance position");
            require(numbers.limit() == 10, "limit stays at capacity");
            System.out.println("overflow=BufferOverflowException");
            System.out.println("positionAtThrow=" + numbers.position());
            System.out.println("exercise171negative=OK");
        }
    }
    """
).rstrip("\n")

NEGATIVE_171_STDOUT = (
    "overflow=BufferOverflowException\n"
    "positionAtThrow=8\n"
    "exercise171negative=OK\n"
)


def build(topic: int, primary: str):
    if topic == 147:
        source = unique_replace(primary, "public class Main {", HELPER_INSERT)
        steps = [{"operation": "unique-exact-replacement", "old": "public class Main {", "new": HELPER_INSERT}]
        source = unique_replace(source, MAIN_147_TAIL, MAIN_147_TAIL_NEW)
        steps.append({"operation": "unique-exact-replacement", "old": MAIN_147_TAIL, "new": MAIN_147_TAIL_NEW})
        return source, steps
    if topic == 171:
        source = unique_replace(primary, "public class Main {", HELPER_INSERT)
        steps = [{"operation": "unique-exact-replacement", "old": "public class Main {", "new": HELPER_INSERT}]
        source = unique_replace(source, OLD_171_BLOCK, NEW_171_BLOCK)
        steps.append({"operation": "unique-exact-replacement", "old": OLD_171_BLOCK, "new": NEW_171_BLOCK})
        return source, steps
    if topic == 181:
        source = unique_replace(primary, "public class Main {", HELPER_INSERT)
        steps = [{"operation": "unique-exact-replacement", "old": "public class Main {", "new": HELPER_INSERT}]
        source = unique_replace(source, "    static byte[] fromHex(String text) {",
                                textwrap.indent(TO_HEX_SPACED, "    ") + "\n\n    static byte[] fromHex(String text) {")
        steps.append({"operation": "unique-exact-replacement", "old": "    static byte[] fromHex(String text) {",
                      "new": textwrap.indent(TO_HEX_SPACED, "    ") + "\n\n    static byte[] fromHex(String text) {"})
        source = unique_replace(source, OLD_181_MAIN_TAIL, NEW_181_MAIN_TAIL)
        steps.append({"operation": "unique-exact-replacement", "old": OLD_181_MAIN_TAIL, "new": NEW_181_MAIN_TAIL})
        return source, steps
    raise ValueError(topic)


def main():
    legacy = json.loads((CORE / "assets/tutorials/java.json").read_text(encoding="utf-8"))
    aggregate = json.loads((CORE / "assets/content/tutorials.json").read_text(encoding="utf-8"))
    legacy_rows = {int(r["id"].rsplit("-", 1)[1]): r for ch in legacy["chapters"] for r in ch["lessons"]}
    aggregate_rows = {int(e["id"].rsplit("-", 1)[1]): e["lessons"][0]
                      for e in aggregate["entries"] if e["language"] == "java"}

    corrections = []
    cases = []
    for topic in TOPICS:
        row = rows[topic]
        primary = legacy_rows[topic]["code"]
        require(sha(primary) == row["primary_source_sha256"], f"primary source drift {topic}")
        require(primary == row["primary_source"], f"frozen primary text drift {topic}")
        task = legacy_rows[topic]["tasks"][0]
        require(task == aggregate_rows[topic]["exercises"][0], f"mirror drift {topic}")
        require(task == row["task"], f"frozen task drift {topic}")
        require(sha(canonical(task)) == row["task_sha256"], f"task object hash drift {topic}")
        for field in ("prompt", "hint", "answer"):
            require(sha(task[field]) == row["field_sha256"][field], f"field hash drift {topic}/{field}")
        author_rel = row["authoring"]["path"].replace("\\", "/").split("qfli_studio_core/", 1)[1]
        require(block_sha256(read_text(CORE / author_rel), topic) == row["authoring"]["block_sha256"],
                f"authoring block drift {topic}")

        corrected = dict(task)
        replacements = []
        for field, new_value in NEW_FIELDS[topic].items():
            old_value = task[field]
            require(old_value != new_value, f"no-op replacement {topic}/{field}")
            corrected[field] = new_value
            replacements.append({
                "field": field,
                "old": old_value,
                "oldSha256": sha(old_value),
                "new": new_value,
                "newSha256": sha(new_value),
            })
        # Unchanged fields must be byte-identical.
        for field in ("prompt", "hint", "answer"):
            if field not in NEW_FIELDS[topic]:
                require(corrected[field] == task[field], f"unexpected field change {topic}/{field}")

        source, steps = build(topic, primary)
        # Replay from the frozen primary to prove determinism.
        replay = primary
        for step in steps:
            replay = unique_replace(replay, step["old"], step["new"])
        require(replay == source, f"assembly replay mismatch {topic}")

        fixture_rel = f"java-exercise-v2-{topic}/Main.java"
        write_text(V2 / fixture_rel, source + "\n")

        corrections.append({
            "topicId": f"java-tutorial-{topic:03}",
            "taskIndex": 0,
            "title": row["title"],
            "reason": {
                147: "prompt did not name an observable input; answer predicate %2 == 1 drops negative odd values",
                171: "capacity-only edit to 10 overflows three putInt writes before flip",
                181: "answer contains unresolved builder.append(...) and cannot compile",
            }[topic],
            "observedCoreFileSha256": {
                "assets/tutorials/java.json": current_hashes["assets/tutorials/java.json"],
                "assets/content/tutorials.json": current_hashes["assets/content/tutorials.json"],
                author_rel: current_hashes[author_rel],
            },
            "oldPrimarySourceSha256": row["primary_source_sha256"],
            "oldTaskSha256": row["task_sha256"],
            "oldFieldSha256": row["field_sha256"],
            "oldAuthoringBlockSha256": row["authoring"]["block_sha256"],
            "oldTask": task,
            "correctedTask": corrected,
            "correctedTaskSha256": sha(canonical(corrected)),
            "replacements": replacements,
            "changedFieldCount": len(replacements),
            "sourceAnchor": row["existing_source_context_anchor"],
            "legacyLines": row["legacy"]["lines"],
            "aggregateLines": row["aggregate"]["lines"],
        })

        fragment = NEW_FIELDS[topic]["answer"] if topic in (147, 181) else None
        if fragment is not None:
            require(corrected["answer"].count(fragment) == 1, f"fragment not bound {topic}")
        cases.append({
            "caseId": f"java-exercise-v2-{topic}",
            "topicId": f"java-tutorial-{topic:03}",
            "taskIndex": 0,
            "kind": "positive-runtime",
            "executionStatus": "UNRUN",
            "actualCompileExit": None,
            "actualRuntimeExit": None,
            "actualStdout": None,
            "actualStderr": None,
            "source": fixture_rel,
            "sourceSha256": sha(source + "\n"),
            "originalPrimarySourceSha256": row["primary_source_sha256"],
            "originalTaskSha256": row["task_sha256"],
            "correctedTaskSha256": sha(canonical(corrected)),
            "solutionFragmentSha256": sha(fragment) if fragment is not None else None,
            "assembly": steps,
            "assertions": ASSERTIONS[topic],
            "expectedCompileExit": 0,
            "expectedCompilerCode": None,
            "compilerDiagnosticMode": None,
            "expectedRuntimeExit": 0,
            "expectedStdout": EXPECTED[topic],
            "runtimeExecutionAllowed": True,
        })

    negative_rel = "java-exercise-v2-171-negative/Main.java"
    write_text(V2 / negative_rel, NEGATIVE_171 + "\n")
    negative = {
        "caseId": "java-exercise-v2-171-negative",
        "topicId": "java-tutorial-171",
        "kind": "negative-runtime",
        "purpose": "Show that the old three putInt writes into allocate(10) overflow before flip.",
        "executionStatus": "UNRUN",
        "actualCompileExit": None,
        "actualRuntimeExit": None,
        "actualStdout": None,
        "actualStderr": None,
        "source": negative_rel,
        "sourceSha256": sha(NEGATIVE_171 + "\n"),
        "assertions": [
            "the third putInt throws BufferOverflowException before flip",
            "two ints fill eight bytes and the failed write does not advance position",
            "the buffer limit stays at capacity 10",
        ],
        "expectedCompileExit": 0,
        "expectedRuntimeExit": 0,
        "expectedStdout": NEGATIVE_171_STDOUT,
        "runtimeExecutionAllowed": True,
    }

    corrections_doc = {
        "schemaVersion": 1,
        "task": ".trellis/tasks/10-22-offline-ide-completeness",
        "date": "2026-10-24",
        "status": "SOURCE_READY_UNRUN",
        "scope": "Three Java exercise defects: 147, 171, 181. Source-only; no core or v1 writes.",
        "frozenSnapshot": "java-exercise-remaining-contexts-20261024.json",
        "frozenSnapshotSha256": sha(FROZEN.read_bytes()),
        "coreCheckout": str(CORE).replace("\\", "/"),
        "observedCoreFileSha256": current_hashes,
        "recordedGuardSourceObservationSha256": observed,
        "corrections": corrections,
    }
    write_text(V2 / "corrections.json", json.dumps(corrections_doc, ensure_ascii=False, indent=2) + "\n")

    chinese_lines = [
        f"{correction['topicId']} {item['field']}: {item['new']}"
        for correction in corrections
        for item in correction["replacements"]
        if item["field"] in ("prompt", "hint")
    ]
    write_text(V2 / "chinese-fields.txt", "\n".join(chinese_lines) + "\n")

    manifest = {
        "schemaVersion": 1,
        "task": ".trellis/tasks/10-22-offline-ide-completeness",
        "date": "2026-10-24",
        "status": "SOURCE_READY_UNRUN",
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "expectedPositiveCases": len(cases),
        "expectedCompileNegativeCases": 0,
        "negativeControlCount": 1,
        "requiredExecution": {
            "javaMajor": 17,
            "javacMajor": 17,
            "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
            "runtimeAssertions": "Explicit require throws AssertionError; -ea is not required",
            "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
            "hostDoesNotEstablishOhos": True,
            "boundedProcessesAndConfirmedCleanupRequired": True,
        },
        "corrections": "corrections.json",
        "correctionsSha256": sha((V2 / "corrections.json").read_bytes()),
        "cases": cases,
        "negativeControls": [negative],
    }
    write_text(V2 / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    print(json.dumps({
        "core": str(CORE),
        "fixtures": [case["source"] for case in cases],
        "correctionsSha256": manifest["correctionsSha256"],
        "manifestCases": len(cases),
        "negativeControls": 1,
        "executionStatus": manifest["executionStatus"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
