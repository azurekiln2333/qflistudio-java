#!/usr/bin/env python3
"""Exercise the real Core preparation helper on GitHub-hosted Linux only.

The workflow must prepare the accepted producer checkout and SDK, then export
QFLI_TOOLCHAIN_CORE_ROOT and QFLI_FLUTTER_ROOT. This suite neither bootstraps
nor downloads either input. Producer success always uses the actual generate()
helper and its Dart generation/check commands, never a substituted producer.
Negative source mutations and Git writes are confined to hosted scratch clones.
Capability grammar coverage belongs to the existing asset/Core suites.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

if (os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or sys.platform != "linux"):
    raise RuntimeError("Core helper tests require a GitHub-hosted Linux runner")

# Importing the production helper must not write bytecode into the checkout.
sys.dont_write_bytecode = True
REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_java_toolchain_core as producer


ACCEPTED_CORE = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
ACCEPTED_PRODUCER = "tool/interop/canonicalize_capabilities.dart"
ACCEPTED_BLOB = "a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd"
PATH_FIELDS = ("source", "output", "digest", "report")
FILE_FIELDS = (*PATH_FIELDS, "generate_log", "check_log")


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def snapshot(directory: Path) -> dict:
    """Include directories and links so preflight cannot hide partial writes."""
    result = {}
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory).as_posix()
        if path.is_symlink():
            result[relative] = ("link", os.readlink(path))
        elif path.is_file():
            result[relative] = ("file", path.read_bytes())
        elif path.is_dir():
            result[relative] = ("directory",)
        else:
            raise AssertionError(f"Unexpected scratch entry: {relative}")
    return result


class CoreHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = Path(os.environ["QFLI_TOOLCHAIN_CORE_ROOT"])
        cls.sdk = Path(os.environ["QFLI_FLUTTER_ROOT"])
        if not cls.core.is_absolute() or not cls.sdk.is_absolute():
            raise RuntimeError("Workflow Core and SDK exports must be absolute")
        if not (cls.sdk / "bin/dart").is_file():
            raise RuntimeError("Workflow must prepare QFLI_FLUTTER_ROOT/bin/dart")
        if (producer.CORE_REF, producer.PRODUCER, producer.PRODUCER_BLOB) != (
            ACCEPTED_CORE, ACCEPTED_PRODUCER, ACCEPTED_BLOB,
        ):
            raise RuntimeError("Helper does not select the accepted dedicated producer")
        producer.verify_source(cls.core)
        cls.temporary = tempfile.TemporaryDirectory(
            prefix="java-core-helper-", dir=os.environ["RUNNER_TEMP"],
        )
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.scratch = Path(cls.temporary.name)
        cls.original = (REPOSITORY / "toolchain/capabilities.json").read_bytes()

        # The shared valid pair is produced by the real helper once, not Python.
        baseline = cls.scratch / "real-core-baseline"
        baseline.mkdir()
        source = baseline / "input.json"
        output = baseline / "capabilities.json"
        digest = baseline / "capabilities.sha256"
        report = baseline / "generation.json"
        source.write_bytes(cls.original)
        producer.generate(cls.core, source, output, digest, report)
        if source.read_bytes() != cls.original:
            raise AssertionError("Real baseline generation changed its raw input")
        cls.canonical = output.read_bytes()
        cls.digest = digest.read_bytes()
        cls.success_receipt = report.read_bytes()
        cls.generate_log = (baseline / "capabilities-generate.log").read_bytes()
        cls.check_log = (baseline / "capabilities-check.log").read_bytes()
        if cls.digest != sha256(cls.canonical).encode("ascii"):
            raise AssertionError("Real baseline producer returned a mismatched pair")

    def setUp(self) -> None:
        self.root = self.scratch / self._testMethodName
        self.root.mkdir()

    def case(self, name: str, *, raw: bytes | None = None,
             seeded: bool = False, logs: bool = False) -> SimpleNamespace:
        directory = self.root / name
        directory.mkdir()
        paths = SimpleNamespace(
            directory=directory, source=directory / "input.json",
            output=directory / "capabilities.json",
            digest=directory / "capabilities.sha256",
            report=directory / "generation.json",
            generate_log=directory / "capabilities-generate.log",
            check_log=directory / "capabilities-check.log",
        )
        paths.source.write_bytes(self.original if raw is None else raw)
        if seeded:
            paths.output.write_bytes(self.canonical)
            paths.digest.write_bytes(self.digest)
            paths.report.write_bytes(self.success_receipt)
        if logs:
            paths.generate_log.write_bytes(self.generate_log)
            paths.check_log.write_bytes(self.check_log)
        return paths

    def generate(self, paths: SimpleNamespace, *, core: Path | None = None) -> None:
        producer.generate(self.core if core is None else core, *(
            getattr(paths, field) for field in PATH_FIELDS
        ))

    def receipt(self, paths: SimpleNamespace) -> dict:
        return json.loads(paths.report.read_bytes())

    def expected_identity(self, raw: bytes) -> dict:
        return {
            "sourceRevision": ACCEPTED_CORE,
            "producerPath": ACCEPTED_PRODUCER,
            "producerBlob": ACCEPTED_BLOB,
            "inputSha256": sha256(raw),
        }

    def assert_command_log(self, paths: SimpleNamespace, *, check: bool) -> None:
        command = [
            str(self.sdk / "bin/dart"), "run", ACCEPTED_PRODUCER,
            "--input", str(paths.source), "--output", str(paths.output),
            "--digest-output", str(paths.digest),
        ]
        if check:
            command.append("--check")
        log = paths.check_log if check else paths.generate_log
        self.assertEqual(log.read_text(encoding="utf-8").splitlines()[0],
                         "Command: " + repr(command))

    def assert_preflight_refusal(self, paths: SimpleNamespace,
                                 *, core: Path | None = None,
                                 reason: str | None = None) -> None:
        before = snapshot(paths.directory)
        with self.assertRaises(RuntimeError) as caught:
            self.generate(paths, core=core)
        if reason is not None:
            self.assertIn(reason, str(caught.exception))
        self.assertEqual(snapshot(paths.directory), before,
                         "Preflight refusal changed input, pair, receipt or logs")

    def isolated_core(self) -> Path:
        """Only invoked by this guarded hosted suite; never alters accepted Core."""
        directory = self.root / "isolated-core"
        subprocess.run(
            ["git", "clone", "--quiet", "--local", "--no-hardlinks",
             "--no-checkout", str(self.core), str(directory)],
            check=True, capture_output=True, timeout=120,
        )
        subprocess.run(
            ["git", "-C", str(directory), "checkout", "--quiet", "--detach",
             ACCEPTED_CORE],
            check=True, capture_output=True, timeout=120,
        )
        producer.verify_source(directory)
        return directory

    def test_actual_generation_preserves_raw_and_returns_exact_checked_pair(self) -> None:
        raw = b" \r\n\t" + self.original + b"\n\t "
        paths = self.case("raw-whitespace", raw=raw)
        self.generate(paths)

        self.assertEqual(paths.source.read_bytes(), raw)
        self.assertEqual(paths.output.read_bytes(), self.canonical)
        self.assertEqual(paths.digest.read_bytes(), self.digest)
        self.assertEqual(self.digest, sha256(self.canonical).encode("ascii"))
        self.assertEqual(len(self.digest), 64)
        self.assertFalse(self.canonical.endswith(b"\n"))
        self.assertNotEqual(raw, self.canonical)
        self.assertEqual(json.loads(self.canonical), json.loads(self.original))
        self.assertEqual(self.receipt(paths), {
            **self.expected_identity(raw), "status": "generated_and_checked",
            "capabilitiesSha256": self.digest.decode("ascii"),
            "capabilitiesBytes": len(self.canonical),
        })
        self.assert_command_log(paths, check=False)
        self.assert_command_log(paths, check=True)
        self.assertEqual({path.name for path in paths.directory.iterdir()}, {
            "input.json", "capabilities.json", "capabilities.sha256",
            "generation.json", "capabilities-generate.log", "capabilities-check.log",
        })
        producer.verify_source(self.core)

    def test_invalid_raw_cannot_reuse_a_stale_pair_or_success_receipt(self) -> None:
        # Two helper-wiring representatives, not another capability grammar suite.
        duplicate = b'"schema":1'
        numeric = b'"revision":1'
        self.assertEqual(self.original.count(duplicate), 1)
        self.assertEqual(self.original.count(numeric), 1)
        cases = {
            "decoded-duplicate": self.original.replace(
                duplicate, b'"schema":1,"\\u0073chema":1', 1,
            ),
            "numeric-lexeme": self.original.replace(numeric, b'"revision":1e0', 1),
        }
        for name, invalid in cases.items():
            with self.subTest(name=name):
                raw = b"\n\t" + invalid + b"\r\n"
                paths = self.case(name, raw=raw, seeded=True)
                with self.assertRaises(RuntimeError):
                    self.generate(paths)
                self.assertEqual(paths.source.read_bytes(), raw)
                self.assertEqual(paths.output.read_bytes(), self.canonical)
                self.assertEqual(paths.digest.read_bytes(), self.digest)
                receipt = self.receipt(paths)
                error = receipt.get("error")
                self.assertIsInstance(error, str)
                self.assertTrue(error)
                self.assertEqual(receipt, {
                    **self.expected_identity(raw), "status": "failed", "error": error,
                })
                self.assert_command_log(paths, check=False)
                self.assertFalse(paths.check_log.exists(),
                                 "Failed generation must not advance to --check")

    def test_all_file_aliases_fail_before_any_producer_or_evidence_write(self) -> None:
        for mode in ("same-path", "hardlink", "symlink"):
            for left, right in itertools.combinations(FILE_FIELDS, 2):
                # Fixed log names cannot be the same lexical path, but can link.
                if mode == "same-path" and left not in PATH_FIELDS:
                    continue
                with self.subTest(mode=mode, left=left, right=right):
                    paths = self.case(f"{mode}-{left}-{right}", seeded=True, logs=True)
                    left_path, right_path = getattr(paths, left), getattr(paths, right)
                    if mode == "same-path":
                        setattr(paths, left, right_path)
                    else:
                        left_path.unlink()
                        if mode == "hardlink":
                            os.link(right_path, left_path)
                        else:
                            left_path.symlink_to(right_path)
                    self.assert_preflight_refusal(paths)

    def test_linked_ancestors_including_hidden_dot_segments_fail_before_writes(self) -> None:
        for field in PATH_FIELDS:
            for hidden in (False, True):
                with self.subTest(field=field, hidden=hidden):
                    paths = self.case(f"{field}-{hidden}", seeded=True, logs=True)
                    link = paths.directory / "linked-parent"
                    link.symlink_to(paths.directory, target_is_directory=True)
                    target = getattr(paths, field)
                    aliased = link / target.name
                    if hidden:
                        aliased = link / ".." / paths.directory.name / target.name
                    setattr(paths, field, aliased)
                    self.assert_preflight_refusal(paths)

    def test_ancestor_overlaps_fail_before_any_write(self) -> None:
        for ancestor, child in itertools.permutations(PATH_FIELDS, 2):
            with self.subTest(ancestor=ancestor, child=child):
                paths = self.case(f"{ancestor}-{child}", seeded=True, logs=True)
                setattr(paths, child, getattr(paths, ancestor) / "nested.json")
                self.assert_preflight_refusal(paths)

    def test_relative_paths_fail_before_writes(self) -> None:
        for field in PATH_FIELDS:
            with self.subTest(field=field):
                paths = self.case(field, seeded=True, logs=True)
                setattr(paths, field, Path("relative-core-helper-fixture") / field)
                self.assert_preflight_refusal(paths, reason="absolute")
        paths = self.case("relative-core", seeded=True, logs=True)
        self.assert_preflight_refusal(paths, core=Path("relative-core-helper-fixture"),
                                      reason="absolute")

    def test_wrong_checkout_fails_before_producer_or_evidence_writes(self) -> None:
        fixture = self.isolated_core()
        # Make a different real commit in the disposable hosted clone only.
        subprocess.run(
            ["git", "-C", str(fixture), "-c", "user.name=Hosted fixture",
             "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
             "commit", "--quiet", "--allow-empty", "-m", "Fixture wrong Core checkout"],
            check=True, capture_output=True, timeout=30,
        )
        paths = self.case("wrong-head", seeded=True, logs=True)
        self.assert_preflight_refusal(paths, core=fixture, reason="HEAD")

    def test_source_drift_and_override_fail_in_an_isolated_checkout(self) -> None:
        fixture = self.isolated_core()
        tracked = subprocess.check_output(
            ["git", "-C", str(fixture), "ls-files", "--", "lib", "tool", "vendor"],
            timeout=30,
        ).decode("utf-8").splitlines()
        mutations = [("producer", ACCEPTED_PRODUCER), ("pubspec", "pubspec.yaml")]
        for boundary in ("lib", "tool", "vendor"):
            candidates = [relative for relative in tracked
                          if relative.startswith(boundary + "/")
                          and relative != ACCEPTED_PRODUCER
                          and (fixture / relative).is_file()
                          and not (fixture / relative).is_symlink()]
            self.assertTrue(candidates, f"No tracked {boundary} source fixture")
            mutations.append((boundary, candidates[0]))
        for name, relative in mutations:
            with self.subTest(boundary=name):
                source = fixture / relative
                original = source.read_bytes()
                source.write_bytes(original + b"\nsource-drift-fixture\n")
                try:
                    paths = self.case(name, seeded=True, logs=True)
                    self.assert_preflight_refusal(paths, core=fixture)
                    self.assertEqual(source.read_bytes(), original + b"\nsource-drift-fixture\n")
                finally:
                    source.write_bytes(original)
        override = fixture / "pubspec_overrides.yaml"
        self.assertFalse(override.exists())
        override.write_bytes(b"dependency_overrides: {}\n")
        paths = self.case("override", seeded=True, logs=True)
        self.assert_preflight_refusal(paths, core=fixture, reason="dependency declarations")
        self.assertEqual(override.read_bytes(), b"dependency_overrides: {}\n")
        producer.verify_source(self.core)

    def test_core_internal_outputs_are_rejected_without_touching_source(self) -> None:
        fixture = self.isolated_core()
        source = fixture / ACCEPTED_PRODUCER
        original = source.read_bytes()
        for field in PATH_FIELDS:
            with self.subTest(field=field):
                paths = self.case(field, seeded=True, logs=True)
                setattr(paths, field, source)
                try:
                    self.assert_preflight_refusal(paths, core=fixture)
                    self.assertEqual(source.read_bytes(), original)
                finally:
                    source.write_bytes(original)
        producer.verify_source(self.core)

    def test_external_writers_cannot_hardlink_to_protected_core_source(self) -> None:
        fixture = self.isolated_core()
        source = fixture / ACCEPTED_PRODUCER
        original = source.read_bytes()
        for field in ("output", "digest", "report", "generate_log", "check_log"):
            with self.subTest(field=field):
                paths = self.case(field, seeded=True, logs=True)
                alias = getattr(paths, field)
                alias.unlink()
                os.link(source, alias)
                try:
                    producer.verify_source(fixture)
                    self.assert_preflight_refusal(paths, core=fixture)
                    self.assertEqual(source.read_bytes(), original)
                finally:
                    alias.unlink()
                    source.write_bytes(original)
        producer.verify_source(self.core)

    def test_linked_core_root_is_refused_without_touching_the_accepted_root(self) -> None:
        fixture = self.isolated_core()
        link = self.root / "linked-core-root"
        link.symlink_to(fixture, target_is_directory=True)
        paths = self.case("linked-core", seeded=True, logs=True)
        self.assert_preflight_refusal(paths, core=link)
        producer.verify_source(self.core)

    def test_host_guard_precedes_source_reads_setup_and_generation(self) -> None:
        environments = (
            {"GITHUB_ACTIONS": "false", "RUNNER_ENVIRONMENT": "github-hosted"},
            {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"},
            {"GITHUB_ACTIONS": "", "RUNNER_ENVIRONMENT": ""},
        )
        for index, environment in enumerate(environments):
            with self.subTest(environment=environment):
                paths = self.case(str(index), seeded=True, logs=True)
                missing_core = paths.directory / "missing-core"
                setup_output = paths.directory / "setup-must-not-exist"
                before = snapshot(paths.directory)
                # Only environment admission is controlled; producer is never mocked.
                with mock.patch.dict(os.environ, environment):
                    self.assert_preflight_refusal(
                        paths, core=missing_core, reason="GitHub-hosted",
                    )
                    with self.assertRaisesRegex(RuntimeError, "GitHub-hosted"):
                        producer.setup(missing_core, setup_output)
                self.assertEqual(snapshot(paths.directory), before)
                self.assertFalse(setup_output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
