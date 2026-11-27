"""Actual Java-17 protocol probe for the exact helper embedded in the worktree.

Run in WSL:
python3 <repo>/build/java-studio-jdk17-probe.py <repo> <report.json> <jdk-home>
This temporary script is retained for the coordinator; it is not a device test.
"""
import base64
import hashlib
import json
import pathlib
import queue
import subprocess
import sys
import tempfile
import threading
import time
import traceback

repo, report_path, jdk_home = map(pathlib.Path, sys.argv[1:])
source = (repo / "lib/java_debugger.dart").read_text(encoding="utf-8")
helper = source.split("const _jdiHelper = r'''", 1)[1].rsplit("''';", 1)[0]
program = (repo / "tools/java_studio_debug_smoke.dart").read_text(encoding="utf-8")
program = program.split("const javaStudioProbeProgram = '''", 1)[1].split("''';", 1)[0]
program = program.replace(
    "int counter = Helper.value();",
    'String text = "😀中文"; String huge = "a" + "😀".repeat(50000); '
    "String lone = new String(new char[] { (char)0xd800 }); int counter = Helper.value();",
).replace("\n", "\r\n")
report = {"kind": "java-studio-helper-jdk17", "ok": False, "checks": {}, "events": []}


def check(name, condition):
    report["checks"][name] = bool(condition)
    if not condition:
        raise AssertionError(name)


def enc(value):
    return base64.b64encode(value.encode()).decode()


def dec(value):
    return base64.b64decode(value).decode()


with tempfile.TemporaryDirectory(prefix="qfli_java_adapter17_") as folder:
    root = pathlib.Path(folder)
    classes, backend, sources = [root / name for name in ["classes", "helper", "sources"]]
    for directory in [classes, backend, sources]:
        directory.mkdir()
    main, other = sources / "Main.java", sources / "Helper.java"
    main.write_bytes(program.encode())
    other.write_text(
        "package demo; class Helper { static int value() { return 1; } }",
        encoding="utf-8",
    )
    (backend / "QfliJavaDebugger.java").write_text(helper, encoding="utf-8")
    (root / "sources.manifest").write_text(
        "\n".join(enc(str(f)) + "\t" + enc(str(f)) for f in [main, other]),
        encoding="utf-8",
    )
    (root / "entry").write_text(enc(str(main)), encoding="utf-8")
    (root / "stop-on-entry").write_text("false", encoding="utf-8")
    (root / "breakpoints").write_text(
        enc("initial") + "\tsource\t" + enc(str(main)) + "\t9", encoding="utf-8"
    )
    processes = []
    try:
        java, javac = str(jdk_home / "bin/java"), str(jdk_home / "bin/javac")
        version = subprocess.run([java, "-version"], capture_output=True, text=True, check=True)
        report["javaVersion"] = version.stderr.strip()
        check("actualJava17", 'version "17.' in version.stderr)
        subprocess.run(
            [javac, "--release", "17", "-g", "-proc:none", "-encoding", "UTF-8",
             "-d", str(classes), str(main), str(other)],
            capture_output=True, check=True,
        )
        subprocess.run(
            [javac, "--release", "17", "--add-modules", "jdk.jdi,jdk.compiler",
             "-proc:none", "-encoding", "UTF-8", "-d", str(backend),
             str(backend / "QfliJavaDebugger.java")],
            capture_output=True, check=True,
        )
        check("helperCompilesOn17", True)
        worker = subprocess.Popen(
            [java, "--add-modules", "jdk.jdi,jdk.compiler", "-cp", str(backend),
             "QfliJavaDebugger", str(root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        )
        processes.append(worker)
        events = queue.Queue()

        def read():
            for line in worker.stdout:
                fields = line.rstrip("\r\n").split("\t")
                report["events"].append(fields)
                events.put(fields)

        threading.Thread(target=read, daemon=True).start()

        def wait(kind, timeout=25):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                fields = events.get(timeout=max(0.1, end - time.monotonic()))
                if len(fields) > 1 and fields[1] == kind:
                    return fields
            raise TimeoutError(kind)

        ready = wait("READY")
        target = subprocess.Popen(
            [java, "-Dfile.encoding=UTF-8",
             "-agentlib:jdwp=transport=dt_socket,server=n,suspend=y,address=127.0.0.1:" + ready[2],
             "-cp", str(classes), "demo.Main"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        )
        processes.append(target)
        first = wait("PAUSED")
        check("exactSourceBreakpoint", int(first[5]) == 9 and dec(first[6]) == str(main))
        check("realThreadIdentity", int(first[7]) > 0 and dec(first[8]) == "main")
        sequence = 0

        def command(operation, fields=(), allow_error=False):
            global sequence
            sequence += 1
            part = root / (str(sequence) + ".cmd.part")
            part.write_text("\t".join([str(sequence), operation, *fields]), encoding="utf-8")
            part.rename(root / (str(sequence) + ".cmd"))
            received = []
            end = time.monotonic() + 15
            while time.monotonic() < end:
                f = events.get(timeout=max(0.1, end - time.monotonic()))
                received.append(f)
                if f[1] in ["DONE", "ERROR"] and f[2] == str(sequence):
                    if f[1] == "ERROR" and not allow_error:
                        raise RuntimeError(dec(f[3]))
                    return received
            raise TimeoutError(operation)

        values = command("variables", ["0", "64"])
        variables = {dec(f[3]): f for f in values if f[1] == "VAR"}
        check("realLocals", dec(variables["counter"][5]) == "1")
        check("boundedBuiltInUnicodeString", dec(variables["text"][5]) == "😀中文")
        check("boundedHugeString", dec(variables["huge"][5]) == "a" + "😀" * 2047
              and variables["huge"][6] == "true")
        check("unpairedStringUnavailable", "Unpaired UTF-16" in dec(variables["lone"][7]))
        threads = command("threads")
        check("realThreads", any(
            f[1] == "THREAD" and dec(f[4]) == "main" and f[5] == "true" for f in threads
        ))
        bad = command(
            "replace", ["1", enc("bad"), "source", enc("/not-owned.java"), "9"], True
        )
        check("invalidAtomicReplacementRejected", bad[-1][1] == "ERROR")
        replacement = ["4"]
        for name, line in [("main", 11), ("secondary", 25), ("nested", 18), ("blank", 50)]:
            replacement += [enc(name), "source", enc(str(main)), str(line)]
        replaced = command("replace", replacement)
        check("exactNoExecutableRejected", any(
            f[1] == "BREAKPOINT" and dec(f[2]) == "blank" and f[3] == "no-executable-code"
            for f in replaced
        ))
        command("over")
        pause = wait("PAUSED")
        check("stepOver", int(pause[5]) == 10)
        command("into")
        pause = wait("PAUSED")
        check("stepInto", int(pause[5]) == 4)
        stack = command("stack")
        check("realCallerStack", [dec(f[5]) for f in stack if f[1] == "FRAME"] == ["twice", "main"])
        command("over")
        pause = wait("PAUSED")
        check("stepValue", int(pause[5]) == 5)
        command("out")
        pause = wait("PAUSED")
        check("stepOut", dec(pause[3]) == "demo.Main")
        if int(pause[5]) != 11:
            command("resume")
            pause = wait("PAUSED")
        check("mainSourceLocation", int(pause[5]) == 11 and dec(pause[6]) == str(main))
        command("resume")
        pause = wait("PAUSED")
        check("secondaryClassSourceLocation",
              int(pause[5]) == 25 and dec(pause[3]) == "demo.Secondary"
              and dec(pause[6]) == str(main))
        command("resume")
        pause = wait("PAUSED")
        check("nestedClassSourceLocation",
              int(pause[5]) == 18 and dec(pause[3]) == "demo.Main$Nested"
              and dec(pause[6]) == str(main))
        command("replace", ["0"])
        command("resume")
        stdout, stderr = target.communicate(timeout=15)
        worker.wait(timeout=15)
        check("realUnicodeStdout", stdout == "😀中文:6\nsecondary=17\nnested=19\n")
        check("realWorkerExit", target.returncode == 0 and worker.returncode == 0)
        check("sourceExactCrLf", main.read_bytes() == program.encode())
        report.update(stdout=stdout, stderr=stderr, ok=True)
    except Exception as error:
        report.update(error=str(error), stack=traceback.format_exc())
        if isinstance(error, subprocess.CalledProcessError):
            report["processStdout"] = error.stdout.decode("utf-8", "replace")
            report["processStderr"] = error.stderr.decode("utf-8", "replace")
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=10)
report["cleanupConfirmed"] = not pathlib.Path(folder).exists()
report["helperSha256"] = hashlib.sha256(helper.encode()).hexdigest()
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "events"}, ensure_ascii=False))
raise SystemExit(0 if report["ok"] else 1)
