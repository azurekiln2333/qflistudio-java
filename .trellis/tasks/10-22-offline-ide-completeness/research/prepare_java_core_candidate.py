"""Prepare a review-only Java patch against core HEAD; never touch its index."""
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

research = Path(__file__).resolve().parent
core = research.parents[3].parent / "qfli_studio_core"
spec = importlib.util.spec_from_file_location("exercise_patch", research / "patch_java_exercise_fields.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=core, text=True).strip()
index_before = hashlib.sha256((core / ".git/index").read_bytes()).hexdigest()
patches = []
manifest = {"baseHead": head, "scope": "Java-only review candidate; no staging/commit", "files": {}}
with tempfile.TemporaryDirectory(prefix="qfli_java_core_candidate_") as folder:
    for name, legacy in [("assets/content/tutorials.json", False), ("assets/tutorials/java.json", True)]:
        before = subprocess.check_output(["git", "show", f"{head}:{name}"], cwd=core)
        baseline = Path(folder) / Path(name).name
        baseline.write_bytes(before)
        plan = module.prepare(baseline, legacy)
        after = plan["afterBytes"]
        actual = json.loads((core / name).read_bytes())
        expected = json.loads(after)
        if legacy:
            assert actual == expected, "Unexpected Java legacy changes"
        else:
            java = lambda doc: [row for row in doc["entries"] if row["language"] == "java"]
            assert java(actual) == java(expected), "Unexpected aggregate Java changes"
        patches.extend(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True), fromfile="a/" + name, tofile="b/" + name))
        manifest["files"][name] = {"beforeSha256": hashlib.sha256(before).hexdigest(), "candidateSha256": hashlib.sha256(after).hexdigest(), "javaWorktreeMatchesCandidate": True}

owned = ["tool/java_content/java_topics_collections.dart", "tool/java_content/java_topics_io_time.dart", "test/java_content_test.dart"]
patches.append(subprocess.check_output(["git", "diff", head, "--", *owned], cwd=core).decode())
for name in owned:
    manifest["files"][name] = {"worktreeSha256": hashlib.sha256((core / name).read_bytes()).hexdigest()}
candidate = "".join(patches).encode()
target = research / "java-core-exercise-candidate.patch"
target.write_bytes(candidate)
manifest["patchSha256"] = hashlib.sha256(candidate).hexdigest()
manifest["indexUntouched"] = hashlib.sha256((core / ".git/index").read_bytes()).hexdigest() == index_before
assert manifest["indexUntouched"]
manifest["runtimeValidation"] = "PENDING; review candidate is not a test or publication attestation"
(research / "java-core-exercise-candidate.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, indent=2))
