#!/usr/bin/env python3
"""Synchronize accepted Core receiver source only on GitHub-hosted runners.

This independent derived input does not change the product Core dependency or
activate a receiver/action. Core's actual pinned tool produces and checks its
metadata; this wrapper preserves those bytes, not a second manifest generator.
The accepted source has no applicable license file. No license or final
redistribution acceptance is asserted, and no vendor license is substituted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys


CORE_REF = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
SYNC_TOOL = "tool/interop/sync_ohos_receiver.py"
SYNC_TOOL_BLOB = "b7d499d16ea0d674107c3cc73b2a9c3fc18872dd"
SOURCE_PATH = "interop/ohos/receiver/v1"
DESTINATION_PATH = "interop/shared/core"
MANIFEST_NAME = "CORE-SOURCE-MANIFEST.json"
DIGEST_NAME = "CORE-SOURCE.sha256"
MANIFEST_SHA256 = "075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de"
FILE_COUNT = 10
PHASES = ("before-build", "after-build")
REPORT_FILES = frozenset((
    MANIFEST_NAME, DIGEST_NAME, "prepare.json", "before-build.json", "after-build.json",
    "prepare-sync.log", "prepare-check.log", "before-build-check.log", "after-build-check.log",
))


def require_hosted() -> None:
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise RuntimeError("OHOS receiver source preparation requires a GitHub-hosted runner")


def _path(path: Path, *, directory: bool, must_exist: bool = False) -> Path:
    """Inspect lexical components before normalization can hide a linked parent."""
    path = Path(path)
    if not path.is_absolute() or any(part in (".", "..") for part in path.parts):
        raise RuntimeError("Receiver paths must be absolute without dot segments")
    current = Path(path.anchor)
    for index, part in enumerate(path.parts[1:], start=1):
        current /= part
        leaf = index == len(path.parts) - 1
        try:
            details = current.lstat()
        except FileNotFoundError:
            if must_exist:
                raise RuntimeError(f"Required receiver path is missing: {current}") from None
            continue
        is_directory = directory or not leaf
        if ((is_directory and not stat.S_ISDIR(details.st_mode))
                or (not is_directory and not stat.S_ISREG(details.st_mode))):
            raise RuntimeError(f"Receiver path is linked or nonregular: {current}")
        if not is_directory and details.st_nlink != 1:
            raise RuntimeError(f"Receiver file has a hardlink alias: {current}")
    if must_exist and not path.exists():
        raise RuntimeError(f"Required receiver path is missing: {path}")
    return path


def _within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _inventory(root: Path, allowed: set[str] | frozenset[str]) -> dict[str, Path]:
    """Preflight every generated leaf, including stale and hidden entries."""
    _path(root, directory=True)
    if not root.exists():
        return {}
    directories = {parent.as_posix() for name in allowed
                   for parent in PurePosixPath(name).parents if parent.as_posix() != "."}
    found = {}
    for item in sorted(root.rglob("*")):
        relative = item.relative_to(root).as_posix()
        details = item.lstat()
        if stat.S_ISDIR(details.st_mode):
            if relative not in directories:
                raise RuntimeError(f"Unexpected receiver directory: {relative}")
        elif stat.S_ISREG(details.st_mode):
            if details.st_nlink != 1:
                raise RuntimeError(f"Receiver file has a hardlink alias: {item}")
            if relative not in allowed:
                raise RuntimeError(f"Unexpected receiver file: {relative}")
            found[relative] = item
        else:
            raise RuntimeError(f"Receiver tree contains a link or special file: {item}")
    return found


def _git(core: Path, *arguments: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(core), *arguments], capture_output=True, timeout=30,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )
    if result.returncode:
        raise RuntimeError("Cannot read accepted Core Git source: "
                           + result.stderr.decode("utf-8", errors="replace")[-12_000:])
    return result.stdout


def _verify_source(core: Path) -> dict[str, bytes]:
    _path(core, directory=True, must_exist=True)
    if Path(os.fsdecode(_git(core, "rev-parse", "--show-toplevel")).strip()) != core:
        raise RuntimeError("Core receiver root must be the actual checkout root")
    for revision, expected in (("HEAD", CORE_REF), (f"HEAD:{SYNC_TOOL}", SYNC_TOOL_BLOB)):
        if _git(core, "rev-parse", revision).decode("ascii").strip() != expected:
            raise RuntimeError(f"Core receiver source differs at {revision}")
    script = _path(core / SYNC_TOOL, directory=False, must_exist=True)
    if script.read_bytes() != _git(core, "show", f"{CORE_REF}:{SYNC_TOOL}"):
        raise RuntimeError("Receiver sync executable differs from its accepted blob")
    source = {}
    tree = _git(core, "ls-tree", "-r", "-z", CORE_REF, "--", SOURCE_PATH + "/")
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        header, raw_path = entry.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split(" ")
        name = raw_path.decode("utf-8", errors="strict")
        if (mode not in ("100644", "100755") or kind != "blob"
                or not name.startswith(SOURCE_PATH + "/")):
            raise RuntimeError("Receiver source contains an unexpected Git entry")
        relative = name[len(SOURCE_PATH) + 1:]
        if (not relative or PurePosixPath(relative).is_absolute()
                or any(part in ("", ".", "..") for part in relative.split("/"))
                or "\\" in relative or ":" in relative
                or relative in (MANIFEST_NAME, DIGEST_NAME)):
            raise RuntimeError("Receiver source contains an unsafe path")
        source[relative] = _git(core, "cat-file", "blob", blob)
    if len(source) != FILE_COUNT:
        raise RuntimeError("Accepted receiver source count differs")
    return source


def _preflight(core: Path, consumer: Path, reports: Path):
    core = _path(core, directory=True, must_exist=True)
    consumer = _path(consumer, directory=True, must_exist=True)
    reports = _path(reports, directory=True)
    roots = (core, consumer, reports)
    for index, left in enumerate(roots):
        for right in roots[index + 1:]:
            if _within(left, right) or _within(right, left):
                raise RuntimeError("Core, consumer and report roots must be disjoint")
    source = _verify_source(core)
    destination = consumer / DESTINATION_PATH
    evidence = reports / "receiver"
    _inventory(destination, set(source) | {MANIFEST_NAME, DIGEST_NAME})
    _inventory(evidence, REPORT_FILES)
    # Existing snapshot bytes are immutable evidence, not repair targets.
    for name in (MANIFEST_NAME, DIGEST_NAME):
        snapshot = _path(evidence / name, directory=False)
        if snapshot.exists():
            _validate_metadata_part(name, snapshot.read_bytes())
    return core, consumer, destination, evidence, source


def _validate_metadata_part(name: str, content: bytes) -> None:
    if name == MANIFEST_NAME:
        if content.endswith(b"\n") or hashlib.sha256(content).hexdigest() != MANIFEST_SHA256:
            raise RuntimeError("Receiver manifest differs from the accepted upstream digest")
    elif content != (MANIFEST_SHA256 + "\n").encode("ascii"):
        raise RuntimeError("Receiver digest must be the accepted lowercase SHA-256 plus LF")


def _write(path: Path, content: bytes) -> None:
    _path(path, directory=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    _path(path, directory=False)
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o644)
    with os.fdopen(descriptor, "wb") as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
            raise RuntimeError("Receiver evidence target is nonregular or aliased")
        stream.truncate(0)
        stream.write(content)


def _run(core: Path, consumer: Path, mode: str, log: Path) -> None:
    _verify_source(core)
    command = [sys.executable, "-I", "-B", str(core / SYNC_TOOL), mode,
               "--core-root", str(core), "--core-ref", CORE_REF,
               "--consumer-root", str(consumer)]
    prefix = (json.dumps(command) + "\n").encode("utf-8")
    try:
        result = subprocess.run(
            command, cwd=core, capture_output=True, timeout=180,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"},
        )
    except subprocess.TimeoutExpired as error:
        _write(log, prefix + (error.stdout or b"") + (error.stderr or b"") + b"\ntimeout\n")
        raise RuntimeError("Receiver sync/check timed out") from error
    except OSError as error:
        _write(log, prefix + str(error).encode("utf-8", errors="replace") + b"\n")
        raise RuntimeError("Cannot invoke accepted receiver sync/check") from error
    _write(log, prefix + result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Accepted receiver {mode} failed: "
                           + result.stderr.decode("utf-8", errors="replace")[-12_000:])
    _verify_source(core)


def _metadata(destination: Path, source: dict[str, bytes]) -> dict[str, bytes]:
    actual = _inventory(destination, set(source) | {MANIFEST_NAME, DIGEST_NAME})
    if set(actual) != set(source) | {MANIFEST_NAME, DIGEST_NAME}:
        raise RuntimeError("Receiver destination is missing accepted source or metadata")
    for name, expected in source.items():
        if actual[name].read_bytes() != expected:
            raise RuntimeError(f"Receiver source differs from the immutable Core blob: {name}")
    metadata = {name: actual[name].read_bytes() for name in (MANIFEST_NAME, DIGEST_NAME)}
    for name, content in metadata.items():
        _validate_metadata_part(name, content)
    return metadata


def _execute(core: Path, consumer: Path, reports: Path, *, phase: str, sync: bool) -> dict:
    require_hosted()
    # All unsafe inputs, existing generated leaves and evidence are checked
    # before commands, directory creation, logs or receipts can overwrite data.
    core, consumer, destination, evidence, source = _preflight(core, consumer, reports)
    receipt = {
        "sourceRevision": CORE_REF, "sourcePath": SOURCE_PATH,
        "destination": DESTINATION_PATH, "syncToolBlob": SYNC_TOOL_BLOB,
        "manifestSha256": MANIFEST_SHA256, "fileCount": FILE_COUNT,
        "licenseStatus": "absent_at_accepted_source",
        "status": "failed", "checkStatus": "not_run", "phase": phase,
    }
    try:
        if sync:
            _run(core, consumer, "--sync", evidence / "prepare-sync.log")
        receipt["checkStatus"] = "failed"
        _run(core, consumer, "--check", evidence / f"{phase}-check.log")
        metadata = _metadata(destination, source)
        for name, content in metadata.items():
            snapshot = evidence / name
            if sync and not snapshot.exists():
                _write(snapshot, content)
            if not snapshot.exists() or snapshot.read_bytes() != content:
                raise RuntimeError("Receiver report snapshot differs from actual upstream output")
        # Reinspect after the actual command and evidence copy; never rely on
        # a prior report or presence of generated files as a passing check.
        _inventory(evidence, REPORT_FILES)
        if _verify_source(core) != source or _metadata(destination, source) != metadata:
            raise RuntimeError("Receiver source changed during preparation/check")
        receipt.update(status="checked", checkStatus="passed")
    except Exception as error:
        _write(evidence / f"{phase}.json",
               (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode("utf-8"))
        if isinstance(error, RuntimeError):
            raise
        raise RuntimeError("Receiver preparation/check failed") from error
    _write(evidence / f"{phase}.json",
           (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    return receipt


def prepare(core: Path, consumer: Path, reports: Path) -> dict:
    """Run actual upstream sync then check and preserve exact output metadata."""
    return _execute(core, consumer, reports, phase="prepare", sync=True)


def check(core: Path, consumer: Path, reports: Path, phase: str) -> dict:
    """Check current source without repairing destination or metadata snapshots."""
    require_hosted()
    if phase not in PHASES:
        raise RuntimeError("Receiver check phase must be before-build or after-build")
    return _execute(core, consumer, reports, phase=phase, sync=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "check"):
        command = commands.add_parser(name)
        command.add_argument("--core", type=Path, required=True)
        command.add_argument("--consumer", type=Path, required=True)
        command.add_argument("--reports", type=Path, required=True)
        if name == "check":
            command.add_argument("--phase", choices=PHASES, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare(args.core, args.consumer, args.reports)
    else:
        result = check(args.core, args.consumer, args.reports, args.phase)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
