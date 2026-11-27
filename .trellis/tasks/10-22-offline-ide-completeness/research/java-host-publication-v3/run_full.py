"""Source-prepared full-suite observer; requires a NEW separately granted240s.

This full-only observer does not modify v2, the validation worker or Job helper.
It never publishes final RELEASE. Root must observe actual tool terminal first.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
RESEARCH = HERE.parent
sys.path.insert(0, str(HERE))
from dependency_inventory import full_dependency_inputs

PINNED = {
    "run_java_host_window.py": "08b718a3adf915b9d766f3f03996dcc52c82fd89c7cd7ce771165e3b1aaddfa9",
    "java_windows_job.py": "9648d98dc7fba26a0cdeaa3427491038e1d4b312fed4ea8a0f699c3692218359",
    "run_java_shared_debugger_jdk17.py": "3f8c4f65e49aade88bc8471328b62aafa4ea8ad353745d288a3c82eca9da9a79",
    "java-host-publication-v2/run_integration.py": "2e3ac59adbfb79c17a757f3baa4ea9e389aba7da59fe7e9ec27f4f7fe865402d",
    "java-host-publication-v2/test_protocol.py": "258a2754a7c3a2db40cfc3ae6f55f2bff9c7fcc338627ef8ea2c7b95a889b453",
    "java-host-publication-v2/README.md": "f19b35ac561dd39194fd80e9e746e9902a00f297387b2c1d04e6a6d01a652fc8",
}
BUDGET = {"totalSeconds": 240, "workerSeconds": 210, "workerHardSeconds": 229,
          "outerSeconds": 232, "rootRelaySeconds": 8, "ackSeconds": 4}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_pinned():
    changed = [name for name, expected in PINNED.items() if digest(RESEARCH / name) != expected]
    if changed:
        raise ValueError("RETIRE: pinned dependency drift: " + ", ".join(changed))


check_pinned()
spec = importlib.util.spec_from_file_location("java_integration_protocol_v2", RESEARCH / "java-host-publication-v2/run_integration.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
worker = base.worker


def validate_budget(value):
    if not isinstance(value, dict) or set(value) != set(BUDGET):
        raise ValueError("Exact full-suite budget fields required")
    if any(type(number) not in (int, float) or not math.isfinite(number) or number <= 0
           for number in value.values()):
        raise ValueError("Finite positive numeric deadlines required")
    if value != BUDGET:
        raise ValueError("Only reviewed full210/hard229/outer232/relay8/total240 is supported")
    return dict(value)


def frozen_inputs(suite):
    if suite != "full":
        raise ValueError("This observer supports full only; no JDK17/exercise/integration execution")
    check_pinned()
    result = worker.identities(suite)
    result.update(full_dependency_inputs(
        worker.REPO, worker.REPO / ".dart_tool/package_config.json",
        external_fonts=[
            ("MaterialIcons", worker.SDK / "bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf"),
            ("NotoSansSC", pathlib.Path("C:/Windows/Fonts/NotoSansSC-VF.ttf")),
        ]))
    for name in PINNED:
        path = RESEARCH / name
        result[str(path.relative_to(worker.REPO.parent))] = digest(path)
    for name in ("run_full.py", "dependency_inventory.py", "test_protocol.py", "README.md"):
        path = HERE / name
        result[str(path.relative_to(worker.REPO.parent))] = digest(path)
    return result


def verify_readiness(readiness, current, suite, budget):
    validate_budget(budget)
    if (not isinstance(readiness, dict) or suite != "full" or readiness.get("suite") != suite
            or readiness.get("budget") != budget
            or readiness.get("sourceHashes") != current
            or type(readiness.get("sourceCount")) is not int
            or readiness.get("sourceCount") != len(current)
            or readiness.get("sourceManifestSha256") != base.canonical_digest(current)):
        raise ValueError("RETIRE: suite/budget/frozen input mismatch; no ACK or SDK")


def release_eligibility(report, observation, *, suite):
    """Requires a genuine root tool-terminal observation, never a pending handle."""
    reasons = []
    if not isinstance(report, dict):
        return {"eligible": False, "reasons": ["outer report missing"], "passed": False,
                "within240Seconds": False}
    if not isinstance(observation, dict):
        observation = {}
    if suite != "full" or report.get("suite") != suite:
        reasons.append("selected suite mismatch")
    try:
        validate_budget(report.get("budget"))
    except ValueError:
        reasons.append("unreviewed or missing full-suite budget")
    if not (observation.get("toolTerminal") is True
            and type(observation.get("exitCode")) is int
            and isinstance(observation.get("toolResultId"), str)
            and bool(observation["toolResultId"].strip())
            and type(report.get("outerPid")) is int and report["outerPid"] > 0
            and type(observation.get("outerPid")) is int
            and base.positive_identity(report.get("outerCreationFiletime100ns"))
            and observation.get("outerPid") == report.get("outerPid")
            and observation.get("outerCreationFiletime100ns") == report.get("outerCreationFiletime100ns")):
        reasons.append("missing exact actual outer tool-terminal observation")
    if not (report.get("outerTerminalClaimed") is False
            and report.get("finalReleasePublished") is False
            and report.get("automaticSuccessorGrant") is False
            and report.get("status") == "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"):
        reasons.append("observer cannot claim its own exit, release or successor grant")
    if not (isinstance(report.get("grant"), str) and report["grant"].strip()
            and isinstance(report.get("nextOwner"), str) and report["nextOwner"].strip()):
        reasons.append("missing grant/successor")
    jobs = report.get("ownedJobs")
    if not (isinstance(jobs, list) and len(jobs) == 2 and all(base.terminal_job(x) for x in jobs)):
        reasons.append("exact ACK publisher/worker retained Job proof missing")
    elif jobs[0]["exitCode"] != 0:
        reasons.append("ACK publisher did not exit successfully")
    if not (report.get("ackDelivered") is True and report.get("handlesClosed") is True):
        reasons.append("ACK delivery/verified handle closure missing")
    evidence = report.get("workerReport")
    if not (isinstance(evidence, dict) and evidence.get("suite") == suite
            and evidence.get("grant") == report.get("grant")
            and evidence.get("nextOwner") == report.get("nextOwner")
            and evidence.get("deadlineSeconds") == BUDGET["workerSeconds"]
            and evidence.get("allObservedProcessesTerminal") is True
            and evidence.get("windowsJobsTerminal") is True
            and evidence.get("linuxCleanupConfirmed") is True
            and evidence.get("rootIdentitiesConfirmed") is True
            and evidence.get("jobActiveProcesses0") is True
            and evidence.get("handlesClosed") is True
            and evidence.get("outerTerminalClaimed") is False
            and evidence.get("finalReleasePublished") is False
            and isinstance(evidence.get("processes"), list) and evidence["processes"]
            and all(base.terminal_job(x) for x in evidence["processes"])):
        reasons.append("exact internal full-suite cleanup proof missing/inconsistent")
    if (isinstance(evidence, dict) and isinstance(jobs, list) and len(jobs) == 2
            and (not isinstance(jobs[1], dict) or type(evidence.get("runnerPid")) is not int
                 or evidence.get("runnerPid") != jobs[1].get("pid"))):
        reasons.append("worker report PID does not match retained worker handle")
    elapsed = observation.get("elapsedFromAckSeconds")
    elapsed_valid = type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0
    if not elapsed_valid:
        reasons.append("actual elapsed observation missing/invalid")
    bounded = elapsed_valid and elapsed <= BUDGET["totalSeconds"]
    return {"eligible": not reasons, "reasons": reasons,
            "passed": bool(not reasons and bounded and report.get("passed") is True
                           and report.get("sourceDrift") == [] and report.get("errors") == []
                           and observation.get("exitCode") == 0
                           and all(x["exitCode"] == 0 for x in jobs)
                           and evidence.get("passed") is True and evidence.get("sourceDrift") == []
                           and evidence.get("errors") == []
                           and all(x["exitCode"] == 0 for x in evidence["processes"])),
            "within240Seconds": bounded}


def run(args):
    budget = validate_budget(BUDGET)
    if type(args.granted_total_seconds) not in (int, float) or args.granted_total_seconds != budget["totalSeconds"]:
        raise ValueError("A fresh explicit full-suite240s grant is required")
    path = pathlib.Path(args.readiness).resolve(strict=True)
    if digest(path) != args.readiness_sha256:
        raise ValueError("RETIRE: readiness document hash drift; no ACK or SDK")
    ready = json.loads(path.read_text(encoding="utf-8"))
    current = frozen_inputs(args.suite)
    verify_readiness(ready, current, args.suite, budget)
    folder = HERE / "runs" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    pid, created = base.self_identity()
    report = {"suite": args.suite, "budget": budget, "grant": args.grant,
              "nextOwner": args.next_owner, "outerPid": pid, "outerCreationFiletime100ns": created,
              "outerTerminalClaimed": False, "finalReleasePublished": False,
              "automaticSuccessorGrant": False, "ownedJobs": [], "handlesClosed": False,
              "ackDelivered": False, "passed": False, "errors": [], "workerReport": None,
              "sourceDrift": None, "sourceManifestSha256": base.canonical_digest(current),
              "readinessSha256": args.readiness_sha256}
    jobs = []
    started = time.monotonic()
    report["ackStartedUtc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        message = folder / "ack.txt"
        message.write_text(
            f"ACK ACCEPT {args.grant}; suite full; successor {args.next_owner}; <=240s ACK-to-final-release. "
            "Worker210s/hard229s/outer232s/root relay8s. One current-source serial app suite, no formatting. "
            "No separate JDK17/WSL/exercise/native/build/device run or core/sibling writes. Observer NEVER final-releases; "
            "root must observe actual tool terminal and exact empty Jobs. No automatic successor grant.\n",
            encoding="utf-8")
        publisher = base.WindowsJob()
        jobs.append(publisher)
        with (folder / "ack.log").open("xb", buffering=0) as output:
            publisher.start(base.channel_command(message, args.next_owner), worker.REPO, output)
            state = base.wait_owned(publisher, started + budget["ackSeconds"])
        if not base.terminal_job(state) or state.get("exitCode") != 0:
            raise RuntimeError("ACK publisher failed/timed out; no SDK launch")
        report["ackDelivered"] = True
        if frozen_inputs(args.suite) != current:
            raise RuntimeError("Input drift during ACK; no SDK launch")
        command = [sys.executable, str(RESEARCH / "run_java_host_window.py"), args.suite,
                   "--grant", args.grant, "--next-owner", args.next_owner,
                   "--deadline-seconds", str(budget["workerSeconds"]),
                   "--evidence-dir", str(folder / "worker")]
        report["workerCommand"] = command
        validation = base.WindowsJob()
        jobs.append(validation)
        with (folder / "worker.log").open("xb", buffering=0) as output:
            validation.start(command, worker.REPO, output)
            state = base.wait_owned(validation, started + budget["workerHardSeconds"])
        if not base.terminal_job(state):
            report["workerDeadlineExceeded"] = True
            raise TimeoutError("Full worker not terminal by229s; exact owned cleanup required")
    except BaseException as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        for job in reversed(jobs):
            try:
                if not job.empty():
                    job.terminate()
                base.wait_owned(job, min(started + budget["outerSeconds"], time.monotonic() + 3))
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
        try:
            after = frozen_inputs(args.suite)
            report["sourceDrift"] = [name for name in sorted(current.keys() | after.keys())
                                     if current.get(name) != after.get(name)]
        except BaseException as error:
            report["errors"].append(f"Source identity: {type(error).__name__}: {error}")
        report["elapsedSeconds"] = round(time.monotonic() - started, 3)
        report["observerBudgetExceeded"] = report["elapsedSeconds"] > budget["outerSeconds"]
        report["passed"] = bool(not report["errors"] and report["sourceDrift"] == []
                                and not report["observerBudgetExceeded"]
                                and report["workerReport"] and report["workerReport"].get("passed") is True
                                and len(report["ownedJobs"]) == 2
                                and all(base.terminal_job(x) and x.get("exitCode") == 0 for x in report["ownedJobs"]))
        report["status"] = "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"
        base.write_json(folder / "outer.json", report)
        print(json.dumps({"suite": args.suite, "status": report["status"], "passed": report["passed"],
                          "outerPid": pid, "outerCreationFiletime100ns": created,
                          "elapsedSeconds": report["elapsedSeconds"], "reportPath": str(folder / "outer.json"),
                          "finalReleasePublished": False, "outerTerminalClaimed": False}), flush=True)
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("freeze", help="Source inventory only; no process launch")
    freeze.add_argument("--suite", choices=["full"], required=True)
    freeze.add_argument("--output", required=True)
    execute = sub.add_parser("run", help="Only after fresh named full-suite grant")
    execute.add_argument("--suite", choices=["full"], required=True)
    execute.add_argument("--grant", required=True)
    execute.add_argument("--next-owner", required=True)
    execute.add_argument("--granted-total-seconds", type=float, required=True)
    execute.add_argument("--readiness", required=True)
    execute.add_argument("--readiness-sha256", required=True)
    args = parser.parse_args()
    if args.action == "freeze":
        current = frozen_inputs(args.suite)
        path = pathlib.Path(args.output).resolve()
        base.write_json(path, {"status": "SOURCE_READY_RUNTIME_UNRUN", "suite": args.suite,
                              "budget": validate_budget(BUDGET), "sourceCount": len(current),
                              "sourceManifestSha256": base.canonical_digest(current), "sourceHashes": current,
                              "actualFullSuiteRun": False, "runtimeControlsRun": False,
                              "sdkStarted": False, "deviceActions": False})
        print(json.dumps({"readiness": str(path), "sha256": digest(path), "suite": args.suite,
                          "sourceCount": len(current), "sourceManifestSha256": base.canonical_digest(current)}))
        return 0
    if not args.grant.strip() or not args.next_owner.strip():
        parser.error("Nonempty fresh grant and named successor required")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
