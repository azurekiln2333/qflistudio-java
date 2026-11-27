"""Run the frozen 14 contextual exercise fixtures on actual Linux Java 17.

Only the host coordinator may execute this probe, after an explicit host grant:
timeout --kill-after=5s 65s python3 <this> <repo> <report> <jdk>
    [--execution-deadline-epoch EPOCH]

GNU timeout must own the process group (never --foreground). This probe uses
an inner 58-second cumulative execution deadline and a three-second cleanup
path. It reads the un-applied semantic candidate and current core originals;
it never applies the patch, writes product sources, or invokes a device.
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
SCRIPT_NAME = "run_java_exercises_jdk17.py"
BASE_HEAD = "2f9039a3ba95449679b17257b0313c1ee3644a2c"
TOPICS = [107, 112, 115, 130, 152, 161, 187, 207, 220, 252, 273, 276, 277]
CASE_IDS = [f"java-exercise-{n:03}" for n in TOPICS]
CASE_IDS.insert(CASE_IDS.index("java-exercise-252") + 1, "java-exercise-252-missing-return")
PINNED = {
    "run_java_shared_debugger_jdk17.py": "3f8c4f65e49aade88bc8471328b62aafa4ea8ad353745d288a3c82eca9da9a79",
    "prepare_java_exercise_semantic_candidate.py": "dbdf533cd555f2b759db9226d77e1889109dd96a80867baae22334b5d43dac2b",
    "java-exercise-semantic-candidate.json": "a2eebe5665598019ac4899e8f6b683844d484c50824792d017114d07e829316c",
    "java-exercise-semantic-candidate.patch": "63fbb3c7dced8d2f4fe1a84b93ac5cadb2f705bbefa1b752b3ae45620ede0931",
    "java-exercise-semantic-corrections-20261024.json": "c6bbf26b2b8ebe04feff8f16911db88e644d9d6879c3e6ba9e30cdeb2af75c57",
    "java-exercise-semantic-cases/manifest.json": "9a4933f43ca756709ab32668bfb6ac8aa107ab2404e623de1dbd28d323eaf270",
}
CORE_INPUTS = [
    "assets/content/tutorials.json", "assets/tutorials/java.json", "assets/content/examples.json",
    "tool/java_content/java_topics_collections.dart", "tool/java_content/java_topics_io_time.dart",
    "tool/java_content/java_topics_language.dart",
]
COMPILE_SECONDS = 2.5
RUN_SECONDS = 1.0
VERSION_SECONDS = 3.0
CAPTURE_LIMIT = 65536


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def exact_replace(source, old, new):
    require(bool(old) and source.count(old) == 1, "Missing or repeated fixture assembly anchor")
    return source.replace(old, new, 1)


def import_verified(path, data, name):
    """Reuse exact helper bytes, without import caches or writing __pycache__."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), "exec"), module.__dict__)
    return module


def case_budget(case):
    return COMPILE_SECONDS + (RUN_SECONDS if case["kind"] == "positive-runtime" else 0)


def admit_case(remaining_seconds, pending_cases):
    required = sum(case_budget(case) for case in pending_cases)
    if remaining_seconds < required:
        raise TimeoutError(f"Insufficient cumulative deadline: {remaining_seconds:.3f}s left, {required:.3f}s reserved")
    return required


def validate_compile(case, process, classes):
    require(process["captureComplete"], "Missing or incomplete compiler logs")
    require(isinstance(process["stdout"], str) and isinstance(process["stderr"], str), "Missing compiler stream")
    if case["kind"] == "expected-compile-rejection":
        require(isinstance(process["exitCode"], int) and process["exitCode"] > 0,
                "Missing-return fixture compiled, was signalled, or has no result")
        diagnostic = process["stdout"] + process["stderr"]
        require(bool(diagnostic.strip()) and "compiler.err.missing.ret.stmt" in diagnostic,
                "Expected missing-return compiler code absent")
        return
    require(process["exitCode"] == 0, "Positive fixture compiler failed or has no result")
    require(bool(classes) and any(item["name"] == "Main.class" for item in classes), "Successful compile produced no Main.class")
    require(all(item["magic"] == "cafebabe" and item["major"] == 61 for item in classes), "Fixture class is not Java 17 major 61")


def validate_runtime(case, process):
    require(case["kind"] == "positive-runtime" and case["runtimeExecutionAllowed"], "Compile-negative case must not execute")
    require(process["captureComplete"] and process["exitCode"] == 0, "Runtime failed, incomplete, or missing")
    require(isinstance(process["stdout"], str) and isinstance(process["stderr"], str), "Missing runtime stream")
    require(bool(case["expectedStdout"]), "Fixture has no positive expected output")
    # Do not strip final newlines, spaces, or extra output. Only platform CRLF
    # normalization is permitted by the frozen fixture manifest.
    require(process["stdout"].replace("\r\n", "\n") == case["expectedStdout"], "Exact fixture stdout mismatch")
    require(process["stderr"] == "", "Unexpected runtime stderr")


def input_snapshot(repo):
    research = repo / RESEARCH_REL
    core = repo.parent / "qfli_studio_core"
    manifest_path = research / "java-exercise-semantic-cases/manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    require(digest(manifest_bytes) == PINNED["java-exercise-semantic-cases/manifest.json"], "Frozen fixture manifest changed")
    manifest = json.loads(manifest_bytes)
    require([case["caseId"] for case in manifest["cases"]] == CASE_IDS, "Fixed 14-case inventory/order changed")
    paths = [research / SCRIPT_NAME, *[research / name for name in PINNED], *[core / name for name in CORE_INPUTS]]
    fixture_root = (research / "java-exercise-semantic-cases").resolve(strict=True)
    for case in manifest["cases"]:
        path = (research / case["source"]).resolve(strict=True)
        require(path.is_relative_to(fixture_root) and path.name == "Main.java", "Fixture source escapes owned fixture directory")
        paths.append(path)
    require(len(set(paths)) == len(paths), "Duplicate source identity path")
    blobs = {path: path.read_bytes() for path in paths}
    for name, expected in PINNED.items():
        require(digest(blobs[research / name]) == expected, "Pinned input changed: " + name)
    return research, core, paths, blobs


def validate_inputs(repo, research, core, blobs):
    candidate = json.loads(blobs[research / "java-exercise-semantic-candidate.json"])
    corrections = json.loads(blobs[research / "java-exercise-semantic-corrections-20261024.json"])
    manifest = json.loads(blobs[research / "java-exercise-semantic-cases/manifest.json"])
    require(candidate["baseHead"] == corrections["baseHead"] == manifest["baseHead"] == BASE_HEAD, "Candidate base identity mismatch")
    require(candidate["reviewOnly"] and corrections["status"] == "REVIEW_ONLY_UNRUN", "Candidate publication status changed")
    for field, key in [("patchSha256", "java-exercise-semantic-candidate.patch"),
                       ("correctionsSha256", "java-exercise-semantic-corrections-20261024.json"),
                       ("fixtureManifestSha256", "java-exercise-semantic-cases/manifest.json")]:
        require(candidate[field] == digest(blobs[research / key]), "Candidate artifact cross-binding mismatch")
    preparer = import_verified(research / "prepare_java_exercise_semantic_candidate.py",
                              blobs[research / "prepare_java_exercise_semantic_candidate.py"], "_qfli_exercise_preparer")
    legacy = preparer.lessons(json.loads(blobs[core / "assets/tutorials/java.json"]), True)
    aggregate = preparer.lessons(json.loads(blobs[core / "assets/content/tutorials.json"]), False)
    require(all(legacy[n]["tasks"] == aggregate[n]["tasks"] for n in range(1, 281)), "Current 280 exercise mirrors differ")
    rows = {int(row["topicId"].rsplit("-", 1)[1]): row for row in corrections["corrections"]}
    require(sorted(rows) == TOPICS and len(corrections["corrections"]) == 13, "Correction inventory changed")
    current_states = {}
    for topic, row in rows.items():
        require(digest(canonical(row["originalTask"])) == row["originalTaskSha256"], "Original task binding invalid")
        require(digest(canonical(row["correctedTask"])) == row["correctedTaskSha256"], "Corrected task binding invalid")
        expected_current = row["correctedTask"] if topic in [107, 161] else row["originalTask"]
        require(legacy[topic]["tasks"][0] == expected_current, "Current task is not the frozen pre-application state")
        current_states[row["topicId"]] = "prior-correction-present" if topic in [107, 161] else "semantic-candidate-unapplied"
        for document in [legacy, aggregate]:
            source = document[topic]
            require(digest(source["code"].encode("utf-8")) == row["originalPrimarySourceSha256"], "Current primary program changed")
            require(digest(source["output"].encode("utf-8")) == row["originalOutputSha256"], "Current primary output changed")
            require(digest(canonical(source["inputFixtures"])) == row["originalFixturesSha256"], "Current primary fixtures changed")
        author = blobs[core / row["authorFile"]].decode("utf-8")
        for field in ["prompt", "hint", "answer"]:
            require(preparer.dart_field(author, topic, field)[2] == expected_current[field], "Current authored field differs from asset")
        for field, change in row["changedFields"].items():
            require(change["old"] == row["originalTask"][field] and change["new"] == row["correctedTask"][field], "Correction field values disagree")
            require(digest(change["old"].encode("utf-8")) == change["oldSha256"] and
                    digest(change["new"].encode("utf-8")) == change["newSha256"], "Correction scalar hash invalid")
    cases = manifest["cases"]
    require(manifest["expectedPositiveCases"] == 13 and manifest["expectedCompileNegativeCases"] == 1, "Manifest case totals changed")
    require(manifest["executionStatus"] == "UNRUN" and not manifest["hostGatePassed"] and not manifest["ohosGatePassed"], "Fixture manifest must remain an unexecuted source artifact")
    for case in cases:
        topic = int(case["topicId"].rsplit("-", 1)[1])
        row = rows[topic]
        require(case["executionStatus"] == "UNRUN", "Source fixture has an unexpected execution attestation")
        require(case["originalPrimarySourceSha256"] == row["originalPrimarySourceSha256"] and
                case["originalTaskSha256"] == row["originalTaskSha256"] and
                case["correctedTaskSha256"] == row["correctedTaskSha256"], "Fixture/task binding mismatch")
        require(case["correctedFieldSha256"] == {key: digest(value.encode("utf-8")) for key, value in row["correctedTask"].items()}, "Fixture corrected-field hashes invalid")
        replay = legacy[topic]["code"]
        require(bool(case["assembly"]) and bool(case["assertions"]), "Missing explicit fixture assembly/assertions")
        for step in case["assembly"]:
            require(step["operation"] == "unique-exact-replacement", "Unsupported assembly operation")
            replay = exact_replace(replay, step["old"], step["new"])
        payload = blobs[(research / case["source"]).resolve()]
        require(digest(payload) == case["sourceSha256"] and payload == (replay + "\n").encode("utf-8"), "Fixture source hash or exact assembly mismatch")
        if case["kind"] == "positive-runtime":
            require(case["expectedCompileExit"] == case["expectedRuntimeExit"] == 0 and case["runtimeExecutionAllowed"], "Positive result contract changed")
            require(isinstance(case["expectedStdout"], str) and bool(case["expectedStdout"]), "Missing positive expected stdout")
        else:
            require(case["caseId"] == "java-exercise-252-missing-return" and case["kind"] == "expected-compile-rejection", "Unknown compile-negative case")
            require(case["expectedCompileExit"] == "nonzero" and case["expectedCompilerCode"] == "compiler.err.missing.ret.stmt"
                    and case["expectedRuntimeExit"] is None and not case["runtimeExecutionAllowed"], "Compile-negative result contract changed")
    require(sum(case["kind"] == "positive-runtime" for case in cases) == 13, "Positive inventory incomplete")
    return cases, current_states


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("report_path", type=Path)
    parser.add_argument("jdk_home", type=Path)
    parser.add_argument("--execution-deadline-epoch", type=float)
    args = parser.parse_args()
    repo, report_path, jdk_home = args.repo.resolve(), args.report_path.resolve(), args.jdk_home.resolve()
    started = time.monotonic()
    budget = 58.0
    if args.execution_deadline_epoch is not None:
        budget = min(budget, args.execution_deadline_epoch - time.time())
    deadline = started + max(0.0, budget)
    report = {"kind": "java-contextual-exercises-jdk17", "ok": False, "executionComplete": False,
              "ohosGatePassed": False, "scope": "14 frozen contextual exercise fixtures; no all-280 exercise or OHOS claim",
              "candidateBaseHead": BASE_HEAD, "expectedCases": 14, "expectedPositiveCases": 13,
              "expectedCompileNegativeCases": 1, "checks": {}, "processes": [], "cleanupErrors": [],
              "captureErrors": [], "allOwnedProcessesTerminal": False, "liveGroupWorkersAfterCleanup": None,
              "cleanupConfirmed": False, "startedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "executionBudgetSeconds": max(0.0, budget), "cases": [
                  {"caseId": case_id, "executionStatus": "UNRUN", "actualCompileExit": None,
                   "actualRuntimeExit": None, "actualStdout": None, "actualStderr": None} for case_id in CASE_IDS]}
    processes = []
    source_paths = []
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
    for name in ["JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "JDK_JAVAC_OPTIONS", "CLASSPATH", "JAVA_OPTS", "JAVAC_OPTS"]:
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
            require(size <= CAPTURE_LIMIT and len(data) == size, "Owned process stream log exceeds cap or changed")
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
        research, core, source_paths, blobs = input_snapshot(repo)
        check("exactWorktreeProbePath", Path(__file__).resolve() == research / SCRIPT_NAME)
        check("reportDoesNotOverwriteInput", report_path not in source_paths)
        report["sourceSha256Before"] = {str(path): digest(data) for path, data in blobs.items()}
        supervision = import_verified(research / "run_java_shared_debugger_jdk17.py",
                                      blobs[research / "run_java_shared_debugger_jdk17.py"], "_qfli_jdk17_supervision")
        proc_identity, group_workers = supervision.proc_identity, supervision.group_workers
        parent_args = [part.decode("utf-8") for part in Path(f"/proc/{supervisor}/cmdline").read_bytes().split(b"\0") if part]
        parent_exe = Path(f"/proc/{supervisor}/exe").resolve()
        trusted_group = (group == supervisor and parent_exe.name == "timeout" and "--foreground" not in parent_args
                         and "--kill-after=5s" in parent_args and "65s" in parent_args)
        report["supervision"] = {"pid": os.getpid(), "identity": proc_identity(os.getpid()),
            "supervisorPid": supervisor, "supervisorIdentity": proc_identity(supervisor),
            "supervisorArgs": parent_args, "supervisorExecutable": str(parent_exe),
            "processGroup": group, "trustedProcessGroup": trusted_group}
        check("gnuTimeoutOwnsProcessGroup", trusted_group)
        check("configuredJdk17Home", jdk_home == Path("/usr/lib/jvm/java-17-openjdk-amd64").resolve())
        cases, states = validate_inputs(repo, research, core, blobs)
        report["currentTaskStates"] = states
        check("frozenCandidateAndCurrentOriginalsBound", True)
        report["cumulativeCaseBudgetSeconds"] = sum(case_budget(case) for case in cases)
        require(remaining() >= 2 * VERSION_SECONDS + report["cumulativeCaseBudgetSeconds"], "Insufficient initial cumulative version-and-case budget")
        persist()
        root = Path(tempfile.mkdtemp(prefix="qfli_java_exercises17_"))
        (root / "logs").mkdir()
        report["scratchPath"] = str(root)
        java, javac = [str(jdk_home / "bin" / name) for name in ["java", "javac"]]
        report["executables"] = {}
        for name, path in [("java", java), ("javac", javac)]:
            executable = Path(path).resolve(strict=True)
            check(name + "ExecutableInsideConfiguredJdk", executable.is_relative_to(jdk_home) and os.access(executable, os.X_OK))
            report["executables"][name] = {"path": path, "resolvedPath": str(executable), "sha256": digest(executable.read_bytes())}
        version = run([java, "-version"], "java-version", VERSION_SECONDS, root)
        report["javaVersion"] = version["stdout"] + version["stderr"]
        check("actualJava17", version["exitCode"] == 0 and re.search(r'\bversion "17\.', report["javaVersion"]) is not None)
        version = run([javac, "-version"], "javac-version", VERSION_SECONDS, root)
        report["javacVersion"] = version["stdout"] + version["stderr"]
        check("actualJavac17", version["exitCode"] == 0 and report["javacVersion"].strip().startswith("javac 17."))
        for index, case in enumerate(cases):
            current_case = report["cases"][index]
            current_case.update(topicId=case["topicId"], kind=case["kind"], sourceSha256=case["sourceSha256"],
                originalPrimarySourceSha256=case["originalPrimarySourceSha256"],
                originalTaskSha256=case["originalTaskSha256"], correctedTaskSha256=case["correctedTaskSha256"],
                correctedFieldSha256=case["correctedFieldSha256"], expectedStdout=case["expectedStdout"])
            try:
                current_case["remainingCumulativeReservationSeconds"] = admit_case(remaining(), cases[index:])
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
            if case["kind"] == "expected-compile-rejection":
                command.append("-XDrawDiagnostics")
            compiler = run([*command, str(source)], case["caseId"] + "-compile", COMPILE_SECONDS, case_root)
            current_case.update(actualCompileExit=compiler["exitCode"], compilerStdout=compiler["stdout"], compilerStderr=compiler["stderr"])
            class_records = []
            for compiled in sorted(classes.rglob("*.class")):
                data = compiled.read_bytes()
                class_records.append({"name": str(compiled.relative_to(classes)), "sha256": digest(data),
                    "magic": data[:4].hex(), "major": int.from_bytes(data[6:8], "big") if len(data) >= 8 else None})
            current_case["classes"] = class_records
            validate_compile(case, compiler, class_records)
            if case["kind"] == "positive-runtime":
                runtime = run([java, "-Dfile.encoding=UTF-8", "-Djava.io.tmpdir=" + str(case_tmp),
                               "-cp", str(classes), "Main"],
                              case["caseId"] + "-run", RUN_SECONDS, case_root)
                current_case.update(actualRuntimeExit=runtime["exitCode"], actualStdout=runtime["stdout"], actualStderr=runtime["stderr"])
                validate_runtime(case, runtime)
            else:
                current_case["runtimeNotExecutedReason"] = "Expected compiler rejection; runtime is prohibited"
            require(source.read_bytes() == payload, "Scratch fixture source was mutated")
            current_case["executionStatus"] = "PASS"
            persist()
        check("all14CasesHaveActualExpectedResults", len(report["cases"]) == 14 and all(case["executionStatus"] == "PASS" for case in report["cases"]))
        report["executionComplete"] = True
        report["ok"] = True
    except BaseException as error:
        report.update(error=f"{type(error).__name__}: {error}", stack=traceback.format_exc())
        if current_case is not None and current_case["executionStatus"] == "RUNNING":
            current_case.update(executionStatus="FAIL", error=report["error"])
    finally:
        if sys.platform == "linux":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        cleanup_deadline = time.monotonic() + 3.0
        live_after = None
        try:
            for process, record in reversed(processes):
                if process.poll() is None:
                    identity = proc_identity(process.pid)
                    owned = record.get("identity")
                    if identity and owned and identity["startTicks"] == owned["startTicks"]:
                        record["cleanupKilled"] = True
                        process.kill()
                    else:
                        report["cleanupErrors"].append("Live owned process creation identity could not be confirmed")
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
            report["sourceSha256After"] = {str(path): digest(path.read_bytes()) for path in source_paths}
            check("allInputsAndHelpersUnchanged", bool(source_paths) and report.get("sourceSha256Before") == report["sourceSha256After"])
        except BaseException as error:
            report["cleanupErrors"].append(f"Source identity: {type(error).__name__}: {error}")
            report["ok"] = False
        report["pendingCaseIds"] = [case["caseId"] for case in report["cases"] if case["executionStatus"] != "PASS"]
        report["positiveCasesPassed"] = sum(case["executionStatus"] == "PASS" and case.get("kind") == "positive-runtime" for case in report["cases"])
        report["compileNegativeCasesPassed"] = sum(case["executionStatus"] == "PASS" and case.get("kind") == "expected-compile-rejection" for case in report["cases"])
        report["ok"] = bool(report["ok"] and report["executionComplete"] and report["cleanupConfirmed"]
                            and not report["cleanupErrors"] and not report["captureErrors"] and not report["pendingCaseIds"])
        report["elapsedSeconds"] = round(time.monotonic() - started, 3)
        persist()
        print(json.dumps({key: report[key] for key in ["kind", "ok", "executionComplete", "positiveCasesPassed",
              "compileNegativeCasesPassed", "allOwnedProcessesTerminal", "liveGroupWorkersAfterCleanup", "cleanupConfirmed", "elapsedSeconds"]}), flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
