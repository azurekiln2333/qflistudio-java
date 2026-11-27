#!/usr/bin/env python3
"""Negative-control self-test for validate_batch_h.py.

Copies the batch directory and the inventory snapshot into an isolated system
temp layout, then mutates copies to prove the validator detects each defect
class. Never touches the real repo files.

Run:
    python selftest_validate_batch_h.py
Exit 0 = every negative control was detected and the clean copy passed.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(RESEARCH, "java-exercise-remaining-contexts-20261024.json")


def build_layout(root: str) -> str:
    research = os.path.join(root, "research")
    os.makedirs(research, exist_ok=True)
    batch = os.path.join(research, "java-exercise-batch-h")
    shutil.copytree(HERE, batch, ignore=shutil.ignore_patterns("__pycache__", "_probe_*.py", "_fix*.py"))
    shutil.copy2(INVENTORY, os.path.join(research, os.path.basename(INVENTORY)))
    return batch


def run_validator(batch: str):
    proc = subprocess.run(
        [sys.executable, os.path.join(batch, "validate_batch_h.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def load_manifest(batch: str):
    with open(os.path.join(batch, "manifest.json"), "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_manifest(batch: str, data) -> None:
    with open(os.path.join(batch, "manifest.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
        handle.write("\n")


def index_of(data, cid):
    return next(i for i, c in enumerate(data["cases"]) if c["caseId"].endswith(cid))


def mutate_duplicate_id(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"].append(dict(data["cases"][0]))
    save_manifest(batch, data)


def mutate_missing_file(batch: str) -> None:
    os.remove(os.path.join(batch, "cases", "java-exercise-189", "Main.java"))


def mutate_malformed_path(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][0]["source"] = "../escape/Main.java"
    save_manifest(batch, data)


def mutate_source_drift(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-201", "Main.java")
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write("// drift\n")


def mutate_crlf(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-190", "Main.java")
    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text.replace("\n", "\r\n"))


def mutate_assembly(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][1]["assembly"][0]["new"] = data["cases"][1]["assembly"][0]["new"] + "    \n"
    save_manifest(batch, data)


def mutate_core_hash(batch: str) -> None:
    data = load_manifest(batch)
    data["coreSourceFiles"][0]["sha256"] = "0" * 64
    save_manifest(batch, data)


def mutate_extra_file(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-999", "Main.java")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("public class Main {}\n")


def mutate_print_overflow(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "186")]
    case["expectedStdout"] = "\n".join(case["expectedStdout"].splitlines()[:2]) + "\n"
    save_manifest(batch, data)


def mutate_label_order(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "190")]
    lines = case["expectedStdout"].splitlines()
    lines[0], lines[1] = lines[1], lines[0]
    case["expectedStdout"] = "\n".join(lines) + "\n"
    save_manifest(batch, data)


def mutate_base_inventory(batch: str) -> None:
    data = load_manifest(batch)
    data["baseInventorySha256"] = "0" * 64
    save_manifest(batch, data)


def mutate_missing_require(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "200")]
    case["assembly"][0]["new"] = "public class Main {\n"
    save_manifest(batch, data)
    path = os.path.join(batch, case["source"])
    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    text = text.replace(
        "    static void require(boolean condition, String message) {\n"
        "        if (!condition) {\n"
        "            throw new AssertionError(message);\n"
        "        }\n"
        "    }\n\n",
        "",
    )
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def mutate_applied_to_core(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][3]["appliedToCore"] = True
    save_manifest(batch, data)


def mutate_applied_to_other_batches(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][4]["appliedToOtherBatches"] = True
    save_manifest(batch, data)


def mutate_missing_stdout_model(batch: str) -> None:
    data = load_manifest(batch)
    del data["cases"][5]["stdoutModel"]
    save_manifest(batch, data)


def mutate_cross_batch_guard(batch: str) -> None:
    data = load_manifest(batch)
    data["frozenV1"] = {"manifest.json": "0" * 64}
    save_manifest(batch, data)


def mutate_frozen_batch_f_guard(batch: str) -> None:
    data = load_manifest(batch)
    data["frozenBatchF"] = {"manifest.json": "0" * 64}
    save_manifest(batch, data)


def mutate_cross_batch_dependency(batch: str) -> None:
    data = load_manifest(batch)
    data["crossBatchDependencies"] = ["java-exercise-batch-f"]
    save_manifest(batch, data)


def mutate_required_assertions(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "186")]
    case["inventoryRequiredAssertions"] = ["tampered requirement text"]
    save_manifest(batch, data)


def mutate_filesystem_cases(batch: str) -> None:
    data = load_manifest(batch)
    data["requiredExecution"]["filesystemCases"] = ["193"]
    save_manifest(batch, data)


def mutate_timezone_cases(batch: str) -> None:
    data = load_manifest(batch)
    data["requiredExecution"]["timezoneSensitiveCases"] = []
    save_manifest(batch, data)


def mutate_external_value_cases(batch: str) -> None:
    data = load_manifest(batch)
    data["requiredExecution"]["externalValueCases"] = ["186"]
    save_manifest(batch, data)


def mutate_wrong_stdout_value(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "186")]
    case["expectedStdout"] = case["expectedStdout"].replace(
        "bytes=32\n", "bytes=16\n"
    )
    save_manifest(batch, data)


def mutate_stdout_fact_value(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "186")]
    for fact in case["stdoutFacts"]:
        if fact["label"] == "bytes=":
            fact["value"] = "16"
    save_manifest(batch, data)


def mutate_exclusive_prints(batch: str) -> None:
    data = load_manifest(batch)
    case = data["cases"][index_of(data, "198")]
    case["exclusivePrints"] = 0
    save_manifest(batch, data)


CONTROLS = [
    ("duplicate caseId", mutate_duplicate_id, "duplicate"),
    ("missing case file", mutate_missing_file, "source file missing"),
    ("malformed path", mutate_malformed_path, "malformed or unsafe source path"),
    ("case source drift", mutate_source_drift, "sourceSha256 mismatch"),
    ("CRLF source", mutate_crlf, "source is not LF-normalized"),
    ("assembly mismatch", mutate_assembly, "assembly ops do not reproduce"),
    ("recorded core hash drift", mutate_core_hash, "core source drift detected"),
    ("extra case file", mutate_extra_file, "extra case files not in manifest"),
    ("println overflow", mutate_print_overflow, "println calls exceed the budget"),
    ("print label order", mutate_label_order, "are not a subsequence of source labels"),
    ("base inventory drift", mutate_base_inventory, "baseInventorySha256 does not match"),
    ("missing require helper", mutate_missing_require, "require helper is missing"),
    ("applied-to-core claim", mutate_applied_to_core, "claims an applied core change"),
    (
        "applied-to-other-batches claim",
        mutate_applied_to_other_batches,
        "claims an applied cross-batch change",
    ),
    ("missing stdoutModel", mutate_missing_stdout_model, "no stdoutModel recorded"),
    ("cross-batch guard added", mutate_cross_batch_guard, "must not carry a frozenV1 guard"),
    ("frozen batch F guard added", mutate_frozen_batch_f_guard, "must not carry a frozenBatchF guard"),
    ("cross-batch dependency declared", mutate_cross_batch_dependency, "crossBatchDependencies is not empty"),
    ("inventory required assertions drift", mutate_required_assertions, "required assertions differ from the inventory"),
    ("filesystem case list drift", mutate_filesystem_cases, "filesystemCases list drifted"),
    ("timezone case list drift", mutate_timezone_cases, "timezoneSensitiveCases list drifted"),
    ("external value case list drift", mutate_external_value_cases, "externalValueCases list drifted"),
    (
        "wrong expected stdout value",
        mutate_wrong_stdout_value,
        "stdout fact 'bytes=' says '32' but expected stdout says '16'",
    ),
    (
        "stdout fact value drift",
        mutate_stdout_fact_value,
        "stdout fact 'bytes=' says '16' but expected stdout says '32'",
    ),
    ("exclusive print budget tampered", mutate_exclusive_prints, "println calls exceed the budget"),
]


def main() -> int:
    failures = []
    with tempfile.TemporaryDirectory(prefix="batch-h-selftest-") as root:
        clean = build_layout(os.path.join(root, "clean"))
        code, out = run_validator(clean)
        ok = code == 0 and "ALL INTEGRITY CHECKS PASSED" in out
        print(f"{'ok  ' if ok else 'FAIL'} clean copy passes baseline validation")
        if not ok:
            failures.append("clean baseline")
            print(out)

        for index, (name, mutate, needle) in enumerate(CONTROLS):
            batch = build_layout(os.path.join(root, f"m{index}"))
            mutate(batch)
            code, out = run_validator(batch)
            detected = code != 0 and needle in out
            print(f"{'ok  ' if detected else 'FAIL'} detects {name}")
            if not detected:
                failures.append(name)
                print(out)

    if failures:
        print(f"selftest FAILED: {failures}")
        return 1
    print(f"selftest OK: clean baseline plus {len(CONTROLS)} negative controls")
    return 0


if __name__ == "__main__":
    sys.exit(main())
