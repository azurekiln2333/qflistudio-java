"""Probe the exact worktree helper with actual WSL OpenJDK17, never a device.

Run only through the bounded host runner, which invokes GNU timeout WITHOUT
--foreground: timeout --kill-after=5s 65s python3 <this> <repo> <report> <jdk>.
No child creates a new session/process group; the timeout group owns descendants.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import os
import pathlib
import queue
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import traceback


def digest(data):
    return hashlib.sha256(data).hexdigest()


def enc(value):
    return base64.b64encode(value.encode("utf-8")).decode("ascii")


def dec(value):
    return base64.b64decode(value).decode("utf-8")


def proc_identity(pid):
    try:
        raw = pathlib.Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    except (FileNotFoundError, ProcessLookupError):
        return None
    fields = raw[raw.rfind(") ") + 2:].split()
    return {"pid": pid, "state": fields[0], "parentPid": int(fields[1]),
            "processGroup": int(fields[2]), "session": int(fields[3]),
            "startTicks": fields[19]}


def group_workers(group, excluded):
    workers = []
    for entry in pathlib.Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) in excluded:
            continue
        identity = proc_identity(int(entry.name))
        if identity and identity["processGroup"] == group and identity["state"] != "Z":
            workers.append(identity)
    return sorted(workers, key=lambda item: item["pid"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=pathlib.Path)
    parser.add_argument("report_path", type=pathlib.Path)
    parser.add_argument("jdk_home", type=pathlib.Path)
    parser.add_argument("--execution-deadline-epoch", type=float)
    args = parser.parse_args()
    repo, report_path, jdk_home = args.repo.resolve(), args.report_path.resolve(), args.jdk_home.resolve()
    started = time.monotonic()
    budget = 58.0
    if args.execution_deadline_epoch is not None:
        budget = min(budget, args.execution_deadline_epoch - time.time())
    deadline = started + max(0, budget)
    report = {"kind": "java-studio-helper-jdk17", "ok": False, "checks": {},
              "events": [], "processes": [], "cleanupErrors": [],
              "startedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "executionBudgetSeconds": max(0, budget)}
    processes, readers = [], []
    root = None
    group = os.getpgrp()
    supervisor = os.getppid()
    trusted_group = False
    source_paths = [repo / "lib/java_debugger.dart", repo / "tools/java_studio_debug_smoke.dart",
                    pathlib.Path(__file__).resolve()]

    def check(name, condition):
        report["checks"][name] = bool(condition)
        if not condition:
            raise AssertionError(name)

    def remaining(limit):
        value = min(limit, deadline - time.monotonic())
        if value <= 0:
            raise TimeoutError("JDK17 execution deadline reached")
        return value

    def terminate_signal(number, _frame):
        report["terminationSignal"] = number
        raise TimeoutError(f"Linux supervisor signal {number}")

    signal.signal(signal.SIGTERM, terminate_signal)
    environment = os.environ.copy()
    removed = []
    for name in ["JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "JDK_JAVAC_OPTIONS", "CLASSPATH"]:
        if name in environment:
            removed.append(name)
            environment.pop(name)
    environment.update(JAVA_HOME=str(jdk_home), LC_ALL="C.UTF-8", TZ="UTC")
    report["removedAmbientOptionNames"] = removed

    def start(command, label):
        remaining(58)
        process = subprocess.Popen(command, cwd=root, env=environment,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=False)
        record = {"label": label, "args": command, "pid": process.pid}
        processes.append((process, record))
        report["processes"].append(record)
        record["identity"] = proc_identity(process.pid)
        if record["identity"] and record["identity"]["processGroup"] != group:
            raise RuntimeError("Owned JDK process escaped the GNU timeout process group")
        return process

    def run(command, label, seconds):
        process = start(command, label)
        try:
            output, error = process.communicate(timeout=remaining(seconds))
        except subprocess.TimeoutExpired:
            process.kill()
            # Retain ownership in processes even if this short reap also fails.
            process.wait(timeout=1)
            raise
        report["processes"][-1].update(stdoutSha256=digest(output), stderrSha256=digest(error))
        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, command, output=output, stderr=error)
        return output.decode("utf-8", "replace"), error.decode("utf-8", "replace")

    try:
        parent_args = pathlib.Path(f"/proc/{supervisor}/cmdline").read_bytes().split(b"\0")
        parent_args = [part.decode("utf-8", "replace") for part in parent_args if part]
        parent_exe = pathlib.Path(f"/proc/{supervisor}/exe").resolve()
        trusted_group = (group == supervisor and parent_exe.name == "timeout"
                         and "--foreground" not in parent_args
                         and "--kill-after=5s" in parent_args and "65s" in parent_args)
        report["supervision"] = {"pid": os.getpid(), "identity": proc_identity(os.getpid()),
                                 "supervisorPid": supervisor, "supervisorArgs": parent_args,
                                 "supervisorExecutable": str(parent_exe), "processGroup": group,
                                 "trustedProcessGroup": trusted_group}
        check("gnuTimeoutOwnsProcessGroup", trusted_group)
        check("configuredJdk17Home", jdk_home == pathlib.Path("/usr/lib/jvm/java-17-openjdk-amd64").resolve())
        remaining(58)
        source_bytes = {str(path): path.read_bytes() for path in source_paths}
        report["sourceSha256Before"] = {path: digest(data) for path, data in source_bytes.items()}
        source = source_bytes[str(source_paths[0])].decode("utf-8")
        helper = source.split("const _jdiHelper = r'''", 1)[1].rsplit("''';", 1)[0]
        program = source_bytes[str(source_paths[1])].decode("utf-8").replace("\r\n", "\n")
        program = program.split("const javaStudioProbeProgram = '''", 1)[1].split("''';", 1)[0]
        program = program.replace(
            "int counter = Helper.value();",
            'String text = "😀中文"; String huge = "a" + "😀".repeat(50000); '
            "String lone = new String(new char[] { (char)0xd800 }); int counter = Helper.value();",
        ).replace("\n", "\r\n")
        report.update(helperSha256=digest(helper.encode("utf-8")),
                      probeProgramSha256=digest(program.encode("utf-8")))
        root = pathlib.Path(tempfile.mkdtemp(prefix="qfli_java_adapter17_"))
        report["scratchPath"] = str(root)
        classes, backend, sources = [root / name for name in ["classes", "helper", "sources"]]
        for directory in [classes, backend, sources]:
            directory.mkdir()
        main_source, other = sources / "Main.java", sources / "Helper.java"
        main_source.write_bytes(program.encode("utf-8"))
        other.write_bytes(b"package demo; class Helper { static int value() { return 1; } }")
        helper_source = backend / "QfliJavaDebugger.java"
        helper_source.write_bytes(helper.encode("utf-8"))
        report["auxiliaryJavaSha256"] = digest(other.read_bytes())
        (root / "sources.manifest").write_text(
            "\n".join(enc(str(path)) + "\t" + enc(str(path)) for path in [main_source, other]), encoding="utf-8")
        (root / "entry").write_text(enc(str(main_source)), encoding="utf-8")
        (root / "stop-on-entry").write_text("false", encoding="utf-8")
        (root / "breakpoints").write_text(
            enc("initial") + "\tsource\t" + enc(str(main_source)) + "\t9", encoding="utf-8")
        java, javac = [str(jdk_home / "bin" / name) for name in ["java", "javac"]]
        report["executables"] = {
            name: {"path": path, "resolvedPath": str(pathlib.Path(path).resolve()),
                   "sha256": digest(pathlib.Path(path).read_bytes())}
            for name, path in [("java", java), ("javac", javac)]}
        _, version = run([java, "-version"], "java-version", 4)
        report["javaVersion"] = version.strip()
        check("actualJava17", 'version "17.' in version)
        version, version_error = run([javac, "-version"], "javac-version", 4)
        report["javacVersion"] = (version + version_error).strip()
        check("actualJavac17", report["javacVersion"].startswith("javac 17."))
        run([javac, "--release", "17", "-g", "-proc:none", "-encoding", "UTF-8",
             "-d", str(classes), str(main_source), str(other)], "compile-probe", 20)
        run([javac, "--release", "17", "--add-modules", "jdk.jdi,jdk.compiler", "-proc:none",
             "-encoding", "UTF-8", "-d", str(backend), str(helper_source)], "compile-current-helper", 20)
        check("helperCompilesOn17", True)
        compiled_helper = backend / "QfliJavaDebugger.class"
        report["helperClassSha256"] = digest(compiled_helper.read_bytes())
        check("helperClassMajor61", int.from_bytes(compiled_helper.read_bytes()[6:8], "big") == 61)
        worker = start([java, "--add-modules", "jdk.jdi,jdk.compiler", "-cp", str(backend),
                        "QfliJavaDebugger", str(root)], "jdi-helper")
        events = queue.Queue()
        worker_error = bytearray()

        def read_events():
            try:
                for line in worker.stdout:
                    fields = line.decode("utf-8").rstrip("\r\n").split("\t")
                    report["events"].append(fields)
                    events.put(fields)
            except (OSError, ValueError, UnicodeError) as error:
                events.put(["READER_ERROR", str(error)])

        def read_worker_error():
            try:
                while chunk := worker.stderr.read(4096):
                    worker_error.extend(chunk)
                    del worker_error[:-65536]
            except (OSError, ValueError):
                pass

        for action in [read_events, read_worker_error]:
            reader = threading.Thread(target=action, daemon=True)
            reader.start()
            readers.append(reader)

        def receive(seconds):
            try:
                fields = events.get(timeout=remaining(seconds))
            except queue.Empty as error:
                raise TimeoutError("JDI protocol response") from error
            if fields and fields[0] == "READER_ERROR":
                raise RuntimeError(fields[1])
            return fields

        def wait(kind, seconds=15):
            end = time.monotonic() + remaining(seconds)
            while time.monotonic() < end:
                fields = receive(max(0.001, end - time.monotonic()))
                if len(fields) > 1 and fields[1] == kind:
                    return fields
            raise TimeoutError(kind)

        ready = wait("READY")
        target = start([java, "-Dfile.encoding=UTF-8",
                        "-agentlib:jdwp=transport=dt_socket,server=n,suspend=y,address=127.0.0.1:"
                        + ready[2] + ",timeout=" + str(int(remaining(20) * 1000)),
                        "-cp", str(classes), "demo.Main"], "debug-target")
        first = wait("PAUSED")
        check("exactSourceBreakpoint", int(first[5]) == 9 and dec(first[6]) == str(main_source))
        check("realThreadIdentity", int(first[7]) > 0 and dec(first[8]) == "main")
        sequence = 0

        def command(operation, fields=(), allow_error=False):
            nonlocal sequence
            sequence += 1
            part = root / (str(sequence) + ".cmd.part")
            part.write_text("\t".join([str(sequence), operation, *fields]), encoding="utf-8")
            part.rename(root / (str(sequence) + ".cmd"))
            received = []
            end = time.monotonic() + remaining(15)
            while time.monotonic() < end:
                item = receive(max(0.001, end - time.monotonic()))
                received.append(item)
                if len(item) > 2 and item[1] in ["DONE", "ERROR"] and item[2] == str(sequence):
                    if item[1] == "ERROR" and not allow_error:
                        raise RuntimeError(dec(item[3]))
                    return received
            raise TimeoutError(operation)

        values = command("variables", ["0", "64"])
        variables = {dec(item[3]): item for item in values if item[1] == "VAR"}
        check("realLocals", dec(variables["counter"][5]) == "1")
        check("boundedBuiltInUnicodeString", dec(variables["text"][5]) == "😀中文")
        check("boundedHugeString", dec(variables["huge"][5]) == "a" + "😀" * 2047
              and variables["huge"][6] == "true")
        check("unpairedStringUnavailable", "Unpaired UTF-16" in dec(variables["lone"][7]))
        threads = command("threads")
        check("realThreads", any(item[1] == "THREAD" and dec(item[4]) == "main"
                                 and item[5] == "true" for item in threads))
        bad = command("replace", ["1", enc("bad"), "source", enc("/not-owned.java"), "9"], True)
        check("invalidAtomicReplacementRejected", bad[-1][1] == "ERROR")
        replacement = ["4"]
        for name, line in [("main", 11), ("secondary", 25), ("nested", 18), ("blank", 50)]:
            replacement += [enc(name), "source", enc(str(main_source)), str(line)]
        replaced = command("replace", replacement)
        check("exactNoExecutableRejected", any(item[1] == "BREAKPOINT" and dec(item[2]) == "blank"
                                               and item[3] == "no-executable-code" for item in replaced))
        command("over")
        pause = wait("PAUSED")
        check("stepOver", int(pause[5]) == 10)
        command("into")
        pause = wait("PAUSED")
        check("stepInto", int(pause[5]) == 4)
        stack = command("stack")
        check("realCallerStack", [dec(item[5]) for item in stack if item[1] == "FRAME"] == ["twice", "main"])
        command("over")
        pause = wait("PAUSED")
        check("stepValue", int(pause[5]) == 5)
        command("out")
        pause = wait("PAUSED")
        check("stepOut", dec(pause[3]) == "demo.Main")
        if int(pause[5]) != 11:
            command("resume")
            pause = wait("PAUSED")
        check("mainSourceLocation", int(pause[5]) == 11 and dec(pause[6]) == str(main_source))
        command("resume")
        pause = wait("PAUSED")
        check("secondaryClassSourceLocation", int(pause[5]) == 25 and dec(pause[3]) == "demo.Secondary"
              and dec(pause[6]) == str(main_source))
        command("resume")
        pause = wait("PAUSED")
        check("nestedClassSourceLocation", int(pause[5]) == 18 and dec(pause[3]) == "demo.Main$Nested"
              and dec(pause[6]) == str(main_source))
        command("replace", ["0"])
        command("resume")
        stdout_bytes, stderr_bytes = target.communicate(timeout=remaining(15))
        worker.wait(timeout=remaining(15))
        stdout, stderr = stdout_bytes.decode("utf-8"), stderr_bytes.decode("utf-8")
        check("realUnicodeStdout", stdout == "😀中文:6\nsecondary=17\nnested=19\n")
        check("realWorkerExit", target.returncode == 0 and worker.returncode == 0)
        check("sourceExactCrLf", main_source.read_bytes() == program.encode("utf-8"))
        report.update(stdout=stdout, stderr=stderr, ok=True)
    except BaseException as error:
        report.update(error=f"{type(error).__name__}: {error}", stack=traceback.format_exc())
        if isinstance(error, subprocess.CalledProcessError):
            report["processStdout"] = (error.stdout or b"").decode("utf-8", "replace")
            report["processStderr"] = (error.stderr or b"").decode("utf-8", "replace")
    finally:
        # Leave the supervisor's SIGKILL backstop intact while allowing this
        # <=3s exact-child cleanup/report path to finish after its first SIGTERM.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        cleanup_deadline = time.monotonic() + 3
        excluded = {os.getpid(), supervisor}
        live_after = None
        try:
            for process, record in reversed(processes):
                if process.poll() is None:
                    record["cleanupKilled"] = True
                    process.kill()
            while time.monotonic() < cleanup_deadline:
                live_after = group_workers(group, excluded) if trusted_group else []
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
            live_after = group_workers(group, excluded) if trusted_group else []
        except BaseException as error:
            report["cleanupErrors"].append(f"Process cleanup: {type(error).__name__}: {error}")
            live_after = None
        for process, record in processes:
            record.update(exitCode=process.poll(), terminal=process.returncode is not None)
        for reader in readers:
            reader.join(timeout=0.1)
        for process, _ in processes:
            if process.returncode is not None:
                for stream in [process.stdout, process.stderr]:
                    if stream is not None:
                        stream.close()
        if "worker_error" in locals():
            report["helperStderr"] = worker_error.decode("utf-8", "replace")
        report["allOwnedProcessesTerminal"] = all(record["terminal"] for _, record in processes)
        report["liveGroupWorkersAfterCleanup"] = live_after
        if root is not None and report["allOwnedProcessesTerminal"] and live_after == []:
            try:
                shutil.rmtree(root)
            except OSError as error:
                report["cleanupErrors"].append(f"Scratch cleanup: {error}")
        report["cleanupConfirmed"] = (report["allOwnedProcessesTerminal"] and live_after == []
                                      and (root is None or not root.exists()))
        try:
            report["sourceSha256After"] = {str(path): digest(path.read_bytes()) for path in source_paths}
            check("currentSourceBytesUnchanged", report.get("sourceSha256Before") == report["sourceSha256After"])
        except BaseException as error:
            report["ok"] = False
            report["cleanupErrors"].append(f"Source identity: {type(error).__name__}: {error}")
        report["ok"] = bool(report["ok"] and report["cleanupConfirmed"] and not report["cleanupErrors"])
        report["elapsedSeconds"] = round(time.monotonic() - started, 3)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        pending_report = report_path.with_name(report_path.name + ".part")
        pending_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pending_report.replace(report_path)
        print(json.dumps({key: value for key, value in report.items() if key != "events"}), flush=True)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
