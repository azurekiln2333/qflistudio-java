#!/usr/bin/env python3
"""Check structural README contracts and local inline-link targets."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


@dataclass(frozen=True)
class ReadmeContract:
    path: str
    language_switch: str
    required_headings: tuple[str, ...]
    optional_headings: tuple[str, ...]
    developer_link: str


CONTRACTS = (
    ReadmeContract(
        path="README.md",
        language_switch=(
            "English | [简体中文](docs/README.zh-CN.md) | "
            "[繁體中文](docs/README.zh-TW.md)"
        ),
        required_headings=(
            "Features",
            "Platforms",
            "Getting started",
            "Privacy",
            "Related projects",
            "License",
        ),
        optional_headings=("Screenshots", "Not supported"),
        developer_link=(
            "Developer documentation: "
            "[docs/development.md](docs/development.md)"
        ),
    ),
    ReadmeContract(
        path="docs/README.zh-CN.md",
        language_switch=(
            "[English](../README.md) | 简体中文 | "
            "[繁體中文](README.zh-TW.md)"
        ),
        required_headings=(
            "功能",
            "支持平台",
            "快速上手",
            "隐私",
            "相关项目",
            "许可证",
        ),
        optional_headings=("截图", "不支持"),
        developer_link="开发文档：[development.md](development.md)",
    ),
    ReadmeContract(
        path="docs/README.zh-TW.md",
        language_switch=(
            "[English](../README.md) | [简体中文](README.zh-CN.md) | 繁體中文"
        ),
        required_headings=(
            "功能",
            "支援平台",
            "快速上手",
            "隱私",
            "相關專案",
            "授權",
        ),
        optional_headings=("螢幕截圖", "不支援"),
        developer_link="開發文件：[development.md](development.md)",
    ),
)

HEADING_RE = re.compile(r"^##\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_LINK_RE = re.compile(r"\[([^\]\n]*)\]\(([^)\n]*)\)")
INLINE_CODE_START_RE = re.compile(r"(?<!\\)`+")


def _visible_markdown_lines(text: str):
    """Yield line numbers and lines outside fenced code blocks."""
    fence_char = None
    fence_size = 0
    for line_number, line in enumerate(text.splitlines(), start=1):
        fence = FENCE_RE.match(line)
        if fence_char is None:
            if fence:
                marker = fence.group(1)
                fence_char, fence_size = marker[0], len(marker)
                continue
            yield line_number, line
            continue
        if fence:
            marker = fence.group(1)
            suffix = fence.group(2)
            if (marker[0] == fence_char and len(marker) >= fence_size
                    and not suffix.strip()):
                fence_char = None
                fence_size = 0


def _mask_inline_code(line: str) -> str:
    """Blank matched inline-code spans while preserving Markdown link offsets."""
    characters = list(line)
    cursor = 0
    while cursor < len(line):
        opening = INLINE_CODE_START_RE.search(line, cursor)
        if opening is None:
            break
        marker = opening.group(0)
        closing = re.search(r"(?<!\\)" + re.escape(marker) + r"(?!`)", line[opening.end():])
        if closing is None:
            cursor = opening.end()
            continue
        end = opening.end() + closing.end()
        for index in range(opening.start(), end):
            if characters[index] != "\t":
                characters[index] = " "
        cursor = end
    return "".join(characters)


def _local_target(raw_destination: str) -> str | None:
    """Return a local path from an inline-link destination, or None if external."""
    destination = raw_destination.strip()
    if not destination:
        return ""
    if destination.startswith("#"):
        return None
    if destination.startswith("<"):
        closing = destination.find(">")
        if closing < 0:
            return destination
        destination = destination[1:closing]
    else:
        destination = destination.split(None, 1)[0]

    parsed = urlsplit(destination)
    if parsed.scheme or parsed.netloc:
        return None
    return unquote(parsed.path)


def _validate_headings(contract: ReadmeContract, text: str) -> list[str]:
    errors = []
    headings = []
    for line_number, line in _visible_markdown_lines(text):
        match = HEADING_RE.match(line)
        if match:
            headings.append((line_number, match.group(1)))

    expected = contract.required_headings
    allowed = set(expected) | set(contract.optional_headings)
    seen = {}
    previous_rank = -1
    canonical = (*contract.optional_headings[:1], *expected[:4],
                 *contract.optional_headings[1:], *expected[4:])
    ranks = {heading: index for index, heading in enumerate(canonical)}
    for line_number, heading in headings:
        if heading not in allowed:
            errors.append(
                f"{contract.path}:{line_number}: unexpected section heading: {heading}"
            )
            continue
        if heading in seen:
            errors.append(
                f"{contract.path}:{line_number}: duplicate section heading: {heading}"
            )
            continue
        seen[heading] = line_number
        rank = ranks[heading]
        if rank <= previous_rank:
            errors.append(
                f"{contract.path}:{line_number}: section is out of order: {heading}"
            )
        previous_rank = max(previous_rank, rank)

    for heading in expected:
        if heading not in seen:
            errors.append(f"{contract.path}: required section is missing: {heading}")
    return errors


def _validate_links(contract: ReadmeContract, text: str, source: Path, root: Path) -> list[str]:
    errors = []
    root = root.resolve()
    for line_number, line in _visible_markdown_lines(text):
        visible = _mask_inline_code(line)
        for match in INLINE_LINK_RE.finditer(visible):
            local_path = _local_target(match.group(2))
            if local_path is None:
                continue
            if not local_path:
                errors.append(
                    f"{contract.path}:{line_number}: local inline link has an empty target"
                )
                continue
            candidate = (source.parent / local_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                errors.append(
                    f"{contract.path}:{line_number}: local inline link escapes the repository: "
                    f"{match.group(2).strip()}"
                )
                continue
            if not candidate.exists():
                errors.append(
                    f"{contract.path}:{line_number}: local inline link target does not exist: "
                    f"{match.group(2).strip()}"
                )
    return errors


def check_repository(root: Path) -> list[str]:
    """Return structural and local-target errors for the three user READMEs."""
    root = Path(root).resolve()
    errors = []
    for contract in CONTRACTS:
        path = root / contract.path
        if not path.is_file():
            errors.append(f"{contract.path}: required README is missing")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"{contract.path}: cannot read README as UTF-8: {error}")
            continue

        lines = text.splitlines()
        if not 40 <= len(lines) <= 100:
            errors.append(
                f"{contract.path}: expected 40-100 lines, found {len(lines)}"
            )
        if not lines or not lines[0].startswith("# "):
            errors.append(f"{contract.path}: first line must be a level-one title")
        if len(lines) < 2 or lines[1] != contract.language_switch:
            errors.append(
                f"{contract.path}: line 2 must match the exact language switch"
            )
        if not lines or lines[-1] != contract.developer_link:
            errors.append(
                f"{contract.path}: final line must be the localized developer link"
            )

        errors.extend(_validate_headings(contract, text))
        errors.extend(_validate_links(contract, text, path, root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root (defaults to the checkout containing this script)",
    )
    args = parser.parse_args(argv)
    if os.environ.get("GITHUB_ACTIONS") != "true":
        parser.error("Run README contract checks on GitHub Actions only")
    errors = check_repository(args.root)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("README structural contracts and local inline links passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
