"""Prepared integration observer. Requires a NEW named grant; never final-releases.

freeze is source-only. run sends ACK and immediately starts one frozen worker.
The main coordinator must observe this command's actual tool terminal, inspect
outer.json, then publish the final handoff. No successor starts automatically.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import json
import math
import os
import pathlib
import shutil
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
RESEARCH = HERE.parent
sys.path.insert(0, str(RESEARCH))
import run_java_host_window as worker
from java_windows_job import WindowsJob


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def frozen_inputs():
    result = worker.identities("integration")
    for name in ("run_integration.py", "test_protocol.py", "README.md"):
        path = HERE / name
        result[str(path.relative_to(worker.REPO.parent))] = digest(path)
    return result


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def terminal_job(value):
    return (isinstance(value, dict) and value.get("rootCreated") is True
            and value.get("assignedBeforeResume") is True
            and value.get("rootTerminal") is True
            and value.get("rootIdentityVerified") is True
            and value.get("terminalConfirmed") is True
            and type(value.get("jobActiveProcesses")) is int
            and value["jobActiveProcesses"] == 0
            and type(value.get("pid")) is int and value["pid"] > 0
            and positive_identity(value.get("creationFiletime100ns"))
            and positive_identity(value.get("processHandle"))
            and type(value.get("exitCode")) is int and value["exitCode"] >= 0)


def positive_identity(value):
    return isinstance(value, str) and value.isascii() and value.isdigit() and int(value) > 0


def release_eligibility(report, observation):
    """Pure gate. Caller supplies ACTUAL completed tool observation, not intent."""
    reasons = []
    if not isinstance(report, dict):
        return {"eligible": False, "reasons": ["outer report missing or invalid"],
                "passed": False, "within110Seconds": False}
    if not isinstance(observation, dict):
        observation = {}
    if not (isinstance(observation, dict) and observation.get("toolTerminal") is True
            and type(observation.get("exitCode")) is int
            and isinstance(observation.get("toolResultId"), str)
            and bool(observation["toolResultId"].strip())
            and type(report.get("outerPid")) is int and report["outerPid"] > 0
            and type(observation.get("outerPid")) is int
            and positive_identity(report.get("outerCreationFiletime100ns"))
            and observation.get("outerPid") == report.get("outerPid")
            and observation.get("outerCreationFiletime100ns") == report.get("outerCreationFiletime100ns")):
        reasons.append("missing exact actual outer tool-terminal observation")
    if not (report.get("outerTerminalClaimed") is False
            and report.get("finalReleasePublished") is False
            and report.get("automaticSuccessorGrant") is False
            and report.get("status") == "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"):
        reasons.append("observer self-terminal, release or successor claim is missing or invalid")
    if not report.get("grant") or not report.get("nextOwner"):
        reasons.append("missing grant/successor")
    jobs = report.get("ownedJobs")
    if not (isinstance(jobs, list) and len(jobs) == 2 and all(terminal_job(x) for x in jobs)):
        reasons.append("ACK publisher or worker retained Job proof missing")
    elif jobs[0].get("exitCode") != 0:
        reasons.append("ACK publisher did not exit successfully")
    if not (report.get("ackDelivered") is True and report.get("handlesClosed") is True):
        reasons.append("ACK delivery or handle closure missing")
    evidence = report.get("workerReport")
    if not (isinstance(evidence, dict) and evidence.get("grant") == report.get("grant")
            and evidence.get("nextOwner") == report.get("nextOwner")
            and evidence.get("suite") == "integration"
            and evidence.get("allObservedProcessesTerminal") is True
            and evidence.get("windowsJobsTerminal") is True
            and evidence.get("linuxCleanupConfirmed") is True
            and evidence.get("rootIdentitiesConfirmed") is True
            and evidence.get("jobActiveProcesses0") is True
            and evidence.get("handlesClosed") is True
            and evidence.get("outerTerminalClaimed") is False
            and evidence.get("finalReleasePublished") is False):
        reasons.append("worker internal cleanup evidence missing or inconsistent")
    elif not (isinstance(evidence.get("processes"), list) and evidence["processes"]
              and all(terminal_job(x) for x in evidence["processes"])):
        reasons.append("exact internal validation Job proofs missing")
    if (isinstance(evidence, dict) and isinstance(jobs, list) and len(jobs) == 2
            and (not isinstance(jobs[1], dict) or type(evidence.get("runnerPid")) is not int
                 or evidence.get("runnerPid") != jobs[1].get("pid"))):
        reasons.append("worker report PID does not match retained worker Job")
    elapsed = observation.get("elapsedFromAckSeconds")
    elapsed_valid = (type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0)
    if not elapsed_valid:
        reasons.append("actual ACK-to-observation elapsed time missing or invalid")
    bounded = elapsed_valid and elapsed <= 110
    return {"eligible": not reasons, "reasons": reasons,
            "passed": bool(not reasons and bounded and report.get("passed") is True
                           and observation.get("exitCode") == 0
                           and isinstance(jobs, list) and all(x.get("exitCode") == 0 for x in jobs)
                           and isinstance(evidence, dict) and evidence.get("passed") is True
                           and all(x.get("exitCode") == 0 for x in evidence["processes"])),
            "within110Seconds": bounded}


def self_identity():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    stamps = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(ctypes.byref(x) for x in stamps)):
        raise ctypes.WinError(ctypes.get_last_error())
    return os.getpid(), str((stamps[0].dwHighDateTime << 32) | stamps[0].dwLowDateTime)


def channel_command(message_path, successor):
    shim = shutil.which("trellis.cmd") or shutil.which("trellis.ps1")
    node = shutil.which("node.exe")
    if not shim or not node:
        raise FileNotFoundError("Trellis shim/Node unavailable; no ACK or SDK launch")
    entry = pathlib.Path(shim).parent / "node_modules/@mindfoldhq/trellis/bin/trellis.js"
    if not entry.is_file():
        raise FileNotFoundError("Trellis entry unavailable; no ACK or SDK launch")
    return [node, str(entry), "channel", "send", "qfli-core-release-sync", "--scope", "global",
            "--as", "java-offline-1022", "--to", successor, "--text-file", str(message_path)]


def wait_owned(job, deadline):
    while True:
        state = job.snapshot()
        if state.get("terminalConfirmed") or time.monotonic() >= deadline:
            return state
        time.sleep(min(0.05, max(0, deadline - time.monotonic())))


def run(args):
    # No grant is accepted until all hashes match the externally pinned file.
    readiness_path = pathlib.Path(args.readiness).resolve(strict=True)
    if digest(readiness_path) != args.readiness_sha256:
        raise ValueError("RETIRE: readiness document hash changed; no ACK or SDK")
    readiness = json.loads(readiness_path.read_text(encoding="utf-8"))
    current = frozen_inputs()
    if (readiness.get("sourceHashes") != current
            or readiness.get("sourceManifestSha256") != canonical_digest(current)
            or readiness.get("sourceCount") != len(current)):
        raise ValueError("RETIRE: frozen input drift; no ACK or SDK")
    folder = HERE / "runs" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    pid, created = self_identity()
    report = {"grant": args.grant, "nextOwner": args.next_owner, "outerPid": pid,
              "outerCreationFiletime100ns": created, "outerTerminalClaimed": False,
              "finalReleasePublished": False, "automaticSuccessorGrant": False,
              "ownedJobs": [], "handlesClosed": False, "ackDelivered": False,
              "passed": False, "errors": [], "readinessSha256": args.readiness_sha256,
              "sourceManifestSha256": canonical_digest(current), "workerReport": None}
    jobs = []
    started = time.monotonic()
    report["ackStartedUtc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        message_path = folder / "ack.txt"
        message_path.write_text(
            f"ACK ACCEPT {args.grant}; successor {args.next_owner}; <=110s ACK-to-final-observed-release. "
            "One integration worker85s, outer observer returns by102s, leaving8s root relay. "
            "This observer NEVER publishes final RELEASE. Root must observe actual tool terminal "
            "plus exact Jobs empty before final handoff. No automatic successor grant.\n", encoding="utf-8")
        publisher = WindowsJob()
        jobs.append(publisher)
        with (folder / "ack.log").open("xb", buffering=0) as out:
            publisher.start(channel_command(message_path, args.next_owner), worker.REPO, out)
            state = wait_owned(publisher, started + 4)
        if not terminal_job(state) or state.get("exitCode") != 0:
            raise RuntimeError("ACK publisher failed or timed out; no SDK launch")
        report["ackDelivered"] = True
        if frozen_inputs() != current:
            raise RuntimeError("Frozen inputs changed during ACK; no SDK launch")
        command = [sys.executable, str(RESEARCH / "run_java_host_window.py"), "integration",
                   "--grant", args.grant, "--next-owner", args.next_owner,
                   "--format", "--format-core-java-render", "--deadline-seconds", "85",
                   "--evidence-dir", str(folder / "worker")]
        report["workerCommand"] = command
        validation = WindowsJob()
        jobs.append(validation)
        with (folder / "worker.log").open("xb", buffering=0) as out:
            validation.start(command, worker.REPO, out)
            state = wait_owned(validation, started + 99)
        if not terminal_job(state):
            report["workerDeadlineExceeded"] = True
            raise TimeoutError("Worker outer Job not terminal by99s; owned cleanup required")
    except BaseException as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        for job in reversed(jobs):
            try:
                if not job.empty():
                    job.terminate()
                wait_owned(job, min(started + 102, time.monotonic() + 3))
            except BaseException as error:
                report["errors"].append(f"Cleanup: {type(error).__name__}: {error}")
        for job in jobs:
            try:
                report["ownedJobs"].append(job.snapshot())
            except BaseException as error:
                report["ownedJobs"].append(dict(job.record, terminalConfirmed=False))
                report["errors"].append(f"Snapshot: {type(error).__name__}: {error}")
        closed = True
        for job in jobs:
            try:
                worker.close_owned_job(job)
            except BaseException as error:
                closed = False
                report["errors"].append(f"Close: {type(error).__name__}: {error}")
        report["handlesClosed"] = closed
        try:
            report["workerReport"] = json.loads((folder / "worker/report.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            report["errors"].append(f"Worker report absent/invalid; HOLD: {error}")
        report["elapsedSeconds"] = round(time.monotonic() - started, 3)
        report["observerBudgetExceeded"] = report["elapsedSeconds"] > 102
        report["passed"] = bool(not report["errors"] and not report["observerBudgetExceeded"]
                                and report["workerReport"] and report["workerReport"].get("passed") is True
                                and len(report["ownedJobs"]) == 2
                                and all(terminal_job(x) and x.get("exitCode") == 0 for x in report["ownedJobs"]))
        report["status"] = "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"
        write_json(folder / "outer.json", report)
        print(json.dumps({"status": report["status"], "passed": report["passed"],
                          "outerPid": pid, "outerCreationFiletime100ns": created,
                          "elapsedSeconds": report["elapsedSeconds"], "reportPath": str(folder / "outer.json"),
                          "finalReleasePublished": False, "outerTerminalClaimed": False}), flush=True)
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("freeze", help="Source-only inventory; never ACKs or launches children")
    freeze.add_argument("--output", required=True)
    execute = sub.add_parser("run", help="Only after fresh explicit named grant")
    execute.add_argument("--grant", required=True)
    execute.add_argument("--next-owner", required=True)
    execute.add_argument("--readiness", required=True)
    execute.add_argument("--readiness-sha256", required=True)
    args = parser.parse_args()
    if args.action == "freeze":
        values = frozen_inputs()
        path = pathlib.Path(args.output).resolve()
        write_json(path, {"status": "SOURCE_READY_RUNTIME_UNRUN", "sourceCount": len(values),
                          "sourceManifestSha256": canonical_digest(values), "sourceHashes": values,
                          "runtimeControlsRun": False, "sdkStarted": False, "deviceActions": False})
        print(json.dumps({"readiness": str(path), "sha256": digest(path), "sourceCount": len(values),
                          "sourceManifestSha256": canonical_digest(values)}))
        return 0
    if not args.grant.strip() or not args.next_owner.strip():
        parser.error("Nonempty new grant and named successor required")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
