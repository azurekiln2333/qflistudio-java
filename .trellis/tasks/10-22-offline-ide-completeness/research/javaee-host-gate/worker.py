"""One frozen JavaEE analysis/test payload. Never sends ACK or final RELEASE."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time

import protocol as p


def run(args):
    folder = pathlib.Path(args.output).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    pid, created = p.base.self_identity()
    report = {"suite": p.SUITE, "budget": dict(p.BUDGET), "runnerPid": pid,
              "runnerCreationFiletime100ns": created,
              "grant": args.grant, "nextOwner": args.next_owner,
              "readinessSha256": args.readiness_sha256, "selection": None,
              "sourceManifestSha256": None, "sourceDrift": None,
              "sourceIdentityVerified": False, "sdkCommandAttempted": False,
              "sourceBeforeHashes": None, "validationBaselineHashes": None,
              "validationBaselineManifestSha256": None, "formatProof": None,
              "outerTerminalClaimed": False, "finalReleasePublished": False,
              "commands": [], "processes": [], "errors": [], "passed": False,
              "handlesClosed": False, "allOwnedJobsTerminal": False, "testEvidence": None}
    report["testEnvironment"] = dict(p.TEST_ENVIRONMENT)
    jobs = []
    ready = None
    started = time.monotonic()
    try:
        ready_path = pathlib.Path(args.readiness).resolve(strict=True)
        if p.digest(ready_path) != args.readiness_sha256:
            raise ValueError("RETIRE: readiness hash changed before SDK")
        ready = json.loads(ready_path.read_text(encoding="utf-8"))
        report.update(selection=ready.get("selection"), sourceManifestSha256=ready.get("sourceManifestSha256"))
        selection, before = p.frozen_inputs(ready["selectionPath"])
        p.verify_readiness(ready, selection, before)
        report["sourceIdentityVerified"] = True
        report.update(selection=selection, sourceManifestSha256=p.base.canonical_digest(before),
                      sourceCheckSeconds=round(time.monotonic() - started, 3), sourceBeforeHashes=before,
                      validationBaselineHashes=before,
                      validationBaselineManifestSha256=p.base.canonical_digest(before))
        baseline = before
        payload_started = time.monotonic()
        deadline = min(payload_started + p.BUDGET["payload"], args.ack_start + p.BUDGET["payloadCutoff"])
        report.update(payloadStartedFromAckSeconds=payload_started - args.ack_start,
                      payloadDeadlineFromAckSeconds=deadline - args.ack_start)
        flutter = p.base.worker.FLUTTER
        commands = [
            ("analysis", [*flutter, "analyze", "--no-pub", "lib", "test", "tools"]),
            ("tests", [*flutter, "test", "--no-pub", "--concurrency=1", "--reporter=json",
                       *p.selected_files(selection)]),
        ]
        if selection["formatPaths"]:
            format_command = [p.base.worker.DART, "format", *[str(p.exact_source_path(p.REPO, name))
                                                             for name in selection["formatPaths"]]]
            if len(subprocess.list2cmdline(format_command)) > 24000:
                raise ValueError("Explicit formatter command exceeds reviewed Windows argument budget")
            commands.insert(0, ("format", format_command))
        for role, command in commands:
            if time.monotonic() >= deadline:
                raise TimeoutError("Cumulative payload deadline reached before " + role)
            log, stderr = folder / (role + ".log"), folder / (role + "-stderr.log")
            entry = {"role": role, "command": command, "cwd": str(p.REPO),
                     "stdout": str(log), "stderr": str(stderr)}
            report["commands"].append(entry)
            job = p.base.WindowsJob()
            jobs.append((role, job))
            environment = os.environ.copy()
            if role == "tests":
                environment.update(p.TEST_ENVIRONMENT)
                entry["environmentOverrides"] = dict(p.TEST_ENVIRONMENT)
            with log.open("xb", buffering=0) as out, stderr.open("xb", buffering=0) as err:
                attempted_before_setup = report["sdkCommandAttempted"]
                report["sdkCommandAttempted"] = True
                if time.monotonic() >= deadline:
                    report["sdkCommandAttempted"] = attempted_before_setup
                    raise TimeoutError("Cumulative payload deadline expired after setup; no " + role + " start")
                job.start(command, p.REPO, out, err, env=environment)
                state = p.base.wait_owned(job, deadline)
            entry.update(state)
            if not p.base.terminal_job(state):
                entry["deadlineExceeded"] = True
                raise TimeoutError(role + " did not reach exact terminal/empty Job by payload deadline")
            if state["exitCode"] != 0:
                raise RuntimeError(role + " exited " + str(state["exitCode"]))
            if role == "format":
                formatted_selection, baseline = p.frozen_inputs(ready["selectionPath"])
                if formatted_selection != selection:
                    raise ValueError("Selection changed during scoped formatting")
                proof = p.format_transition(before, baseline, selection["formatPaths"])
                report.update(formatProof=proof, validationBaselineHashes=baseline,
                              validationBaselineManifestSha256=p.base.canonical_digest(baseline))
                if not proof["passed"]:
                    raise ValueError("Scoped formatter changed undeclared inputs")
            if role == "tests":
                evidence = p.parse_test_events(log.read_text(encoding="utf-8", errors="replace"), selection, p.REPO)
                report["testEvidence"] = evidence
                if not evidence["passed"]:
                    raise RuntimeError("Selected suite execution is incomplete, failed or skipped")
    except BaseException as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        def hold(records, errors):
            report.update(status="HOLD", processes=records, handlesClosed=False, allOwnedJobsTerminal=False,
                          elapsedSeconds=round(time.monotonic() - args.ack_start, 6), custodyRetained=True)
            report["cleanupErrors"] = errors
            p.base.write_json(folder / "report.json", report)
            print(json.dumps({"status": "HOLD", "report": str(folder / "report.json"),
                              "custodyRetained": True, "finalReleasePublished": False}), flush=True)

        records, errors = p.close_jobs(jobs, args.ack_start + p.BUDGET["workerCleanupCutoff"], on_hold=hold)
        report["processes"] = records
        report["errors"].extend(errors)
        report["handlesClosed"] = all(item.get("handlesClosed") is True for item in records)
        report["allOwnedJobsTerminal"] = all(p.closed_terminal(item) for item in records)
        # A failed gate cannot pass. Avoid spending its cleanup/relay reserve on
        # a redundant full dependency hash after a timeout or command failure.
        if (not report["errors"] and ready is not None
                and time.monotonic() < args.ack_start + p.BUDGET["workerRehashStartCutoff"]):
            try:
                after_selection, after = p.frozen_inputs(ready["selectionPath"])
                report["sourceDrift"] = [key for key in sorted(baseline.keys() | after.keys())
                                         if baseline.get(key) != after.get(key)]
                if after_selection != selection:
                    report["errors"].append("Selection changed during payload")
                report["sourceAfterManifestSha256"] = p.base.canonical_digest(after)
            except BaseException as error:
                report["errors"].append(f"Final inventory: {type(error).__name__}: {error}")
        else:
            report["finalInventorySkippedReason"] = "failed payload or insufficient worker-hard reserve; never PASS"
        report["elapsedSeconds"] = round(time.monotonic() - args.ack_start, 6)
        report["passed"] = bool(
            not report["errors"] and report["sourceDrift"] == []
            and report["elapsedSeconds"] < p.BUDGET["workerHard"]
            and [item["role"] for item in records]
                == (["format"] if selection["formatPaths"] else []) + ["analysis", "tests"]
            and report["allOwnedJobsTerminal"]
            and all(item.get("exitCode") == 0 and not item.get("terminationRequested") for item in records)
            and report["testEvidence"] and report["testEvidence"].get("passed") is True)
        report["status"] = "PAYLOAD_TERMINAL_PENDING_OUTER" if report["allOwnedJobsTerminal"] else "HOLD"
        if (report["allOwnedJobsTerminal"] and report["sourceIdentityVerified"] is False
                and report["sdkCommandAttempted"] is False and not jobs and not report["commands"]):
            report["status"] = "PRE_SDK_RETIRED_PENDING_OUTER"
        p.base.write_json(folder / "report.json", report)
        print(json.dumps({"status": report["status"], "passed": report["passed"],
                          "report": str(folder / "report.json"), "finalReleasePublished": False}), flush=True)
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("grant", "next-owner", "readiness", "readiness-sha256", "output"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--ack-start", type=float, required=True)
    args = parser.parse_args()
    if not args.grant.strip() or not args.next_owner.strip() or not p.finite(args.ack_start):
        parser.error("Fresh named grant, successor and shared monotonic ACK anchor required")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
