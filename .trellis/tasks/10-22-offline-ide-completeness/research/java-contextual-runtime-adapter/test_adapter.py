#!/usr/bin/env python3
"""Discriminating pure tests for adapter.py using temporary synthetic fixtures.

Every fixture lives in a system temp directory. The real repository manifests,
probe, V1/V2 and batch directories are never read or written by this file.

Run:
    python test_adapter.py
Exit 0 = clean baseline normalized and every refusal detected.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from adapter import (  # noqa: E402
    AdapterError,
    SourceSpec,
    case_to_run_spec,
    load_snapshot,
)

INVENTORY_NAME = "inv.json"

SPECS = [
    SourceSpec("batch-a", "java-exercise-batch-a/manifest.json"),
    SourceSpec("batch-i", "java-exercise-batch-i/manifest.json"),
    SourceSpec("v1", "java-exercise-semantic-cases/manifest.json"),
    SourceSpec("v2", "java-exercise-v2/manifest.json"),
]

REMAINING = ["java-tutorial-001", "java-tutorial-171", "java-tutorial-203"]

REQUIRED_BLOCK = {
    "javaMajor": 17,
    "javacMajor": 17,
    "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
    "runtimeAssertions": "Explicit require throws; Java -ea is not required",
    "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
    "hostDoesNotEstablishOhos": True,
    "boundedProcessesAndConfirmedCleanupRequired": True,
}


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_json(path: str, payload) -> None:
    write(path, json.dumps(payload, ensure_ascii=False, indent=1) + "\n")


def case_text(topic: int) -> str:
    println = '        System.out.println("exercise%03d=OK");\n' % topic
    return (
        "public class Main {\n"
        "    static void require(boolean condition, String message) {\n"
        "        if (!condition) {\n"
        "            throw new AssertionError(message);\n"
        "        }\n"
        "    }\n"
        "    public static void main(String[] args) {\n"
        + println
        + "    }\n"
        "}\n"
    )


def stdout_text(topic: int) -> str:
    return "exercise%03d=OK\n" % topic


def unrun_fields(extra=None):
    payload = {
        "executionStatus": "UNRUN",
        "actualCompileExit": None,
        "actualRuntimeExit": None,
        "actualStdout": None,
        "actualStderr": None,
    }
    if extra:
        payload.update(extra)
    return payload


def batch_case(cid: str, topic: int, relpath: str, source: bytes) -> dict:
    return {
        "caseId": cid,
        "topicId": "java-tutorial-%03d" % topic,
        "topicIndex": topic,
        "kind": "positive-runtime",
        "source": relpath,
        "sourceSha256": sha(source),
        "expectedStdout": stdout_text(topic),
        "expectedCompileExit": 0,
        "expectedRuntimeExit": 0,
        **unrun_fields(),
    }


def build_baseline(root: str) -> None:
    write_json(os.path.join(root, INVENTORY_NAME), {
        "schemaVersion": 1,
        "remaining95": [
            {"id": tid, "execution": {"compile": "UNRUN", "runtime": "UNRUN", "OHOS": "UNRUN"}}
            for tid in REMAINING
        ],
        "evidence_boundary": {"unresolved_inventory_ids": []},
    })

    # batch-a: path source relative to its own manifest directory.
    src001 = case_text(1).encode("utf-8")
    write(os.path.join(root, "java-exercise-batch-a", "cases", "java-exercise-001",
                       "Main.java"), src001.decode("utf-8"))
    write_json(os.path.join(root, "java-exercise-batch-a", "manifest.json"), {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-a",
        "caseCount": 1,
        "assignedIds": ["001"],
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "javaValidityProved": False,
        "requiredExecution": REQUIRED_BLOCK,
        "cases": [batch_case("java-exercise-001", 1,
                             "cases/java-exercise-001/Main.java", src001)],
    })

    # batch-i: inline source text plus a javacArgs-only flag block.
    src203 = case_text(203).encode("utf-8")
    body203 = src203.decode("utf-8")
    write(os.path.join(root, "java-exercise-batch-i", "cases", "java-exercise-203",
                       "Main.java"), body203)
    write_json(os.path.join(root, "java-exercise-batch-i", "manifest.json"), {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-i",
        "caseCount": 1,
        "positiveCaseCount": 1,
        "negativeControlCount": 0,
        "status": "SOURCE_READY_UNRUN",
        "execution": {"compile": "UNRUN", "runtime": "UNRUN", "ohos": "UNRUN"},
        "javacArgs": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
        "cases": [{
            "caseId": "java-exercise-203",
            "topicId": 203,
            "topicIndex": 203,
            "kind": "positive",
            "source": body203[:-1],
            "sourceSha256": sha(src203),
            "expectedStdout": stdout_text(203),
            "expectedStdoutSha256": sha(stdout_text(203).encode("utf-8")),
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
            **unrun_fields(),
        }],
    })

    # v1: paths are relative to the research root; one compile-negative control.
    src252 = case_text(252).encode("utf-8")
    src252bad = case_text(252).encode("utf-8")
    write(os.path.join(root, "java-exercise-semantic-cases", "java-exercise-252",
                       "Main.java"), src252.decode("utf-8"))
    write(os.path.join(root, "java-exercise-semantic-cases",
                       "java-exercise-252-missing-return", "Main.java"), src252bad.decode("utf-8"))
    write_json(os.path.join(root, "java-exercise-semantic-cases", "manifest.json"), {
        "schemaVersion": 1,
        "baseHead": "synthetic",
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "expectedPositiveCases": 1,
        "expectedCompileNegativeCases": 1,
        "requiredExecution": REQUIRED_BLOCK,
        "cases": [
            {
                "caseId": "java-exercise-252",
                "topicId": "java-tutorial-252",
                "topicIndex": 252,
                "kind": "positive-runtime",
                "source": "java-exercise-semantic-cases/java-exercise-252/Main.java",
                "sourceSha256": sha(src252),
                "expectedStdout": stdout_text(252),
                "expectedCompileExit": 0,
                "expectedRuntimeExit": 0,
                **unrun_fields(),
            },
            {
                "caseId": "java-exercise-252-missing-return",
                "topicId": "java-tutorial-252",
                "topicIndex": 252,
                "kind": "expected-compile-rejection",
                "source": "java-exercise-semantic-cases/java-exercise-252-missing-return/Main.java",
                "sourceSha256": sha(src252bad),
                "expectedStdout": None,
                "expectedCompileExit": "nonzero",
                "expectedRuntimeExit": None,
                "expectedCompilerCode": "compiler.err.missing.ret.stmt",
                "compilerDiagnosticMode": "javac -XDrawDiagnostics for stable diagnostic code",
                **unrun_fields(),
            },
        ],
    })

    # v2: positive cases plus a separate runtime-negative control array.
    src171 = case_text(171).encode("utf-8")
    src171neg = case_text(171).encode("utf-8")
    write(os.path.join(root, "java-exercise-v2", "java-exercise-v2-171", "Main.java"),
          src171.decode("utf-8"))
    write(os.path.join(root, "java-exercise-v2", "java-exercise-v2-171-negative", "Main.java"),
          src171neg.decode("utf-8"))
    write_json(os.path.join(root, "java-exercise-v2", "manifest.json"), {
        "schemaVersion": 1,
        "task": "synthetic",
        "date": "2026-10-26",
        "status": "SOURCE_READY_UNRUN",
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "expectedPositiveCases": 1,
        "expectedCompileNegativeCases": 0,
        "negativeControlCount": 1,
        "requiredExecution": REQUIRED_BLOCK,
        "cases": [{
            "caseId": "java-exercise-v2-171",
            "topicId": "java-tutorial-171",
            "topicIndex": 171,
            "kind": "positive-runtime",
            "source": "java-exercise-v2-171/Main.java",
            "sourceSha256": sha(src171),
            "expectedStdout": stdout_text(171),
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
            **unrun_fields(),
        }],
        "negativeControls": [{
            "caseId": "java-exercise-v2-171-negative",
            "topicId": "java-tutorial-171",
            "kind": "negative-runtime",
            "source": "java-exercise-v2-171-negative/Main.java",
            "sourceSha256": sha(src171neg),
            "expectedStdout": "overflow=BufferOverflowException\n",
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
            **unrun_fields(),
        }],
    })


def load_manifest(root: str, relpath: str) -> dict:
    with open(os.path.join(root, relpath), "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_manifest(root: str, relpath: str, payload) -> None:
    write_json(os.path.join(root, relpath), payload)


BATCH_A = "java-exercise-batch-a/manifest.json"
BATCH_I = "java-exercise-batch-i/manifest.json"
V1 = "java-exercise-semantic-cases/manifest.json"
V2 = "java-exercise-v2/manifest.json"


class AdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="adapter-test-")
        self.root = self._tmp.name
        build_baseline(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def load(self, **kwargs):
        return load_snapshot(self.root, specs=SPECS, inventory_name=INVENTORY_NAME, **kwargs)

    def assert_refusal(self, code: str, mutate, needle: str | None = None) -> AdapterError:
        mutate(self.root)
        with self.assertRaises(AdapterError) as ctx:
            self.load()
        error = ctx.exception
        self.assertEqual(error.code, code, msg=f"problems={error.problems}")
        self.assertTrue(error.problems, "refusal carries no problem list")
        if needle is not None:
            joined = " | ".join(p["message"] for p in error.problems)
            self.assertIn(needle, joined)
        return error

    # -- positive baseline -------------------------------------------------

    def test_baseline_normalizes_all_four_schemas(self) -> None:
        snapshot = self.load()
        self.assertEqual(snapshot.kind, "SOURCE_ONLY_UNRUN")
        self.assertEqual(len(snapshot.positives()), 4)   # 001, 203, 171, v1-252
        self.assertEqual(len(snapshot.controls()), 2)    # v1 compile, v2 runtime
        self.assertEqual(snapshot.coverage["coverageCount"], 3)
        self.assertEqual(snapshot.coverage["remainingCount"], 3)
        self.assertTrue(snapshot.coverage["coveredExactly"])
        self.assertEqual(snapshot.coverage["v1PositiveCount"], 1)
        self.assertEqual(snapshot.coverage["controlTopics"],
                         ["java-tutorial-171", "java-tutorial-252"])

    def test_topic_id_normalization_for_int_and_string(self) -> None:
        snapshot = self.load()
        by_id = {c.case_id: c for c in snapshot.cases}
        self.assertEqual(by_id["java-exercise-203"].topic_id, "java-tutorial-203")
        self.assertEqual(by_id["java-exercise-203"].topic_index, 203)
        self.assertEqual(by_id["java-exercise-001"].topic_id, "java-tutorial-001")

    def test_source_path_base_differs_per_schema(self) -> None:
        snapshot = self.load()
        by_id = {c.case_id: c for c in snapshot.cases}
        self.assertTrue(by_id["java-exercise-001"].source_path.startswith(
            os.path.join(self.root, "java-exercise-batch-a")))
        self.assertTrue(by_id["java-exercise-252"].source_path.startswith(
            os.path.join(self.root, "java-exercise-semantic-cases")))
        self.assertTrue(by_id["java-exercise-v2-171"].source_path.startswith(
            os.path.join(self.root, "java-exercise-v2")))
        self.assertEqual(by_id["java-exercise-203"].source_mode, "inline")

    def test_control_sharing_a_positive_topic_is_not_a_duplicate(self) -> None:
        # The v2 runtime control and the v2 positive both use topic 171.
        snapshot = self.load()
        self.assertTrue(snapshot.coverage["coveredExactly"])
        roles = {c.case_id: c.role for c in snapshot.cases}
        self.assertEqual(roles["java-exercise-v2-171"], "positive")
        self.assertEqual(roles["java-exercise-v2-171-negative"], "control")

    def test_run_spec_emits_exact_bytes_and_flags(self) -> None:
        snapshot = self.load()
        case = next(c for c in snapshot.cases if c.case_id == "java-exercise-001")
        spec = case_to_run_spec(case)
        expected_text = case_text(1)
        self.assertEqual(spec["sourceBytes"], expected_text)
        self.assertEqual(spec["sourceBytesLength"], len(expected_text.encode("utf-8")))
        self.assertEqual(spec["sourceSha256"], sha(expected_text.encode("utf-8")))
        self.assertEqual(spec["expectedStdout"], "exercise001=OK\n")
        self.assertEqual(spec["expectedStdoutSha256"],
                         sha("exercise001=OK\n".encode("utf-8")))
        self.assertEqual(spec["expectedOutcome"], "compile-ok+runtime-ok")
        self.assertEqual(spec["executionStatus"], "UNRUN")
        self.assertIsNone(spec["observed"])
        self.assertTrue(spec["requiredFlags"]["complete"])
        self.assertEqual(spec["requiredFlags"]["javaMajor"], 17)
        self.assertIsNotNone(spec["manifestSha256"])

    def test_compile_negative_outcome_and_code(self) -> None:
        snapshot = self.load()
        case = next(c for c in snapshot.cases
                    if c.case_id == "java-exercise-252-missing-return")
        self.assertEqual(case.role, "control")
        self.assertEqual(case.control_kind, "compile-negative")
        self.assertEqual(case.compile_exit, "nonzero")
        self.assertIsNone(case.runtime_exit)
        self.assertEqual(case.compiler_code, "compiler.err.missing.ret.stmt")
        self.assertEqual(case.expected_outcome(), "compile-reject")

    def test_inline_schema_flags_are_recorded_as_incomplete_not_invented(self) -> None:
        snapshot = self.load()
        case = next(c for c in snapshot.cases if c.case_id == "java-exercise-203")
        self.assertFalse(case.required.complete)
        self.assertEqual(case.required.java_major, 17)          # derived from javacArgs
        self.assertIsNone(case.required.runtime_assertions)     # unknown, not fabricated
        self.assertIsNone(case.required.stdout_comparison)

    def test_no_fabricated_stable_status(self) -> None:
        snapshot = self.load()
        payload = snapshot.to_dict()
        for forbidden in ("stable", "validated", "passed", "hostGatePassed", "ohosGatePassed"):
            self.assertNotIn(forbidden, payload)
        self.assertEqual(payload["kind"], "SOURCE_ONLY_UNRUN")
        for case in snapshot.cases:
            self.assertEqual(case.execution_status, "UNRUN")
            self.assertIsNone(case_to_run_spec(case)["observed"])

    def test_snapshot_digest_is_deterministic_and_input_sensitive(self) -> None:
        first = self.load().snapshot_digest
        self.assertEqual(first, self.load().snapshot_digest)
        path = os.path.join(self.root, "java-exercise-batch-a", "cases",
                            "java-exercise-001", "Main.java")
        changed = case_text(1).replace("exercise001=OK", "exercise001=OK!")
        write(path, changed)
        manifest = load_manifest(self.root, BATCH_A)
        new_stdout = stdout_text(1).replace("exercise001=OK", "exercise001=OK!")
        manifest["cases"][0]["sourceSha256"] = sha(changed.encode("utf-8"))
        manifest["cases"][0]["expectedStdout"] = new_stdout
        save_manifest(self.root, BATCH_A, manifest)
        self.assertNotEqual(first, self.load().snapshot_digest)

    # -- refusals ----------------------------------------------------------

    def test_refuses_missing_manifest(self) -> None:
        self.assert_refusal("MISSING_MANIFEST",
                            lambda r: os.remove(os.path.join(r, BATCH_A)))

    def test_refuses_missing_source_file(self) -> None:
        self.assert_refusal("MISSING_SOURCE", lambda r: os.remove(
            os.path.join(r, "java-exercise-batch-a", "cases", "java-exercise-001",
                         "Main.java")))

    def test_refuses_stale_source_hash(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["sourceSha256"] = "0" * 64
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("STALE_SOURCE_HASH", mutate)

    def test_refuses_stale_stdout_hash(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_I)
            manifest["cases"][0]["expectedStdoutSha256"] = "1" * 64
            save_manifest(root, BATCH_I, manifest)
        self.assert_refusal("STALE_SOURCE_HASH", mutate, "expectedStdoutSha256")

    def test_refuses_embedded_source_drift(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_I)
            manifest["cases"][0]["source"] = "public class Main {}\n"
            save_manifest(root, BATCH_I, manifest)
        self.assert_refusal("EMBEDDED_SOURCE_DRIFT", mutate)

    def test_refuses_duplicate_positive_topic(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V2)
            duplicate = dict(manifest["cases"][0])
            manifest["cases"].append(duplicate)
            manifest["expectedPositiveCases"] = len(manifest["cases"])
            save_manifest(root, V2, manifest)
        self.assert_refusal("DUPLICATE_POSITIVE_TOPIC", mutate)

    def test_refuses_malformed_case_status(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V2)
            manifest["cases"][0]["executionStatus"] = "RUNTIME_OK"
            save_manifest(root, V2, manifest)
        self.assert_refusal("MALFORMED_STATUS", mutate)

    def test_refuses_manifest_level_invented_success(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["hostGatePassed"] = True
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("INVENTED_SUCCESS", mutate, "hostGatePassed")

    def test_refuses_recorded_run_output(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["actualStdout"] = "exercise001=OK\n"
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("INVENTED_SUCCESS", mutate, "actualStdout")

    def test_refuses_manifest_status_claiming_success(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V1)
            manifest["executionStatus"] = "PASSED"
            save_manifest(root, V1, manifest)
        self.assert_refusal("INVENTED_SUCCESS", mutate)

    def test_refuses_missing_remaining_context(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V2)
            manifest["cases"] = []
            manifest["expectedPositiveCases"] = 0
            save_manifest(root, V2, manifest)
        self.assert_refusal("COVERAGE_DRIFT", mutate, "without a positive case")

    def test_refuses_positive_outside_inventory(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["topicId"] = "java-tutorial-999"
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("COVERAGE_DRIFT", mutate, "outside the remaining inventory")

    def test_refuses_control_as_only_case_for_remaining_context(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V2)
            manifest["cases"][0]["topicId"] = "java-tutorial-999"
            save_manifest(root, V2, manifest)
        self.assert_refusal("COVERAGE_DRIFT", mutate,
                            "a control cannot be the only case")

    def test_refuses_v1_positive_inside_inventory(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V1)
            manifest["cases"][0]["topicId"] = "java-tutorial-001"
            save_manifest(root, V1, manifest)
        # Moving a V1 positive onto a remaining topic breaks two rules at once:
        # it duplicates the batch-a positive and it drags V1 into the inventory.
        error = self.assert_refusal("DUPLICATE_POSITIVE_TOPIC", mutate)
        codes = {problem["code"] for problem in error.problems}
        self.assertIn("COVERAGE_DRIFT", codes)
        self.assertIn("V1 positives overlap",
                      " | ".join(p["message"] for p in error.problems))

    def test_refuses_v1_positive_inside_inventory_without_duplicate(self) -> None:
        def mutate(root):
            # Move the batch-a positive off its topic, then let the V1 positive
            # take that remaining topic. No duplicate now exists, so only the
            # V1-overlap rule can fire.
            batch_a = load_manifest(root, BATCH_A)
            batch_a["cases"][0]["topicId"] = "java-tutorial-500"
            save_manifest(root, BATCH_A, batch_a)
            manifest = load_manifest(root, V1)
            manifest["cases"][0]["topicId"] = "java-tutorial-001"
            save_manifest(root, V1, manifest)
        self.assert_refusal("COVERAGE_DRIFT", mutate, "V1 positives overlap")

    def test_refuses_inventory_execution_drift(self) -> None:
        def mutate(root):
            inventory = load_manifest(root, INVENTORY_NAME)
            inventory["remaining95"][0]["execution"]["compile"] = "COMPILE_OK"
            save_manifest(root, INVENTORY_NAME, inventory)
        self.assert_refusal("INVENTORY_DRIFT", mutate)

    def test_refuses_unresolved_inventory_ids(self) -> None:
        def mutate(root):
            inventory = load_manifest(root, INVENTORY_NAME)
            inventory["evidence_boundary"]["unresolved_inventory_ids"] = ["java-tutorial-999"]
            save_manifest(root, INVENTORY_NAME, inventory)
        self.assert_refusal("INVENTORY_DRIFT", mutate)

    def test_refuses_missing_inventory(self) -> None:
        self.assert_refusal("INVENTORY_DRIFT",
                            lambda r: os.remove(os.path.join(r, INVENTORY_NAME)))

    def test_refuses_compile_negative_without_compiler_code(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V1)
            del manifest["cases"][1]["expectedCompilerCode"]
            save_manifest(root, V1, manifest)
        self.assert_refusal("MALFORMED_STATUS", mutate)

    def test_refuses_compile_negative_with_zero_exit(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, V1)
            manifest["cases"][1]["expectedCompileExit"] = 0
            save_manifest(root, V1, manifest)
        self.assert_refusal("MALFORMED_STATUS", mutate)

    def test_refuses_positive_stdout_without_newline(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["expectedStdout"] = "exercise001=OK"
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("MALFORMED_STATUS", mutate, "newline")

    def test_refuses_unknown_kind(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["kind"] = "maybe-positive"
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("MALFORMED_STATUS", mutate)

    def test_refuses_unsafe_source_path(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["cases"][0]["source"] = "../escape/Main.java"
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("INVALID_SOURCE_PATH", mutate)

    def test_refuses_case_count_mismatch(self) -> None:
        def mutate(root):
            manifest = load_manifest(root, BATCH_A)
            manifest["caseCount"] = 5
            save_manifest(root, BATCH_A, manifest)
        self.assert_refusal("COUNT_MISMATCH", mutate)

    def test_strict_flags_refuses_incomplete_required_execution(self) -> None:
        with self.assertRaises(AdapterError) as ctx:
            self.load(strict_flags=True)
        self.assertEqual(ctx.exception.code, "INCOMPLETE_FLAGS")
        self.assertTrue(any("java-exercise-203" in p["message"]
                            for p in ctx.exception.problems))

    def test_default_load_accepts_incomplete_flags_but_keeps_them_visible(self) -> None:
        snapshot = self.load()
        case = next(c for c in snapshot.cases if c.case_id == "java-exercise-203")
        self.assertFalse(case.required.complete)
        self.assertFalse(case_to_run_spec(case)["requiredFlags"]["complete"])


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(AdapterTests)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print(f"adapter tests OK: {result.testsRun} tests, all passed")
        return 0
    print(f"adapter tests FAILED: {len(result.failures)} failures, "
          f"{len(result.errors)} errors")
    return 1


if __name__ == "__main__":
    sys.exit(main())