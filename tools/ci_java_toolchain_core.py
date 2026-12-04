#!/usr/bin/env python3
"""Prepare and invoke the accepted Core producer on GitHub-hosted runners.

The producer checkout is independent of the product's Core dependency. Reuse
the product's verified SDK bootstrap without creating product-pin provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import stat
from types import SimpleNamespace

import ci_app_package as ci


CORE_REF = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
PRODUCER = "tool/interop/canonicalize_capabilities.dart"
PRODUCER_BLOB = "a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd"


def require_hosted():
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise RuntimeError("Core capability preparation requires a GitHub-hosted runner")


def git(core: Path, *arguments: str) -> bytes:
    return subprocess.check_output(
        ["git", "-C", str(core), *arguments], timeout=30,
    )


def verify_source(core: Path):
    if not core.is_absolute() or core.is_symlink() or not core.is_dir():
        raise RuntimeError("Core producer root must be an absolute checkout directory")
    for revision, expected in (("HEAD", CORE_REF), (f"HEAD:{PRODUCER}", PRODUCER_BLOB)):
        if git(core, "rev-parse", revision).decode("ascii").strip() != expected:
            raise RuntimeError(f"Core producer checkout differs at {revision}")
    source = core / PRODUCER
    if (source.is_symlink() or not source.is_file()
            or source.read_bytes() != git(core, "show", f"{CORE_REF}:{PRODUCER}")):
        raise RuntimeError("Core producer source differs from its accepted blob")
    if git(core, "status", "--porcelain", "--untracked-files=no", "--",
           "lib", "tool", "vendor", "pubspec.yaml").strip():
        raise RuntimeError("Core producer package source has tracked modifications")
    if (core / "pubspec_overrides.yaml").exists():
        raise RuntimeError("Core producer package must use its accepted dependency declarations")


def _preflight_path(path: Path, label: str, *, require_file: bool = False) -> Path:
    """Validate a target and every existing parent before any writer runs."""
    raw = Path(path)
    if not raw.is_absolute():
        raise RuntimeError(f"{label} must be absolute")
    if any(part in (".", "..") for part in raw.parts):
        raise RuntimeError(f"{label} must not contain dot path segments")
    path = Path(os.path.abspath(raw))
    current = Path(path.anchor)
    parts = path.parts[1:]
    for part in parts[:-1]:
        current /= part
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError:
            raise RuntimeError(f"{label} has a missing parent: {current}") from None
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            raise RuntimeError(f"{label} has a symlink or non-directory parent: {current}")
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return path
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        raise RuntimeError(f"{label} must be an unlinked regular file")
    if require_file and not stat.S_ISREG(mode):
        raise RuntimeError(f"{label} must be a regular file")
    return path


def _under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _preflight_generate_paths(
    core: Path, source: Path, output: Path, digest: Path, report: Path,
    generate_log: Path, check_log: Path,
) -> tuple[Path, Path, Path, Path, Path, Path]:
    """Reject aliases and overlap before the producer or evidence writers run."""
    core = core.resolve(strict=True)
    paths = (
        _preflight_path(source, "Capability input", require_file=True),
        _preflight_path(output, "Capability output"),
        _preflight_path(digest, "Capability digest"),
        _preflight_path(report, "Producer report"),
        _preflight_path(generate_log, "Generation log"),
        _preflight_path(check_log, "Check log"),
    )
    labels = ("Capability input", "Capability output", "Capability digest",
              "Producer report", "Generation log", "Check log")
    for path, label in zip(paths, labels):
        if _under(path, core) or _under(core, path):
            raise RuntimeError(f"{label} overlaps the protected Core checkout")
    for index, left in enumerate(paths):
        for right in paths[index + 1:]:
            if left == right or _under(left, right) or _under(right, left):
                raise RuntimeError("Producer input, outputs, report and logs must be disjoint")
    identities = {}
    for path, label in zip(paths, labels):
        if path.exists():
            identity = path.stat()
            if identity.st_nlink > 1:
                raise RuntimeError(f"{label} is a hardlink alias and is not writable safely")
            key = (identity.st_dev, identity.st_ino)
            previous = identities.get(key)
            if previous is not None:
                raise RuntimeError(f"{label} aliases {previous}")
            identities[key] = label
    return paths


def setup(core: Path, output: Path):
    require_hosted()
    verify_source(core)
    reports = output / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    args = SimpleNamespace(
        platform="linux", core=core, output=output,
        flutter_root=Path(os.environ["RUNNER_TEMP"]) / "qfli-toolchain-flutter",
    )
    receipt = {
        "sourceRevision": CORE_REF, "producerPath": PRODUCER,
        "producerBlob": PRODUCER_BLOB, "status": "preparing",
        "sourceCheckout": str(core), "flutter": {},
    }
    try:
        ci.setup_flutter(args, receipt)
        ci.run([ci.flutter(args), "pub", "get"], reports / "core-pub-get.log",
               cwd=core, env=ci.environment("linux"), timeout=900)
        verify_source(core)
        _, receipt["resolvedLock"] = ci.report_resolved_lock(
            core / "pubspec.lock", reports, "producer-pubspec.lock",
        )
        receipt["status"] = "ready"
        ci.publish_environment({"QFLI_TOOLCHAIN_CORE_ROOT": core})
    except Exception as error:
        receipt.update(status="failed", error=str(error))
        raise
    finally:
        ci.write_json(output / "producer-setup.json", receipt)


def generate(core: Path, source: Path, output: Path, digest: Path, report: Path):
    require_hosted()
    verify_source(core)
    if not all(path.is_absolute() for path in (source, output, digest, report)):
        raise RuntimeError("Capability input, pair and report paths must be absolute")
    generate_log = report.parent / "capabilities-generate.log"
    check_log = report.parent / "capabilities-check.log"
    source, output, digest, report, generate_log, check_log = _preflight_generate_paths(
        core, source, output, digest, report, generate_log, check_log,
    )
    original = source.read_bytes()
    dart = Path(os.environ["QFLI_FLUTTER_ROOT"]) / "bin/dart"
    command = [dart, "run", PRODUCER, "--input", source,
               "--output", output, "--digest-output", digest]
    receipt = {
        "sourceRevision": CORE_REF, "producerPath": PRODUCER,
        "producerBlob": PRODUCER_BLOB,
        "inputSha256": hashlib.sha256(original).hexdigest(),
        "status": "generating",
    }
    try:
        ci.run(command, generate_log,
               cwd=core, timeout=180)
        ci.run([*command, "--check"], check_log,
               cwd=core, timeout=180)
        verify_source(core)
        if source.read_bytes() != original:
            raise RuntimeError("Core producer changed the original Java capability input")
        canonical = output.read_bytes()
        actual_digest = hashlib.sha256(canonical).hexdigest()
        if digest.read_bytes() != actual_digest.encode("ascii"):
            raise RuntimeError("Core producer returned a mismatched output pair")
        receipt.update(status="generated_and_checked", capabilitiesSha256=actual_digest,
                       capabilitiesBytes=len(canonical))
    except Exception as error:
        receipt.update(status="failed", error=str(error))
        raise
    finally:
        ci.write_json(report, receipt)
        print(json.dumps(receipt, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("setup")
    prepare.add_argument("--core", type=Path, required=True)
    prepare.add_argument("--output", type=Path, required=True)
    produce = commands.add_parser("generate")
    produce.add_argument("--core", type=Path, required=True)
    produce.add_argument("--input", type=Path, required=True)
    produce.add_argument("--output", type=Path, required=True)
    produce.add_argument("--digest-output", type=Path, required=True)
    produce.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "setup":
        setup(args.core, args.output)
    else:
        generate(args.core, args.input, args.output, args.digest_output, args.report)


if __name__ == "__main__":
    main()
