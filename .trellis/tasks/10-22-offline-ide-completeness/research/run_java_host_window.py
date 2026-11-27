"""One Windows Job-contained validation worker; never publishes final release.

The external coordinator must observe the supervisor tool terminal and all owned
Jobs before final channel handoff. Standalone worker output is pending evidence.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import time

from java_windows_job import WindowsJob


RESEARCH = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path(__file__).resolve().parents[4]
CORE = REPO.parent / "qfli_studio_core"
SDK = pathlib.Path("D:/ProgramFiles/flutter_ohos")
DART = str(SDK / "bin/cache/dart-sdk/bin/dart.exe")
FLUTTER = [DART, "--disable-dart-dev", str(SDK / "bin/cache/flutter_tools.snapshot")]
TEST = [*FLUTTER, "test", "--no-pub", "--concurrency=1", "--reporter=expanded"]
JDK17_PROBE = RESEARCH / "run_java_shared_debugger_jdk17.py"
EXERCISE17_PROBE = RESEARCH / "run_java_exercises_jdk17.py"
EXERCISE17_PROBE_SHA256 = "5fbdaa0b2732f2db59cc284544679238e05f6cbfd26ef56dfe1a6aef3875846a"
JDK17_HOME = "/usr/lib/jvm/java-17-openjdk-amd64"
LINUX_PROBES = {
    "jdk17": (JDK17_PROBE, "java-studio-helper-jdk17"),
    "exercise17": (EXERCISE17_PROBE, "java-contextual-exercises-jdk17"),
}
SUITES = {
    "focused": [(REPO, [*TEST, "test/java_diagnostics_test.dart",
                         "test/java_diagnostics_controller_test.dart",
                         "test/java_debugger_page_test.dart",
                         "test/java_runtime_acceptance_test.dart"])],
    "recovery": [(REPO, [*TEST, "test/java_process_cancellation_test.dart",
                          "test/ohos_jdk_process_test.dart",
                          "test/java_debugger_page_test.dart",
                          "test/java_diagnostics_test.dart",
                          "test/java_diagnostics_controller_test.dart"])],
    "workspace": [(REPO, [*TEST, "test/java_named_workspace_test.dart"])],
    "full": [(REPO, TEST)],
    "debugger": [(REPO, [*TEST, "test/java_studio_debugger_test.dart",
                          "test/java_debugger_test.dart",
                          "test/java_debugger_page_jvm_test.dart"])],
    "content": [(CORE, [*TEST, "test/java_content_test.dart",
                         "test/java_content_render_test.dart"])],
    "analysis": [(REPO, [*FLUTTER, "analyze", "--no-pub", "lib", "test", "tools"])],
    "jdk17": [(REPO, [])],  # Filled with this unique window's report path.
    "exercise17": [(REPO, [])],  # Frozen 14-fixture subset, not all-280/OHOS.
    "integration": [
        (REPO, [*FLUTTER, "analyze", "--no-pub", "lib", "test", "tools"]),
        (REPO, [*TEST, "test/ohos_jdk_process_test.dart", "test/java_named_workspace_test.dart"]),
        (CORE, [*TEST, "test/java_content_test.dart", "test/java_content_render_test.dart"]),
    ],
}


class WindowFailure(RuntimeError):
    pass


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def close_owned_job(job):
    """Verify CloseHandle results; closing an unproven Job never proves cleanup."""
    try:
        terminal = job.snapshot().get("terminalConfirmed") is True
    except BaseException:
        job.close()  # Kernel cleanup request only; retain HOLD on query failure.
        raise
    if not terminal:
        job.close()
        raise WindowFailure("Closed unconfirmed Job as cleanup request; terminal proof still missing")
    for name in ("job", "process"):
        handle = getattr(job, name)
        if handle is not None:
            job.check(job.k.CloseHandle(handle))
            setattr(job, name, None)


def wsl_path(path):
    windows = pathlib.PureWindowsPath(str(path.resolve()))
    if len(windows.drive) != 2 or windows.drive[1] != ":":
        raise WindowFailure(f"Expected a local drive path for WSL: {path}")
    return "/mnt/" + windows.drive[0].lower() + "/" + "/".join(windows.parts[1:])


def identities(suite=None):
    files = set()
    for root in [REPO / "lib", REPO / "test", REPO / "tools", CORE / "lib"]:
        files.update(root.rglob("*.dart"))
    files.update((CORE / "test").glob("java_content*_test.dart"))
    files.update((CORE / "tool/java_content").rglob("*.dart"))
    files.update([CORE / "assets/content/tutorials.json", CORE / "assets/content/examples.json",
                  CORE / "assets/tutorials/java.json"])
    files.update([pathlib.Path(__file__).resolve(), JDK17_PROBE,
                  RESEARCH / "java_windows_job.py"])
    if suite == "exercise17":
        files.update([
            EXERCISE17_PROBE,
            RESEARCH / "prepare_java_exercise_semantic_candidate.py",
            RESEARCH / "java-exercise-semantic-candidate.json",
            RESEARCH / "java-exercise-semantic-candidate.patch",
            RESEARCH / "java-exercise-semantic-corrections-20261024.json",
            RESEARCH / "java-exercise-semantic-cases/manifest.json",
            RESEARCH / "java-exercises-jdk17-readiness-20261024.json",
        ])
        files.update((RESEARCH / "java-exercise-semantic-cases").rglob("Main.java"))
    files.update(path for path in [REPO / "pubspec.yaml", REPO / "pubspec.lock",
                                  REPO / ".dart_tool/package_config.json",
                                  REPO / "analysis_options.yaml",
                                  CORE / "pubspec.yaml", CORE / "pubspec.lock",
                                  CORE / ".dart_tool/package_config.json",
                                  CORE / "analysis_options.yaml"] if path.exists())
    result = {}
    for path in sorted(files):
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        result[str(path.relative_to(REPO.parent))] = digest.hexdigest()
    return result


class HostWindow:
    def __init__(self, args):
        self.args = args
        self.started = time.monotonic()
        self.deadline = self.started + args.deadline_seconds
        run_id = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        self.folder = (pathlib.Path(args.evidence_dir).resolve() if args.evidence_dir
                       else RESEARCH / ("java-" + args.suite + "-" + run_id))
        self.folder.mkdir()
        self.jobs = []
        self.report = {
            "suite": args.suite, "runId": run_id, "grant": args.grant,
            "nextOwner": args.next_owner, "startedUtc": utc_now(),
            "runnerPid": os.getpid(), "deadlineSeconds": args.deadline_seconds,
            "commands": [], "errors": [], "formatRequested": args.format,
            "formatCoreJavaRenderRequested": args.format_core_java_render,
            "expectedFormattedPaths": [], "expectedCoreFormattedPaths": [],
            "validationCommandsStarted": 0,
        }

    def run_command(self, cwd, command, phase):
        if time.monotonic() >= self.deadline:
            raise WindowFailure("Cumulative execution deadline reached before next command")
        index = len(self.report["commands"])
        log = self.folder / f"command-{index}.log"
        error_log = self.folder / f"command-{index}-stderr.log"
        entry = {"phase": phase, "args": command, "cwd": str(cwd),
                 "log": str(log), "stderrLog": str(error_log), "startedUtc": utc_now()}
        entry["linuxWorker"] = phase == "validation" and self.args.suite in LINUX_PROBES
        self.report["commands"].append(entry)
        job = WindowsJob()
        self.jobs.append((entry, job))
        if phase == "validation":
            self.report["validationCommandsStarted"] += 1
        with log.open("xb", buffering=0) as output, error_log.open("xb", buffering=0) as error:
            job.start(command, cwd, output, error)
            print(json.dumps({"phase": phase, "root": job.record, "log": str(log)}), flush=True)
            while True:
                state = job.snapshot()
                entry.update(state)
                if state["terminalConfirmed"]:
                    break
                if time.monotonic() >= self.deadline:
                    entry["deadlineCleanup"] = True
                    raise WindowFailure("Cumulative execution deadline reached; owned Job cleanup required")
                time.sleep(min(0.1, max(0, self.deadline - time.monotonic())))
        entry["finishedUtc"] = utc_now()
        for path in (log, error_log):
            # JSON escaping avoids another host-console UTF-8 decoder failure.
            print(json.dumps({"log": str(path), "tail": path.read_text(
                encoding="utf-8", errors="replace")[-18000:]}), flush=True)
        if entry["exitCode"] != 0:
            raise WindowFailure(f"{phase} exited with {entry['exitCode']}")
        return log

    def format_changed_java(self):
        git = shutil.which("git.exe") or shutil.which("git")
        if not git:
            raise FileNotFoundError("git is required to identify changed/untracked Java Dart files")
        names = set()
        for command in [
            [git, "diff", "--name-only", "--diff-filter=ACMR", "-z", "HEAD", "--"],
            [git, "ls-files", "--others", "--exclude-standard", "-z"],
        ]:
            log = self.run_command(REPO, command, "format-selection")
            names.update(name.decode("utf-8") for name in log.read_bytes().split(b"\0") if name)
        paths = []
        java_root = REPO.resolve()
        for name in sorted(names):
            candidate = REPO / name
            if candidate.suffix.lower() != ".dart" or not candidate.is_file():
                continue
            resolved = candidate.resolve(strict=True)
            if not resolved.is_relative_to(java_root):
                raise WindowFailure(f"Refusing to format a path outside Java: {name}")
            paths.append(candidate)
        self.report["expectedFormattedPaths"] = [path.relative_to(REPO).as_posix() for path in paths]
        if not paths:
            self.report["formatSkippedReason"] = "No changed/untracked Java Dart paths"
            return
        # Absolute paths cannot be interpreted as formatter options. Keep each
        # invocation under the Windows command-line limit; finish all formatting
        # before capturing the validation baseline or launching any validation.
        batch = []
        length = 0
        for path in paths:
            if batch and length + len(str(path)) + 3 > 24000:
                self.run_command(REPO, [DART, "format", *batch], "format")
                batch, length = [], 0
            batch.append(str(path))
            length += len(str(path)) + 3
        if batch:
            self.run_command(REPO, [DART, "format", *batch], "format")

    def format_core_java_render(self):
        if not self.args.format or self.args.suite not in ("integration", "content"):
            raise WindowFailure("Core Java render-test formatting requires --format and integration/content")
        core_root = CORE.resolve(strict=True)
        candidate = CORE / "test/java_content_render_test.dart"
        resolved = candidate.resolve(strict=True)
        if resolved != core_root / "test/java_content_render_test.dart" or not resolved.is_file():
            raise WindowFailure("Refusing to format outside the exact owned core Java render test")
        self.report["expectedCoreFormattedPaths"] = ["test/java_content_render_test.dart"]
        self.run_command(CORE, [DART, "format", str(resolved)], "format-core-java-render")

    def execute(self):
        if self.args.format:
            self.format_changed_java()
        if self.args.format_core_java_render:
            self.format_core_java_render()
        self.report["sourceBefore"] = identities(self.args.suite)
        self.report["validationBaselineUtc"] = utc_now()
        self.report["validationBaselineAfterFormat"] = True
        commands = SUITES[self.args.suite]
        if self.args.suite in LINUX_PROBES:
            probe, kind = LINUX_PROBES[self.args.suite]
            self.report["linuxProbeKind"] = kind
            if self.args.suite == "exercise17":
                self.report["exerciseScope"] = "14 frozen contextual fixtures only; no all-280 exercise or OHOS gate"
                probe_key = str(probe.relative_to(REPO.parent))
                if self.report["sourceBefore"].get(probe_key) != EXERCISE17_PROBE_SHA256:
                    raise WindowFailure("Frozen exercise17 probe SHA256 changed; no worker started")
            remaining = self.deadline - time.monotonic()
            if remaining < 77:
                raise WindowFailure(f"{self.args.suite} needs >=77s remaining for Linux65s+kill5s and startup/cleanup")
            report_path = self.folder / f"{self.args.suite}-report.json"
            self.report["linuxReportPath"] = str(report_path)
            # Reserve the outer cleanup margin even after delayed WSL startup.
            # Each probe separately caps its own execution at 58s, so startup
            # can consume host headroom without reducing that inner budget.
            execution_epoch = time.time() + remaining - 12
            command = [shutil.which("wsl.exe") or "wsl.exe", "-d", "qfli-java-build", "--",
                       "/usr/bin/timeout", "--kill-after=5s", "65s", "/usr/bin/python3",
                       wsl_path(probe), wsl_path(REPO), wsl_path(report_path), JDK17_HOME,
                       "--execution-deadline-epoch", str(execution_epoch)]
            self.report["linuxSupervision"] = {
                "distro": "qfli-java-build", "jdkHome": JDK17_HOME,
                "timeoutSeconds": 65, "killAfterSeconds": 5, "foreground": False,
                "executionDeadlineEpoch": execution_epoch,
            }
            commands = [(REPO, command)]
        for cwd, command in commands:
            try:
                self.run_command(cwd, command, "validation")
            except WindowFailure as error:
                entry = self.report["commands"][-1]
                # Independent integration checks can still yield useful exact
                # evidence after a nonzero terminal command. Never proceed
                # past an unconfirmed Job or the shared execution deadline.
                if (self.args.suite == "integration" and entry.get("terminalConfirmed")
                        and entry.get("exitCode") not in (None, 0)
                        and not entry.get("deadlineCleanup")
                        and time.monotonic() < self.deadline):
                    self.report["errors"].append(str(error))
                    continue
                raise

    def linux_cleanup(self):
        needs_proof = any(entry.get("linuxWorker") and job.record.get("resumed")
                          for entry, job in self.jobs)
        if not needs_proof:
            return True
        try:
            path = pathlib.Path(self.report["linuxReportPath"])
            evidence = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(evidence, dict):
                raise ValueError("Linux worker report must be an object")
            self.report["linuxWorkerReport"] = evidence
            supervision = evidence.get("supervision")
            confirmed = (evidence.get("kind") == LINUX_PROBES[self.args.suite][1]
                         and evidence.get("cleanupConfirmed") is True
                         and evidence.get("allOwnedProcessesTerminal") is True
                         and isinstance(supervision, dict)
                         and supervision.get("trustedProcessGroup") is True
                         and evidence.get("liveGroupWorkersAfterCleanup") == [])
            if not confirmed:
                self.report["errors"].append("Linux worker cleanup unconfirmed; HOLD, no handoff")
            completed = evidence.get("ok") is True
            if self.args.suite == "exercise17":
                cases, checks = evidence.get("cases"), evidence.get("checks")
                completed = (completed and evidence.get("executionComplete") is True
                             and evidence.get("expectedCases") == 14
                             and evidence.get("expectedPositiveCases") == 13
                             and evidence.get("expectedCompileNegativeCases") == 1
                             and evidence.get("positiveCasesPassed") == 13
                             and evidence.get("compileNegativeCasesPassed") == 1
                             and evidence.get("pendingCaseIds") == []
                             and evidence.get("cleanupErrors") == []
                             and evidence.get("captureErrors") == []
                             and isinstance(cases, list) and len(cases) == 14
                             and all(isinstance(case, dict) and case.get("executionStatus") == "PASS"
                                     for case in cases)
                             and isinstance(checks, dict)
                             and checks.get("all14CasesHaveActualExpectedResults") is True
                             and checks.get("allInputsAndHelpersUnchanged") is True
                             and bool(evidence.get("sourceSha256Before"))
                             and evidence.get("sourceSha256Before") == evidence.get("sourceSha256After"))
            if not completed:
                self.report["errors"].append(f"Actual {self.args.suite} probe failed/incomplete; see linuxWorkerReport")
            return confirmed
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.report["errors"].append(f"Linux cleanup evidence missing/invalid: {error}; HOLD")
            return False

    def job_states(self):
        states = []
        for entry, job in self.jobs:
            try:
                state = job.snapshot()
            except BaseException as error:
                state = dict(job.record, terminalConfirmed=False,
                             queryError=f"{type(error).__name__}: {error}")
            entry.update(state)
            states.append(state)
        return states

    def write_report(self):
        path = self.folder / "report.json"
        try:
            path.write_text(json.dumps(self.report, indent=2) + "\n", encoding="utf-8")
        except OSError as error:
            self.report["errors"].append(f"Report write: {error}")
            self.report["passed"] = False
        return path

    def finish(self):
        cleanup_deadline = min(self.deadline + 8, time.monotonic() + 6)
        for entry, job in reversed(self.jobs):
            try:
                needs_cleanup = not job.empty()
            except BaseException as error:
                needs_cleanup = True
                self.report["errors"].append(f"Cleanup query: {type(error).__name__}: {error}")
            if needs_cleanup:
                entry["forcedJobCleanup"] = True
                try:
                    job.terminate()
                except BaseException as error:
                    self.report["errors"].append(f"Owned Job terminate: {type(error).__name__}: {error}")
        while time.monotonic() < cleanup_deadline:
            if all(state.get("terminalConfirmed") for state in self.job_states()):
                break
            time.sleep(0.05)
        states = self.job_states()
        windows_terminal = all(state.get("terminalConfirmed") for state in states)
        linux_terminal = self.linux_cleanup()
        terminal = windows_terminal and linux_terminal
        self.report.update(
            processes=states, allObservedProcessesTerminal=terminal,
            windowsJobsTerminal=windows_terminal, linuxCleanupConfirmed=linux_terminal,
            rootIdentitiesConfirmed=all(state.get("rootIdentityVerified") for state in states),
            jobActiveProcesses0=all(state.get("jobActiveProcesses") == 0 for state in states),
            status="WORKERS_TERMINAL_PENDING_OUTER" if terminal else "HOLD/UNRELEASED",
            outerTerminalClaimed=False, finalReleasePublished=False,
            reportPath=str(self.folder / "report.json"), handlesClosed=False)
        handles_closed = True
        for _, job in self.jobs:
            try:
                close_owned_job(job)
            except BaseException as error:
                handles_closed = False
                self.report["errors"].append(f"Owned handle close: {type(error).__name__}: {error}")
        self.report["handlesClosed"] = handles_closed
        try:
            self.report["sourceAfter"] = identities(self.args.suite)
            before, after = self.report.get("sourceBefore", {}), self.report["sourceAfter"]
            self.report["sourceDrift"] = [
                path for path in sorted(before.keys() | after.keys())
                if before.get(path) != after.get(path)]
        except BaseException as error:
            self.report["errors"].append(f"Source identity: {type(error).__name__}: {error}")
            self.report["sourceDrift"] = None
        self.report["elapsedSeconds"] = round(time.monotonic() - self.started, 3)
        self.report["passed"] = bool(
            terminal and not self.report["errors"] and not self.report["sourceDrift"]
            and self.report.get("validationBaselineAfterFormat")
            and self.report["validationCommandsStarted"] == len(SUITES[self.args.suite])
            and all(command.get("exitCode") == 0 and not command.get("deadlineCleanup")
                    and not command.get("forcedJobCleanup") for command in self.report["commands"]))
        self.write_report()
        # This worker cannot observe its own terminal state. In particular it
        # must never send a RELEASE while either it or an enclosing observer
        # is alive. The outer supervisor owns the real retained worker handle.
        print(json.dumps({key: self.report.get(key) for key in (
            "status", "passed", "elapsedSeconds", "allObservedProcessesTerminal",
            "rootIdentitiesConfirmed", "jobActiveProcesses0", "sourceDrift",
            "handlesClosed", "reportPath", "outerTerminalClaimed",
            "finalReleasePublished")}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=sorted(SUITES))
    parser.add_argument("--grant", required=True, help="Current explicit named host grant")
    parser.add_argument("--next-owner", required=True)
    parser.add_argument("--evidence-dir", help="New directory beneath this research root")
    parser.add_argument("--format", action="store_true",
                        help="First format only changed/untracked Java Dart paths")
    parser.add_argument("--format-core-java-render", action="store_true",
                        help="With --format and integration/content only, also format the exact owned core Java render test")
    parser.add_argument("--deadline-seconds", type=float, default=96,
                        help="Execution deadline: default/max 96s; full alone permits up to 220s "
                             "with a separately explicit grant covering execution and release")
    args = parser.parse_args()
    deadline_limit = 220 if args.suite == "full" else 96
    if (not args.grant.strip() or not args.next_owner.strip()
            or not 0 < args.deadline_seconds <= deadline_limit):
        parser.error(f"Nonempty grant/next owner and {args.suite} deadline in (0, {deadline_limit}] required")
    if args.format_core_java_render and (not args.format or args.suite not in ("integration", "content")):
        parser.error("--format-core-java-render requires --format and integration/content")
    if args.evidence_dir:
        evidence = pathlib.Path(args.evidence_dir).resolve()
        if not evidence.is_relative_to(RESEARCH) or evidence == RESEARCH or evidence.exists():
            parser.error("--evidence-dir must be a new child directory of this research root")
    window = HostWindow(args)
    try:
        window.execute()
    except BaseException as error:
        window.report["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        window.finish()
    return 0 if window.report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
