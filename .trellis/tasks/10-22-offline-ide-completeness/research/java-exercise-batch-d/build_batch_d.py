#!/usr/bin/env python3
"""Author batch D (IDs 134-143) source-only cases.

Pure Python, standard library only. No JDK, no build, no device.
Reads the frozen remaining-contexts snapshot, applies the declared exact
assembly operations from case_specs.py to each recorded primary source, writes
complete Java 17 programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_d.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import case_specs

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
V1_DIR = os.path.join(TASK_RESEARCH, "java-exercise-semantic-cases")
BATCH_A = os.path.join(TASK_RESEARCH, "java-exercise-batch-a")
CORE = "D:/MyNewProjects/qfli_studio_core"

ASSIGNED = case_specs.ASSIGNED
HELPER_TOKEN = "__HELPER__"

CORE_FILES = {
    "legacy": CORE + "/assets/tutorials/java.json",
    "aggregate": CORE + "/assets/content/tutorials.json",
    "java_topics_collections.dart": CORE + "/tool/java_content/java_topics_collections.dart",
    "java_topics.dart": CORE + "/tool/java_content/java_topics.dart",
    "java_topics_language.dart": CORE + "/tool/java_content/java_topics_language.dart",
    "java_topics_io_time.dart": CORE + "/tool/java_content/java_topics_io_time.dart",
}

HELPER = (
    "    static void require(boolean condition, String message) {\n"
    "        if (!condition) {\n"
    "            throw new AssertionError(message);\n"
    "        }\n"
    "    }\n"
    "\n"
)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def apply_ops(primary: str, ops) -> str:
    text = primary
    for op in ops:
        old = op["old"]
        new = op["new"].replace(HELPER_TOKEN, HELPER)
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"anchor count {count} != 1 for {old!r}")
        text = text.replace(old, new)
    return text


def frozen_v1_hashes():
    manifest = os.path.join(V1_DIR, "manifest.json")
    data = {"manifest.json": sha256_file(manifest)}
    with open(manifest, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    for case in payload["cases"]:
        rel = case["source"]
        data[rel] = sha256_file(os.path.join(TASK_RESEARCH, rel))
    return data


def frozen_batch_a_hashes():
    """Record the repaired batch A bytes as an observation guard; A is not edited here."""
    manifest = os.path.join(BATCH_A, "manifest.json")
    data = {"manifest.json": sha256_file(manifest)}
    with open(manifest, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    for case in payload["cases"]:
        rel = case["source"]
        data["batch-a/" + rel] = sha256_file(os.path.join(BATCH_A, rel))
    return data


def main() -> int:
    with open(INVENTORY, "r", encoding="utf-8") as handle:
        inventory = json.load(handle)
    records = {r["id"].split("-")[-1]: r for r in inventory["remaining95"]}

    cases_out = []
    for cid in ASSIGNED:
        rec = records[cid]
        primary = rec["primary_source"]
        if sha256_text(primary) != rec["primary_source_sha256"]:
            raise SystemExit(f"primary hash mismatch for {cid}")
        spec = case_specs.SPECS[cid]
        transformed = apply_ops(primary, spec["ops"])
        rel = f"cases/java-exercise-{cid}/Main.java"
        out_path = os.path.join(HERE, rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(transformed)
        cases_out.append(
            {
                "caseId": f"java-exercise-{cid}",
                "topicId": rec["id"],
                "topicIndex": rec["topic"],
                "kind": "positive-runtime",
                "executionStatus": "UNRUN",
                "actualCompileExit": None,
                "actualRuntimeExit": None,
                "actualStdout": None,
                "actualStderr": None,
                "source": rel,
                "sourceSha256": sha256_text(transformed),
                "originalPrimarySource": primary,
                "originalPrimarySourceSha256": rec["primary_source_sha256"],
                "originalTaskSha256": rec["task_sha256"],
                "originalFieldSha256": rec["field_sha256"],
                "originalAnswerFragment": rec["task"]["answer"],
                "anchorKey": rec["anchor_key"],
                "anchorLine": rec["existing_source_context_anchor"]["exact_line"],
                "anchorPrimarySourceLine": rec["existing_source_context_anchor"]["primary_source_line"],
                "contextInsertionPlan": rec["context_insertion_plan"],
                "prerequisitesCompletenessGaps": rec["prerequisites_completeness_gaps"],
                "inventoryRequiredAssertions": rec["required_assertions"],
                "authoring": rec["authoring"],
                "legacy": rec["legacy"],
                "aggregate": rec["aggregate"],
                "assembly": spec["ops"],
                "assertions": spec["assertions"],
                "expectedStdout": spec["expectedStdout"],
                "stdoutModel": spec["stdoutModel"],
                "decisions": spec["decisions"],
                "taskWordingClarification": spec["taskWordingClarification"],
                "expectedCompileExit": 0,
                "expectedRuntimeExit": 0,
                "javaValidityProved": False,
                "appliedToCore": False,
                "appliedToBatchA": False,
            }
        )

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-d",
        "scope": "internal/source-only",
        "note": "Authored transformed Java 17 programs and expected stdout. Nothing compiled or executed.",
        "baseInventory": "java-exercise-remaining-contexts-20261024.json",
        "baseInventorySha256": sha256_file(INVENTORY),
        "assignedIds": ASSIGNED,
        "caseCount": len(cases_out),
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "javaValidityProved": False,
        "appliedToCore": False,
        "appliedToBatchA": False,
        "sourceOnlyDisclaimer": (
            "Assembly integrity and hash binding only. This manifest does not prove the Java compiles, "
            "runs, or produces the listed stdout. All compile/runtime/OHOS fields are UNRUN."
        ),
        "requiredExecution": {
            "javaMajor": 17,
            "javacMajor": 17,
            "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
            "runtimeAssertions": "Explicit require throws; Java -ea is not required",
            "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
            "hostDoesNotEstablishOhos": True,
            "boundedProcessesAndConfirmedCleanupRequired": True,
        },
        "coreSourceFiles": [
            {"name": name, "path": path, "sha256": sha256_file(path)}
            for name, path in CORE_FILES.items()
        ],
        "frozenV1": frozen_v1_hashes(),
        "frozenBatchA": frozen_batch_a_hashes(),
        "cases": cases_out,
    }
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1, sort_keys=False)
        handle.write("\n")

    print(f"wrote {len(cases_out)} cases")
    print(f"manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())