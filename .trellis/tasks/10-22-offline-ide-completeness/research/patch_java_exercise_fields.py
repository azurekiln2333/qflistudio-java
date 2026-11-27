"""Patch exactly two contextual Java exercise fields, preserving all other bytes.

Default is a read-only preview. --apply requires the coordinator's serialized
content window. This deliberately does not run the broad Dart generator.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path


CHANGES = {
    "java-tutorial-107": (
        "prompt",
        "把 42 输出成宽度 5、右侧补零的字符串。",
        "把 42 输出成宽度 5、左侧补零的字符串。",
    ),
    "java-tutorial-161": (
        "answer",
        'Path sub = Files.createDirectories(dir.resolve("sub")); Files.delete(sub);',
        'Path sub = Files.createDirectories(dir.resolve("sub")); '
        'Path child = sub.resolve("note.txt"); '
        'Files.writeString(child, "练习", StandardCharsets.UTF_8); '
        'Files.delete(child); Files.delete(sub);',
    ),
}


def sha(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exercises(document, legacy):
    if legacy:
        lessons = [lesson for chapter in document["chapters"] for lesson in chapter["lessons"]]
        pairs = [(lesson["id"], lesson["tasks"]) for lesson in lessons]
    else:
        pairs = []
        for entry in document["entries"]:
            if entry["language"] == "java":
                require(len(entry["lessons"]) == 1, f"Unexpected lessons: {entry['id']}")
                pairs.append((entry["id"], entry["lessons"][0]["exercises"]))
    expected_ids = {f"java-tutorial-{topic:03}" for topic in range(1, 281)}
    require(len(pairs) == 280 and {key for key, _ in pairs} == expected_ids, "Java exercise IDs/count changed")
    for topic_id, tasks in pairs:
        require(len(tasks) == 1, f"Expected one contextual exercise: {topic_id}")
        require(set(tasks[0]) == {"prompt", "hint", "answer"}, f"Unexpected exercise schema: {topic_id}")
        require(all(isinstance(value, str) and value.strip() for value in tasks[0].values()), f"Empty exercise: {topic_id}")
    return dict(pairs)


def prepare(path, legacy):
    before_bytes = path.read_bytes()
    before = json.loads(before_bytes)
    tasks = exercises(before, legacy)
    expected = copy.deepcopy(before)
    expected_tasks = exercises(expected, legacy)
    replacements = []
    for topic_id, (field, old, new) in CHANGES.items():
        require(tasks[topic_id][0][field] == old, f"Unexpected baseline: {topic_id}.{field}")
        expected_tasks[topic_id][0][field] = new
        old_token = json.dumps(old, ensure_ascii=False).encode("utf-8")
        new_token = json.dumps(new, ensure_ascii=False).encode("utf-8")
        require(before_bytes.count(old_token) == 1, f"Scalar must occur exactly once: {topic_id}.{field}")
        replacements.append((before_bytes.index(old_token), old_token, new_token))

    parts = []
    untouched = []
    position = 0
    for offset, old_token, new_token in sorted(replacements):
        require(offset >= position, "Overlapping changes")
        segment = before_bytes[position:offset]
        parts.extend((segment, new_token))
        untouched.append(segment)
        position = offset + len(old_token)
    untouched.append(before_bytes[position:])
    parts.append(untouched[-1])
    after_bytes = b"".join(parts)
    after = json.loads(after_bytes)
    require(after == expected, "Changes escaped the two approved task fields")

    after_untouched = []
    position = 0
    for index, (_, _, new_token) in enumerate(sorted(replacements)):
        size = len(untouched[index])
        after_untouched.append(after_bytes[position:position + size])
        position += size + len(new_token)
    after_untouched.append(after_bytes[position:])
    require(untouched == after_untouched, "Unapproved bytes changed")

    # Reset only the approved scalar fields and compare the complete decoded
    # documents: all non-Java rows, Java code/output/fixtures, other Java tasks,
    # ordering, and every metadata field (including timestamps) must match.
    protected_after = copy.deepcopy(after)
    protected_tasks = exercises(protected_after, legacy)
    for topic_id, (field, old, _) in CHANGES.items():
        protected_tasks[topic_id][0][field] = old
    require(protected_after == before, "Protected document data changed")
    return {
        "path": path,
        "beforeBytes": before_bytes,
        "afterBytes": after_bytes,
        "after": after,
        "evidence": {
            "beforeSha256": sha(before_bytes),
            "afterSha256": sha(after_bytes),
            "beforeBytes": len(before_bytes),
            "afterBytes": len(after_bytes),
            "allUntouchedByteSegmentsEqual": True,
            "untouchedSegmentsSha256": sha(b"".join(untouched)),
            "protectedDocumentSha256": sha(canonical(before)),
            "protectedDocumentEqual": protected_after == before,
            "exerciseCount": len(tasks),
            "changedFields": [f"{topic_id}[0].{field}" for topic_id, (field, _, _) in CHANGES.items()],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-root", type=Path, default=Path(__file__).resolve().parents[4].parent / "qfli_studio_core")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    example_path = args.core_root / "assets/content/examples.json"
    examples_before = example_path.read_bytes()
    plans = [
        prepare(args.core_root / "assets/content/tutorials.json", False),
        prepare(args.core_root / "assets/tutorials/java.json", True),
    ]
    require(exercises(plans[0]["after"], False) == exercises(plans[1]["after"], True), "All 280 exercise mirrors must match")
    if args.apply:
        for plan in plans:
            require(plan["path"].read_bytes() == plan["beforeBytes"], "Asset changed after preflight; obtain a new window")
        for plan in plans:
            plan["path"].write_bytes(plan["afterBytes"])
        for plan in plans:
            require(plan["path"].read_bytes() == plan["afterBytes"], "Written asset differs from approved candidate")
    require(example_path.read_bytes() == examples_before, "Examples changed during this window")
    report = {
        "applied": args.apply,
        "scope": "Two contextual exercise scalars in two tutorial mirrors; no executable code/output changes",
        "files": {str(plan["path"].relative_to(args.core_root)).replace("\\", "/"): plan["evidence"] for plan in plans},
        "examplesUntouched": True,
        "examplesSha256": sha(examples_before),
        "exerciseMirrorParity": "280/280",
        "storedExerciseOccurrences": 560,
        "primaryProgramExecution": "Not rerun; contextual fields are not independent programs",
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
