"""Pure dictionaries, filesystem fixtures and fake Jobs; starts no child process."""
from __future__ import annotations

import copy
import contextlib
import io
import json
import os
import pathlib
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import protocol as p


def selection():
    return {"schemaVersion": 1, "httpTestsUseProductRunner": True, "formatPaths": [],
            "tests": {role: [p.HTTP_TEST if role == "http" else "test/" + role + "_test.dart"] for role in p.ROLES}}


def job(pid, role):
    return {"role": role, "rootCreated": True, "assignedBeforeResume": True, "rootTerminal": True,
            "rootIdentityVerified": True, "terminalConfirmed": True, "jobActiveProcesses": 0,
            "pid": pid, "creationFiletime100ns": "123456", "processHandle": "456", "exitCode": 0,
            "handlesClosed": True}


def fixtures():
    tests = p.validate_selection(selection(), require_files=False)
    values = {"fixture-only": "a" * 64}
    manifest = p.base.canonical_digest(values)
    worker = {"suite": p.SUITE, "budget": dict(p.BUDGET), "grant": "NEW-test-only", "nextOwner": "c-coordinator",
              "runnerPid": 44, "runnerCreationFiletime100ns": "123456",
              "sourceIdentityVerified": True, "sdkCommandAttempted": True,
              "readinessSha256": "a" * 64, "sourceManifestSha256": manifest,
              "selection": tests, "outerTerminalClaimed": False, "finalReleasePublished": False,
              "handlesClosed": True, "allOwnedJobsTerminal": True,
              "processes": [job(45, "analysis"), job(46, "tests")], "passed": True,
              "errors": [], "sourceDrift": [], "testEvidence": {"passed": True},
              "testEnvironment": dict(p.TEST_ENVIRONMENT), "sourceBeforeHashes": values,
              "validationBaselineHashes": dict(values), "validationBaselineManifestSha256": manifest}
    outer = {"suite": p.SUITE, "budget": dict(p.BUDGET), "grant": "NEW-test-only", "nextOwner": "c-coordinator",
             "outerPid": 99, "outerCreationFiletime100ns": "987", "elapsedSeconds": 100,
             "readinessSha256": "a" * 64, "sourceManifestSha256": manifest, "selection": tests,
             "outerTerminalClaimed": False, "finalReleasePublished": False, "automaticSuccessorGrant": False,
             "status": "PENDING_ACTUAL_OUTER_TOOL_TERMINAL", "ownedJobs": [job(43, "ack"), job(44, "worker")],
             "handlesClosed": True, "ackDelivered": True, "workerStarted": True, "workerReport": worker,
             "errors": [], "passed": True}
    anchor = time.monotonic() - 100
    outer.update(ackStartedMonotonic=anchor, preAckMemory=memory_point(anchor))
    outer["grantClaim"] = {key: outer[key] for key in ("grant", "nextOwner", "outerPid", "outerCreationFiletime100ns",
                                                       "readinessSha256", "sourceManifestSha256", "selection")}
    outer["grantClaim"].update(consumed=True, sdkAuthorizedByClaimAlone=False, path="fixture-only.json",
                               sha256="c" * 64, claimedMonotonic=anchor - 0.1)
    observation = {"toolTerminal": True, "exitCode": 0, "toolResultId": "actual-tool-result-required",
                   "outerPid": 99, "outerCreationFiletime100ns": "987", "elapsedFromAckSeconds": 101}
    return outer, observation


def events(tests, repo):
    result = []
    for index, name in enumerate(p.selected_files(tests)):
        result.extend([
            {"type": "suite", "suite": {"id": index, "path": str(repo / name)}},
            {"type": "testStart", "test": {"id": index, "suiteID": index, "name": "actual selected test"}},
            {"type": "testDone", "testID": index, "hidden": False, "skipped": False, "result": "success"},
        ])
    result.append({"type": "done", "success": True})
    return result


def text_events(values):
    return "\n".join(json.dumps(value) for value in values)


def memory_point(now=None):
    now = time.monotonic() if now is None else now
    return {"committedBytes": 100, "commitLimitBytes": 120, "commitHeadroomBytes": 20,
            "availablePhysicalBytes": 10, "totalPhysicalBytes": 100,
            "observedUtc": "2026-10-26T00:00:00+00:00", "sampleStartedMonotonic": now,
            "observedMonotonic": now, "pointObservationOnly": True, "capacityGuaranteed": False,
            "source": "GlobalMemoryStatusEx+GetPerformanceInfo"}


class SelectionControls(unittest.TestCase):
    def test_explicit_roles_and_product_runner_review_required(self):
        value = selection()
        self.assertEqual(len(p.selected_files(p.validate_selection(value, require_files=False))), 7)
        for role in p.ROLES:
            changed = copy.deepcopy(value)
            changed["tests"][role] = []
            with self.assertRaises(ValueError):
                p.validate_selection(changed, require_files=False)
        value["httpTestsUseProductRunner"] = False
        with self.assertRaises(ValueError):
            p.validate_selection(value, require_files=False)

    def test_additional_new_files_need_only_selection_change(self):
        value = selection()
        value["tests"]["additional"] = ["test/new_runner_resource_test.dart"]
        self.assertIn("test/new_runner_resource_test.dart", p.selected_files(p.validate_selection(value, require_files=False)))

    def test_paths_aliases_and_unknown_roles_rejected(self):
        for name in ("test/../foreign_test.dart", "test\\one_test.dart", "D:/one_test.dart", "test//one_test.dart", "test/not_test.txt"):
            value = selection()
            value["tests"]["http"] = [name]
            with self.assertRaises(ValueError):
                p.validate_selection(value, require_files=False)
        value = selection()
        value["tests"]["additional"] = ["test/CONFIG_test.dart"]
        with self.assertRaises(ValueError):
            p.validate_selection(value, require_files=False)
        value = selection()
        value["tests"]["unbounded"] = ["test/full_test.dart"]
        with self.assertRaises(ValueError):
            p.validate_selection(value, require_files=False)

    def test_named_sources_must_exist_before_freeze(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = pathlib.Path(directory)
            with self.assertRaises(FileNotFoundError):
                p.validate_selection(selection(), repo)
            for name in p.selected_files(selection()):
                path = repo / name
                path.parent.mkdir(exist_ok=True)
                path.write_text("// source fixture", encoding="utf-8")
            self.assertEqual(len(p.selected_files(p.validate_selection(selection(), repo))), 7)

    def test_fixed_finite_budget_and_pinned_dependency_guard(self):
        self.assertEqual(p.validate_budget(p.BUDGET), p.BUDGET)
        for value in (None, {}, dict(p.BUDGET, payload=146), dict(p.BUDGET, ack=True), dict(p.BUDGET, outer=float("nan"))):
            with self.assertRaises(ValueError):
                p.validate_budget(value)
        with patch.object(p, "digest", return_value="wrong"):
            with self.assertRaisesRegex(ValueError, "pinned read-only dependency changed"):
                p.check_pinned()

    def test_formatter_uses_only_exact_declared_owned_paths(self):
        for name in ("lib/main.dart", "lib/java_debugger.dart", "../qfli_studio_core/lib/app.dart",
                     "test/*_test.dart", "test/java_debugger_test.dart", "tools/unrelated.dart"):
            value = selection()
            value["formatPaths"] = [name]
            with self.assertRaises(ValueError):
                p.validate_selection(value, require_files=False)
        value = selection()
        value["formatPaths"] = ["lib/java_web_project.dart", "lib/java_runner.dart", p.HTTP_TEST]
        self.assertEqual(len(p.validate_selection(value, require_files=False)["formatPaths"]), 3)

    def test_formatter_transition_allows_only_frozen_paths_with_matching_aliases(self):
        name = "lib/java_web_project.dart"
        before = {"source/java/" + name: "old", "full/package/qfli_java/lib/java_web_project.dart": "old",
                  "source/java/tools/javaee8.lock.json": "lock"}
        after = dict(before, **{"source/java/" + name: "new", "full/package/qfli_java/lib/java_web_project.dart": "new"})
        proof = p.format_transition(before, after, [name])
        self.assertTrue(proof["passed"])
        self.assertEqual(proof["afterHashes"][name], "new")
        for bad in (dict(after, **{"source/java/tools/javaee8.lock.json": "changed"}),
                    dict(after, extra="new"), dict(after, **{"full/package/qfli_java/lib/java_web_project.dart": "wrong"})):
            self.assertFalse(p.format_transition(before, bad, [name])["passed"])
        self.assertFalse(p.format_transition(before, {}, [name])["passed"])

    def test_formatter_rejects_real_file_parent_and_hardlink_aliases_before_sdk(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = pathlib.Path(directory)
            for name in p.selected_files(selection()):
                path = repo / name
                path.parent.mkdir(exist_ok=True)
                path.write_text("// test", encoding="utf-8")
            (repo / "lib").mkdir()
            protected = repo / "lib/main.dart"
            protected.write_text("// protected", encoding="utf-8")
            alias = repo / "lib/javaee_alias.dart"
            alias.symlink_to(protected)
            chosen = selection()
            chosen["formatPaths"] = ["lib/javaee_alias.dart"]
            with self.assertRaisesRegex(ValueError, "alias"):
                p.validate_selection(chosen, repo)
            alias.unlink()
            os.link(protected, alias)
            with self.assertRaisesRegex(ValueError, "hard-link alias"):
                p.validate_selection(chosen, repo)
            alias.unlink()
            parent = repo / "lib/javaee_alias"
            parent.symlink_to(repo / "lib", target_is_directory=True)
            chosen["formatPaths"] = ["lib/javaee_alias/main.dart"]
            with self.assertRaisesRegex(ValueError, "alias"):
                p.validate_selection(chosen, repo)
            parent.unlink()
            alias.write_text("// actual owned file", encoding="utf-8")
            chosen["formatPaths"] = ["lib/javaee_alias.dart"]
            self.assertEqual(p.validate_selection(chosen, repo)["formatPaths"], chosen["formatPaths"])
            self.assertEqual(protected.read_text(encoding="utf-8"), "// protected")


class AdmissionControls(unittest.TestCase):
    def test_memory_requires_fresh_valid_point_without_capacity_threshold(self):
        now = time.monotonic()
        point = memory_point(now)
        self.assertEqual(p.validate_memory_point(point, now), point)
        zero_headroom = dict(point, committedBytes=120, commitHeadroomBytes=0, availablePhysicalBytes=0)
        self.assertEqual(p.validate_memory_point(zero_headroom, now), zero_headroom)
        for field, value in (("committedBytes", True), ("commitLimitBytes", 0), ("commitHeadroomBytes", 21),
                             ("availablePhysicalBytes", 101), ("observedUtc", "bad"),
                             ("observedUtc", "2026-10-26T00:00:00"), ("capacityGuaranteed", True),
                             ("sampleStartedMonotonic", now - 3), ("observedMonotonic", now + 1),
                             ("observedMonotonic", float("nan"))):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                p.validate_memory_point(dict(point, **{field: value}), now)

    def test_fresh_grant_is_atomically_consumed_and_bound_to_frozen_identity(self):
        outer, _ = fixtures()
        with tempfile.TemporaryDirectory() as directory:
            first = p.claim_grant(outer, directory)
            self.assertTrue(first["consumed"])
            for field in ("grant", "nextOwner", "outerPid", "outerCreationFiletime100ns",
                          "readinessSha256", "sourceManifestSha256", "selection"):
                self.assertEqual(first[field], outer[field])
            for changed in (outer, dict(outer, nextOwner="other"), dict(outer, readinessSha256="b" * 64)):
                with self.assertRaises(FileExistsError):
                    p.claim_grant(changed, directory)
            persisted = json.loads(pathlib.Path(first["path"]).read_text(encoding="utf-8"))
            self.assertEqual(persisted["readinessSha256"], outer["readinessSha256"])
            self.assertEqual(p.digest(first["path"]), first["sha256"])

    def test_concurrent_claims_admit_exactly_one_caller(self):
        from concurrent.futures import ThreadPoolExecutor
        outer, _ = fixtures()
        with tempfile.TemporaryDirectory() as directory:
            def attempt(_):
                try:
                    p.claim_grant(outer, directory)
                    return True
                except FileExistsError:
                    return False

            with ThreadPoolExecutor(max_workers=4) as executor:
                self.assertEqual(sum(executor.map(attempt, range(8))), 1)


class HandleControls(unittest.TestCase):
    def test_unproven_handles_stay_open_and_partial_close_retries_exact_handles(self):
        owner = FakeJob(44, running=True)
        owner.job, owner.process = 11, 22
        calls = []

        def close(handle):
            calls.append(handle)
            return len(calls) != 2

        def check(value):
            if not value:
                raise OSError("fabricated CloseHandle failure")

        owner.k, owner.check = SimpleNamespace(CloseHandle=close), check
        with self.assertRaises(RuntimeError):
            p.close_terminal_handles(owner)
        self.assertEqual(calls, [])
        owner.record.update(rootTerminal=True, terminalConfirmed=True, jobActiveProcesses=0)
        with self.assertRaises(OSError):
            p.close_terminal_handles(owner)
        self.assertIsNone(owner.job)
        self.assertEqual(owner.process, 22)
        p.close_terminal_handles(owner)
        self.assertEqual(calls, [11, 22, 22])
        self.assertIsNone(owner.process)


class ReporterControls(unittest.TestCase):
    def setUp(self):
        self.repo = pathlib.Path(tempfile.gettempdir()) / "javaee_reporter_fixture"
        self.selection = p.validate_selection(selection(), require_files=False)

    def parse(self, values):
        return p.parse_test_events(text_events(values), self.selection, self.repo)

    def test_complete_named_suites_and_http_pass(self):
        result = self.parse(events(self.selection, self.repo))
        self.assertTrue(result["passed"])
        self.assertEqual(result["testsCompleted"], 7)
        self.assertFalse(result["installedOhosAccepted"])
        self.assertFalse(result["java17RuntimeProven"])

    def test_skipped_or_failed_http_cannot_pass(self):
        for field, value in (("skipped", True), ("result", "failure")):
            values = events(self.selection, self.repo)
            index = next(index for index, event in enumerate(values) if event.get("type") == "suite" and event["suite"]["path"].endswith("http_test.dart"))
            values[index + 2][field] = value
            self.assertFalse(self.parse(values)["passed"])

    def test_load_only_missing_done_and_missing_suite_cannot_pass(self):
        values = events(self.selection, self.repo)
        self.assertFalse(self.parse(values[:-1])["passed"])
        values[2]["hidden"] = True
        self.assertFalse(self.parse(values)["passed"])
        self.assertFalse(self.parse(values[3:])["passed"])

    def test_wrong_duplicate_or_malformed_reporter_identity_denied(self):
        values = events(self.selection, self.repo)
        values[0]["suite"]["path"] = str(self.repo / "test/foreign_test.dart")
        self.assertFalse(self.parse(values)["passed"])
        values = events(self.selection, self.repo)
        values.insert(3, copy.deepcopy(values[2]))
        self.assertFalse(self.parse(values)["passed"])
        values.append({"type": "suite", "suite": None})
        self.assertFalse(self.parse(values)["passed"])

    def test_late_error_after_successful_completion_is_failure(self):
        values = events(self.selection, self.repo)
        values.insert(-1, {"type": "error", "testID": 0, "error": "late stream failure"})
        self.assertFalse(self.parse(values)["passed"])

    def test_hidden_loading_and_non_json_logs_do_not_replace_real_tests(self):
        values = events(self.selection, self.repo)
        values[1:1] = [{"type": "testStart", "test": {"id": 999, "suiteID": 0, "name": "loading"}},
                       {"type": "testDone", "testID": 999, "hidden": True, "skipped": False, "result": "success"}]
        result = p.parse_test_events("Compiling fixture\n" + text_events(values), self.selection, self.repo)
        self.assertTrue(result["passed"])
        self.assertEqual(result["testsCompleted"], 7)

    def test_every_started_visible_and_hidden_test_must_complete(self):
        for hidden_name in ("actual HTTP extra", "loading pseudo"):
            values = events(self.selection, self.repo)
            values.insert(-1, {"type": "testStart", "test": {"id": 777, "suiteID": 0, "name": hidden_name}})
            self.assertFalse(self.parse(values)["passed"])


class ReleaseControls(unittest.TestCase):
    def test_complete_exact_proof_is_eligible_without_successor_grant(self):
        result = p.release_eligibility(*fixtures())
        self.assertTrue(result["eligible"])
        self.assertTrue(result["passed"])

    def test_acknowledged_run_requires_fresh_memory_and_exact_consumed_claim(self):
        for field, value in (("preAckMemory", None), ("grantClaim", None),
                             ("preAckMemory", memory_point(time.monotonic() - 200))):
            outer, observation = fixtures()
            outer[field] = value
            self.assertFalse(p.release_eligibility(outer, observation)["eligible"])
        for field, value in (("consumed", False), ("nextOwner", "other"), ("outerPid", 100),
                             ("sourceManifestSha256", "b" * 64)):
            outer, observation = fixtures()
            outer["grantClaim"][field] = value
            self.assertFalse(p.release_eligibility(outer, observation)["eligible"])

    def test_pending_wrong_identity_or_invented_tool_result_denied(self):
        for key, value in (("toolTerminal", False), ("outerPid", 100), ("outerCreationFiletime100ns", "bad"),
                           ("toolResultId", ""), ("elapsedFromAckSeconds", 99), ("exitCode", True)):
            report, observation = fixtures()
            observation[key] = value
            self.assertFalse(p.release_eligibility(report, observation)["eligible"])

    def test_exact_retained_job_fields_and_handle_closure_required(self):
        for key, value in (("rootTerminal", False), ("rootIdentityVerified", False), ("jobActiveProcesses", 1),
                           ("creationFiletime100ns", "0"), ("processHandle", "0"), ("handlesClosed", False)):
            for where in ("outer", "worker"):
                report, observation = fixtures()
                jobs = report["ownedJobs"] if where == "outer" else report["workerReport"]["processes"]
                jobs[0][key] = value
                self.assertFalse(p.release_eligibility(report, observation)["eligible"])

    def test_scope_lineage_hash_and_self_terminal_changes_denied(self):
        for key, value in (("runnerPid", 999), ("suite", "full"), ("grant", "old-grant"),
                           ("readinessSha256", "c" * 64), ("selection", None), ("outerTerminalClaimed", True)):
            report, observation = fixtures()
            report["workerReport"][key] = value
            self.assertFalse(p.release_eligibility(report, observation)["eligible"])
        for key in ("outerTerminalClaimed", "finalReleasePublished", "automaticSuccessorGrant"):
            report, observation = fixtures()
            report[key] = True
            self.assertFalse(p.release_eligibility(report, observation)["eligible"])

    def test_failed_suite_with_proven_cleanup_can_release_but_cannot_pass(self):
        report, observation = fixtures()
        report["passed"] = report["workerReport"]["passed"] = False
        report["workerReport"]["sourceDrift"] = None
        report["workerReport"]["errors"] = ["tests timeout"]
        observation["exitCode"] = 1
        result = p.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_missing_worker_report_is_hold_even_after_forced_cleanup(self):
        report, observation = fixtures()
        report["workerReport"] = None
        self.assertFalse(p.release_eligibility(report, observation)["eligible"])

    def test_pre_sdk_worker_failure_and_ack_only_failure_release_safely(self):
        report, observation = fixtures()
        report["passed"] = report["workerReport"]["passed"] = False
        report["workerReport"]["processes"] = []
        report["workerReport"]["errors"] = ["source changed before SDK"]
        self.assertTrue(p.release_eligibility(report, observation)["eligible"])
        report.update(workerStarted=False, workerReport=None, ackDelivered=False, ownedJobs=[job(43, "ack")])
        report["ownedJobs"][0]["exitCode"] = 1
        result = p.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_malformed_evidence_denied_without_crash(self):
        for value in (None, [], "wrong"):
            self.assertFalse(p.release_eligibility(value, {})["eligible"])
        report, observation = fixtures()
        report["ownedJobs"][1] = None
        self.assertFalse(p.release_eligibility(report, observation)["eligible"])

    def test_overrun_nonzero_drift_and_skips_cannot_pass(self):
        report, observation = fixtures()
        observation["elapsedFromAckSeconds"] = 181
        self.assertFalse(p.release_eligibility(report, observation)["passed"])
        for key, value in (("sourceDrift", ["changed"]), ("testEvidence", {"passed": False}), ("errors", ["failed"])):
            report, observation = fixtures()
            report["workerReport"][key] = value
            self.assertFalse(p.release_eligibility(report, observation)["passed"])
        report, observation = fixtures()
        report["workerReport"]["testEnvironment"] = {}
        self.assertFalse(p.release_eligibility(report, observation)["passed"])

    def test_formatted_baseline_preserves_frozen_to_tested_source_lineage(self):
        report, observation = fixtures()
        name = "lib/java_web_project.dart"
        report["selection"]["formatPaths"] = [name]
        before = {"source/java/" + name: "a" * 64, "full/package/qfli_java/lib/java_web_project.dart": "a" * 64}
        after = {key: "b" * 64 for key in before}
        report["sourceManifestSha256"] = p.base.canonical_digest(before)
        report["grantClaim"]["sourceManifestSha256"] = report["sourceManifestSha256"]
        report["workerReport"].update(sourceManifestSha256=report["sourceManifestSha256"],
                                      sourceBeforeHashes=before, validationBaselineHashes=after,
                                      validationBaselineManifestSha256=p.base.canonical_digest(after),
                                      processes=[job(45, "format"), job(46, "analysis"), job(47, "tests")])
        self.assertTrue(p.release_eligibility(report, observation)["passed"])
        report["selection"]["formatPaths"] = []
        self.assertFalse(p.release_eligibility(report, observation)["passed"])


class FinalPublisherControls(unittest.TestCase):
    def relay_fixture(self):
        report, observation = fixtures()
        report.update(status="PENDING_ACTUAL_RELAY_TOOL_TERMINAL", deliveryRecorded=True, channelSeq=123,
                      validationPassed=True, finalReleasePublished=True, controlPlaneOnly=True,
                      ownedJobs=[job(48, "final-publisher")])
        return report, observation

    def test_final_delivery_waits_for_actual_relay_terminal(self):
        report, observation = self.relay_fixture()
        result = p.publication_eligibility(report, observation)
        self.assertTrue(result["delivered"])
        self.assertTrue(result["passed"])
        self.assertFalse(result["successorGranted"])
        observation["toolTerminal"] = False
        self.assertFalse(p.publication_eligibility(report, observation)["delivered"])

    def test_pending_failed_or_unclosed_publisher_is_not_delivered(self):
        for key, value in (("exitCode", 1), ("jobActiveProcesses", 1), ("handlesClosed", False)):
            report, observation = self.relay_fixture()
            report["ownedJobs"][0][key] = value
            self.assertFalse(p.publication_eligibility(report, observation)["delivered"])
        report, observation = self.relay_fixture()
        report["channelSeq"] = None
        self.assertFalse(p.publication_eligibility(report, observation)["delivered"])

    def test_late_safe_delivery_does_not_recover_budget_compliance(self):
        report, observation = self.relay_fixture()
        observation["elapsedFromAckSeconds"] = 181
        result = p.publication_eligibility(report, observation)
        self.assertTrue(result["delivered"])
        self.assertFalse(result["passed"])

    def test_exact_channel_result_rejects_duplicates_wrong_recipient_and_missing_result(self):
        expected = "FINAL test\n"
        event = {"kind": "message", "by": "java-offline-1022", "text": expected.rstrip("\n"), "to": "c-coordinator", "seq": 12}
        self.assertEqual(p.delivery_event(json.dumps(event), expected, "c-coordinator")["seq"], 12)
        for text in ("", json.dumps(event) + "\n" + json.dumps(event),
                     json.dumps(dict(event, to="other")), json.dumps(dict(event, seq=True))):
            with self.assertRaises(ValueError):
                p.delivery_event(text, expected, "c-coordinator")


class InventoryControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="javaee_gate_source_")
        self.addCleanup(self.temp.cleanup)
        self.base = pathlib.Path(self.temp.name)
        self.repo, self.core, self.vendor = self.base / "java", self.base / "core", self.base / "vendor"
        for root in (self.repo, self.core, self.vendor):
            (root / "lib").mkdir(parents=True)
            (root / "lib/code.dart").write_text("// source", encoding="utf-8")
            (root / "assets").mkdir()
            (root / "pubspec.yaml").write_text("name: fixture", encoding="utf-8")
        (self.repo / ".dart_tool").mkdir()
        config = {"packages": [{"name": name, "rootUri": root.as_uri() + "/", "packageUri": "lib/"}
                               for name, root in (("qfli_java", self.repo), ("qfli_studio_core", self.core), ("re_editor", self.vendor))]}
        (self.repo / ".dart_tool/package_config.json").write_text(json.dumps(config), encoding="utf-8")
        for directory in (self.repo / "test", self.repo / "tools", self.core / "tool"):
            directory.mkdir()
        for name in p.selected_files(selection()):
            (self.repo / name).write_text("// source test", encoding="utf-8")
        for name in ("spring_boot.lock.json", "javaee8.lock.json"):
            (self.repo / "tools" / name).write_text("{}", encoding="utf-8")
        for pack in ("spring_boot", "javaee8"):
            directory = self.repo / "assets" / pack
            directory.mkdir()
            (directory / "manifest.json").write_text("{}", encoding="utf-8")
            (directory / "runtime.jar").write_bytes(b"fixture jar")
        self.choice = self.base / "selection.json"
        self.choice.write_text(json.dumps(selection()), encoding="utf-8")

    def capture(self):
        with patch.multiple(p, REPO=self.repo, CORE=self.core, SDK=self.base / "sdk"):
            # Pass explicit repo because validate_selection's default was bound at definition time.
            with patch.object(p, "validate_selection", side_effect=lambda value: self.real_validate(value, self.repo)):
                return p.frozen_inputs(self.choice)

    real_validate = staticmethod(p.validate_selection)

    def test_complete_sources_actual_assets_manifests_and_vendor_are_bound(self):
        _, values = self.capture()
        for key in ("source/java/lib/code.dart", "source/java/tools/javaee8.lock.json", "source/core/lib/code.dart",
                    "full/package/re_editor/lib/code.dart", "full/package/qfli_java/assets/javaee8/runtime.jar",
                    "full/package/qfli_java/assets/spring_boot/manifest.json", "protocol/selection"):
            self.assertIn(key, values)

    def test_add_change_remove_sources_and_pack_bytes_invalidate_inventory(self):
        for path in (self.repo / "tools/javaee8.lock.json", self.repo / "assets/javaee8/runtime.jar",
                     self.vendor / "lib/code.dart", self.core / "lib/code.dart"):
            _, before = self.capture()
            raw = path.read_bytes()
            path.write_bytes(raw + b"change")
            self.assertNotEqual(self.capture()[1], before)
            path.write_bytes(raw)
            extra = path.with_name("new-" + path.name)
            extra.write_bytes(b"new")
            self.assertNotEqual(self.capture()[1], before)
            extra.unlink()
            self.assertEqual(self.capture()[1], before)

    def test_frozen_selection_inventory_digest_and_count_must_all_match(self):
        selected, values = self.capture()
        ready = {"suite": p.SUITE, "budget": dict(p.BUDGET), "selection": selected, "sourceHashes": values,
                 "sourceCount": len(values), "sourceManifestSha256": p.base.canonical_digest(values)}
        p.verify_readiness(ready, selected, values)
        for key, value in (("suite", "full"), ("selection", {}), ("sourceCount", len(values) - 1),
                           ("sourceManifestSha256", "wrong"), ("sourceHashes", {})):
            with self.assertRaises(ValueError):
                p.verify_readiness(dict(ready, **{key: value}), selected, values)

    def test_required_environment_manifests_cannot_disappear(self):
        (self.repo / "tools/javaee8.lock.json").unlink()
        with self.assertRaisesRegex(ValueError, "Required environment input missing"):
            self.capture()


class FakeJob:
    """No OS handle or process. Used only to exercise the real control flow."""
    def __init__(self, pid, on_start=None, *, exit_code=0, running=False):
        self.record = job(pid, "fake")
        self.record.pop("role")  # The real helper's snapshot contains no caller-owned role.
        self.record["exitCode"] = exit_code
        if running:
            self.record.update(rootTerminal=False, terminalConfirmed=False, jobActiveProcesses=1)
        self.on_start, self.closed, self.command, self.environment = on_start, False, None, None

    def start(self, command, cwd, stdout, stderr=None, env=None):
        self.command, self.environment = command, env
        if self.on_start:
            self.on_start(command, stdout)

    def snapshot(self):
        return dict(self.record)

    def empty(self):
        return self.record["terminalConfirmed"]

    def terminate(self):
        self.record.update(terminationRequested=True, rootTerminal=True, terminalConfirmed=True,
                           jobActiveProcesses=0, exitCode=124)


class UnstartedFakeJob(FakeJob):
    """An allocated empty Job. Any attempted start fails the admission test."""
    def __init__(self):
        super().__init__(0)
        self.record = {"rootCreated": False, "assignedBeforeResume": False, "rootTerminal": True,
                       "rootIdentityVerified": True, "terminalConfirmed": True, "jobActiveProcesses": 0}
        self.start = unittest.mock.Mock(side_effect=AssertionError("expired setup must not start a process"))


class FakeFlowControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="javaee_fake_flow_")
        self.addCleanup(self.temp.cleanup)
        self.folder = pathlib.Path(self.temp.name)
        self.selected = p.validate_selection(selection(), require_files=False)
        self.values = {"fixture-only": "a" * 64}
        self.ready = {"suite": p.SUITE, "budget": dict(p.BUDGET), "selection": self.selected,
                      "selectionPath": str(self.folder / "selection.json"), "sourceHashes": self.values,
                      "sourceCount": 1, "sourceManifestSha256": p.base.canonical_digest(self.values)}
        self.ready_path = self.folder / "readiness.json"
        self.ready_path.write_text(json.dumps(self.ready), encoding="utf-8")
        self.addCleanup(patch.stopall)
        patch.object(p, "frozen_inputs", return_value=(self.selected, self.values)).start()
        patch.object(p.base, "wait_owned", side_effect=lambda value, deadline: value.snapshot()).start()
        patch.object(p, "close_terminal_handles", side_effect=lambda value: setattr(value, "closed", True)).start()
        patch.object(p.base, "self_identity", return_value=(44, "123456")).start()
        patch.object(p, "observe_memory", side_effect=memory_point).start()
        real_claim = p.claim_grant
        patch.object(p, "claim_grant", side_effect=lambda report: real_claim(report, self.folder / "claims")).start()

    def worker(self, jobs):
        import worker
        patch.object(p.base, "WindowsJob", side_effect=jobs).start()
        args = SimpleNamespace(output=str(self.folder / "worker"), grant="NEW-fake", next_owner="c-coordinator",
                               readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path),
                               ack_start=time.monotonic())
        with contextlib.redirect_stdout(io.StringIO()):
            code = worker.run(args)
        report = json.loads((self.folder / "worker/report.json").read_text(encoding="utf-8"))
        return code, report

    def assert_empty_job_closed_without_start(self, owner, state):
        owner.start.assert_not_called()
        self.assertTrue(owner.closed)
        self.assertTrue(p.closed_terminal(state))
        self.assertFalse(state["rootCreated"])
        self.assertNotIn("pid", state)
        self.assertNotIn("creationFiletime100ns", state)
        self.assertNotIn("terminationRequested", state)

    def test_worker_job_and_each_log_setup_cannot_start_after_payload_deadline(self):
        real_open, root = pathlib.Path.open, self.folder
        for stage in ("job", "analysis.log", "analysis-stderr.log"):
            with self.subTest(stage=stage):
                self.folder = root / stage
                self.folder.mkdir()
                clock = [1000.0]
                owner = UnstartedFakeJob()

                def create():
                    if stage == "job":
                        clock[0] = 1145.0
                    return owner

                def open_file(path, *args, **kwargs):
                    result = real_open(path, *args, **kwargs)
                    if path.name == stage and args and args[0] == "xb":
                        clock[0] = 1145.0
                    return result

                with patch.object(time, "monotonic", side_effect=lambda: clock[0]), \
                        patch.object(pathlib.Path, "open", open_file):
                    import worker
                    patch.object(p.base, "WindowsJob", side_effect=create).start()
                    args = SimpleNamespace(output=str(self.folder / "worker"), grant="NEW-fake", next_owner="c-coordinator",
                                           readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path),
                                           ack_start=1000.0)
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(worker.run(args), 1)
                    report = json.loads((self.folder / "worker/report.json").read_text(encoding="utf-8"))
                self.assert_empty_job_closed_without_start(owner, report["processes"][0])
                self.assertFalse(report["sdkCommandAttempted"])
                self.assertTrue(report["allOwnedJobsTerminal"])
                self.assertTrue(any("expired after setup" in value for value in report["errors"]))

    def test_worker_command_setup_expiry_allocates_no_payload_job(self):
        clock = [1000.0]
        actual_files = p.selected_files(self.selected)

        def resolve_files(value):
            clock[0] = 1145.0
            return actual_files

        with patch.object(time, "monotonic", side_effect=lambda: clock[0]), \
                patch.object(p, "selected_files", side_effect=resolve_files):
            create = patch.object(p.base, "WindowsJob").start()
            import worker
            args = SimpleNamespace(output=str(self.folder / "worker"), grant="NEW-fake", next_owner="c-coordinator",
                                   readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path), ack_start=1000.0)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(worker.run(args), 1)
            create.assert_not_called()
        report = json.loads((self.folder / "worker/report.json").read_text(encoding="utf-8"))
        self.assertFalse(report["sdkCommandAttempted"])
        self.assertEqual(report["processes"], [])

    def test_ack_command_job_and_log_setup_cannot_use_stale_memory_point(self):
        import gate
        real_open, root = pathlib.Path.open, self.folder
        for stage in ("command", "job", "ack.log"):
            with self.subTest(stage=stage):
                self.folder = root / stage
                self.folder.mkdir()
                output = self.folder / "outer"
                output.mkdir()
                clock = [1000.0]
                owner = UnstartedFakeJob()

                def command(message, successor):
                    if stage == "command":
                        clock[0] = 1003.0
                    return ["fake-send"]

                def create():
                    if stage == "job":
                        clock[0] = 1003.0
                    return owner

                def open_file(path, *args, **kwargs):
                    result = real_open(path, *args, **kwargs)
                    if path.name == stage and args and args[0] == "xb":
                        clock[0] = 1003.0
                    return result

                with patch.object(time, "monotonic", side_effect=lambda: clock[0]), \
                        patch.object(pathlib.Path, "open", open_file), \
                        patch.object(gate, "folder_for_run", return_value=output), \
                        patch.object(p.base, "WindowsJob", side_effect=create), \
                        patch.object(p.base, "channel_command", side_effect=command):
                    args = SimpleNamespace(grant="NEW-fake", next_owner="c-coordinator", granted_total_seconds=180,
                                           readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path))
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(gate.run(args), 1)
                report = json.loads((output / "outer.json").read_text(encoding="utf-8"))
                self.assert_empty_job_closed_without_start(owner, report["ownedJobs"][0])
                self.assertFalse(report["ackDelivered"])
                self.assertFalse(report["workerStarted"])

    def test_validation_job_and_log_setup_cannot_start_worker_after_admission_cutoff(self):
        import gate
        real_open, root = pathlib.Path.open, self.folder
        for stage in ("job", "worker.log"):
            with self.subTest(stage=stage):
                self.folder = root / stage
                self.folder.mkdir()
                output = self.folder / "outer"
                output.mkdir()
                clock = [1000.0]
                owner = UnstartedFakeJob()

                def ack(command, log):
                    log.write(json.dumps({"kind": "message", "by": "java-offline-1022", "seq": 900,
                                          "to": command[1], "text": pathlib.Path(command[0]).read_text(encoding="utf-8").rstrip("\n")}).encode())

                def create():
                    if not created:
                        created.append(True)
                        return FakeJob(43, ack)
                    if stage == "job":
                        clock[0] = 1157.0
                    return owner

                def open_file(path, *args, **kwargs):
                    result = real_open(path, *args, **kwargs)
                    if path.name == stage and args and args[0] == "xb":
                        clock[0] = 1157.0
                    return result

                created = []
                with patch.object(time, "monotonic", side_effect=lambda: clock[0]), \
                        patch.object(pathlib.Path, "open", open_file), \
                        patch.object(gate, "folder_for_run", return_value=output), \
                        patch.object(p.base, "WindowsJob", side_effect=create), \
                        patch.object(p.base, "channel_command", side_effect=lambda message, successor: [str(message), successor]):
                    args = SimpleNamespace(grant="NEW-fake", next_owner="c-coordinator", granted_total_seconds=180,
                                           readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path))
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(gate.run(args), 1)
                report = json.loads((output / "outer.json").read_text(encoding="utf-8"))
                self.assert_empty_job_closed_without_start(owner, report["ownedJobs"][1])
                self.assertTrue(report["ackDelivered"])
                self.assertFalse(report["workerStarted"])
                self.assertIsNone(report["workerReport"])

    def test_relay_command_job_and_log_setup_cannot_start_after_total_deadline(self):
        import gate
        real_open = pathlib.Path.open
        for stage in ("command", "job", "log"):
            with self.subTest(stage=stage):
                clock = [1000.0]
                owner = UnstartedFakeJob()
                outer, observation = fixtures()
                outer["ackStartedMonotonic"] = 900.0
                outer["preAckMemory"] = memory_point(900.0)
                outer["grantClaim"]["claimedMonotonic"] = 899.9
                path, observed = self.folder / (stage + "-outer.json"), self.folder / (stage + "-observation.json")
                path.write_text(json.dumps(outer), encoding="utf-8")
                observed.write_text(json.dumps(observation), encoding="utf-8")
                result_path = self.folder / (stage + "-relay.json")

                def command(message, successor):
                    if stage == "command":
                        clock[0] = 1080.0
                    return ["fake-send"]

                def create():
                    if stage == "job":
                        clock[0] = 1080.0
                    return owner

                def open_file(path, *args, **kwargs):
                    result = real_open(path, *args, **kwargs)
                    if stage == "log" and path.name.endswith("-sender.log") and args and args[0] == "xb":
                        clock[0] = 1080.0
                    return result

                with patch.object(time, "monotonic", side_effect=lambda: clock[0]), \
                        patch.object(pathlib.Path, "open", open_file), \
                        patch.object(p, "verify_relay_protocol"), \
                        patch.object(p.base, "WindowsJob", side_effect=create), \
                        patch.object(p.base, "channel_command", side_effect=command):
                    args = SimpleNamespace(report=str(path), report_sha256=p.digest(path), observation=str(observed),
                                           output=str(result_path))
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(gate.relay(args), 1)
                report = json.loads(result_path.read_text(encoding="utf-8"))
                self.assert_empty_job_closed_without_start(owner, report["ownedJobs"][0])
                self.assertFalse(report["deliveryRecorded"])
                self.assertFalse(report["finalReleasePublished"])
                self.assertTrue(any("expired after sender setup" in value for value in report["errors"]))

    def test_real_worker_flow_sets_http_opt_in_and_joins_two_fake_jobs(self):
        analysis = FakeJob(45)
        tests = FakeJob(46, lambda command, output: output.write(text_events(events(self.selected, p.REPO)).encode()))
        code, report = self.worker([analysis, tests])
        self.assertEqual(code, 0)
        self.assertTrue(report["passed"])
        self.assertEqual(tests.environment["QFLI_JAVAEE_HTTP_TESTS"], "1")
        self.assertNotIn("environmentOverrides", report["commands"][0])
        self.assertTrue(all(item.closed for item in (analysis, tests)))
        self.assertEqual(p.selected_files(self.selected), tests.command[-7:])

    def test_scoped_formatter_rebinds_exact_postformat_baseline_before_analysis(self):
        name = "lib/java_web_project.dart"
        source = self.folder / name
        source.parent.mkdir()
        source.write_text("// unformatted fixture", encoding="utf-8")
        self.selected["formatPaths"] = [name]
        before = {"source/java/" + name: "a" * 64, "full/package/qfli_java/lib/java_web_project.dart": "a" * 64}
        after = {key: "b" * 64 for key in before}
        self.ready.update(selection=self.selected, sourceHashes=before, sourceCount=2,
                          sourceManifestSha256=p.base.canonical_digest(before))
        self.ready_path.write_text(json.dumps(self.ready), encoding="utf-8")
        patch.object(p, "REPO", self.folder).start()
        patch.object(p, "frozen_inputs", side_effect=[(self.selected, before), (self.selected, after), (self.selected, after)]).start()
        formatter = FakeJob(44)
        tests = FakeJob(46, lambda command, output: output.write(text_events(events(self.selected, self.folder)).encode()))
        code, report = self.worker([formatter, FakeJob(45), tests])
        self.assertEqual(code, 0)
        self.assertEqual(formatter.command, [p.base.worker.DART, "format", str(source.resolve())])
        self.assertTrue(report["formatProof"]["passed"])
        self.assertEqual(report["validationBaselineHashes"], after)
        self.assertEqual(report["sourceDrift"], [])

    def test_undeclared_postformat_change_prevents_analysis_or_tests(self):
        name = "lib/java_web_project.dart"
        source = self.folder / name
        source.parent.mkdir()
        source.write_text("// fixture", encoding="utf-8")
        self.selected["formatPaths"] = [name]
        before = {"source/java/" + name: "a" * 64, "full/package/qfli_java/lib/java_web_project.dart": "a" * 64,
                  "source/java/tools/javaee8.lock.json": "c" * 64}
        after = dict(before, **{"source/java/tools/javaee8.lock.json": "d" * 64})
        self.ready.update(selection=self.selected, sourceHashes=before, sourceCount=3,
                          sourceManifestSha256=p.base.canonical_digest(before))
        self.ready_path.write_text(json.dumps(self.ready), encoding="utf-8")
        patch.object(p, "REPO", self.folder).start()
        patch.object(p, "frozen_inputs", side_effect=[(self.selected, before), (self.selected, after)]).start()
        code, report = self.worker([FakeJob(44)])
        self.assertEqual(code, 1)
        self.assertEqual([item["role"] for item in report["commands"]], ["format"])
        self.assertFalse(report["formatProof"]["passed"])

    def test_analysis_failure_starts_no_test_and_skips_final_hash(self):
        code, report = self.worker([FakeJob(45, exit_code=1)])
        self.assertEqual(code, 1)
        self.assertEqual(len(report["commands"]), 1)
        self.assertIsNone(report["sourceDrift"])
        self.assertTrue(report["allOwnedJobsTerminal"])
        self.assertIn("finalInventorySkippedReason", report)

    def test_payload_timeout_requests_owned_cleanup_without_running_test(self):
        process = FakeJob(45, running=True)
        code, report = self.worker([process])
        self.assertEqual(code, 1)
        self.assertEqual(len(report["commands"]), 1)
        self.assertTrue(report["processes"][0]["terminationRequested"])
        self.assertTrue(report["allOwnedJobsTerminal"])
        self.assertIsNone(report["sourceDrift"])

    def test_failed_payload_termination_retains_handles_until_retry_proves_terminal(self):
        process = FakeJob(45, running=True)
        attempts = []

        def failed_terminate():
            attempts.append(True)
            raise OSError("fabricated TerminateJobObject failure")

        process.terminate = failed_terminate

        def settle(_):
            self.assertFalse(process.closed)
            saved = json.loads((self.folder / "worker/report.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["status"], "HOLD")
            self.assertFalse(saved["handlesClosed"])
            if len(attempts) >= 2:
                process.record.update(rootTerminal=True, terminalConfirmed=True, jobActiveProcesses=0, exitCode=124)

        with patch.object(p.time, "sleep", side_effect=settle):
            code, report = self.worker([process])
        self.assertEqual(code, 1)
        self.assertTrue(process.closed)
        self.assertTrue(report["allOwnedJobsTerminal"])
        self.assertGreaterEqual(len(attempts), 2)
        self.assertTrue(any("HOLD" in error for error in report["errors"]))

    def test_pre_sdk_source_drift_starts_no_payload(self):
        import worker
        create = patch.object(p.base, "WindowsJob").start()
        self.ready["sourceCount"] = 2
        self.ready_path.write_text(json.dumps(self.ready), encoding="utf-8")
        args = SimpleNamespace(output=str(self.folder / "worker"), grant="NEW-fake", next_owner="c-coordinator",
                               readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path),
                               ack_start=time.monotonic())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(worker.run(args), 1)
        create.assert_not_called()

    def test_pre_sdk_readiness_retirement_preserves_unknown_hashes_and_can_cleanup(self):
        import worker
        create = patch.object(p.base, "WindowsJob").start()
        args = SimpleNamespace(output=str(self.folder / "worker"), grant="NEW-fake", next_owner="c-coordinator",
                               readiness=str(self.ready_path), readiness_sha256="b" * 64,
                               ack_start=time.monotonic())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(worker.run(args), 1)
        create.assert_not_called()
        evidence = json.loads((self.folder / "worker/report.json").read_text(encoding="utf-8"))
        self.assertIsNone(evidence["sourceManifestSha256"])
        self.assertIsNone(evidence["selection"])
        outer, _ = fixtures()
        outer.update(grant="NEW-fake", readinessSha256="b" * 64)
        self.assertTrue(p.worker_cleanup_proven(evidence, outer, job(44, "worker")))
        for field, value in (("sdkCommandAttempted", True), ("processes", [job(45, "analysis")]),
                             ("runnerCreationFiletime100ns", "999"), ("passed", True)):
            self.assertFalse(p.worker_cleanup_proven(dict(evidence, **{field: value}), outer, job(44, "worker")))

    def test_payload_start_failure_without_root_closes_only_proven_empty_job(self):
        process = FakeJob(45)
        process.record = {"rootCreated": False, "assignedBeforeResume": False, "rootTerminal": True,
                          "rootIdentityVerified": True, "terminalConfirmed": True, "jobActiveProcesses": 0}

        def cannot_start(*args, **kwargs):
            raise OSError("fabricated CreateProcess failure")

        process.start = cannot_start
        code, report = self.worker([process])
        self.assertEqual(code, 1)
        self.assertTrue(process.closed)
        self.assertTrue(report["allOwnedJobsTerminal"])
        self.assertFalse(report["processes"][0]["rootCreated"])
        self.assertNotIn("pid", report["processes"][0])

    def test_never_resumed_custodian_needs_actual_terminal_but_no_inner_report(self):
        process = FakeJob(44, running=True)
        process.record.update(createdSuspended=True, assignedBeforeResume=False, resumed=False)
        proof = unittest.mock.Mock(return_value=False)
        records, errors = p.close_jobs([("worker", process)], time.monotonic() + 1, custodians={"worker": proof})
        self.assertTrue(process.closed)
        self.assertTrue(records[0]["terminationRequested"])
        self.assertFalse(records[0]["assignedBeforeResume"])
        self.assertTrue(p.closed_terminal(records[0]))
        proof.assert_not_called()
        self.assertEqual(errors, [])

    def test_assigned_worker_without_resumed_flag_still_requires_inner_proof(self):
        process = FakeJob(44)
        process.record.update(createdSuspended=True, assignedBeforeResume=True)
        process.record.pop("resumed", None)
        self.assertFalse(p.never_resumed(process.record))
        pending = []

        def hold(records, errors):
            self.assertFalse(process.closed)
            self.assertNotIn("terminationRequested", process.record)
            pending.append(True)

        with patch.object(p.time, "sleep"):
            records, errors = p.close_jobs([("worker", process)], time.monotonic() + 1,
                                           custodians={"worker": lambda state: len(pending) >= 2}, on_hold=hold)
        self.assertEqual(len(pending), 2)
        self.assertTrue(process.closed)
        self.assertTrue(p.closed_terminal(records[0]))
        self.assertTrue(errors)

    def test_outer_ack_failure_starts_no_worker_and_never_self_releases(self):
        import gate
        output = self.folder / "outer"
        output.mkdir()
        patch.object(gate, "folder_for_run", return_value=output).start()
        patch.object(p.base, "self_identity", return_value=(99, "987")).start()
        patch.object(p.base, "channel_command", return_value=["fake-send"]).start()
        create = patch.object(p.base, "WindowsJob", side_effect=[FakeJob(43, exit_code=1)]).start()
        args = SimpleNamespace(grant="NEW-fake", next_owner="c-coordinator", granted_total_seconds=180,
                               readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.run(args), 1)
        self.assertEqual(create.call_count, 1)
        report = json.loads((output / "outer.json").read_text(encoding="utf-8"))
        self.assertFalse(report["workerStarted"])
        self.assertFalse(report["outerTerminalClaimed"])
        self.assertFalse(report["finalReleasePublished"])

    def test_invalid_memory_refuses_before_ack_job_or_grant_claim(self):
        import gate
        output = self.folder / "outer"
        output.mkdir()
        patch.object(gate, "folder_for_run", return_value=output).start()
        patch.object(p, "observe_memory", return_value=memory_point(time.monotonic() - 3)).start()
        create = patch.object(p.base, "WindowsJob").start()
        args = SimpleNamespace(grant="NEW-fake", next_owner="c-coordinator", granted_total_seconds=180,
                               readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.run(args), 1)
        create.assert_not_called()
        p.claim_grant.assert_not_called()
        report = json.loads((output / "outer.json").read_text(encoding="utf-8"))
        self.assertFalse(report["ackDelivered"])

    def test_outer_never_terminates_or_closes_custodian_before_inner_cleanup_proof(self):
        import gate
        output = self.folder / "outer"
        output.mkdir()
        patch.object(gate, "folder_for_run", return_value=output).start()
        patch.object(p.base, "self_identity", return_value=(99, "987")).start()
        patch.object(p.base, "channel_command", side_effect=lambda message, successor: [str(message), successor]).start()

        def ack(command, log):
            log.write(json.dumps({"kind": "message", "by": "java-offline-1022", "seq": 900,
                                  "to": command[1], "text": pathlib.Path(command[0]).read_text(encoding="utf-8").rstrip("\n")}).encode())

        custodian = FakeJob(44, running=True)
        patch.object(p.base, "WindowsJob", side_effect=[FakeJob(43, ack), custodian]).start()
        attempts = []

        def settle(_):
            attempts.append(True)
            self.assertFalse(custodian.closed)
            self.assertNotIn("terminationRequested", custodian.record)
            held = json.loads((output / "outer.json").read_text(encoding="utf-8"))
            self.assertEqual(held["status"], "HOLD")
            self.assertFalse(held["handlesClosed"])
            if len(attempts) == 1:
                custodian.record.update(rootTerminal=True, terminalConfirmed=True, jobActiveProcesses=0)
            if len(attempts) == 3:
                outer, _ = fixtures()
                evidence = outer["workerReport"]
                evidence.update(grant="NEW-fake", readinessSha256=p.digest(self.ready_path), selection=self.selected,
                                sourceManifestSha256=p.base.canonical_digest(self.values))
                (output / "worker").mkdir()
                (output / "worker/report.json").write_text(json.dumps(evidence), encoding="utf-8")

        args = SimpleNamespace(grant="NEW-fake", next_owner="c-coordinator", granted_total_seconds=180,
                               readiness=str(self.ready_path), readiness_sha256=p.digest(self.ready_path))
        with patch.object(p.time, "sleep", side_effect=settle), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.run(args), 1)
        self.assertGreaterEqual(len(attempts), 3)
        self.assertTrue(custodian.closed)
        self.assertNotIn("terminationRequested", custodian.record)
        report = json.loads((output / "outer.json").read_text(encoding="utf-8"))
        self.assertFalse(report["passed"])
        self.assertTrue(report["handlesClosed"])

    def test_real_relay_flow_records_fake_publisher_but_waits_for_outer_tool_observation(self):
        import gate
        outer, observation = fixtures()
        outer["ackStartedMonotonic"] = time.monotonic() - 100
        outer["preAckMemory"] = memory_point(outer["ackStartedMonotonic"])
        outer["grantClaim"]["claimedMonotonic"] = outer["ackStartedMonotonic"] - 0.1
        path, observed = self.folder / "outer.json", self.folder / "observation.json"
        path.write_text(json.dumps(outer), encoding="utf-8")
        observed.write_text(json.dumps(observation), encoding="utf-8")
        patch.object(p, "verify_relay_protocol").start()
        patch.object(p.base, "self_identity", return_value=(88, "654")).start()
        patch.object(p.base, "channel_command", side_effect=lambda message, successor: ["fake-send", str(message), successor]).start()

        def publish(command, output):
            text = pathlib.Path(command[1]).read_text(encoding="utf-8").rstrip("\n")
            output.write(json.dumps({"kind": "message", "by": "java-offline-1022", "text": text,
                                     "to": command[2], "seq": 123}).encode())

        sender = FakeJob(48, publish)
        patch.object(p.base, "WindowsJob", return_value=sender).start()
        result = self.folder / "relay.json"
        args = SimpleNamespace(report=str(path), report_sha256=p.digest(path), observation=str(observed), output=str(result))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.relay(args), 0)
        report = json.loads(result.read_text(encoding="utf-8"))
        self.assertTrue(report["deliveryRecorded"])
        self.assertTrue(report["finalReleasePublished"])
        self.assertFalse(report["outerTerminalClaimed"])
        self.assertTrue(sender.closed)
        self.assertFalse(p.publication_eligibility(report, observation)["delivered"])
        actual = dict(observation, outerPid=88, outerCreationFiletime100ns="654", elapsedFromAckSeconds=102)
        self.assertTrue(p.publication_eligibility(report, actual)["delivered"])

    def test_expired_total_window_starts_no_new_relay_sender(self):
        import gate
        outer, observation = fixtures()
        outer["ackStartedMonotonic"] = time.monotonic() - 181
        outer["preAckMemory"] = memory_point(outer["ackStartedMonotonic"])
        outer["grantClaim"]["claimedMonotonic"] = outer["ackStartedMonotonic"] - 0.1
        path, observed = self.folder / "outer.json", self.folder / "observation.json"
        path.write_text(json.dumps(outer), encoding="utf-8")
        observed.write_text(json.dumps(observation), encoding="utf-8")
        patch.object(p, "verify_relay_protocol").start()
        create = patch.object(p.base, "WindowsJob").start()
        args = SimpleNamespace(report=str(path), report_sha256=p.digest(path), observation=str(observed),
                               output=str(self.folder / "relay.json"))
        with self.assertRaisesRegex(ValueError, "Total window expired"):
            gate.relay(args)
        create.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
