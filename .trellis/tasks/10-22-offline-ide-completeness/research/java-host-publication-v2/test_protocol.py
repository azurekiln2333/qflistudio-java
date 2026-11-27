"""Pure controls only: no child processes, SDK, WSL, JDK or device activity."""
import contextlib
import io
import json
import pathlib
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_integration as protocol


def job(pid=42):
    return {"rootCreated": True, "assignedBeforeResume": True, "rootTerminal": True,
            "rootIdentityVerified": True, "terminalConfirmed": True,
            "jobActiveProcesses": 0, "pid": pid, "creationFiletime100ns": "12345",
            "processHandle": "456", "exitCode": 0}


def fixtures():
    evidence = {"grant": "NEW-test", "nextOwner": "c-coordinator", "runnerPid": 44,
                "suite": "integration", "allObservedProcessesTerminal": True,
                "windowsJobsTerminal": True, "linuxCleanupConfirmed": True,
                "rootIdentitiesConfirmed": True, "jobActiveProcesses0": True,
                "handlesClosed": True, "outerTerminalClaimed": False,
                "finalReleasePublished": False, "processes": [job(43)], "passed": True}
    report = {"grant": "NEW-test", "nextOwner": "c-coordinator", "outerPid": 99,
              "outerCreationFiletime100ns": "987", "ownedJobs": [job(), job(44)],
              "ackDelivered": True, "handlesClosed": True, "workerReport": evidence,
              "outerTerminalClaimed": False, "finalReleasePublished": False,
              "automaticSuccessorGrant": False, "status": "PENDING_ACTUAL_OUTER_TOOL_TERMINAL",
              "passed": True}
    observation = {"toolTerminal": True, "exitCode": 0, "toolResultId": "actual-tool-result",
                   "outerPid": 99, "outerCreationFiletime100ns": "987",
                   "elapsedFromAckSeconds": 39.5}
    return report, observation


class ProtocolControls(unittest.TestCase):
    def test_actual_terminal_proofs_allow_handoff(self):
        result = protocol.release_eligibility(*fixtures())
        self.assertTrue(result["eligible"])
        self.assertTrue(result["passed"])
        self.assertTrue(result["within110Seconds"])

    def test_tool_observation_is_required(self):
        report, observation = fixtures()
        for field in ("toolTerminal", "exitCode", "toolResultId", "outerPid", "outerCreationFiletime100ns"):
            with self.subTest(field=field):
                changed = observation.copy()
                changed.pop(field)
                self.assertFalse(protocol.release_eligibility(report, changed)["eligible"])

    def test_observation_timeout_is_not_terminal(self):
        report, observation = fixtures()
        observation.update(toolTerminal=False, exitCode=None)
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_exact_outer_identity_must_match(self):
        report, observation = fixtures()
        for field in ("outerPid", "outerCreationFiletime100ns"):
            with self.subTest(field=field):
                changed = observation.copy()
                changed[field] = "wrong"
                self.assertFalse(protocol.release_eligibility(report, changed)["eligible"])

    def test_malformed_reports_and_observations_hold(self):
        report, observation = fixtures()
        for value in (None, [], "pending"):
            with self.subTest(value=value):
                self.assertFalse(protocol.release_eligibility(value, observation)["eligible"])
                self.assertFalse(protocol.release_eligibility(report, value)["eligible"])

    def test_actual_elapsed_observation_required(self):
        for value in (None, -1, True, "39.5", float("nan"), float("inf")):
            with self.subTest(value=value):
                report, observation = fixtures()
                observation["elapsedFromAckSeconds"] = value
                self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_observer_cannot_claim_own_terminal_release_or_successor(self):
        for field in ("outerTerminalClaimed", "finalReleasePublished", "automaticSuccessorGrant"):
            for value in (True, None):
                with self.subTest(field=field, value=value):
                    report, observation = fixtures()
                    report[field] = value
                    self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])
        report, observation = fixtures()
        report["status"] = "RELEASE"
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_worker_identity_and_successor_must_match(self):
        for field, value in (("runnerPid", 45), ("runnerPid", None),
                             ("nextOwner", "other-owner"), ("nextOwner", None)):
            with self.subTest(field=field, value=value):
                report, observation = fixtures()
                report["workerReport"][field] = value
                self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_missing_ack_or_worker_job_denied(self):
        report, observation = fixtures()
        for jobs in ([], [job()], None):
            report["ownedJobs"] = jobs
            self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_live_or_identity_unproven_job_denied(self):
        for field, value in (("rootCreated", False), ("assignedBeforeResume", False),
                             ("rootTerminal", False), ("rootIdentityVerified", False),
                             ("terminalConfirmed", False), ("jobActiveProcesses", 1),
                             ("pid", 0), ("pid", True), ("creationFiletime100ns", ""),
                             ("creationFiletime100ns", "0"), ("processHandle", ""),
                             ("processHandle", "0"), ("exitCode", None),
                             ("jobActiveProcesses", False)):
            with self.subTest(field=field):
                report, observation = fixtures()
                report["ownedJobs"][1][field] = value
                self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_malformed_job_entry_holds(self):
        report, observation = fixtures()
        report["ownedJobs"][1] = None
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_ack_publisher_failure_denied(self):
        report, observation = fixtures()
        report["ackDelivered"] = False
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_ack_exit_is_independently_checked(self):
        report, observation = fixtures()
        report["ownedJobs"][0]["exitCode"] = 1
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_handle_closure_failure_denied(self):
        report, observation = fixtures()
        report["handlesClosed"] = False
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_worker_missing_report_denied(self):
        report, observation = fixtures()
        report["workerReport"] = None
        self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_internal_worker_proofs_cannot_be_omitted(self):
        for field in ("allObservedProcessesTerminal", "windowsJobsTerminal", "linuxCleanupConfirmed",
                      "rootIdentitiesConfirmed", "jobActiveProcesses0", "handlesClosed",
                      "outerTerminalClaimed", "finalReleasePublished", "grant", "suite", "processes"):
            with self.subTest(field=field):
                report, observation = fixtures()
                report["workerReport"].pop(field)
                self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_worker_self_terminal_or_early_release_claim_denied(self):
        for field in ("outerTerminalClaimed", "finalReleasePublished"):
            report, observation = fixtures()
            report["workerReport"][field] = True
            self.assertFalse(protocol.release_eligibility(report, observation)["eligible"])

    def test_timeout_after_proven_cleanup_can_handoff_but_cannot_pass(self):
        report, observation = fixtures()
        report["passed"] = False
        report["ownedJobs"][1]["exitCode"] = 124
        report["workerReport"]["passed"] = False
        result = protocol.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_nonzero_observed_exit_never_passes(self):
        report, observation = fixtures()
        observation["exitCode"] = 1
        result = protocol.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_nonzero_retained_worker_exit_never_passes(self):
        report, observation = fixtures()
        report["ownedJobs"][1]["exitCode"] = 124
        result = protocol.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_nonzero_internal_validation_exit_never_passes(self):
        report, observation = fixtures()
        report["workerReport"]["processes"][0]["exitCode"] = 124
        result = protocol.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["passed"])

    def test_late_publication_never_claims_bounded_success(self):
        report, observation = fixtures()
        observation["elapsedFromAckSeconds"] = 110.001
        result = protocol.release_eligibility(report, observation)
        self.assertTrue(result["eligible"])
        self.assertFalse(result["within110Seconds"])
        self.assertFalse(result["passed"])

    def test_worker_has_no_channel_publisher(self):
        self.assertFalse(hasattr(protocol.worker.HostWindow, "publish"))
        source = pathlib.Path(protocol.worker.__file__).read_text(encoding="utf-8")
        self.assertNotIn('status="RELEASE"', source)
        self.assertNotIn('"channel", "send"', source)

    def test_verified_close_checks_each_handle(self):
        class FakeKernel:
            def __init__(self):
                self.closed = []

            def CloseHandle(self, handle):
                self.closed.append(handle)
                return True

        class FakeJob:
            def __init__(self, terminal):
                self.job, self.process = 1, 2
                self.k = FakeKernel()
                self.terminal = terminal
                self.fallback = False

            def snapshot(self):
                return {"terminalConfirmed": self.terminal}

            def close(self):
                self.fallback = True

            def check(self, value):
                if not value:
                    raise OSError("synthetic CloseHandle failure")

        success = FakeJob(True)
        protocol.worker.close_owned_job(success)
        self.assertEqual(success.k.closed, [1, 2])
        self.assertIsNone(success.job)
        self.assertIsNone(success.process)
        unproven = FakeJob(False)
        with self.assertRaises(protocol.worker.WindowFailure):
            protocol.worker.close_owned_job(unproven)
        self.assertTrue(unproven.fallback)
        failed = FakeJob(True)
        failed.k.CloseHandle = lambda _: False
        with self.assertRaises(OSError):
            protocol.worker.close_owned_job(failed)
        self.assertEqual(failed.job, 1)


class FabricatedExecutionControls(unittest.TestCase):
    """Exercise the ACK/launch ordering without creating any real process."""

    def run_fake(self, *, drift_during_ack=False, worker_timeout=False, ack_exit=0,
                 readiness_drift=False):
        current = {"prepared-source.py": "frozen-sha256"}
        events = []
        jobs = []
        waits = []

        class FakeJob:
            def __init__(self):
                self.pid = 42 if not jobs else 44
                self.record = job(self.pid)
                self.job, self.process = self.pid + 100, self.pid + 200
                self.k = SimpleNamespace(CloseHandle=lambda _: True)
                self.live = self.pid == 44 and worker_timeout
                jobs.append(self)

            def start(self, command, cwd, output):
                events.append(("start", self.pid))
                if self.pid == 42:
                    self.record["exitCode"] = ack_exit
                    return
                self.command = command
                evidence_folder = pathlib.Path(command[command.index("--evidence-dir") + 1])
                evidence_folder.mkdir()
                evidence = fixtures()[0]["workerReport"]
                evidence["passed"] = not worker_timeout
                protocol.write_json(evidence_folder / "report.json", evidence)

            def snapshot(self):
                return dict(self.record, rootTerminal=not self.live,
                            terminalConfirmed=not self.live,
                            jobActiveProcesses=1 if self.live else 0)

            def empty(self):
                return not self.live

            def terminate(self):
                events.append(("terminate", self.pid))
                self.live = False
                self.record["exitCode"] = 124

            def close(self):
                self.job = self.process = None

            @staticmethod
            def check(value):
                if not value:
                    raise OSError("fabricated handle failure")

        def fake_wait(owned, deadline):
            waits.append((owned.pid, deadline))
            return owned.snapshot()

        with tempfile.TemporaryDirectory(prefix="java-protocol-fake-") as temporary:
            folder = pathlib.Path(temporary)
            readiness = folder / "readiness.json"
            protocol.write_json(readiness, {"sourceHashes": current, "sourceCount": len(current),
                                           "sourceManifestSha256": protocol.canonical_digest(current)})
            args = SimpleNamespace(readiness=str(readiness),
                                   readiness_sha256="changed" if readiness_drift else protocol.digest(readiness),
                                   grant="NEW-test", next_owner="c-coordinator")
            frozen_values = [current, {**current, "changed.py": "different"} if drift_during_ack else current]
            with (mock.patch.object(protocol, "HERE", folder),
                  mock.patch.object(protocol, "frozen_inputs", side_effect=frozen_values),
                  mock.patch.object(protocol, "self_identity", return_value=(99, "987")),
                  mock.patch.object(protocol, "WindowsJob", FakeJob),
                  mock.patch.object(protocol, "channel_command", return_value=["fabricated-ack"]),
                  mock.patch.object(protocol, "wait_owned", side_effect=fake_wait),
                  mock.patch.object(protocol.time, "monotonic", return_value=1000),
                  contextlib.redirect_stdout(io.StringIO())):
                if readiness_drift:
                    with self.assertRaisesRegex(ValueError, "readiness document hash changed"):
                        protocol.run(args)
                    self.assertEqual(events, [])
                    return None, events, waits, jobs
                result = protocol.run(args)
            report = json.loads(next(folder.rglob("outer.json")).read_text(encoding="utf-8"))
            return (result, report), events, waits, jobs

    def test_pre_ack_readiness_drift_never_constructs_or_launches_job(self):
        self.run_fake(readiness_drift=True)

    def test_post_ack_source_drift_never_starts_worker(self):
        result, events, _, _ = self.run_fake(drift_during_ack=True)
        self.assertEqual(result[0], 1)
        self.assertEqual(events, [("start", 42)])
        self.assertTrue(any("during ACK" in error for error in result[1]["errors"]))
        self.assertFalse(protocol.release_eligibility(result[1], fixtures()[1])["eligible"])

    def test_ack_failure_never_starts_worker(self):
        result, events, _, _ = self.run_fake(ack_exit=1)
        self.assertEqual(result[0], 1)
        self.assertEqual(events, [("start", 42)])
        self.assertFalse(result[1]["ackDelivered"])
        self.assertFalse(protocol.release_eligibility(result[1], fixtures()[1])["eligible"])

    def test_ack_then_worker_has_85_99_102_budgets_and_never_self_releases(self):
        result, events, waits, jobs = self.run_fake()
        self.assertEqual(result[0], 0)
        self.assertEqual(events, [("start", 42), ("start", 44)])
        self.assertEqual(waits[:2], [(42, 1004), (44, 1099)])
        self.assertTrue(all(deadline <= 1102 for _, deadline in waits[2:]))
        self.assertIn("85", jobs[1].command)
        self.assertIn("--format", jobs[1].command)
        self.assertIn("--format-core-java-render", jobs[1].command)
        report = result[1]
        self.assertEqual(report["status"], "PENDING_ACTUAL_OUTER_TOOL_TERMINAL")
        self.assertFalse(report["outerTerminalClaimed"])
        self.assertFalse(report["finalReleasePublished"])
        self.assertFalse(report["automaticSuccessorGrant"])
        observation = fixtures()[1]
        self.assertTrue(protocol.release_eligibility(report, observation)["eligible"])

    def test_worker_deadline_requests_only_owned_cleanup(self):
        result, events, _, _ = self.run_fake(worker_timeout=True)
        self.assertEqual(result[0], 1)
        self.assertEqual(events, [("start", 42), ("start", 44), ("terminate", 44)])
        self.assertTrue(result[1]["workerDeadlineExceeded"])
        self.assertFalse(result[1]["passed"])
        self.assertTrue(all(protocol.terminal_job(value) for value in result[1]["ownedJobs"]))
        self.assertFalse(result[1]["finalReleasePublished"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
