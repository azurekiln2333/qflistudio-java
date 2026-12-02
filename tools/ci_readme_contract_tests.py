#!/usr/bin/env python3
"""Hosted regression tests for README structural and local-link contracts."""

from __future__ import annotations

import os
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_readme_contracts as contracts


HEADINGS = {
    "README.md": {
        "Features": "Features",
        "Platforms": "Platforms",
        "Getting started": "Getting started",
        "Privacy": "Privacy",
        "Related projects": "Related projects",
        "License": "License",
    },
    "docs/README.zh-CN.md": {
        "Features": "功能",
        "Platforms": "支持平台",
        "Getting started": "快速上手",
        "Privacy": "隐私",
        "Related projects": "相关项目",
        "License": "许可证",
    },
    "docs/README.zh-TW.md": {
        "Features": "功能",
        "Platforms": "支援平台",
        "Getting started": "快速上手",
        "Privacy": "隱私",
        "Related projects": "相關專案",
        "License": "授權",
    },
}


class ReadmeContractTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="readme-contract-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self._populate_repo()

    def _populate_repo(self):
        (self.root / "docs").mkdir(parents=True)
        (self.root / "native/openjdk/android/spawn").mkdir(parents=True)
        (self.root / "LICENSE").write_text("license\n", encoding="utf-8")
        (self.root / "docs/development.md").write_text("notes\n", encoding="utf-8")
        (self.root / "native/openjdk/android/spawn/LICENSE").write_text(
            "third-party license\n", encoding="utf-8"
        )
        for contract in contracts.CONTRACTS:
            self._write_readme(contract)

    def _write_readme(self, contract, *, headings=None, extra_links=()):
        labels = HEADINGS[contract.path]
        headings = headings or [labels[key] for key in (
            "Features", "Platforms", "Getting started", "Privacy",
            "Related projects", "License",
        )]
        lines = [
            "# Product",
            contract.language_switch,
            "Product tagline.",
            "",
        ]
        for heading in headings:
            lines.extend((f"## {heading}", "User-facing text."))
        lines.extend(("[License](../LICENSE)" if contract.path.startswith("docs/") else
                      "[License](LICENSE)",))
        for destination in extra_links:
            lines.append(f"[Extra]({destination})")
        lines.append(contract.developer_link)
        lines[-1:-1] = [""] * max(0, 40 - len(lines))
        path = self.root / contract.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def _errors(self):
        return contracts.check_repository(self.root)

    def test_complete_three_language_fixture_passes(self):
        self.assertEqual([], self._errors())

    def test_missing_required_readme_is_reported(self):
        (self.root / "docs/README.zh-TW.md").unlink()
        errors = self._errors()
        self.assertTrue(any("docs/README.zh-TW.md: required README is missing" in e
                            for e in errors), errors)

    def test_line_count_below_contract_is_reported(self):
        contract = contracts.CONTRACTS[0]
        self._write_readme(contract)
        path = self.root / contract.path
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("README.md: expected 40-100 lines" in e for e in errors), errors)

    def test_line_count_above_contract_is_reported(self):
        contract = contracts.CONTRACTS[1]
        path = self._write_readme(contract)
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(contract.developer_link,
                                     "\n".join([""] * 61) + "\n" + contract.developer_link),
                        encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("docs/README.zh-CN.md: expected 40-100 lines" in e
                            for e in errors), errors)

    def test_exact_upper_line_boundary_is_allowed(self):
        contract = contracts.CONTRACTS[0]
        path = self.root / contract.path
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(contract.developer_link,
                                     "\n".join([""] * 60) + "\n" + contract.developer_link),
                        encoding="utf-8")
        errors = self._errors()
        self.assertFalse(any("README.md: expected 40-100 lines" in e for e in errors), errors)

    def test_language_switch_must_match_exact_contract(self):
        contract = contracts.CONTRACTS[2]
        path = self.root / contract.path
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(contract.language_switch,
                                     "[English](../README.md) | 繁體中文"),
                        encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("docs/README.zh-TW.md: line 2 must match" in e
                            for e in errors), errors)

    def test_required_sections_must_appear_in_order(self):
        contract = contracts.CONTRACTS[0]
        labels = HEADINGS[contract.path]
        headings = [labels[key] for key in (
            "Platforms", "Features", "Getting started", "Privacy",
            "Related projects", "License",
        )]
        self._write_readme(contract, headings=headings)
        errors = self._errors()
        self.assertTrue(any("section is out of order" in e for e in errors), errors)

    def test_missing_required_section_is_reported(self):
        contract = contracts.CONTRACTS[1]
        labels = HEADINGS[contract.path]
        headings = [labels[key] for key in (
            "Features", "Platforms", "Getting started", "Privacy", "License",
        )]
        self._write_readme(contract, headings=headings)
        errors = self._errors()
        self.assertTrue(any("required section is missing: 相关项目" in e
                            for e in errors), errors)

    def test_unexpected_and_duplicate_sections_are_reported(self):
        contract = contracts.CONTRACTS[0]
        labels = HEADINGS[contract.path]
        headings = [labels[key] for key in (
            "Features", "Platforms", "Getting started", "Privacy",
            "Related projects", "License",
        )]
        headings.insert(1, "Build")
        headings.append("Features")
        self._write_readme(contract, headings=headings)
        errors = self._errors()
        self.assertTrue(any("unexpected section heading: Build" in e for e in errors), errors)
        self.assertTrue(any("duplicate section heading: Features" in e for e in errors), errors)

    def test_last_line_must_be_localized_developer_link(self):
        contract = contracts.CONTRACTS[0]
        path = self.root / contract.path
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(contract.developer_link, "More information."),
                        encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("final line must be the localized developer link" in e
                            for e in errors), errors)

    def test_broken_relative_inline_link_is_reported(self):
        self._write_readme(contracts.CONTRACTS[0], extra_links=("missing/file.md",))
        errors = self._errors()
        self.assertRegex(
            "\n".join(errors),
            r"(?m)^README\.md:\d+: local inline link target does not exist: missing/file\.md$",
        )

    def test_docs_relative_links_resolve_from_docs_directory(self):
        contract = contracts.CONTRACTS[1]
        self._write_readme(contract, extra_links=("LICENSE",))
        errors = self._errors()
        self.assertRegex(
            "\n".join(errors),
            r"(?m)^docs/README\.zh-CN\.md:\d+: local inline link target does not exist: LICENSE$",
        )

    def test_link_that_escapes_repository_is_rejected(self):
        self._write_readme(contracts.CONTRACTS[0], extra_links=("../outside.md",))
        errors = self._errors()
        self.assertTrue(any("local inline link escapes the repository" in e
                            for e in errors), errors)

    def test_anchor_external_links_and_code_examples_are_not_local_targets(self):
        contract = contracts.CONTRACTS[0]
        path = self.root / contract.path
        text = path.read_text(encoding="utf-8")
        text = text.replace(contract.developer_link,
                            "[Anchor](#features) [External](https://example.com/x)\n"
                            "`[Inline](missing-inline.md)`\n\n"
                            "```md\n[Example](missing-fenced.md)\n```\n\n" +
                            contract.developer_link)
        path.write_text(text, encoding="utf-8")
        errors = self._errors()
        link_errors = [e for e in errors if "local inline link" in e]
        self.assertEqual([], link_errors, errors)

    def test_empty_destination_is_reported(self):
        contract = contracts.CONTRACTS[0]
        path = self.root / contract.path
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(contract.developer_link,
                                     "[Empty]()\n" + contract.developer_link),
                        encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("local inline link has an empty target" in e
                            for e in errors), errors)


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Run README contract tests on GitHub Actions only")
    unittest.main(verbosity=2)
