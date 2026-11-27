"""Bounded Java 17 host probe for 13 contextual exercise cases plus one control.

The accepted inputs are frozen in `readiness.json`. The probe refuses a changed
readiness digest, a changed manifest, a changed source, and the superseded v2
manifest bytes listed under `rejected`. It reuses the exact process-safety
helpers of `run_java_shared_debugger_jdk17.py` and the frozen contract of
`run_java_exercises_jdk17.py` instead of duplicating process management.

Future use only, under a named host grant:

    timeout --kill-after=5s 65s python3 \\
        .trellis/tasks/10-22-offline-ide-completeness/research/java-exercise-probe/run_java_exercise_probe.py \\
        <repo> <report.json> /usr/lib/jvm/java-17-openjdk-amd64 \\
        --frozen-readiness-digest <readinessDigest> [--execution-deadline-epoch <epoch>]

The outer GNU timeout must own the process group. Every compile and run keeps
the group, a cumulative 58 s inner deadline, a full remaining-case reservation,
bounded streams, exact PID/pgid/sid/startTicks records, and a descendant
terminal/empty proof. Missing cleanup yields an honest `HOLD`, never a pass.

Exit codes: 0 PASS, 1 FAIL, 2 HOLD_CLEANUP_UNCONFIRMED, 3 refused input.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import types

RESEARCH_REL = Path(".trellis/tasks/10-22-offline-ide-completeness/research")
SCRIPT_NAME = "run_java_exercise_probe.py"
PROBE_REL = RESEARCH_REL / "java-exercise-probe"
READINESS_NAME = "readiness.json"
V2_CORRECTIONS = "java-exercise-v2/corrections.json"
INVENTORY = "java-exercise-remaining-contexts-20261024.json"
FROZEN_V1_MANIFEST = "java-exercise-semantic-cases/manifest.json"
PINNED_HELPERS = {
    "run_java_shared_debugger_jdk17.py": "3f8c4f65e49aade88bc8471328b62aafa4ea8ad353745d288a3c82eca9da9a79",
    "run_java_exercises_jdk17.py": "5fbdaa0b2732f2db59cc284544679238e05f6cbfd26ef56dfe1a6aef3875846a",
}
PINNED_JDK17 = Path("/usr/lib/jvm/java-17-openjdk-amd64")
FROZEN_STATUS = "FROZEN_UNRUN"
REFREEZE_STATUS = "SOURCE_REFREEZE_REQUIRED"
INNER_BUDGET_SECONDS = 58.0
CLEANUP_SECONDS = 3.0
CAPTURE_LIMIT = 65536
EXPECTED_POSITIVE = 13
EXPECTED_NEGATIVE = 1
EXPECTED_TOTAL = EXPECTED_POSITIVE + EXPECTED_NEGATIVE


class HoldError(AssertionError):
    """Cleanup could not be confirmed. The result is honest HOLD, not pass."""


class RefuseError(AssertionError):
    """A frozen input is not ready. No Java is launched."""


def digest(data) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


# ---------------------------------------------------------------------------
# Pure checks. Import this module and call them with fake records; no Java runs.
# ---------------------------------------------------------------------------
def readiness_digest(document) -> str:
    body = {key: value for key, value in document.items() if key != "readinessDigest"}
    return digest(canonical(body))


def verify_readiness_digest(document, expected):
    require(isinstance(document, dict), "readiness document missing")
    require(document.get("readinessDigest"), "readiness self-digest missing")
    require(readiness_digest(document) == document["readinessDigest"], "readiness self-digest mismatch")
    require(bool(expected) and document["readinessDigest"] == expected, "frozen readiness digest mismatch")


def verify_readiness_status(readiness):
    require(readiness.get("kind") == "java-exercise-probe-readiness", "readiness kind mismatch")
    status = readiness.get("status")
    require(status in (FROZEN_STATUS, REFREEZE_STATUS), "unknown readiness status " + str(status))
    if status == REFREEZE_STATUS:
        raise RefuseError("readiness is " + REFREEZE_STATUS
                          + "; source refreeze required before any Java launch")
    require(readiness.get("caseCount") == EXPECTED_TOTAL, "readiness case count drift")
    require(readiness.get("positiveCaseCount") == EXPECTED_POSITIVE, "readiness positive count drift")
    require(readiness.get("negativeControlCount") == EXPECTED_NEGATIVE, "readiness negative count drift")


def verify_rejected(rejected, current):
    for relative, values in (rejected or {}).items():
        actual = current.get(relative)
        require(actual is not None, "rejected input path not observed: " + relative)
        require(actual not in values, "refusing superseded input " + relative + " " + actual)


def verify_inputs(bound, current):
    require(isinstance(bound, dict) and bool(bound), "readiness must bind frozen inputs")
    for relative, expected in bound.items():
        actual = (current or {}).get(relative)
        require(actual is not None, "frozen input not observed: " + relative)
        require(actual == expected, "frozen input drift: " + relative)


def require_terminal_exit(record, label):
    require(not record.get("timedOut"), label + " timed out")
    require(record.get("terminal") is True, label + " is not terminal")
    require(isinstance(record.get("exitCode"), int), label + " has no exit code")
    require(record["exitCode"] >= 0, label + " was signalled with " + str(-record["exitCode"]))


def check_java_version(record):
    require_terminal_exit(record, "java -version")
    require(record.get("captureComplete") is True, "java version capture incomplete")
    require(record["exitCode"] == 0, "java -version failed")
    text = record["stdout"] + record["stderr"]
    require(re.search(r'\bversion "17\.', text) is not None, "actual java is not 17")
    return text


def check_javac_version(record):
    require_terminal_exit(record, "javac -version")
    require(record.get("captureComplete") is True, "javac version capture incomplete")
    require(record["exitCode"] == 0, "javac -version failed")
    text = (record["stdout"] + record["stderr"]).strip()
    require(text.startswith("javac 17."), "actual javac is not 17")
    return text


def runtime_contract(case):
    """Map the negative control onto the frozen positive runtime contract."""
    if case["kind"] == "positive-runtime":
        return case
    require(case["kind"] == "negative-runtime", "unexpected runtime case kind")
    require(case.get("runtimeExecutionAllowed") is True, "runtime not allowed for " + case["caseId"])
    adapted = dict(case)
    adapted["kind"] = "positive-runtime"
    return adapted


def validate_runtime_result(case, record, validate_runtime):
    require_terminal_exit(record, case["caseId"] + " runtime")
    return validate_runtime(runtime_contract(case), record)


def validate_cleanup(report):
    if report.get("allOwnedProcessesTerminal") is not True:
        raise HoldError("owned processes are not terminal")
    if report.get("liveGroupWorkersAfterCleanup") != []:
        raise HoldError("live group workers remain after cleanup")
    if report.get("cleanupConfirmed") is not True:
        raise HoldError("cleanup is not confirmed")


def decide_status(report) -> str:
    if report.get("refused"):
        return "REFUSED_INPUT"
    try:
        validate_cleanup(report)
    except HoldError:
        return "HOLD_CLEANUP_UNCONFIRMED"
    if report.get("executionComplete") and report.get("ok"):
        return "PASS"
    return "FAIL"


def verify_case_expected(case):
    require(case["kind"] in ("positive-runtime", "negative-runtime"), "unexpected case kind " + case["caseId"])
    require(isinstance(case["expectedStdout"], str) and case["expectedStdout"].endswith("\n"),
            "expected stdout not newline-terminated " + case["caseId"])
    require(case["expectedCompileExit"] == 0 and case["expectedRuntimeExit"] == 0,
            "unexpected expected exits " + case["caseId"])
    require(case["runtimeExecutionAllowed"] is True, "runtime not allowed " + case["caseId"])


def verify_case_source(case, source_text, exact_replace):
    require(digest(source_text) == case["sourceSha256"], "source hash drift " + case["caseId"])
    if case.get("standalone"):
        require(case["assembly"] == [] and case["originalPrimarySource"] is None,
                "standalone control must have no assembly")
        return
    replay = case["originalPrimarySource"]
    for step in case["assembly"]:
        require(step.get("operation") == "unique-exact-replacement", "unsupported assembly operation")
        replay = exact_replace(replay, step["old"], step["new"])
    require(replay + ("\n" if case.get("appendNewline") else "") == source_text,
            "assembly replay mismatch " + case["caseId"])


def verify_case_task(case, canonical_fn, digest_fn):
    if case.get("standalone"):
        require(case["originalTask"] is None and case["correctedTask"] is None,
                "standalone control must have no task")
        return
    require(digest_fn(canonical_fn(case["originalTask"])) == case["originalTaskSha256"],
            "original task drift " + case["caseId"])
    fields = case.get("originalFieldSha256")
    if fields:
        observed = {}
        for name in ("prompt", "hint", "answer"):
            value = case["originalTask"][name]
            observed[name] = digest_fn(value.encode("utf-8") if isinstance(value, str) else value)
        require(observed == fields, "original field drift " + case["caseId"])
    if case.get("correctedTask") is not None:
        require(digest_fn(canonical_fn(case["correctedTask"])) == case["correctedTaskSha256"],
                "corrected task drift " + case["caseId"])
    else:
        require(case.get("correctedTaskSha256") is None, "stray corrected task hash " + case["caseId"])


def load_helpers(research: Path):
    """Load the frozen runner, then load the frozen debugger helper through it."""
    runner_path = research / "run_java_exercises_jdk17.py"
    runner_data = runner_path.read_bytes()
    require(digest(runner_data) == PINNED_HELPERS["run_java_exercises_jdk17.py"], "frozen runner changed")
    runner = types.ModuleType("_qfli_exercise_probe_runner")
    runner.__file__ = str(runner_path)
    exec(compile(runner_data, str(runner_path), "exec"), runner.__dict__)
    helper_path = research / "run_java_shared_debugger_jdk17.py"
    helper_data = helper_path.read_bytes()
    require(digest(helper_data) == PINNED_HELPERS["run_java_shared_debugger_jdk17.py"], "frozen helper changed")
    supervision = runner.import_verified(helper_path, helper_data, "_qfli_probe_supervision")
    return runner, supervision


def input_snapshot(repo: Path, frozen_digest: str):
    research = repo / RESEARCH_REL
    probe_dir = repo / PROBE_REL
    core = repo.parent / "qfli_studio_core"
    readiness_path = probe_dir / READINESS_NAME
    readiness_bytes = readiness_path.read_bytes()
    readiness = json.loads(readiness_bytes)
    verify_readiness_status(readiness)
    verify_readiness_digest(readiness, frozen_digest)
    runner, supervision = load_helpers(research)
    for name, expected in PINNED_HELPERS.items():
        require(digest((research / name).read_bytes()) == expected, "pinned helper changed: " + name)
        require(readiness["helpers"].get(name) == expected, "readiness helper binding drift: " + name)
    for name in ("run_java_host_window.py", "java_windows_job.py"):
        require(digest((research / name).read_bytes()) == readiness["supervisor"][name],
                "supervisor changed: " + name)

    paths = [readiness_path]
    for name in ("run_java_shared_debugger_jdk17.py", "run_java_exercises_jdk17.py",
                 "run_java_host_window.py", "java_windows_job.py"):
        paths.append(research / name)
    paths.append(research / V2_CORRECTIONS)
    paths.append(research / INVENTORY)
    paths.append(research / FROZEN_V1_MANIFEST)
    for name in readiness["coreFiles"]:
        paths.append(core / name)
        require(digest((core / name).read_bytes()) == readiness["coreFiles"][name],
                "core source drift: " + name)
    require(digest((research / FROZEN_V1_MANIFEST).read_bytes()) == readiness["frozenV1ManifestSha256"],
            "frozen v1 manifest changed")

    current = {
        V2_CORRECTIONS: digest((research / V2_CORRECTIONS).read_bytes()),
        "java-exercise-v2/manifest.json": digest((research / "java-exercise-v2/manifest.json").read_bytes()),
        "java-exercise-batch-a/manifest.json": digest((research / "java-exercise-batch-a/manifest.json").read_bytes()),
        INVENTORY: digest((research / INVENTORY).read_bytes()),
    }
    verify_rejected(readiness.get("rejected"), current)
    verify_inputs(readiness.get("inputs"), current)

    observed = {}
    for batch in readiness["batches"]:
        manifest_path = research / batch["manifest"]
        manifest_bytes = manifest_path.read_bytes()
        require(digest(manifest_bytes) == batch["manifestSha256"], "batch manifest drift: " + batch["name"])
        paths.append(manifest_path)
        observed[batch["manifest"]] = digest(manifest_bytes)
        manifest = json.loads(manifest_bytes)
        require(manifest["executionStatus"] == "UNRUN" and manifest["hostGatePassed"] is False
                and manifest["ohosGatePassed"] is False, "manifest must stay UNRUN: " + batch["name"])
        by_id = {case["caseId"]: case for case in manifest["cases"]}
        by_id.update({control["caseId"]: control for control in manifest.get("negativeControls", [])})
        for case in readiness["cases"] + readiness["negativeControls"]:
            if case["batch"] != batch["name"]:
                continue
            require(case["caseId"] in by_id, "case missing from manifest: " + case["caseId"])
            require(digest(canonical(by_id[case["caseId"]])) == case["manifestCaseSha256"],
                    "manifest case drift: " + case["caseId"])

    for case in readiness["cases"] + readiness["negativeControls"]:
        source_path = research / case["source"]
        source_text = source_path.read_text(encoding="utf-8", newline="")
        paths.append(source_path)
        verify_case_source(case, source_text, runner.exact_replace)
        verify_case_task(case, runner.canonical, runner.digest)
        verify_case_expected(case)

    require(len({str(path.resolve()) for path in paths}) == len(paths), "duplicate input path")
    blobs = {path.resolve(): path.read_bytes() for path in paths}
    return research, core, readiness, paths, blobs, runner, supervision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("report_path", type=Path)
    parser.add_argument("jdk_home", type=Path)
    parser.add_argument("--frozen-readiness-digest", required=True)
    parser.add_argument("--execution-deadline-epoch", type=float)
    args = parser.parse_args()
    repo = args.repo.resolve()
    report_path = args.report_path.resolve()
    jdk_home = args.jdk_home.resolve()
    started = time.monotonic()
    budget = INNER_BUDGET_SECONDS
    if args.execution_deadline_epoch is not None:
        budget = min(budget, args.execution_deadline_epoch - time.time())
    deadline = started + max(0.0, budget)
    report = {
        "kind": "java-exercise-contextual-probe-jdk17",
        "ok": False, "executionComplete": False, "ohosGatePassed": False, "status": "UNRUN",
        "scope": "13 frozen positive exercise cases plus 1 negative control; no OHOS claim",
        "expectedPositiveCases": EXPECTED_POSITIVE, "expectedNegativeControls": EXPECTED_NEGATIVE,
        "expectedCases": EXPECTED_TOTAL,
        "readinessDigest": args.frozen_readiness_digest,
        "checks": {}, "processes": [], "cleanupErrors": [], "captureErrors": [],
        "allOwnedProcessesTerminal": False, "liveGroupWorkersAfterCleanup": None,
        "cleanupConfirmed": False,
        "startedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "executionBudgetSeconds": max(0.0, budget),
        "cases": [],
    }
    processes = []
    source_paths = []
    blobs = {}
    runner = supervision = None
    root = None
    current_case = None
    trusted_group = False
    group = os.getpgrp() if hasattr(os, "getpgrp") else None
    supervisor = os.getppid()
    proc_identity = group_workers = None

    def persist():
        report_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = report_path.with_name(report_path.name + ".part")
        with temporary.open("wb") as stream:
            stream.write((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(report_path)

    def check(name, condition):
        report["checks"][name] = bool(condition)
        require(condition, name)

    def remaining():
        return deadline - time.monotonic()

    def termination(number, _frame):
        report["terminationSignal"] = number
        raise TimeoutError(f"Linux supervisor signal {number}")

    environment = os.environ.copy()
    removed = []
    for name in ["JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "JDK_JAVAC_OPTIONS",
                 "CLASSPATH", "JAVA_OPTS", "JAVAC_OPTS"]:
        if name in environment:
            removed.append(name)
            environment.pop(name)
    environment.update(JAVA_HOME=str(jdk_home), LC_ALL="C.UTF-8", TZ="UTC")
    report["removedAmbientOptionNames"] = removed

    def capture(record):
        if record.get("captureAttempted"):
            require(record.get("captureComplete"), "Prior log capture was incomplete")
            return
        record["captureAttempted"] = True
        for stream in ["stdout", "stderr"]:
            path = Path(record[stream + "Path"])
            require(path.is_file(), "Owned process stream log is missing")
            size = path.stat().st_size
            record[stream + "Bytes"] = size
            with path.open("rb") as handle:
                data = handle.read(CAPTURE_LIMIT + 1)
            record[stream + "Truncated"] = size > CAPTURE_LIMIT
            require(size <= CAPTURE_LIMIT and len(data) == size,
                    "Owned process stream log exceeds cap or changed")
            record[stream + "Sha256"] = digest(data)
            try:
                record[stream] = data.decode("utf-8")
            except UnicodeDecodeError:
                record[stream + "Base64"] = base64.b64encode(data).decode("ascii")
                raise
        record["captureComplete"] = True

    def run(command, label, seconds, cwd):
        require(trusted_group, "JDK launch requires trusted GNU timeout group")
        require(remaining() >= seconds, "Full subprocess budget is unavailable")
        out_path, err_path = [root / "logs" / (label + "." + name + ".bin") for name in ["stdout", "stderr"]]
        with out_path.open("xb") as out, err_path.open("xb") as err:
            process = subprocess.Popen(command, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err, start_new_session=False)
        record = {"label": label, "args": command, "pid": process.pid, "identity": None,
                  "stdoutPath": str(out_path), "stderrPath": str(err_path), "exitCode": None,
                  "terminal": False, "captureComplete": False, "timeoutSeconds": seconds}
        processes.append((process, record))
        report["processes"].append(record)
        record["identity"] = proc_identity(process.pid)
        if record["identity"] is not None:
            require(record["identity"]["processGroup"] == group, "Owned JDK process escaped timeout group")
        else:
            require(process.poll() is not None, "Live process has no Linux creation identity")
        persist()
        try:
            process.wait(timeout=min(seconds, remaining()))
        except subprocess.TimeoutExpired:
            record["timedOut"] = True
            raise
        record.update(exitCode=process.returncode, terminal=True)
        capture(record)
        persist()
        return record

    try:
        check("linuxProcAvailable", sys.platform == "linux" and Path("/proc/self/stat").is_file())
        signal.signal(signal.SIGTERM, termination)
        research, core, readiness, source_paths, blobs, runner, supervision = input_snapshot(
            repo, args.frozen_readiness_digest)
        proc_identity, group_workers = supervision.proc_identity, supervision.group_workers
        check("exactWorktreeProbePath", Path(__file__).resolve() == repo / PROBE_REL / SCRIPT_NAME)
        check("reportDoesNotOverwriteInput", report_path.resolve() not in blobs)
        check("refusesSupersededManifests", True)
        report["repoHead"] = readiness["repoHead"]
        report["coreHead"] = readiness["coreHead"]
        report["readinessDigest"] = readiness["readinessDigest"]
        report["batchManifestSha256"] = {batch["name"]: batch["manifestSha256"] for batch in readiness["batches"]}
        report["sourceSha256Before"] = {str(path): digest(data) for path, data in blobs.items()}
        parent_args = [part.decode("utf-8")
                       for part in Path(f"/proc/{supervisor}/cmdline").read_bytes().split(b"\0") if part]
        parent_exe = Path(f"/proc/{supervisor}/exe").resolve()
        trusted_group = (group == supervisor and parent_exe.name == "timeout" and "--foreground" not in parent_args
                         and "--kill-after=5s" in parent_args and "65s" in parent_args)
        report["supervision"] = {"pid": os.getpid(), "identity": proc_identity(os.getpid()),
            "supervisorPid": supervisor, "supervisorIdentity": proc_identity(supervisor),
            "supervisorArgs": parent_args, "supervisorExecutable": str(parent_exe),
            "processGroup": group, "trustedProcessGroup": trusted_group}
        check("gnuTimeoutOwnsProcessGroup", trusted_group)
        check("configuredJdk17Home", jdk_home == PINNED_JDK17.resolve())
        ordered_cases = readiness["cases"] + readiness["negativeControls"]
        report["cases"] = [
            {"caseId": case["caseId"], "topicId": case["topicId"], "kind": case["kind"],
             "standalone": case["standalone"], "sourceSha256": case["sourceSha256"],
             "originalTaskSha256": case["originalTaskSha256"],
             "correctedTaskSha256": case["correctedTaskSha256"],
             "expectedStdout": case["expectedStdout"], "executionStatus": "UNRUN",
             "actualCompileExit": None, "actualRuntimeExit": None,
             "actualStdout": None, "actualStderr": None}
            for case in ordered_cases]
        require(remaining() >= 2 * runner.VERSION_SECONDS, "Insufficient initial version budget")
        persist()
        root = Path(tempfile.mkdtemp(prefix="qfli_java_exercise_probe17_"))
        (root / "logs").mkdir()
        report["scratchPath"] = str(root)
        java, javac = [str(jdk_home / "bin" / name) for name in ["java", "javac"]]
        report["executables"] = {}
        for name, path in [("java", java), ("javac", javac)]:
            executable = Path(path).resolve(strict=True)
            check(name + "ExecutableInsideConfiguredJdk",
                  executable.is_relative_to(jdk_home) and os.access(executable, os.X_OK))
            report["executables"][name] = {"path": path, "resolvedPath": str(executable),
                                           "sha256": digest(executable.read_bytes())}
        version = run([java, "-version"], "java-version", runner.VERSION_SECONDS, root)
        report["javaVersion"] = check_java_version(version)
        version = run([javac, "-version"], "javac-version", runner.VERSION_SECONDS, root)
        report["javacVersion"] = check_javac_version(version)

        for index, case in enumerate(ordered_cases):
            current_case = report["cases"][index]
            pending = [dict(item, kind="positive-runtime") if item["kind"] == "negative-runtime" else item
                       for item in ordered_cases[index:]]
            try:
                current_case["remainingCumulativeReservationSeconds"] = runner.admit_case(remaining(), pending)
            except TimeoutError:
                current_case["executionStatus"] = "NOT_STARTED_DEADLINE"
                persist()
                raise
            current_case["executionStatus"] = "RUNNING"
            persist()
            case_root = Path(tempfile.mkdtemp(prefix=case["caseId"] + "_", dir=root))
            classes = case_root / "classes"
            classes.mkdir()
            case_tmp = case_root / "tmp"
            case_tmp.mkdir()
            source = case_root / "Main.java"
            payload = blobs[(research / case["source"]).resolve()]
            source.write_bytes(payload)
            require(source.read_bytes() == payload, "Copied fixture source differs")
            current_case["scratchPath"] = str(case_root)
            command = [javac, "-J-Djava.io.tmpdir=" + str(case_tmp), "--release", "17",
                       "-encoding", "UTF-8", "-proc:none", "-d", str(classes)]
            compiler = run([*command, str(source)], case["caseId"] + "-compile",
                           runner.COMPILE_SECONDS, case_root)
            current_case.update(actualCompileExit=compiler["exitCode"],
                                compilerStdout=compiler["stdout"], compilerStderr=compiler["stderr"])
            class_records = []
            for compiled in sorted(classes.rglob("*.class")):
                data = compiled.read_bytes()
                class_records.append({"name": str(compiled.relative_to(classes)), "sha256": digest(data),
                    "magic": data[:4].hex(),
                    "major": int.from_bytes(data[6:8], "big") if len(data) >= 8 else None})
            current_case["classes"] = class_records
            runner.validate_compile(case, compiler, class_records)
            runtime = run([java, "-Dfile.encoding=UTF-8", "-Djava.io.tmpdir=" + str(case_tmp),
                           "-cp", str(classes), "Main"],
                          case["caseId"] + "-run", runner.RUN_SECONDS, case_root)
            current_case.update(actualRuntimeExit=runtime["exitCode"],
                                actualStdout=runtime["stdout"], actualStderr=runtime["stderr"])
            validate_runtime_result(case, runtime, runner.validate_runtime)
            require(source.read_bytes() == payload, "Scratch fixture source was mutated")
            current_case["executionStatus"] = "PASS"
            persist()
        check("all14CasesHaveActualExpectedResults",
              len(report["cases"]) == EXPECTED_TOTAL
              and all(case["executionStatus"] == "PASS" for case in report["cases"]))
        report["executionComplete"] = True
        report["ok"] = True
    except BaseException as error:
        report.update(error=f"{type(error).__name__}: {error}", stack=traceback.format_exc())
        if isinstance(error, RefuseError):
            report["refused"] = True
            report["status"] = "REFUSED_INPUT"
        if current_case is not None and current_case["executionStatus"] == "RUNNING":
            current_case.update(executionStatus="FAIL", error=report["error"])
    finally:
        if sys.platform == "linux":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        cleanup_deadline = time.monotonic() + CLEANUP_SECONDS
        live_after = None
        if not processes and root is None:
            live_after = []
        try:
            for process, record in reversed(processes):
                if process.poll() is None:
                    identity = proc_identity(process.pid)
                    owned = record.get("identity")
                    if identity and owned and identity["startTicks"] == owned["startTicks"]:
                        record["cleanupKilled"] = True
                        process.kill()
                    else:
                        report["cleanupErrors"].append(
                            "Live owned process creation identity could not be confirmed")
            if trusted_group:
                excluded = {os.getpid(), supervisor}
                while time.monotonic() < cleanup_deadline:
                    live_after = group_workers(group, excluded)
                    for identity in live_after:
                        current = proc_identity(identity["pid"])
                        if (current and current["startTicks"] == identity["startTicks"]
                                and current["processGroup"] == group and current["state"] != "Z"):
                            try:
                                os.kill(current["pid"], signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                    if all(process.poll() is not None for process, _ in processes) and not live_after:
                        break
                    time.sleep(0.03)
                live_after = group_workers(group, excluded)
        except BaseException as error:
            report["cleanupErrors"].append(f"Process cleanup: {type(error).__name__}: {error}")
            live_after = None
        for process, record in processes:
            record.update(exitCode=process.poll(), terminal=process.returncode is not None)
            if record["terminal"] and not record.get("captureAttempted"):
                try:
                    capture(record)
                except BaseException as error:
                    report["captureErrors"].append(f"{record['label']}: {type(error).__name__}: {error}")
        report["allOwnedProcessesTerminal"] = all(record["terminal"] for _, record in processes)
        report["liveGroupWorkersAfterCleanup"] = live_after
        if root is not None and report["allOwnedProcessesTerminal"] and live_after == []:
            try:
                shutil.rmtree(root)
            except OSError as error:
                report["cleanupErrors"].append(f"Scratch cleanup: {error}")
        report["cleanupConfirmed"] = (report["allOwnedProcessesTerminal"] and live_after == []
                                      and (root is None or not root.exists()) and not report["cleanupErrors"])
        try:
            if source_paths:
                report["sourceSha256After"] = {str(path): digest(path.read_bytes()) for path in source_paths}
                check("allInputsAndHelpersUnchanged",
                      report.get("sourceSha256Before") == report["sourceSha256After"])
        except BaseException as error:
            report["cleanupErrors"].append(f"Source identity: {type(error).__name__}: {error}")
            report["ok"] = False
        report["pendingCaseIds"] = [case["caseId"] for case in report["cases"]
                                    if case["executionStatus"] != "PASS"]
        report["positiveCasesPassed"] = sum(
            case["executionStatus"] == "PASS" and case.get("kind") == "positive-runtime"
            for case in report["cases"])
        report["negativeControlPassed"] = sum(
            case["executionStatus"] == "PASS" and case.get("kind") == "negative-runtime"
            for case in report["cases"])
        report["ok"] = bool(report["ok"] and report["executionComplete"] and report["cleanupConfirmed"]
                            and not report["cleanupErrors"] and not report["captureErrors"]
                            and not report["pendingCaseIds"])
        report["status"] = decide_status(report)
        report["elapsedSeconds"] = round(time.monotonic() - started, 3)
        persist()
        print(json.dumps({key: report[key] for key in ["kind", "status", "ok", "executionComplete",
              "positiveCasesPassed", "negativeControlPassed", "allOwnedProcessesTerminal",
              "liveGroupWorkersAfterCleanup", "cleanupConfirmed", "elapsedSeconds"]}), flush=True)
    if report["status"] == "REFUSED_INPUT":
        return 3
    if report["status"] == "PASS":
        return 0
    if report["status"] == "HOLD_CLEANUP_UNCONFIRMED":
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
