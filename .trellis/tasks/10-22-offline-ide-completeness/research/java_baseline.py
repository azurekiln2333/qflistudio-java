"""Baseline-only evidence: run every current shipped Java payload on host JDK17."""
import hashlib
import json
import pathlib
import subprocess
import tempfile
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[4]
CORE = ROOT.parent / "qfli_studio_core"
REPORT = pathlib.Path(__file__).with_name("java-baseline-jdk17.json")
sources = [CORE / "assets/content/examples.json", CORE / "assets/content/tutorials.json", CORE / "assets/tutorials/java.json"]
documents = [json.loads(p.read_text(encoding="utf-8")) for p in sources]
examples = [e for e in documents[0]["entries"] if e["language"] == "java"]
tutorials = {e["id"]: e for e in documents[1]["entries"] if e["language"] == "java"}
legacy_lessons = {e["id"]: e for c in documents[2]["chapters"] for e in c["lessons"]}
legacy_examples = {e["id"]: e for e in documents[2]["examples"]}
java_home = pathlib.Path("/usr/lib/jvm/java-17-openjdk-amd64")
report = {"scope": "host baseline only; not OHOS acceptance", "time": datetime.now(timezone.utc).isoformat(), "java": subprocess.run([str(java_home / "bin/java"), "-version"], capture_output=True, text=True, timeout=15).stderr, "sources": [{"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources], "expected": len(examples), "mirrorCount": 0, "results": []}
for example in examples:
    result = {"id": example["id"], "status": "failed"}
    try:
        code, expected = example["code"], example["expectedOutput"]
        mirrors = [tutorials[example["sourceLessonId"]]["lessons"][0], legacy_lessons[example["sourceLessonId"]], legacy_examples[example["id"]]]
        for mirror in mirrors:
            assert mirror["code"] == code, "mirror source mismatch"
            assert mirror["output"] == expected, "mirror output mismatch"
        report["mirrorCount"] += 4
        with tempfile.TemporaryDirectory(prefix="qfli_java_baseline_") as temporary:
            work = pathlib.Path(temporary)
            (work / "Main.java").write_text(code, encoding="utf-8")
            compile_result = subprocess.run([str(java_home / "bin/javac"), "--release", "17", "-proc:none", "-encoding", "UTF-8", "Main.java"], cwd=work, capture_output=True, text=True, timeout=30)
            result["compileExit"] = compile_result.returncode
            if compile_result.returncode:
                result["stderr"] = compile_result.stderr
            else:
                run = subprocess.run([str(java_home / "bin/java"), "-Dfile.encoding=UTF-8", "-Duser.language=en", "-Duser.country=US", "-Duser.timezone=UTC", "-cp", str(work), "Main"], input=example.get("inputFixtures", {}).get("stdin", ""), cwd=work, capture_output=True, text=True, timeout=20)
                result.update({"exitCode": run.returncode, "stdout": run.stdout, "stderr": run.stderr, "expectedOutput": expected, "sourceSha256": hashlib.sha256(code.encode()).hexdigest()})
                if run.returncode == 0 and run.stdout.replace("\r\n", "\n").rstrip("\n") == expected.replace("\r\n", "\n").rstrip("\n"):
                    result["status"] = "passed"
    except Exception as error:
        result["error"] = str(error)
    report["results"].append(result)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{example['id']}: {result['status']}", flush=True)
report["passed"] = sum(e["status"] == "passed" for e in report["results"])
report["failed"] = len(report["results"]) - report["passed"]
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{report['passed']}/{len(examples)} passed, {report['mirrorCount']} mirror records", flush=True)
raise SystemExit(bool(report["failed"]))
