#!/usr/bin/env python3
"""Inspect the final Java Android extension APK on GitHub-hosted runners.

The inspector binds the APK's manifest, assets and native libraries to the
prepared ``build/toolchain`` stage and an exact Core-produced capability pair.
The workflow must run the pinned Core producer and its successful ``--check``
on untouched source before Python consumption. Pair integrity is not origin
verification. This inspector never builds, signs or promotes a package.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import selectors
import signal
import stat
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
import zlib
from typing import Mapping, Sequence

import ci_android_package_identity
import ci_java_toolchain_assets as assets
import ci_java_toolchain_build as driver_build


EXPECTED_EXTENSION_ID = "com.azurekiln.qfli.java.toolchain"
EXPECTED_NEXT_AUTHORITY = "67b384e0be946af43796852ceb920f15ee0b5c42"
ANDROID_NS = "http://schemas.android.com/apk/res/android"
ANDROID = "{" + ANDROID_NS + "}"
ABIS = ("arm64-v8a", "x86_64")
MAX_MANIFEST_XML_BYTES = 1024 * 1024
MAX_RESOURCE_TABLE_BYTES = 64 * 1024**2
MAX_SIGNATURE_MEMBER_BYTES = 2 * 1024**2
MAX_INSPECTION_TOOL_SECONDS = 120
MAX_INSPECTION_TOOL_STDOUT_BYTES = MAX_MANIFEST_XML_BYTES
MAX_INSPECTION_TOOL_STDERR_BYTES = 2048
INSPECTION_TOOL_READ_BYTES = 64 * 1024
INSPECTION_TOOL_CLEANUP_SECONDS = 2
INSPECTION_TOOL_POLL_SECONDS = 0.02
SIGNATURE_MEMBER = re.compile(r"META-INF/[^/]+\.(?:SF|RSA|DSA|EC)\Z", re.IGNORECASE)
MANIFEST_DECODER_SOURCE = Path(__file__).resolve().parent / "java/QfliApkManifestDecoder.java"


class ApkInspectionError(ValueError):
    """The APK or its generated toolchain stage violates the package contract."""


def _fail(message: str) -> ApkInspectionError:
    return ApkInspectionError(message)


def require_github_actions(environ: Mapping[str, str] | None = None) -> None:
    environment = os.environ if environ is None else environ
    if environment.get("GITHUB_ACTIONS") != "true":
        raise _fail("Java toolchain APK inspection runs on GitHub Actions only")


def _absolute_path(path: Path, *, must_exist: bool, label: str) -> Path:
    path = Path(os.path.abspath(Path(path).expanduser()))
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        if current.is_symlink():
            raise _fail(f"{label} traverses a symbolic link")
    if must_exist and not path.exists():
        raise _fail(f"{label} does not exist")
    return path


def _regular_file(path: Path, label: str, *, maximum: int | None = None) -> int:
    _absolute_path(path, must_exist=True, label=label)
    if path.is_symlink() or not path.is_file():
        raise _fail(f"{label} is not a regular file")
    size = path.stat().st_size
    if size <= 0 or (maximum is not None and size > maximum):
        raise _fail(f"{label} has an invalid byte size")
    return size


def _sha256_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def _sdk_executable(path: Path, sdk_root: Path) -> Path | None:
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(sdk_root)
    except (OSError, RuntimeError, ValueError):
        return None
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        return None
    return resolved


def _numeric_version(value: str) -> tuple[int, ...] | None:
    if not re.fullmatch(r"\d+(?:\.\d+)*", value):
        return None
    return tuple(int(part) for part in value.split("."))


def _versioned_directories(parent: Path, *, latest_first: bool = False) -> list[Path]:
    if not parent.is_dir():
        return []
    try:
        entries = [item for item in parent.iterdir() if item.is_dir()]
    except OSError as error:
        raise _fail(f"Cannot enumerate Android SDK tools under {parent}") from error
    versions = [(version, item) for item in entries
                if (version := _numeric_version(item.name)) is not None]
    versions.sort(key=lambda item: item[0], reverse=True)
    result = [item for _, item in versions]
    latest = parent / "latest"
    if latest_first and latest.is_dir():
        result.insert(0, latest)
    return result


def resolve_sdk_tools(environ: Mapping[str, str] | None = None) -> dict[str, object]:
    """Resolve manifest decoder and zipalign from the selected Android SDK."""
    try:
        sdk_root, sdk_source = ci_android_package_identity.resolve_android_sdk(environ)
    except ci_android_package_identity.PackageIdentityError as error:
        raise _fail(str(error)) from error
    analyzer = None
    for version in _versioned_directories(sdk_root / "cmdline-tools", latest_first=True):
        analyzer = _sdk_executable(version / "bin" / "apkanalyzer", sdk_root)
        if analyzer is not None:
            break
    if analyzer is None:
        raise _fail("Android SDK apkanalyzer is required to decode the final manifest")

    zipalign = None
    for version in _versioned_directories(sdk_root / "build-tools"):
        for name in ("zipalign", "zipalign.exe"):
            zipalign = _sdk_executable(version / name, sdk_root)
            if zipalign is not None:
                break
        if zipalign is not None:
            break
    if zipalign is None:
        raise _fail("Android SDK zipalign is required for the final 16 KiB APK check")
    return {
        "root": sdk_root,
        "source": sdk_source,
        "apkanalyzer": analyzer,
        "zipalign": zipalign,
    }


def _validate_sdk_tools(tools: Mapping[str, object], environ: Mapping[str, str]) -> dict[str, object]:
    """Confine injected SDK tools and match any selected SDK environment."""
    if not isinstance(tools, Mapping) or set(tools) != {
            "root", "source", "apkanalyzer", "zipalign"}:
        raise _fail("Android SDK tool selection has missing or unexpected fields")
    root = Path(tools["root"])
    _absolute_path(root, must_exist=True, label="Android SDK root")
    if root.is_symlink() or not root.is_dir():
        raise _fail("Selected Android SDK root is not a real directory")
    root = root.resolve(strict=True)
    source = tools["source"]
    if not isinstance(source, str) or not source:
        raise _fail("Selected Android SDK source is invalid")
    configured = [name for name in ("ANDROID_HOME", "ANDROID_SDK_ROOT")
                  if environ.get(name, "").strip()]
    if not configured:
        raise _fail("Android SDK environment is required")
    for key in ("apkanalyzer", "zipalign"):
        if _sdk_executable(Path(tools[key]), root) is None:
            raise _fail(f"Selected Android SDK {key} is missing or escapes the SDK root")
    try:
        expected = resolve_sdk_tools(environ)
    except ci_android_package_identity.PackageIdentityError as error:
        raise _fail("Android SDK environment is invalid") from error
    for key in ("root", "source", "apkanalyzer", "zipalign"):
        actual = str(tools[key]) if key == "source" else Path(tools[key]).resolve(strict=True)
        selected = str(expected[key]) if key == "source" else Path(expected[key]).resolve(strict=True)
        if actual != selected:
            raise _fail("Selected Android SDK tools differ from the SDK resolver")
    root = Path(expected["root"])
    return {
        "root": root,
        "source": expected["source"],
        "apkanalyzer": Path(expected["apkanalyzer"]),
        "zipalign": Path(expected["zipalign"]),
    }


def _terminate_tool_process(process: subprocess.Popen) -> None:
    # Never poll/reap the leader before signalling its group. WNOWAIT keeps
    # even an exited leader's PID reserved, so the PGID cannot be reused.
    os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _tool_group_is_quiet(pgid: int, *, deadline: float) -> bool:
    # SIGKILL delivery is asynchronous. Check that no executable group member
    # remains before reporting success, while the unreaped leader pins PGID.
    with os.scandir("/proc") as entries:
        for entry in entries:
            if time.monotonic() >= deadline:
                return False
            if not entry.name.isdecimal():
                continue
            try:
                fields = Path(entry.path, "stat").read_bytes().rsplit(b")", 1)[1].split()
            except FileNotFoundError:
                continue
            if int(fields[2]) == pgid and fields[0] not in {b"Z", b"X"}:
                return False
    return True


def _run_bounded_tool(command: list[str], *, label: str) -> subprocess.CompletedProcess[bytes]:
    """Capture trusted SDK tools in one owned Linux group with finite pipe drain.

    Descendants that leave this group are not contained. Their retained pipes
    fail the drain deadline; descendants that also close pipes are out of scope.
    """
    if not sys.platform.startswith("linux") or not all(
            hasattr(os, name) for name in ("waitid", "WNOWAIT", "killpg")):
        raise _fail("Bounded Android SDK inspection requires Linux waitid/WNOWAIT")
    stdout = bytearray()
    stderr = bytearray()
    selector = selectors.DefaultSelector()
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            bufsize=0, start_new_session=True,
        )
    except OSError as error:
        selector.close()
        raise _fail(f"Could not execute Android SDK {label}") from error
    assert process.stdout is not None and process.stderr is not None
    streams = (process.stdout, process.stderr)
    deadline = time.monotonic() + MAX_INSPECTION_TOOL_SECONDS
    cleanup_deadline: float | None = None
    group_signalled = False
    failure: str | None = None
    cause: Exception | None = None

    def close_pipes() -> None:
        nonlocal failure, cause
        for stream in streams:
            if stream.closed:
                continue
            try:
                selector.unregister(stream)
            except KeyError:
                pass
            except (OSError, ValueError) as error:
                failure = failure or f"Could not close Android SDK {label} capture"
                cause = error
            try:
                stream.close()
            except (OSError, ValueError) as error:
                failure = failure or f"Could not close Android SDK {label} capture"
                cause = error

    def capture(timeout: float) -> None:
        nonlocal failure
        if not selector.get_map():
            time.sleep(timeout)
            return
        for key, _events in selector.select(timeout):
            captured, limit = key.data
            try:
                chunk = os.read(key.fd, INSPECTION_TOOL_READ_BYTES)
            except BlockingIOError:
                continue
            if not chunk:
                selector.unregister(key.fileobj)
                key.fileobj.close()
                continue
            remaining = limit - len(captured)
            captured.extend(chunk[:remaining])
            if captured is stdout and len(chunk) > remaining:
                failure = (
                    f"Android SDK {label} exceeded its "
                    f"{MAX_INSPECTION_TOOL_STDOUT_BYTES}-byte output limit"
                )
                break

    try:
        for stream, captured, limit in (
                (process.stdout, stdout, MAX_INSPECTION_TOOL_STDOUT_BYTES),
                (process.stderr, stderr, MAX_INSPECTION_TOOL_STDERR_BYTES)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, (captured, limit))
        while True:
            exited = os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            now = time.monotonic()
            if cleanup_deadline is None:
                if now >= deadline:
                    failure = failure or f"Android SDK {label} timed out"
                if failure or exited is not None:
                    cleanup_deadline = now + INSPECTION_TOOL_CLEANUP_SECONDS
                    _terminate_tool_process(process)
                    group_signalled = True
            if cleanup_deadline is not None:
                if failure:
                    close_pipes()
                if (exited is not None
                        and _tool_group_is_quiet(process.pid, deadline=cleanup_deadline)
                        and not selector.get_map()):
                    break
                if time.monotonic() >= cleanup_deadline:
                    failure = failure or f"Android SDK {label} cleanup timed out (retained pipes or descendants)"
                    break
            remaining = (cleanup_deadline if cleanup_deadline is not None else deadline) - time.monotonic()
            try:
                capture(max(0, min(INSPECTION_TOOL_POLL_SECONDS, remaining)))
            except OSError as error:
                failure = failure or f"Could not capture Android SDK {label} output"
                cause = error
    except (OSError, ValueError) as error:
        failure = failure or f"Could not capture or clean up Android SDK {label}"
        cause = error
    finally:
        # Raw, nonblocking pipes have no reader threads or buffered locks to
        # join. Every exceptional path shares one finite cleanup budget.
        cleanup_deadline = cleanup_deadline or time.monotonic() + INSPECTION_TOOL_CLEANUP_SECONDS
        try:
            close_pipes()
            if not group_signalled:
                _terminate_tool_process(process)
        except (OSError, ValueError) as error:
            failure = failure or f"Could not clean up Android SDK {label}"
            cause = error
        finally:
            # Reap even if a pipe close or the final group signal failed.
            # Nothing may signal this PGID after this ownership release.
            try:
                process.wait(timeout=max(0, cleanup_deadline - time.monotonic()))
            except (OSError, subprocess.TimeoutExpired) as error:
                failure = failure or f"Android SDK {label} cleanup timed out or lost child ownership"
                cause = error
            finally:
                try:
                    selector.close()
                except OSError as error:
                    failure = failure or f"Could not close Android SDK {label} capture"
                    cause = error

    if failure:
        raise _fail(failure) from cause
    return subprocess.CompletedProcess(command, process.returncode, bytes(stdout), bytes(stderr))


def _run_tool(command: list[str], *, runner=None, label: str) -> subprocess.CompletedProcess[bytes]:
    try:
        if runner is None:
            completed = _run_bounded_tool(command, label=label)
        else:
            completed = runner(
                command, capture_output=True, text=False, check=False,
                timeout=MAX_INSPECTION_TOOL_SECONDS,
            )
    except subprocess.TimeoutExpired as error:
        raise _fail(f"Android SDK {label} timed out") from error
    except OSError as error:
        raise _fail(f"Could not execute Android SDK {label}") from error
    if completed.returncode != 0:
        diagnostic = getattr(completed, "stderr", b"") or b""
        if isinstance(diagnostic, bytes):
            diagnostic = diagnostic[:MAX_INSPECTION_TOOL_STDERR_BYTES].decode(
                "utf-8", errors="replace",
            )
        else:
            diagnostic = str(diagnostic)[:MAX_INSPECTION_TOOL_STDERR_BYTES]
        raise _fail(f"Android SDK {label} failed with exit code {completed.returncode}: {diagnostic}")
    return completed


def manifest_decoder_classpath(tools: Mapping[str, object]) -> Path:
    """Use the same SDK installation's structured binary-resource parser."""
    classpath = Path(tools["apkanalyzer"]).parent.parent / "lib/apkanalyzer-classpath.jar"
    _regular_file(classpath, "Android SDK manifest parser classpath")
    try:
        classpath.resolve(strict=True).relative_to(Path(tools["root"]).resolve(strict=True))
    except ValueError as error:
        raise _fail("Android SDK manifest parser classpath escapes the SDK root") from error
    return classpath


def decode_manifest(apk: Path, *, tools: Mapping[str, object], runner=None) -> tuple[bytes, dict]:
    """Serialize SDK-decoded final APK attributes with proper XML escaping."""
    classpath = manifest_decoder_classpath(tools)
    _regular_file(MANIFEST_DECODER_SOURCE, "Manifest decoder source")
    command = ["java", "-cp", str(classpath), str(MANIFEST_DECODER_SOURCE), str(apk)]
    completed = _run_tool(command, runner=runner, label="structured manifest decoder")
    body = completed.stdout
    if not isinstance(body, bytes):
        raise _fail("SDK manifest decoder output is not raw UTF-8 bytes")
    try:
        body.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise _fail("SDK manifest decoder output is not valid UTF-8") from error
    if not body or len(body) > MAX_MANIFEST_XML_BYTES:
        raise _fail("Decoded Android manifest exceeds its byte limit")
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", body, re.IGNORECASE):
        raise _fail("Decoded Android manifest contains a DTD or entity declaration")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as error:
        raise _fail("SDK manifest decoder returned malformed manifest XML") from error
    return body, _validate_manifest(root)


def _attribute(element: ET.Element, name: str, *, required: bool = True) -> str | None:
    value = element.attrib.get(ANDROID + name)
    if required and value is None:
        raise _fail(f"Android manifest lacks android:{name}")
    return value


def _positive_decimal(value: str | None, label: str) -> int:
    if value is None or not re.fullmatch(r"[1-9][0-9]*", value):
        raise _fail(f"Android manifest has an invalid {label}")
    result = int(value)
    if result > 2_147_483_647:
        raise _fail(f"Android manifest {label} exceeds the supported range")
    return result


# Every Android component this extension must not declare, at any manifest level.
# The check is by explicit name so a rejection never depends on a fallthrough.
FORBIDDEN_COMPONENTS = (
    "activity", "activity-alias", "service", "receiver", "provider",
    "instrumentation",
)
FORBIDDEN_PERMISSION_ELEMENTS = (
    "permission", "permission-group", "permission-tree", "uses-permission",
    "uses-permission-sdk-23", "uses-permission-sdk-m",
)
# Both messages keep the wording the fallthrough already used, so a named
# rejection and an unnamed one report the same way.
COMPONENT_MESSAGES = {
    "manifest": "Extension manifest contains an unexpected component or element: {name}",
    "application": "Extension application contains an unexpected component: {name}",
}
PERMISSION_MESSAGES = {
    "manifest": "Extension manifest declares an Android permission",
    "application": "Extension application declares an Android permission",
}


def _reject_components_and_permissions(element: ET.Element, *, where: str) -> None:
    for child in element:
        name = child.tag.rsplit("}", 1)[-1].lower()
        if name in FORBIDDEN_COMPONENTS:
            raise _fail(COMPONENT_MESSAGES[where].format(name=name))
        if name in FORBIDDEN_PERMISSION_ELEMENTS:
            raise _fail(PERMISSION_MESSAGES[where])
        if name.startswith(("permission", "uses-permission")):
            # Any other permission-shaped element is rejected by the same rule,
            # so a future Android addition cannot slip past the explicit names.
            raise _fail(PERMISSION_MESSAGES[where])


def _validate_manifest(root: ET.Element) -> dict:
    if root.tag != "manifest":
        raise _fail("Decoded Android document is not a manifest")
    if root.attrib.get("package") != EXPECTED_EXTENSION_ID:
        raise _fail("APK package ID does not match the explicit Java extension ID")
    allowed_root_attrs = {
        "package", ANDROID + "versionCode", ANDROID + "versionName",
        ANDROID + "compileSdkVersion", ANDROID + "compileSdkVersionCodename",
        ANDROID + "platformBuildVersionCode", ANDROID + "platformBuildVersionName",
        "platformBuildVersionCode", "platformBuildVersionName",
    }
    if set(root.attrib) - allowed_root_attrs:
        raise _fail("Android manifest has an unexpected root attribute")
    version_code = _positive_decimal(_attribute(root, "versionCode"), "versionCode")
    version_name = _attribute(root, "versionName")
    if not version_name or not version_name.isascii() or len(version_name.encode("ascii")) > 128:
        raise _fail("Android manifest has an invalid versionName")

    _reject_components_and_permissions(root, where="manifest")
    uses_sdk = []
    applications = []
    for child in root:
        if child.tag == "uses-sdk":
            uses_sdk.append(child)
        elif child.tag == "application":
            applications.append(child)
        else:
            name = child.tag.rsplit("}", 1)[-1]
            if name.lower().startswith(("permission", "uses-permission")):
                raise _fail("Extension manifest declares an Android permission")
            raise _fail(f"Extension manifest contains an unexpected component or element: {name}")
    if len(uses_sdk) != 1 or len(applications) != 1:
        raise _fail("Extension manifest must contain one uses-sdk and one application")
    sdk = uses_sdk[0]
    if set(sdk.attrib) - {ANDROID + "minSdkVersion", ANDROID + "targetSdkVersion",
                          ANDROID + "maxSdkVersion"} or list(sdk):
        raise _fail("Extension manifest uses-sdk element has unexpected content")
    min_sdk = _positive_decimal(_attribute(sdk, "minSdkVersion"), "minSdkVersion")
    target_value = _attribute(sdk, "targetSdkVersion", required=False)
    target_sdk = _positive_decimal(target_value, "targetSdkVersion") if target_value else None
    if min_sdk < 29 or (target_sdk is not None and target_sdk < 29):
        raise _fail("Extension manifest does not meet the Android API 29 floor")

    application = applications[0]
    allowed_application_attrs = {
        ANDROID + "hasCode", ANDROID + "extractNativeLibs", ANDROID + "debuggable",
    }
    forbidden_application_attrs = {
        ANDROID + "permission", ANDROID + "name", ANDROID + "process",
        ANDROID + "taskAffinity", ANDROID + "backupAgent", ANDROID + "manageSpaceActivity",
    }
    if set(application.attrib) & forbidden_application_attrs:
        raise _fail("Extension application declares a permission or executable component")
    if set(application.attrib) - allowed_application_attrs:
        raise _fail("Extension application has an unexpected attribute")
    if _attribute(application, "hasCode") != "false":
        raise _fail("Extension application must declare android:hasCode=false")
    if _attribute(application, "extractNativeLibs") != "true":
        raise _fail("Extension application must extract its native libraries")
    if _attribute(application, "debuggable", required=False) not in (None, "false"):
        raise _fail("Release extension APK must not be debuggable")

    _reject_components_and_permissions(application, where="application")
    metadata: dict[str, str] = {}
    for child in application:
        if child.tag != "meta-data" or list(child):
            name = child.tag.rsplit("}", 1)[-1]
            if name.lower().startswith(("permission", "uses-permission")):
                raise _fail("Extension application declares an Android permission")
            raise _fail(f"Extension application contains an unexpected component: {name}")
        if set(child.attrib) != {ANDROID + "name", ANDROID + "value"}:
            raise _fail("Extension metadata must use exactly android:name and android:value")
        name = child.attrib[ANDROID + "name"]
        value = child.attrib[ANDROID + "value"]
        if not name.startswith("com.azurekiln.qfli.toolchain.") or name in metadata:
            raise _fail("Extension metadata has a foreign or duplicate name")
        metadata[name] = value
    metadata_bytes = sum(len(name.encode("utf-8")) + len(value.encode("utf-8"))
                         for name, value in metadata.items())
    if metadata_bytes > 32 * 1024 or any(len(value.encode("utf-8")) > 16 * 1024
                                         for value in metadata.values()):
        raise _fail("Extension metadata exceeds the frozen byte limits")
    return {
        "packageName": root.attrib["package"],
        "versionCode": version_code,
        "versionName": version_name,
        "minSdkVersion": min_sdk,
        "targetSdkVersion": target_sdk,
        "metadata": metadata,
    }


def _load_canonical_json(path: Path, *, label: str, maximum: int) -> tuple[bytes, object]:
    size = _regular_file(path, label, maximum=maximum)
    if size > maximum:
        raise _fail(f"{label} exceeds its byte limit")
    body = path.read_bytes()
    try:
        value = assets.parse_canonical_json(body, limit=maximum)
    except (assets.AssetPreparationError, UnicodeError, ValueError) as error:
        raise _fail(f"{label} is not canonical UTF-8 JSON") from error
    return body, value


def _require_capability_bytes(path: Path, expected: bytes) -> None:
    _regular_file(path, "Prepared capabilities", maximum=16 * 1024)
    if path.read_bytes() != expected:
        raise _fail("Prepared capability bytes differ from the Core producer output")


def _walk_regular_files(root: Path, *, label: str) -> dict[str, Path]:
    _absolute_path(root, must_exist=True, label=label)
    if root.is_symlink() or not root.is_dir():
        raise _fail(f"{label} is not a real directory")
    result: dict[str, Path] = {}
    for current, directories, filenames in os.walk(root, followlinks=False):
        parent = Path(current)
        for name in directories:
            child = parent / name
            if child.is_symlink() or not child.is_dir():
                raise _fail(f"{label} contains a linked or special directory")
        for name in filenames:
            child = parent / name
            if child.is_symlink() or not child.is_file():
                raise _fail(f"{label} contains a linked or special file")
            relative = child.relative_to(root).as_posix()
            try:
                assets.safe_relative_path(relative)
            except assets.AssetPreparationError as error:
                raise _fail(f"{label} contains a noncanonical path") from error
            if relative in result:
                raise _fail(f"{label} contains a duplicate path")
            result[relative] = child
    return result


def _exact_keys(value, keys: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise _fail(f"{label} has missing or unexpected fields")
    return value


def _same_json_projection(actual, expected) -> bool:
    """Compare decoded projections without Python's bool/integer coercion."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same_json_projection(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_json_projection(left, right) for left, right in zip(actual, expected)
        )
    return actual == expected


def _validate_manifest_projection(manifest: dict, capabilities: dict) -> None:
    required = {
        "schema", "platform", "packageName", "languages", "toolchainVersion",
        "capabilities", "actions", "commands", "driver", "nativeFiles", "assets", "limits",
    }
    _exact_keys(manifest, required, "Generated toolchain manifest")
    if (type(manifest["schema"]) is not int or manifest["schema"] != 1
            or manifest["platform"] != "android"
            or manifest["packageName"] != EXPECTED_EXTENSION_ID
            or not _same_json_projection(manifest["languages"], capabilities["languages"])
            or manifest["toolchainVersion"] != assets.TOOLCHAIN_VERSION
            or not _same_json_projection(manifest["capabilities"], capabilities)):
        raise _fail("Generated toolchain manifest identity disagrees with capabilities")
    if not isinstance(manifest["actions"], list) or any(
            not isinstance(action, str) for action in manifest["actions"]):
        raise _fail("Generated toolchain manifest actions are malformed")
    if not isinstance(manifest["commands"], dict) or any(
            not isinstance(name, str) or not isinstance(filename, str)
            or not assets.NATIVE_BASENAME.fullmatch(filename)
            for name, filename in manifest["commands"].items()):
        raise _fail("Generated toolchain manifest commands are malformed")
    profile = capabilities["platforms"]["android"]
    expected_actions = [item["action"] for item in profile["actions"]]
    expected_commands = {name: item["file"] for name, item in profile["commands"].items()}
    if (not _same_json_projection(manifest["actions"], expected_actions)
            or not _same_json_projection(manifest["commands"], expected_commands)):
        raise _fail("Generated manifest action or command projection is inconsistent")
    if not _same_json_projection(manifest["driver"], {"file": assets.DRIVER_NAME, "kind": "pie"}):
        raise _fail("Generated manifest does not declare the required PIE driver")
    if not _same_json_projection(manifest["limits"], assets.LIMITS):
        raise _fail("Generated manifest limits differ from the Java toolchain contract")
    if (not isinstance(manifest["assets"], dict) or set(manifest["assets"]) != {
            "version", "archives", "files", "links"}
            or manifest["assets"]["version"] != assets.ASSETS_VERSION):
        raise _fail("Generated manifest assets inventory is malformed")


def _native_inventory(prepared: Path, manifest: dict) -> dict[str, dict[str, dict]]:
    root = prepared / "jniLibs"
    if root.is_symlink() or not root.is_dir():
        raise _fail("Prepared jniLibs stage is missing or linked")
    abi_dirs = {entry.name for entry in root.iterdir()}
    if abi_dirs != set(ABIS) or any((root / abi).is_symlink() or not (root / abi).is_dir()
                                    for abi in ABIS):
        raise _fail("Prepared native stage must contain exactly arm64-v8a and x86_64")
    rows = manifest.get("nativeFiles")
    if not isinstance(rows, list) or not 1 <= len(rows) <= assets.MAX_NATIVE_FILES:
        raise _fail("Generated native inventory has an invalid cardinality")
    by_abi: dict[str, dict[str, dict]] = {abi: {} for abi in ABIS}
    for row in rows:
        _exact_keys(row, {"abi", "file", "kind", "size", "sha256"}, "NativeFile record")
        abi, name, kind, size, digest = (row["abi"], row["file"], row["kind"],
                                         row["size"], row["sha256"])
        if (abi not in ABIS or not isinstance(name, str)
                or not assets.NATIVE_BASENAME.fullmatch(name)
                or not isinstance(kind, str) or name in by_abi[abi]
                or kind not in {"pie", "shared"}):
            raise _fail("Generated native inventory contains a duplicate or unsupported kind")
        if (type(size) is not int or not 1 <= size <= assets.MAX_NATIVE_FILE_BYTES
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise _fail("Generated native inventory contains an invalid size or SHA-256")
        path = root / abi / name
        actual_size = _regular_file(path, f"Prepared native input {abi}/{name}",
                                    maximum=assets.MAX_NATIVE_FILE_BYTES)
        actual_size, actual_digest = _sha256_file(path)
        if actual_size != size or actual_digest != digest:
            raise _fail(f"Prepared native bytes differ from manifest inventory: {abi}/{name}")
        try:
            actual_kind = assets.inspect_elf_file(path, abi)
        except (assets.AssetPreparationError, OSError, ValueError, struct.error) as error:
            raise _fail(f"Prepared native ELF is invalid: {abi}/{name}") from error
        if actual_kind != kind:
            raise _fail(f"Prepared native ELF kind differs from manifest: {abi}/{name}")
        if kind == "pie":
            if size > assets.MAX_DRIVER_BYTES:
                raise _fail(f"Prepared PIE exceeds the bounded executable limit: {abi}/{name}")
            if name == assets.DRIVER_NAME:
                try:
                    driver_build.inspect_driver_elf(path.read_bytes(), abi)
                except (driver_build.DriverBuildError, OSError, ValueError, struct.error) as error:
                    raise _fail(f"Prepared PIE has invalid Android dependencies or ELF identity: {abi}/{name}") from error
        by_abi[abi][name] = {**row, "_stagePath": str(path)}
    for abi in ABIS:
        staged = {path.name for path in (root / abi).iterdir()}
        if staged != set(by_abi[abi]):
            raise _fail(f"Prepared native files differ from the generated inventory: {abi}")
        if assets.DRIVER_NAME not in by_abi[abi]:
            raise _fail(f"Prepared {abi} inventory lacks the mandatory PIE driver")
    required_runtime = {
        "libqfli_java.so", "libqfli_javac.so", "libjvm.so", assets.DRIVER_NAME,
    }
    for abi in ABIS:
        if not required_runtime <= set(by_abi[abi]):
            raise _fail(f"Prepared {abi} inventory lacks a required Java runtime library")
        if by_abi[abi][assets.DRIVER_NAME]["kind"] != "pie":
            raise _fail(f"Prepared {abi} inventory lacks a PIE request driver")
        if any(by_abi[abi][name]["kind"] != kind for name, kind in (
                ("libqfli_java.so", "pie"), ("libqfli_javac.so", "pie"),
                ("libjvm.so", "shared"))):
            raise _fail(f"Prepared {abi} runtime library kinds are invalid")
    ordered = sorted(rows, key=lambda row: (row["abi"], row["file"]))
    if rows != ordered:
        raise _fail("Generated native inventory is not in canonical order")
    for command_name, filename in manifest["commands"].items():
        if any(by_abi[abi].get(filename, {}).get("kind") != "pie" for abi in ABIS):
            raise _fail(f"Advertised command {command_name} lacks a PIE in both ABIs")
    return by_abi


def _expected_assets(prepared: Path, manifest: dict,
                     capability_bytes: bytes) -> tuple[dict[str, Path], dict]:
    assets_root = prepared / "assets"
    tree = _walk_regular_files(assets_root, label="Prepared assets stage")
    if any(not path.startswith("qfli-toolchain/") for path in tree):
        raise _fail("Prepared assets stage contains an unowned top-level payload")
    required_names = {
        "qfli-toolchain/manifest.json", "qfli-toolchain/capabilities.json",
        "qfli-toolchain/qfli-toolchain.jar",
        *(f"qfli-toolchain/jdk-{abi}.zip" for abi in ABIS),
    }
    if set(tree) != required_names:
        raise _fail("Prepared assets stage differs from the frozen Java asset layout")
    manifest_bytes, staged_manifest = _load_canonical_json(
        tree["qfli-toolchain/manifest.json"], label="Prepared toolchain manifest",
        maximum=assets.MAX_MANIFEST_BYTES,
    )
    _require_capability_bytes(tree["qfli-toolchain/capabilities.json"], capability_bytes)
    if not _same_json_projection(staged_manifest, manifest):
        raise _fail("Prepared manifest changed during inspection")
    try:
        assets._validate_helper_jar(tree["qfli-toolchain/qfli-toolchain.jar"].read_bytes())
    except (assets.AssetPreparationError, OSError) as error:
        raise _fail("Prepared helper JAR is not the expected Java-17 data payload") from error

    archive_rows = manifest["assets"]["archives"]
    if not isinstance(archive_rows, list) or len(archive_rows) != len(ABIS):
        raise _fail("Java extension must inventory one JDK archive per supported ABI")
    expected_archives = []
    decoded_files: list[dict] = []
    expected_links: list[dict] = []
    for abi in ABIS:
        row = next((item for item in archive_rows
                    if isinstance(item, dict) and item.get("abi") == abi), None)
        _exact_keys(row, {"id", "assetPath", "abi", "size", "sha256"}, "JDK archive record")
        if row["id"] != f"jdk-{abi}" or row["assetPath"] != f"qfli-toolchain/jdk-{abi}.zip":
            raise _fail(f"JDK archive identity is invalid for {abi}")
        path = tree[f"qfli-toolchain/jdk-{abi}.zip"]
        size, digest = _sha256_file(path)
        if (type(row["size"]) is not int or row["size"] != size
                or not isinstance(row["sha256"], str) or row["sha256"] != digest):
            raise _fail(f"Prepared JDK archive differs from its inventory: {abi}")
        try:
            files, layout, links, _decoded = assets.inspect_jdk_archive(path, abi)
        except (assets.AssetPreparationError, OSError, zipfile.BadZipFile, ValueError) as error:
            raise _fail(f"Prepared JDK archive failed its independent inspection: {abi}") from error
        expected_archives.append(dict(row))
        for name, file_row in files.items():
            decoded_files.append({
                "abi": abi,
                "path": f"jdk/{name}",
                "size": file_row["size"],
                "sha256": file_row["sha256"],
                "source": {"archive": row["id"], "entry": name},
            })
        for relative, native_file in links:
            expected_links.append({"abi": abi, "path": f"jdk/{relative}",
                                   "nativeFile": native_file})
        expected_links.extend([
            {"abi": abi, "path": "jdk/bin/java", "nativeFile": "libqfli_java.so"},
            {"abi": abi, "path": "jdk/bin/javac", "nativeFile": "libqfli_javac.so"},
        ])
        if not isinstance(layout, dict):
            raise _fail(f"JDK layout is malformed for {abi}")
    helper = tree["qfli-toolchain/qfli-toolchain.jar"]
    helper_size, helper_digest = _sha256_file(helper)
    direct = [{
        "abi": "common", "path": "qfli-toolchain.jar", "size": helper_size,
        "sha256": helper_digest,
        "source": {"assetPath": "qfli-toolchain/qfli-toolchain.jar"},
    }]
    expected_files = direct + decoded_files
    expected_files.sort(key=lambda item: (item["abi"], item["path"]))
    expected_archives.sort(key=lambda item: item["id"])
    expected_links.sort(key=lambda item: (item["abi"], item["path"], item["nativeFile"]))
    inventory = manifest["assets"]
    if (inventory["archives"] != expected_archives
            or inventory["files"] != expected_files
            or inventory["links"] != expected_links):
        raise _fail("Generated assets manifest does not match staged JDK bytes and layouts")
    return tree, {
        "manifestBytes": manifest_bytes,
        "capabilitiesBytes": capability_bytes,
        "expectedFiles": expected_files,
        "archives": expected_archives,
        "links": expected_links,
    }


def _validate_asset_link_targets(inventory: dict[str, dict[str, dict]], links: list[dict]) -> None:
    for row in links:
        abi = row["abi"]
        native_file = row["nativeFile"]
        if abi not in inventory or native_file not in inventory[abi]:
            raise _fail(f"Asset layout link targets an uninventoried native file: {abi}/{native_file}")


def _zip_entries(apk: Path) -> tuple[zipfile.ZipFile, list[zipfile.ZipInfo]]:
    try:
        archive = zipfile.ZipFile(apk, "r")
        infos = archive.infolist()
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as error:
        raise _fail("Final extension APK is not a readable ZIP archive") from error
    if not infos or len(infos) > assets.MAX_ZIP_ENTRIES:
        archive.close()
        raise _fail("Final APK has an invalid ZIP member count")
    names = set()
    normalized_kinds: dict[str, str] = {}
    for info in infos:
        name = info.filename
        try:
            normalized = assets.safe_relative_path(name, allow_directory=info.is_dir())
            assets._member_type(info)
        except (assets.AssetPreparationError, ValueError) as error:
            archive.close()
            raise _fail("Final APK contains an unsafe path or nonregular ZIP member") from error
        member_kind = "directory" if info.is_dir() else "file"
        if (name in names or normalized in normalized_kinds
                and normalized_kinds[normalized] != member_kind
                or normalized != (name[:-1] if info.is_dir() else name)
                or info.flag_bits & 1
                or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
            archive.close()
            raise _fail("Final APK contains duplicate, encrypted or unsupported ZIP members")
        names.add(name)
        normalized_kinds[normalized] = member_kind
    for name, kind in normalized_kinds.items():
        parts = name.split("/")
        for index in range(1, len(parts)):
            if normalized_kinds.get("/".join(parts[:index])) == "file":
                archive.close()
                raise _fail("Final APK ZIP has a file/directory path conflict")
    return archive, infos


def _hash_zip_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo,
                     *, expected_size: int | None = None, maximum: int | None = None) -> tuple[int, str]:
    if info.is_dir() or info.file_size < 0:
        raise _fail("APK inventory member is not a regular file")
    if expected_size is not None and info.file_size != expected_size:
        raise _fail(f"APK member size differs from its generated stage: {info.filename}")
    if maximum is not None and info.file_size > maximum:
        raise _fail(f"APK structural member exceeds its byte limit: {info.filename}")
    digest = hashlib.sha256()
    actual = 0
    try:
        with archive.open(info, "r") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                actual += len(block)
                if actual > info.file_size:
                    raise _fail(f"APK member exceeds its declared size: {info.filename}")
                digest.update(block)
    except (OSError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error) as error:
        raise _fail(f"Cannot decode APK member: {info.filename}") from error
    if actual != info.file_size:
        raise _fail(f"APK member is truncated: {info.filename}")
    return actual, digest.hexdigest()


def _allowed_structural_member(name: str, info: zipfile.ZipInfo) -> str | None:
    if name == "AndroidManifest.xml":
        return "manifest"
    if name == "resources.arsc":
        return "resources"
    if name == "META-INF/MANIFEST.MF" or SIGNATURE_MEMBER.fullmatch(name):
        return "signature"
    if name == "META-INF/com/android/build/gradle/app-metadata.properties":
        return "build-metadata"
    if name.lower().endswith(".dex"):
        raise _fail("Final extension APK contains dex bytecode")
    if name.startswith("lib/") and name.lower().endswith(".so"):
        raise _fail(f"Final APK contains an unlisted native library: {name}")
    if info.is_dir():
        return "directory"
    return None


def _verify_stage_members(archive: zipfile.ZipFile, infos: list[zipfile.ZipInfo], *,
                          expected_native: dict[str, dict[str, dict]],
                          expected_assets: dict[str, Path],
                          capability_bytes: bytes) -> dict:
    by_name = {info.filename: info for info in infos if not info.is_dir()}
    if len(by_name) != sum(not info.is_dir() for info in infos):
        raise _fail("Final APK contains duplicate regular file members")
    expected: dict[str, tuple[int, str, str]] = {}
    for abi in ABIS:
        for filename, row in expected_native[abi].items():
            path = f"lib/{abi}/{filename}"
            expected[path] = (row["size"], row["sha256"], row["kind"])
    for relative, source in expected_assets.items():
        size, digest = _sha256_file(source)
        expected[f"assets/{relative}"] = (size, digest, "data")

    for member, (expected_size, expected_hash, _kind) in expected.items():
        info = by_name.get(member)
        if info is None:
            raise _fail(f"Final APK is missing generated stage member: {member}")
        size, digest = _hash_zip_member(archive, info, expected_size=expected_size)
        if digest != expected_hash:
            raise _fail(f"Final APK bytes differ from generated stage: {member}")
        if (member == "assets/qfli-toolchain/capabilities.json"
                and archive.read(info) != capability_bytes):
            raise _fail("Final APK capability bytes differ from the Core producer output")

    structural = {}
    for name, info in by_name.items():
        if name in expected:
            continue
        kind = _allowed_structural_member(name, info)
        if kind is None:
            raise _fail(f"Final APK contains an unexpected ELF, data or executable member: {name}")
        if kind == "manifest":
            maximum = MAX_MANIFEST_XML_BYTES * 4
        elif kind == "resources":
            maximum = MAX_RESOURCE_TABLE_BYTES
        elif kind == "signature":
            maximum = MAX_SIGNATURE_MEMBER_BYTES
        else:
            maximum = 64 * 1024
        size, digest = _hash_zip_member(archive, info, maximum=maximum)
        structural[name] = {"kind": kind, "size": size, "sha256": digest}

    if "AndroidManifest.xml" not in structural:
        raise _fail("Final APK lacks AndroidManifest.xml")
    # Directory entries carry no payload and must be parents of an inventoried
    # member; an empty extra directory is not part of the extension package.
    file_names = set(by_name)
    for info in infos:
        if not info.is_dir():
            continue
        directory = info.filename[:-1]
        if not any(name.startswith(directory + "/") for name in file_names):
            raise _fail(f"Final APK contains an unowned empty directory: {info.filename}")
    return {
        "expectedMemberCount": len(expected),
        "members": [
            {"path": name, "size": value[0], "sha256": value[1], "kind": value[2]}
            for name, value in sorted(expected.items())
        ],
        "structuralMembers": structural,
    }


def inspect_apk(apk: Path, prepared_dir: Path, *, capabilities_output: Path,
                 capabilities_digest: Path, environ=None, runner=None,
                 sdk_tools: Mapping[str, object] | None = None) -> dict:
    """Inspect staged/APK bytes against a workflow-verified Core output pair.

    Callers must first run the pinned producer and its successful --check on
    untouched capability source. Loading files establishes only pair integrity;
    it cannot establish that the caller honored that trusted workflow boundary.
    """
    environment = os.environ if environ is None else environ
    require_github_actions(environment)
    apk = _absolute_path(Path(apk), must_exist=True, label="APK path")
    apk_size = _regular_file(apk, "Final extension APK")
    if apk.suffix.lower() != ".apk":
        raise _fail("Final package path must end in .apk")
    prepared = _absolute_path(Path(prepared_dir), must_exist=True, label="Prepared directory")
    if prepared.is_symlink() or not prepared.is_dir():
        raise _fail("Prepared toolchain path is not a real directory")
    selected_sdk = dict(sdk_tools) if sdk_tools is not None else resolve_sdk_tools(environment)
    sdk = _validate_sdk_tools(selected_sdk, environment)

    stage_manifest_path = prepared / "assets/qfli-toolchain/manifest.json"
    stage_capabilities_path = prepared / "assets/qfli-toolchain/capabilities.json"
    manifest_bytes, manifest_value = _load_canonical_json(
        stage_manifest_path, label="Prepared toolchain manifest", maximum=assets.MAX_MANIFEST_BYTES,
    )
    try:
        capability_bytes, capability_hash, capabilities = assets.load_capability_outputs(
            capabilities_output, capabilities_digest,
        )
    except assets.AssetPreparationError as error:
        raise _fail(f"Core capability output pair is invalid: {error}") from error
    _require_capability_bytes(stage_capabilities_path, capability_bytes)
    _validate_manifest_projection(manifest_value, capabilities)
    manifest_hash = hashlib.sha256(manifest_bytes).hexdigest()
    native = _native_inventory(prepared, manifest_value)
    assets_tree, asset_records = _expected_assets(prepared, manifest_value, capability_bytes)
    _validate_asset_link_targets(native, asset_records["links"])

    archive, infos = _zip_entries(apk)
    try:
        apk_inventory = _verify_stage_members(
            archive, infos, expected_native=native, expected_assets=assets_tree,
            capability_bytes=capability_bytes,
        )
    finally:
        archive.close()

    manifest_xml, identity = decode_manifest(apk, tools=sdk, runner=runner)
    expected_metadata = {
        "com.azurekiln.qfli.toolchain.protocol": assets.PROTOCOL,
        "com.azurekiln.qfli.toolchain.language": capabilities["language"],
        "com.azurekiln.qfli.toolchain.version": manifest_value["toolchainVersion"],
        "com.azurekiln.qfli.toolchain.actions": assets.canonical_json_bytes(
            manifest_value["actions"]).decode("utf-8"),
        "com.azurekiln.qfli.toolchain.commands": assets.canonical_json_bytes(
            manifest_value["commands"]).decode("utf-8"),
        "com.azurekiln.qfli.toolchain.assetsVersion": manifest_value["assets"]["version"],
        "com.azurekiln.qfli.toolchain.manifest": "qfli-toolchain/manifest.json",
    }
    if identity["metadata"] != expected_metadata:
        raise _fail("Decoded APK metadata differs from the canonical extension manifest")
    if identity["versionName"] != manifest_value["toolchainVersion"]:
        raise _fail("APK versionName differs from the generated toolchain version")

    zipalign_command = [str(sdk["zipalign"]), "-c", "-P", "16", "4", str(apk)]
    aligned = _run_tool(zipalign_command, runner=runner, label="zipalign -c -P 16")
    native_report = []
    for abi in ABIS:
        for filename, row in sorted(native[abi].items()):
            native_report.append({
                "abi": abi, "file": filename, "kind": row["kind"],
                "size": row["size"], "sha256": row["sha256"],
                "member": f"lib/{abi}/{filename}",
            })
    apk_hash = _sha256_file(apk)[1]
    return {
        "schema": 1,
        "authority": {"nextRevision": 1, "amendment": 5,
                      "commit": EXPECTED_NEXT_AUTHORITY},
        "verification": "extension_apk_matches_generated_stage",
        "candidateState": "development_candidate_pending_core_uid_receipt",
        "releasePromotion": "not_performed",
        "apk": {"path": str(apk), "size": apk_size, "sha256": apk_hash},
        "identity": identity,
        "expectedExtensionId": EXPECTED_EXTENSION_ID,
        "abis": list(ABIS),
        "manifest": {
            "member": "AndroidManifest.xml",
            "decodedSha256": hashlib.sha256(manifest_xml).hexdigest(),
            "toolchainManifestSha256": manifest_hash,
            "capabilitiesSha256": capability_hash,
            "metadata": expected_metadata,
        },
        "nativeFiles": native_report,
        "assets": {
            "files": asset_records["expectedFiles"],
            "archives": asset_records["archives"],
            "links": asset_records["links"],
            "apkMemberCount": sum(item["path"].startswith("assets/")
                                   for item in apk_inventory["members"]),
        },
        "apkInventory": apk_inventory,
        "sdk": {
            "path": str(sdk["root"]), "source": sdk["source"],
            "manifestTool": {
                "name": "sdk_binary_resources_xml_serializer",
                "path": str(MANIFEST_DECODER_SOURCE),
                "sourceSha256": _sha256_file(MANIFEST_DECODER_SOURCE)[1],
                "classpath": str(manifest_decoder_classpath(sdk)),
                "classpathSha256": _sha256_file(manifest_decoder_classpath(sdk))[1],
            },
            "zipalign": {"path": str(sdk["zipalign"]), "arguments": ["-c", "-P", "16", "4"],
                         "returncode": aligned.returncode},
        },
    }


def _write_report(path: Path, report: dict) -> None:
    path = _absolute_path(path, must_exist=False, label="Report path")
    if path.exists() and (path.is_symlink() or not path.is_file()):
        raise _fail("Report path is not a regular file")
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    temporary = path.with_name(path.name + ".tmp")
    if temporary.exists() or temporary.is_symlink():
        raise _fail("Report temporary path already exists")
    try:
        temporary.write_bytes(body)
        os.replace(temporary, path)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inspect",))
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--prepared-dir", required=True, type=Path)
    parser.add_argument("--capabilities-output", required=True, type=Path)
    parser.add_argument("--capabilities-digest", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        require_github_actions()
        report = inspect_apk(
            args.apk, args.prepared_dir, capabilities_output=args.capabilities_output,
            capabilities_digest=args.capabilities_digest,
        )
        _write_report(args.report, report)
    except (ApkInspectionError, assets.AssetPreparationError, driver_build.DriverBuildError,
            ci_android_package_identity.PackageIdentityError, OSError, ValueError,
            zipfile.BadZipFile) as error:
        sys.stderr.write(f"Java toolchain APK inspection failed: {error}\n")
        return 1
    sys.stdout.write(json.dumps({
        "report": str(args.report), "apkSha256": report["apk"]["sha256"],
        "packageName": report["identity"]["packageName"], "abis": report["abis"],
        "nativeFiles": len(report["nativeFiles"]),
        "manifestSha256": report["manifest"]["toolchainManifestSha256"],
        "releasePromotion": report["releasePromotion"],
    }, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
