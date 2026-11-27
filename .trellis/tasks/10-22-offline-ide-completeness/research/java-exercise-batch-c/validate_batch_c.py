#!/usr/bin/env python3
"""Pure Python integrity validator for java-exercise-batch-c.

Checks assembly integrity, hash binding, source drift, missing cases,
duplicate IDs, malformed paths and required wording-repair records.
It does NOT compile or run Java and does NOT prove the programs are valid
Java or that the listed stdout is correct.

Run:
    python validate_batch_c.py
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

ASSIGNED = ["123", "124", "125", "126", "127", "128", "129", "131", "132", "133"]
REPAIR_REQUIRED = ["124", "125", "126", "127", "131"]
TASK_REPAIR_REQUIRED = ["126"]
CODE_CORRECTION_REQUIRED = ["123"]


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

        repairs = case.get("taskWordingRepairs")
        report.check(isinstance(repairs, list), f"{label}: taskWordingRepairs is not a list")
        if cid in REPAIR_REQUIRED:
            report.check(bool(repairs), f"{label}: required wording repair is not recorded")
            for text in repairs or []:
                report.check(bool(text.strip()), f"{label}: empty wording repair entry")
                report.check("；" not in text and ";" not in text, f"{label}: wording repair uses a semicolon")

        # Candidate task-field repairs (root final decisions).
        field_repair = case.get("candidateTaskRepairs") or {}
        if field_repair:
            prompt = field_repair.get("prompt", "")
            original_prompt = field_repair.get("originalPrompt", "")
            report.check(bool(prompt), f"{label}: candidate prompt is missing")
            report.check(
                "prompt" in (field_repair.get("changedFields") or []),
                f"{label}: changedFields omits prompt",
            )
            report.check(
                original_prompt == (rec or {}).get("task", {}).get("prompt"),
                f"{label}: originalPrompt differs from the inventory",
            )
            report.check(
                sha256_text(original_prompt) == field_repair.get("originalPromptSha256"),
                f"{label}: originalPromptSha256 mismatch",
            )
            report.check(
                sha256_text(prompt) == field_repair.get("candidatePromptSha256"),
                f"{label}: candidatePromptSha256 mismatch",
            )
            report.check(
                prompt != original_prompt,
                f"{label}: candidate prompt is identical to the original",
            )
            report.check(
                field_repair.get("appliedToCore") is False,
                f"{label}: candidate task repair claims core application",
            )
            for text in (prompt, original_prompt):
                report.check(
                    "；" not in text and ";" not in text,
                    f"{label}: candidate prompt uses a semicolon",
                )

        # Candidate primary-code corrections (root final decisions).
        code_fix = case.get("candidatePrimaryCodeCorrection") or {}
        if code_fix:
            original_snippet = code_fix.get("originalSnippet", "")
            candidate_snippet = code_fix.get("candidateSnippet", "")
            report.check(
                bool(original_snippet) and bool(candidate_snippet),
                f"{label}: code correction snippet is empty",
            )
            report.check(
                sha256_text(original_snippet) == code_fix.get("originalSnippetSha256"),
                f"{label}: originalSnippetSha256 mismatch",
            )
            report.check(
                sha256_text(candidate_snippet) == code_fix.get("candidateSnippetSha256"),
                f"{label}: candidateSnippetSha256 mismatch",
            )
            report.check(
                original_snippet in primary,
                f"{label}: original snippet is not in the recorded primary source",
            )
            report.check(candidate_snippet in raw, f"{label}: candidate snippet is not in the fixture")
            report.check(
                original_snippet != candidate_snippet,
                f"{label}: code correction does not change the snippet",
            )
            report.check(
                code_fix.get("appliedToCore") is False,
                f"{label}: code correction claims core application",
            )

        if cid in TASK_REPAIR_REQUIRED:
            report.check(bool(field_repair), f"{label}: required candidate task repair is not recorded")
        if cid in CODE_CORRECTION_REQUIRED:
            report.check(bool(code_fix), f"{label}: required candidate primary-code correction is not recorded")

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