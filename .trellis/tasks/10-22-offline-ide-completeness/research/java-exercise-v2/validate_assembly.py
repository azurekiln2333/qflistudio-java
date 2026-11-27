"""Read-only validator for the java-exercise-v2 source-ready candidate.

Checks, without writing anything:
  * observed core file hashes match the recorded guards;
  * frozen primary sources, task objects and authoring blocks match their hashes;
  * minimal field replacements only touch the listed fields;
  * every assembly step replays from the frozen primary to the on-disk Main.java;
  * manifest hashes, expected stdout and solution-fragment binding agree;
  * new Chinese prompt/hint text meets the controlled-Chinese mechanical rules;
  * every execution gate stays UNRUN.

Runs no Java, Dart, SDK, WSL, build or device command.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys
import textwrap

V2 = Path(__file__).resolve().parent
RESEARCH = V2.parent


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
        raise AssertionError(message)


def unique_replace(source: str, old: str, new: str) -> str:
    require(old and source.count(old) == 1, "missing/repeated anchor: " + repr(old[:120]))
    return source.replace(old, new, 1)


def read_text(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def block_sha256(text: str, topic: int) -> str:
    lines = text.splitlines(True)
    starts = [i for i, line in enumerate(lines) if re.match(r"\s*id: " + str(topic) + r",", line)]
    require(len(starts) == 1, f"topic {topic} id anchor drift")
    start = starts[0]
    end = next(i for i in range(start + 1, len(lines)) if re.match(r"\s*id: \d+,", lines[i]))
    return sha("".join(lines[start:end]))


# --- controlled-Chinese mechanical checks ----------------------------------
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")
SENT_END_RE = re.compile(r"[。！？!?]+")
MASK_RE = re.compile(r"`[^`\n]*`|https?://\S+|\[[^\]]*\]\([^)]*\)")
MARKETING_WORDS = (
    "无缝", "强大", "赋能", "闭环", "极致", "丝滑", "一站式", "全方位", "颠覆",
    "领先", "顶级", "沉浸式", "智能化", "黑科技", "革命性", "独创", "完美",
    "极速", "超强", "极致体验", "降维打击",
)
EMPTY_PHRASES = (
    "需要注意的是", "值得一提的是", "众所周知", "不难看出", "不言而喻",
    "在一定程度上", "某种意义上", "从某种角度", "综上所述", "显而易见",
    "毋庸置疑", "总的来说",
)
NOMINALIZATION_RE = re.compile(
    r"(进行|作出|加以|予以|给予|开展)(一[下个次些])?"
    r"[^，。！？；、\s]{0,6}?"
    r"(分析|检查|处理|优化|验证|评估|讨论|说明|调整|改造|升级|计算|统计|测试|"
    r"梳理|比对|排查|确认|审核|复盘|治理|维护|修复|部署|设计|规划|调研|探索|实践|尝试)"
)
VAGUE_RE = re.compile(r"(相关|有关|若干|一些|适当|酌情|必要时|等等|之类|大致|差不多|一定程度)")
SEMICOLON_RE = re.compile(r"[；;]")


def count_chars(text: str) -> int:
    masked = MASK_RE.sub("", text)
    return len(CJK_RE.findall(masked)) + len(TOKEN_RE.findall(masked))


def sentences(text: str):
    start = 0
    for match in SENT_END_RE.finditer(text):
        yield text[start:match.end()]
        start = match.end()
    if text[start:].strip():
        yield text[start:]


def check_chinese(label: str, text: str, limit: int) -> list[str]:
    findings = []
    require("；" not in text and ";" not in text, f"{label}: semicolon in Chinese prose")
    for sentence in sentences(text):
        stripped = sentence.strip()
        if not stripped:
            continue
        length = count_chars(stripped)
        if length > limit:
            findings.append(f"{label}: sentence {length} > {limit}: {stripped}")
        for word in MARKETING_WORDS:
            if word in stripped:
                findings.append(f"{label}: marketing word {word}")
        for phrase in EMPTY_PHRASES:
            if phrase in stripped:
                findings.append(f"{label}: stock phrase {phrase}")
        if NOMINALIZATION_RE.search(stripped):
            findings.append(f"{label}: nominalization {stripped}")
        if VAGUE_RE.search(stripped):
            findings.append(f"{label}: vague word {stripped}")
    return findings


# --- structural Java sanity (not compilation) ------------------------------
def brace_balance(source: str) -> tuple[int, int, int]:
    depth = {"{": 0, "(": 0, "[": 0}
    pairs = {"}": "{", ")": "(", "]": "["}
    in_string = False
    in_char = False
    in_line = False
    in_block = False
    previous = ""
    for char in source:
        if in_line:
            if char == "\n":
                in_line = False
        elif in_block:
            if previous == "*" and char == "/":
                in_block = False
        elif in_string:
            if char == '"' and previous != "\\":
                in_string = False
        elif in_char:
            if char == "'" and previous != "\\":
                in_char = False
        elif char == "/" and previous == "/":
            in_line = True
        elif char == "/" and previous == "*":
            in_block = True
        elif char == '"':
            in_string = True
        elif char == "'":
            in_char = True
        elif char in depth:
            depth[char] += 1
        elif char in pairs:
            depth[pairs[char]] -= 1
            if depth[pairs[char]] < 0:
                return (depth["{"], depth["("], depth["["])
        previous = char
    return (depth["{"], depth["("], depth["["])


EXPECTED_TOKENS = {
    147: ["% 2 != 0", "List.of(-3, -2, -1, 0, 1)", "List.of(9, 1, 1)", 'System.out.println("squares="'],
    171: ["ByteBuffer.allocate(10)", "put((byte) 0).put((byte) 0)", "view.limit() == 2",
          "numbers.get(8)", 'System.out.println("tail="'],
    181: ["static String toHexSpaced(byte[] data)", "(value >>> 4) & 0xF", 'equals("51 46 4c 49")'],
}

NEGATIVE_171_STDOUT = (
    "overflow=BufferOverflowException\n"
    "positionAtThrow=8\n"
    "exercise171negative=OK\n"
)


def main() -> int:
    corrections_doc = json.loads((V2 / "corrections.json").read_text(encoding="utf-8"))
    manifest = json.loads((V2 / "manifest.json").read_text(encoding="utf-8"))
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    require(sha(FROZEN.read_bytes()) == corrections_doc["frozenSnapshotSha256"], "frozen snapshot drift")

    legacy = json.loads((CORE / "assets/tutorials/java.json").read_text(encoding="utf-8"))
    aggregate = json.loads((CORE / "assets/content/tutorials.json").read_text(encoding="utf-8"))
    legacy_rows = {int(r["id"].rsplit("-", 1)[1]): r for ch in legacy["chapters"] for r in ch["lessons"]}
    aggregate_rows = {int(e["id"].rsplit("-", 1)[1]): e["lessons"][0]
                      for e in aggregate["entries"] if e["language"] == "java"}

    core_before = {rel: sha((CORE / rel).read_bytes()) for rel in corrections_doc["observedCoreFileSha256"]}
    for rel, digest in corrections_doc["observedCoreFileSha256"].items():
        require(core_before[rel] == digest, f"core drift before validation: {rel}")

    cases = {case["topicId"]: case for case in manifest["cases"]}
    require(len(cases) == 3, "expected three cases")
    require(manifest["executionStatus"] == "UNRUN", "manifest must stay UNRUN")
    require(manifest["hostGatePassed"] is False and manifest["ohosGatePassed"] is False, "gates must stay closed")

    chinese_findings = []
    for correction in corrections_doc["corrections"]:
        topic = int(correction["topicId"].rsplit("-", 1)[1])
        row = legacy_rows[topic]
        primary = row["code"]
        require(sha(primary) == correction["oldPrimarySourceSha256"], f"primary drift {topic}")
        task = row["tasks"][0]
        require(task == aggregate_rows[topic]["exercises"][0], f"mirror drift {topic}")
        require(sha(canonical(task)) == correction["oldTaskSha256"], f"old task drift {topic}")
        for field, digest in correction["oldFieldSha256"].items():
            require(sha(task[field]) == digest, f"old field drift {topic}/{field}")
        author_rel = next(rel for rel in correction["observedCoreFileSha256"] if rel.endswith(".dart"))
        require(block_sha256(read_text(CORE / author_rel), topic) == correction["oldAuthoringBlockSha256"],
                f"authoring block drift {topic}")

        # Minimal replacement: only the listed fields differ.
        corrected = correction["correctedTask"]
        changed = {item["field"] for item in correction["replacements"]}
        for field in ("prompt", "hint", "answer"):
            if field in changed:
                require(corrected[field] != task[field], f"no-op field {topic}/{field}")
            else:
                require(corrected[field] == task[field], f"unexpected change {topic}/{field}")
        for item in correction["replacements"]:
            require(task[item["field"]] == item["old"], f"old value drift {topic}/{item['field']}")
            require(corrected[item["field"]] == item["new"], f"new value drift {topic}/{item['field']}")
            require(sha(item["old"]) == item["oldSha256"], f"old hash drift {topic}/{item['field']}")
            require(sha(item["new"]) == item["newSha256"], f"new hash drift {topic}/{item['field']}")
        require(sha(canonical(corrected)) == correction["correctedTaskSha256"], f"corrected hash drift {topic}")

        # Assembly replay.
        case = cases[correction["topicId"]]
        replay = primary
        for step in case["assembly"]:
            require(step["operation"] == "unique-exact-replacement", "unexpected operation")
            replay = unique_replace(replay, step["old"], step["new"])
        fixture_path = V2 / case["source"]
        fixture = read_text(fixture_path)
        require(replay + "\n" == fixture, f"assembly replay mismatch {topic}")
        require(sha(fixture) == case["sourceSha256"], f"fixture hash drift {topic}")
        require(case["correctedTaskSha256"] == correction["correctedTaskSha256"], f"case task drift {topic}")
        require(case["executionStatus"] == "UNRUN", f"case must stay UNRUN {topic}")
        require(case["actualCompileExit"] is None and case["actualRuntimeExit"] is None, f"fake exit {topic}")
        require(case["actualStdout"] is None and case["actualStderr"] is None, f"fake output {topic}")
        require(case["expectedCompileExit"] == 0 and case["expectedRuntimeExit"] == 0, f"expected exit {topic}")
        require(case["expectedStdout"], f"missing expected stdout {topic}")

        # Solution fragment binding.
        fragment = corrected["answer"] if topic in (147, 181) else None
        if case["solutionFragmentSha256"] is not None:
            require(fragment is not None, f"unexpected fragment {topic}")
            require(sha(fragment) == case["solutionFragmentSha256"], f"fragment hash drift {topic}")
            require(corrected["answer"].count(fragment) == 1, f"fragment not unique {topic}")
            require(fixture.count(fragment) == 1 or fixture.count(textwrap.indent(fragment, "    ")) == 1,
                    f"fragment missing from fixture {topic}")
        else:
            require(case["solutionFragmentSha256"] is None, f"stray fragment {topic}")

        # Structural Java sanity, explicitly not compilation.
        require("public class Main {" in fixture, f"missing class {topic}")
        require("public static void main(String[] args)" in fixture, f"missing main {topic}")
        require(brace_balance(fixture) == (0, 0, 0), f"unbalanced source {topic}")
        for token in EXPECTED_TOKENS[topic]:
            require(token in fixture, f"missing token {token!r} in {topic}")
        require(fixture.endswith("\n"), f"missing trailing newline {topic}")

        # Controlled Chinese for newly authored prompt/hint.
        for item in correction["replacements"]:
            if item["field"] == "prompt":
                chinese_findings.extend(check_chinese(f"{topic}/prompt", item["new"], 25))
            if item["field"] == "hint":
                chinese_findings.extend(check_chinese(f"{topic}/hint", item["new"], 40))

    # Root-reviewed observable agreement.
    by_topic = {int(correction["topicId"].rsplit("-", 1)[1]): correction
                for correction in corrections_doc["corrections"]}
    prompt_147 = next(item["new"] for item in by_topic[147]["replacements"] if item["field"] == "prompt")
    # N3: the prompt states the exercise, not the predicate or the expected list.
    for token in ("List.of(-3, -2, -1, 0, 1)", "保留奇数", "计算奇数的平方"):
        require(token in prompt_147, f"147 prompt missing exercise token {token}")
    require("% 2 != 0" not in prompt_147, "147 prompt must not spell the predicate")
    require("[9, 1, 1]" not in prompt_147, "147 prompt must not spell the expected list")
    fixture_147 = read_text(V2 / cases["java-tutorial-147"]["source"])
    require("% 2 != 0" in by_topic[147]["correctedTask"]["answer"], "147 answer must keep % 2 != 0")
    require("values = List.of(-3, -2, -1, 0, 1)" in fixture_147,
            "147 fixture must keep the primary program and add the exercise input")
    require("List.of(9, 1, 1)" in fixture_147, "147 fixture must assert the expected list")

    prompt_171 = next(item["new"] for item in by_topic[171]["replacements"] if item["field"] == "prompt")
    answer_171 = by_topic[171]["correctedTask"]["answer"]
    fixture_171 = read_text(V2 / cases["java-tutorial-171"]["source"])
    for token in ("position", "remaining", "viewLimit", "firstTwo", "尾部两字节"):
        require(token in prompt_171, f"171 prompt missing observable {token}")
    for token in ('"position="', '"remaining="', '"viewLimit="', '"firstTwo="', '"tail="'):
        require(token in answer_171, f"171 answer missing observable {token}")
        require(token in fixture_171, f"171 fixture missing observable {token}")
    require("numbers.get(8)" in answer_171 and "numbers.get(9)" in answer_171,
            "171 answer must observe the two tail bytes")

    negatives = manifest.get("negativeControls", [])
    require(len(negatives) == 1, "expected one negative control")
    require(manifest.get("negativeControlCount") == 1, "negative control count drift")
    for control in negatives:
        source = read_text(V2 / control["source"])
        require(sha(source) == control["sourceSha256"], "negative control source drift")
        require(control["kind"] == "negative-runtime", "negative control kind drift")
        require(control["executionStatus"] == "UNRUN", "negative control must stay UNRUN")
        require(control["actualCompileExit"] is None and control["actualRuntimeExit"] is None,
                "negative control fake exit")
        require(control["actualStdout"] is None and control["actualStderr"] is None,
                "negative control fake output")
        require(control["expectedCompileExit"] == 0 and control["expectedRuntimeExit"] == 0,
                "negative control expected exits")
        require(control["expectedStdout"] == NEGATIVE_171_STDOUT, "negative control expected stdout")
        require(source.endswith("\n"), "negative control missing trailing newline")
        require("public class Main {" in source and "public static void main(String[] args)" in source,
                "negative control missing entry point")
        require(brace_balance(source) == (0, 0, 0), "negative control unbalanced")
        require("ByteBuffer.allocate(10)" in source, "negative control capacity")
        require("numbers.putInt(7).putInt(9);" in source, "negative control two ints")
        require("numbers.putInt(11);" in source, "negative control third write")
        require("BufferOverflowException" in source, "negative control exception type")
        require("numbers.flip();" not in source, "negative control must not flip before the overflow")
        require("require(thrown" in source, "negative control must assert the throw")

    # No synonym rotation across the authored prompt+hint text.
    combined = "\n".join(
        item["new"]
        for correction in corrections_doc["corrections"]
        for item in correction["replacements"]
        if item["field"] in ("prompt", "hint")
    )
    groups = [
        ("用户", "客户", "使用者", "终端用户"),
        ("删除", "移除", "清除", "删掉"),
        ("检查", "校验", "核对", "核查"),
        ("创建", "新建", "建立", "生成"),
        ("错误", "异常", "报错", "故障"),
        ("配置", "设置", "设定"),
        ("显示", "展示", "呈现"),
        ("运行", "执行"),
        ("保存", "存储"),
        ("修改", "更改", "变更"),
    ]
    for group in groups:
        present = [member for member in group if member in combined]
        require(len(present) <= 1, f"synonym rotation: {present}")

    require(not chinese_findings, "controlled-Chinese findings:\n" + "\n".join(chinese_findings))

    core_after = {rel: sha((CORE / rel).read_bytes()) for rel in core_before}
    require(core_after == core_before, "core files changed during validation")

    print(json.dumps({
        "status": "SOURCE_READY_UNRUN",
        "cases": [case["caseId"] for case in manifest["cases"]],
        "assemblyReplay": "PASS",
        "hashGuards": "PASS",
        "minimalFieldReplacements": "PASS",
        "controlledChinese": "PASS",
        "structuralJavaSanity": "PASS (not compilation)",
        "coreUntouched": True,
        "javaCompilation": "UNRUN",
        "javaExecution": "UNRUN",
        "ohosExecution": "UNRUN",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
