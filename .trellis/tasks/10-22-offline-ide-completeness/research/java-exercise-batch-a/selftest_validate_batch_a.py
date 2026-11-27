#!/usr/bin/env python3
"""Negative-control self-test for validate_batch_a.py.

Copies the batch directory, the frozen v1 directory and the inventory snapshot
into an isolated system temp layout, then mutates copies to prove the validator
detects each defect class. Never touches the real repo files.

Run:
    python selftest_validate_batch_a.py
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
V1 = os.path.join(RESEARCH, "java-exercise-semantic-cases")


def build_layout(root: str) -> str:
    research = os.path.join(root, "research")
    os.makedirs(research, exist_ok=True)
    batch = os.path.join(research, "java-exercise-batch-a")
    shutil.copytree(HERE, batch, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(V1, os.path.join(research, "java-exercise-semantic-cases"))
    shutil.copy2(INVENTORY, os.path.join(research, os.path.basename(INVENTORY)))
    return batch


def run_validator(batch: str):
    proc = subprocess.run(
        [sys.executable, os.path.join(batch, "validate_batch_a.py")],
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


def mutate_duplicate_id(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"].append(dict(data["cases"][0]))
    save_manifest(batch, data)


def mutate_missing_file(batch: str) -> None:
    os.remove(os.path.join(batch, "cases", "java-exercise-103", "Main.java"))


def mutate_malformed_path(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][0]["source"] = "../escape/Main.java"
    save_manifest(batch, data)


def mutate_source_drift(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-110", "Main.java")
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write("// drift\n")


def mutate_crlf(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-105", "Main.java")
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


def mutate_v1(batch: str) -> None:
    research = os.path.dirname(batch)
    path = os.path.join(research, "java-exercise-semantic-cases", "java-exercise-107", "Main.java")
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write("// v1 change\n")


def mutate_extra_file(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-999", "Main.java")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("public class Main {}\n")


def find_case(data, cid):
    for case in data["cases"]:
        if case["caseId"] == f"java-exercise-{cid}":
            return case
    raise SystemExit(f"case {cid} not found")


def mutate_applied_to_core(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "104")["appliedToCore"] = True
    save_manifest(batch, data)


def mutate_missing_candidate_answer(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "104")["candidateTaskRepairs"]["answer"] = "System.out.println(cp);"
    save_manifest(batch, data)


def mutate_decimal_stdout(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "104")
    case["expectedStdout"] = "128512\n" + case["expectedStdout"]
    save_manifest(batch, data)


def mutate_missing_corrections_doc(batch: str) -> None:
    os.remove(os.path.join(batch, "candidate-corrections-zh.md"))


def mutate_removed_exact_statement(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "001")["solutionFragment"] = 'System.out.println("其他名字");'
    save_manifest(batch, data)


def mutate_null_fragment(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "101")["solutionFragment"] = None
    save_manifest(batch, data)


def mutate_fragment_hash(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "104")["solutionFragmentSha256"] = "0" * 64
    save_manifest(batch, data)


def mutate_source_removes_answer(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "101")
    path = os.path.join(batch, case["source"])
    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    text = text.replace(
        "System.out.println(joined.intern() == literal);",
        'System.out.println("removed");',
    )
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    save_manifest(batch, data)


CONTROLS = [
    ("duplicate caseId", mutate_duplicate_id, "duplicate"),
    ("missing case file", mutate_missing_file, "source file missing"),
    ("malformed path", mutate_malformed_path, "malformed or unsafe source path"),
    ("case source drift", mutate_source_drift, "sourceSha256 mismatch"),
    ("CRLF source", mutate_crlf, "source is not LF-normalized"),
    ("assembly mismatch", mutate_assembly, "assembly ops do not reproduce"),
    ("recorded core hash drift", mutate_core_hash, "core source drift detected"),
    ("frozen v1 change", mutate_v1, "frozen v1 changed"),
    ("extra case file", mutate_extra_file, "extra case files not in manifest"),
    ("correction marked applied to core", mutate_applied_to_core, "claims the correction was applied to core"),
    ("candidate answer prints decimal", mutate_missing_candidate_answer, "candidate answer does not print characters"),
    ("decimal expected stdout", mutate_decimal_stdout, "expected stdout does not start with the supplementary character"),
    ("missing corrections doc", mutate_missing_corrections_doc, "candidate-corrections-zh.md is missing"),
    ("exact answer fragment replaced", mutate_removed_exact_statement, "solutionFragment differs from the recorded task answer"),
    ("null solution fragment", mutate_null_fragment, "solutionFragment is null or empty"),
    ("fragment hash mismatch", mutate_fragment_hash, "solutionFragmentSha256 does not match the fragment"),
    ("source loses the answer", mutate_source_removes_answer, "solutionFragmentInSource flag disagrees with the fixture bytes"),
]


def main() -> int:
    failures = []
    with tempfile.TemporaryDirectory(prefix="batch-a-selftest-") as root:
        clean = build_layout(os.path.join(root, "clean"))
        code, out = run_validator(clean)
        ok = code == 0 and "ALL INTEGRITY CHECKS PASSED" in out
        print(f"{'ok  ' if ok else 'FAIL'} clean copy passes baseline validation")
        if not ok:
            failures.append("clean baseline")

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