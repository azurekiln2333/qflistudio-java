"""Build the java-exercise-batch-i source-ready candidate.

Read-only against the frozen inventory `_sources.json` and its recorded core
hashes. Writes only new files under this directory. Runs no Java, Dart, SDK,
WSL, build or device command. Every compile/runtime/OHOS gate stays UNRUN.

Spec chunks use `~` for a Java backslash so the JSON needs no escaping.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

BATCH_I = Path(__file__).resolve().parent
RESEARCH = BATCH_I.parent
SOURCES = BATCH_I / "_sources.json"
REPAIRS = BATCH_I / "_repairs.json"
SPEC_FILES = ["_spec_a.json", "_spec_b.json", "_spec_c.json"]
TOPICS = [203, 205, 206, 208, 209, 210, 212, 219, 227, 232, 240, 267]
BASE_INVENTORY = "java-exercise-remaining-contexts-20261024.json"
CORE = Path("D:/MyNewProjects/qfli_studio_core")

HELPER = "\n".join([
    "    static void require(boolean condition, String message) {",
    "        if (!condition) {",
    "            throw new AssertionError(message);",
    "        }",
    "    }",
])

CLASS_BRACE = "public class Main {"


def sha(value) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def unescape(line: str) -> str:
    return line.replace("~", "\\")


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def task_sha(task) -> str:
    return sha(canonical(task))


def manifest_self_sha(text: str) -> str:
    return sha(text)


def dedent_lines(lines):
    return [unescape(line) for line in lines]


def unique_replace(source: str, old: str, new: str, label: str) -> str:
    if not old:
        raise ValueError("empty anchor for " + label)
    if source.count(old) != 1:
        raise ValueError("anchor count %d for %s" % (source.count(old), label))
    return source.replace(old, new, 1)


def load_spec() -> dict:
    spec = {}
    for name in SPEC_FILES:
        chunk = json.loads((BATCH_I / name).read_text(encoding="utf-8"))
        overlap = set(spec) & set(chunk)
        if overlap:
            raise ValueError("duplicate topic in spec chunks: " + repr(sorted(overlap)))
        spec.update(chunk)
    missing = [str(t) for t in TOPICS if str(t) not in spec]
    extra = [k for k in spec if int(k) not in TOPICS]
    if missing or extra:
        raise ValueError("spec coverage mismatch: missing=%r extra=%r" % (missing, extra))
    return spec


def build_source(topic: int, entry: dict, primary: str) -> tuple[str, list]:
    assembly = []
    source = primary

    inserted = [CLASS_BRACE, HELPER]
    extra = entry.get("classExtra")
    if extra:
        inserted += dedent_lines(extra)
    source = unique_replace(source, CLASS_BRACE, "\n".join(inserted), "class brace %d" % topic)
    assembly.append({"op": "insert-after-class-brace", "anchor": CLASS_BRACE,
                     "insertSha256": sha("\n".join(inserted[1:]))})

    op = entry.get("extraOp")
    if op:
        anchor = "\n".join(dedent_lines(op["anchor"]))
        insert = "\n".join(dedent_lines(op["insert"]))
        source = unique_replace(source, anchor, insert + "\n" + anchor, "extra op %d" % topic)
        assembly.append({"op": "insert-before-method", "anchor": anchor,
                         "insertSha256": sha(insert)})

    tail = dedent_lines(entry["tail"])
    if not tail or tail[-1].strip() != "}":
        raise ValueError("tail must end with main close for %d" % topic)
    old = "\n".join(tail)
    exercise = "\n".join(dedent_lines(entry["exercise"]))
    new = "\n".join(tail[:-1] + [exercise] + [tail[-1]])
    source = unique_replace(source, old, new, "tail %d" % topic)
    assembly.append({"op": "insert-before-main-close", "anchorSha256": sha(old),
                     "insertSha256": sha(exercise)})

    return source, assembly


def build_repairs(sources: dict) -> tuple[list, str]:
    raw = REPAIRS.read_bytes()
    document = json.loads(raw.decode("utf-8"))
    if document.get("kind") != "java-exercise-batch-i-task-repairs":
        raise ValueError("repair document kind mismatch")
    repairs = []
    seen = set()
    for entry in document["repairs"]:
        topic = int(entry["topicId"].rsplit("-", 1)[1])
        if topic not in TOPICS:
            raise ValueError("repair topic outside batch: %d" % topic)
        if topic in seen:
            raise ValueError("duplicate repair topic %d" % topic)
        seen.add(topic)
        field = entry["field"]
        row = sources[str(topic)]
        old = row["task"][field]
        if sha(old) != row["field_sha256"][field]:
            raise ValueError("repair base field drift %d %s" % (topic, field))
        fragment = entry["from"]
        if old.count(fragment) != 1:
            raise ValueError("repair fragment count %d for %d" % (old.count(fragment), topic))
        corrected = old.replace(fragment, entry["to"], 1)
        if corrected == old:
            raise ValueError("repair changed nothing for %d" % topic)
        for token in entry.get("require") or []:
            if token not in corrected:
                raise ValueError("repair requirement missing for %d: %r" % (topic, token))
        for token in entry.get("forbid") or []:
            if token not in old:
                raise ValueError("repair forbid token absent from original %d: %r" % (topic, token))
            if token in corrected:
                raise ValueError("repair kept forbidden token %d: %r" % (topic, token))
        if not (entry.get("reason") or "").strip():
            raise ValueError("repair reason missing for %d" % topic)
        repairs.append({
            "topicId": entry["topicId"],
            "kind": entry["kind"],
            "field": field,
            "from": fragment,
            "to": entry["to"],
            "reason": entry["reason"],
            "require": entry.get("require") or [],
            "forbid": entry.get("forbid") or [],
            "oldField": old,
            "oldFieldSha256": sha(old),
            "correctedField": corrected,
            "correctedFieldSha256": sha(corrected),
        })
    if seen != {206, 232, 267}:
        raise ValueError("repair topics mismatch: %r" % sorted(seen))
    return repairs, sha(raw)


def expected_stdout(entry: dict) -> str:
    original = entry["originalOutput"]
    exercise = entry["exerciseOutput"]
    if not original or not exercise:
        raise ValueError("empty output block")
    return original + "\n" + exercise + "\n"


def git_head() -> str:
    head = CORE / ".git" / "HEAD"
    if not head.exists():
        return "unknown"
    value = head.read_text(encoding="utf-8").strip()
    if value.startswith("ref:"):
        ref = CORE / ".git" / value.split(":", 1)[1].strip()
        if ref.exists():
            return ref.read_text(encoding="utf-8").strip()
        packed = CORE / ".git" / "packed-refs"
        if packed.exists():
            for line in packed.read_text(encoding="utf-8").splitlines():
                if line.endswith(value.split(":", 1)[1].strip()):
                    return line.split(" ", 1)[0]
    return value


def core_guard(source: dict, topic: int, layer: str) -> dict:
    record = source.get(layer) or {}
    path = record.get("path")
    file_sha = record.get("file_sha256")
    if not path or not file_sha:
        raise ValueError("missing core guard %s for %d" % (layer, topic))
    target = CORE / path
    if not target.is_file():
        raise ValueError("missing core file %s" % path)
    live = sha(target.read_bytes())
    if live != file_sha:
        raise ValueError("core drift on %s for %d" % (path, topic))
    return {"path": path, "fileSha256": file_sha}


def main() -> int:
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    spec = load_spec()
    repairs, repairs_sha = build_repairs(sources)
    cases_dir = BATCH_I / "cases"
    cases_dir.mkdir(exist_ok=True)

    cases = []
    for topic in TOPICS:
        entry = spec[str(topic)]
        row = sources[str(topic)]
        primary = row["primary_source"]
        task = row["task"]

        if sha(primary) != row["primary_source_sha256"]:
            raise ValueError("primary hash drift for %d" % topic)
        if task_sha(task) != row["task_sha256"]:
            raise ValueError("task hash drift for %d" % topic)
        field = row["field_sha256"]
        for name, digest in field.items():
            if name not in task:
                raise ValueError("missing task field %s for %d" % (name, topic))
            if sha(task[name]) != digest:
                raise ValueError("field hash drift %s for %d" % (name, topic))

        source, assembly = build_source(topic, entry, primary)
        case_dir = cases_dir / ("java-exercise-%d" % topic)
        case_dir.mkdir(exist_ok=True)
        stdout = expected_stdout(entry)
        exercise_text = "\n".join(dedent_lines(entry["exercise"]))

        (case_dir / "Main.java").write_text(source + "\n", encoding="utf-8", newline="\n")
        source_sha = sha(source + "\n")

        case = {
            "caseId": "java-exercise-%d" % topic,
            "topicId": topic,
            "topicIndex": topic,
            "taskIndex": 0,
            "kind": "positive",
            "executionStatus": "UNRUN",
            "actualCompileExit": None,
            "actualRuntimeExit": None,
            "actualStdout": None,
            "actualStderr": None,
            "runtimeExecutionAllowed": False,
            "javaValidityProved": False,
            "source": source,
            "sourceSha256": source_sha,
            "originalPrimarySource": primary,
            "originalPrimarySourceSha256": row["primary_source_sha256"],
            "originalTask": task,
            "originalTaskSha256": row["task_sha256"],
            "originalFieldSha256": field,
            "originalTitle": row.get("title"),
            "originalAnswer": task.get("answer"),
            "originalHint": task.get("hint"),
            "originalPrompt": task.get("prompt"),
            "adaptation": exercise_text,
            "adaptationSha256": sha(exercise_text),
            "anchorKey": row.get("anchor_key"),
            "anchorPrimarySourceLine": row.get("existing_source_context_anchor"),
            "contextInsertionPlan": row.get("context_insertion_plan"),
            "requiredAssertions": row.get("required_assertions"),
            "assembly": assembly,
            "assertions": [line.strip() for line in dedent_lines(entry["exercise"])
                           if "require(" in line],
            "expectedStdout": stdout,
            "expectedStdoutSha256": sha(stdout),
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
        }
        case["coreGuards"] = [
            core_guard(row, topic, "legacy"),
            core_guard(row, topic, "aggregate"),
            core_guard(row, topic, "authoring"),
        ]
        cases.append(case)

    manifest = {
        "batch": "java-exercise-batch-i",
        "schemaVersion": 1,
        "status": "SOURCE_READY_UNRUN",
        "caseCount": len(cases),
        "positiveCaseCount": len(cases),
        "negativeControlCount": 0,
        "topicIds": TOPICS,
        "baseInventory": BASE_INVENTORY,
        "baseInventorySha256": sha(SOURCES.read_bytes()),
        "coreHead": git_head(),
        "repairsSha256": repairs_sha,
        "repairCount": len(repairs),
        "candidateTaskRepairs": repairs,
        "execution": {"compile": "UNRUN", "runtime": "UNRUN", "ohos": "UNRUN"},
        "javaAllocation": None,
        "helperContract": "run_java_exercises_jdk17.py",
        "javacArgs": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
        "cases": cases,
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (BATCH_I / "manifest.json").write_text(text, encoding="utf-8", newline="\n")

    print("cases: %d" % len(cases))
    for case in cases:
        print("  %s sourceSha=%s stdoutLines=%d"
              % (case["caseId"], case["sourceSha256"][:16],
                 case["expectedStdout"].count("\n")))
    print("manifest sha256: %s" % sha(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())