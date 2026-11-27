#!/usr/bin/env python3
"""Pure Python integrity validator for java-exercise-batch-a.

Checks assembly integrity, hash binding, source drift, missing cases,
duplicate IDs and malformed paths. It does NOT compile or run Java and does
NOT prove the programs are valid Java or that the listed stdout is correct.

Run:
    python validate_batch_a.py
Exit code 0 = all integrity checks passed. Nonzero = a check failed or an
unexpected extra case file exists.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
MANIFEST = os.path.join(HERE, "manifest.json")
V1_DIR = os.path.join(TASK_RESEARCH, "java-exercise-semantic-cases")
CORE = "D:/MyNewProjects/qfli_studio_core"

ASSIGNED = ["001", "101", "102", "103", "104", "105", "106", "108", "109", "110"]
EXACT_ANSWER_FRAGMENT = ["001", "101"]
CHARACTER_SOLUTION = ["104"]
CORRECTIONS_DOC = os.path.join(HERE, "candidate-corrections-zh.md")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.checks = 0

    def check(self, condition: bool, message: str) -> None:
        self.checks += 1
        if not condition:
            self.errors.append(message)


def is_safe_relative(rel: str) -> bool:
    if not rel or os.path.isabs(rel):
        return False
    if "\\" in rel or ".." in rel.split("/"):
        return False
    if rel.startswith("/") or ":" in rel:
        return False
    return True


def apply_ops(primary: str, ops, report: Report, label: str) -> str:
    text = primary
    for index, op in enumerate(ops):
        report.check(
            op.get("operation") == "unique-exact-replacement",
            f"{label}: unsupported operation {op.get('operation')!r}",
        )
        old = op.get("old", "")
        new = op.get("new", "")
        count = text.count(old)
        report.check(count == 1, f"{label}: op{index} anchor count {count} != 1")
        if count == 1:
            text = text.replace(old, new)
    return text


def main() -> int:
    report = Report()

    with open(MANIFEST, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(INVENTORY, "r", encoding="utf-8") as handle:
        inventory = json.load(handle)
    records = {r["id"].split("-")[-1]: r for r in inventory["remaining95"]}

    cases = manifest.get("cases", [])

    # 1. Case set: no missing assigned ID, no duplicate ID, no duplicate topic.
    case_ids = [c.get("caseId") for c in cases]
    topic_ids = [c.get("topicId") for c in cases]
    report.check(len(case_ids) == len(set(case_ids)), "duplicate caseId detected")
    report.check(len(topic_ids) == len(set(topic_ids)), "duplicate topicId detected")
    report.check(
        sorted(case_ids) == sorted(f"java-exercise-{cid}" for cid in ASSIGNED),
        "case ID set does not match the assigned IDs",
    )
    report.check(manifest.get("caseCount") == len(cases) == 10, "caseCount is not 10")
    report.check(manifest.get("assignedIds") == ASSIGNED, "assignedIds list drifted")

    # 2. No unexpected extra Main.java on disk.
    disk = set()
    for root, _dirs, files in os.walk(os.path.join(HERE, "cases")):
        for name in files:
            if name == "Main.java":
                disk.add(os.path.relpath(os.path.join(root, name), HERE).replace("\\", "/"))
    declared = {c.get("source") for c in cases}
    report.check(not (disk - declared), f"extra case files not in manifest: {sorted(disk - declared)}")

    # 3. Per-case integrity.
    for case in sorted(cases, key=lambda c: c.get("caseId", "")):
        label = case.get("caseId", "<missing>")
        cid = label.replace("java-exercise-", "")
        rel = case.get("source", "")

        report.check(is_safe_relative(rel), f"{label}: malformed or unsafe source path {rel!r}")
        report.check(
            rel == f"cases/java-exercise-{cid}/Main.java",
            f"{label}: source path does not match the case id",
        )
        path = os.path.join(HERE, rel)
        report.check(os.path.exists(path), f"{label}: source file missing")
        if not os.path.exists(path):
            continue

        with open(path, "r", encoding="utf-8", newline="") as handle:
            raw = handle.read()
        report.check("\r\n" not in raw, f"{label}: source is not LF-normalized")

        # Hash binding to the file on disk.
        report.check(sha256_file(path) == case.get("sourceSha256"), f"{label}: sourceSha256 mismatch")

        # Assembly integrity: recorded ops must reproduce the file bytes.
        primary = case.get("originalPrimarySource", "")
        report.check(
            sha256_text(primary) == case.get("originalPrimarySourceSha256"),
            f"{label}: recorded primary source hash is inconsistent",
        )
        assembled = apply_ops(primary, case.get("assembly", []), report, label)
        report.check(
            assembled == raw,
            f"{label}: assembly ops do not reproduce the source file",
        )

        # Inventory binding (source and task) - detects source drift.
        rec = records.get(cid)
        report.check(rec is not None, f"{label}: id absent from the inventory")
        if rec is not None:
            report.check(
                rec["primary_source"] == primary,
                f"{label}: primary source differs from the inventory",
            )
            report.check(
                rec["primary_source_sha256"] == case.get("originalPrimarySourceSha256"),
                f"{label}: primary source hash differs from the inventory",
            )
            report.check(
                rec["task_sha256"] == case.get("originalTaskSha256"),
                f"{label}: task hash differs from the inventory",
            )
            report.check(
                rec["field_sha256"] == case.get("originalFieldSha256"),
                f"{label}: field hashes differ from the inventory",
            )

        # Declared expectations.
        stdout = case.get("expectedStdout")
        report.check(isinstance(stdout, str) and stdout.endswith("\n"), f"{label}: expectedStdout is not newline-terminated")
        report.check(bool(case.get("assertions")), f"{label}: no assertions declared")
        report.check(
            bool(case.get("contextInsertionPlan")) and bool(case.get("anchorKey")),
            f"{label}: insertion context or anchor is missing",
        )
        report.check(
            case.get("executionStatus") == "UNRUN"
            and case.get("actualStdout") is None
            and case.get("actualCompileExit") is None,
            f"{label}: execution status is not honestly UNRUN",
        )
        report.check(case.get("javaValidityProved") is False, f"{label}: claims Java validity")
        report.check(case.get("appliedToCore") is False, f"{label}: claims the correction was applied to core")

        # Verbatim answer-fragment binding (root N4 fix). The fragment must equal
        # the recorded task answer and hash-match it. Presence in the fixture is
        # recomputed from the bytes here, so the stored flag cannot lie, and the
        # check is not a self-referential hash tautology.
        fragment = case.get("solutionFragment")
        fragment_ok = isinstance(fragment, str) and bool(fragment)
        report.check(fragment_ok, f"{label}: solutionFragment is null or empty")
        report.check(
            fragment_ok and sha256_text(fragment) == case.get("solutionFragmentSha256"),
            f"{label}: solutionFragmentSha256 does not match the fragment",
        )
        if rec is not None:
            report.check(
                fragment_ok and fragment == rec["task"]["answer"],
                f"{label}: solutionFragment differs from the recorded task answer",
            )
        present = fragment_ok and fragment in raw
        report.check(
            present == case.get("solutionFragmentInSource"),
            f"{label}: solutionFragmentInSource flag disagrees with the fixture bytes",
        )

        # Candidate task corrections (root review decisions).
        if cid in EXACT_ANSWER_FRAGMENT:
            report.check(present, f"{label}: exact authored answer fragment is not in the fixture")
            report.check(bool(case.get("correctionNote")), f"{label}: correction note is missing")
        if cid in CHARACTER_SOLUTION:
            repairs = case.get("candidateTaskRepairs") or {}
            report.check(bool(repairs.get("prompt")), f"{label}: candidate prompt repair is missing")
            report.check(bool(repairs.get("hint")), f"{label}: candidate hint repair is missing")
            report.check(
                "Character.toChars" in repairs.get("answer", ""),
                f"{label}: candidate answer does not print characters",
            )
            report.check(
                "new String(Character.toChars(cp))" in raw and "System.out.print(" in raw,
                f"{label}: fixture does not exercise the character solution",
            )
            report.check(
                stdout.split("\n", 1)[0] == "\U0001F600",
                f"{label}: expected stdout does not start with the supplementary character",
            )
            report.check(
                "decimalCodepoint" in raw,
                f"{label}: separate decimal check is missing",
            )

    # 4. Source drift against the live core files.
    recorded = manifest.get("coreSourceFiles", [])
    report.check(bool(recorded), "core source files are not recorded")
    drift = []
    for item in recorded:
        name = item.get("name")
        path = item.get("path", "")
        if not os.path.exists(path):
            drift.append(f"{name}: missing")
            continue
        if sha256_file(path) != item.get("sha256"):
            drift.append(f"{name}: changed")
    report.check(not drift, f"core source drift detected (hash observation only): {drift}")

    # 5. Frozen v1 must stay byte-identical.
    report.check(os.path.exists(CORRECTIONS_DOC), "candidate-corrections-zh.md is missing")
    report.check(
        manifest.get("candidateCorrections") == ["001", "101", "104"],
        "candidateCorrections list drifted",
    )
    report.check(manifest.get("appliedToCore") is False, "manifest claims the corrections were applied to core")
    v1_manifest = os.path.join(V1_DIR, "manifest.json")
    report.check(os.path.exists(v1_manifest), "v1 manifest missing")
    frozen = manifest.get("frozenV1", {})
    report.check(bool(frozen), "frozenV1 hashes are not recorded")
    for rel, digest in frozen.items():
        if rel == "manifest.json":
            path = v1_manifest
        else:
            path = os.path.join(TASK_RESEARCH, rel)
        if not os.path.exists(path):
            report.check(False, f"frozen v1 file missing: {rel}")
            continue
        report.check(sha256_file(path) == digest, f"frozen v1 changed: {rel}")

    # 6. Honest global status.
    report.check(manifest.get("executionStatus") == "UNRUN", "manifest executionStatus is not UNRUN")
    report.check(manifest.get("hostGatePassed") is False, "manifest claims a host gate pass")
    report.check(manifest.get("ohosGatePassed") is False, "manifest claims an OHOS gate pass")
    report.check(manifest.get("javaValidityProved") is False, "manifest claims Java validity")

    print(f"checks run: {report.checks}")
    if report.errors:
        print(f"FAILED ({len(report.errors)}):")
        for error in report.errors:
            print(f"  - {error}")
        print("NOTE: these are assembly/hash integrity results only, not Java compile or runtime proof.")
        return 1
    print("ALL INTEGRITY CHECKS PASSED")
    print("NOTE: this tool never compiled or ran Java; Java validity and stdout remain UNRUN.")
    return 0


if __name__ == "__main__":
    sys.exit(main())