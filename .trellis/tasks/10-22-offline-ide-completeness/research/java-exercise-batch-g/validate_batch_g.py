#!/usr/bin/env python3
"""Pure Python integrity validator for java-exercise-batch-g.

Checks assembly integrity, hash binding, source drift, missing cases,
duplicate IDs, malformed paths, verbatim answer binding and required
wording-repair records. It does NOT compile or run Java and does NOT prove
the programs are valid Java or that the listed stdout is correct.

Run:
    python validate_batch_g.py
Exit 0 = all integrity checks passed.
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
REPAIRS_DOC = os.path.join(HERE, "wording-repairs-zh.md")

ASSIGNED = ["167", "168", "169", "170", "172", "173", "177", "178", "179", "182"]
REPAIR_REQUIRED = ["168", "170", "172", "178", "179"]
ANSWER_REPAIR_REQUIRED = ["168", "170", "172", "178", "179"]
ANSWER_FORMS = {"statement", "expression"}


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


def answer_core(answer: str) -> str:
    return answer.rstrip().rstrip(";")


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

    disk = set()
    for root, _dirs, files in os.walk(os.path.join(HERE, "cases")):
        for name in files:
            if name == "Main.java":
                disk.add(os.path.relpath(os.path.join(root, name), HERE).replace("\\", "/"))
    declared = {c.get("source") for c in cases}
    report.check(not (disk - declared), f"extra case files not in manifest: {sorted(disk - declared)}")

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
        report.check(sha256_file(path) == case.get("sourceSha256"), f"{label}: sourceSha256 mismatch")

        primary = case.get("originalPrimarySource", "")
        report.check(
            sha256_text(primary) == case.get("originalPrimarySourceSha256"),
            f"{label}: recorded primary source hash is inconsistent",
        )
        assembled = apply_ops(primary, case.get("assembly", []), report, label)
        report.check(assembled == raw, f"{label}: assembly ops do not reproduce the source file")

        rec = records.get(cid)
        report.check(rec is not None, f"{label}: id absent from the inventory")
        if rec is not None:
            report.check(rec["primary_source"] == primary, f"{label}: primary source differs from the inventory")
            report.check(
                rec["primary_source_sha256"] == case.get("originalPrimarySourceSha256"),
                f"{label}: primary source hash differs from the inventory",
            )
            report.check(rec["task_sha256"] == case.get("originalTaskSha256"), f"{label}: task hash differs")
            report.check(rec["field_sha256"] == case.get("originalFieldSha256"), f"{label}: field hashes differ")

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

        answer = case.get("originalAnswerFragment", "")
        form = case.get("answerForm")
        report.check(form in ANSWER_FORMS, f"{label}: answerForm {form!r} is not recognized")
        report.check(
            sha256_text(answer) == case.get("originalAnswerFragmentSha256"),
            f"{label}: originalAnswerFragmentSha256 does not match the raw answer",
        )
        if rec is not None:
            report.check(
                answer == rec["task"]["answer"],
                f"{label}: originalAnswerFragment differs from the recorded task answer",
            )

        candidate = case.get("candidateTaskRepairs") or {}
        corrected = case.get("correctedAnswerFragment", "") or ""
        if candidate:
            report.check(bool(corrected), f"{label}: corrected answer fragment is empty")
            report.check(
                candidate.get("originalAnswer") == answer,
                f"{label}: candidate originalAnswer differs from the provenance answer",
            )
            report.check(
                sha256_text(candidate.get("originalAnswer", "")) == candidate.get("originalAnswerSha256"),
                f"{label}: candidate originalAnswerSha256 mismatch",
            )
            report.check(
                sha256_text(corrected) == candidate.get("candidateAnswerSha256"),
                f"{label}: candidateAnswerSha256 mismatch",
            )
            report.check(
                sha256_text(corrected) == case.get("correctedAnswerFragmentSha256"),
                f"{label}: correctedAnswerFragmentSha256 mismatch",
            )
            report.check(corrected != answer, f"{label}: corrected answer is identical to the raw answer")
            report.check(
                "answer" in (candidate.get("changedFields") or []),
                f"{label}: changedFields omits answer",
            )
            report.check(
                candidate.get("appliedToCore") is False,
                f"{label}: candidate answer claims core application",
            )
            report.check(
                case.get("answerProvenance") == "corrected",
                f"{label}: answerProvenance is not corrected",
            )
        else:
            report.check(corrected == "", f"{label}: corrected fragment present without a candidate repair")
            report.check(case.get("answerProvenance") == "raw", f"{label}: answerProvenance is not raw")

        if cid in ANSWER_REPAIR_REQUIRED:
            report.check(bool(candidate), f"{label}: required corrected answer field is not recorded")

        effective = corrected if candidate else answer
        expected_bound = effective if form == "statement" else answer_core(effective)
        report.check(
            case.get("answerBound") == expected_bound,
            f"{label}: answerBound does not match the effective answer",
        )
        report.check(
            bool(expected_bound) and expected_bound in raw,
            f"{label}: effective answer is not bound verbatim in the fixture",
        )

        repairs = case.get("taskWordingRepairs")
        report.check(isinstance(repairs, list), f"{label}: taskWordingRepairs is not a list")
        if cid in REPAIR_REQUIRED:
            report.check(bool(repairs), f"{label}: required wording repair is not recorded")
        for text in repairs or []:
            report.check(bool(text.strip()), f"{label}: empty wording repair entry")
            report.check("；" not in text and ";" not in text, f"{label}: wording repair uses a semicolon")

    report.check(os.path.exists(REPAIRS_DOC), "wording-repairs-zh.md is missing")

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