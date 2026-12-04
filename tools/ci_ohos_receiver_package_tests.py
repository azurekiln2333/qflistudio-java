#!/usr/bin/env python3
"""Hosted integration regressions for live OHOS receiver packaging guards.

The actual accepted Core checkout and upstream sync/check populate isolated
consumer/report trees. Only unrelated product/Flutter checkout identity, the
historical unsigned-profile Git boundary, compiler commands and collection are
doubled. No SDK, dependency installation or download occurs. Reaching the
collection double proves orchestration only, never compilation, package content,
receiver activation or runtime acceptance.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

if (os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or sys.platform != "linux"):
    raise RuntimeError("OHOS receiver packaging regressions require GitHub-hosted Linux")

sys.dont_write_bytecode = True
REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_app_package as package
import ci_ohos_receiver as receiver


PRODUCT_CORE_REF = "8e031313ffc8d531c5a6b4d131f721f35da04c86"
FLUTTER_REF = "adaf911c35c9136a7d18fc424d714c9ec7724e60"
RECEIVER_IDENTITY = {
    "sourceRevision": "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524",
    "sourcePath": "interop/ohos/receiver/v1",
    "destination": "interop/shared/core",
    "syncToolBlob": "b7d499d16ea0d674107c3cc73b2a9c3fc18872dd",
    "manifestSha256": "075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de",
    "fileCount": 10,
}


class ReceiverPackageHostedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = Path(os.environ["QFLI_TOOLCHAIN_CORE_ROOT"])
        if not cls.core.is_absolute() or cls.core.is_symlink() or not cls.core.is_dir():
            raise RuntimeError("Workflow must supply the actual accepted Core checkout")
        # The independent receiver input must never advance the product or SDK.
        if package.CORE_COMMIT != PRODUCT_CORE_REF or package.FLUTTER_COMMIT != FLUTTER_REF:
            raise AssertionError("The existing product Core/Flutter pins changed")
        if receiver.CORE_REF != RECEIVER_IDENTITY["sourceRevision"]:
            raise AssertionError("The receiver helper no longer targets the accepted source")

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(
            prefix="ohos-receiver-package-", dir=os.environ["RUNNER_TEMP"],
        )
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.consumer_root = self.root / "java"
        self.consumer = self.consumer_root / "ohos/entry/src/main/ets"
        self.consumer.mkdir(parents=True)
        self.peer = self.consumer / "peer-owned.ets"
        self.peer.write_bytes(b"unrelated consumer source\n")
        self.args = SimpleNamespace(
            platform="ohos", arch="arm64-v8a", target="ohos-arm64-v8a",
            core=self.root / "product-core", flutter_root=self.root / "flutter",
            receiver_core=self.core, output=self.root / "output",
        )
        self.args.output.mkdir()
        self.reports = self.args.output / "reports/receiver"
        self.destination = self.consumer / RECEIVER_IDENTITY["destination"]
        self.source = self.destination / "index.ets"
        self.manifest = {
            "status": "incomplete", "core": {"commit": PRODUCT_CORE_REF},
            "dependencies_prepared": True,
            # Only the unrelated build precondition is represented here. No
            # native restore or package-integrity result is claimed by this DTO.
            "native_inputs": [{"fixture": "outside the receiver guard boundary"}],
            "packages": [], "device_runtime_verified": False,
        }
        root_patch = mock.patch.object(package, "ROOT", self.consumer_root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        # Real helper, real source verification and real upstream --sync/--check.
        package.prepare_ohos_receiver(self.args, self.manifest)
        self.assert_receipt(self.manifest["ohos_receiver"], "prepare")
        self.assert_upstream_command("prepare-sync.log", "--sync")
        self.assert_upstream_command("prepare-check.log", "--check")
        self.original_source = self.source.read_bytes()

    def read_receipt(self, phase: str) -> dict:
        return json.loads((self.reports / f"{phase}.json").read_text(encoding="utf-8"))

    def assert_receipt(self, receipt: dict, phase: str) -> None:
        self.assertEqual({key: receipt[key] for key in RECEIVER_IDENTITY}, RECEIVER_IDENTITY)
        self.assertEqual(receipt["status"], "checked")
        self.assertEqual(receipt["checkStatus"], "passed")
        self.assertEqual(receipt["phase"], phase)
        self.assertEqual(receipt["licenseStatus"], "absent_at_accepted_source")
        self.assertNotIn("licensePath", receipt)
        self.assertNotIn("licenseSha256", receipt)

    def assert_upstream_command(self, filename: str, mode: str) -> None:
        lines = (self.reports / filename).read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines)
        command = json.loads(lines[0])
        self.assertEqual(command, [
            sys.executable, "-I", "-B", str(self.core / "tool/interop/sync_ohos_receiver.py"),
            mode, "--core-root", str(self.core),
            "--core-ref", RECEIVER_IDENTITY["sourceRevision"],
            "--consumer-root", str(self.consumer),
        ])

    @contextlib.contextmanager
    def build_boundaries(self, *, mutate_during: str | None = None):
        """Leave package guards and all receiver/upstream execution real."""
        events = []

        def checkout_identity(path):
            if Path(path) == self.args.core:
                return PRODUCT_CORE_REF
            if Path(path) == self.args.flutter_root:
                return FLUTTER_REF
            raise AssertionError(f"Unexpected checkout identity lookup: {path}")

        def compiler(command, log, **_options):
            executable = str(command[0])
            if executable == str(self.args.flutter_root / "bin/flutter"):
                self.assertEqual(list(command[1:3]), ["build", "hap"])
                name = "flutter"
            elif executable == "hvigorw":
                self.assertEqual(command[1], "assembleApp")
                name = "hvigor"
            else:
                raise AssertionError(f"Receiver/upstream command reached compiler double: {command}")
            self.assertEqual(Path(log).parent, self.args.output / "reports")
            events.append(name)
            if mutate_during == name:
                self.source.write_bytes(self.original_source + b"\n// drift during compiler boundary\n")
            return ""

        def collect(args, manifest):
            self.assertIs(args, self.args)
            self.assertIs(manifest, self.manifest)
            # A successful collection call must follow both actual live checks.
            for phase in ("before-build", "after-build"):
                self.assert_receipt(manifest["ohos_receiver_checks"][phase], phase)
                self.assert_receipt(self.read_receipt(phase), phase)
                self.assert_upstream_command(f"{phase}-check.log", "--check")
            events.append("collect")

        # unsigned_ohos_profile asks Git about its disposable product checkout.
        # This isolated consumer is intentionally not a Git/SDK fixture; its
        # historical signing-profile boundary is unrelated to receiver integrity.
        with mock.patch.object(package, "git_head", side_effect=checkout_identity), \
                mock.patch.object(package, "unsigned_ohos_profile"), \
                mock.patch.object(package, "run", side_effect=compiler) as compile_mock, \
                mock.patch.object(package, "collect", side_effect=collect) as collect_mock:
            yield SimpleNamespace(events=events, compiler=compile_mock, collect=collect_mock)

    def assert_prebuild_rejection(self) -> None:
        with self.build_boundaries() as calls:
            with self.assertRaises(RuntimeError):
                package.build(self.args, self.manifest)
            calls.compiler.assert_not_called()
            calls.collect.assert_not_called()
            self.assertEqual(calls.events, [])
        self.assertEqual(self.peer.read_bytes(), b"unrelated consumer source\n")
        self.assertEqual(self.manifest["core"]["commit"], PRODUCT_CORE_REF)

    def test_valid_exact_source_passes_both_live_checks_before_collect(self) -> None:
        with self.build_boundaries() as calls:
            package.build(self.args, self.manifest)
            self.assertEqual(calls.events, ["flutter", "hvigor", "collect"])
            self.assertEqual(calls.compiler.call_count, 2)
            calls.collect.assert_called_once_with(self.args, self.manifest)
        metadata = (self.destination / "CORE-SOURCE-MANIFEST.json").read_bytes()
        self.assertEqual(hashlib.sha256(metadata).hexdigest(), RECEIVER_IDENTITY["manifestSha256"])
        decoded = json.loads(metadata)
        self.assertEqual(decoded["sourceRevision"], RECEIVER_IDENTITY["sourceRevision"])
        self.assertEqual(decoded["sourcePath"], RECEIVER_IDENTITY["sourcePath"])
        self.assertEqual(len(decoded["files"]), 10)
        self.assertEqual(
            {path.name for path in self.destination.iterdir()},
            {row["path"] for row in decoded["files"]}
            | {"CORE-SOURCE-MANIFEST.json", "CORE-SOURCE.sha256"},
        )
        for row in decoded["files"]:
            body = (self.destination / row["path"]).read_bytes()
            self.assertEqual(len(body), row["length"])
            self.assertEqual(hashlib.sha256(body).hexdigest(), row["sha256"])
        self.assertEqual((self.reports / "CORE-SOURCE-MANIFEST.json").read_bytes(), metadata)
        self.assertEqual((self.destination / "CORE-SOURCE.sha256").read_bytes(),
                         (RECEIVER_IDENTITY["manifestSha256"] + "\n").encode("ascii"))
        self.assertEqual(self.source.read_bytes(), self.original_source)
        self.assertFalse(self.manifest["device_runtime_verified"])
        self.assertEqual(self.manifest["packages"], [], "Collection is a double, not a package receipt")
        self.assertEqual(package.CORE_COMMIT, PRODUCT_CORE_REF)

    def test_modified_generated_source_prevents_build_and_collect(self) -> None:
        changed = self.original_source + b"\n// before-build drift\n"
        self.source.write_bytes(changed)
        self.assert_prebuild_rejection()
        self.assertEqual(self.source.read_bytes(), changed, "Live check must not repair drift")
        self.assertEqual(self.read_receipt("before-build")["checkStatus"], "failed")
        self.assertIn("modified: index.ets", (self.reports / "before-build-check.log").read_text())

    def test_missing_generated_source_prevents_build_and_collect(self) -> None:
        self.source.unlink()
        self.assert_prebuild_rejection()
        self.assertFalse(self.source.exists(), "Live check must not regenerate a missing source")
        self.assertEqual(self.read_receipt("before-build")["checkStatus"], "failed")
        self.assertIn("missing: index.ets", (self.reports / "before-build-check.log").read_text())

    def test_unexpected_generated_source_prevents_build_and_collect(self) -> None:
        unexpected = self.destination / "foreign.ets"
        unexpected.write_bytes(b"foreign generated-tree member\n")
        self.assert_prebuild_rejection()
        self.assertEqual(unexpected.read_bytes(), b"foreign generated-tree member\n")
        self.assertEqual(self.source.read_bytes(), self.original_source)

    def test_drift_inserted_by_either_compiler_boundary_prevents_collect(self) -> None:
        for boundary in ("flutter", "hvigor"):
            with self.subTest(boundary=boundary):
                self.source.write_bytes(self.original_source)
                self.manifest["ohos_receiver_checks"] = {}
                with self.build_boundaries(mutate_during=boundary) as calls:
                    with self.assertRaises(RuntimeError):
                        package.build(self.args, self.manifest)
                    self.assertEqual(calls.events, ["flutter", "hvigor"])
                    self.assertEqual(calls.compiler.call_count, 2)
                    calls.collect.assert_not_called()
                self.assert_receipt(self.read_receipt("before-build"), "before-build")
                self.assertEqual(self.read_receipt("after-build")["checkStatus"], "failed")
                self.assertNotIn("after-build", self.manifest["ohos_receiver_checks"])
                self.assertNotEqual(self.source.read_bytes(), self.original_source)
                self.assertIn("modified: index.ets", (self.reports / "after-build-check.log").read_text())

    def test_old_success_receipts_cannot_bypass_a_new_live_check(self) -> None:
        with self.build_boundaries() as calls:
            package.build(self.args, self.manifest)
            calls.collect.assert_called_once()
        old_checks = copy.deepcopy(self.manifest["ohos_receiver_checks"])
        old_after = (self.reports / "after-build.json").read_bytes()
        self.assertEqual(self.manifest["status"], "passed")
        self.assert_receipt(self.read_receipt("prepare"), "prepare")
        self.source.write_bytes(self.original_source + b"\n// drift after old success\n")
        self.assert_prebuild_rejection()
        # The prior successful DTO/report still exists. Only the fresh upstream
        # check detects the changed tree and blocks a second compiler/collect.
        self.assertEqual(self.manifest["ohos_receiver_checks"], old_checks)
        self.assertEqual((self.reports / "after-build.json").read_bytes(), old_after)
        self.assertEqual(self.read_receipt("before-build")["status"], "failed")

    def test_preparation_identity_mismatch_rejects_even_with_a_valid_live_tree(self) -> None:
        prepared = copy.deepcopy(self.manifest["ohos_receiver"])
        for field, expected in RECEIVER_IDENTITY.items():
            with self.subTest(field=field):
                self.manifest["ohos_receiver"] = copy.deepcopy(prepared)
                self.manifest["ohos_receiver"][field] = (
                    expected + 1 if type(expected) is int else "different-" + expected
                )
                self.manifest["ohos_receiver_checks"] = {}
                with self.build_boundaries() as calls:
                    with self.assertRaisesRegex(RuntimeError, f"preparation differs at {field}"):
                        package.build(self.args, self.manifest)
                    calls.compiler.assert_not_called()
                    calls.collect.assert_not_called()
                # The helper really checked the exact source; orchestration must
                # independently reject its disagreement with preparation identity.
                self.assert_receipt(self.read_receipt("before-build"), "before-build")
                self.assert_upstream_command("before-build-check.log", "--check")
                self.assertEqual(self.manifest["ohos_receiver_checks"], {})
                self.assertEqual(self.source.read_bytes(), self.original_source)


if __name__ == "__main__":
    unittest.main()
