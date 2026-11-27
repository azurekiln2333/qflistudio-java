#!/usr/bin/env python3
"""Validate the inert recovered-source archive without loading its payloads.

This contract runs on GitHub-hosted runners only. It reads the reviewed
candidate list, CSV ledgers, and recovered bytes. It never imports, executes,
compiles, applies, or otherwise interprets a recovered payload.
"""

from __future__ import annotations

import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RECOVERY = ROOT / ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source"
REVIEW = ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source-review.md"
CANDIDATES = RECOVERY / "candidate-paths.txt"
DISPOSITIONS = RECOVERY / "disposition.csv"
VERBATIM = RECOVERY / "verbatim-copy-receipts.csv"
PRIVACY = RECOVERY / "privacy-derivative-receipts.csv"
CURATED = RECOVERY / "curated-note-receipts.csv"
GITATTRIBUTES = ROOT / ".gitattributes"
CURATED_REFERENCE = (".trellis/tasks/11-26-github-cloud-migration/research/"
                     "recovered-source/provenance.md#curated-disposition-for-16-withheld-provenance-bodies")
SUPPORT = {
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/README.md",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/provenance.md",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/verbatim-copy-receipts.csv",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/privacy-derivative-receipts.csv",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/curated-note-receipts.csv",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/disposition.csv",
    ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/candidate-paths.txt",
}
RECOVERY_PREFIX = ".trellis/tasks/11-26-github-cloud-migration/research/recovered-source/"


def fail(message: str) -> None:
    raise RuntimeError(message)


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        fail(f"Missing recovery ledger: {path}")
    with path.open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def safe_ledger_source_path(raw: str, label: str) -> str:
    """Validate historical source spelling without touching the source path."""
    value = raw.replace("\\", "/")
    parts = value.split("/")
    if (not value or value.startswith("/") or ":" in parts[0]
            or "\x00" in value or any(part in ("", ".", "..") for part in parts)):
        fail(f"Unsafe {label} path: {raw!r}")
    return value


def safe_repo_path(raw: str, label: str) -> str:
    """Validate a repository-relative path and return its POSIX spelling."""
    value = raw.replace("\\", "/")
    parts = value.split("/")
    if (not value or value.startswith("/") or ":" in parts[0]
            or "\x00" in value or any(part in ("", ".", "..") for part in parts)):
        fail(f"Unsafe {label} path: {raw!r}")
    candidate = ROOT.joinpath(*parts)
    root = ROOT.resolve()
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise RuntimeError(f"{label} escapes repository: {raw!r}") from error
    current = ROOT
    for part in parts:
        current /= part
        if current.is_symlink():
            fail(f"Symlink is not allowed in {label} path: {raw!r}")
    return value


def tracked_paths() -> set[str]:
    output = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return {item for item in output.decode("utf-8").split("\0") if item}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def numeric(row: dict[str, str], field: str, path: Path) -> int:
    value = row.get(field, "")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise RuntimeError(f"{path.name}: invalid {field}: {value!r}") from error
    if parsed < 0:
        fail(f"{path.name}: negative {field}: {value!r}")
    return parsed


def enforce_verbatim_attributes(paths: set[str]) -> None:
    """Require exact -text rules for the reviewed verbatim payload paths only."""
    if len(paths) != 87 or any(any(mark in path for mark in "*?[") for path in paths):
        fail("Verbatim receipt paths must contain exactly 87 literal paths")
    expected = {f"{path} -text" for path in paths}
    if not GITATTRIBUTES.is_file():
        fail("Missing root .gitattributes for verbatim payload rules")
    actual = {
        line.strip()
        for line in GITATTRIBUTES.read_text(encoding="utf-8").splitlines()
        if line.strip().startswith(RECOVERY_PREFIX)
    }
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        fail(f"Verbatim .gitattributes rules differ: missing={missing[:3]} extra={extra[:3]}")


def main() -> int:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        print("Run recovery contract checks on GitHub Actions only.", file=sys.stderr)
        return 2

    candidate_lines = CANDIDATES.read_text(encoding="utf-8").splitlines()
    if len(candidate_lines) != 116 or any(not line for line in candidate_lines):
        fail(f"Expected 116 non-empty candidate paths, got {len(candidate_lines)}")
    candidates = [safe_repo_path(line, "candidate") for line in candidate_lines]
    if len(set(candidates)) != 116:
        fail("Candidate list contains duplicate paths")
    if REVIEW not in candidates or not SUPPORT.issubset(candidates):
        fail("Candidate list is missing the reviewed report or ledger/supporting paths")
    if any(path != REVIEW and not path.startswith(RECOVERY_PREFIX) for path in candidates):
        fail("Candidate list contains a path outside the inert recovery tree")
    payloads = set(candidates) - SUPPORT - {REVIEW}
    if len(payloads) != 108:
        fail(f"Expected 108 payload candidates, got {len(payloads)}")

    tracked = tracked_paths()
    archive_tracked = {path for path in tracked
                       if path.startswith(RECOVERY_PREFIX) or path == REVIEW}
    if archive_tracked != set(candidates):
        fail("Tracked recovery archive does not match the exact candidate set")
    missing_tracked = sorted(set(candidates) - tracked)
    if missing_tracked:
        fail("Candidate paths are not all tracked: " + ", ".join(missing_tracked[:5]))
    for relative in candidates:
        path = ROOT / relative
        if not path.is_file() or path.is_symlink():
            fail(f"Candidate is not a regular non-symlink file: {relative}")

    disposition_rows = read_csv(DISPOSITIONS)
    if len(disposition_rows) != 124:
        fail(f"Expected 124 disposition rows, got {len(disposition_rows)}")
    receipt_numbers = sorted(numeric(row, "receiptRow", DISPOSITIONS) for row in disposition_rows)
    if receipt_numbers != list(range(1, 125)):
        fail("Disposition receiptRow values must cover exactly 1..124")
    source_paths = [safe_ledger_source_path(row.get("sourceRelativePath", ""),
                                            "disposition source")
                    for row in disposition_rows]
    if len(set(source_paths)) != 124:
        fail("Disposition source paths are not unique")
    expected_dispositions = {
        "verbatim-inert": 87,
        "privacy-derivative-inert": 21,
        "private-original-curated": 16,
    }
    actual_dispositions = {}
    for row in disposition_rows:
        actual_dispositions[row.get("disposition", "")] = actual_dispositions.get(
            row.get("disposition", ""), 0) + 1
    if actual_dispositions != expected_dispositions:
        fail(f"Unexpected disposition counts: {actual_dispositions}")

    disposition_destinations: dict[str, dict[str, str]] = {}
    for row in disposition_rows:
        disposition = row.get("disposition", "")
        destination = row.get("recoveryDestination", "")
        # These 16 rows intentionally point to one curated Markdown anchor.
        # The anchor is a ledger reference, not a file path or payload.
        if disposition == "private-original-curated":
            if destination != CURATED_REFERENCE:
                fail(f"Unexpected curated disposition reference: {destination!r}")
            continue
        if not destination.startswith(RECOVERY_PREFIX):
            fail(f"Missing payload disposition destination: {destination!r}")
        destination = safe_repo_path(destination, "disposition destination")
        if destination not in payloads:
            fail(f"Disposition destination is not an exact payload candidate: {destination}")
        if destination in disposition_destinations:
            fail(f"Duplicate disposition destination: {destination}")
        disposition_destinations[destination] = row
    if set(disposition_destinations) != payloads:
        fail("Disposition destinations do not map exactly to the 108 payload candidates")

    receipt_sets = [
        ("verbatim", VERBATIM, 87),
        ("privacy", PRIVACY, 19),
        ("curated", CURATED, 2),
    ]
    receipts: list[tuple[str, str, Path, dict[str, str]]] = []
    verbatim_paths: set[str] = set()
    for kind, path, expected_count in receipt_sets:
        rows = read_csv(path)
        if len(rows) != expected_count:
            fail(f"Expected {expected_count} {kind} receipt rows, got {len(rows)}")
        for row in rows:
            source = safe_ledger_source_path(row.get("sourceRelativePath", ""),
                                             f"{kind} source")
            recovery = safe_repo_path(row.get("recoveryPath", ""), f"{kind} recovery")
            if recovery not in payloads:
                fail(f"{kind} receipt points outside exact payload set: {recovery}")
            for field in ("originalBytes", "backupBytes", "recoveredBytes"):
                numeric(row, field, path)
            receipts.append((kind, source, path, row))
            if kind == "verbatim":
                verbatim_paths.add(recovery)
    recovery_paths = [row["recoveryPath"] for _, _, _, row in receipts]
    enforce_verbatim_attributes(verbatim_paths)
    if len(set(recovery_paths)) != 108 or set(recovery_paths) != payloads:
        fail("Receipt recovery paths do not map exactly to the 108 payload candidates")

    for kind, source, ledger, row in receipts:
        recovery = row["recoveryPath"]
        disposition = disposition_destinations.get(recovery)
        if disposition is None:
            fail(f"Receipt has no disposition mapping: {recovery}")
        if disposition.get("sourceRelativePath") != source:
            fail(f"Source mapping differs between ledgers for: {recovery}")
        path = ROOT / recovery
        raw = path.read_bytes()
        raw_size = len(raw)
        expected_size = numeric(row, "recoveredBytes", ledger)
        raw_digest = hashlib.sha256(raw).hexdigest()
        if kind == "verbatim" and raw_size != expected_size:
            fail(f"Hosted byte length differs for {recovery}: {raw_size} != {expected_size}")
        # Derivative receipts describe the pre-Git authored copy. Git may
        # normalize their line endings. Record its hosted representation
        # separately; only the 87 -text snapshots promise raw size equality.
        # This is a digest of hosted recovered content only. It is not an
        # equality claim against the private original or backup source.
        print(f"recovery-digest {recovery} mode=raw bytes={raw_size} "
              f"receipt-bytes={expected_size} sha256={raw_digest} kind={kind}")

    print("Recovery contract: 116 candidates, 108 payloads, 124 dispositions, 108 hosted digests.")
    print("Recovered payloads were inspected as inert bytes only; none was imported or executed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"Recovery contract failed: {error}", file=sys.stderr)
        raise SystemExit(1)
