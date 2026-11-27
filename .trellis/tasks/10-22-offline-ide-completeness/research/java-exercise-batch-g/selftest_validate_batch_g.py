#!/usr/bin/env python3
"""Negative-control self-test for validate_batch_g.py.

Copies the batch directory and the inventory snapshot into an isolated system
temp layout, then mutates copies to prove the validator detects each defect
class. Never touches the real repo files.

Run:
    python selftest_validate_batch_g.py
Exit 0 = clean copy passed and every negative control was detected.
"""

from __future__ import annotations

import hashlib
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
    batch = os.path.join(research, "java-exercise-batch-g")
    shutil.copytree(HERE, batch, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(INVENTORY, os.path.join(research, os.path.basename(INVENTORY)))
    return batch


def run_validator(batch: str):
    proc = subprocess.run(
        [sys.executable, os.path.join(batch, "validate_batch_g.py")],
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


def find_case(data, cid):
    for case in data["cases"]:
        if case["caseId"] == f"java-exercise-{cid}":
            return case
    raise SystemExit(f"case {cid} not found")


def read_source(batch: str, case) -> str:
    path = os.path.join(batch, case["source"])
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_source(batch: str, case, text: str) -> None:
    path = os.path.join(batch, case["source"])
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def mutate_duplicate_id(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"].append(dict(data["cases"][0]))
    save_manifest(batch, data)


def mutate_missing_file(batch: str) -> None:
    os.remove(os.path.join(batch, "cases", "java-exercise-167", "Main.java"))


def mutate_malformed_path(batch: str) -> None:
    data = load_manifest(batch)
    data["cases"][0]["source"] = "../escape/Main.java"
    save_manifest(batch, data)


def mutate_source_drift(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-168", "Main.java")
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write("// drift\n")


def mutate_crlf(batch: str) -> None:
    path = os.path.join(batch, "cases", "java-exercise-169", "Main.java")
    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text.replace("\n", "\r\n"))


def mutate_assembly(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "172")
    case["assembly"][0]["new"] = case["assembly"][0]["new"] + "    \n"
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


def mutate_missing_repair(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "178")["taskWordingRepairs"] = []
    save_manifest(batch, data)


def mutate_repair_semicolon(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "179")["taskWordingRepairs"][0] += "；"
    save_manifest(batch, data)


def mutate_missing_repair_doc(batch: str) -> None:
    os.remove(os.path.join(batch, "wording-repairs-zh.md"))


def mutate_answer_unbound(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "177")["answerBound"] = "String clean = new String(withBom)"
    save_manifest(batch, data)


def mutate_answer_form(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "169")["answerForm"] = "snippet"
    save_manifest(batch, data)


def mutate_answer_dropped_from_source(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "177")
    text = read_source(batch, case)
    replaced = text.replace(
        "String clean = new String(stripBom(withBom), StandardCharsets.UTF_8);",
        "String clean = new String(withBom, StandardCharsets.UTF_8);",
    )
    write_source(batch, case, replaced)


def mutate_missing_answer_repair(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "178")
    case["candidateTaskRepairs"] = {}
    case["correctedAnswerFragment"] = ""
    case["correctedAnswerFragmentSha256"] = ""
    case["answerProvenance"] = "corrected"
    save_manifest(batch, data)


def mutate_corrected_answer_hash(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "179")["correctedAnswerFragmentSha256"] = "0" * 64
    save_manifest(batch, data)


def mutate_corrected_answer_equals_raw(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "179")
    raw_answer = case["originalAnswerFragment"]
    case["correctedAnswerFragment"] = raw_answer
    case["correctedAnswerFragmentSha256"] = hashlib.sha256(raw_answer.encode("utf-8")).hexdigest()
    case["candidateTaskRepairs"]["answer"] = raw_answer
    case["candidateTaskRepairs"]["candidateAnswerSha256"] = hashlib.sha256(
        raw_answer.encode("utf-8")).hexdigest()
    save_manifest(batch, data)


def mutate_candidate_original_answer(batch: str) -> None:
    data = load_manifest(batch)
    find_case(data, "178")["candidateTaskRepairs"]["originalAnswer"] = 'String text = "x";'
    save_manifest(batch, data)


def mutate_corrected_answer_removed_from_source(batch: str) -> None:
    data = load_manifest(batch)
    case = find_case(data, "170")
    text = read_source(batch, case)
    replaced = text.replace(
        'System.out.println((char) observed.get() + " remaining=" + observed.remaining());',
        "System.out.println(observed.get());",
    )
    write_source(batch, case, replaced)


CONTROLS = [
    ("duplicate caseId", mutate_duplicate_id, "duplicate"),
    ("missing case file", mutate_missing_file, "source file missing"),
    ("malformed path", mutate_malformed_path, "malformed or unsafe source path"),
    ("case source drift", mutate_source_drift, "sourceSha256 mismatch"),
    ("CRLF source", mutate_crlf, "source is not LF-normalized"),
    ("assembly mismatch", mutate_assembly, "assembly ops do not reproduce"),
    ("recorded core hash drift", mutate_core_hash, "core source drift detected"),
    ("extra case file", mutate_extra_file, "extra case files not in manifest"),
    ("missing required wording repair", mutate_missing_repair, "required wording repair is not recorded"),
    ("semicolon in wording repair", mutate_repair_semicolon, "wording repair uses a semicolon"),
    ("missing wording repairs doc", mutate_missing_repair_doc, "wording-repairs-zh.md is missing"),
    ("answer binding rewritten", mutate_answer_unbound, "answerBound does not match the effective answer"),
    ("unknown answer form", mutate_answer_form, "is not recognized"),
    ("answer removed from source", mutate_answer_dropped_from_source, "effective answer is not bound verbatim"),
    ("missing corrected answer field", mutate_missing_answer_repair, "required corrected answer field is not recorded"),
    ("corrected answer hash mismatch", mutate_corrected_answer_hash, "correctedAnswerFragmentSha256 mismatch"),
    ("corrected answer equals raw", mutate_corrected_answer_equals_raw, "corrected answer is identical to the raw answer"),
    ("candidate original answer drift", mutate_candidate_original_answer, "candidate originalAnswer differs from the provenance answer"),
    ("corrected answer removed from source", mutate_corrected_answer_removed_from_source, "effective answer is not bound verbatim"),
]


def main() -> int:
    failures = []
    with tempfile.TemporaryDirectory(prefix="batch-g-selftest-") as root:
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