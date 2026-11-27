#!/usr/bin/env python3
"""Pure Python integrity validator for java-exercise-batch-f.

Checks assembly integrity, hash binding, source drift, missing cases,
duplicate IDs, malformed paths, honest UNRUN state, println-label ordering
against the expected stdout, and core source byte identity.

Batch F has no cross-batch freeze guards by assignment, so this validator checks
that the manifest declares no cross-batch dependency rather than verifying one.

It does NOT compile or run Java and does NOT prove the programs are valid Java
or that the listed stdout is correct.

Run:
    python validate_batch_f.py
Exit code 0 = all integrity checks passed. Nonzero = a check failed or an
unexpected extra case file exists.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
MANIFEST = os.path.join(HERE, "manifest.json")

ASSIGNED = ["156", "157", "158", "159", "160", "162", "163", "164", "165", "166"]
BASE_INVENTORY_SHA256 = "d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d"
REQUIRE_HELPER = "static void require(boolean condition, String message)"
FILESYSTEM_CASES = ["162", "163", "164", "165", "166"]
LABEL_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*=)")

REQUIRE_HELPER_BLOCK = (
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
        new = op.get("new", "").replace("__HELPER__", REQUIRE_HELPER_BLOCK)
        count = text.count(old)
        report.check(count == 1, f"{label}: op{index} anchor count {count} != 1")
        if count == 1:
            text = text.replace(old, new)
    return text


def println_labels(source: str) -> list[str]:
    labels = []
    for match in re.finditer(r"System\.out\.println\(", source):
        rest = source[match.end():]
        if not rest.startswith('"'):
            continue
        literal = rest[1:].split('"', 1)[0]
        label_match = LABEL_RE.match(literal)
        if label_match:
            labels.append(label_match.group(1))
    return labels


def expected_labels(stdout: str) -> list[str]:
    labels = []
    for line in stdout.splitlines():
        match = LABEL_RE.match(line)
        if match:
            labels.append(match.group(1))
    return labels


def is_subsequence(needle: list[str], haystack: list[str]) -> bool:
    it = iter(haystack)
    return all(item in it for item in needle)


def check_stdout_facts(case, stdout: str, report: "Report", label: str) -> None:
    """Cross-check separately recorded deterministic values against expected stdout.

    Labels alone cannot catch a wrong value such as differentRoot=true. Each fact
    records the value independently, so a flipped expected value is rejected.
    """
    facts = case.get("stdoutFacts") or []
    report.check(isinstance(facts, list), f"{label}: stdoutFacts is not a list")
    seen = []
    lines = stdout.splitlines()
    for fact in facts:
        fact_label = fact.get("label")
        value = fact.get("value")
        report.check(
            isinstance(fact_label, str) and fact_label,
            f"{label}: stdout fact label is missing",
        )
        report.check(
            isinstance(value, str),
            f"{label}: stdout fact {fact_label!r} value is not a string",
        )
        report.check(
            fact_label not in seen,
            f"{label}: stdout fact label {fact_label!r} is duplicated",
        )
        seen.append(fact_label)
        matched = next((line for line in lines if line.startswith(fact_label)), None)
        report.check(
            matched is not None,
            f"{label}: expected stdout has no line for fact label {fact_label!r}",
        )
        if matched is not None:
            actual = matched[len(fact_label):]
            report.check(
                actual == value,
                f"{label}: stdout fact {fact_label!r} says {value!r} but expected stdout says {actual!r}",
            )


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
    report.check(manifest.get("batch") == "java-exercise-batch-f", "batch name drifted")
    report.check(manifest.get("scope") == "internal/source-only", "scope is not internal/source-only")

    report.check(
        sha256_file(INVENTORY) == BASE_INVENTORY_SHA256,
        "base inventory bytes drifted from the recorded sha256",
    )
    report.check(
        manifest.get("baseInventorySha256") == BASE_INVENTORY_SHA256,
        "manifest baseInventorySha256 does not match the frozen inventory",
    )

    # Batch F declares no cross-batch dependency; verify the declaration instead
    # of a freeze guard, and verify the frozen guard fields are absent.
    report.check(manifest.get("crossBatchDependencies") == [], "crossBatchDependencies is not empty")
    report.check(bool(manifest.get("crossBatchNote")), "crossBatchNote is missing")
    report.check("frozenV1" not in manifest, "batch F must not carry a frozenV1 guard")
    report.check("frozenBatchA" not in manifest, "batch F must not carry a frozenBatchA guard")

    fs_cases = manifest.get("requiredExecution", {}).get("filesystemCases", [])
    report.check(sorted(fs_cases) == sorted(FILESYSTEM_CASES), "filesystemCases list drifted")
    report.check(
        bool(manifest.get("requiredExecution", {}).get("filesystemNote")),
        "requiredExecution.filesystemNote is missing",
    )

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
        report.check(rel == f"cases/java-exercise-{cid}/Main.java", f"{label}: source path does not match the case id")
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
            report.check(rec["task_sha256"] == case.get("originalTaskSha256"), f"{label}: task hash differs from the inventory")
            report.check(rec["field_sha256"] == case.get("originalFieldSha256"), f"{label}: field hashes differ from the inventory")
            report.check(
                rec["task"]["answer"] == case.get("originalAnswerFragment"),
                f"{label}: original answer fragment differs from the inventory",
            )
            report.check(
                rec["existing_source_context_anchor"]["exact_line"] == case.get("anchorLine"),
                f"{label}: anchor line differs from the inventory",
            )
            report.check(
                rec["context_insertion_plan"] == case.get("contextInsertionPlan"),
                f"{label}: insertion plan differs from the inventory",
            )
            report.check(
                rec["authoring"]["block_sha256"] == case.get("authoring", {}).get("block_sha256"),
                f"{label}: authoring block hash differs from the inventory",
            )
            report.check(
                rec["required_assertions"] == case.get("inventoryRequiredAssertions"),
                f"{label}: required assertions differ from the inventory",
            )

        stdout = case.get("expectedStdout")
        report.check(isinstance(stdout, str) and stdout.endswith("\n"), f"{label}: expectedStdout is not newline-terminated")
        if isinstance(stdout, str):
            check_stdout_facts(case, stdout, report, label)
        report.check(bool(case.get("assertions")), f"{label}: no assertions declared")
        report.check(bool(case.get("decisions")), f"{label}: no decisions recorded")
        report.check(bool(case.get("stdoutModel")), f"{label}: no stdoutModel recorded")
        report.check(
            bool(case.get("contextInsertionPlan")) and bool(case.get("anchorKey")),
            f"{label}: insertion context or anchor is missing",
        )
        report.check(REQUIRE_HELPER in raw, f"{label}: require helper is missing")
        try:
            raw.encode("ascii")
            ascii_only = True
        except UnicodeEncodeError:
            ascii_only = False
        report.check(ascii_only, f"{label}: source contains non-ASCII bytes")

        if isinstance(stdout, str):
            printed = raw.count("System.out.println(")
            expected_lines = len(stdout.splitlines())
            report.check(
                printed <= expected_lines,
                f"{label}: {printed} println calls exceed {expected_lines} expected stdout lines",
            )
            src_labels = println_labels(raw)
            exp_labels = expected_labels(stdout)
            report.check(
                is_subsequence(src_labels, exp_labels),
                f"{label}: println label order {src_labels} is not a subsequence of expected labels {exp_labels}",
            )

        report.check(
            case.get("executionStatus") == "UNRUN"
            and case.get("actualStdout") is None
            and case.get("actualCompileExit") is None
            and case.get("actualRuntimeExit") is None
            and case.get("actualStderr") is None,
            f"{label}: execution status is not honestly UNRUN",
        )
        report.check(case.get("javaValidityProved") is False, f"{label}: claims Java validity")
        report.check(case.get("appliedToCore") is False, f"{label}: claims an applied core change")
        report.check(case.get("appliedToOtherBatches") is False, f"{label}: claims an applied cross-batch change")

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
    report.check(manifest.get("appliedToCore") is False, "manifest claims an applied core change")
    report.check(manifest.get("appliedToOtherBatches") is False, "manifest claims an applied cross-batch change")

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