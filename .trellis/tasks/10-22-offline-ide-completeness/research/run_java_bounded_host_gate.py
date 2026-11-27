"""Run one granted 108-second serial host window and always publish its release."""
import hashlib
import json
import pathlib
import subprocess
import time

root = pathlib.Path(__file__).resolve().parents[4]
research = pathlib.Path(__file__).resolve().parent
started = time.monotonic()
report = {"scope": "Java current-source bounded host gate", "commands": []}
tracked = list((root / "lib").glob("*.dart")) + list((root / "test").glob("*.dart"))
tracked += [root / "tools/java_runtime_acceptance.dart", root / "tools/java_studio_debug_smoke.dart"]
report["sourceSha256"] = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
commands = [
    ["dart", "format", "lib/java_debugger.dart", "lib/java_studio_debugger.dart", "lib/java_debugger_page.dart", "lib/java_diagnostics.dart", "lib/main.dart", "test/java_debugger_page_jvm_test.dart", "test/java_debugger_page_test.dart", "test/java_diagnostics_test.dart", "test/java_diagnostics_controller_test.dart", "test/java_studio_debugger_test.dart", "test/java_runtime_acceptance_test.dart", "tools/java_runtime_acceptance.dart", "tools/java_studio_debug_smoke.dart"],
    ["dart", "analyze", "lib", "test", "tools"],
    ["flutter", "test", "--no-pub", "--concurrency=1", "test/java_diagnostics_test.dart", "test/java_diagnostics_controller_test.dart", "test/java_debugger_page_test.dart", "test/java_runtime_acceptance_test.dart"],
]
try:
    for index, args in enumerate(commands):
        remaining = 108 - (time.monotonic() - started)
        if remaining < 2:
            report["deadlineBeforeCommand"] = index
            break
        log = research / f"java-bounded-host-{index}-20261023.log"
        with log.open("wb") as output:
            process = subprocess.Popen(["cmd.exe", "/d", "/c", *args], cwd=root, stdout=output, stderr=subprocess.STDOUT)
            entry = {"args": args, "pid": process.pid, "log": log.name}
            report["commands"].append(entry)
            print(json.dumps(entry), flush=True)
            try:
                entry["exitCode"] = process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                entry["timedOut"] = True
                killed = subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, timeout=5)
                entry["terminationExitCode"] = killed.returncode
                entry["exitCode"] = process.wait(timeout=3)
        print(log.read_text(encoding="utf-8", errors="replace")[-14000:], flush=True)
        if entry["exitCode"] != 0:
            break
finally:
    report["elapsedSeconds"] = time.monotonic() - started
    report["allCommandsPassed"] = len(report["commands"]) == len(commands) and all(c.get("exitCode") == 0 and not c.get("timedOut") for c in report["commands"])
    report["sourceSha256After"] = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
    (research / "java-bounded-host-gate-20261023.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = [{"pid": c["pid"], "exitCode": c.get("exitCode"), "timedOut": c.get("timedOut", False)} for c in report["commands"]]
    message = "Java332 bounded host window TERMINAL; handles " + json.dumps(summary) + f"; elapsed {report['elapsedSeconds']:.1f}s. RELEASES host slot NOW to Dart then Note/main per named queue. Exact logs/report retained in Java task research/java-bounded-host-gate-20261023.json; no device/core write. Full debugger/JDK17/content/HAP/device gates remain separate."
    release = subprocess.run(["cmd.exe", "/d", "/c", "trellis", "channel", "send", "qfli-core-release-sync", "--scope", "global", "--as", "java-offline-1022", "--stdin"], input=message, text=True, capture_output=True, cwd=root, timeout=8)
    print(release.stdout, release.stderr, flush=True)
    print(json.dumps(report), flush=True)
