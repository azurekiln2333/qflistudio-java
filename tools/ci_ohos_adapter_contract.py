#!/usr/bin/env python3
"""Hosted-only adapter tests for the Java OHOS shared-receiver boundary.

Covers the four boundaries `prd.md:64` names: caller auth, input bounds,
busy/cancel, and the input read grant. Every assertion is read from the
production Java receiver source at
`ohos/entry/src/main/ets/interop/InteropReceiver.ets` and
`InteropAbility.ets`; this module adds no production symbol and reimplements no
parser.

What this establishes: the committed production source, parsed as data, still
declares exactly the auth/bound/busy/grant decisions the adapter contract
requires. What it does not establish: ArkTS compilation, OHOS runtime
behaviour, real Ability lifecycle, device grants, or Core's own
`hasInputReadGrant`/`readOwnIdentity` ports. The Core ports are not Java source
and are not asserted here.

Run on GitHub-hosted runners only. This module never imports the production
ETs, starts a process, or touches the network.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
RECEIVER = ROOT / "ohos/entry/src/main/ets/interop/InteropReceiver.ets"
ABILITY = ROOT / "ohos/entry/src/main/ets/interop/InteropAbility.ets"
MAX_SOURCE_BYTES = 256 * 1024
MAX_REPORT_BYTES = 256 * 1024

# Frozen constants the adapter contract depends on. Each one is asserted from
# the production declaration, never restated as a private literal here.
EXPECTED_CONSTANTS = {
    "ALLOWED_CALLER": "'com.azurekiln.qflistudio'",
    "PROTOCOL": "'qfli-interop/1'",
    "BRIDGE_ACTION": "'action.system.qfli.interop.event'",
    "MAX_FILES": "64",
    "MAX_PAYLOAD_BYTES": "256 * 1024",
    "MAX_PATH_LENGTH": "240",
    "MAX_STDIN_BYTES": "4 * 1024",
    "MIN_TIMEOUT_MS": "1000",
    "MAX_TIMEOUT_MS": "120000",
    "MAX_EVENT_TEXT": "64 * 1024",
}

# Refusal codes the four boundaries must still produce.
EXPECTED_CODES = (
    "bad_request",
    "unsupported_protocol",
    "unsupported_language",
    "caller_not_allowed",
    "payload_too_large",
    "internal",
)


class AdapterContractError(RuntimeError):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code + (": " + detail if detail else ""))
        self.code = code
        self.detail = detail


def require_hosted() -> None:
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise AdapterContractError("hosted_only")


def _read_source(path: Path) -> str:
    """Read one production file with a bounded, symlink-free, UTF-8 read."""
    if path.is_symlink():
        raise AdapterContractError("unsafe_source", path.name)
    if not path.is_file():
        raise AdapterContractError("missing_source", path.name)
    size = path.stat().st_size
    if size > MAX_SOURCE_BYTES:
        raise AdapterContractError("source_limit", path.name)
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise AdapterContractError("source_encoding", path.name) from None


def _strip_comments(text: str) -> str:
    """Remove line and block comments without touching string literals.

    A naive regex would reorder `//` inside a literal, so this walks the text
    and only recognises comment openers that are outside a quoted string.
    """
    out = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char in "'\"`":
            quote = char
            out.append(char)
            index += 1
            while index < length:
                current = text[index]
                out.append(current)
                if current == "\\" and index + 1 < length:
                    out.append(text[index + 1])
                    index += 2
                    continue
                index += 1
                if current == quote:
                    break
            continue
        if char == "/" and index + 1 < length and text[index + 1] == "/":
            while index < length and text[index] != "\n":
                index += 1
            continue
        if char == "/" and index + 1 < length and text[index + 1] == "*":
            index += 2
            while index + 1 < length and not (text[index] == "*" and text[index + 1] == "/"):
                index += 1
            index += 2
            continue
        out.append(char)
        index += 1
    return "".join(out)


def _declared_constants(code: str) -> dict[str, str]:
    """Return every top-level `const NAME = <expression>;` declaration."""
    found = {}
    for match in re.finditer(r"^(?:export\s+)?const\s+([A-Z][A-Z0-9_]*)\s*=\s*(.+?);\s*$",
                             code, re.MULTILINE):
        name, expression = match.group(1), match.group(2).strip()
        if name in found:
            raise AdapterContractError("duplicate_constant", name)
        found[name] = expression
    return found


def _function_body(code: str, name: str) -> str:
    """Return the body of one `function name(...) { ... }` by brace matching.

    The production module exports these functions and declares one as `async`,
    so the declaration prefix is optional. The parameter list is closed by its
    own matching parenthesis before the body brace is looked up, because a
    signature may span lines and may contain an object-literal default.
    """
    head = re.search(r"^(?:export\s+)?(?:async\s+)?function\s+" + re.escape(name)
                     + r"\s*\(", code, re.MULTILINE)
    if head is None:
        raise AdapterContractError("missing_function", name)
    open_paren = head.end() - 1
    depth = 0
    index = open_paren
    while index < len(code):
        char = code[index]
        if char in "'\"`":
            quote = char
            index += 1
            while index < len(code):
                if code[index] == "\\":
                    index += 2
                    continue
                if code[index] == quote:
                    break
                index += 1
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                break
        index += 1
    if depth != 0:
        raise AdapterContractError("unbalanced_function", name)
    start = code.find("{", index)
    if start < 0:
        raise AdapterContractError("missing_function_body", name)
    depth = 0
    index = start
    while index < len(code):
        char = code[index]
        if char in "'\"`":
            quote = char
            index += 1
            while index < len(code):
                if code[index] == "\\":
                    index += 2
                    continue
                if code[index] == quote:
                    break
                index += 1
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return code[start + 1:index]
        index += 1
    raise AdapterContractError("unbalanced_function", name)


def check_constants(receiver: str, ability: str) -> dict:
    """The frozen auth, protocol and bound values must be unchanged."""
    constants = _declared_constants(receiver)
    missing = sorted(set(EXPECTED_CONSTANTS) - set(constants))
    if missing:
        raise AdapterContractError("missing_constant", ", ".join(missing))
    for name, expected in EXPECTED_CONSTANTS.items():
        if constants[name] != expected:
            raise AdapterContractError("constant_changed", f"{name}={constants[name]}")
    # The ability must not declare a second, wider caller allowlist.
    for name in _declared_constants(ability):
        if name == "ALLOWED_CALLER":
            raise AdapterContractError("duplicate_caller_constant", name)
    return {"constants": dict(constants)}


def check_caller_auth(receiver: str) -> dict:
    """Caller identity is exact-match and refused before any copy runs.

    Classification order matters. A loosened comparison satisfies neither the
    exact-equality pattern nor the loose set, so testing exact equality first
    would report such a check as missing and hide the real defect. The loose
    forms are therefore rejected before the exact form is required, and a
    caller check that is absent outright is still reported as missing.
    """
    body = _function_body(receiver, "parseRequest")
    # No prefix, wildcard or case-folded comparison may stand in for equality.
    for loose in (r"startsWith\(\s*'com\.azurekiln", r"startsWith\(\s*ALLOWED_CALLER",
                  r"toLowerCase\(\)\s*(?:===|!==)", r"toUpperCase\(\)\s*(?:===|!==)",
                  r"\.includes\(\s*(?:'com\.azurekiln|ALLOWED_CALLER)",
                  r"\.indexOf\(\s*(?:'com\.azurekiln|ALLOWED_CALLER)"):
        if re.search(loose, body):
            raise AdapterContractError("caller_check_loosened", loose)
    auth = re.search(r"read\('callerBundle'\)\s*!==\s*ALLOWED_CALLER", body)
    if auth is None:
        raise AdapterContractError("caller_check_missing")
    refusal = re.search(r"caller_not_allowed", body)
    if refusal is None:
        raise AdapterContractError("caller_code_missing")
    if auth.start() > refusal.start():
        raise AdapterContractError("caller_refusal_precedes_check")
    return {"callerCheck": "exact", "code": "caller_not_allowed"}


def check_bounds(receiver: str) -> dict:
    """Every caller-controlled bound is still enforced with its own code."""
    body = _function_body(receiver, "parseRequest")
    rules = {
        "protocol": (r"read\('protocol'\)\s*!==\s*PROTOCOL", "unsupported_protocol"),
        "language": (r"unsupported_language", None),
        "timeout": (r"Number\.isInteger\(timeout\)", "bad_request"),
        "stdin_size": (r"utf8Length\(stdin\)\s*>\s*MAX_STDIN_BYTES", "payload_too_large"),
        "stdin_nul": (r"stdin\.indexOf\('\\u0000'\)", "bad_request"),
        "session_id": (r"/\^\[A-Za-z0-9_-\]\{8,64\}\$/", "bad_request"),
        "session_token": (r"/\^\[A-Za-z0-9\]\{16,64\}\$/", "bad_request"),
        "bridge_action": (r"read\('bridgeAction'\)\s*!==\s*BRIDGE_ACTION", "bad_request"),
        "entry_suffix": (r"entry\.endsWith\('\.java'\)", "bad_request"),
        "payload_uri": (r"payloadUri\.startsWith\('file://'\)", "bad_request"),
    }
    seen = {}
    for name, (pattern, code) in rules.items():
        if re.search(pattern, body) is None:
            raise AdapterContractError("bound_missing", name)
        seen[name] = code or "unsupported_language"
    # The timeout range must use the declared constants, not new literals.
    if not re.search(r"timeout\s*<\s*MIN_TIMEOUT_MS", body):
        raise AdapterContractError("bound_missing", "timeout_min")
    if not re.search(r"timeout\s*>\s*MAX_TIMEOUT_MS", body):
        raise AdapterContractError("bound_missing", "timeout_max")
    # Archive caps are re-checked after decompression, not only at parse time.
    prepare = _function_body(receiver, "prepareProject")
    for pattern, name in ((r"names\.length\s*>\s*MAX_FILES", "file_count"),
                          (r"bytes\s*>\s*MAX_PAYLOAD_BYTES", "payload_bytes")):
        if re.search(pattern, prepare) is None:
            raise AdapterContractError("bound_missing", name)
    return {"parseBounds": seen, "archiveBounds": ["file_count", "payload_bytes"]}


def check_path_grammar(receiver: str) -> dict:
    """`validatePath` keeps the strict relative-path grammar."""
    body = _function_body(receiver, "validatePath")
    rules = {
        "max_length": r"path\.length\s*>\s*MAX_PATH_LENGTH",
        "nul": r"path\.indexOf\('\\u0000'\)",
        "backslash": r"path\.indexOf\('\\\\'\)",
        "absolute": r"path\.charAt\(0\)\s*===\s*'/'",
        "drive": r"\^\[A-Za-z\]:",
        "control": r"path\.charCodeAt\(index\)\s*<\s*0x20",
        "empty_segment": r"segment\.length\s*===\s*0",
        "dot_segment": r"segment\s*===\s*'\.'\s*\|\|\s*segment\s*===\s*'\.\.'",
        "hidden_segment": r"segment\.charAt\(0\)\s*===\s*'\.'",
    }
    for name, pattern in rules.items():
        if re.search(pattern, body) is None:
            raise AdapterContractError("path_rule_missing", name)
    return {"pathRules": sorted(rules)}


def check_busy_and_cancel(ability: str) -> dict:
    """A second in-flight request is refused; the allowance is released once."""
    new_want = re.search(r"onNewWant\s*\(want:\s*Want\)[^{]*\{", ability)
    if new_want is None:
        raise AdapterContractError("missing_handler", "onNewWant")
    start = new_want.end()
    depth = 1
    index = start
    while index < len(ability) and depth:
        if ability[index] == "{":
            depth += 1
        elif ability[index] == "}":
            depth -= 1
        index += 1
    body = ability[start:index - 1]
    busy = re.search(r"if\s*\(\s*this\.running\s*\|\|\s*this\.pendingWant\s*!==\s*null\s*\)", body)
    if busy is None:
        raise AdapterContractError("busy_check_missing")
    if re.search(r"refuseBusy\s*\(want\)", body) is None:
        raise AdapterContractError("busy_refusal_missing")
    if re.search(r"refuseBusy\s*\(want\)\s*;[\s\S]*?\breturn\s*;", body) is None:
        raise AdapterContractError("busy_refusal_does_not_return")
    # The refusal path must never queue the second request for later execution.
    if re.search(r"this\.pendingWant\s*=\s*want", body):
        raise AdapterContractError("busy_request_queued")
    busy_handler = re.search(r"private\s+refuseBusy\s*\(want:\s*Want\)\s*:\s*void\s*\{", ability)
    if busy_handler is None:
        raise AdapterContractError("missing_handler", "refuseBusy")
    # Cancellation: the stop path must clear `running` in a finally, so a
    # cancelled request releases the busy latch.
    if re.search(r"this\.running\s*=\s*false", ability) is None:
        raise AdapterContractError("cancel_release_missing")
    if re.search(r"finally\s*\{[\s\S]{0,400}?this\.running\s*=\s*false", ability) is None:
        raise AdapterContractError("cancel_release_not_final")
    return {"busy": ["running", "pendingWant"], "cancelRelease": "finally"}


def check_grant(receiver: str, ability: str) -> dict:
    """The payload URI is only usable while the start grant is live."""
    # The grant is the Want's own parameter; the receiver must never take a
    # caller-supplied absolute path as the payload source.
    if re.search(r"payloadUri\s*=\s*read\('payloadUri'\)", receiver) is None:
        raise AdapterContractError("grant_source_missing")
    # `analyze` needs no payload, so a probe cannot smuggle a URI in.
    if re.search(r"if\s*\(action\s*!==\s*'analyze'\)", receiver) is None:
        raise AdapterContractError("analyze_grant_bypass")
    prepare = _function_body(receiver, "prepareProject")
    # A missing or ungranted payload is refused, not assumed present.
    if re.search(r"payload\s*未获授权或不存在", prepare) is None:
        raise AdapterContractError("grant_refusal_missing")
    # No Java source may claim Core's own port names; those belong to Core.
    for core_symbol in ("hasInputReadGrant", "readOwnIdentity", "readCapabilities"):
        if core_symbol in receiver or core_symbol in ability:
            raise AdapterContractError("core_port_claimed", core_symbol)
    return {"grantSource": "want.parameters.payloadUri", "analyzeNeedsNoGrant": True}


def check_codes(receiver: str) -> dict:
    """Every refusal code the contract names is still produced somewhere."""
    found = set(re.findall(r"new Refusal\('([a-z_]+)'", receiver))
    missing = sorted(set(EXPECTED_CODES) - found)
    if missing:
        raise AdapterContractError("missing_code", ", ".join(missing))
    return {"codes": sorted(found)}


def collect(report: Path | None = None) -> dict:
    """Run every check and return the evidence document."""
    require_hosted()
    receiver = _strip_comments(_read_source(RECEIVER))
    ability = _strip_comments(_read_source(ABILITY))
    evidence = {
        "schema": 1,
        "status": "failure",
        "scope": "java-ohos-adapter-source-contract",
        "sources": {"receiver": RECEIVER.name, "ability": ABILITY.name},
        "limitations": [
            "Production ETS is parsed as text; it is not compiled or executed here.",
            "Core hasInputReadGrant/readOwnIdentity ports are not Java source and are not asserted.",
            "No OHOS Ability lifecycle, device grant or runtime behaviour is established.",
        ],
    }
    try:
        evidence["constants"] = check_constants(receiver, ability)
        evidence["caller"] = check_caller_auth(receiver)
        evidence["bounds"] = check_bounds(receiver)
        evidence["paths"] = check_path_grammar(receiver)
        evidence["busyCancel"] = check_busy_and_cancel(ability)
        evidence["grant"] = check_grant(receiver, ability)
        evidence["codes"] = check_codes(receiver)
        evidence["status"] = "success"
    except AdapterContractError as error:
        evidence["error"] = {"code": error.code, "detail": error.detail}
    evidence["checks"] = [
        "check_constants", "check_caller_auth", "check_bounds", "check_path_grammar",
        "check_busy_and_cancel", "check_grant", "check_codes",
    ]
    if report is not None:
        body = json.dumps(evidence, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode("utf-8")
        if len(body) > MAX_REPORT_BYTES:
            raise AdapterContractError("report_limit")
        if report.is_symlink():
            raise AdapterContractError("unsafe_report")
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_bytes(body + b"\n")
    if evidence["status"] != "success":
        raise AdapterContractError(evidence["error"]["code"], evidence["error"]["detail"])
    return evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    arguments = parser.parse_args(argv)
    try:
        collect(arguments.report)
    except AdapterContractError as error:
        print("OHOS adapter contract evidence failed: " + str(error), file=sys.stderr)
        return 1
    print("OHOS adapter contract checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
