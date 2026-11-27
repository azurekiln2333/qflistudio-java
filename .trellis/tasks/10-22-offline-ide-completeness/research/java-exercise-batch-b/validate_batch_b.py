#!/usr/bin/env python3
"""Pure Python integrity validator for java-exercise-batch-b.

Checks assembly integrity, hash binding, source drift, missing cases,
duplicate IDs, malformed paths and print/expected-stdout line agreement.
It does NOT compile or run Java and does NOT prove the programs are valid
Java or that the listed stdout is correct.

Run:
    python validate_batch_b.py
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
BATCH_A = os.path.join(TASK_RESEARCH, "java-exercise-batch-a")

ASSIGNED = ["111", "113", "114", "116", "117", "118", "119", "120", "121", "122"]
BASE_INVENTORY_SHA256 = "d1a0f8fe425214b4fe3f180b5d48f3fc129c61e679734adbea39b7c9e1a79c9d"
REQUIRE_HELPER = "static void require(boolean condition, String message)"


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
    report.check(manifest.get("batch") == "java-exercise-batch-b", "batch name drifted")
    report.check(manifest.get("scope") == "internal/source-only", "scope is not internal/source-only")

    # 2. Inventory binding at the manifest level.
    report.check(
        sha256_file(INVENTORY) == BASE_INVENTORY_SHA256,
        "base inventory bytes drifted from the recorded sha256",
    )
    report.check(
        manifest.get("baseInventorySha256") == BASE_INVENTORY_SHA256,
        "manifest baseInventorySha256 does not match the frozen inventory",
    )

    # 3. No unexpected extra Main.java on disk.
    disk = set()
    for root, _dirs, files in os.walk(os.path.join(HERE, "cases")):
        for name in files:
            if name == "Main.java":
                disk.add(os.path.relpath(os.path.join(root, name), HERE).replace("\\", "/"))
    declared = {c.get("source") for c in cases}
    report.check(not (disk - declared), f"extra case files not in manifest: {sorted(disk - declared)}")

    # 4. Per-case integrity.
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

        # Declared expectations.
        stdout = case.get("expectedStdout")
        report.check(
            isinstance(stdout, str) and stdout.endswith("\n"),
            f"{label}: expectedStdout is not newline-terminated",
        )
        report.check(bool(case.get("assertions")), f"{label}: no assertions declared")
        report.check(bool(case.get("decisions")), f"{label}: no decisions recorded")
        report.check(
            bool(case.get("contextInsertionPlan")) and bool(case.get("anchorKey")),
            f"{label}: insertion context or anchor is missing",
        )

        # The authored source must carry the assertion helper and no raw non-ASCII.
        report.check(REQUIRE_HELPER in raw, f"{label}: require helper is missing")
        try:
            raw.encode("ascii")
            ascii_only = True
        except UnicodeEncodeError:
            ascii_only = False
        report.check(ascii_only, f"{label}: source contains non-ASCII bytes")

        # Print/expected-stdout line agreement: every printed line is accounted for.
        if isinstance(stdout, str):
            printed = raw.count("System.out.println(")
            expected_lines = len(stdout.splitlines())
            report.check(
                printed == expected_lines,
                f"{label}: {printed} println calls but {expected_lines} expected stdout lines",
            )

        # Honest execution state.
        report.check(
            case.get("executionStatus") == "UNRUN"
            and case.get("actualStdout") is None
            and case.get("actualCompileExit") is None
            and case.get("actualRuntimeExit") is None
            and case.get("actualStderr") is None,
            f"{label}: execution status is not honestly UNRUN",
        )
        report.check(case.get("javaValidityProved") is False, f"{label}: claims Java validity")
        report.check(case.get("appliedToCore") is False, f"{label}: claims the correction was applied to core")

    # 5. Source drift against the live core files.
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

    # 6. Frozen v1 must stay byte-identical.
    v1_manifest = os.path.join(V1_DIR, "manifest.json")
    report.check(os.path.exists(v1_manifest), "v1 manifest missing")
    frozen = manifest.get("frozenV1", {})
    report.check(bool(frozen), "frozenV1 hashes are not recorded")
    for rel, digest in frozen.items():
        path = v1_manifest if rel == "manifest.json" else os.path.join(TASK_RESEARCH, rel)
        if not os.path.exists(path):
            report.check(False, f"frozen v1 file missing: {rel}")
            continue
        report.check(sha256_file(path) == digest, f"frozen v1 changed: {rel}")

    # 7. Frozen batch A must stay byte-identical (observation guard only).
    frozen_a = manifest.get("frozenBatchA", {})
    report.check(bool(frozen_a), "frozenBatchA hashes are not recorded")
    for rel, digest in frozen_a.items():
        path = (
            os.path.join(BATCH_A, "manifest.json")
            if rel == "manifest.json"
            else os.path.join(BATCH_A, rel.replace("batch-a/", "", 1))
        )
        if not os.path.exists(path):
            report.check(False, f"frozen batch A file missing: {rel}")
            continue
        report.check(sha256_file(path) == digest, f"frozen batch A changed: {rel}")
    report.check(len(frozen_a) == 11, "frozen batch A guard set is not the manifest plus ten cases")

    # 7b. Frozen batch A refresh context: guards were refreshed to repaired A,
    # not weakened. The D1-D4 repair set is recorded so a silent guard edit shows up.
    ctx = manifest.get("frozenBatchAContext", {})
    report.check(bool(ctx), "frozenBatchAContext is not recorded")
    report.check(bool(ctx.get("note")), "frozen batch A context note is missing")
    report.check(ctx.get("aValidatorChecks") == 306, "frozen batch A context validator check count drifted")
    report.check(
        ctx.get("aValidatorResult") == "ALL INTEGRITY CHECKS PASSED",
        "frozen batch A context validator result drifted",
    )
    report.check(
        ctx.get("aRepairedCaseIds") == ["001", "101", "104"],
        "frozen batch A repaired case ids drifted",
    )
    report.check(ctx.get("aRepairedManifest") is True, "frozen batch A context does not record the manifest repair")
    report.check(ctx.get("aUnrunUnchanged") is True, "frozen batch A context does not record that UNRUN is unchanged")

    # 8. Honest global status.
    report.check(manifest.get("executionStatus") == "UNRUN", "manifest executionStatus is not UNRUN")
    report.check(manifest.get("hostGatePassed") is False, "manifest claims a host gate pass")
    report.check(manifest.get("ohosGatePassed") is False, "manifest claims an OHOS gate pass")
    report.check(manifest.get("javaValidityProved") is False, "manifest claims Java validity")
    report.check(manifest.get("appliedToCore") is False, "manifest claims the cases were applied to core")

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