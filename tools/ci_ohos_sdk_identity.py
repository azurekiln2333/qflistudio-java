#!/usr/bin/env python3
"""Collect bounded identity declarations from an already restored OHOS SDK.

The caller owns checksum verification/restoration of the SDK archive. This
module performs no downloads, dependency setup, compiler invocation or runtime
probe. A successful report proves selected declaration bytes, not upstream
source ancestry, OS caller provenance, native scalar types or device behavior.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat


SOURCE_ROOT = "default/openharmony/ets/api"
METADATA_PATH = "default/sdk-pkg.json"
DECLARATION_PATHS = (
    "@ohos.app.ability.Want.d.ts",
    "@ohos.bundle.bundleManager.d.ts",
    "bundleManager/BundleInfo.d.ts",
    "bundleManager/ApplicationInfo.d.ts",
)
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_EXCERPT_LINES = 32
MAX_EXCERPT_BYTES = 8192
MAX_REPORT_BYTES = 65536
_MAX_NESTING = 128

_LIMITATIONS = (
    "Declaration evidence from an already restored SDK; the caller verifies the archive.",
    "No upstream source-commit mapping, compiler result or device execution is established.",
    "Want documentation describes callerToken as string; reviewed framework source sets int32. "
    "The actual device scalar and cold/warm reserved-field overwrite remain unverified.",
    "callerToken is the documented OS key, not callerTokenId or protocol sessionToken. "
    "Cross-device caller authentication is not established.",
)


class SDKIdentityError(ValueError):
    """A bounded failure with no absolute paths or raw exception text."""

    def __init__(self, code: str, path: str = "", symbol: str = ""):
        self.code = code
        self.path = path
        self.symbol = symbol
        super().__init__(": ".join(value for value in (code, path, symbol) if value))


def _absolute(path: Path) -> Path:
    value = Path(path)
    if ".." in value.parts:
        raise SDKIdentityError("unsafe_path")
    return Path(os.path.abspath(value))


def _is_link(status: os.stat_result) -> bool:
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def _check_chain(path: Path, *, relative: str = "", missing: bool = False) -> None:
    """Reject linked ancestors, special files and unresolved traversal."""
    current = Path(path.anchor)
    for index, part in enumerate(path.parts[1:]):
        current /= part
        try:
            status = current.lstat()
        except FileNotFoundError:
            if missing:
                return
            raise SDKIdentityError("missing_file", relative) from None
        if _is_link(status):
            raise SDKIdentityError("unsafe_path", relative)
        if index < len(path.parts) - 2 and not stat.S_ISDIR(status.st_mode):
            raise SDKIdentityError("unsafe_path", relative)


def _prepare_report(path: Path, sdk_home: Path) -> Path:
    report = _absolute(path)
    # Even an invalid source root must not permit overwriting SDK inputs.
    lexical_sdk = Path(os.path.abspath(Path(sdk_home)))
    try:
        resolved_sdk = Path(os.path.realpath(lexical_sdk))
    except (OSError, ValueError):
        resolved_sdk = lexical_sdk
    if (report == lexical_sdk or report.is_relative_to(lexical_sdk)
            or report == resolved_sdk or report.is_relative_to(resolved_sdk)):
        raise SDKIdentityError("unsafe_path")
    _check_chain(report, missing=True)
    if report.exists():
        status = report.lstat()
        if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
            raise SDKIdentityError("unsafe_path")
    return report


def _fingerprint(status: os.stat_result) -> tuple:
    return (status.st_dev, status.st_ino, status.st_mode, status.st_size,
            status.st_nlink, status.st_mtime_ns, status.st_ctime_ns)


def _read(root: Path, relative: str) -> bytes:
    path = root / relative
    _check_chain(path, relative=relative)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise SDKIdentityError("unsafe_path", relative)
    if before.st_size > MAX_FILE_BYTES:
        raise SDKIdentityError("source_too_large", relative)
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if _fingerprint(before) != _fingerprint(opened):
            raise SDKIdentityError("file_changed", relative)
        raw = stream.read(MAX_FILE_BYTES + 1)
        after = os.fstat(stream.fileno())
    if len(raw) > MAX_FILE_BYTES:
        raise SDKIdentityError("source_too_large", relative)
    _check_chain(path, relative=relative)
    if (_fingerprint(opened) != _fingerprint(after)
            or _fingerprint(after) != _fingerprint(path.lstat())
            or len(raw) != after.st_size):
        raise SDKIdentityError("file_changed", relative)
    return raw


def _identity(relative: str, raw: bytes) -> dict:
    return {"path": relative, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def _text(raw: bytes, relative: str) -> str:
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise SDKIdentityError("invalid_utf8", relative) from None


def _metadata(raw: bytes) -> int:
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError("duplicate")
            result[key] = value
        return result

    def reject(_value):
        raise ValueError("non-integer")

    try:
        value = json.loads(_text(raw, METADATA_PATH), object_pairs_hook=pairs,
                           parse_float=reject, parse_constant=reject)
        data = value.get("data") if isinstance(value, dict) else None
        api = data.get("apiVersion") if isinstance(data, dict) else None
        if isinstance(api, str) and re.fullmatch(r"[1-9][0-9]{0,9}", api):
            api = int(api)
        if type(api) is not int or not 1 <= api <= 2147483647:
            raise ValueError("api")
    except SDKIdentityError:
        raise
    except (ValueError, RecursionError):
        raise SDKIdentityError("invalid_metadata", METADATA_PATH) from None
    return api


@dataclass(frozen=True)
class _Scope:
    start: int
    end: int
    depth: int


class _Source:
    """Small declaration recognizer, not a TypeScript compiler or evaluator.

    Comments and quoted literals are masked before structural matching. Only
    direct members of the expected top-level named scope count as evidence.
    Conditional dynamic/static source comments are not executed.
    """

    def __init__(self, text: str, record: dict):
        self.text = text
        self.record = record
        self.path = record["path"]
        self.lines = text.split("\n")
        self.lines = [line.removesuffix("\r") for line in self.lines]
        self.starts = [0, *(match.end() for match in re.finditer("\n", text))]
        self.docs: list[tuple[int, int]] = []
        self.code = self._mask()
        self.pairs: dict[int, int] = {}
        self.positions = {"{": [], "(": [], "[": []}
        self.depths = {"{": [], "(": [], "[": []}
        counts = {"{": 0, "(": 0, "[": 0}
        stack = []
        opening = {"}": "{", ")": "(", "]": "["}
        for match in re.finditer(r"[{}()\[\]]", self.code):
            character, offset = match.group(), match.start()
            kind = opening.get(character, character)
            if character in opening:
                if not stack or stack[-1][0] != kind:
                    self.fail("declaration_mismatch")
                _, start = stack.pop()
                self.pairs[start] = offset
                counts[kind] -= 1
            else:
                stack.append((kind, offset))
                counts[kind] += 1
                if len(stack) > _MAX_NESTING:
                    self.fail("declaration_mismatch")
            self.positions[kind].append(offset)
            self.depths[kind].append(counts[kind])
        if stack:
            self.fail("declaration_mismatch")
        self.selected: set[int] = set()

    def fail(self, code: str, symbol: str = "") -> None:
        raise SDKIdentityError(code, self.path, symbol)

    def _mask(self) -> str:
        masked = list(self.text)
        length, offset = len(self.text), 0
        while offset < length:
            start = offset
            if self.text.startswith("//", offset):
                end = self.text.find("\n", offset + 2)
                offset = length if end < 0 else end
            elif self.text.startswith("/*", offset):
                end = self.text.find("*/", offset + 2)
                if end < 0:
                    self.fail("declaration_mismatch")
                offset = end + 2
                if self.text.startswith("/**", start) and not self.text.startswith("/***", start):
                    self.docs.append((start, offset))
            elif self.text[offset] in "\"'`":
                quote = self.text[offset]
                offset += 1
                while offset < length:
                    if self.text[offset] == "\\":
                        offset += 2
                    elif self.text[offset] == quote:
                        offset += 1
                        break
                    else:
                        offset += 1
                else:
                    self.fail("declaration_mismatch")
            else:
                offset += 1
                continue
            for index in range(start, min(offset, length)):
                if masked[index] not in "\r\n":
                    masked[index] = " "
        return "".join(masked)

    def depth(self, offset: int, kind: str = "{") -> int:
        index = bisect_right(self.positions[kind], offset - 1) - 1
        return self.depths[kind][index] if index >= 0 else 0

    def direct(self, offset: int, scope: _Scope | None) -> bool:
        return (self.depth(offset) == (0 if scope is None else scope.depth + 1)
                and self.depth(offset, "(") == 0 and self.depth(offset, "[") == 0)

    def scope(self, kind: str | tuple[str, ...], name: str,
              parent: _Scope | None = None) -> _Scope:
        kinds = (kind,) if isinstance(kind, str) else kind
        alternatives = "|".join(re.escape(value) for value in kinds)
        pattern = rf"\b(?:{alternatives})\s+{re.escape(name)}\b[^{{}};]*\{{"
        found = [match for match in re.finditer(pattern, self.code)
                 if self.direct(match.start(), parent)
                 and (parent is None or parent.start < match.start() < parent.end)]
        if not found:
            self.fail("missing_declaration", name)
        if len(found) != 1:
            self.fail("ambiguous_declaration", name)
        start = found[0].end() - 1
        return _Scope(start, self.pairs[start], self.depth(start))

    def line(self, offset: int) -> int:
        return bisect_right(self.starts, offset)

    def add(self, symbol: str, type_name: str, start: int, end: int,
            *, variant: str | None = None, lines: bool = False) -> None:
        first = start if lines else self.line(start)
        last = end if lines else self.line(end - 1)
        match = {"symbol": symbol, "type": type_name, "lineStart": first, "lineEnd": last}
        if variant is not None:
            match["variant"] = variant
        self.record["matches"].append(match)
        if last - first + 1 > MAX_EXCERPT_LINES:
            self.fail("excerpt_limit", symbol)
        selected = self.selected | set(range(first, last + 1))
        if len(selected) > MAX_EXCERPT_LINES:
            self.fail("excerpt_limit", symbol)
        if sum(len(self.lines[line - 1].encode("utf-8")) for line in selected) > MAX_EXCERPT_BYTES:
            self.fail("excerpt_limit", symbol)
        self.selected = selected
        self.record["excerpts"] = [{"line": line, "text": self.lines[line - 1]}
                                   for line in sorted(selected)]

    def _end(self, offset: int, scope: _Scope) -> int:
        for match in re.finditer(";", self.code[offset:scope.end]):
            end = offset + match.start()
            if self.direct(end, scope):
                return end + 1
        self.fail("declaration_mismatch")

    def properties(self, scope: _Scope, name: str, symbol: str, maximum: int = 1) -> list[tuple]:
        pattern = rf"\b(?:readonly\s+)?{re.escape(name)}\s*\??\s*:"
        heads = [match for match in re.finditer(pattern, self.code, re.ASCII)
                 if scope.start < match.start() < scope.end and self.direct(match.start(), scope)]
        if not heads:
            self.fail("missing_declaration", symbol)
        if len(heads) > maximum:
            self.fail("ambiguous_declaration", symbol)
        result = []
        for head in heads:
            end = self._end(head.start(), scope)
            match = re.fullmatch(rf"(?:readonly\s+)?{re.escape(name)}\s*(\?)?\s*:\s*([\s\S]*);",
                                 self.code[head.start():end])
            if match is None:
                self.fail("declaration_mismatch", symbol)
            type_name = re.sub(r"\s+", "", match.group(2))
            result.append((head.start(), end, type_name, match.group(1) is not None))
        return result

    def field(self, scope: _Scope, interface: str, name: str, types: tuple[str, ...],
              *, variants: bool = False) -> None:
        symbol = interface + "." + name
        values = self.properties(scope, name, symbol, 2 if variants else 1)
        if len({value[2] for value in values}) != len(values):
            self.fail("ambiguous_declaration", symbol)
        for start, end, type_name, optional in values:
            if type_name not in types or optional:
                self.fail("ambiguous_declaration" if len(values) > 1 else "declaration_mismatch", symbol)
            self.add(symbol, type_name, start, end)

    def doc(self, offset: int) -> list[tuple[int, str]]:
        for start, end in reversed(self.docs):
            if end <= offset:
                if self.code[end:offset].strip():
                    return []
                first = self.line(start)
                raw = self.text[start:end].split("\n")
                return [(first + index, re.sub(r"[*`]", "", line).strip())
                        for index, line in enumerate(raw)]
        return []


def _want(source: _Source) -> None:
    # The reviewed official declaration is a class. Retain the original
    # interface fixture shape, but count both kinds together for ambiguity.
    scope = source.scope(("class", "interface"), "Want")
    properties = source.properties(scope, "parameters", "Want.parameters", 2)
    variants = {"Record<string,Object>": "dynamic", "Record<string,RecordData>": "static"}
    if len({value[2] for value in properties}) != len(properties):
        source.fail("ambiguous_declaration", "Want.parameters")
    for start, end, type_name, optional in properties:
        if type_name not in variants or not optional:
            source.fail("ambiguous_declaration" if len(properties) > 1 else "declaration_mismatch",
                        "Want.parameters")
        variant = variants[type_name]
        source.add("Want.parameters", type_name, start, end, variant=variant)
        doc = source.doc(start)
        assignment = re.compile(
            r"^(?:1\.\s*)?(?:system-assigned values|the values of the following keys "
            r"are assigned by the system)\.\s*manual settings do not take effect\b", re.I)
        systems = []
        for index, (number, _line) in enumerate(doc):
            for width in range(1, min(3, len(doc) - index) + 1):
                if assignment.search(" ".join(line for _, line in doc[index:index + width])):
                    systems.append((number, doc[index + width - 1][0]))
                    break
        if len(systems) != 1:
            source.fail("ambiguous_declaration" if systems else "missing_declaration", "Want.systemAssigned")
        source.add("Want.systemAssigned", "system-assigned", *systems[0], variant=variant, lines=True)
        for key, expected in (("callerBundleName", "string"), ("callerUid", "number"),
                              ("callerToken", "string")):
            full_key = "ohos.aafwk.param." + key
            symbol = "Want." + full_key
            pattern = re.compile(r"(?<![\w.])" + re.escape(full_key) + r"\s*:")
            facts = [(index, match) for index, (_, line) in enumerate(doc)
                     for match in pattern.finditer(line)]
            if len(facts) != 1:
                source.fail("ambiguous_declaration" if facts else "missing_declaration", symbol)
            index, match = facts[0]
            description = doc[index][1][match.end():]
            observed = None
            final_line = doc[index][0]
            for width in range(3):
                direct = re.match(r"\s*(string|number|boolean)\b", description, re.I)
                verbose = re.search(r"\bthe value is (?:a |an |of the )?(string|number|boolean)\b",
                                    description, re.I)
                typed = direct or verbose
                if typed:
                    observed = typed.group(1).lower()
                    break
                if index + width + 1 >= len(doc):
                    break
                continuation_number, continuation = doc[index + width + 1]
                if re.search(r"ohos\.[A-Za-z0-9_.]+\s*:", continuation):
                    break
                description += " " + continuation
                final_line = continuation_number
            if observed != expected:
                source.fail("declaration_mismatch", symbol)
            source.add(symbol, expected, doc[index][0], final_line, variant=variant, lines=True)


def _manager(source: _Source) -> None:
    namespace = source.scope("namespace", "bundleManager")
    flags = source.scope("enum", "BundleFlag", namespace)
    for name, expected in (("GET_BUNDLE_INFO_DEFAULT", 0), ("GET_BUNDLE_INFO_WITH_APPLICATION", 1)):
        symbol = "bundleManager.BundleFlag." + name
        heads = [match for match in re.finditer(rf"\b{name}\b\s*=", source.code)
                 if flags.start < match.start() < flags.end and source.direct(match.start(), flags)]
        if len(heads) != 1:
            source.fail("ambiguous_declaration" if heads else "missing_declaration", symbol)
        head = heads[0]
        end = flags.end
        for delimiter in re.finditer(r"[,;]", source.code[head.end():flags.end]):
            offset = head.end() + delimiter.start()
            if source.direct(offset, flags):
                end = offset
                break
        value = source.code[head.end():end].strip()
        if not re.fullmatch(r"(?:0[xX][0-9a-fA-F]{1,8}|0|[1-9][0-9]{0,9})", value):
            source.fail("declaration_mismatch", symbol)
        if int(value, 16 if value.lower().startswith("0x") else 10) != expected:
            source.fail("declaration_mismatch", symbol)
        end = len(source.code[:end].rstrip())
        source.add(symbol, str(expected), head.start(), end)

    argument = r"[A-Za-z_$][A-Za-z0-9_$]*:(?:number|int)"
    callback = r"[A-Za-z_$][A-Za-z0-9_$]*:AsyncCallback<BundleInfo>"
    for name in ("getBundleInfoForSelf", "getBundleInfoForSelfSync"):
        rows = {"promise": [], "callback": []} if name.endswith("Self") else {"sync": []}
        for head in re.finditer(rf"\bfunction\s+{name}\s*\(", source.code):
            if not namespace.start < head.start() < namespace.end or not source.direct(head.start(), namespace):
                continue
            end = source._end(head.start(), namespace)
            match = re.fullmatch(rf"function\s+{name}\s*\(([\s\S]*)\)\s*:\s*([\s\S]*);",
                                 source.code[head.start():end])
            if match is None:
                source.fail("declaration_mismatch", "bundleManager." + name)
            parameters = re.sub(r"\s+", "", match.group(1))
            result = re.sub(r"\s+", "", match.group(2))
            kind = "sync" if name.endswith("Sync") else "callback" if "," in parameters else "promise"
            rows[kind].append((head.start(), end, parameters, result))
        for kind, candidates in rows.items():
            symbol = "bundleManager." + name + ("." + kind if kind != "sync" else "")
            if len(candidates) != 1:
                source.fail("ambiguous_declaration" if candidates else "missing_declaration", symbol)
            start, end, parameters, result = candidates[0]
            expected = {"promise": "Promise<BundleInfo>", "callback": "void", "sync": "BundleInfo"}[kind]
            parameter_pattern = argument + ("," + callback if kind == "callback" else "")
            if not re.fullmatch(parameter_pattern, parameters) or result != expected:
                source.fail("declaration_mismatch", symbol)
            source.add(symbol, result, start, end)


def _declarations(text: str, record: dict, index: int) -> None:
    source = _Source(text, record)
    if index == 0:
        _want(source)
    elif index == 1:
        _manager(source)
    elif index == 2:
        scope = source.scope("interface", "BundleInfo")
        source.field(scope, "BundleInfo", "name", ("string",))
        source.field(scope, "BundleInfo", "versionCode", ("number", "long"))
        source.field(scope, "BundleInfo", "appInfo", ("ApplicationInfo", "ApplicationInfo|null"), variants=True)
    else:
        scope = source.scope("interface", "ApplicationInfo")
        source.field(scope, "ApplicationInfo", "uid", ("number", "int"))
        source.field(scope, "ApplicationInfo", "accessTokenId", ("number", "long"))


def _write_report(report_path: Path, report: dict) -> None:
    body = (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    if len(body) > MAX_REPORT_BYTES:
        # Never truncate a success into an apparently complete evidence record.
        # Retain file identities and matched ranges, dropping excerpts on failure.
        report["status"] = "failure"
        report["error"] = {"code": "report_limit", "path": "", "symbol": ""}
        for record in reversed(report["declarations"]):
            record["excerpts"] = []
        body = (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        if len(body) > MAX_REPORT_BYTES:
            raise SDKIdentityError("report_limit")
    _check_chain(report_path, missing=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    _check_chain(report_path, missing=True)
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(report_path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        status = os.fstat(stream.fileno())
        if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
            raise SDKIdentityError("unsafe_path")
        stream.truncate(0)
        stream.write(body)
    if report.get("error", {}).get("code") == "report_limit":
        raise SDKIdentityError("report_limit")


def _write(report_path: Path, report: dict) -> None:
    try:
        _write_report(report_path, report)
    except OSError:
        raise SDKIdentityError("io_error") from None


def collect_sdk_identity(*, sdk_home: Path, report_path: Path, sdk_release: str,
                         archive_sha256: str, expected_api: int) -> dict:
    """Write selected SDK declaration evidence, or write partial evidence and fail.

    ``sdk_home`` is the existing HOS_SDK_HOME from checksum-pinned setup_ohos.
    ``archive_sha256`` is that caller's receipt, not independently recomputed
    here. No SDK path discovery/fallback or second restore is performed.
    Non-hosted calls and unsafe/unwritable report destinations cannot write a
    report. Other failures retain completed records and failed-file hashes when
    the bounded file read completed. Errors never echo absolute paths.
    """
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SDKIdentityError("hosted_only")
    try:
        destination = _prepare_report(report_path, sdk_home)
    except SDKIdentityError:
        raise
    except (OSError, TypeError, ValueError):
        raise SDKIdentityError("unsafe_path") from None
    report = {
        "schema": 1, "status": "failure",
        "sdk": {"release": "", "archiveSha256": "", "expectedApi": None},
        "sourceRoot": SOURCE_ROOT,
        "limits": {"fileBytes": MAX_FILE_BYTES, "excerptLinesPerFile": MAX_EXCERPT_LINES,
                   "excerptBytesPerFile": MAX_EXCERPT_BYTES, "reportBytes": MAX_REPORT_BYTES},
        "metadata": None, "declarations": [], "limitations": list(_LIMITATIONS),
    }
    current = ""
    try:
        if (not isinstance(sdk_release, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", sdk_release)
                or not isinstance(archive_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", archive_sha256)
                or type(expected_api) is not int or not 1 <= expected_api <= 2147483647):
            raise SDKIdentityError("invalid_argument")
        report["sdk"] = {"release": sdk_release, "archiveSha256": archive_sha256, "expectedApi": expected_api}
        root = _absolute(sdk_home)
        _check_chain(root)
        if not root.is_dir():
            raise SDKIdentityError("unsafe_path")
        current = METADATA_PATH
        raw = _read(root, current)
        report["metadata"] = _identity(current, raw)
        report["metadata"]["apiVersion"] = _metadata(raw)
        if report["metadata"]["apiVersion"] != expected_api:
            raise SDKIdentityError("metadata_api_mismatch", METADATA_PATH)
        for index, relative in enumerate(DECLARATION_PATHS):
            current = SOURCE_ROOT + "/" + relative
            raw = _read(root, current)
            record = {**_identity(current, raw), "matches": [], "excerpts": []}
            report["declarations"].append(record)
            _declarations(_text(raw, current), record, index)
        report["status"] = "success"
    except SDKIdentityError as error:
        report["error"] = {"code": error.code, "path": error.path, "symbol": error.symbol}
        _write(destination, report)
        raise
    except OSError:
        error = SDKIdentityError("io_error", current)
        report["error"] = {"code": error.code, "path": error.path, "symbol": error.symbol}
        _write(destination, report)
        raise error from None
    _write(destination, report)
    return report
