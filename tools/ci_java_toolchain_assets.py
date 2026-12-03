#!/usr/bin/env python3
"""Prepare the hosted Java toolchain APK payload and its frozen inventories.

This module consumes only the existing verified Android JDK staging tree and
its app-package provenance. It never downloads or builds native inputs. The JDK
helper JAR is compiled from repository source only by the GitHub Actions CLI.

This producer is a development candidate. Capability encoding and validation
must consume the reviewed Core S3 generator before release promotion; its green
implementation receipt is still pending. The local frozen-vector checks do not
replace that shared-definition gate or Next-UID execution evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

import ci_native_inputs

ROOT = Path(__file__).resolve().parents[1]
ABIS = ("arm64-v8a", "x86_64")
MACHINE = {"arm64-v8a": 183, "x86_64": 62}
PACKAGE_NAME = "com.azurekiln.qfli.java.toolchain"
PROTOCOL = "qfli-toolchain/1"
TOOLCHAIN_VERSION = "17.0.20"
ASSETS_VERSION = "jdk-17.0.20-r1"
DRIVER_NAME = "libqfli_toolchain.so"
JAVA_SOURCE = ROOT / "native/toolchain/java/QfliToolchain.java"
DEFAULT_PROVENANCE = Path("build/app-package/android/reports")
MAX_NATIVE_FILES = 4096
MAX_ARCHIVES = 32
MAX_ASSET_LINKS = 4096
MAX_ASSET_FILES = 100_000
MAX_ASSET_BYTES = 2 * 1024**3
MAX_MANIFEST_BYTES = 32 * 1024**2
MAX_ZIP_ENTRIES = MAX_ASSET_FILES
MAX_NATIVE_FILE_BYTES = 2**31
MAX_DRIVER_BYTES = 128 * 1024**2
MAX_PATH_BYTES = 240
MAX_PATH_COMPONENTS = 64
MAX_LOAD_ALIGNMENT = 16_384
MAX_PROGRAM_HEADERS = 4096

LIMITS = {
    "argvBytes": 16_384,
    "argvCount": 64,
    "artifactBytes": 33_554_432,
    "artifactFiles": 64,
    "assetBytes": MAX_ASSET_BYTES,
    "assetFiles": MAX_ASSET_FILES,
    "eventLineBytes": 65_536,
    "retainedOutputBytes": 131_072,
    "stdinBytes": 1_048_576,
    "timeoutMs": 120_000,
}

ROOT_KEYS = {"schema", "protocol", "revision", "language", "languages", "platforms"}
PROFILE_KEYS = {"actions", "commands", "delivery", "presentation", "nestedPath"}
ACTION_REQUIRED = {"action", "languages", "engine", "mode", "inputs", "outputs"}
ACTION_OPTIONAL = {
    "analysisLevel", "queryModes", "stdinPolicy", "acceptedExtensions", "commands"
}
ACTION_NAMES = {"compile", "run", "analyze", "validate", "format", "query", "preview"}
MODES = {
    "artifact", "source-interpreter", "vm", "native-shared-object", "diagnostics",
    "document", "project-engine", "document-preview",
}
STDIN_POLICIES = {
    "request-only", "request-preferred-project-input-file-fallback",
    "project-input-file", "none",
}
TYPE_TOKEN = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
LANGUAGE_TOKEN = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
ENGINE_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}\Z")
COMMAND_TOKEN = re.compile(r"[a-z][a-z0-9+._-]{0,47}\Z")
NATIVE_BASENAME = re.compile(r"lib[A-Za-z0-9][A-Za-z0-9+._-]{0,119}\.so\Z")


class AssetPreparationError(ValueError):
    """An input does not satisfy the frozen packaging contract."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require_real_path(path: Path):
    """Reject linked path components without resolving through them."""
    path = Path(os.path.abspath(path))
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        if current.is_symlink():
            raise AssetPreparationError("Input path traverses a symbolic link")
    return path


def _pairs_no_duplicates(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise AssetPreparationError("Duplicate JSON object key")
        value[key] = item
    return value


def _reject_constant(_value):
    raise AssetPreparationError("Non-JSON numeric constant")


def _reject_float(_value):
    raise AssetPreparationError("Floating-point JSON value")


def _validate_json_values(value):
    if isinstance(value, str):
        if "\x00" in value or any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise AssetPreparationError("JSON contains NUL or invalid Unicode")
    elif isinstance(value, list):
        for child in value:
            _validate_json_values(child)
    elif isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise AssetPreparationError("JSON object key must be a string")
            _validate_json_values(key)
            _validate_json_values(child)
    elif value is None or type(value) in (bool, int):
        return
    else:
        raise AssetPreparationError("Unsupported JSON value")


def parse_contract_json(data: bytes, *, limit: int = MAX_MANIFEST_BYTES):
    if len(data) > limit:
        raise AssetPreparationError("JSON document exceeds its byte limit")
    try:
        text = data.decode("utf-8", errors="strict")
        value = json.loads(
            text,
            object_pairs_hook=_pairs_no_duplicates,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
        _validate_json_values(value)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise AssetPreparationError("Invalid UTF-8 JSON document") from error
    return value


def canonical_json_bytes(value) -> bytes:
    """Encode the frozen scalar-sorted UTF-8 JSON representation without LF."""
    _validate_json_values(value)
    try:
        text = json.dumps(
            value, ensure_ascii=False, allow_nan=False, sort_keys=True,
            separators=(",", ":"),
        )
        return text.encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise AssetPreparationError("Cannot canonically encode JSON") from error


def parse_canonical_json(data: bytes, *, limit: int = MAX_MANIFEST_BYTES):
    value = parse_contract_json(data, limit=limit)
    if canonical_json_bytes(value) != data:
        raise AssetPreparationError("JSON is not in frozen canonical form")
    return value


def _require_exact_keys(value, required, optional=(), label="object"):
    if not isinstance(value, dict):
        raise AssetPreparationError(f"{label} must be an object")
    keys = set(value)
    if not set(required) <= keys or keys - set(required) - set(optional):
        raise AssetPreparationError(f"{label} has missing or unknown keys")


def _is_int(value):
    return type(value) is int


def _unique_strings(value, *, minimum=0, maximum=128, pattern=None):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise AssetPreparationError("Invalid string-array size")
    if any(not isinstance(item, str) for item in value):
        raise AssetPreparationError("String array contains a non-string value")
    if len(set(value)) != len(value):
        raise AssetPreparationError("String array contains duplicates")
    if pattern and any(not pattern.fullmatch(item) for item in value):
        raise AssetPreparationError("String array contains an invalid token")
    return value


def validate_capabilities(document) -> dict:
    if not isinstance(document, dict):
        raise AssetPreparationError("Capability document must be an object")
    _require_exact_keys(document, ROOT_KEYS, label="Capability document")
    if document["schema"] != 1 or not _is_int(document["schema"]):
        raise AssetPreparationError("Unsupported capability schema")
    if document["protocol"] != PROTOCOL:
        raise AssetPreparationError("Unexpected capability protocol")
    if not _is_int(document["revision"]) or not 1 <= document["revision"] <= 2_147_483_647:
        raise AssetPreparationError("Invalid capability revision")
    language = document["language"]
    if not isinstance(language, str) or not LANGUAGE_TOKEN.fullmatch(language):
        raise AssetPreparationError("Invalid primary language")
    languages = _unique_strings(
        document["languages"], minimum=1, maximum=16, pattern=LANGUAGE_TOKEN,
    )
    if languages != sorted(languages) or language not in languages:
        raise AssetPreparationError("Languages must be unique, sorted and include primary")
    if not isinstance(document["platforms"], dict):
        raise AssetPreparationError("Platform profiles must be an object")
    platforms = document["platforms"]
    _require_exact_keys(platforms, {"android", "ohos"}, label="Platform profiles")
    for platform, profile in platforms.items():
        _require_exact_keys(profile, PROFILE_KEYS, label=f"{platform} profile")
        if not isinstance(profile["nestedPath"], bool):
            raise AssetPreparationError("nestedPath must be boolean")
        delivery = profile["delivery"]
        presentation = profile["presentation"]
        if not isinstance(delivery, str) or delivery not in {"jsonl", "final", "none"}:
            raise AssetPreparationError("Unknown profile delivery")
        if not isinstance(presentation, str) or presentation not in {"caller", "receiver"}:
            raise AssetPreparationError("Unknown profile presentation")
        actions = profile["actions"]
        commands = profile["commands"]
        if not isinstance(actions, list) or len(actions) > 7:
            raise AssetPreparationError("Invalid action list")
        if not isinstance(commands, dict) or len(commands) > 128:
            raise AssetPreparationError("Invalid command mapping")
        action_names = set()
        for action in actions:
            _require_exact_keys(action, ACTION_REQUIRED, ACTION_OPTIONAL, "Action descriptor")
            name = action["action"]
            if not isinstance(name, str) or name not in ACTION_NAMES or name in action_names:
                raise AssetPreparationError("Unknown or duplicate action")
            action_names.add(name)
            action_languages = _unique_strings(
                action["languages"], minimum=1, maximum=16, pattern=LANGUAGE_TOKEN,
            )
            if any(item not in languages for item in action_languages):
                raise AssetPreparationError("Action language is not declared")
            if not isinstance(action["engine"], str) or not ENGINE_TOKEN.fullmatch(action["engine"]):
                raise AssetPreparationError("Invalid action engine")
            if not isinstance(action["mode"], str) or action["mode"] not in MODES:
                raise AssetPreparationError("Unknown action mode")
            for field, minimum, maximum in (("inputs", 1, 16), ("outputs", 0, 16)):
                _unique_strings(action[field], minimum=minimum, maximum=maximum,
                                pattern=TYPE_TOKEN)
            if "analysisLevel" in action:
                if (name != "analyze" or not isinstance(action["analysisLevel"], str)
                        or action["analysisLevel"] not in {"syntax", "semantic"}):
                    raise AssetPreparationError("Invalid analysis level")
            elif name == "analyze":
                raise AssetPreparationError("Analyze requires analysisLevel")
            if "queryModes" in action:
                modes = action["queryModes"]
                if (name != "query" or not isinstance(modes, list)
                        or any(not isinstance(item, str) or item not in {"statement", "script"}
                               for item in modes)):
                    raise AssetPreparationError("Invalid query mode")
                _unique_strings(modes, minimum=1, maximum=2)
            elif name == "query":
                raise AssetPreparationError("Query requires queryModes")
            if "stdinPolicy" in action and (
                not isinstance(action["stdinPolicy"], str)
                or action["stdinPolicy"] not in STDIN_POLICIES
            ):
                raise AssetPreparationError("Unknown stdin policy")
            if "acceptedExtensions" in action:
                extensions = _unique_strings(action["acceptedExtensions"], minimum=1, maximum=128)
                if any(not re.fullmatch(r"\.[a-z0-9][a-z0-9._+-]{0,31}", item)
                       for item in extensions):
                    raise AssetPreparationError("Invalid accepted extension")
            if "commands" in action:
                names = _unique_strings(action["commands"], maximum=128,
                                        pattern=COMMAND_TOKEN)
                if any(item not in commands for item in names):
                    raise AssetPreparationError("Action references an undeclared command")
        for name, command in commands.items():
            if not isinstance(name, str) or not COMMAND_TOKEN.fullmatch(name):
                raise AssetPreparationError("Invalid public command name")
            _require_exact_keys(command, {"file", "kind"}, label="Command mapping")
            if (not isinstance(command["file"], str)
                    or not NATIVE_BASENAME.fullmatch(command["file"])
                    or not isinstance(command["kind"], str) or command["kind"] != "pie"):
                raise AssetPreparationError("Invalid command native target")
        if not actions:
            if commands or delivery != "none" or profile["nestedPath"]:
                raise AssetPreparationError("Unimplemented profile must remain empty")
        elif platform == "android" and delivery != "jsonl":
            raise AssetPreparationError("Android profile must use JSONL delivery")
        elif platform == "ohos" and delivery != "final":
            raise AssetPreparationError("Implemented OHOS profile must use final delivery")
    return document


def safe_relative_path(value: str, *, allow_directory=False) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise AssetPreparationError("Unsafe relative path")
    if any(ord(char) < 0x20 or ord(char) == 0x7F or ord(char) == 0 for char in value):
        raise AssetPreparationError("Unsafe path character")
    if value.startswith("/"):
        raise AssetPreparationError("Absolute paths are forbidden")
    candidate = value[:-1] if allow_directory and value.endswith("/") else value
    try:
        encoded_length = len(candidate.encode("utf-8", errors="strict"))
    except UnicodeEncodeError as error:
        raise AssetPreparationError("Path is not valid Unicode") from error
    if not 1 <= encoded_length <= MAX_PATH_BYTES:
        raise AssetPreparationError("Path byte length is outside limits")
    components = candidate.split("/")
    if len(components) > MAX_PATH_COMPONENTS or any(
        part in {"", ".", ".."} for part in components
    ):
        raise AssetPreparationError("Path is not canonical")
    if PurePosixPath(candidate).as_posix() != candidate:
        raise AssetPreparationError("Path is not canonical")
    return candidate


def _check_path_collisions(files, links):
    destinations = {}
    for rows in (files, links):
        for row in rows:
            safe_relative_path(row["path"])
            if row["abi"] not in (*ABIS, "common"):
                raise AssetPreparationError("Unknown asset inventory ABI")
            key = (row["abi"], row["path"])
            if key in destinations:
                raise AssetPreparationError("Duplicate asset destination")
            destinations[key] = True
    for abi in ABIS:
        paths = [path for scope, path in destinations if scope in {abi, "common"}]
        if len(paths) != len(set(paths)):
            raise AssetPreparationError("Common and ABI assets share a destination")
        selected = set(paths)
        for path in paths:
            components = path.split("/")
            if any("/".join(components[:index]) in selected
                   for index in range(1, len(components))):
                raise AssetPreparationError("Asset destination file/directory conflict")


def _member_type(info: zipfile.ZipInfo):
    mode = (info.external_attr >> 16) & 0xFFFF
    kind = stat.S_IFMT(mode)
    if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise AssetPreparationError("ZIP contains a link or special member")
    if info.is_dir() and kind not in (0, stat.S_IFDIR):
        raise AssetPreparationError("ZIP directory has an invalid member type")
    if not info.is_dir() and kind == stat.S_IFDIR:
        raise AssetPreparationError("ZIP file has a directory member type")


def _check_local_zip_header(stream, info: zipfile.ZipInfo, archive_start: int):
    stream.seek(info.header_offset)
    header = stream.read(30)
    if len(header) != 30 or header[:4] != b"PK\x03\x04":
        raise AssetPreparationError("Invalid ZIP local header")
    flags, method = struct.unpack_from("<HH", header, 6)
    name_size, extra_size = struct.unpack_from("<HH", header, 26)
    if info.extra or info.comment:
        raise AssetPreparationError("ZIP member carries unsupported metadata")
    if (flags != info.flag_bits or method != info.compress_type
            or flags & ~0x0806 or extra_size != 0):
        raise AssetPreparationError("ZIP local and central headers disagree")
    local_crc, local_compressed, local_uncompressed = struct.unpack_from("<III", header, 14)
    if (local_crc != info.CRC or local_compressed != info.compress_size
            or local_uncompressed != info.file_size):
        raise AssetPreparationError("ZIP local sizes or checksum disagree with central record")
    raw_name = stream.read(name_size)
    raw_extra = stream.read(extra_size)
    try:
        local_name = raw_name.decode("utf-8" if flags & 0x0800 else "cp437", errors="strict")
    except UnicodeDecodeError as error:
        raise AssetPreparationError("Invalid ZIP member filename encoding") from error
    if (local_name != info.filename or info.orig_filename != info.filename
            or raw_extra != info.extra):
        raise AssetPreparationError("ZIP local and central member names differ")
    payload_start = info.header_offset + 30 + name_size + extra_size
    payload_end = payload_start + info.compress_size
    if payload_end > archive_start:
        raise AssetPreparationError("ZIP member overlaps its central directory")
    return info.header_offset, payload_end


def _check_zip_directory(stream, archive, infos):
    """Require one contiguous, single-volume ZIP directory and no trailing bytes."""
    central_size = sum(
        46 + len(info.filename.encode("utf-8" if info.flag_bits & 0x0800 else "cp437"))
        + len(info.extra) + len(info.comment)
        for info in infos
    )
    stream.seek(archive.start_dir + central_size)
    end = stream.read(22)
    if len(end) != 22 or end[:4] != b"PK\x05\x06":
        raise AssetPreparationError("ZIP has an invalid end-of-directory record")
    disk, directory_disk, disk_count, count, size, offset, comment_size = struct.unpack_from(
        "<HHHHIIH", end, 4,
    )
    if (disk != 0 or directory_disk != 0 or disk_count != len(infos) or count != len(infos)
            or size != central_size or offset != archive.start_dir
            or stream.read(comment_size) != archive.comment or stream.read(1)):
        raise AssetPreparationError("ZIP directory identity or archive extent disagrees")


def inspect_jdk_archive(path: Path, abi: str):
    if abi not in ABIS or path.is_symlink() or not path.is_file():
        raise AssetPreparationError("Missing or unsafe staged JDK archive")
    _require_real_path(path)
    files = {}
    total = 0
    spans = []
    layout_bytes = None
    try:
        with zipfile.ZipFile(path, "r") as archive, path.open("rb") as raw:
            infos = archive.infolist()
            if not infos or len(infos) > MAX_ZIP_ENTRIES:
                raise AssetPreparationError("JDK ZIP has an invalid member count")
            names = set()
            kinds = {}
            for info in infos:
                name = info.filename
                directory = info.is_dir()
                normalized = safe_relative_path(name, allow_directory=directory)
                if normalized != (name[:-1] if directory else name):
                    raise AssetPreparationError("JDK ZIP member is not canonical")
                if not info.flag_bits & 0x0800 and any(ord(char) > 0x7F for char in name):
                    raise AssetPreparationError("Non-ASCII ZIP path lacks its UTF-8 flag")
                if name in names or normalized in kinds:
                    raise AssetPreparationError("JDK ZIP contains duplicate or conflicting paths")
                names.add(name)
                kinds[normalized] = "directory" if directory else "file"
                _member_type(info)
                if info.flag_bits & 0x0001 or info.compress_type not in (
                    zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED,
                ):
                    raise AssetPreparationError("JDK ZIP uses an unsupported encoding")
                if directory:
                    if info.file_size != 0:
                        raise AssetPreparationError("JDK ZIP directory carries data")
                    start, end = _check_local_zip_header(raw, info, archive.start_dir)
                    spans.append((start, end))
                    continue
                total += info.file_size
                if (info.file_size < 0 or total > MAX_ASSET_BYTES
                        or info.file_size > MAX_ASSET_BYTES):
                    raise AssetPreparationError("JDK ZIP exceeds the decoded asset ceiling")
                start, end = _check_local_zip_header(raw, info, archive.start_dir)
                spans.append((start, end))
                digest = hashlib.sha256()
                actual = 0
                layout_body = bytearray() if name == "layout.json" else None
                if layout_body is not None and info.file_size > 1024 * 1024:
                    raise AssetPreparationError("JDK ZIP layout exceeds its byte limit")
                with archive.open(info) as stream:
                    header = stream.read(4)
                    if header == b"\x7fELF":
                        raise AssetPreparationError("JDK ZIP data contains ELF")
                    block = header
                    while block:
                        actual += len(block)
                        if actual > info.file_size:
                            raise AssetPreparationError("JDK ZIP decoded size exceeds its inventory")
                        digest.update(block)
                        if layout_body is not None:
                            layout_body.extend(block)
                        block = stream.read(64 * 1024)
                if actual != info.file_size:
                    raise AssetPreparationError("JDK ZIP data is truncated")
                files[normalized] = {"size": actual, "sha256": digest.hexdigest()}
                if layout_body is not None:
                    layout_bytes = bytes(layout_body)
            for member_name in kinds:
                components = member_name.split("/")
                if any(kinds.get("/".join(components[:index])) == "file"
                       for index in range(1, len(components))):
                    raise AssetPreparationError("JDK ZIP has a file/directory path conflict")
            spans.sort()
            cursor = 0
            for start, end in spans:
                if start != cursor:
                    raise AssetPreparationError("JDK ZIP has overlapping or unlisted local bytes")
                cursor = end
            if cursor != archive.start_dir:
                raise AssetPreparationError("JDK ZIP has unlisted bytes before its central directory")
            _check_zip_directory(raw, archive, infos)
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError,
            struct.error, IndexError, zlib.error) as error:
        raise AssetPreparationError("Cannot inspect staged JDK ZIP") from error
    if "layout.json" not in files or "lib/modules" not in files or "release" not in files:
        raise AssetPreparationError("JDK ZIP lacks mandatory runtime data")
    for name in files:
        if name == "layout.json" or name == "release":
            continue
        if not name.startswith(("conf/", "lib/", "legal/")):
            raise AssetPreparationError("JDK ZIP contains a path outside the staged data roots")
        leaf = name.rsplit("/", 1)[-1]
        if (re.search(r"\.so(?:\.[0-9]+)*\Z", leaf) or leaf.endswith(".debuginfo")
                or leaf in {"src.zip", "jspawnhelper", "jexec"}):
            raise AssetPreparationError("JDK ZIP contains a staged-native or excluded file")
    if not any(name.startswith("legal/") for name in files):
        raise AssetPreparationError("JDK ZIP lacks legal notices")
    layout = parse_contract_json(layout_bytes, limit=1024 * 1024)
    _require_exact_keys(layout, {"version", "id", "libraries"}, label="JDK layout")
    if layout["version"] != 1 or not _is_int(layout["version"]):
        raise AssetPreparationError("Unsupported staged JDK layout version")
    if (not isinstance(layout["id"], str)
            or not re.fullmatch(rf"android-{re.escape(abi)}-[a-f0-9]{{64}}", layout["id"])):
        raise AssetPreparationError("JDK layout identity does not match the staged ABI/digest")
    if not isinstance(layout["libraries"], list) or len(layout["libraries"]) > MAX_NATIVE_FILES:
        raise AssetPreparationError("Invalid JDK layout library list")
    link_rows = []
    seen_paths = set()
    for item in layout["libraries"]:
        _require_exact_keys(item, {"path", "library"}, label="JDK layout link")
        relative = safe_relative_path(item["path"])
        library = item["library"]
        if not isinstance(library, str) or not NATIVE_BASENAME.fullmatch(library):
            raise AssetPreparationError("Invalid staged JDK native link target")
        if relative in seen_paths:
            raise AssetPreparationError("JDK layout link path is duplicated")
        seen_paths.add(relative)
        link_rows.append((relative, library))
    if len(link_rows) + 2 > MAX_ASSET_LINKS:
        raise AssetPreparationError("JDK layout exceeds the frozen link count")
    return files, layout, link_rows, total


def _inspect_elf_stream(stream, size: int, abi: str):
    """Classify one ELF through the same bounded parser for bytes and files."""
    if abi not in ABIS or not 64 <= size <= MAX_NATIVE_FILE_BYTES:
        raise AssetPreparationError("Native ELF is not a bounded Android image")
    try:
        stream.seek(0)
        header = stream.read(64)
        if (len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01"
                or struct.unpack_from("<H", header, 18)[0] != MACHINE[abi]
                or struct.unpack_from("<I", header, 20)[0] != 1
                or struct.unpack_from("<H", header, 52)[0] != 64):
            raise AssetPreparationError("Native ELF is not the expected 64-bit ABI")
        elf_type = struct.unpack_from("<H", header, 16)[0]
        entry = struct.unpack_from("<Q", header, 24)[0]
        phoff = struct.unpack_from("<Q", header, 32)[0]
        phentsize, phnum = struct.unpack_from("<HH", header, 54)
        if (phoff < 64 or phentsize != 56 or not 1 <= phnum <= MAX_PROGRAM_HEADERS
                or phoff + phentsize * phnum > size):
            raise AssetPreparationError("Native ELF program-header table is invalid")
        loads = []
        interpreters = []
        for index in range(phnum):
            stream.seek(phoff + index * phentsize)
            segment = stream.read(phentsize)
            if len(segment) != phentsize:
                raise AssetPreparationError("Truncated Native ELF program header")
            kind, flags = struct.unpack_from("<II", segment, 0)
            file_offset, virtual_address = struct.unpack_from("<QQ", segment, 8)
            file_size, memory_size, alignment = struct.unpack_from("<QQQ", segment, 32)
            if kind == 1:
                if (alignment < MAX_LOAD_ALIGNMENT or alignment & (alignment - 1)
                        or file_offset % alignment != virtual_address % alignment
                        or file_offset + file_size > size or file_size > memory_size):
                    raise AssetPreparationError("Native ELF LOAD bounds or alignment are invalid")
                loads.append((flags, virtual_address, memory_size))
            elif kind == 3:
                if (len(interpreters) or file_size != len(b"/system/bin/linker64\x00")
                        or file_offset + file_size > size):
                    raise AssetPreparationError("Native ELF interpreter segment is invalid")
                stream.seek(file_offset)
                if stream.read(file_size) != b"/system/bin/linker64\x00":
                    raise AssetPreparationError("Native PIE has an unexpected Android interpreter")
                interpreters.append(True)
        if not loads:
            raise AssetPreparationError("Native ELF has no loadable segment")
        if (elf_type == 3 and len(interpreters) == 1 and entry > 0
                and any(flags & 1 and start <= entry < start + memory_size
                        for flags, start, memory_size in loads)):
            return "pie"
        if elf_type == 3 and not interpreters and entry == 0:
            return "shared"
        raise AssetPreparationError("Native ELF cannot be classified as a PIE or shared object")
    except (OSError, struct.error) as error:
        raise AssetPreparationError("Cannot inspect Native ELF") from error


def inspect_elf(data: bytes, abi: str):
    """Classify ELF bytes using the shared bounded stream inspector."""
    if not isinstance(data, bytes):
        raise AssetPreparationError("Native ELF input must be bytes")
    return _inspect_elf_stream(io.BytesIO(data), len(data), abi)


def inspect_elf_file(path: Path, abi: str):
    """Classify a native file without retaining the complete ELF image."""
    _require_real_path(path)
    try:
        with path.open("rb") as stream:
            return _inspect_elf_stream(stream, path.stat().st_size, abi)
    except OSError as error:
        raise AssetPreparationError("Cannot read staged Native ELF") from error


def _load_capabilities(root: Path):
    path = root / "toolchain/capabilities.json"
    _require_real_path(path)
    if not path.is_file():
        raise AssetPreparationError("Canonical capability source is missing or linked")
    document = parse_contract_json(path.read_bytes(), limit=16 * 1024)
    validate_capabilities(document)
    source = canonical_json_bytes(document)
    if len(source) > 16 * 1024:
        raise AssetPreparationError("Canonical capabilities exceed their byte limit")
    return source, document


def _read_provenance_records(root: Path, provenance: Path):
    """Read app-package provenance or ci_native_inputs.restore's ABI reports."""
    if not provenance.is_absolute():
        provenance = root / provenance
    _require_real_path(provenance)
    if provenance.is_dir():
        records = []
        for abi in ABIS:
            report = provenance / f"native-android-{abi}.json"
            _require_real_path(report)
            if not report.is_file():
                raise AssetPreparationError("Verified native ABI report is unavailable")
            records.append(parse_contract_json(report.read_bytes()))
        return records
    if not provenance.is_file():
        raise AssetPreparationError("Verified native provenance file is unavailable")
    document = parse_contract_json(provenance.read_bytes())
    records = document.get("native_inputs") if isinstance(document, dict) else None
    if not isinstance(records, list):
        raise AssetPreparationError("Native provenance has no verified input records")
    return records


def _verify_native_record(root: Path, record: dict, abi: str):
    if not isinstance(record, dict) or record.get("platform") != "android" or record.get("abi") != abi:
        raise AssetPreparationError("Native input record has a foreign platform or ABI")
    files = record.get("files")
    if not isinstance(files, dict) or not files:
        raise AssetPreparationError("Native input record lacks its staged file hashes")
    prefixes, data_files = ci_native_inputs.allowed_members("android", abi)
    library_prefix = prefixes[0]
    libraries = {}
    for path, digest in files.items():
        if not isinstance(path, str) or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise AssetPreparationError("Native input record contains an invalid path or digest")
        safe_relative_path(path)
        if path.startswith(library_prefix):
            name = path[len(library_prefix):]
            if not NATIVE_BASENAME.fullmatch(name):
                raise AssetPreparationError("Native input contains an invalid ABI library path")
            libraries[name] = digest
        elif path not in data_files:
            raise AssetPreparationError("Native input record contains a foreign ABI or extra file")
    if len(libraries) != len([path for path in files if path.startswith(library_prefix)]):
        raise AssetPreparationError("Native input library names collide")
    if not {"libqfli_java.so", "libqfli_javac.so", "libjvm.so"} <= set(libraries):
        raise AssetPreparationError("Verified Android JDK inventory is incomplete")
    if {"libapp.so", "libflutter.so", DRIVER_NAME} & set(libraries):
        raise AssetPreparationError("Application or generated driver is not a product JDK input")
    expected_paths = {library_prefix + name for name in libraries} | set(data_files)
    if set(files) != expected_paths:
        raise AssetPreparationError("Native input paths do not match the reviewed staging layout")
    jni_root = root / "native/build/android/jniLibs" / abi
    _require_real_path(jni_root)
    if not jni_root.is_dir():
        raise AssetPreparationError("Staged JDK native ABI directory is unavailable")
    if len(libraries) > MAX_NATIVE_FILES:
        raise AssetPreparationError("Verified JDK native inventory exceeds its limit")
    actual_names = set()
    total_native_bytes = 0
    for source in jni_root.iterdir():
        _require_real_path(source)
        if not source.is_file():
            raise AssetPreparationError("Staged JDK native input is not a regular file")
        actual_names.add(source.name)
        total_native_bytes += source.stat().st_size
        if total_native_bytes > MAX_ASSET_BYTES:
            raise AssetPreparationError("Native input ABI exceeds its decoded byte ceiling")
    if actual_names != set(libraries):
        raise AssetPreparationError("Staged JDK native inputs differ from the verified inventory")
    for name, expected_digest in libraries.items():
        source = jni_root / name
        if (not 1 <= source.stat().st_size <= MAX_NATIVE_FILE_BYTES
                or sha256_file(source) != expected_digest):
            raise AssetPreparationError(f"Staged JDK native bytes differ from provenance: {name}")
    assets_root = root / "native/build/android/assets"
    staged_assets = {}
    for member in data_files:
        source = root / member
        _require_real_path(source)
        if not source.is_file() or sha256_file(source) != files[member]:
            raise AssetPreparationError("Staged JDK data bytes differ from provenance")
        staged_assets[member] = source
    archive_path = assets_root / f"jdk-{abi}.zip"
    layout_path = assets_root / f"jdk-{abi}.json"
    if staged_assets.get(data_files[0]) != archive_path or staged_assets.get(data_files[1]) != layout_path:
        raise AssetPreparationError("Native JDK data paths differ from the reviewed stage layout")
    if archive_path.stat().st_size > MAX_ASSET_BYTES:
        raise AssetPreparationError("JDK archive exceeds its byte ceiling")
    archive_files, archive_layout, links, decoded_size = inspect_jdk_archive(archive_path, abi)
    try:
        external_layout = parse_contract_json(layout_path.read_bytes(), limit=1024 * 1024)
    except OSError as error:
        raise AssetPreparationError("Cannot read staged JDK layout manifest") from error
    if external_layout != archive_layout:
        raise AssetPreparationError("Staged JDK layout differs from its archived layout")
    if external_layout["version"] != 1 or external_layout["id"] != archive_layout["id"]:
        raise AssetPreparationError("Staged JDK layout identity changed")
    for _, target in links:
        if target not in libraries:
            raise AssetPreparationError("JDK layout link does not target a verified native file")
    return {
        "abi": abi,
        "record": record,
        "jni_root": jni_root,
        "libraries": libraries,
        "archive_path": archive_path,
        "archive_sha256": files[data_files[0]],
        "archive_size": archive_path.stat().st_size,
        "archive_files": archive_files,
        "layout": archive_layout,
        "layout_links": links,
        "decoded_size": decoded_size,
    }


def _validate_two_records(root: Path, records):
    if not isinstance(records, list) or len(records) != len(ABIS):
        raise AssetPreparationError("Native input records must contain exactly both ABIs")
    found = {}
    for record in records:
        abi = record.get("abi") if isinstance(record, dict) else None
        if abi not in ABIS or abi in found:
            raise AssetPreparationError("Expected one verified native record per supported ABI")
        found[abi] = record
    if tuple(sorted(found)) != tuple(sorted(ABIS)):
        raise AssetPreparationError("Both Android ABI native records are required")
    identities = []
    result = {}
    for abi in ABIS:
        item = _verify_native_record(root, found[abi], abi)
        record = item["record"]
        identity = (record.get("run_id"), record.get("commit"), record.get("run_url"))
        run_id, commit, run_url = identity
        if (type(run_id) is not int or run_id <= 0
                or not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit)
                or not isinstance(run_url, str)
                or not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/"
                                    + str(run_id), run_url)):
            raise AssetPreparationError("Verified native record lacks a valid run/source identity")
        identities.append(identity)
        result[abi] = item
    if identities[0] != identities[1]:
        raise AssetPreparationError("ABI runtime inputs do not share one native source run")
    return result


def _check_output_location(root: Path, output: Path):
    if output != root / "build/toolchain":
        raise AssetPreparationError("Output must remain under the ignored build/toolchain directory")
    _require_real_path(output)


def _read_driver(root: Path, abi: str, driver_dir: Path | None) -> tuple[Path, str]:
    expected = root / "build/toolchain/drivers"
    source_dir = Path(driver_dir) if driver_dir is not None else expected
    if not source_dir.is_absolute():
        source_dir = root / source_dir
    source_dir = Path(os.path.abspath(source_dir))
    if source_dir != expected:
        raise AssetPreparationError("Driver input must use build/toolchain/drivers")
    source = source_dir / abi / DRIVER_NAME
    _require_real_path(source)
    if not source.is_file():
        raise AssetPreparationError(f"Missing generated Android PIE driver for {abi}")
    size = source.stat().st_size
    if not 1 <= size <= MAX_DRIVER_BYTES:
        raise AssetPreparationError("Toolchain PIE driver exceeds the native-file limit")
    if inspect_elf_file(source, abi) != "pie":
        raise AssetPreparationError("Toolchain driver is not an Android PIE")
    return source, sha256_file(source)


def _make_asset_inventory(native, helper_sha, helper_size):
    archives = []
    files = [{
        "abi": "common", "path": "qfli-toolchain.jar", "sha256": helper_sha,
        "size": helper_size, "source": {"assetPath": "qfli-toolchain/qfli-toolchain.jar"},
    }]
    links = []
    archive_ids = set()
    archive_paths = set()
    for abi in ABIS:
        item = native[abi]
        archive_id = f"jdk-{abi}"
        archive_path = f"qfli-toolchain/jdk-{abi}.zip"
        safe_relative_path(archive_path)
        if archive_id in archive_ids or archive_path in archive_paths:
            raise AssetPreparationError("Duplicate JDK archive identifier or source path")
        archive_ids.add(archive_id)
        archive_paths.add(archive_path)
        archives.append({
            "abi": abi, "assetPath": archive_path, "id": archive_id,
            "sha256": item["archive_sha256"], "size": item["archive_size"],
        })
        for entry, record in sorted(item["archive_files"].items()):
            safe_relative_path(entry)
            destination = f"jdk/{entry}"
            safe_relative_path(destination)
            files.append({
                "abi": abi, "path": destination, "sha256": record["sha256"],
                "size": record["size"], "source": {"archive": archive_id, "entry": entry},
            })
        for relative, native_file in item["layout_links"]:
            destination = f"jdk/{relative}"
            safe_relative_path(destination)
            if native_file not in item["libraries"]:
                raise AssetPreparationError("JDK layout references an unverified native library")
            links.append({"abi": abi, "path": destination, "nativeFile": native_file})
        for executable, native_file in (
            ("bin/java", "libqfli_java.so"),
            ("bin/javac", "libqfli_javac.so"),
        ):
            links.append({"abi": abi, "path": f"jdk/{executable}", "nativeFile": native_file})
    archives.sort(key=lambda row: row["id"])
    files.sort(key=lambda row: (row["abi"], row["path"]))
    links.sort(key=lambda row: (row["abi"], row["path"], row["nativeFile"]))
    if (len(archives) > MAX_ARCHIVES or len(files) > MAX_ASSET_FILES
            or len(links) > MAX_ASSET_LINKS):
        raise AssetPreparationError("JDK assets exceed the frozen inventory cardinality")
    _check_path_collisions(files, links)
    for abi in ABIS:
        decoded = sum(row["size"] for row in files if row["abi"] in (abi, "common"))
        count = sum(1 for row in files if row["abi"] in (abi, "common"))
        if decoded > MAX_ASSET_BYTES or count > MAX_ASSET_FILES:
            raise AssetPreparationError("Selected ABI assets exceed the frozen limits")
    return {"archives": archives, "files": files, "links": links}


def _native_inventory(native, drivers):
    rows = []
    for abi in ABIS:
        binaries = dict(native[abi]["libraries"])
        binaries[DRIVER_NAME] = drivers[abi][1]
        if len(binaries) > MAX_NATIVE_FILES:
            raise AssetPreparationError("Native inventory exceeds the frozen file limit")
        for name, digest in binaries.items():
            if not NATIVE_BASENAME.fullmatch(name):
                raise AssetPreparationError("Invalid native inventory basename")
            path = drivers[abi][0] if name == DRIVER_NAME else native[abi]["jni_root"] / name
            _require_real_path(path)
            size = path.stat().st_size
            if (not 1 <= size <= MAX_NATIVE_FILE_BYTES or sha256_file(path) != digest):
                raise AssetPreparationError("Native bytes do not match the recorded digest")
            rows.append({
                "abi": abi, "file": name, "kind": inspect_elf_file(path, abi),
                "sha256": digest, "size": size,
            })
    rows.sort(key=lambda row: (row["abi"], row["file"]))
    if len(rows) > MAX_NATIVE_FILES:
        raise AssetPreparationError("Combined dual-ABI native inventory exceeds the frozen file limit")
    driver_rows = [row for row in rows if row["file"] == DRIVER_NAME]
    if len(driver_rows) != 2 or any(row["kind"] != "pie" for row in driver_rows):
        raise AssetPreparationError("Both ABI inventories need a PIE request driver")
    for abi in ABIS:
        for name in ("libqfli_java.so", "libqfli_javac.so"):
            if not any(row["abi"] == abi and row["file"] == name and row["kind"] == "pie"
                       for row in rows):
                raise AssetPreparationError("JDK launcher is not a verified Android PIE")
    return rows


def build_manifest(capabilities, native_files, assets_inventory):
    validate_capabilities(capabilities)
    android_profile = capabilities["platforms"]["android"]
    for abi in ABIS:
        for command in android_profile["commands"].values():
            if not any(row["abi"] == abi and row["file"] == command["file"]
                       and row["kind"] == "pie" for row in native_files):
                raise AssetPreparationError("Advertised command lacks its two-ABI PIE inventory")
    actions = [descriptor["action"] for descriptor in android_profile["actions"]]
    return {
        "schema": 1,
        "platform": "android",
        "packageName": PACKAGE_NAME,
        "languages": capabilities["languages"],
        "toolchainVersion": TOOLCHAIN_VERSION,
        "capabilities": capabilities,
        "actions": actions,
        "commands": {name: command["file"]
                     for name, command in android_profile["commands"].items()},
        "driver": {"file": DRIVER_NAME, "kind": "pie"},
        "nativeFiles": native_files,
        "assets": {"version": ASSETS_VERSION, **assets_inventory},
        "limits": LIMITS,
    }


def _ensure_generated_directory(path: Path):
    _require_real_path(path)
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise AssetPreparationError("Generated directory is not a real directory")


def _write_generated_file(path: Path, body: bytes):
    _require_real_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not path.is_file():
        raise AssetPreparationError("Generated output target is not a regular file")
    path.write_bytes(body)


def _check_no_stale_generated_files(directory: Path, expected: set[str]):
    _require_real_path(directory)
    if not directory.exists():
        return
    if not directory.is_dir():
        raise AssetPreparationError("Generated output is not a directory")
    actual = set()
    for item in directory.rglob("*"):
        if item.is_symlink():
            raise AssetPreparationError("Generated output contains a symbolic link")
        if item.is_file():
            actual.add(item.relative_to(directory).as_posix())
        elif not item.is_dir():
            raise AssetPreparationError("Generated output contains a special file")
    if actual - expected:
        raise AssetPreparationError("Generated output contains unowned stale files")


def _copy_verified_file(source: Path, destination: Path, expected_sha256: str,
                        *, expected_size: int | None = None):
    _require_real_path(source)
    source_size = source.stat().st_size
    if expected_size is not None and source_size != expected_size:
        raise AssetPreparationError("Verified source size changed before staging")
    digest = hashlib.sha256()
    destination.parent.mkdir(parents=True, exist_ok=True)
    _require_real_path(destination)
    if destination.exists() and not destination.is_file():
        raise AssetPreparationError("Generated output target is not a regular file")
    try:
        with source.open("rb") as src, destination.open("wb") as dst:
            for block in iter(lambda: src.read(1024 * 1024), b""):
                digest.update(block)
                dst.write(block)
        if digest.hexdigest() != expected_sha256 or destination.stat().st_size != source_size:
            raise AssetPreparationError("Source bytes changed during staging")
    except OSError as error:
        raise AssetPreparationError("Cannot stage verified input bytes") from error


def prepare_toolchain_assets(
    *, root: Path, native_records, helper_jar: bytes,
    output: Path | None = None, driver_dir: Path | None = None,
):
    """Validate verified native inputs and stage deterministic dual-ABI assets."""
    root = Path(root).resolve()
    output = Path(output) if output is not None else root / "build/toolchain"
    if not output.is_absolute():
        output = root / output
    if ".." in output.parts:
        raise AssetPreparationError("Generated output path must be canonical")
    output = Path(os.path.abspath(output))
    _check_output_location(root, output)
    _validate_helper_jar(helper_jar)
    source_capabilities, capabilities = _load_capabilities(root)
    native = _validate_two_records(root, native_records)
    drivers = {abi: _read_driver(root, abi, driver_dir) for abi in ABIS}
    native_files = _native_inventory(native, drivers)
    inventory = _make_asset_inventory(native, sha256_bytes(helper_jar), len(helper_jar))
    manifest = build_manifest(capabilities, native_files, inventory)
    manifest_bytes = canonical_json_bytes(manifest)
    if len(manifest_bytes) > MAX_MANIFEST_BYTES:
        raise AssetPreparationError("Generated toolchain manifest exceeds its byte ceiling")

    output_assets = output / "assets/qfli-toolchain"
    output_jni = output / "jniLibs"
    _check_no_stale_generated_files(output_assets, {
        "capabilities.json", "manifest.json", "qfli-toolchain.jar",
        *(f"jdk-{abi}.zip" for abi in ABIS),
    })
    _check_no_stale_generated_files(output / "assets", {
        "qfli-toolchain/" + name for name in (
            "capabilities.json", "manifest.json", "qfli-toolchain.jar",
            *(f"jdk-{abi}.zip" for abi in ABIS),
        )
    })
    _check_no_stale_generated_files(output_jni, {
        f"{abi}/{name}" for abi in ABIS
        for name in (*native[abi]["libraries"], DRIVER_NAME)
    })
    _ensure_generated_directory(output_assets)
    _write_generated_file(output_assets / "capabilities.json", source_capabilities)
    _write_generated_file(output_assets / "manifest.json", manifest_bytes)
    _write_generated_file(output_assets / "qfli-toolchain.jar", helper_jar)
    for abi in ABIS:
        target_dir = output_jni / abi
        _ensure_generated_directory(target_dir)
        for name in sorted(native[abi]["libraries"]):
            source = native[abi]["jni_root"] / name
            _copy_verified_file(source, target_dir / name, native[abi]["libraries"][name])
        _copy_verified_file(drivers[abi][0], target_dir / DRIVER_NAME, drivers[abi][1])
        _copy_verified_file(
            native[abi]["archive_path"], output_assets / f"jdk-{abi}.zip",
            native[abi]["archive_sha256"], expected_size=native[abi]["archive_size"],
        )
    return {
        "applicationId": PACKAGE_NAME,
        "abis": list(ABIS),
        "capabilitiesSha256": sha256_bytes(source_capabilities),
        "manifestSha256": sha256_bytes(manifest_bytes),
        "nativeFiles": len(native_files),
        "assetFiles": len(inventory["files"]),
        "assetArchives": len(inventory["archives"]),
        "nativeSource": {
            "runId": native[ABIS[0]]["record"]["run_id"],
            "commit": native[ABIS[0]]["record"]["commit"],
            "runUrl": native[ABIS[0]]["record"]["run_url"],
        },
        "output": output.as_posix(),
    }


def _validate_helper_jar(payload: bytes):
    """Accept only the compiled Java-17 helper and its nested classes as data."""
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= 16 * 1024**2:
        raise AssetPreparationError("Compiled toolchain helper JAR is outside its byte limit")
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            infos = archive.infolist()
            if not 1 <= len(infos) <= 512:
                raise AssetPreparationError("Invalid helper JAR class count")
            names = set()
            decoded = 0
            for info in infos:
                name = safe_relative_path(info.filename)
                if (name in names or not re.fullmatch(r"QfliToolchain(?:\$[A-Za-z0-9_$]+)?\.class", name)
                        or info.is_dir() or info.flag_bits & ~0x0806
                        or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                    raise AssetPreparationError("Helper JAR has a foreign or duplicate class")
                _member_type(info)
                names.add(name)
                decoded += info.file_size
                if not 8 <= info.file_size <= 16 * 1024**2 or decoded > 16 * 1024**2:
                    raise AssetPreparationError("Helper JAR exceeds its decoded byte limit")
                with archive.open(info) as stream:
                    header = stream.read(8)
                    if (header[:4] != b"\xca\xfe\xba\xbe"
                            or struct.unpack_from(">HH", header, 4) != (0, 61)):
                        raise AssetPreparationError("Helper JAR is not ordinary Java-17 bytecode")
                    actual = 8
                    for block in iter(lambda: stream.read(64 * 1024), b""):
                        actual += len(block)
                        if actual > info.file_size:
                            raise AssetPreparationError("Helper JAR decoded size changed")
                    if actual != info.file_size:
                        raise AssetPreparationError("Helper JAR decoded size disagrees with inventory")
            if "QfliToolchain.class" not in names:
                raise AssetPreparationError("Helper JAR lacks its main class")
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError,
            struct.error, zlib.error) as error:
        raise AssetPreparationError("Cannot inspect compiled helper JAR") from error


def _deterministic_jar(class_dir: Path) -> bytes:
    output = io.BytesIO()
    names = sorted(path.relative_to(class_dir).as_posix()
                   for path in class_dir.rglob("*.class") if path.is_file())
    if not names:
        raise AssetPreparationError("Hosted javac produced no helper classes")
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, (class_dir / name).read_bytes())
    return output.getvalue()


def compile_helper_jar(*, root: Path, runner_temp: Path | None = None) -> bytes:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("The Java helper may be compiled only on GitHub Actions")
    javac = shutil.which("javac")
    if not javac:
        raise RuntimeError("The GitHub runner does not provide javac")
    source = root / "native/toolchain/java/QfliToolchain.java"
    _require_real_path(source)
    if not source.is_file():
        raise AssetPreparationError("Java helper source is unavailable")
    parent = runner_temp or Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir()))
    if not parent.is_absolute():
        raise AssetPreparationError("RUNNER_TEMP must be an absolute real directory")
    _require_real_path(parent)
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qfli-toolchain-helper-", dir=parent) as scratch:
        scratch_path = Path(scratch)
        classes = scratch_path / "classes"
        classes.mkdir()
        environment = dict(os.environ)
        for name in ("JDK_JAVAC_OPTIONS", "JDK_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS",
                     "_JAVA_OPTIONS", "CLASSPATH"):
            environment.pop(name, None)
        result = subprocess.run(
            [javac, "--release", "17", "-encoding", "UTF-8", "-proc:none",
             "-classpath", str(classes), "-d", str(classes), str(source)],
            cwd=scratch_path, capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=False, timeout=180, env=environment,
        )
        if result.returncode:
            raise RuntimeError("Hosted Java helper compilation failed: " + result.stderr[-4000:])
        payload = _deterministic_jar(classes)
        _validate_helper_jar(payload)
        return payload


def require_github_actions():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("ci_java_toolchain_assets.py may run only on GitHub Actions")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare",))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--provenance", type=Path, default=DEFAULT_PROVENANCE)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--driver-dir", type=Path, default=None)
    args = parser.parse_args()
    require_github_actions()
    root = args.root.resolve()
    provenance = args.provenance if args.provenance.is_absolute() else root / args.provenance
    records = _read_provenance_records(root, provenance)
    helper_jar = compile_helper_jar(root=root)
    result = prepare_toolchain_assets(
        root=root, native_records=records, helper_jar=helper_jar,
        output=args.output, driver_dir=args.driver_dir,
    )
    sys.stdout.buffer.write(canonical_json_bytes(result) + b"\n")


if __name__ == "__main__":
    main()
