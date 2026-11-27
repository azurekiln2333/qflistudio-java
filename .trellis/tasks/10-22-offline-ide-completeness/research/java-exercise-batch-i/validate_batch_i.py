"""Pure validator for the java-exercise-batch-i candidate.

Checks hashes, assembly replay, gates, structure and core identity. Reads no
network, runs no Java, Dart, SDK, WSL, build or device command.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import build_batch_i as builder

BATCH_I = Path(__file__).resolve().parent
SOURCES = BATCH_I / "_sources.json"
MANIFEST = BATCH_I / "manifest.json"
TOPICS = builder.TOPICS
GATES = ("compile", "runtime", "ohos")

SOURCE_REQUIRE = {
    203: ['p203.matcher("7 usd")', 'Pattern.compile("\\\\d+(?=\\\\s[A-Z]{3})")'],
    232: ["emptyThrew232", "java.util.List.<LengthName>of()"],
    267: ["private long cursor = (long) end - 1L", "private boolean done = false",
          "done = true", "exhaustedThrew267"],
}

SOURCE_FORBID = {
    203: ["[a-z]{3}"],
    267: ["private int current = end - 1;"],
}

STDOUT_REQUIRE = {
    209: ["totalDays=1462"],
    232: ["emptyThrows=true"],
    267: ["descending=432"],
}

STDOUT_FORBID = {
    209: ["totalDays=1461"],
}


def sha(value) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def failure(out, message):
    out.append(message)


def check_gates(manifest, out):
    if manifest.get("status") != "SOURCE_READY_UNRUN":
        failure(out, "manifest status is not SOURCE_READY_UNRUN")
    execution = manifest.get("execution") or {}
    for gate in GATES:
        if execution.get(gate) != "UNRUN":
            failure(out, "gate %s is not UNRUN" % gate)
    if manifest.get("javaAllocation") is not None:
        failure(out, "javaAllocation must stay null")
    if manifest.get("javacArgs") != ["--release", "17", "-encoding", "UTF-8", "-proc:none"]:
        failure(out, "javacArgs drifted from the frozen contract")


def check_inventory(ctx, manifest, out):
    sources = ctx["sources"]
    if sha(ctx["sourcesRaw"]) != manifest.get("baseInventorySha256"):
        failure(out, "baseInventorySha256 does not match _sources.json")
    if manifest.get("caseCount") != len(TOPICS):
        failure(out, "caseCount is not %d" % len(TOPICS))
    if manifest.get("topicIds") != TOPICS:
        failure(out, "topicIds drifted")
    if sorted(sources, key=int) != [str(t) for t in TOPICS]:
        failure(out, "inventory topic set drifted")
    if manifest.get("coreHead") != builder.git_head():
        failure(out, "coreHead drifted from the live core checkout")


def check_case(case, ctx, out):
    cid = case.get("caseId")
    topic = case.get("topicId")
    if case.get("executionStatus") != "UNRUN":
        failure(out, "%s executionStatus is not UNRUN" % cid)
    if case.get("runtimeExecutionAllowed") is not False:
        failure(out, "%s runtimeExecutionAllowed must be false" % cid)
    if case.get("javaValidityProved") is not False:
        failure(out, "%s javaValidityProved must be false" % cid)
    for field in ("actualCompileExit", "actualRuntimeExit", "actualStdout", "actualStderr"):
        if case.get(field) is not None:
            failure(out, "%s %s must stay null" % (cid, field))

    row = ctx["sources"][str(topic)]
    primary = row["primary_source"]
    if sha(primary) != row["primary_source_sha256"]:
        failure(out, "%s original primary hash drifted" % cid)
    if case.get("originalPrimarySource") != primary:
        failure(out, "%s originalPrimarySource drifted" % cid)
    if case.get("originalPrimarySourceSha256") != row["primary_source_sha256"]:
        failure(out, "%s originalPrimarySourceSha256 drifted" % cid)

    task = row["task"]
    if builder.task_sha(task) != row["task_sha256"]:
        failure(out, "%s original task hash drifted" % cid)
    for name, digest in row["field_sha256"].items():
        if sha(task[name]) != digest:
            failure(out, "%s original field %s drifted" % (cid, name))
    if case.get("originalFieldSha256") != row["field_sha256"]:
        failure(out, "%s originalFieldSha256 drifted" % cid)

    spec = ctx["spec"][str(topic)]
    rebuilt, assembly = builder.build_source(topic, spec, primary)
    if rebuilt != case.get("source"):
        failure(out, "%s assembly replay does not reproduce the recorded source" % cid)
    if assembly != case.get("assembly"):
        failure(out, "%s assembly record drifted" % cid)

    text = ctx["files"].get(cid)
    if text is None:
        failure(out, "%s case file missing" % cid)
        return
    if text != case.get("source", "") + "\n":
        failure(out, "%s case file is not the recorded source plus newline" % cid)
    if sha(text) != case.get("sourceSha256"):
        failure(out, "%s sourceSha256 does not match the case file" % cid)

    stdout = case.get("expectedStdout") or ""
    if not stdout.endswith("\n") or stdout.strip() == "":
        failure(out, "%s expectedStdout must be non-empty and newline terminated" % cid)
    if sha(stdout) != case.get("expectedStdoutSha256"):
        failure(out, "%s expectedStdoutSha256 drifted" % cid)
    if case.get("expectedCompileExit") != 0 or case.get("expectedRuntimeExit") != 0:
        failure(out, "%s expected exits must be 0" % cid)

    adaptation = case.get("adaptation") or ""
    if not adaptation or adaptation not in text:
        failure(out, "%s adaptation is not present in the case file" % cid)
    assertions = case.get("assertions") or []
    if len(assertions) < 2:
        failure(out, "%s needs at least two assertions" % cid)
    for line in assertions:
        if line not in text:
            failure(out, "%s assertion missing from the case file" % cid)
    if not case.get("requiredAssertions"):
        failure(out, "%s requiredAssertions must be recorded" % cid)
    if not case.get("anchorKey"):
        failure(out, "%s anchorKey must be recorded" % cid)


def check_contract_guards(case, out):
    cid = case.get("caseId")
    topic = case.get("topicId")
    text = case.get("source") or ""
    stdout = case.get("expectedStdout") or ""
    for token in SOURCE_REQUIRE.get(topic, ()):
        if token not in text:
            failure(out, "%s must contain %r" % (cid, token))
    for token in SOURCE_FORBID.get(topic, ()):
        if token in text:
            failure(out, "%s must not contain %r" % (cid, token))
    for token in STDOUT_REQUIRE.get(topic, ()):
        if token not in stdout:
            failure(out, "%s expected stdout must contain %r" % (cid, token))
    for token in STDOUT_FORBID.get(topic, ()):
        if token in stdout:
            failure(out, "%s expected stdout must not contain %r" % (cid, token))


def check_repairs(manifest, ctx, out):
    repairs = manifest.get("candidateTaskRepairs") or []
    if manifest.get("repairCount") != len(repairs):
        failure(out, "repairCount does not match the repair list")
    expected = {206, 232, 267}
    topics = set()
    for repair in repairs:
        topic = int(repair["topicId"].rsplit("-", 1)[1])
        topics.add(topic)
        row = ctx["sources"][str(topic)]
        field = repair["field"]
        old = row["task"][field]
        if repair["oldField"] != old:
            failure(out, "repair %d oldField drifted" % topic)
        if sha(old) != row["field_sha256"][field]:
            failure(out, "repair %d base field hash drifted" % topic)
        if repair["oldFieldSha256"] != sha(old):
            failure(out, "repair %d oldFieldSha256 drifted" % topic)
        fragment = repair["from"]
        if old.count(fragment) != 1:
            failure(out, "repair %d fragment is not unique" % topic)
            continue
        corrected = old.replace(fragment, repair["to"], 1)
        if repair["correctedField"] != corrected:
            failure(out, "repair %d correctedField does not replay" % topic)
        if repair["correctedFieldSha256"] != sha(corrected):
            failure(out, "repair %d correctedFieldSha256 drifted" % topic)
        if corrected == old:
            failure(out, "repair %d changed nothing" % topic)
        if not (repair.get("reason") or "").strip():
            failure(out, "repair %d has no reason" % topic)
        for token in repair.get("require") or []:
            if token not in corrected:
                failure(out, "repair %d is missing required token %r" % (topic, token))
        for token in repair.get("forbid") or []:
            if token not in old:
                failure(out, "repair %d forbid token absent from original %r" % (topic, token))
            if token in corrected:
                failure(out, "repair %d kept forbidden token %r" % (topic, token))
    if topics != expected:
        failure(out, "repair topics are not %r" % sorted(expected))
    if manifest.get("repairsSha256") != sha((BATCH_I / "_repairs.json").read_bytes()):
        failure(out, "repairsSha256 does not match _repairs.json")


def check_structure(case, out):
    cid = case.get("caseId")
    text = case.get("source") or ""
    if "~" in text:
        failure(out, "%s still contains the escape placeholder" % cid)
    if text.count("class Main {") != 1:
        failure(out, "%s must declare exactly one class Main" % cid)
    if text.count("static void main(") != 1:
        failure(out, "%s must declare exactly one main" % cid)
    if text.count("static void require(") != 1:
        failure(out, "%s must declare exactly one require helper" % cid)
    if "System.exit" in text:
        failure(out, "%s must not call System.exit" % cid)
    if text.count("{") != text.count("}"):
        failure(out, "%s brace count is unbalanced" % cid)
    if not text.rstrip().endswith("}"):
        failure(out, "%s must end with a closing brace" % cid)


def check_regex_guards(ctx, out):
    text = ctx["files"].get("java-exercise-205", "")
    if 'split("\\\\.")' not in text:
        failure(out, "java-exercise-205 must escape the dot in split")
    text203 = ctx["files"].get("java-exercise-203", "")
    if '\\\\d+(?=\\\\s[A-Z]{3})' not in text203:
        failure(out, "java-exercise-203 must keep the three-letter lookahead")
    text206 = ctx["files"].get("java-exercise-206", "")
    if '"a\\nx\\nb"' not in text206:
        failure(out, "java-exercise-206 must keep a real newline escape")
    if "MULTILINE | Pattern.DOTALL" not in text206:
        failure(out, "java-exercise-206 must combine MULTILINE with DOTALL")


def check_core(ctx, out):
    for cid, guards in ctx["core"].items():
        for guard in guards:
            path = guard.get("path")
            live = builder.CORE / path
            if not live.is_file():
                failure(out, "%s core file %s is missing" % (cid, path))
                continue
            if sha(live.read_bytes()) != guard.get("fileSha256"):
                failure(out, "%s core file %s drifted" % (cid, path))


def check_digest(ctx, out):
    payload = json.dumps(
        {"manifest": ctx["manifest"], "files": ctx["files"]},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    if sha(payload) != ctx["digest"]:
        failure(out, "combined manifest and case digest drifted")


def run_checks(ctx) -> list:
    out = []
    manifest = ctx["manifest"]
    check_gates(manifest, out)
    check_inventory(ctx, manifest, out)
    cases = manifest.get("cases") or []
    if len(cases) != len(TOPICS):
        failure(out, "manifest case list length is not %d" % len(TOPICS))
    seen = set()
    for case in cases:
        topic = case.get("topicId")
        if topic in seen:
            failure(out, "duplicate case topic %r" % topic)
        seen.add(topic)
        check_case(case, ctx, out)
        check_structure(case, out)
        check_contract_guards(case, out)
    if seen != set(TOPICS):
        failure(out, "manifest case topics do not cover the batch")
    check_regex_guards(ctx, out)
    check_repairs(manifest, ctx, out)
    check_core(ctx, out)
    check_digest(ctx, out)
    return out


def load_context() -> dict:
    sourcesRaw = SOURCES.read_bytes()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = {}
    for case in manifest["cases"]:
        cid = case["caseId"]
        files[cid] = (BATCH_I / "cases" / cid / "Main.java").read_text(encoding="utf-8")
    core = {case["caseId"]: case["coreGuards"] for case in manifest["cases"]}
    payload = json.dumps(
        {"manifest": manifest, "files": files},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return {
        "sourcesRaw": sourcesRaw,
        "sources": json.loads(sourcesRaw.decode("utf-8")),
        "spec": builder.load_spec(),
        "manifest": manifest,
        "files": files,
        "core": core,
        "digest": sha(payload),
    }


def main() -> int:
    failures = run_checks(load_context())
    if failures:
        for message in failures:
            print("FAILED ", message)
        print("batch-i validation FAILED: %d problem(s)" % len(failures))
        return 1
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    print("batch-i validation PASSED")
    print("status=%s cases=%d topics=%s"
          % (manifest["status"], manifest["caseCount"], manifest["topicIds"]))
    print("gates=%s" % json.dumps(manifest["execution"], sort_keys=True))
    print("manifest sha256=%s" % sha(MANIFEST.read_bytes()))
    print("Java compile/runtime/OHOS stay UNRUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())