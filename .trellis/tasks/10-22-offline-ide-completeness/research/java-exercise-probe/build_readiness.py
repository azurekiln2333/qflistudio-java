"""Build the frozen readiness artifact for the Java exercise probe.

Read-only against core, batch-a and v2. Writes only `readiness.json` under this
directory. Runs no Java, Dart, SDK, WSL, build or device command.

The artifact binds, for every accepted case, the exact source bytes, primary
source, assembly steps, expected stdout and task hashes, plus the helper,
supervisor, core and inventory identities. A single canonical digest covers the
whole document so a later probe can refuse any drift. Superseded v2 manifests are
listed under `rejected` and are refused outright.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

PROBE_DIR = Path(__file__).resolve().parent
RESEARCH = PROBE_DIR.parent
BATCHES = [
    {"name": "java-exercise-batch-a", "schema": "batch-a",
     "manifest": "java-exercise-batch-a/manifest.json", "appendNewline": False},
    {"name": "java-exercise-v2", "schema": "v2",
     "manifest": "java-exercise-v2/manifest.json", "appendNewline": True},
]
V2_CORRECTIONS = "java-exercise-v2/corrections.json"
INVENTORY = "java-exercise-remaining-contexts-20261024.json"
FROZEN_V1_MANIFEST = "java-exercise-semantic-cases/manifest.json"
HELPERS = ["run_java_shared_debugger_jdk17.py", "run_java_exercises_jdk17.py"]
SUPERVISOR = ["run_java_host_window.py", "java_windows_job.py"]
CORE_FILES = [
    "assets/tutorials/java.json",
    "assets/content/tutorials.json",
    "assets/content/examples.json",
    "tool/java_content/java_topics.dart",
    "tool/java_content/java_topics_collections.dart",
    "tool/java_content/java_topics_io_time.dart",
    "tool/java_content/java_topics_language.dart",
]
PINNED = {
    "run_java_shared_debugger_jdk17.py": "3f8c4f65e49aade88bc8471328b62aafa4ea8ad353745d288a3c82eca9da9a79",
    "run_java_exercises_jdk17.py": "5fbdaa0b2732f2db59cc284544679238e05f6cbfd26ef56dfe1a6aef3875846a",
    "run_java_host_window.py": "08b718a3adf915b9d766f3f03996dcc52c82fd89c7cd7ce771165e3b1aaddfa9",
    "java_windows_job.py": "9648d98dc7fba26a0cdeaa3427491038e1d4b312fed4ea8a0f699c3692218359",
    "java-exercise-semantic-cases/manifest.json":
        "9a4933f43ca756709ab32668bfb6ac8aa107ab2404e623de1dbd28d323eaf270",
}
# The host publication runner is final at `08b718a3...`; the probe pins it and
# refuses any other bytes.
# Superseded inputs. The probe must refuse these bytes, not silently re-freeze them.
REJECTED = {
    "java-exercise-v2/manifest.json": [
        "4efe53857dfb75fa4108835749ea73e269dab55e360e24bd7d22454022ac31f1",
        "bba1d01cbfee66d52617778bbbd1921d6e8fc960a47849b38f7dbb0b5cb7f194",
    ],
    "java-exercise-v2/corrections.json": [
        "ddb0cabf6543e7be4b2ca9c163d89725268ce2dd41d0abe01f10632929c7a1a9",
        "5cb6e5f3458dc95017d00764b130b5698d33e82dfd086947451eb91f531d7467",
    ],
}
EXPECTED_147_PREFIX = (
    "repeated=[2, 20, 4, 40, 6, 60]\n"
    "pairs=[v1, v2, v3, v4, v5, big5, v6, big6]\n"
    "count=8\n"
    "viaStream=[2, 4, 6]\n"
)
EXPECTED_171_OBSERVABLES = ("position=10\n", "remaining=10\n", "viewLimit=2\n",
                            "firstTwo=7,9\n", "tail=0,0\n")


def digest(data) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def find_core() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "qfli_studio_core"
        if (candidate / "assets" / "tutorials" / "java.json").is_file():
            return candidate
    raise SystemExit("Cannot locate qfli_studio_core sibling checkout")


def read_text(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def read_git_head(repo: Path) -> str:
    git = repo / ".git"
    if git.is_file():
        line = git.read_text(encoding="utf-8").strip()
        require(line.startswith("gitdir: "), "Unsupported .git file")
        git = (repo / line[len("gitdir: "):]).resolve()
    head = (git / "HEAD").read_text(encoding="utf-8").strip()
    if not head.startswith("ref: "):
        return head
    ref = head[len("ref: "):]
    ref_path = git / ref
    if ref_path.is_file():
        return ref_path.read_text(encoding="utf-8").strip()
    packed = git / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="utf-8").splitlines():
            if line.endswith(" " + ref):
                return line.split(" ", 1)[0]
    raise ValueError("Cannot resolve git ref " + ref)


def exact_replace(source: str, old: str, new: str) -> str:
    require(bool(old) and source.count(old) == 1, "missing/repeated assembly anchor")
    return source.replace(old, new, 1)


def assemble(primary: str, assembly) -> str:
    text = primary
    for step in assembly:
        require(step.get("operation") == "unique-exact-replacement", "unsupported assembly operation")
        text = exact_replace(text, step["old"], step["new"])
    return text


def refuse_rejected(relative: str, digest_value: str):
    require(digest_value not in REJECTED.get(relative, []),
            "refusing superseded input " + relative + " " + digest_value)


def verify_expected(case_id: str, expected_stdout: str, compile_exit, runtime_exit, allowed):
    require(isinstance(expected_stdout, str) and expected_stdout.endswith("\n"),
            "expected stdout not newline-terminated " + case_id)
    require(compile_exit == 0 and runtime_exit == 0 and allowed is True,
            "unexpected expectations " + case_id)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PROBE_DIR / "readiness.json")
    parser.add_argument("--freeze", action="store_true",
                        help="write FROZEN_UNRUN; default is SOURCE_REFREEZE_REQUIRED")
    args = parser.parse_args()
    out = args.out.resolve()
    require(out.parent == PROBE_DIR, "readiness output must stay in the probe directory")
    core = find_core()
    repo = core.parent / "qfli_java"

    legacy = json.loads((core / "assets/tutorials/java.json").read_text(encoding="utf-8"))
    legacy_rows = {int(r["id"].rsplit("-", 1)[1]): r for ch in legacy["chapters"] for r in ch["lessons"]}
    v2_corrections_bytes = (RESEARCH / V2_CORRECTIONS).read_bytes()
    refuse_rejected(V2_CORRECTIONS, digest(v2_corrections_bytes))
    v2_corrections = json.loads(v2_corrections_bytes)
    corrections = {int(c["topicId"].rsplit("-", 1)[1]): c for c in v2_corrections["corrections"]}

    inventory_path = RESEARCH / INVENTORY
    inventory_sha = digest(inventory_path.read_bytes())
    require(inventory_sha == v2_corrections["frozenSnapshotSha256"], "inventory hash disagrees with v2 snapshot")

    cases, negative_controls, batches = [], [], []
    for batch in BATCHES:
        manifest_path = RESEARCH / batch["manifest"]
        manifest_bytes = manifest_path.read_bytes()
        manifest_sha = digest(manifest_bytes)
        refuse_rejected(batch["manifest"], manifest_sha)
        manifest = json.loads(manifest_bytes)
        require(manifest["executionStatus"] == "UNRUN" and manifest["hostGatePassed"] is False
                and manifest["ohosGatePassed"] is False, batch["name"] + " must stay UNRUN")
        if batch["schema"] == "batch-a":
            require(manifest["batch"] == batch["name"], "batch-a name drift")
            require(manifest["baseInventorySha256"] == inventory_sha, "batch-a inventory hash drift")
        else:
            require(manifest["correctionsSha256"] == digest(v2_corrections_bytes), "v2 corrections hash drift")
            require(manifest.get("negativeControlCount") == 1, "v2 negative control count drift")
        batches.append({"name": batch["name"], "schema": batch["schema"],
                        "manifest": batch["manifest"], "manifestSha256": manifest_sha,
                        "caseCount": len(manifest["cases"]),
                        "negativeControlCount": len(manifest.get("negativeControls", [])),
                        "appendNewline": batch["appendNewline"]})
        batch_root = manifest_path.parent
        for case in manifest["cases"]:
            topic = int(case["topicId"].rsplit("-", 1)[1])
            source_rel = (Path(batch["manifest"]).parent / case["source"]).as_posix()
            source_path = RESEARCH / source_rel
            source_text = read_text(source_path)
            require(digest(source_text) == case["sourceSha256"], "source hash drift " + case["caseId"])
            if batch["schema"] == "batch-a":
                primary = case["originalPrimarySource"]
                require(digest(primary) == case["originalPrimarySourceSha256"],
                        "primary hash drift " + case["caseId"])
                original_task = legacy_rows[topic]["tasks"][0]
                require(digest(canonical(original_task)) == case["originalTaskSha256"],
                        "original task hash drift " + case["caseId"])
                require({field: digest(original_task[field]) for field in ("prompt", "hint", "answer")}
                        == case["originalFieldSha256"], "field hash drift " + case["caseId"])
                corrected_task, corrected_sha = None, None
            else:
                primary = legacy_rows[topic]["code"]
                require(digest(primary) == case["originalPrimarySourceSha256"],
                        "primary hash drift " + case["caseId"])
                correction = corrections[topic]
                original_task = correction["oldTask"]
                require(digest(canonical(original_task)) == case["originalTaskSha256"],
                        "original task hash drift " + case["caseId"])
                corrected_task = correction["correctedTask"]
                corrected_sha = case["correctedTaskSha256"]
                require(digest(canonical(corrected_task)) == corrected_sha,
                        "corrected task hash drift " + case["caseId"])
            assembled = assemble(primary, case["assembly"])
            expect_newline = "\n" if batch["appendNewline"] else ""
            require(source_text == assembled + expect_newline, "assembly replay mismatch " + case["caseId"])
            verify_expected(case["caseId"], case["expectedStdout"], case["expectedCompileExit"],
                            case["expectedRuntimeExit"], case["runtimeExecutionAllowed"])
            require(case["kind"] == "positive-runtime", "unexpected case kind " + case["caseId"])
            require(case["executionStatus"] == "UNRUN" and case["actualStdout"] is None
                    and case["actualCompileExit"] is None and case["actualRuntimeExit"] is None,
                    "case not UNRUN " + case["caseId"])
            if topic == 147:
                require(case["expectedStdout"].startswith(EXPECTED_147_PREFIX),
                        "147 expected stdout must keep the primary output first")
            if topic == 171:
                for token in EXPECTED_171_OBSERVABLES:
                    require(token in case["expectedStdout"], "171 expected stdout missing " + token.strip())
            cases.append({
                "caseId": case["caseId"], "topicId": case["topicId"], "batch": batch["name"],
                "kind": case["kind"], "standalone": False,
                "appendNewline": batch["appendNewline"],
                "source": source_rel, "sourceSha256": case["sourceSha256"],
                "originalPrimarySource": primary,
                "originalPrimarySourceSha256": case["originalPrimarySourceSha256"],
                "originalTask": original_task,
                "originalTaskSha256": case["originalTaskSha256"],
                "originalFieldSha256": case.get("originalFieldSha256"),
                "correctedTask": corrected_task, "correctedTaskSha256": corrected_sha,
                "assembly": case["assembly"], "assertions": case["assertions"],
                "expectedStdout": case["expectedStdout"],
                "expectedCompileExit": case["expectedCompileExit"],
                "expectedRuntimeExit": case["expectedRuntimeExit"],
                "runtimeExecutionAllowed": case["runtimeExecutionAllowed"],
                "manifestCaseSha256": digest(canonical(case)),
            })
        for control in manifest.get("negativeControls", []):
            source_rel = (Path(batch["manifest"]).parent / control["source"]).as_posix()
            source_path = RESEARCH / source_rel
            source_text = read_text(source_path)
            require(digest(source_text) == control["sourceSha256"],
                    "negative control source drift " + control["caseId"])
            verify_expected(control["caseId"], control["expectedStdout"], control["expectedCompileExit"],
                            control["expectedRuntimeExit"], control["runtimeExecutionAllowed"])
            require(control["kind"] == "negative-runtime", "negative control kind drift")
            require(control["executionStatus"] == "UNRUN" and control["actualStdout"] is None
                    and control["actualCompileExit"] is None and control["actualRuntimeExit"] is None,
                    "negative control not UNRUN " + control["caseId"])
            negative_controls.append({
                "caseId": control["caseId"], "topicId": control["topicId"], "batch": batch["name"],
                "kind": control["kind"], "standalone": True, "appendNewline": False,
                "source": source_rel, "sourceSha256": control["sourceSha256"],
                "originalPrimarySource": None, "originalPrimarySourceSha256": None,
                "originalTask": None, "originalTaskSha256": None, "originalFieldSha256": None,
                "correctedTask": None, "correctedTaskSha256": None,
                "assembly": [], "assertions": control["assertions"],
                "purpose": control.get("purpose"),
                "expectedStdout": control["expectedStdout"],
                "expectedCompileExit": control["expectedCompileExit"],
                "expectedRuntimeExit": control["expectedRuntimeExit"],
                "runtimeExecutionAllowed": control["runtimeExecutionAllowed"],
                "manifestCaseSha256": digest(canonical(control)),
            })

    require(len(cases) == 13, "expected 13 positive cases")
    require(len(negative_controls) == 1, "expected one negative control")
    require(len({case["caseId"] for case in cases + negative_controls}) == 14, "duplicate case id")
    require(len({case["topicId"] for case in cases}) == 13, "duplicate topic id")

    helpers = {name: digest((RESEARCH / name).read_bytes()) for name in HELPERS}
    supervisor = {name: digest((RESEARCH / name).read_bytes()) for name in SUPERVISOR}
    core_files = {name: digest((core / name).read_bytes()) for name in CORE_FILES}
    frozen_v1 = digest((RESEARCH / FROZEN_V1_MANIFEST).read_bytes())
    for name, expected in PINNED.items():
        actual = frozen_v1 if name.startswith("java-exercise-") else (helpers.get(name) or supervisor.get(name))
        require(actual == expected, "pinned identity changed: " + name)

    document = {
        "schemaVersion": 1,
        "kind": "java-exercise-probe-readiness",
        "task": ".trellis/tasks/10-22-offline-ide-completeness",
        "status": "FROZEN_UNRUN" if args.freeze else "SOURCE_REFREEZE_REQUIRED",
        "refreeze": {
            "required": not args.freeze,
            "reason": ("final publication runner reviewed and released" if args.freeze
                       else "run_java_host_window.py is owned by the host-publication-v2 agent; "
                            "new runner review is pending"),
            "historicalSupervisorSha256": {
                "run_java_host_window.py":
                    "8d24ed70d6703c647ef24f00f28d29f4c2c568c809dd32910a55ef8665237d35",
                "java_windows_job.py":
                    "9648d98dc7fba26a0cdeaa3427491038e1d4b312fed4ea8a0f699c3692218359",
            },
            "observedSupervisorSha256": supervisor,
            "blockedUntil": None if args.freeze else "new host runner review completes",
        },
        "positiveCaseCount": len(cases),
        "negativeControlCount": len(negative_controls),
        "caseCount": len(cases) + len(negative_controls),
        "baseInventory": INVENTORY,
        "baseInventorySha256": inventory_sha,
        "inputs": {
            INVENTORY: inventory_sha,
            V2_CORRECTIONS: digest(v2_corrections_bytes),
        },
        "repoHead": read_git_head(repo),
        "coreHead": read_git_head(core),
        "helpers": helpers,
        "supervisor": supervisor,
        "coreFiles": core_files,
        "frozenV1ManifestSha256": frozen_v1,
        "rejected": REJECTED,
        "batches": batches,
        "cases": cases,
        "negativeControls": negative_controls,
    }
    document["readinessDigest"] = digest(canonical(document))
    payload = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    pending = out.with_name(out.name + ".part")
    pending.write_text(payload, encoding="utf-8", newline="\n")
    pending.replace(out)
    print(json.dumps({
        "out": str(out),
        "caseCount": document["caseCount"],
        "positiveCaseCount": document["positiveCaseCount"],
        "negativeControlCount": document["negativeControlCount"],
        "readinessDigest": document["readinessDigest"],
        "batches": [batch["name"] for batch in batches],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
