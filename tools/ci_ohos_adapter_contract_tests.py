#!/usr/bin/env python3
"""Hosted-only tests for the Java OHOS adapter contract checks.

Each test drives a real production function in `ci_ohos_adapter_contract` over
either the committed production source or a mutated copy of it, so a check that
silently stopped detecting drift fails here. No synthetic assertion restates a
private copy of a rule the production module already owns.

Run on GitHub-hosted runners only.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

import ci_ohos_adapter_contract as adapter


class HostedGuardTests(unittest.TestCase):
    def test_refuses_outside_a_hosted_runner(self) -> None:
        saved = {key: os.environ.get(key) for key in ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT")}
        try:
            for environment in ({}, {"GITHUB_ACTIONS": "true"},
                               {"GITHUB_ACTIONS": "false", "RUNNER_ENVIRONMENT": "github-hosted"},
                               {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"}):
                os.environ.update({"GITHUB_ACTIONS": "", "RUNNER_ENVIRONMENT": ""})
                os.environ.update({k: v for k, v in environment.items()})
                with self.subTest(environment=environment):
                    with self.assertRaises(adapter.AdapterContractError) as caught:
                        adapter.require_hosted()
                    self.assertEqual(caught.exception.code, "hosted_only")
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


class RealSourceTests(unittest.TestCase):
    """The committed production source must satisfy every boundary."""

    @classmethod
    def setUpClass(cls) -> None:
        adapter.require_hosted()
        cls.receiver = adapter._strip_comments(adapter._read_source(adapter.RECEIVER))
        cls.ability = adapter._strip_comments(adapter._read_source(adapter.ABILITY))

    def test_committed_source_satisfies_every_boundary(self) -> None:
        evidence = adapter.collect()
        self.assertEqual(evidence["status"], "success")
        self.assertEqual(evidence["caller"]["callerCheck"], "exact")
        self.assertEqual(evidence["grant"]["grantSource"], "want.parameters.payloadUri")
        self.assertTrue(evidence["grant"]["analyzeNeedsNoGrant"])
        self.assertIn("caller_not_allowed", evidence["codes"]["codes"])
        self.assertIn("payload_too_large", evidence["codes"]["codes"])

    def test_real_constants_match_the_frozen_contract(self) -> None:
        result = adapter.check_constants(self.receiver, self.ability)
        self.assertEqual(result["constants"]["ALLOWED_CALLER"], "'com.azurekiln.qflistudio'")
        self.assertEqual(result["constants"]["MAX_FILES"], "64")
        self.assertEqual(result["constants"]["MAX_PATH_LENGTH"], "240")

    def test_real_parse_bounds_and_archive_bounds_are_both_present(self) -> None:
        result = adapter.check_bounds(self.receiver)
        self.assertEqual(len(result["parseBounds"]), 10)
        self.assertEqual(result["archiveBounds"], ["file_count", "payload_bytes"])

    def test_real_busy_latch_and_finally_release_are_present(self) -> None:
        result = adapter.check_busy_and_cancel(self.ability)
        self.assertEqual(result["busy"], ["running", "pendingWant"])
        self.assertEqual(result["cancelRelease"], "finally")


class DriftDetectionTests(unittest.TestCase):
    """A mutated production copy must fail the specific check that owns it."""

    @classmethod
    def setUpClass(cls) -> None:
        adapter.require_hosted()
        cls.receiver = adapter._strip_comments(adapter._read_source(adapter.RECEIVER))
        cls.ability = adapter._strip_comments(adapter._read_source(adapter.ABILITY))

    def assert_rejects(self, callable_, code: str, *arguments) -> None:
        with self.assertRaises(adapter.AdapterContractError) as caught:
            callable_(*arguments)
        self.assertEqual(caught.exception.code, code)

    def test_widened_caller_check_is_rejected(self) -> None:
        for loosened in (
            "read('callerBundle').startsWith('com.azurekiln') !== false",
            "read('callerBundle').toLowerCase() === ALLOWED_CALLER",
        ):
            mutated = self.receiver.replace(
                "read('callerBundle') !== ALLOWED_CALLER", loosened, 1)
            self.assertNotEqual(mutated, self.receiver)
            with self.subTest(loosened=loosened):
                self.assert_rejects(adapter.check_caller_auth, "caller_check_loosened", mutated)

    def test_removed_caller_refusal_is_rejected(self) -> None:
        mutated = self.receiver.replace("caller_not_allowed", "caller_not_supported", 1)
        with self.subTest(case="code"):
            self.assert_rejects(adapter.check_caller_auth, "caller_code_missing", mutated)
        mutated = self.receiver.replace("read('callerBundle') !== ALLOWED_CALLER", "false", 1)
        self.assert_rejects(adapter.check_caller_auth, "caller_check_missing", mutated)

    def test_changed_bound_constant_is_rejected(self) -> None:
        for name, changed in (("MAX_FILES", "128"), ("MAX_STDIN_BYTES", "8 * 1024"),
                              ("MIN_TIMEOUT_MS", "500"), ("MAX_PATH_LENGTH", "512")):
            mutated = self.receiver.replace(
                f"const {name} = {adapter.EXPECTED_CONSTANTS[name]};",
                f"const {name} = {changed};", 1)
            self.assertNotEqual(mutated, self.receiver)
            with self.subTest(name=name):
                self.assert_rejects(adapter.check_constants, "constant_changed",
                                    mutated, self.ability)

    def test_missing_stdin_or_timeout_bound_is_rejected(self) -> None:
        for needle, name in ((r"utf8Length(stdin) > MAX_STDIN_BYTES", "stdin_size"),):
            mutated = self.receiver.replace(needle, "false", 1)
            self.assertNotEqual(mutated, self.receiver)
            self.assert_rejects(adapter.check_bounds, "bound_missing", mutated)
        mutated = self.receiver.replace("Number.isInteger(timeout)", "true", 1)
        self.assert_rejects(adapter.check_bounds, "bound_missing", mutated)

    def test_removed_archive_bound_is_rejected(self) -> None:
        mutated = self.receiver.replace("names.length > MAX_FILES", "false", 1)
        self.assertNotEqual(mutated, self.receiver)
        self.assert_rejects(adapter.check_bounds, "bound_missing", mutated)

    def test_loosened_path_grammar_is_rejected(self) -> None:
        for needle, replacement in (
            ("path.indexOf('\\\\') >= 0", "false"),
            ("segment === '.' || segment === '..'", "false"),
            ("segment.charAt(0) === '.'", "false"),
            ("path.charAt(0) === '/'", "false"),
        ):
            mutated = self.receiver.replace(needle, replacement, 1)
            self.assertNotEqual(mutated, self.receiver, needle)
            with self.subTest(rule=needle):
                self.assert_rejects(adapter.check_path_grammar, "path_rule_missing", mutated)

    def test_busy_check_removal_or_queueing_is_rejected(self) -> None:
        mutated = self.ability.replace(
            "if (this.running || this.pendingWant !== null) {", "if (false) {", 1)
        self.assertNotEqual(mutated, self.ability)
        self.assert_rejects(adapter.check_busy_and_cancel, "busy_check_missing", mutated)
        # Queueing the second request would hang the caller instead of refusing.
        mutated = self.ability.replace("this.refuseBusy(want);", "this.pendingWant = want;", 1)
        self.assert_rejects(adapter.check_busy_and_cancel, "busy_refusal_missing", mutated)

    def test_cancel_release_must_stay_in_finally(self) -> None:
        mutated = self.ability.replace("finally {", "if (true) {", 1)
        self.assertNotEqual(mutated, self.ability)
        self.assert_rejects(adapter.check_busy_and_cancel, "cancel_release_not_final", mutated)

    def test_analyze_grant_bypass_and_core_symbol_claims_are_rejected(self) -> None:
        mutated = self.receiver.replace("if (action !== 'analyze') {", "if (true) {", 1)
        self.assertNotEqual(mutated, self.receiver)
        self.assert_rejects(adapter.check_grant, "analyze_grant_bypass", mutated, self.ability)
        claimed = self.receiver.replace(
            "export function parseRequest(", "export function hasInputReadGrant(", 1)
        self.assertNotEqual(claimed, self.receiver)
        self.assert_rejects(adapter.check_grant, "core_port_claimed", claimed, self.ability)

    def test_duplicate_caller_allowlist_in_ability_is_rejected(self) -> None:
        mutated = self.ability.replace(
            "export default class", "const ALLOWED_CALLER = 'com.azurekiln.qflistudio';\n"
            "export default class", 1)
        self.assertNotEqual(mutated, self.ability)
        self.assert_rejects(adapter.check_constants, "duplicate_caller_constant",
                            self.receiver, mutated)

    def test_removed_refusal_code_is_rejected(self) -> None:
        mutated = self.receiver.replace("caller_not_allowed", "caller_rejected", 1)
        self.assert_rejects(adapter.check_codes, "missing_code", mutated)


class ReportingTests(unittest.TestCase):
    def test_report_is_written_and_failure_is_raised_only_after_it(self) -> None:
        adapter.require_hosted()
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "nested" / "adapter.json"
            evidence = adapter.collect(report)
            written = json.loads(report.read_bytes())
            self.assertEqual(written["status"], "success")
            self.assertEqual(written["schema"], 1)
            self.assertEqual(written["scope"], "java-ohos-adapter-source-contract")
            self.assertEqual(set(written["sources"]), {"receiver", "ability"})
            self.assertEqual(written["checks"], evidence["checks"])
            self.assertEqual(len(written["checks"]), 7)

    def test_symlinked_report_target_is_refused(self) -> None:
        adapter.require_hosted()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real.json"
            target.write_text("{}", encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(target)
            with self.assertRaises(adapter.AdapterContractError) as caught:
                adapter.collect(link)
            self.assertEqual(caught.exception.code, "unsafe_report")


if __name__ == "__main__":
    unittest.main()
