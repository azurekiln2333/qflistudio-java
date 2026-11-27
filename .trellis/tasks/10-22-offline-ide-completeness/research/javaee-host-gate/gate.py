"""JavaEE source preparation, bounded observer and root-invoked final relay.

Only freeze is source-only. run and relay require a NEW explicit host grant.
Neither observer nor relay claims its own actual tool termination.
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
import time

import protocol as p


def outer_report(grant, successor):
    pid, created = p.base.self_identity()
    return {"suite": p.SUITE, "budget": dict(p.BUDGET), "grant": grant, "nextOwner": successor,
            "outerPid": pid, "outerCreationFiletime100ns": created,
            "outerTerminalClaimed": False, "finalReleasePublished": False,
            "automaticSuccessorGrant": False, "ownedJobs": [], "errors": [],
            "handlesClosed": False, "passed": False}


def folder_for_run():
    folder = p.HERE / "runs" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    return folder


def freeze(args):
    selection_path = pathlib.Path(args.selection).resolve(strict=True)
    selection, current = p.frozen_inputs(selection_path)
    output = pathlib.Path(args.output).resolve()
    if output.exists():
        raise FileExistsError("Preserve the old capture; use a fresh readiness output path")
    if not output.is_relative_to(p.HERE):
        raise ValueError("Readiness evidence must stay inside the new JavaEE gate directory")
    p.base.write_json(output, {"status": "SOURCE_CANDIDATE_RUNTIME_UNRUN", "suite": p.SUITE,
                              "budget": p.validate_budget(p.BUDGET), "selection": selection,
                              "selectionPath": str(selection_path), "sourceHashes": current,
                              "sourceCount": len(current), "sourceManifestSha256": p.base.canonical_digest(current),
                              "executionAuthorized": False, "sdkStarted": False,
                              "jvmStarted": False, "deviceActions": False})
    print(json.dumps({"readiness": str(output), "sha256": p.digest(output),
                      "sourceCount": len(current), "sourceManifestSha256": p.base.canonical_digest(current)}))
    return 0


def run(args):
    if args.granted_total_seconds != p.BUDGET["total"]:
        raise ValueError("A NEW explicit180s grant is required")
    ready_path = pathlib.Path(args.readiness).resolve(strict=True)
    if p.digest(ready_path) != args.readiness_sha256:
        raise ValueError("RETIRE: readiness bytes changed; no ACK/SDK")
    ready = json.loads(ready_path.read_text(encoding="utf-8"))
    selection, current = p.frozen_inputs(ready["selectionPath"])
    p.verify_readiness(ready, selection, current)
    folder, report, jobs = folder_for_run(), outer_report(args.grant, args.next_owner), []
    report.update(readinessSha256=args.readiness_sha256, readinessPath=str(ready_path), selection=selection,
                  sourceManifestSha256=p.base.canonical_digest(current), ackDelivered=False,
                  workerStarted=False, workerReport=None, preAckMemory=None, grantClaim=None)
    started = time.monotonic()
    report.update(ackStartedMonotonic=started, ackStartedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    try:
        report["preAckMemory"] = p.validate_memory_point(p.observe_memory())
        report["grantClaim"] = p.claim_grant(report)
        p.base.write_json(folder / "pre-ack.json", {"memory": report["preAckMemory"], "claim": report["grantClaim"]})
        message = folder / "ack.txt"
        message.write_text(
            f"ACK ACCEPT {args.grant}; JavaEE current-source gate <=180s ACK-to-final-relay terminal; "
            f"successor candidate {args.next_owner}. Payload analysis lib/test/tools + frozen named focused tests "
            f"including product-runner HTTP; exact declared formatter paths={json.dumps(selection['formatPaths'])}. "
            "No full-suite, native/build/device or dependency acquisition. "
            "Observer never final-releases or grants successor. Root must observe exact terminal/empty Jobs and "
            "final relay actual tool-terminal before successor SDK. "
            "Actual pre-ACK memory point (not a capacity guarantee): "
            + json.dumps(report["preAckMemory"], sort_keys=True) + ".\n", encoding="utf-8")
        p.validate_memory_point(report["preAckMemory"])
        ack_command = p.base.channel_command(message, args.next_owner)
        publisher = p.base.WindowsJob()
        jobs.append(("ack", publisher))
        with (folder / "ack.log").open("xb", buffering=0) as output:
            started = time.monotonic()
            report.update(ackStartedMonotonic=started, ackStartedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat())
            p.validate_memory_point(report["preAckMemory"])
            if time.monotonic() >= started + p.BUDGET["ack"]:
                raise TimeoutError("ACK deadline expired after setup; no publisher start")
            publisher.start(ack_command, p.REPO, output)
            state = p.base.wait_owned(publisher, started + p.BUDGET["ack"])
        if not p.base.terminal_job(state) or state["exitCode"] != 0:
            raise RuntimeError("ACK publisher failed/timed out; no payload launch")
        ack = p.delivery_event((folder / "ack.log").read_text(encoding="utf-8", errors="replace"),
                               message.read_text(encoding="utf-8"), args.next_owner)
        report["ackDelivered"] = True
        report["ackChannelSeq"] = ack["seq"]
        # The worker rehashes all inputs immediately before its first SDK call.
        command = [sys.executable, "-B", str(p.HERE / "worker.py"), "--grant", args.grant,
                   "--next-owner", args.next_owner, "--readiness", str(ready_path),
                   "--readiness-sha256", args.readiness_sha256, "--ack-start", str(started),
                   "--output", str(folder / "worker")]
        validation = p.base.WindowsJob()
        jobs.append(("worker", validation))
        with (folder / "worker.log").open("xb", buffering=0) as output:
            if time.monotonic() >= started + min(p.BUDGET["payloadCutoff"], p.BUDGET["workerHard"]):
                raise TimeoutError("Worker admission deadline expired after setup; no worker start")
            validation.start(command, p.REPO, output)
            report["workerStarted"] = True
            state = p.base.wait_owned(validation, started + p.BUDGET["workerHard"])
        if not p.base.terminal_job(state):
            raise TimeoutError("Worker169s hard deadline; exact owned cleanup required")
    except BaseException as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        def inner_proof(state):
            try:
                evidence = json.loads((folder / "worker/report.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return False
            report["workerReport"] = evidence
            return p.worker_cleanup_proven(evidence, report, state)

        def hold(records, errors):
            report.update(status="HOLD", ownedJobs=records, handlesClosed=False,
                          elapsedSeconds=round(time.monotonic() - started, 6), custodyRetained=True)
            report["cleanupErrors"] = errors
            p.base.write_json(folder / "outer.json", report)
            print(json.dumps({"status": "HOLD", "report": str(folder / "outer.json"),
                              "custodyRetained": True, "finalReleasePublished": False}), flush=True)

        report["ownedJobs"], errors = p.close_jobs(
            jobs, started + p.BUDGET["outer"], custodians={"worker": inner_proof}, on_hold=hold)
        report["errors"].extend(errors)
        report["handlesClosed"] = all(item.get("handlesClosed") is True for item in report["ownedJobs"])
        if report["workerStarted"]:
            try:
                report["workerReport"] = json.loads((folder / "worker/report.json").read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                report["errors"].append(f"Worker report missing/invalid; HOLD: {error}")
        report["elapsedSeconds"] = round(time.monotonic() - started, 6)
        evidence = report["workerReport"]
        report["passed"] = bool(not report["errors"] and evidence and evidence.get("passed") is True
                                and report["elapsedSeconds"] <= p.BUDGET["outer"]
                                and len(report["ownedJobs"]) == 2
                                and all(p.closed_terminal(item) and item["exitCode"] == 0 for item in report["ownedJobs"]))
        report["status"] = "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"
        p.base.write_json(folder / "outer.json", report)
        print(json.dumps({"status": report["status"], "passed": report["passed"], "report": str(folder / "outer.json"),
                          "outerPid": report["outerPid"], "outerCreationFiletime100ns": report["outerCreationFiletime100ns"],
                          "elapsedSeconds": report["elapsedSeconds"], "finalReleasePublished": False}), flush=True)
    return 0 if report["passed"] else 1


def relay(args):
    report_path = pathlib.Path(args.report).resolve(strict=True)
    observation_path = pathlib.Path(args.observation).resolve(strict=True)
    if p.digest(report_path) != args.report_sha256:
        raise ValueError("Outer report identity changed; no final publication")
    outer = json.loads(report_path.read_text(encoding="utf-8"))
    observation = json.loads(observation_path.read_text(encoding="utf-8"))
    gate = p.release_eligibility(outer, observation)
    if not gate["eligible"]:
        raise ValueError("HOLD; no release: " + "; ".join(gate["reasons"]))
    p.verify_relay_protocol(outer)
    folder = report_path.parent
    # Preserve a previous attempt. Root may retry only a verified terminal
    # failed relay, after inspecting whether its channel event was delivered.
    output_path = pathlib.Path(args.output).resolve()
    if not output_path.is_relative_to(folder):
        raise ValueError("Final relay evidence must remain inside the completed run directory")
    if output_path.exists():
        raise FileExistsError("Retain the prior relay result; choose a new output for an authorized retry")
    report = outer_report(outer["grant"], outer["nextOwner"])
    report.update(status="PENDING_ACTUAL_RELAY_TOOL_TERMINAL", outerReportSha256=args.report_sha256,
                  outerObservationSha256=p.digest(observation_path), validationPassed=gate["passed"],
                  deliveryRecorded=False, channelSeq=None, controlPlaneOnly=True)
    anchor = outer.get("ackStartedMonotonic")
    if not p.finite(anchor) or time.monotonic() < anchor:
        raise ValueError("Original same-host monotonic ACK anchor missing/invalid")
    if time.monotonic() >= anchor + p.BUDGET["total"]:
        raise ValueError("Total window expired; no new sender. Retain proof for coordinator relay")
    jobs = []
    stem = output_path.stem
    log, message = output_path.with_name(stem + "-sender.log"), output_path.with_name(stem + "-message.txt")
    text = (f"FINAL TERMINAL RELEASE {outer['grant']}; validation outer actual tool terminal and all exact owned Jobs "
            f"empty/handlesClosed are independently observed. ValidationPassed={str(gate['passed']).lower()}; "
            f"successor candidate {outer['nextOwner']}. This is control-plane publication, not a self-terminal "
            "claim or automatic successor grant. Root MUST record this relay's actual tool terminal, final publisher "
            "exit0/Jobactive0/handlesClosed and delivery result before successor SDK. Host JavaEE tests do not prove "
            "installed OHOS, physical ARM64 or qflisql connectivity.\n")
    try:
        message.write_text(text, encoding="utf-8")
        if time.monotonic() >= anchor + p.BUDGET["total"]:
            raise TimeoutError("Total window expired before publisher creation; coordinator relay required")
        command = p.base.channel_command(message, outer["nextOwner"])
        publisher = p.base.WindowsJob()
        jobs.append(("final-publisher", publisher))
        with log.open("xb", buffering=0) as output:
            if time.monotonic() >= anchor + p.BUDGET["total"]:
                raise TimeoutError("Total window expired after sender setup; no publisher start")
            publisher.start(command, p.REPO, output)
            state = p.base.wait_owned(publisher, min(anchor + p.BUDGET["total"], time.monotonic() + p.BUDGET["publisher"]))
        if not p.base.terminal_job(state) or state["exitCode"] != 0:
            raise RuntimeError("Final publisher failed/timed out; retain result and do not infer delivery")
        event = p.delivery_event(log.read_text(encoding="utf-8", errors="replace"), text, outer["nextOwner"])
        report.update(deliveryRecorded=True, finalReleasePublished=True, channelSeq=event["seq"])
    except BaseException as error:
        report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        report["ownedJobs"], errors = p.close_jobs(jobs, time.monotonic() + 1)
        report["errors"].extend(errors)
        report["handlesClosed"] = all(item.get("handlesClosed") is True for item in report["ownedJobs"])
        report["elapsedSeconds"] = round(time.monotonic() - anchor, 6)
        p.base.write_json(output_path, report)
        print(json.dumps({"status": report["status"], "report": str(output_path),
                          "deliveryRecorded": report["deliveryRecorded"], "channelSeq": report["channelSeq"],
                          "outerPid": report["outerPid"], "outerCreationFiletime100ns": report["outerCreationFiletime100ns"],
                          "elapsedSeconds": report["elapsedSeconds"], "outerTerminalClaimed": False}), flush=True)
    return 0 if not report["errors"] and report["deliveryRecorded"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prepare = sub.add_parser("freeze", help="Source-only; use only after stable source and review")
    prepare.add_argument("--selection", required=True)
    prepare.add_argument("--output", required=True)
    execute = sub.add_parser("run", help="Only after a NEW named180s grant")
    for name in ("grant", "next-owner", "readiness", "readiness-sha256"):
        execute.add_argument("--" + name, required=True)
    execute.add_argument("--granted-total-seconds", type=int, required=True)
    publish = sub.add_parser("relay", help="Root only after actual outer terminal, using genuine observation")
    for name in ("report", "report-sha256", "observation", "output"):
        publish.add_argument("--" + name, required=True)
    args = parser.parse_args()
    if args.action == "freeze":
        return freeze(args)
    if args.action == "relay":
        return relay(args)
    if not args.grant.strip() or not args.next_owner.strip():
        parser.error("Fresh named grant and successor required")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
