"""Fabricated controls only. No SDK/JVM/WSL/build/device or child process."""
import copy
import hashlib
import json
import os
import pathlib
import sys
import tempfile
import unittest
import urllib.parse
from unittest.mock import patch

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_full as protocol


def job(pid):
    return {"rootCreated": True, "assignedBeforeResume": True, "rootTerminal": True,
            "rootIdentityVerified": True, "terminalConfirmed": True, "jobActiveProcesses": 0,
            "pid": pid, "creationFiletime100ns": "12345", "processHandle": "456", "exitCode": 0}


def fixtures():
    worker = {"suite": "full", "grant": "FRESH-test", "nextOwner": "c-coordinator", "runnerPid": 44,
              "deadlineSeconds": 210, "allObservedProcessesTerminal": True, "windowsJobsTerminal": True,
              "linuxCleanupConfirmed": True, "rootIdentitiesConfirmed": True, "jobActiveProcesses0": True,
              "handlesClosed": True, "outerTerminalClaimed": False, "finalReleasePublished": False,
              "processes": [job(45)], "passed": True, "sourceDrift": [], "errors": []}
    outer = {"suite": "full", "budget": dict(protocol.BUDGET), "grant": "FRESH-test",
             "nextOwner": "c-coordinator", "outerPid": 99, "outerCreationFiletime100ns": "987",
             "outerTerminalClaimed": False, "finalReleasePublished": False, "automaticSuccessorGrant": False,
             "status": "PENDING_ACTUAL_OUTER_TOOL_TERMINAL", "ownedJobs": [job(43), job(44)],
             "ackDelivered": True, "handlesClosed": True, "workerReport": worker, "passed": True,
             "sourceDrift": [], "errors": []}
    observation = {"toolTerminal": True, "exitCode": 0, "toolResultId": "actual-root-tool-result",
                   "outerPid": 99, "outerCreationFiletime100ns": "987", "elapsedFromAckSeconds": 100.5}
    return outer, observation


class FullProtocolControls(unittest.TestCase):
    def gate(self, report, observation, suite="full"):
        return protocol.release_eligibility(report, observation, suite=suite)

    def test_exact_full_proofs_permit_handoff(self):
        result = self.gate(*fixtures())
        self.assertTrue(result["eligible"])
        self.assertTrue(result["passed"])
        self.assertTrue(result["within240Seconds"])

    def test_selected_outer_and_worker_suite_confusion_denied(self):
        for suite in ("integration", "jdk17", "exercise17", "debugger", "", None):
            with self.subTest(suite=suite):
                report, observation = fixtures()
                self.assertFalse(self.gate(report, observation, suite)["eligible"])
                report["suite"] = suite
                self.assertFalse(self.gate(report, observation)["eligible"])
                report, observation = fixtures()
                report["workerReport"]["suite"] = suite
                self.assertFalse(self.gate(report, observation)["eligible"])

    def test_pending_or_forged_terminal_denied(self):
        for field, value in (("toolTerminal", False), ("toolTerminal", "true"), ("exitCode", True),
                             ("exitCode", None), ("toolResultId", " "), ("outerPid", 100),
                             ("outerCreationFiletime100ns", "988")):
            with self.subTest(field=field, value=value):
                report, observation = fixtures()
                observation[field] = value
                self.assertFalse(self.gate(report, observation)["eligible"])

    def test_exact_job_fields_cannot_be_forged(self):
        for field, value in (("terminalConfirmed", "true"), ("rootIdentityVerified", False),
                             ("rootTerminal", False), ("jobActiveProcesses", 1), ("jobActiveProcesses", False),
                             ("pid", True), ("creationFiletime100ns", ""), ("processHandle", "0"),
                             ("exitCode", None)):
            with self.subTest(field=field):
                report, observation = fixtures()
                report["ownedJobs"][1][field] = value
                self.assertFalse(self.gate(report, observation)["eligible"])

    def test_internal_cleanup_proof_missing_denied(self):
        for field in ("allObservedProcessesTerminal", "windowsJobsTerminal", "linuxCleanupConfirmed",
                      "rootIdentitiesConfirmed", "jobActiveProcesses0", "handlesClosed", "processes",
                      "runnerPid", "grant", "nextOwner", "deadlineSeconds"):
            with self.subTest(field=field):
                report, observation = fixtures()
                report["workerReport"].pop(field)
                self.assertFalse(self.gate(report, observation)["eligible"])

    def test_foreign_worker_pid_denied(self):
        report, observation = fixtures()
        report["workerReport"]["runnerPid"] = 777
        self.assertFalse(self.gate(report, observation)["eligible"])

    def test_publisher_failure_or_missing_job_denied(self):
        for update in ({"ackDelivered": False}, {"handlesClosed": False}, {"ownedJobs": []}):
            report, observation = fixtures()
            report.update(update)
            self.assertFalse(self.gate(report, observation)["eligible"])
        report, observation = fixtures()
        report["ownedJobs"][0]["exitCode"] = 1
        self.assertFalse(self.gate(report, observation)["eligible"])

    def test_self_terminal_or_automatic_release_claim_denied(self):
        for field in ("outerTerminalClaimed", "finalReleasePublished", "automaticSuccessorGrant"):
            report, observation = fixtures()
            report[field] = True
            self.assertFalse(self.gate(report, observation)["eligible"])

    def test_failed_suite_releases_only_after_actual_cleanup(self):
        report, observation = fixtures()
        report["passed"] = report["workerReport"]["passed"] = False
        report["ownedJobs"][1]["exitCode"] = observation["exitCode"] = 1
        report["workerReport"]["processes"][0]["exitCode"] = 1
        result = self.gate(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])
        report["ownedJobs"][1]["jobActiveProcesses"] = 1
        self.assertFalse(self.gate(report, observation)["eligible"])

    def test_elapsed_invalid_or_budget_overrun_cannot_pass(self):
        for value in (None, True, -1, float("nan"), float("inf"), "100"):
            report, observation = fixtures()
            observation["elapsedFromAckSeconds"] = value
            self.assertFalse(self.gate(report, observation)["eligible"])
        report, observation = fixtures()
        observation["elapsedFromAckSeconds"] = 240.001
        result = self.gate(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["within240Seconds"])
        self.assertFalse(result["passed"])

    def test_reviewed_deadlines_are_fixed_and_finite(self):
        self.assertEqual(protocol.validate_budget(dict(protocol.BUDGET)), protocol.BUDGET)
        for field in protocol.BUDGET:
            for value in (0, -1, True, float("nan"), float("inf"), protocol.BUDGET[field] + 1):
                with self.subTest(field=field, value=value):
                    changed = dict(protocol.BUDGET)
                    changed[field] = value
                    with self.assertRaises(ValueError):
                        protocol.validate_budget(changed)

    def test_frozen_readiness_denies_suite_budget_and_hash_drift(self):
        current = {"known-source": "abc"}
        ready = {"suite": "full", "budget": dict(protocol.BUDGET), "sourceHashes": current,
                 "sourceCount": 1, "sourceManifestSha256": protocol.base.canonical_digest(current)}
        protocol.verify_readiness(ready, current, "full", protocol.BUDGET)
        for field, value in (("suite", "jdk17"), ("budget", {}), ("sourceCount", True),
                             ("sourceCount", 2), ("sourceHashes", {}), ("sourceManifestSha256", "wrong")):
            with self.subTest(field=field):
                changed = copy.deepcopy(ready)
                changed[field] = value
                with self.assertRaises(ValueError):
                    protocol.verify_readiness(changed, current, "full", protocol.BUDGET)

    def test_pinned_dependency_drift_denied_without_process_launch(self):
        with patch.object(protocol, "digest", return_value="wrong"):
            with self.assertRaisesRegex(ValueError, "pinned dependency drift"):
                protocol.check_pinned()

    def test_source_drift_or_error_cannot_claim_pass(self):
        for target, field, value in (("outer", "sourceDrift", ["changed"]), ("outer", "errors", ["failure"]),
                                     ("worker", "sourceDrift", ["changed"]), ("worker", "errors", ["failure"])):
            report, observation = fixtures()
            container = report if target == "outer" else report["workerReport"]
            container[field] = value
            result = self.gate(report, observation)
            self.assertTrue(result["eligible"])
            self.assertFalse(result["passed"])

    def test_no_worker_or_jdk_or_exercise_scope_substitution(self):
        for suite in ("jdk17", "exercise17", "integration"):
            with self.assertRaises(ValueError):
                protocol.frozen_inputs(suite)
        self.assertFalse(hasattr(protocol.worker.HostWindow, "publish"))


class DependencyInventoryControls(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory(prefix="java_full_inventory_")
        self.addCleanup(self.scratch.cleanup)
        self.base = pathlib.Path(self.scratch.name)
        self.repo = self.base / "java"
        self.config = self.repo / ".dart_tool/package_config.json"
        self.config.parent.mkdir(parents=True)
        self.packages = []
        for name, directory, library in (
            ("qfli_java", self.repo, "lib"),
            ("qfli_studio_core", self.base / "core", "lib"),
            ("re_editor", self.base / "packages/re editor 名字", "sources dir"),
            ("icons_asset_only", self.base / "icons", "lib"),
        ):
            directory.mkdir(parents=True, exist_ok=True)
            (directory / "pubspec.yaml").write_text("name: " + name + "\n", encoding="utf-8")
            if name != "icons_asset_only":
                (directory / library).mkdir()
                (directory / library / "source.dart").write_text("// " + name, encoding="utf-8")
            (directory / "assets").mkdir()
            (directory / "assets/data.bin").write_bytes(name.encode())
            relative = os.path.relpath(directory, self.config.parent).replace("\\", "/")
            self.packages.append({"name": name, "rootUri": urllib.parse.quote(relative) + "/",
                                  "packageUri": urllib.parse.quote(library) + "/"})
        (self.repo / "tools").mkdir()
        (self.repo / "tools/spring_boot.lock.json").write_text('{"version":"test"}', encoding="utf-8")
        (self.repo / "assets/spring").mkdir()
        (self.repo / "assets/spring/manifest.json").write_text('["fixture.jar"]', encoding="utf-8")
        (self.repo / "assets/spring/fixture.jar").write_bytes(b"jar-one")
        (self.repo / "test/fixtures").mkdir(parents=True)
        (self.repo / "test/fixtures/class.bin").write_bytes(b"fixture")
        self.font = self.base / "optional-font.ttf"
        self.save_config()

    def save_config(self):
        self.config.write_text(json.dumps({"configVersion": 2, "packages": self.packages}), encoding="utf-8")

    def capture(self):
        return protocol.full_dependency_inputs(self.repo, self.config, external_fonts=[("optional", self.font)])

    def test_actual_encoded_relative_uri_and_custom_library_are_bound(self):
        values = self.capture()
        self.assertEqual(values["full/package/re_editor/lib/source.dart"],
                         hashlib.sha256(b"// re_editor").hexdigest())
        self.assertIn("full/package/qfli_studio_core/lib/source.dart", values)
        self.assertIn("full/package/icons_asset_only/assets/data.bin", values)
        self.assertNotIn("full/package/icons_asset_only/lib/source.dart", values)
        self.assertIn("full/package/icons_asset_only/@resolution", values)
        self.assertIn("full/test-data/tools/spring_boot.lock.json", values)
        self.assertIn("full/test-data/fixtures/class.bin", values)

    def test_reenumeration_detects_modification_addition_and_removal(self):
        for path in (self.base / "packages/re editor 名字/sources dir/source.dart",
                     self.repo / "assets/spring/fixture.jar", self.repo / "assets/spring/manifest.json",
                     self.base / "core/assets/data.bin", self.repo / "test/fixtures/class.bin"):
            with self.subTest(path=str(path)):
                baseline = self.capture()
                before = path.read_bytes()
                path.write_bytes(before + b"changed")
                self.assertNotEqual(self.capture(), baseline)
                path.write_bytes(before)
                path.unlink()
                self.assertNotEqual(self.capture(), baseline)
                path.write_bytes(before)
                extra = path.with_name("new-" + path.name)
                extra.write_bytes(b"new")
                self.assertNotEqual(self.capture(), baseline)
                extra.unlink()
                self.assertEqual(self.capture(), baseline)

    def test_optional_font_presence_and_bytes_are_explicit(self):
        absent = self.capture()
        self.assertIn("full/test-font/optional/@presence", absent)
        self.assertNotIn("full/test-font/optional/bytes", absent)
        self.font.write_bytes(b"font")
        present = self.capture()
        self.assertNotEqual(present, absent)
        self.assertIn("full/test-font/optional/bytes", present)
        self.font.write_bytes(b"other")
        self.assertNotEqual(self.capture(), present)
        self.font.unlink()
        self.assertEqual(self.capture(), absent)

    def test_package_resolution_change_is_not_hidden_by_identical_source(self):
        before = self.capture()
        editor = self.base / "packages/re editor 名字"
        moved = self.base / "packages/moved editor"
        editor.rename(moved)
        self.packages[2]["rootUri"] = moved.as_uri() + "/"
        self.save_config()
        after = self.capture()
        self.assertNotEqual(before["full/package/re_editor/@resolution"], after["full/package/re_editor/@resolution"])
        self.assertEqual(before["full/package/re_editor/lib/source.dart"], after["full/package/re_editor/lib/source.dart"])

    def test_network_duplicate_or_escaping_package_resolution_rejected(self):
        original = copy.deepcopy(self.packages)
        for key, value in (("rootUri", "https://invalid.example/package/"), ("packageUri", "../../")):
            self.packages = copy.deepcopy(original)
            self.packages[2][key] = value
            self.save_config()
            with self.assertRaises(ValueError):
                self.capture()
        self.packages = copy.deepcopy(original)
        self.packages.append(copy.deepcopy(self.packages[0]))
        self.save_config()
        with self.assertRaises(ValueError):
            self.capture()


if __name__ == "__main__":
    unittest.main(verbosity=2)
