#!/usr/bin/env python3
"""Hosted integration tests for the actual accepted OHOS receiver sync helper.

Run after the workflow exports QFLI_TOOLCHAIN_CORE_ROOT. The accepted checkout
is read-only. Real upstream sync/check commands populate isolated consumers;
negative Git/source mutations use disposable --no-hardlinks hosted clones.
This suite does not recreate the upstream manifest generator or mock success.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

if (os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or sys.platform != "linux"):
    raise RuntimeError("OHOS receiver helper tests require GitHub-hosted Linux")

sys.dont_write_bytecode = True
REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_ohos_receiver as receiver


CORE_REF = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
SYNC_TOOL = "tool/interop/sync_ohos_receiver.py"
SYNC_TOOL_BLOB = "b7d499d16ea0d674107c3cc73b2a9c3fc18872dd"
SOURCE_PATH = "interop/ohos/receiver/v1"
DESTINATION_PATH = "interop/shared/core"
MANIFEST_SHA256 = "075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de"
MANIFEST_NAME = "CORE-SOURCE-MANIFEST.json"
DIGEST_NAME = "CORE-SOURCE.sha256"
SOURCE_NAMES = {
    "capability_codec.ets", "event_writer.ets", "identity.ets", "index.ets",
    "payload_grants.ets", "receiver_host.ets", "request_codec.ets",
    "session_registry.ets", "strict_json.ets", "types.ets",
}
REPORT_NAMES = {
    MANIFEST_NAME, DIGEST_NAME, "prepare.json", "before-build.json", "after-build.json",
    "prepare-sync.log", "prepare-check.log", "before-build-check.log", "after-build-check.log",
}


def git(root: Path, *arguments: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *arguments], timeout=60)


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def snapshot(root: Path) -> dict:
    """Observe bytes and links without following linked directories."""
    if not root.exists() and not root.is_symlink():
        return {}
    result = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            result[relative] = ("link", os.readlink(path))
        elif path.is_file():
            result[relative] = ("file", path.read_bytes())
        elif path.is_dir():
            result[relative] = ("directory",)
        else:
            raise AssertionError(f"Unexpected fixture entry: {relative}")
    return result


class ReceiverHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = Path(os.environ["QFLI_TOOLCHAIN_CORE_ROOT"])
        if not cls.core.is_absolute() or cls.core.is_symlink() or not cls.core.is_dir():
            raise RuntimeError("Workflow must export an absolute real accepted Core checkout")
        if git(cls.core, "rev-parse", "HEAD").decode("ascii").strip() != CORE_REF:
            raise RuntimeError("Receiver tests require the accepted Core revision")
        if git(cls.core, "rev-parse", f"HEAD:{SYNC_TOOL}").decode("ascii").strip() != SYNC_TOOL_BLOB:
            raise RuntimeError("Receiver tests require the accepted sync tool blob")
        if (cls.core / SYNC_TOOL).read_bytes() != git(cls.core, "show", f"{CORE_REF}:{SYNC_TOOL}"):
            raise RuntimeError("Accepted sync tool working source differs")

        # Independent immutable input oracle, not an upstream manifest generator.
        cls.sources = {}
        tree = git(cls.core, "ls-tree", "-r", "-z", CORE_REF, "--", SOURCE_PATH)
        for record in tree.split(b"\0"):
            if not record:
                continue
            header, raw_path = record.split(b"\t", 1)
            mode, kind, object_id = header.decode("ascii").split()
            if mode != "100644" or kind != "blob":
                raise RuntimeError("Accepted receiver contains a nonregular Git source")
            name = raw_path.decode("utf-8").removeprefix(SOURCE_PATH + "/")
            cls.sources[name] = git(cls.core, "cat-file", "blob", object_id)
        if set(cls.sources) != SOURCE_NAMES:
            raise RuntimeError("Accepted receiver no longer has the pinned ten-file set")

        cls.temporary = tempfile.TemporaryDirectory(
            prefix="ohos-receiver-helper-", dir=os.environ["RUNNER_TEMP"],
        )
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.scratch = Path(cls.temporary.name)
        cls.baseline = cls.scratch / "actual upstream baseline"
        cls.baseline.mkdir()
        cls.baseline_consumer = cls.baseline / "consumer"
        cls.baseline_consumer.mkdir()
        cls.baseline_reports = cls.baseline / "reports"
        cls.baseline_receipt = receiver.prepare(
            cls.core, cls.baseline_consumer, cls.baseline_reports,
        )

    def setUp(self) -> None:
        self.root = self.scratch / self._testMethodName
        self.root.mkdir()

    def case(self, name: str, *, prepared: bool = True) -> SimpleNamespace:
        root = self.root / name
        root.mkdir()
        consumer, reports = root / "consumer", root / "reports"
        if prepared:
            shutil.copytree(self.baseline_consumer, consumer)
            shutil.copytree(self.baseline_reports, reports)
        else:
            consumer.mkdir()
        # Unrelated consumer content must survive prepare and every check.
        (consumer / "peer-owned.ets").write_bytes(b"peer source outside derived tree\n")
        return SimpleNamespace(
            root=root, consumer=consumer, reports=reports,
            destination=consumer / DESTINATION_PATH, evidence=reports / "receiver",
        )

    def invoke(self, paths: SimpleNamespace, operation: str,
               *, core: Path | None = None) -> dict:
        selected = self.core if core is None else core
        if operation == "prepare":
            return receiver.prepare(selected, paths.consumer, paths.reports)
        return receiver.check(selected, paths.consumer, paths.reports, operation)

    def assert_receipt(self, paths: SimpleNamespace, receipt: dict, phase: str,
                       *, success: bool) -> None:
        self.assertEqual({key: receipt[key] for key in (
            "sourceRevision", "sourcePath", "destination", "syncToolBlob",
            "manifestSha256", "fileCount", "phase",
        )}, {
            "sourceRevision": CORE_REF, "sourcePath": SOURCE_PATH,
            "destination": DESTINATION_PATH, "syncToolBlob": SYNC_TOOL_BLOB,
            "manifestSha256": MANIFEST_SHA256, "fileCount": 10, "phase": phase,
        })
        self.assertEqual(receipt["status"], "checked" if success else "failed")
        if success:
            self.assertEqual(receipt["checkStatus"], "passed")
        else:
            self.assertIn(receipt["checkStatus"], ("failed", "not_run"))
        self.assertNotIn("licenseSha256", receipt)
        self.assertEqual(receipt["licenseStatus"], "absent_at_accepted_source")
        self.assertEqual(json.loads((paths.evidence / f"{phase}.json").read_bytes()), receipt)

    def assert_exact_sources_and_evidence(self, paths: SimpleNamespace) -> None:
        actual = {path.relative_to(paths.destination).as_posix(): path.read_bytes()
                  for path in paths.destination.rglob("*") if path.is_file()}
        self.assertEqual(set(actual), SOURCE_NAMES | {MANIFEST_NAME, DIGEST_NAME})
        for name, original in self.sources.items():
            self.assertEqual(actual[name], original, name)
        manifest_bytes = actual[MANIFEST_NAME]
        self.assertEqual(sha256(manifest_bytes), MANIFEST_SHA256)
        self.assertFalse(manifest_bytes.endswith(b"\n"))
        self.assertEqual(actual[DIGEST_NAME], (MANIFEST_SHA256 + "\n").encode("ascii"))
        manifest = json.loads(manifest_bytes)
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual(manifest["sourceRevision"], CORE_REF)
        self.assertEqual(manifest["sourcePath"], SOURCE_PATH)
        self.assertEqual({row["path"] for row in manifest["files"]}, SOURCE_NAMES)
        self.assertEqual(len(manifest["files"]), 10)
        for row in manifest["files"]:
            original = self.sources[row["path"]]
            self.assertEqual(row["length"], len(original))
            self.assertEqual(row["sha256"], sha256(original))
        for name in (MANIFEST_NAME, DIGEST_NAME):
            self.assertEqual((paths.evidence / name).read_bytes(), actual[name])
        self.assertEqual((paths.consumer / "peer-owned.ets").read_bytes(),
                         b"peer source outside derived tree\n")
        self.assertFalse((paths.evidence / "LICENSE").exists())
        self.assertFalse((paths.evidence / "Core-LICENSE.txt").exists())

    def assert_command(self, paths: SimpleNamespace, log_name: str, mode: str) -> None:
        text = (paths.evidence / log_name).read_text(encoding="utf-8")
        self.assertEqual(json.loads(text.splitlines()[0]), [
            sys.executable, "-I", "-B", str(self.core / SYNC_TOOL), mode,
            "--core-root", str(self.core), "--core-ref", CORE_REF,
            "--consumer-root", str(paths.consumer),
        ])
        self.assertIn("receiver source matches" if mode == "--check"
                      else "receiver source synchronized", text)

    def assert_unsafe_refusal(self, paths: SimpleNamespace, operation: str,
                              *, core: Path | None = None) -> None:
        before = snapshot(paths.root)
        with self.assertRaises(RuntimeError):
            self.invoke(paths, operation, core=core)
        self.assertEqual(snapshot(paths.root), before,
                         "Unsafe preflight changed source, reports, logs or owner data")

    def clone_core(self) -> Path:
        fixture = self.root / "isolated-core"
        subprocess.run(
            ["git", "clone", "--quiet", "--local", "--no-hardlinks", "--no-checkout",
             str(self.core), str(fixture)], check=True, capture_output=True, timeout=120,
        )
        subprocess.run(
            ["git", "-C", str(fixture), "checkout", "--quiet", "--detach", CORE_REF],
            check=True, capture_output=True, timeout=120,
        )
        return fixture

    def test_prepare_runs_real_sync_then_check_with_exact_ten_file_authority(self) -> None:
        paths = self.case("fresh consumer with spaces", prepared=False)
        receipt = self.invoke(paths, "prepare")
        self.assert_receipt(paths, receipt, "prepare", success=True)
        self.assert_exact_sources_and_evidence(paths)
        self.assert_command(paths, "prepare-sync.log", "--sync")
        self.assert_command(paths, "prepare-check.log", "--check")
        self.assertEqual({path.name for path in paths.evidence.iterdir()}, {
            MANIFEST_NAME, DIGEST_NAME, "prepare.json", "prepare-sync.log", "prepare-check.log",
        })

    def test_before_after_and_repeated_check_leave_sources_and_snapshots_unchanged(self) -> None:
        paths = self.case("repeat checks")
        before = snapshot(paths.consumer)
        prepared = (paths.evidence / "prepare.json").read_bytes()
        sync_log = (paths.evidence / "prepare-sync.log").read_bytes()
        check_log = (paths.evidence / "prepare-check.log").read_bytes()
        for phase in ("before-build", "after-build", "after-build"):
            with self.subTest(phase=phase):
                receipt = self.invoke(paths, phase)
                self.assert_receipt(paths, receipt, phase, success=True)
                self.assertEqual(snapshot(paths.consumer), before)
                self.assert_exact_sources_and_evidence(paths)
                self.assert_command(paths, f"{phase}-check.log", "--check")
        self.assertEqual((paths.evidence / "prepare.json").read_bytes(), prepared)
        self.assertEqual((paths.evidence / "prepare-sync.log").read_bytes(), sync_log)
        self.assertEqual((paths.evidence / "prepare-check.log").read_bytes(), check_log)
        self.assertEqual({path.name for path in paths.evidence.iterdir()}, REPORT_NAMES)

    def test_check_rejects_missing_modified_extra_and_metadata_without_repair(self) -> None:
        for name in ("missing", "modified", "manifest", "digest"):
            with self.subTest(drift=name):
                paths = self.case(name)
                # A previous success is not current check acceptance.
                self.invoke(paths, "after-build")
                if name == "missing":
                    (paths.destination / "index.ets").unlink()
                elif name == "modified":
                    (paths.destination / "index.ets").write_bytes(b"peer drift\n")
                elif name == "manifest":
                    (paths.destination / MANIFEST_NAME).write_bytes(b"{}")
                else:
                    (paths.destination / DIGEST_NAME).write_bytes(b"0" * 64 + b"\n")
                before = snapshot(paths.consumer)
                evidence = {key: (paths.evidence / key).read_bytes()
                            for key in (MANIFEST_NAME, DIGEST_NAME, "prepare.json")}
                with self.assertRaises(RuntimeError):
                    self.invoke(paths, "after-build")
                self.assertEqual(snapshot(paths.consumer), before)
                for key, original in evidence.items():
                    self.assertEqual((paths.evidence / key).read_bytes(), original)
                receipt = json.loads((paths.evidence / "after-build.json").read_bytes())
                self.assert_receipt(paths, receipt, "after-build", success=False)
                self.assertEqual(receipt["checkStatus"], "failed")

    def test_check_requires_existing_exact_evidence_and_never_recreates_it(self) -> None:
        for name in (MANIFEST_NAME, DIGEST_NAME):
            for mutation in ("missing", "modified"):
                with self.subTest(name=name, mutation=mutation):
                    paths = self.case(name + "-" + mutation)
                    target = paths.evidence / name
                    if mutation == "missing":
                        target.unlink()
                    else:
                        target.write_bytes(b"evidence drift\n")
                    before = snapshot(paths.consumer)
                    expected = target.read_bytes() if target.exists() else None
                    if mutation == "modified":
                        self.assert_unsafe_refusal(paths, "before-build")
                    else:
                        with self.assertRaises(RuntimeError):
                            self.invoke(paths, "before-build")
                        receipt = json.loads((paths.evidence / "before-build.json").read_bytes())
                        self.assert_receipt(paths, receipt, "before-build", success=False)
                    self.assertEqual(snapshot(paths.consumer), before)
                    self.assertEqual(target.read_bytes() if target.exists() else None, expected)

    def test_unexpected_owner_paths_stop_sync_and_check_before_any_write(self) -> None:
        for extra in ("file", "directory"):
            with self.subTest(extra=extra):
                paths = self.case("unexpected-" + extra)
                # An old passed receipt must not authorize either current operation.
                self.invoke(paths, "before-build")
                if extra == "file":
                    (paths.destination / "owner-extra.ets").write_bytes(b"preserve me\n")
                else:
                    (paths.destination / "owner-directory").mkdir()
                (paths.destination / "index.ets").write_bytes(b"do not repair owner drift\n")
                self.assert_unsafe_refusal(paths, "prepare")
                self.assert_unsafe_refusal(paths, "before-build")
                self.assert_unsafe_refusal(paths, "after-build")

    def test_wrong_head_and_modified_tool_fail_in_disposable_clone(self) -> None:
        fixture = self.clone_core()
        paths = self.case("tool drift")
        tool = fixture / SYNC_TOOL
        original = tool.read_bytes()
        tool.write_bytes(original + b"\n# isolated tool drift\n")
        try:
            self.assert_unsafe_refusal(paths, "prepare", core=fixture)
            self.assert_unsafe_refusal(paths, "before-build", core=fixture)
        finally:
            tool.write_bytes(original)
        subprocess.run(
            ["git", "-C", str(fixture), "-c", "user.name=Hosted fixture",
             "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
             "commit", "--quiet", "--allow-empty", "-m", "Fixture wrong receiver checkout"],
            check=True, capture_output=True, timeout=30,
        )
        paths = self.case("wrong head")
        self.assert_unsafe_refusal(paths, "prepare", core=fixture)
        self.assert_unsafe_refusal(paths, "after-build", core=fixture)

    def test_report_and_derived_aliases_fail_before_any_writes(self) -> None:
        for operation in ("prepare", "before-build", "after-build"):
            for role in ("source", MANIFEST_NAME, DIGEST_NAME, "prepare.json",
                         "before-build.json", "after-build.json", "prepare-sync.log",
                         "prepare-check.log", "before-build-check.log", "after-build-check.log"):
                for mode in ("symlink", "hardlink"):
                    with self.subTest(operation=operation, role=role, mode=mode):
                        paths = self.case(f"{operation}-{role}-{mode}")
                        outsider = paths.root / "outside-owner.bin"
                        outsider.write_bytes(b"preserve unrelated source\n")
                        target = (paths.destination / "index.ets" if role == "source"
                                  else paths.evidence / role)
                        if target.exists():
                            target.unlink()
                        if mode == "symlink":
                            target.symlink_to(outsider)
                        else:
                            os.link(outsider, target)
                        self.assert_unsafe_refusal(paths, operation)

    def test_linked_roots_hidden_dot_segments_and_overlaps_fail_without_writes(self) -> None:
        for operation in ("prepare", "before-build"):
            for role in ("consumer", "reports"):
                for hidden in (False, True):
                    with self.subTest(operation=operation, role=role, hidden=hidden):
                        paths = self.case(f"{operation}-{role}-{hidden}")
                        target = getattr(paths, role)
                        link = paths.root / "linked-root"
                        link.symlink_to(target, target_is_directory=True)
                        value = link / ".." / target.name if hidden else link
                        setattr(paths, role, value)
                        self.assert_unsafe_refusal(paths, operation)
            for overlap in ("same", "reports-in-consumer", "consumer-in-reports"):
                with self.subTest(operation=operation, overlap=overlap):
                    paths = self.case(operation + "-" + overlap)
                    if overlap == "same":
                        paths.reports = paths.consumer
                    elif overlap == "reports-in-consumer":
                        paths.reports = paths.consumer / "nested-reports"
                    else:
                        paths.consumer = paths.reports / "receiver"
                    self.assert_unsafe_refusal(paths, operation)
        paths = self.case("linked-derived-parent")
        shared = paths.consumer / "interop/shared"
        outside = paths.root / "moved-shared"
        shared.rename(outside)
        shared.symlink_to(outside, target_is_directory=True)
        self.assert_unsafe_refusal(paths, "prepare")
        self.assert_unsafe_refusal(paths, "after-build")

    def test_protected_core_paths_and_external_source_hardlinks_are_unsafe(self) -> None:
        fixture = self.clone_core()
        protected = fixture / SOURCE_PATH / "index.ets"
        original = protected.read_bytes()
        for role in ("report", "log", "derived"):
            with self.subTest(role=role):
                paths = self.case(role)
                alias = {"report": paths.evidence / "prepare.json",
                         "log": paths.evidence / "after-build-check.log",
                         "derived": paths.destination / "index.ets"}[role]
                if alias.exists():
                    alias.unlink()
                os.link(protected, alias)
                try:
                    self.assert_unsafe_refusal(paths, "prepare", core=fixture)
                    self.assert_unsafe_refusal(paths, "after-build", core=fixture)
                    self.assertEqual(protected.read_bytes(), original)
                finally:
                    alias.unlink()
                    protected.write_bytes(original)
        paths = self.case("reports-inside-core")
        paths.reports = fixture / "receiver-reports-must-not-exist"
        self.assert_unsafe_refusal(paths, "prepare", core=fixture)
        self.assertFalse(paths.reports.exists())
        paths = self.case("consumer-is-core")
        paths.consumer = fixture
        self.assert_unsafe_refusal(paths, "prepare", core=fixture)
        self.assertFalse((fixture / DESTINATION_PATH).exists())

    def test_unknown_report_files_and_invalid_phases_preserve_prior_receipts(self) -> None:
        paths = self.case("foreign report")
        (paths.evidence / "owner-notes.txt").write_bytes(b"owner report data\n")
        self.assert_unsafe_refusal(paths, "prepare")
        self.assert_unsafe_refusal(paths, "before-build")
        paths = self.case("invalid phases")
        for phase in ("prepare", "repeat", "negative", "../after-build", "", "BEFORE-BUILD"):
            with self.subTest(phase=phase):
                before = snapshot(paths.root)
                with self.assertRaises(RuntimeError):
                    receiver.check(self.core, paths.consumer, paths.reports, phase)
                self.assertEqual(snapshot(paths.root), before)

    def test_host_guard_refuses_before_any_source_or_report_access(self) -> None:
        paths = self.case("host guard")
        missing = paths.root / "missing-core"
        for environment in (
            {"GITHUB_ACTIONS": "false", "RUNNER_ENVIRONMENT": "github-hosted"},
            {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"},
        ):
            with self.subTest(environment=environment):
                # Only host admission changes; actual producer is never mocked.
                with mock.patch.dict(os.environ, environment):
                    self.assert_unsafe_refusal(paths, "prepare", core=missing)
                    self.assert_unsafe_refusal(paths, "before-build", core=missing)


if __name__ == "__main__":
    unittest.main(verbosity=2)
