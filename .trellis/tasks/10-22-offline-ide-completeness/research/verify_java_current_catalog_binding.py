"""Compare every current runnable payload to the retained actual OHOS report.

This performs no execution and does not validate changed runtime/debugger code.
"""
import hashlib
import json
from pathlib import Path

research = Path(__file__).resolve().parent
core = research.parents[3].parent / "qfli_studio_core"
evidence = research / "java-ohos-x64-catalog-final.json"
report = json.loads(evidence.read_bytes())
assert report["ok"] and report["deviceGatePassed"] and report["executionComplete"]
assert report["passedPayloads"] == 280 and report["failedPayloads"] == 0
assert report["verifiedSnippetCount"] == 1120


def group(location):
    return next(prefix for prefix in ["tutorials.entries", "examples.entries", "legacy.chapters", "legacy.examples"] if location.startswith(prefix))


proven = {}
for snippet in report["snippetResults"]:
    assert snippet["status"] == "ok" and snippet["exitCode"] == 0
    key = (group(snippet["location"]), snippet["topicId"])
    assert key not in proven
    proven[key] = snippet
assert len(proven) == 1120
paths = ["assets/content/tutorials.json", "assets/content/examples.json", "assets/tutorials/java.json"]
tutorials, examples, legacy = [json.loads((core / path).read_bytes()) for path in paths]
rows = []
for row in tutorials["entries"]:
    if row["language"] == "java":
        assert len(row["lessons"]) == 1
        rows.append(("tutorials.entries", row["id"], row["lessons"][0], "output"))
for row in examples["entries"]:
    if row["language"] == "java":
        rows.append(("examples.entries", row["sourceLessonId"], row, "expectedOutput"))
for chapter in legacy["chapters"]:
    for row in chapter["lessons"]:
        rows.append(("legacy.chapters", row["id"], row, "output"))
for row in legacy["examples"]:
    rows.append(("legacy.examples", row["sourceLessonId"], row, "output"))
matched = set()
expected_ids = {f"java-tutorial-{number:03}" for number in range(1, 281)}
for category, topic, row, output in rows:
    key = (category, topic)
    assert key not in matched
    prior = proven[key]
    assert hashlib.sha256(row["code"].encode()).hexdigest() == prior["sourceSha256"], key
    assert row[output] == prior["expectedOutput"], key
    assert row.get("inputFixtures", {}) == prior["inputFixtures"], key
    matched.add(key)
for category in ["tutorials.entries", "examples.entries", "legacy.chapters", "legacy.examples"]:
    assert {topic for prefix, topic in matched if prefix == category} == expected_ids
assert matched == proven.keys()
result = {
    "kind": "java-current-catalog-prior-ohos-binding",
    "sourceReportSha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
    "currentAssetSha256": {path: hashlib.sha256((core / path).read_bytes()).hexdigest() for path in paths},
    "logicalPrograms": 280,
    "matchedOccurrences": len(matched),
    "exactUtf8SourceExpectedOutputAndFixtures": True,
    "scope": "Current runnable catalog payloads match retained actual x86_64 OHOS execution; no new execution performed",
    "currentRuntimeDebuggerNativeDeviceGate": "OPEN; changed runtime/adapter/native code requires fresh package execution",
    "contextualExerciseSemanticsExecuted": False,
}
(research / "java-current-catalog-binding-20261024.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
