"""Pure control tests for the Java exercise probe.

These tests start no Java, no JVM, no WSL, no SDK, no build and no device. They
import the probe module and feed fake process records to its validation
functions, then parse the probe source with `ast` to assert the process-safety
contract. They also assert that the built readiness artifact refuses the
superseded v2 manifest bytes.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

PROBE_DIR = Path(__file__).resolve().parent
RESEARCH = PROBE_DIR.parent
REPO = RESEARCH.parents[3]
PROBE = PROBE_DIR / "run_java_exercise_probe.py"
RUNNER = RESEARCH / "run_java_exercises_jdk17.py"
REJECTED_V2_MANIFEST = "4efe53857dfb75fa4108835749ea73e269dab55e360e24bd7d22454022ac31f1"
REJECTED_V2_CORRECTIONS = "ddb0cabf6543e7be4b2ca9c163d89725268ce2dd41d0abe01f10632929c7a1a9"
PRE_N3_V2_MANIFEST = "bba1d01cbfee66d52617778bbbd1921d6e8fc960a47849b38f7dbb0b5cb7f194"
PRE_N3_V2_CORRECTIONS = "5cb6e5f3458dc95017d00764b130b5698d33e82dfd086947451eb91f531d7467"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load_module(PROBE, "_probe_under_test")
runner = load_module(RUNNER, "_runner_under_test")

POSITIVE = {
    "caseId": "java-exercise-v2-147", "kind": "positive-runtime",
    "runtimeExecutionAllowed": True,
    "expectedCompileExit": 0, "expectedRuntimeExit": 0,
    "expectedStdout": "squares=[9, 1, 1]\nexercise147=OK\n",
}
NEGATIVE = {
    "caseId": "java-exercise-v2-171-negative", "kind": "negative-runtime",
    "runtimeExecutionAllowed": True,
    "expectedCompileExit": 0, "expectedRuntimeExit": 0,
    "expectedStdout": "overflow=BufferOverflowException\npositionAtThrow=8\nexercise171negative=OK\n",
}


def record(exit_code=0, stdout="", stderr="", terminal=True, capture_complete=True, timed_out=False):
    return {"exitCode": exit_code, "stdout": stdout, "stderr": stderr, "terminal": terminal,
            "captureComplete": capture_complete, "timedOut": timed_out}


def build_case(primary, assembly, source, append_newline=False):
    return {
        "caseId": "java-exercise-test", "kind": "positive-runtime", "standalone": False,
        "appendNewline": append_newline, "sourceSha256": probe.digest(source),
        "originalPrimarySource": primary, "originalPrimarySourceSha256": probe.digest(primary),
        "assembly": assembly, "originalTask": None, "originalTaskSha256": None,
        "originalFieldSha256": None, "correctedTask": None, "correctedTaskSha256": None,
    }


def expect_raises(name, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except AssertionError:
        return name, True, ""
    except Exception as error:  # noqa: BLE001
        return name, False, f"wrong exception {type(error).__name__}: {error}"
    return name, False, "no exception raised"


def expect_ok(name, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except Exception as error:  # noqa: BLE001
        return name, False, f"unexpected exception {type(error).__name__}: {error}"
    return name, True, ""


def expect_refuses(name, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except probe.RefuseError as error:
        return name, True, str(error)
    except Exception as error:  # noqa: BLE001
        return name, False, f"wrong exception {type(error).__name__}: {error}"
    return name, False, "no refusal raised"


def run_controls():
    results = []

    # --- versions -----------------------------------------------------------
    results.append(expect_raises("wrong_java_version", probe.check_java_version,
                                 record(stdout='openjdk version "11.0.20" 2023-08-17\n')))
    results.append(expect_ok("correct_java_version", probe.check_java_version,
                             record(stdout='openjdk version "17.0.9" 2023-10-17\n')))
    results.append(expect_raises("wrong_javac_version", probe.check_javac_version,
                                 record(stdout="javac 11.0.20\n")))
    results.append(expect_ok("correct_javac_version", probe.check_javac_version,
                             record(stdout="javac 17.0.9\n")))

    # --- process termination ------------------------------------------------
    results.append(expect_raises("signalled_process", probe.require_terminal_exit,
                                 record(exit_code=-9), "compile"))
    results.append(expect_raises("timed_out_process", probe.require_terminal_exit,
                                 record(exit_code=0, timed_out=True), "compile"))
    results.append(expect_raises("missing_exit_code", probe.require_terminal_exit,
                                 record(exit_code=None), "compile"))
    results.append(expect_raises("non_terminal_process", probe.require_terminal_exit,
                                 record(exit_code=0, terminal=False), "compile"))

    # --- compile ------------------------------------------------------------
    compile_case = {"caseId": "java-exercise-test", "kind": "positive-runtime"}
    results.append(expect_raises("compile_nonzero_exit", runner.validate_compile,
                                 compile_case, record(exit_code=1), [{"name": "Main.class", "magic": "cafebabe", "major": 61}]))
    results.append(expect_raises("compile_incomplete_capture", runner.validate_compile,
                                 compile_case, record(capture_complete=False), [{"name": "Main.class", "magic": "cafebabe", "major": 61}]))
    results.append(expect_raises("compile_wrong_class_major", runner.validate_compile,
                                 compile_case, record(), [{"name": "Main.class", "magic": "cafebabe", "major": 55}]))
    results.append(expect_ok("compile_ok", runner.validate_compile,
                             compile_case, record(), [{"name": "Main.class", "magic": "cafebabe", "major": 61}]))

    # --- runtime ------------------------------------------------------------
    results.append(expect_ok("positive_runtime_ok", probe.validate_runtime_result,
                             POSITIVE, record(stdout=POSITIVE["expectedStdout"]), runner.validate_runtime))
    results.append(expect_raises("runtime_nonzero_exit", probe.validate_runtime_result,
                                 POSITIVE, record(exit_code=1, stdout=POSITIVE["expectedStdout"]),
                                 runner.validate_runtime))
    results.append(expect_raises("runtime_signalled", probe.validate_runtime_result,
                                 POSITIVE, record(exit_code=-6, stdout=POSITIVE["expectedStdout"]),
                                 runner.validate_runtime))
    results.append(expect_raises("runtime_timeout", probe.validate_runtime_result,
                                 POSITIVE, record(stdout=POSITIVE["expectedStdout"], timed_out=True),
                                 runner.validate_runtime))
    results.append(expect_raises("runtime_incomplete_capture", probe.validate_runtime_result,
                                 POSITIVE, record(stdout=POSITIVE["expectedStdout"], capture_complete=False),
                                 runner.validate_runtime))
    results.append(expect_raises("runtime_stdout_mismatch", probe.validate_runtime_result,
                                 POSITIVE, record(stdout="squares=[1]\nexercise147=OK\n"),
                                 runner.validate_runtime))
    results.append(expect_raises("runtime_stderr_not_empty", probe.validate_runtime_result,
                                 POSITIVE, record(stdout=POSITIVE["expectedStdout"], stderr="warning\n"),
                                 runner.validate_runtime))
    results.append(expect_ok("negative_control_ok", probe.validate_runtime_result,
                             NEGATIVE, record(stdout=NEGATIVE["expectedStdout"]), runner.validate_runtime))
    results.append(expect_raises("negative_control_stdout_mismatch", probe.validate_runtime_result,
                                 NEGATIVE, record(stdout="overflow=accepted\n"), runner.validate_runtime))

    # --- source and task guards --------------------------------------------
    assembly = [{"operation": "unique-exact-replacement", "old": "a", "new": "A"}]
    source_case = build_case("abc", assembly, "Abc")
    results.append(expect_ok("assembly_replay_ok", probe.verify_case_source,
                             source_case, "Abc", runner.exact_replace))
    results.append(expect_raises("assembly_replay_mismatch", probe.verify_case_source,
                                 source_case, "abc", runner.exact_replace))
    results.append(expect_raises("source_hash_mismatch", probe.verify_case_source,
                                 source_case, "Abd", runner.exact_replace))
    task_case = {
        "caseId": "java-exercise-test", "standalone": False,
        "originalTask": {"prompt": "p", "hint": "h", "answer": "a"},
        "originalTaskSha256": probe.digest(runner.canonical({"prompt": "p", "hint": "h", "answer": "a"})),
        "originalFieldSha256": {"prompt": probe.digest("p"), "hint": probe.digest("h"), "answer": probe.digest("a")},
        "correctedTask": None, "correctedTaskSha256": None,
    }
    results.append(expect_ok("task_guards_ok", probe.verify_case_task,
                             task_case, runner.canonical, runner.digest))
    drifted = dict(task_case, originalTask={"prompt": "x", "hint": "h", "answer": "a"})
    results.append(expect_raises("task_drift", probe.verify_case_task, drifted, runner.canonical, runner.digest))

    # --- readiness digest and rejected inputs ------------------------------
    readiness = {"kind": "java-exercise-probe-readiness", "caseCount": 14}
    readiness["readinessDigest"] = probe.readiness_digest(readiness)
    results.append(expect_ok("readiness_digest_ok", probe.verify_readiness_digest,
                             readiness, readiness["readinessDigest"]))
    results.append(expect_raises("stale_readiness_self_digest", probe.verify_readiness_digest,
                                 readiness, "0" * 64))
    tampered = dict(readiness, caseCount=15)
    results.append(expect_raises("tampered_readiness_body", probe.verify_readiness_digest,
                                 tampered, readiness["readinessDigest"]))
    rejected = {"java-exercise-v2/manifest.json": [REJECTED_V2_MANIFEST],
                "java-exercise-v2/corrections.json": [REJECTED_V2_CORRECTIONS]}
    results.append(expect_raises("refuses_old_v2_manifest", probe.verify_rejected, rejected,
                                 {"java-exercise-v2/manifest.json": REJECTED_V2_MANIFEST,
                                  "java-exercise-v2/corrections.json": REJECTED_V2_CORRECTIONS}))
    results.append(expect_raises("refuses_pre_n3_v2_manifest", probe.verify_rejected,
                                 {"java-exercise-v2/manifest.json": [PRE_N3_V2_MANIFEST],
                                  "java-exercise-v2/corrections.json": [PRE_N3_V2_CORRECTIONS]},
                                 {"java-exercise-v2/manifest.json": PRE_N3_V2_MANIFEST,
                                  "java-exercise-v2/corrections.json": PRE_N3_V2_CORRECTIONS}))
    results.append(expect_ok("accepts_new_v2_manifest", probe.verify_rejected, rejected,
                             {"java-exercise-v2/manifest.json": "a" * 64,
                              "java-exercise-v2/corrections.json": "b" * 64}))

    # --- refreeze gate ------------------------------------------------------
    frozen = {"kind": "java-exercise-probe-readiness", "status": "FROZEN_UNRUN",
              "caseCount": 14, "positiveCaseCount": 13, "negativeControlCount": 1}
    results.append(expect_ok("readiness_status_frozen_ok", probe.verify_readiness_status, frozen))
    results.append(expect_refuses("readiness_status_refreeze_required", probe.verify_readiness_status,
                                  dict(frozen, status="SOURCE_REFREEZE_REQUIRED")))
    results.append(expect_raises("readiness_status_wrong_counts", probe.verify_readiness_status,
                                 dict(frozen, caseCount=13)))

    # --- cleanup hold -------------------------------------------------------
    clean = {"allOwnedProcessesTerminal": True, "liveGroupWorkersAfterCleanup": [],
             "cleanupConfirmed": True, "executionComplete": True, "ok": True}
    results.append(("cleanup_pass", probe.decide_status(clean) == "PASS", ""))
    hold = dict(clean, cleanupConfirmed=False)
    results.append(("missing_cleanup_hold", probe.decide_status(hold) == "HOLD_CLEANUP_UNCONFIRMED", ""))
    live = dict(clean, liveGroupWorkersAfterCleanup=[{"pid": 1}])
    results.append(("live_worker_hold", probe.decide_status(live) == "HOLD_CLEANUP_UNCONFIRMED", ""))
    results.append(expect_raises("validate_cleanup_raises", probe.validate_cleanup, hold))
    failed = dict(clean, ok=False)
    results.append(("failed_run_status", probe.decide_status(failed) == "FAIL", ""))

    # --- expected contract --------------------------------------------------
    results.append(expect_raises("expected_not_newline", probe.verify_case_expected,
                                 dict(POSITIVE, expectedStdout="x")))
    results.append(expect_raises("expected_nonzero_exit", probe.verify_case_expected,
                                 dict(POSITIVE, expectedRuntimeExit=1)))
    results.append(expect_ok("expected_ok", probe.verify_case_expected, POSITIVE))

    return results


def source_text():
    return PROBE.read_text(encoding="utf-8")


def run_ast_controls():
    results = []
    text = source_text()
    tree = ast.parse(text)
    start_new_session = []
    shell_values = []
    dangerous = []
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if node.value.id == "os" and node.attr in ("fork", "setsid"):
                dangerous.append("os." + node.attr)
            names.add(node.attr)
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                value = keyword.value
                constant = value.value if isinstance(value, ast.Constant) else None
                if keyword.arg == "start_new_session":
                    start_new_session.append(constant)
                if keyword.arg == "shell":
                    shell_values.append(constant)
                if keyword.arg == "preexec_fn":
                    dangerous.append("preexec_fn")
    results.append(("ast_no_start_new_session_true", True not in start_new_session, str(start_new_session)))
    results.append(("ast_uses_start_new_session_false", False in start_new_session, str(start_new_session)))
    results.append(("ast_no_shell_true", True not in shell_values, str(shell_values)))
    results.append(("ast_no_unsafe_process_calls", dangerous == [], str(dangerous)))
    results.append(("ast_reuses_proc_identity", "proc_identity" in names, ""))
    results.append(("ast_reuses_group_workers", "group_workers" in names, ""))
    results.append(("ast_reuses_import_verified", "import_verified" in names, ""))
    results.append(("ast_reuses_validate_compile", "validate_compile" in names, ""))
    results.append(("ast_reuses_validate_runtime", "validate_runtime" in names, ""))
    for marker in ("--kill-after=5s", "65s", "--foreground", "--release", "-encoding", "UTF-8",
                   "-proc:none", "HOLD_CLEANUP_UNCONFIRMED", "HoldError", "readinessDigest",
                   "--frozen-readiness-digest", "SOURCE_REFREEZE_REQUIRED", "RefuseError",
                   "REFUSED_INPUT"):
        results.append((f"source_marker_{marker}", marker in text, ""))
    results.append(("declares_hold_error_class", any(
        isinstance(node, ast.ClassDef) and node.name == "HoldError" for node in tree.body), ""))
    return results


def run_readiness_artifact_controls():
    results = []
    readiness_path = PROBE_DIR / "readiness.json"
    if not readiness_path.is_file():
        return [("readiness_artifact_present", False, "readiness.json missing")]
    document = json.loads(readiness_path.read_text(encoding="utf-8"))
    results.append(("readiness_self_digest", probe.readiness_digest(document) == document["readinessDigest"], ""))
    results.append(("readiness_case_count", document["caseCount"] == 14, str(document["caseCount"])))
    results.append(("readiness_positive_count", document["positiveCaseCount"] == 13, str(document["positiveCaseCount"])))
    results.append(("readiness_negative_count", document["negativeControlCount"] == 1, str(document["negativeControlCount"])))
    rejected = document.get("rejected", {})
    results.append(("readiness_rejects_old_v2_manifest",
                    REJECTED_V2_MANIFEST in rejected.get("java-exercise-v2/manifest.json", []), ""))
    results.append(("readiness_rejects_old_v2_corrections",
                    REJECTED_V2_CORRECTIONS in rejected.get("java-exercise-v2/corrections.json", []), ""))
    results.append(("readiness_rejects_pre_n3_v2_manifest",
                    PRE_N3_V2_MANIFEST in rejected.get("java-exercise-v2/manifest.json", []), ""))
    results.append(("readiness_rejects_pre_n3_v2_corrections",
                    PRE_N3_V2_CORRECTIONS in rejected.get("java-exercise-v2/corrections.json", []), ""))
    current_manifest = hashlib.sha256(
        (RESEARCH / "java-exercise-v2/manifest.json").read_bytes()).hexdigest()
    results.append(("built_manifest_is_not_rejected", current_manifest != REJECTED_V2_MANIFEST, ""))
    kinds = {case["caseId"]: case["kind"] for case in document["cases"] + document["negativeControls"]}
    results.append(("one_negative_control", kinds.get("java-exercise-v2-171-negative") == "negative-runtime", ""))
    results.append(("thirteen_positive", sum(value == "positive-runtime" for value in kinds.values()) == 13, ""))
    results.append(("readiness_status_frozen",
                    document.get("status") == "FROZEN_UNRUN", str(document.get("status"))))
    refreeze = document.get("refreeze", {})
    results.append(("readiness_refreeze_complete", refreeze.get("required") is False, ""))
    historical = refreeze.get("historicalSupervisorSha256", {}).get("run_java_host_window.py")
    results.append(("readiness_records_historical_host_sha",
                    historical == "8d24ed70d6703c647ef24f00f28d29f4c2c568c809dd32910a55ef8665237d35",
                    str(historical)))
    observed = refreeze.get("observedSupervisorSha256", {}).get("run_java_host_window.py")
    results.append(("readiness_observed_host_is_final",
                    observed == "08b718a3adf915b9d766f3f03996dcc52c82fd89c7cd7ce771165e3b1aaddfa9",
                    str(observed)))
    results.append(("readiness_pins_final_host",
                    document.get("supervisor", {}).get("run_java_host_window.py") == observed, ""))
    return results


def run_input_refusal_control():
    readiness_path = PROBE_DIR / "readiness.json"
    document = json.loads(readiness_path.read_text(encoding="utf-8"))
    results = []
    try:
        research, core, readiness, paths, blobs, runner, supervision = probe.input_snapshot(
            REPO, document["readinessDigest"])
        results.append(("input_snapshot_verifies_frozen_bytes",
                        len(paths) == len(blobs) and len(readiness["cases"]) == 13, str(len(paths))))
    except Exception as error:  # noqa: BLE001
        results.append(("input_snapshot_verifies_frozen_bytes", False,
                        f"{type(error).__name__}: {error}"))
    results.append(expect_raises("input_snapshot_refuses_stale_digest", probe.input_snapshot,
                                 REPO, "0" * 64))
    return results


def run_frozen_input_controls():
    results = []
    inventory_bytes = (RESEARCH / "java-exercise-remaining-contexts-20261024.json").read_bytes()
    corrections_bytes = (RESEARCH / "java-exercise-v2/corrections.json").read_bytes()
    bound = {
        "java-exercise-remaining-contexts-20261024.json": probe.digest(inventory_bytes),
        "java-exercise-v2/corrections.json": probe.digest(corrections_bytes),
    }
    results.append(expect_ok("frozen_inputs_bind_exact_bytes", probe.verify_inputs,
                             bound, dict(bound)))

    drifted_inventory = dict(bound)
    drifted_inventory["java-exercise-remaining-contexts-20261024.json"] = probe.digest(
        inventory_bytes + b"\n")
    results.append(expect_raises("frozen_inputs_refuse_one_newline_inventory",
                                 probe.verify_inputs, bound, drifted_inventory))

    drifted_corrections = dict(bound)
    drifted_corrections["java-exercise-v2/corrections.json"] = probe.digest(
        corrections_bytes + b"\n")
    results.append(expect_raises("frozen_inputs_refuse_one_newline_corrections",
                                 probe.verify_inputs, bound, drifted_corrections))

    results.append(expect_raises("frozen_inputs_refuse_empty_binding",
                                 probe.verify_inputs, {}, dict(bound)))
    results.append(expect_raises("frozen_inputs_refuse_unobserved_input",
                                 probe.verify_inputs, bound, {}))

    source = (PROBE_DIR / "run_java_exercise_probe.py").read_text(encoding="utf-8")
    results.append(("input_snapshot_calls_verify_inputs",
                    'verify_inputs(readiness.get("inputs")' in source, ""))
    results.append(("input_snapshot_observes_inventory",
                    "INVENTORY: digest(" in source, ""))

    document = json.loads((PROBE_DIR / "readiness.json").read_text(encoding="utf-8"))
    inputs = document.get("inputs") or {}
    results.append(("readiness_records_inventory_binding",
                    inputs.get("java-exercise-remaining-contexts-20261024.json")
                    == document.get("baseInventorySha256"), ""))
    results.append(("readiness_records_corrections_binding",
                    inputs.get("java-exercise-v2/corrections.json")
                    == probe.digest(corrections_bytes), ""))
    return results


def main():
    results = (run_controls() + run_ast_controls() + run_readiness_artifact_controls()
               + run_input_refusal_control() + run_frozen_input_controls())
    failed = [(name, detail) for name, ok, detail in results if not ok]
    for name, ok, detail in results:
        print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else " " + detail))
    print(f"total {len(results)} checks, {len(failed)} failed")
    if failed:
        print("FAILED: " + ", ".join(name for name, _ in failed))
        return 1
    print("ALL CONTROL TESTS PASSED (no Java, no WSL, no SDK, no device)")
    return 0


if __name__ == "__main__":
    sys.exit(main())