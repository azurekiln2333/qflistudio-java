#!/usr/bin/env python3
"""Normalized, source-only loader for the Java exercise manifest schemas.

Reads the V1 (java-exercise-semantic-cases), V2 (java-exercise-v2) and A-I
(java-exercise-batch-*) manifests, normalizes every case into one record, and
refuses any input that is missing, stale, duplicated, malformed, or that claims
success it never observed.

This module never compiles, never runs Java, and never writes to an audited
input. It only reads files and computes hashes. Every emitted record keeps
execution status UNRUN.

Run:
    python adapter.py
Exit 0 = one consistent source-only snapshot; 1 = drift refused.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass, field

ADAPTER_VERSION = 1

INVENTORY_NAME = "java-exercise-remaining-contexts-20261024.json"

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RESEARCH_ROOT = os.path.dirname(HERE)


class AdapterError(Exception):
    """Raised when the audited inputs cannot be trusted."""

    def __init__(self, code: str, message: str, problems=None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.problems = list(problems or [])


# --------------------------------------------------------------------------
# Source layout
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class SourceSpec:
    """One audited manifest and how its source paths resolve."""

    origin: str
    manifest_relpath: str


def default_specs() -> list:
    specs = [
        SourceSpec(f"batch-{letter}", f"java-exercise-batch-{letter}/manifest.json")
        for letter in "abcdefghi"
    ]
    specs.append(SourceSpec("v1", "java-exercise-semantic-cases/manifest.json"))
    specs.append(SourceSpec("v2", "java-exercise-v2/manifest.json"))
    return specs


# Only these origins contribute coverage of the 95 remaining contexts.
COVERAGE_ORIGINS = ("batch-a", "batch-b", "batch-c", "batch-d", "batch-e",
                    "batch-f", "batch-g", "batch-h", "batch-i", "v2")

CASE_STATUSES = ("UNRUN",)
MANIFEST_STATUSES = ("UNRUN", "SOURCE_READY_UNRUN")
POSITIVE_KINDS = ("positive", "positive-runtime")
CONTROL_KINDS = ("expected-compile-rejection", "negative-runtime")
COMPILE_EXITS = (0, "nonzero")
RUNTIME_EXITS = (0, None)

# --------------------------------------------------------------------------
# Normalized records
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RequiredExecution:
    java_major: int | None
    javac_major: int | None
    compile_flags: tuple
    runtime_assertions: str | None
    stdout_comparison: str | None
    host_does_not_establish_ohos: bool | None
    bounded_cleanup_required: bool | None
    complete: bool


@dataclass(frozen=True)
class NormalizedCase:
    origin: str
    manifest_name: str
    manifest_sha256: str
    case_id: str
    topic_id: str
    topic_index: int
    role: str
    control_kind: str | None
    source_relpath: str
    source_path: str
    source_mode: str
    source_sha256: str
    source_bytes: bytes = field(repr=False)
    stdout_bytes: bytes | None = field(repr=False)
    stdout_sha256: str | None
    compile_exit: object
    runtime_exit: object
    compiler_code: str | None
    execution_status: str
    required: RequiredExecution

    def expected_outcome(self) -> str:
        if self.compile_exit == "nonzero":
            return "compile-reject"
        if self.role == "control":
            return "runtime-negative-demonstration"
        return "compile-ok+runtime-ok"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


def normalize_topic(value) -> tuple:
    """Return (canonical topic id, numeric index) for a raw topicId."""
    if isinstance(value, bool):
        raise AdapterError("MALFORMED_STATUS", f"topicId is a boolean: {value!r}")
    if isinstance(value, int):
        return f"java-tutorial-{value:03d}", value
    if isinstance(value, str) and value.startswith("java-tutorial-"):
        tail = value[len("java-tutorial-"):]
        if tail.isdigit():
            number = int(tail)
            return f"java-tutorial-{number:03d}", number
    raise AdapterError("MALFORMED_STATUS", f"unrecognized topicId {value!r}")


def is_inline_source(value) -> bool:
    if not isinstance(value, str):
        return False
    return "\n" in value or value.lstrip().startswith(
        ("import ", "package ", "public ", "class "))


def major_from_flags(flags) -> int | None:
    for index, item in enumerate(flags):
        if item == "--release" and index + 1 < len(flags):
            try:
                return int(flags[index + 1])
            except ValueError:
                return None
        if isinstance(item, str) and item.startswith("--release="):
            try:
                return int(item.split("=", 1)[1])
            except ValueError:
                return None
    return None


def normalize_required(manifest: dict) -> RequiredExecution:
    block = manifest.get("requiredExecution")
    if isinstance(block, dict):
        flags = tuple(block.get("compileFlags") or ())
        java = block.get("javaMajor")
        javac = block.get("javacMajor")
        complete = all(
            key in block
            for key in ("javaMajor", "javacMajor", "compileFlags",
                        "runtimeAssertions", "stdoutComparison",
                        "hostDoesNotEstablishOhos",
                        "boundedProcessesAndConfirmedCleanupRequired")
        )
        return RequiredExecution(
            java_major=java,
            javac_major=javac,
            compile_flags=flags,
            runtime_assertions=block.get("runtimeAssertions"),
            stdout_comparison=block.get("stdoutComparison"),
            host_does_not_establish_ohos=block.get("hostDoesNotEstablishOhos"),
            bounded_cleanup_required=block.get(
                "boundedProcessesAndConfirmedCleanupRequired"),
            complete=complete,
        )
    # Schema variant (batch-i): flags live in javacArgs, the rest is unstated.
    flags = tuple(manifest.get("javacArgs") or ())
    return RequiredExecution(
        java_major=major_from_flags(flags),
        javac_major=major_from_flags(flags),
        compile_flags=flags,
        runtime_assertions=None,
        stdout_comparison=None,
        host_does_not_establish_ohos=None,
        bounded_cleanup_required=None,
        complete=False,
    )


# --------------------------------------------------------------------------
# Refusal checks
# --------------------------------------------------------------------------

class _Checks:
    def __init__(self) -> None:
        self.problems: list = []

    def add(self, code: str, message: str) -> None:
        self.problems.append({"code": code, "message": message})

    def refuse(self) -> None:
        if not self.problems:
            return
        first = self.problems[0]
        raise AdapterError(
            first["code"],
            f"{len(self.problems)} refusal(s); first: {first['message']}",
            self.problems,
        )


def _check_no_invented_success(manifest: dict, name: str, checks: _Checks) -> None:
    for key in ("hostGatePassed", "ohosGatePassed", "javaValidityProved",
                "appliedToCore", "remoteRouteAllowed"):
        if manifest.get(key) is True:
            checks.add("INVENTED_SUCCESS",
                       f"{name}: {key} claims success but nothing was run")
    status = manifest.get("executionStatus") or manifest.get("status")
    if status is None:
        checks.add("MALFORMED_STATUS", f"{name}: no executionStatus or status")
    elif status not in MANIFEST_STATUSES:
        checks.add("INVENTED_SUCCESS" if "UNRUN" not in status else "MALFORMED_STATUS",
                   f"{name}: manifest status {status!r} is not an allowed source-only value")
    execution = manifest.get("execution")
    if isinstance(execution, dict):
        for key, value in execution.items():
            if value not in ("UNRUN",):
                checks.add("INVENTED_SUCCESS",
                           f"{name}: execution.{key} is {value!r}, not UNRUN")


def _check_no_recorded_run(case: dict, label: str, checks: _Checks) -> None:
    for key in ("actualCompileExit", "actualRuntimeExit", "actualStdout",
                "actualStderr"):
        if case.get(key) is not None:
            checks.add("INVENTED_SUCCESS",
                       f"{label}: {key} is recorded but nothing was run")
    status = case.get("executionStatus")
    if status is None:
        checks.add("MALFORMED_STATUS", f"{label}: case has no executionStatus")
    elif status not in CASE_STATUSES:
        checks.add("MALFORMED_STATUS",
                   f"{label}: case executionStatus {status!r} is not UNRUN")
    if case.get("javaValidityProved") is True:
        checks.add("INVENTED_SUCCESS", f"{label}: claims Java validity")


def _classify(kind) -> tuple:
    if kind in POSITIVE_KINDS:
        return "positive", None
    if kind == "expected-compile-rejection":
        return "control", "compile-negative"
    if kind == "negative-runtime":
        return "control", "runtime-negative"
    raise AdapterError("MALFORMED_STATUS", f"unknown case kind {kind!r}")


def _check_outcome(case: dict, label: str, role: str, control_kind,
                   stdout: bytes | None, checks: _Checks) -> None:
    compile_exit = case.get("expectedCompileExit")
    runtime_exit = case.get("expectedRuntimeExit")
    if compile_exit not in COMPILE_EXITS:
        checks.add("MALFORMED_STATUS",
                   f"{label}: expectedCompileExit {compile_exit!r} is not 0 or 'nonzero'")
    if runtime_exit not in RUNTIME_EXITS:
        checks.add("MALFORMED_STATUS",
                   f"{label}: expectedRuntimeExit {runtime_exit!r} is not 0 or null")
    if role == "positive":
        if compile_exit != 0:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a positive case must expect compile exit 0")
        if runtime_exit != 0:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a positive case must expect runtime exit 0")
        if stdout is None:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a positive case must carry expected stdout")
    elif control_kind == "compile-negative":
        if compile_exit != "nonzero":
            checks.add("MALFORMED_STATUS",
                       f"{label}: a compile-negative control must expect 'nonzero'")
        if runtime_exit is not None:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a compile-negative control is never run")
        if not case.get("expectedCompilerCode"):
            checks.add("MALFORMED_STATUS",
                       f"{label}: a compile-negative control needs a compiler code")
    elif control_kind == "runtime-negative":
        if compile_exit != 0 or runtime_exit != 0:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a runtime-negative control still exits 0 on both")
        if stdout is None:
            checks.add("MALFORMED_STATUS",
                       f"{label}: a runtime-negative control must carry expected stdout")


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def _iter_manifest_entries(manifest: dict, origin: str):
    """Yield (case dict, role-hint) for cases plus separate control arrays."""
    for case in manifest.get("cases") or []:
        yield case, None
    for case in manifest.get("negativeControls") or []:
        yield case, "control"


def _resolve_source(manifest_dir: str, research_root: str, origin: str,
                    case: dict, checks: _Checks):
    raw = case.get("source")
    label = f"{origin}/{case.get('caseId')}"
    if is_inline_source(raw):
        relpath = f"cases/{case['caseId']}/Main.java"
        path = os.path.join(manifest_dir, "cases", case["caseId"], "Main.java")
        mode = "inline"
    else:
        if not isinstance(raw, str) or not raw:
            checks.add("INVALID_SOURCE_PATH", f"{label}: source is not a path")
            return None
        if os.path.isabs(raw) or ".." in raw.replace("\\", "/").split("/"):
            checks.add("INVALID_SOURCE_PATH", f"{label}: unsafe source path {raw!r}")
            return None
        relpath = raw.replace("\\", "/")
        if origin == "v1":
            path = os.path.join(research_root, relpath)
        else:
            path = os.path.join(manifest_dir, relpath)
        mode = "path"
    if not os.path.exists(path):
        checks.add("MISSING_SOURCE", f"{label}: source file missing at {relpath}")
        return None
    return relpath, path, mode


def _load_one(spec: SourceSpec, research_root: str, checks: _Checks,
              cases_out: list) -> dict | None:
    manifest_path = os.path.join(research_root, spec.manifest_relpath)
    if not os.path.exists(manifest_path):
        checks.add("MISSING_MANIFEST", f"{spec.origin}: no manifest at {spec.manifest_relpath}")
        return None
    manifest_bytes = read_bytes(manifest_path)
    manifest_sha = sha256_bytes(manifest_bytes)
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        checks.add("MALFORMED_STATUS", f"{spec.origin}: manifest is not UTF-8 JSON ({error})")
        return None

    _check_no_invented_success(manifest, spec.origin, checks)
    required = normalize_required(manifest)
    manifest_dir = os.path.dirname(manifest_path)

    declared = manifest.get("caseCount")
    real_cases = len(manifest.get("cases") or [])
    if declared is not None and declared != real_cases:
        checks.add("COUNT_MISMATCH",
                   f"{spec.origin}: caseCount {declared} != {real_cases} real cases")
    positive_declared = manifest.get("positiveCaseCount")
    if positive_declared is not None and positive_declared != real_cases:
        checks.add("COUNT_MISMATCH",
                   f"{spec.origin}: positiveCaseCount {positive_declared} != {real_cases}")

    origin_cases = []
    origin_controls = []
    for case, role_hint in _iter_manifest_entries(manifest, spec.origin):
        label = f"{spec.origin}/{case.get('caseId')}"
        try:
            role, control_kind = _classify(case.get("kind"))
        except AdapterError as error:
            checks.add(error.code, f"{label}: {error.message}")
            continue
        if role_hint == "control":
            role, control_kind = "control", "runtime-negative"

        _check_no_recorded_run(case, label, checks)

        resolved = _resolve_source(manifest_dir, research_root, spec.origin, case, checks)
        if resolved is None:
            continue
        relpath, path, mode = resolved
        source_bytes = read_bytes(path)
        actual_sha = sha256_bytes(source_bytes)
        recorded_sha = case.get("sourceSha256")
        if not recorded_sha:
            checks.add("STALE_SOURCE_HASH", f"{label}: no recorded sourceSha256")
        elif actual_sha != recorded_sha:
            checks.add("STALE_SOURCE_HASH",
                       f"{label}: file hash {actual_sha[:12]} != recorded {recorded_sha[:12]}")

        if mode == "inline":
            embedded = case.get("source")
            try:
                file_text = source_bytes.decode("utf-8")
            except UnicodeDecodeError:
                checks.add("EMBEDDED_SOURCE_DRIFT", f"{label}: file is not UTF-8")
                file_text = None
            if file_text is not None and embedded + "\n" != file_text:
                checks.add("EMBEDDED_SOURCE_DRIFT",
                           f"{label}: embedded source text does not match the file body")

        raw_stdout = case.get("expectedStdout")
        stdout_bytes = None
        stdout_sha = None
        if isinstance(raw_stdout, str):
            stdout_bytes = raw_stdout.encode("utf-8")
            stdout_sha = sha256_bytes(stdout_bytes)
            if role == "positive" and not raw_stdout.endswith("\n"):
                checks.add("MALFORMED_STATUS",
                           f"{label}: expected stdout is not newline-terminated")
            declared_stdout_sha = case.get("expectedStdoutSha256")
            if declared_stdout_sha and declared_stdout_sha != stdout_sha:
                checks.add("STALE_SOURCE_HASH",
                           f"{label}: expectedStdoutSha256 does not match the stdout bytes")
        elif raw_stdout is not None:
            checks.add("MALFORMED_STATUS", f"{label}: expectedStdout is not a string")

        _check_outcome(case, label, role, control_kind, stdout_bytes, checks)

        try:
            topic_id, topic_index = normalize_topic(case.get("topicId"))
        except AdapterError as error:
            checks.add(error.code, f"{label}: {error.message}")
            continue

        record = NormalizedCase(
            origin=spec.origin,
            manifest_name=spec.manifest_relpath,
            manifest_sha256=manifest_sha,
            case_id=case.get("caseId"),
            topic_id=topic_id,
            topic_index=topic_index,
            role=role,
            control_kind=control_kind,
            source_relpath=relpath,
            source_path=path,
            source_mode=mode,
            source_sha256=actual_sha,
            source_bytes=source_bytes,
            stdout_bytes=stdout_bytes,
            stdout_sha256=stdout_sha,
            compile_exit=case.get("expectedCompileExit"),
            runtime_exit=case.get("expectedRuntimeExit"),
            compiler_code=case.get("expectedCompilerCode"),
            execution_status="UNRUN",
            required=required,
        )
        if role == "positive":
            origin_cases.append(record)
        else:
            origin_controls.append(record)

    expected_positive = manifest.get("expectedPositiveCases")
    if expected_positive is not None and expected_positive != len(origin_cases):
        checks.add("COUNT_MISMATCH",
                   f"{spec.origin}: expectedPositiveCases {expected_positive} "
                   f"!= {len(origin_cases)} positive records")
    expected_negative = manifest.get("expectedCompileNegativeCases")
    if expected_negative is not None:
        real_negative = sum(1 for c in origin_controls if c.control_kind == "compile-negative")
        if expected_negative != real_negative:
            checks.add("COUNT_MISMATCH",
                       f"{spec.origin}: expectedCompileNegativeCases {expected_negative} "
                       f"!= {real_negative} compile-negative records")
    declared_controls = manifest.get("negativeControlCount")
    if declared_controls is not None and declared_controls != len(origin_controls):
        checks.add("COUNT_MISMATCH",
                   f"{spec.origin}: negativeControlCount {declared_controls} "
                   f"!= {len(origin_controls)} control records")

    cases_out.extend(origin_cases)
    cases_out.extend(origin_controls)
    return {
        "origin": spec.origin,
        "manifest": spec.manifest_relpath,
        "manifestSha256": manifest_sha,
        "positiveCount": len(origin_cases),
        "controlCount": len(origin_controls),
    }


def _check_duplicate_positives(cases: list, checks: _Checks) -> None:
    seen: dict = {}
    for case in cases:
        if case.role != "positive":
            continue
        if case.topic_id in seen:
            checks.add("DUPLICATE_POSITIVE_TOPIC",
                       f"{case.topic_id} is claimed by both {seen[case.topic_id]} "
                       f"and {case.case_id}")
        else:
            seen[case.topic_id] = case.case_id


def _check_inventory(inventory: dict, checks: _Checks) -> set:
    rows = inventory.get("remaining95")
    if not isinstance(rows, list):
        checks.add("INVENTORY_DRIFT", "inventory has no remaining95 list")
        return set()
    remaining = set()
    for row in rows:
        topic_id = row.get("id")
        remaining.add(topic_id)
        execution = row.get("execution")
        if isinstance(execution, dict):
            for key, value in execution.items():
                if value != "UNRUN":
                    checks.add("INVENTORY_DRIFT",
                               f"{topic_id}: inventory execution.{key} is {value!r}")
    boundary = inventory.get("evidence_boundary") or {}
    unresolved = boundary.get("unresolved_inventory_ids")
    if unresolved:
        checks.add("INVENTORY_DRIFT",
                   f"inventory still lists unresolved ids: {unresolved}")
    if len(remaining) != len(rows):
        checks.add("INVENTORY_DRIFT", "inventory remaining95 has duplicate ids")
    return remaining


def _check_coverage(cases: list, remaining: set, checks: _Checks) -> dict:
    positives = [c for c in cases if c.role == "positive"]
    controls = [c for c in cases if c.role == "control"]

    coverage = {c.topic_id for c in positives if c.origin in COVERAGE_ORIGINS}
    v1_positives = {c.topic_id for c in positives if c.origin == "v1"}
    control_topics = {c.topic_id for c in controls}

    if v1_positives & remaining:
        checks.add("COVERAGE_DRIFT",
                   f"V1 positives overlap the remaining inventory: "
                   f"{sorted(v1_positives & remaining)}")

    missing = sorted(remaining - coverage)
    extra = sorted(coverage - remaining)
    if missing:
        checks.add("COVERAGE_DRIFT", f"remaining contexts without a positive case: {missing}")
    if extra:
        checks.add("COVERAGE_DRIFT", f"positive cases outside the remaining inventory: {extra}")

    for case in controls:
        if case.topic_id in remaining and case.topic_id not in coverage:
            checks.add("COVERAGE_DRIFT",
                       f"{case.case_id}: a control cannot be the only case for the "
                       f"remaining context {case.topic_id}")

    return {
        "coverageCount": len(coverage),
        "remainingCount": len(remaining),
        "coveredExactly": coverage == remaining,
        "controlTopics": sorted(control_topics),
        "v1PositiveCount": len(v1_positives),
    }


@dataclass(frozen=True)
class Snapshot:
    kind: str
    cases: tuple
    origins: tuple
    coverage: dict
    inventory_sha256: str
    snapshot_digest: str

    def positives(self) -> tuple:
        return tuple(c for c in self.cases if c.role == "positive")

    def controls(self) -> tuple:
        return tuple(c for c in self.cases if c.role == "control")

    def to_dict(self) -> dict:
        return {
            "adapterVersion": ADAPTER_VERSION,
            "kind": self.kind,
            "caseCount": len(self.cases),
            "positiveCount": len(self.positives()),
            "controlCount": len(self.controls()),
            "origins": list(self.origins),
            "coverage": self.coverage,
            "inventorySha256": self.inventory_sha256,
            "snapshotDigest": self.snapshot_digest,
        }


def snapshot_digest(cases) -> str:
    lines = sorted(
        f"{c.origin}\t{c.case_id}\t{c.role}\t{c.source_sha256}\t"
        f"{c.stdout_sha256 or '-'}\t{c.manifest_sha256}"
        for c in cases
    )
    return sha256_bytes("\n".join(lines).encode("utf-8"))


def load_snapshot(research_root: str | None = None, specs=None,
                  inventory_name: str = INVENTORY_NAME,
                  strict_flags: bool = False) -> Snapshot:
    """Load every audited manifest into one normalized snapshot.

    Raises AdapterError with code + full problem list when any input is
    missing, stale, duplicated, malformed, or claims success.
    """
    root = research_root or DEFAULT_RESEARCH_ROOT
    specs = list(specs) if specs is not None else default_specs()
    checks = _Checks()

    inventory_path = os.path.join(root, inventory_name)
    if not os.path.exists(inventory_path):
        raise AdapterError(
            "INVENTORY_DRIFT",
            f"no inventory at {inventory_name}",
            [{"code": "INVENTORY_DRIFT",
              "message": f"no inventory at {inventory_name}"}],
        )
    inventory_bytes = read_bytes(inventory_path)
    try:
        inventory = json.loads(inventory_bytes.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise AdapterError(
            "INVENTORY_DRIFT",
            f"inventory is not UTF-8 JSON ({error})",
            [{"code": "INVENTORY_DRIFT",
              "message": f"inventory is not UTF-8 JSON ({error})"}],
        )
    remaining = _check_inventory(inventory, checks)

    cases: list = []
    origins: list = []
    for spec in specs:
        summary = _load_one(spec, root, checks, cases)
        if summary is not None:
            origins.append(summary)

    _check_duplicate_positives(cases, checks)
    coverage = _check_coverage(cases, remaining, checks)

    if strict_flags:
        for case in cases:
            if not case.required.complete:
                checks.add("INCOMPLETE_FLAGS",
                           f"{case.origin}/{case.case_id}: required execution flags "
                           f"are not fully stated")

    checks.refuse()

    return Snapshot(
        kind="SOURCE_ONLY_UNRUN",
        cases=tuple(cases),
        origins=tuple(origins),
        coverage=coverage,
        inventory_sha256=sha256_bytes(inventory_bytes),
        snapshot_digest=snapshot_digest(cases),
    )


# --------------------------------------------------------------------------
# Runner-facing export
# --------------------------------------------------------------------------

def case_to_run_spec(case: NormalizedCase) -> dict:
    """Return the exact bytes and flags a bounded runner would need."""
    return {
        "origin": case.origin,
        "caseId": case.case_id,
        "topicId": case.topic_id,
        "topicIndex": case.topic_index,
        "role": case.role,
        "controlKind": case.control_kind,
        "expectedOutcome": case.expected_outcome(),
        "sourcePath": case.source_relpath,
        "sourceSha256": case.source_sha256,
        "sourceBytesLength": len(case.source_bytes),
        "sourceBytes": case.source_bytes.decode("utf-8"),
        "expectedStdoutSha256": case.stdout_sha256,
        "expectedStdoutLength": len(case.stdout_bytes) if case.stdout_bytes else None,
        "expectedStdout": (case.stdout_bytes.decode("utf-8")
                           if case.stdout_bytes is not None else None),
        "expectedCompileExit": case.compile_exit,
        "expectedRuntimeExit": case.runtime_exit,
        "expectedCompilerCode": case.compiler_code,
        "executionStatus": case.execution_status,
        "observed": None,
        "requiredFlags": {
            "javaMajor": case.required.java_major,
            "javacMajor": case.required.javac_major,
            "compileFlags": list(case.required.compile_flags),
            "runtimeAssertions": case.required.runtime_assertions,
            "stdoutComparison": case.required.stdout_comparison,
            "hostDoesNotEstablishOhos": case.required.host_does_not_establish_ohos,
            "boundedCleanupRequired": case.required.bounded_cleanup_required,
            "complete": case.required.complete,
        },
        "manifest": case.manifest_name,
        "manifestSha256": case.manifest_sha256,
    }


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    strict = "--strict-flags" in argv
    try:
        snapshot = load_snapshot(strict_flags=strict)
    except AdapterError as error:
        print(f"REFUSED {error.code}: {error.message}")
        for problem in error.problems:
            print(f"  - [{problem['code']}] {problem['message']}")
        return 1
    print(json.dumps(snapshot.to_dict(), ensure_ascii=False, indent=1))
    print("NOTE: source-only snapshot. Nothing compiled or ran; every case stays UNRUN.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
