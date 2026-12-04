#!/usr/bin/env python3
"""Generate actual Core97 ZIP-writer fixtures on GitHub-hosted Linux only.

Only runner scratch is writable. The accepted Dart files are copied verbatim
into a private, non-Flutter package; neither product's dependency tree is used.
The Next lock supplies package versions and archive hashes, not executable code.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen


CORE_REF = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
WRITER = "lib/interop/interop_zip.dart"
PROTOCOL = "lib/interop/interop_protocol.dart"
SOURCES = {
    WRITER: "1184bc70cf4303146155314b781875ffe793ca8a",
    PROTOCOL: "56001d18e5ba40aba3922d8e6e4bf17ed8fdb68f",
}
NEXT_LOCK_REF = "ce6de100593c33f48d326b0a9cb18a7cfcd25e4b"
# Actual pubspec.lock object at NEXT_LOCK_REF (not an abbreviated receipt).
NEXT_LOCK_BLOB = "b89785796b2605d337249cde78936d1049636f34"
PACKAGE_PINS = {
    "archive": {
        "version": "4.2.0",
        "sha256": "ace891da0862b0e4cabbb064ee3fd87b2728b898949fdb366d83fe98342c9f19",
    },
    "path": {
        "version": "1.9.1",
        "sha256": "75cca69d1490965be98c73ceaea117e8a04dd21217b37b292c9ddbec0d955bc5",
    },
}
DART_VERSION = "3.11.5"
PACKAGE_NAME = "qfli_java_zip_writer_fixture"
CASE_IDS = (
    "nested", "unicode", "bom-name", "hidden", "empty", "binary",
    "max-files", "max-bytes", "unicode-path-240",
)
MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_REPORT_BYTES = 8 * 1024 * 1024

DART_DRIVER = r"""import 'dart:convert';
import 'dart:io';

import 'package:qfli_java_zip_writer_fixture/interop/interop_protocol.dart';
import 'package:qfli_java_zip_writer_fixture/interop/interop_zip.dart';

Future<void> main(List<String> args) async {
  if (args.length != 3) throw ArgumentError('input output private-cache');
  final input = jsonDecode(await File(args[0]).readAsString())
      as Map<String, dynamic>;
  final result = <Map<String, Object?>>[];
  var invocations = 0;
  for (final raw in input['cases'] as List<dynamic>) {
    final item = raw as Map<String, dynamic>;
    final id = item['id'] as String;
    final files = <InteropPayloadFile>[];
    for (final rawFile in item['files'] as List<dynamic>) {
      final file = rawFile as Map<String, dynamic>;
      files.add(InteropPayloadFile(
        path: file['path'] as String,
        content: base64Decode(file['bytesBase64'] as String),
      ));
    }
    final session = InteropSession.validate('zip-fixture-$id');
    // Deliberately call the accepted writer even for hidden names. It promises
    // exact emission, not path admission; the actual protocol records admission.
    final archivePath = await writePayloadZip(
      cacheDirectory: '${args[2]}/$id', sessionId: session, files: files,
    );
    invocations++;
    final archive = await File(archivePath).readAsBytes();
    result.add(<String, Object?>{
      'id': id,
      'archiveBase64': base64Encode(archive),
      'archiveBytes': archive.length,
      'files': files.map((file) => <String, Object?>{
        'path': file.path,
        'bytesBase64': base64Encode(file.content),
        'legacyPathAccepted': InteropPath.isValid(file.path),
      }).toList(),
    });
  }
  await File(args[1]).writeAsString(jsonEncode(<String, Object?>{
    'writerInvocations': invocations, 'cases': result,
  }), flush: true);
}
"""


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def blob_id(body: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(body)).encode("ascii") + b"\0" + body).hexdigest()


def require_hosted() -> None:
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
            or sys.platform != "linux"):
        raise RuntimeError("ZIP fixtures require a GitHub-hosted Linux runner")


def absolute_path(value: str, label: str) -> Path:
    if not value or not value.startswith("/") or "\0" in value:
        raise RuntimeError(f"{label} must be an absolute POSIX path")
    if value.startswith("//") or any(part in (".", "..") for part in value.split("/")):
        raise RuntimeError(f"{label} must not contain dot or ambiguous root segments")
    return Path(value)


def directory(path: Path) -> Path:
    """Reject links in every component, without resolving them away first."""
    if not path.is_absolute():
        raise RuntimeError(f"Directory must be absolute: {path}")
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current /= part
        mode = current.lstat().st_mode
        if not stat.S_ISDIR(mode) or stat.S_ISLNK(mode):
            raise RuntimeError(f"Symlink or non-directory in path: {current}")
    return path


def under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def read_regular(path: Path, maximum: int = MAX_SOURCE_BYTES) -> bytes:
    directory(path.parent)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_size > maximum):
            raise RuntimeError(f"Expected bounded, non-aliased regular file: {path}")
        body = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
    final = path.lstat()
    identity = lambda item: (item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns,
                             item.st_ctime_ns, item.st_nlink)
    if (len(body) > maximum or len(body) != before.st_size
            or identity(before) != identity(after) or identity(before) != identity(final)):
        raise RuntimeError(f"File changed while reading: {path}")
    return body


def write_new(path: Path, body: bytes) -> None:
    """Never follow or overwrite an existing destination, including hardlinks."""
    directory(path.parent)
    expected = path.parent.stat()
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        actual = os.fstat(parent_fd)
        if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
            raise RuntimeError(f"Output parent changed: {path.parent}")
        descriptor = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=parent_fd)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(parent_fd)


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")


def git(core: Path, *arguments: str) -> bytes:
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.check_output(["git", "-C", str(core), *arguments],
                                   env=env, timeout=30)


def core_sources(core: Path) -> dict[str, bytes]:
    directory(core)
    if git(core, "rev-parse", "HEAD").decode("ascii").strip() != CORE_REF:
        raise RuntimeError("Core checkout is not the accepted Core97 revision")
    result = {}
    for relative, expected in SOURCES.items():
        if git(core, "rev-parse", f"{CORE_REF}:{relative}").decode("ascii").strip() != expected:
            raise RuntimeError(f"Core tree has an unexpected source blob: {relative}")
        body = read_regular(core / relative)
        if blob_id(body) != expected or body != git(core, "show", f"{CORE_REF}:{relative}"):
            raise RuntimeError(f"Core source differs from its accepted bytes: {relative}")
        result[relative] = body
    return result


def fetch(url: str, maximum: int) -> bytes:
    # Fixed public source/package endpoints only. No credentials or caller URL.
    request = Request(url, headers={"User-Agent": "qfli-java-zip-writer-fixture/1"})
    with urlopen(request, timeout=120) as response:
        if urlsplit(response.geturl()).scheme != "https":
            raise RuntimeError("Source download redirected away from HTTPS")
        body = response.read(maximum + 1)
    if len(body) > maximum:
        raise RuntimeError("Pinned source download exceeded its byte bound")
    return body


def scalar(block: str, indent: int, key: str) -> str:
    values = re.findall(r"(?m)^" + " " * indent + re.escape(key) + r": ([^\n]+)$", block)
    if len(values) != 1:
        raise RuntimeError(f"Lock must have one {key} field")
    value = values[0].strip()
    if value.startswith('"'):
        value = json.loads(value)
    elif value.startswith("'") and value.endswith("'"):
        value = value[1:-1].replace("''", "'")
    if not isinstance(value, str):
        raise RuntimeError(f"Lock {key} must be a string")
    return value


def lock_packages(body: bytes) -> dict[str, dict[str, str]]:
    """Read the fixed pub-generated lock shape, not arbitrary YAML."""
    text = body.decode("utf-8", errors="strict").replace("\r\n", "\n")
    if "\npackages:\n" not in "\n" + text:
        raise RuntimeError("Missing pub lock packages mapping")
    records = {}
    pattern = r"(?ms)^  ([a-z][a-z0-9_]*):\n(.*?)(?=^  [a-z][a-z0-9_]*:\n|^sdks:\n|\Z)"
    for match in re.finditer(pattern, text):
        name, block = match.groups()
        if name in records:
            raise RuntimeError(f"Duplicate locked package: {name}")
        record = {"source": scalar(block, 4, "source")}
        if record["source"] == "hosted":
            record.update(version=scalar(block, 4, "version"),
                          sha256=scalar(block, 6, "sha256"),
                          dependency=scalar(block, 4, "dependency"))
            if (scalar(block, 6, "name") != name
                    or scalar(block, 6, "url") != "https://pub.dev"
                    or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"])
                    or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[+-][a-zA-Z0-9.-]+)?",
                                        record["version"])):
                raise RuntimeError(f"Invalid hosted lock identity: {name}")
        records[name] = record
    if not records:
        raise RuntimeError("Empty pub lock package mapping")
    return records


def seed_lock(packages: dict[str, dict[str, str]]) -> bytes:
    # Seed all hosted candidates from Next. Pub prunes the unused candidates;
    # every surviving package must still match Next exactly before execution.
    lines = ["# Isolated hosted candidates from the immutable Next lock", "packages:"]
    for name, item in sorted(packages.items()):
        if item["source"] != "hosted":
            continue
        dependency = "direct main" if name in PACKAGE_PINS else "transitive"
        lines.extend([
            f"  {name}:", f"    dependency: {json.dumps(dependency)}", "    description:",
            f"      name: {name}", f"      sha256: {json.dumps(item['sha256'])}",
            '      url: "https://pub.dev"', "    source: hosted",
            f"    version: {json.dumps(item['version'])}",
        ])
    lines.extend(["sdks:", '  dart: ">=3.11.5 <4.0.0"', ""])
    return "\n".join(lines).encode("utf-8")


def fixture_inputs() -> list[dict]:
    source = b"class Main { public static void main(String[] a) {} }\n"
    long_path = "\u6e90" * 78 + "/" + "\u7801" * 78 + "/" + "\u957f" * 77 + ".java"
    inventories = [
        ("nested", [("src/Main.java", source),
                    ("src/lib/Helper.java", b"package lib; class Helper {}\n")]),
        ("unicode", [("\u6e90\u7801/\u4f60\u597d.java", "// \u4f60\u597d\n".encode("utf-8")),
                     ("emoji/\U0001f600.java", "// \U0001f600\n".encode("utf-8"))]),
        ("bom-name", [("\ufeffMain.java", source)]),
        ("hidden", [(".hidden/Main.java", source), ("src/.helper.java", b"class Helper {}\n")]),
        ("empty", [("Empty.java", b"")]),
        ("binary", [("data/payload.bin", bytes(range(256)) * 8)]),
        ("max-files", [(f"src/F{index:02d}.java", f"class F{index:02d} {{}}\n".encode("ascii"))
                       for index in range(64)]),
        ("max-bytes", [("Max.java", bytes(range(256)) * 1024)]),
        ("unicode-path-240", [(long_path, source)]),
    ]
    return [{"id": name, "files": [{"path": path, "bytesBase64": base64.b64encode(body).decode("ascii")}
                                  for path, body in files]}
            for name, files in inventories]


def run(command: list[str], log: Path, *, cwd: Path, env: dict[str, str], timeout: int) -> None:
    with log.open("xb") as stream:
        result = subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(f"Hosted command exited {result.returncode}; see {log}")


def uri_path(base: Path, uri: str) -> Path:
    if not isinstance(uri, str):
        raise RuntimeError("Package config URI must be a string")
    value = urlsplit(urljoin(base.as_uri(), uri))
    if value.scheme != "file" or value.netloc or value.query or value.fragment:
        raise RuntimeError("Package config root must be a local file URI")
    return Path(os.path.normpath(unquote(value.path, errors="strict")))


def source_tree(root: Path) -> dict[str, dict]:
    directory(root)
    result = {}
    for path in sorted(root.rglob("*")):
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        body = read_regular(path)
        result[path.relative_to(root).as_posix()] = {"bytes": len(body), "sha256": sha256(body)}
    return result


def verify_cached_package(cache: Path, name: str, item: dict[str, str]) -> dict:
    root = cache / "hosted/pub.dev" / f"{name}-{item['version']}"
    directory(root)
    hash_path = cache / "hosted-hashes/pub.dev" / f"{name}-{item['version']}.sha256"
    if read_regular(hash_path, 128).decode("ascii").strip() != item["sha256"]:
        raise RuntimeError(f"Private pub cache hash differs from Next: {name}")
    # Do not trust the cache's hash sidecar alone. Independently hash the actual
    # published tarball, then match every executable library file and pubspec.
    archive = fetch(f"https://pub.dev/api/archives/{name}-{item['version']}.tar.gz",
                    MAX_SOURCE_BYTES)
    if sha256(archive) != item["sha256"]:
        raise RuntimeError(f"Published package archive differs from Next: {name}")
    expected = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as package:
        for member in package:
            relative = member.name.removeprefix("./")
            if relative != "pubspec.yaml" and not relative.startswith("lib/"):
                continue
            if member.isdir():
                continue
            if (not member.isfile() or any(part in ("", ".", "..") for part in relative.split("/"))
                    or relative in expected or member.size > MAX_SOURCE_BYTES):
                raise RuntimeError(f"Unsafe or duplicate published source: {name}:{relative}")
            total += member.size
            if total > 64 * 1024 * 1024:
                raise RuntimeError(f"Published package source exceeds bound: {name}")
            stream = package.extractfile(member)
            if stream is None:
                raise RuntimeError(f"Missing published package source: {name}:{relative}")
            with stream:
                body = stream.read(MAX_SOURCE_BYTES + 1)
            if len(body) != member.size or read_regular(root / relative) != body:
                raise RuntimeError(f"Private package bytes differ from pinned archive: {name}:{relative}")
            expected[relative] = {"bytes": len(body), "sha256": sha256(body)}
    actual = {"lib/" + path: value for path, value in source_tree(root / "lib").items()}
    pubspec = read_regular(root / "pubspec.yaml")
    actual["pubspec.yaml"] = {"bytes": len(pubspec), "sha256": sha256(pubspec)}
    if actual != expected or not any(path.startswith("lib/") for path in expected):
        raise RuntimeError(f"Private package library inventory differs from pinned archive: {name}")
    text = pubspec.decode("utf-8")
    if scalar(text, 0, "name") != name or scalar(text, 0, "version") != item["version"]:
        raise RuntimeError(f"Private package declares a different identity: {name}")
    return {"version": item["version"], "sha256": item["sha256"],
            "sourceSnapshotSha256": sha256(json_bytes(actual))}


def verify_resolution(package: Path, cache: Path, pinned: dict[str, dict[str, str]]) -> dict:
    resolved = lock_packages(read_regular(package / "pubspec.lock"))
    if not PACKAGE_PINS.keys() <= resolved.keys():
        raise RuntimeError("Private resolution omitted a required writer dependency")
    for name, item in resolved.items():
        approved = pinned.get(name)
        if (item["source"] != "hosted" or not approved
                or any(item.get(field) != approved.get(field) for field in ("source", "version", "sha256"))
                or item["dependency"] != ("direct main" if name in PACKAGE_PINS else "transitive")):
            raise RuntimeError(f"Private resolution is not the immutable Next lock identity: {name}")
    config_path = package / ".dart_tool/package_config.json"
    config = json.loads(read_regular(config_path))
    if config.get("configVersion") != 2 or config.get("generatorVersion") != DART_VERSION:
        raise RuntimeError("Unexpected private package config or Dart generator")
    rows = config.get("packages")
    if not isinstance(rows, list) or len(rows) != len(resolved) + 1:
        raise RuntimeError("Private package config contains an unexpected package inventory")
    seen = set()
    for row in rows:
        name = row.get("name")
        if not isinstance(name, str) or name in seen:
            raise RuntimeError("Duplicate or malformed private package config identity")
        seen.add(name)
        if name == PACKAGE_NAME:
            expected_root = package
        elif name in resolved:
            expected_root = cache / "hosted/pub.dev" / f"{name}-{resolved[name]['version']}"
        else:
            raise RuntimeError(f"Unexpected package config identity: {name}")
        if (uri_path(config_path, row.get("rootUri")) != expected_root
                or row.get("packageUri") != "lib/"
                or not re.fullmatch(r"[0-9]+\.[0-9]+", str(row.get("languageVersion", "")))):
            raise RuntimeError(f"Package config escapes the private pinned roots: {name}")
        directory(expected_root)
    if seen != set(resolved) | {PACKAGE_NAME}:
        raise RuntimeError("Private package config and lock disagree")
    if "pubCache" in config and uri_path(config_path, config["pubCache"]) != cache:
        raise RuntimeError("Package config refers to a shared pub cache")
    return {name: verify_cached_package(cache, name, item) for name, item in sorted(resolved.items())}


def snapshots(package: Path, cache: Path, resolved: dict) -> dict:
    result = {"privateSources": source_tree(package / "lib"),
              "driver": source_tree(package / "bin"), "packageMetadata": {}, "packages": {}}
    for relative in ("pubspec.yaml", "pubspec.lock", ".dart_tool/package_config.json"):
        body = read_regular(package / relative)
        result["packageMetadata"][relative] = {"bytes": len(body), "sha256": sha256(body)}
    if (package / "pubspec_overrides.yaml").exists() or (package / "pubspec_overrides.yaml").is_symlink():
        raise RuntimeError("Private writer package must not have dependency overrides")
    for name, item in resolved.items():
        root = cache / "hosted/pub.dev" / f"{name}-{item['version']}"
        files = {"lib/" + path: value for path, value in source_tree(root / "lib").items()}
        for relative in ("pubspec.yaml",):
            body = read_regular(root / relative)
            files[relative] = {"bytes": len(body), "sha256": sha256(body)}
        cache_hash = read_regular(cache / "hosted-hashes/pub.dev" / f"{name}-{item['version']}.sha256", 128)
        if (cache_hash.decode("ascii").strip() != item["sha256"]
                or sha256(json_bytes(files)) != item["sourceSnapshotSha256"]):
            raise RuntimeError(f"Verified private package changed: {name}")
        result["packages"][name] = files
    return result


def finished_cases(raw: bytes, inputs: list[dict]) -> list[dict]:
    decoded = json.loads(raw)
    rows = decoded.get("cases")
    if (decoded.get("writerInvocations") != len(CASE_IDS) or not isinstance(rows, list)
            or [row.get("id") for row in rows] != list(CASE_IDS)):
        raise RuntimeError("Actual writer did not emit the exact nine-case inventory")
    result = []
    for row, original in zip(rows, inputs):
        encoded = row["archiveBase64"]
        archive = base64.b64decode(encoded, validate=True)
        if (not archive or len(archive) > 1024 * 1024
                or base64.b64encode(archive).decode("ascii") != encoded
                or row.get("archiveBytes") != len(archive)
                or len(row["files"]) != len(original["files"])):
            raise RuntimeError(f"Malformed actual writer output: {row['id']}")
        files = []
        for actual, expected in zip(row["files"], original["files"]):
            if (actual.get("path") != expected["path"]
                    or actual.get("bytesBase64") != expected["bytesBase64"]
                    or type(actual.get("legacyPathAccepted")) is not bool
                    or actual["legacyPathAccepted"] != (row["id"] != "hidden")):
                raise RuntimeError(f"Actual writer/protocol changed fixture input: {row['id']}")
            body = base64.b64decode(expected["bytesBase64"], validate=True)
            files.append({**actual, "bytes": len(body), "sha256": sha256(body)})
        result.append({"id": row["id"], "archiveBase64": encoded,
                       "archiveBytes": len(archive), "archiveSha256": sha256(archive),
                       "files": files, "totalUncompressedBytes": sum(file["bytes"] for file in files)})
    return result


def generate(core_value: str, output_value: str) -> None:
    require_hosted()
    runner = directory(absolute_path(os.environ.get("RUNNER_TEMP", ""), "RUNNER_TEMP"))
    core = directory(absolute_path(core_value, "Core checkout"))
    output = absolute_path(output_value, "Fixture output")
    directory(output.parent)
    if output == runner or not under(output, runner):
        raise RuntimeError("Fixture output must be a new file strictly below RUNNER_TEMP")
    protected = [core, Path(__file__).absolute().parents[1]]
    if os.environ.get("GITHUB_WORKSPACE"):
        protected.append(directory(absolute_path(os.environ["GITHUB_WORKSPACE"], "GITHUB_WORKSPACE")))
    for root in protected:
        directory(root)
        if under(output, root) or under(runner, root) or under(root, runner):
            raise RuntimeError("Runner scratch/output overlaps a protected source checkout")
    if output.exists() or output.is_symlink():
        raise RuntimeError("Fixture output must not already exist or alias another file")
    output_parent = output.parent.stat()
    original_sources = core_sources(core)
    flutter = directory(absolute_path(os.environ.get("QFLI_FLUTTER_ROOT", ""), "QFLI_FLUTTER_ROOT"))
    if under(output, flutter):
        raise RuntimeError("Fixture output overlaps the prepared SDK")
    dart = flutter / "bin/cache/dart-sdk/bin/dart"
    dart_body = read_regular(dart, 128 * 1024 * 1024)
    if not os.access(dart, os.X_OK):
        raise RuntimeError("The already prepared Dart executable is not executable")
    work = Path(tempfile.mkdtemp(prefix="qfli-java-zip-writer-", dir=runner))
    reports = work / "reports"
    package = work / "package"
    cache = work / "pub-cache"
    for path in (reports, package, cache, work / "home", work / "tmp",
                 package / "lib/interop", package / "bin"):
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    receipt = {"schema": 1, "status": "generating", "coreRevision": CORE_REF,
               "output": str(output), "workDirectory": str(work)}
    try:
        lock_body = fetch(
            f"https://raw.githubusercontent.com/azurekiln2333/qflistudio-next/{NEXT_LOCK_REF}/pubspec.lock",
            1024 * 1024,
        )
        if blob_id(lock_body) != NEXT_LOCK_BLOB:
            raise RuntimeError("Immutable Next lock source does not match its actual Git blob")
        pinned = lock_packages(lock_body)
        for name, pin in PACKAGE_PINS.items():
            if (pinned.get(name, {}).get("source") != "hosted"
                    or any(pinned[name].get(field) != value for field, value in pin.items())):
                raise RuntimeError(f"Next lock differs from the approved writer package: {name}")
        write_new(reports / "next-pubspec.lock", lock_body)
        for relative, body in original_sources.items():
            write_new(package / relative, body)
        pubspec = (f"name: {PACKAGE_NAME}\npublish_to: none\nenvironment:\n"
                   '  sdk: ">=3.11.5 <4.0.0"\ndependencies:\n'
                   '  archive: "4.2.0"\n  path: "1.9.1"\n').encode("utf-8")
        write_new(package / "pubspec.yaml", pubspec)
        write_new(package / "pubspec.lock", seed_lock(pinned))
        write_new(package / "bin/generate.dart", DART_DRIVER.encode("utf-8"))
        inputs = fixture_inputs()
        input_body = json_bytes({"cases": inputs})
        input_path = work / "inputs.json"
        write_new(input_path, input_body)
        env = {key: value for key, value in os.environ.items()
               if not key.startswith(("DART_", "PUB_", "FLUTTER_", "XDG_"))}
        env.update({"PUB_CACHE": str(cache), "PUB_HOSTED_URL": "https://pub.dev",
                    "PUB_ENVIRONMENT": "ci:qfli-java-zip-writer-fixture",
                    "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
                    "TMP": str(work / "tmp"), "TEMP": str(work / "tmp"),
                    "XDG_CACHE_HOME": str(work / "home/.cache"),
                    "XDG_CONFIG_HOME": str(work / "home/.config"),
                    "DART_SUPPRESS_ANALYTICS": "true", "DART_DISABLE_ANALYTICS": "true",
                    "FLUTTER_SUPPRESS_ANALYTICS": "true", "CI": "true"})
        run([str(dart), "--version"], reports / "dart-version.log", cwd=package, env=env, timeout=30)
        if not re.search(r"Dart SDK version: " + re.escape(DART_VERSION) + r"(?:\s|$)",
                         read_regular(reports / "dart-version.log").decode("utf-8")):
            raise RuntimeError("Prepared Dart SDK differs from the hosted SDK pin")
        run([str(dart), "pub", "get"], reports / "pub-get.log", cwd=package, env=env, timeout=600)
        resolved = verify_resolution(package, cache, pinned)
        for relative, body in original_sources.items():
            if read_regular(package / relative) != body:
                raise RuntimeError(f"Private Core source copy changed before execution: {relative}")
        if (read_regular(package / "pubspec.yaml") != pubspec
                or read_regular(package / "bin/generate.dart") != DART_DRIVER.encode("utf-8")):
            raise RuntimeError("Private fixture driver/declarations changed before execution")
        before = snapshots(package, cache, resolved)
        write_new(reports / "source-snapshots-before.json", json_bytes(before))
        raw_output = work / "writer-output.json"
        # Direct script execution with an explicit, verified package config does
        # not run pub or consult the product/Core package configuration again.
        run([str(dart), "--packages=" + str(package / ".dart_tool/package_config.json"),
             str(package / "bin/generate.dart"), str(input_path), str(raw_output), str(work / "payload-cache")],
            reports / "writer.log", cwd=package, env=env, timeout=180)
        after = snapshots(package, cache, resolved)
        write_new(reports / "source-snapshots-after.json", json_bytes(after))
        if (before != after or core_sources(core) != original_sources
                or read_regular(input_path) != input_body
                or read_regular(reports / "next-pubspec.lock") != lock_body
                or read_regular(dart, 128 * 1024 * 1024) != dart_body):
            raise RuntimeError("Source, lock, input, SDK or package snapshots changed during fixture generation")
        provenance = {
            "writer": {"path": WRITER, "blob": SOURCES[WRITER], "sha256": sha256(original_sources[WRITER])},
            "protocol": {"path": PROTOCOL, "blob": SOURCES[PROTOCOL],
                         "sha256": sha256(original_sources[PROTOCOL])},
            "nextLockRevision": NEXT_LOCK_REF, "nextLockBlob": NEXT_LOCK_BLOB,
            "nextLockPath": "pubspec.lock", "nextLockSha256": sha256(lock_body),
            "packages": resolved, "dartVersion": DART_VERSION,
            "dartExecutableSha256": sha256(dart_body), "writerInvocations": len(CASE_IDS),
            "sourceSnapshotsUnchanged": True,
            "sourceSnapshotSha256": sha256(json_bytes(before)),
        }
        manifest = {"schema": 1, "status": "generated", "coreRevision": CORE_REF,
                    "provenance": provenance,
                    "cases": finished_cases(read_regular(raw_output, MAX_REPORT_BYTES), inputs)}
        encoded = json_bytes(manifest)
        current_parent = directory(output.parent).stat()
        if (current_parent.st_dev, current_parent.st_ino) != (output_parent.st_dev, output_parent.st_ino):
            raise RuntimeError("Fixture output parent changed during generation")
        write_new(reports / "provenance.json", json_bytes(provenance))
        write_new(output, encoded)
        receipt.update(status="generated", cases=len(CASE_IDS), outputBytes=len(encoded),
                       outputSha256=sha256(encoded), sourceSnapshotsUnchanged=True)
    except Exception as error:
        receipt.update(status="failed", error=str(error))
        raise
    finally:
        write_new(reports / "result.json", json_bytes(receipt))
        print(json.dumps(receipt, sort_keys=True), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", required=True, help="Absolute accepted Core97 checkout")
    parser.add_argument("--output", required=True, help="New JSON file strictly below RUNNER_TEMP")
    args = parser.parse_args()
    generate(args.core, args.output)


if __name__ == "__main__":
    main()
