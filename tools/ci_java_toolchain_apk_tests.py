#!/usr/bin/env python3
"""Hosted-only adversarial checks for the Java extension APK inspector.

Package and native inputs are synthetic ZIP/ELF/XML data, but capability pairs
come only from the actual pinned Core CLI followed by its successful --check.
SDK commands remain mocked except for watchdog-isolated Python subprocess
fixtures. These tests do not build APKs or install an Android SDK.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock
import zipfile
import xml.etree.ElementTree as ET

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise RuntimeError("Java toolchain APK inspector tests run on GitHub Actions only")

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_android_package_identity
import ci_java_toolchain_apk as apk_inspector
import ci_java_toolchain_assets as assets
from ci_java_toolchain_assets_tests import run_core_producer

ANDROID = "http://schemas.android.com/apk/res/android"
ANDROID_TAG = "{" + ANDROID + "}"
RUNNER_ENV = {"GITHUB_ACTIONS": "true"}


def _elf_pie(abi: str) -> bytes:
    """Create a bounded PIE accepted by both production ELF inspectors."""
    image = bytearray(0x5000)
    machine = assets.MACHINE[abi]
    image[:64] = struct.pack(
        "<16sHHIQQQIHHHHHH",
        b"\x7fELF\x02\x01\x01" + bytes(9), 3, machine, 1,
        0x10120, 64, 0, 0, 64, 56, 4, 0, 0, 0,
    )

    def phdr(kind, flags, offset, vaddr, size, memory=None, alignment=1):
        return struct.pack("<IIQQQQQQ", kind, flags, offset, vaddr, vaddr,
                           size, size if memory is None else memory, alignment)

    headers = (
        phdr(1, 5, 0, 0x10000, 0x300, alignment=16_384),
        phdr(3, 4, 0x200, 0x10200, len(b"/system/bin/linker64\0")),
        phdr(1, 6, 0x4000, 0x14000, 0x100, alignment=16_384),
        phdr(2, 6, 0x4020, 0x14020, 96, alignment=8),
    )
    for index, header in enumerate(headers):
        start = 64 + 56 * index
        image[start:start + 56] = header
    image[0x120] = 0xC3
    image[0x200:0x200 + len(b"/system/bin/linker64\0")] = b"/system/bin/linker64\0"
    strings = b"\0libc.so\0"
    tags = ((1, 1), (5, 0x14080), (10, len(strings)),
            (0x6FFFFFFB, 0x08000000), (0, 0))
    for index, pair in enumerate(tags):
        image[0x4020 + 16 * index:0x4030 + 16 * index] = struct.pack("<qQ", *pair)
    image[0x4080:0x4080 + len(strings)] = strings
    return bytes(image)


def _elf_shared(abi: str) -> bytes:
    image = bytearray(128)
    image[:64] = struct.pack(
        "<16sHHIQQQIHHHHHH",
        b"\x7fELF\x02\x01\x01" + bytes(9), 3, assets.MACHINE[abi], 1,
        0, 64, 0, 0, 64, 56, 1, 0, 0, 0,
    )
    image[64:120] = struct.pack(
        "<IIQQQQQQ", 1, 4, 0, 0, 0, len(image), len(image), 16_384,
    )
    return bytes(image)


def _helper_jar() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        info = zipfile.ZipInfo("QfliToolchain.class", (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, b"\xca\xfe\xba\xbe\x00\x00\x00\x3dfixture")
    return buffer.getvalue()


def _write_zip(path: Path, members: dict[str, bytes], *, stored: set[str] | None = None) -> None:
    stored = set() if stored is None else stored
    with zipfile.ZipFile(path, "w") as archive:
        for name, body in members.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if name in stored else zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, body)


class SyntheticPackage:
    """One correctly staged dual-ABI package and its decoded manifest."""

    def __init__(self, root: Path, capability_pair: tuple[bytes, bytes]):
        self.root = root
        self.prepared = root / "build/toolchain"
        self.asset_dir = self.prepared / "assets/qfli-toolchain"
        self.jni_dir = self.prepared / "jniLibs"
        self.asset_dir.mkdir(parents=True)
        # Copy only bytes from a successful actual producer + --check fixture.
        # Evidence inputs stay outside the packaged asset allowlist.
        pair_dir = root / "core-capabilities"
        pair_dir.mkdir()
        self.capabilities_output = pair_dir / "capabilities.json"
        self.capabilities_digest = pair_dir / "capabilities.sha256"
        self.capabilities_output.write_bytes(capability_pair[0])
        self.capabilities_digest.write_bytes(capability_pair[1])
        self.capability_bytes, self.capability_hash, self.capabilities = assets.load_capability_outputs(
            self.capabilities_output, self.capabilities_digest,
        )
        (self.asset_dir / "capabilities.json").write_bytes(self.capability_bytes)
        self.helper = _helper_jar()
        (self.asset_dir / "qfli-toolchain.jar").write_bytes(self.helper)
        native_rows = []
        self.native_payloads: dict[str, dict[str, bytes]] = {}
        archive_rows = []
        file_rows = [{
            "abi": "common", "path": "qfli-toolchain.jar", "size": len(self.helper),
            "sha256": hashlib.sha256(self.helper).hexdigest(),
            "source": {"assetPath": "qfli-toolchain/qfli-toolchain.jar"},
        }]
        link_rows = []
        for abi in apk_inspector.ABIS:
            native_dir = self.jni_dir / abi
            native_dir.mkdir(parents=True)
            payloads = {
                "libqfli_toolchain.so": _elf_pie(abi),
                "libqfli_java.so": _elf_pie(abi),
                "libqfli_javac.so": _elf_pie(abi),
                "libjvm.so": _elf_shared(abi),
                "libawt.so": _elf_shared(abi),
                "libnet.so": _elf_shared(abi),
            }
            self.native_payloads[abi] = payloads
            for name, body in payloads.items():
                (native_dir / name).write_bytes(body)
                kind = assets.inspect_elf(body, abi)
                native_rows.append({
                    "abi": abi, "file": name, "kind": kind, "size": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(),
                })

            layout = {
                "version": 1,
                "id": f"android-{abi}-" + hashlib.sha256(abi.encode()).hexdigest(),
                "libraries": [{"path": "lib/server/libjvm.so", "library": "libjvm.so"}],
            }
            archive_members = {
                "layout.json": assets.canonical_json_bytes(layout),
                "lib/modules": b"synthetic module image",
                "release": b'JAVA_VERSION="17.0.20"\n',
                "legal/java/NOTICE": b"Synthetic OpenJDK notice\n",
            }
            archive_path = self.asset_dir / f"jdk-{abi}.zip"
            _write_zip(archive_path, archive_members)
            archive_size = archive_path.stat().st_size
            archive_hash = hashlib.sha256(archive_path.read_bytes()).hexdigest()
            archive_id = f"jdk-{abi}"
            archive_rows.append({
                "abi": abi, "id": archive_id, "assetPath": f"qfli-toolchain/{archive_path.name}",
                "size": archive_size, "sha256": archive_hash,
            })
            for entry, body in archive_members.items():
                file_rows.append({
                    "abi": abi, "path": f"jdk/{entry}", "size": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "source": {"archive": archive_id, "entry": entry},
                })
            link_rows.extend([
                {"abi": abi, "path": "jdk/bin/java", "nativeFile": "libqfli_java.so"},
                {"abi": abi, "path": "jdk/bin/javac", "nativeFile": "libqfli_javac.so"},
                {"abi": abi, "path": "jdk/lib/server/libjvm.so", "nativeFile": "libjvm.so"},
            ])

        native_rows.sort(key=lambda row: (row["abi"], row["file"]))
        archive_rows.sort(key=lambda row: row["id"])
        file_rows.sort(key=lambda row: (row["abi"], row["path"]))
        link_rows.sort(key=lambda row: (row["abi"], row["path"], row["nativeFile"]))
        self.manifest = assets.build_manifest(
            self.capabilities, native_rows,
            {"archives": archive_rows, "files": file_rows, "links": link_rows},
        )
        self.manifest_bytes = assets.canonical_json_bytes(self.manifest)
        (self.asset_dir / "manifest.json").write_bytes(self.manifest_bytes)
        self.expected_assets = {
            path.relative_to(self.prepared / "assets").as_posix(): path
            for path in (self.prepared / "assets").rglob("*") if path.is_file()
        }
        self.apk = root / "valid.apk"
        self.apk_members = self._expected_apk_members()
        self.write_apk()
        self.metadata = self.expected_metadata()
        self.xml = self.manifest_xml()
        self.sdk = {
            "root": root / "sdk",
            "source": "ANDROID_HOME",
            "apkanalyzer": root / "sdk/cmdline-tools/latest/bin/apkanalyzer",
            "zipalign": root / "sdk/build-tools/36.0.0/zipalign",
        }
        self.sdk["root"].mkdir(parents=True)
        self.sdk["apkanalyzer"].parent.mkdir(parents=True)
        self.sdk["zipalign"].parent.mkdir(parents=True)
        for executable in (self.sdk["apkanalyzer"], self.sdk["zipalign"]):
            executable.write_text("synthetic SDK executable\\n", encoding="utf-8")
            executable.chmod(0o755)
        classpath = self.sdk["apkanalyzer"].parent.parent / "lib/apkanalyzer-classpath.jar"
        classpath.parent.mkdir()
        classpath.write_bytes(b"synthetic SDK parser classpath")
        self.environment = {**RUNNER_ENV, "ANDROID_HOME": str(self.sdk["root"])}

    def expected_metadata(self) -> dict[str, str]:
        manifest = self.manifest
        return {
            "com.azurekiln.qfli.toolchain.protocol": assets.PROTOCOL,
            "com.azurekiln.qfli.toolchain.language": self.capabilities["language"],
            "com.azurekiln.qfli.toolchain.version": manifest["toolchainVersion"],
            "com.azurekiln.qfli.toolchain.actions": assets.canonical_json_bytes(
                manifest["actions"]).decode("utf-8"),
            "com.azurekiln.qfli.toolchain.commands": assets.canonical_json_bytes(
                manifest["commands"]).decode("utf-8"),
            "com.azurekiln.qfli.toolchain.assetsVersion": manifest["assets"]["version"],
            "com.azurekiln.qfli.toolchain.manifest": "qfli-toolchain/manifest.json",
        }

    def manifest_xml(self, *, package: str = apk_inspector.EXPECTED_EXTENSION_ID,
                     version_name: str = assets.TOOLCHAIN_VERSION,
                     metadata: dict[str, str] | None = None,
                     root_attributes: dict[str, str] | None = None,
                     extra_root: list[ET.Element] | None = None,
                     app_attributes: dict[str, str] | None = None,
                     app_children: list[ET.Element] | None = None) -> str:
        ET.register_namespace("android", ANDROID)
        root_attrs = {
            "package": package,
            ANDROID_TAG + "versionCode": "1",
            ANDROID_TAG + "versionName": version_name,
        }
        if root_attributes:
            root_attrs.update(root_attributes)
        root = ET.Element("manifest", root_attrs)
        ET.SubElement(root, "uses-sdk", {
            ANDROID_TAG + "minSdkVersion": "29",
            ANDROID_TAG + "targetSdkVersion": "35",
        })
        application_attrs = {
            ANDROID_TAG + "hasCode": "false",
            ANDROID_TAG + "extractNativeLibs": "true",
        }
        if app_attributes:
            application_attrs.update(app_attributes)
        application = ET.SubElement(root, "application", application_attrs)
        for name, value in (self.expected_metadata() if metadata is None else metadata).items():
            ET.SubElement(application, "meta-data", {
                ANDROID_TAG + "name": name,
                ANDROID_TAG + "value": value,
            })
        for child in app_children or []:
            application.append(child)
        for child in extra_root or []:
            root.append(child)
        return ET.tostring(root, encoding="unicode")

    def _expected_apk_members(self) -> dict[str, bytes]:
        members = {}
        for abi, payloads in self.native_payloads.items():
            for filename, body in payloads.items():
                members[f"lib/{abi}/{filename}"] = body
        for relative, path in self.expected_assets.items():
            members[f"assets/{relative}"] = path.read_bytes()
        members["AndroidManifest.xml"] = b"synthetic compiled manifest"
        return members

    def write_apk(self, *, members: dict[str, bytes] | None = None,
                  path: Path | None = None, compress_native: bool = False) -> Path:
        destination = self.apk if path is None else path
        contents = self.apk_members if members is None else members
        _write_zip(destination, contents, stored={
            name for name in contents
            if name.startswith("lib/") and not compress_native
        })
        return destination

    def inspect(self, *, xml: str | None = None, runner=None, apk: Path | None = None):
        stdout = self.xml if xml is None else xml
        if runner is None:
            runner = mock.Mock(return_value=mock.Mock(
                returncode=0, stdout=stdout.encode("utf-8"),
            ))
        return apk_inspector.inspect_apk(
            apk or self.apk, self.prepared, capabilities_output=self.capabilities_output,
            capabilities_digest=self.capabilities_digest, environ=self.environment,
            runner=runner, sdk_tools=self.sdk,
        )


@unittest.skipUnless(sys.platform.startswith("linux"), "SDK process ownership uses hosted Linux")
class BoundedToolHostedTests(unittest.TestCase):
    def run_probe(self, source: str) -> None:
        # Both the probe and its outer caller have watchdogs. Root/descendant
        # alarms are fallback fences, not substitutes for elapsed assertions.
        prelude = f"""
import contextlib
import ctypes
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
sys.path.insert(0, {str(REPOSITORY / 'tools')!r})
import ci_java_toolchain_apk as inspector

def watchdog(_signum, _frame):
    raise TimeoutError("SDK fixture exceeded its probe watchdog")

signal.signal(signal.SIGALRM, watchdog)
signal.alarm(6)
# Adopt fixture orphans so even a setsid child remains ours to signal/reap.
libc = ctypes.CDLL(None, use_errno=True)
if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
    raise OSError(ctypes.get_errno(), "Could not own fixture descendants")
inspector.MAX_INSPECTION_TOOL_SECONDS = 0.5
inspector.INSPECTION_TOOL_CLEANUP_SECONDS = 0.5
case = unittest.TestCase()
real_popen, real_wait = subprocess.Popen, subprocess.Popen.wait
wait_flags = os.WEXITED | os.WNOHANG | os.WNOWAIT

def process_state(pid):
    try:
        return (Path("/proc") / str(pid) / "stat").read_bytes().rsplit(b")", 1)[1].split()[0]
    except FileNotFoundError:
        return None

@contextlib.contextmanager
def tool_descendant(script, *, escaped=False, close_child_pipes=False):
    roots = []
    with tempfile.TemporaryDirectory() as temporary:
        pid_file = Path(temporary) / "child.pid"
        ready = Path(temporary) / "ready"
        prefix = (
            "import os, signal, time; from pathlib import Path; signal.alarm(4)\\n"
            + "pid_file = Path(" + repr(str(pid_file)) + ")\\n"
            + "ready = Path(" + repr(str(ready)) + ")\\n"
            + "child = os.fork()\\n"
            + "if child == 0:\\n"
            + "    signal.alarm(4)\\n"
            # Record ownership before escaping the group, including failures.
            + "    pid_file.write_text(str(os.getpid()), encoding='ascii')\\n"
            + ("    os.setsid()\\n" if escaped else "")
            + ("    os.close(1); os.close(2)\\n" if close_child_pipes else "")
            + "    ready.touch()\\n"
            + "    time.sleep(30)\\n"
            + "    os._exit(0)\\n"
            + "while not ready.exists(): time.sleep(0.001)\\n"
        )
        command = [sys.executable, "-c", prefix + script]
        def spawn(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            roots.append(process)
            return process
        try:
            with mock.patch.object(inspector.subprocess, "Popen", side_effect=spawn):
                yield command, roots, pid_file
        finally:
            try:
                for process in roots:
                    if process.returncode is None:
                        os.waitid(os.P_PID, process.pid, wait_flags)
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        real_wait(process, timeout=1)
            finally:
                try:
                    if pid_file.exists():
                        pid = int(pid_file.read_text(encoding="ascii"))
                        # Root reaping transfers this child to our subreaper.
                        # ECHILD refuses a signal if ownership was ever lost.
                        status = os.waitid(os.P_PID, pid, wait_flags)
                        if status is None:
                            os.kill(pid, signal.SIGKILL)
                        deadline = time.monotonic() + 1
                        while os.waitpid(pid, os.WNOHANG)[0] == 0:
                            if time.monotonic() >= deadline:
                                raise TimeoutError("Could not reap owned fixture descendant")
                            time.sleep(0.005)
                finally:
                    for process in roots:
                        for stream in (process.stdout, process.stderr):
                            if stream is not None:
                                stream.close()
"""
        started = time.monotonic()
        completed = subprocess.run(
            [sys.executable, "-c", textwrap.dedent(prelude) + "\n" + textwrap.dedent(source)],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=8, check=False,
        )
        self.assertLess(time.monotonic() - started, 7, "SDK fixture exceeded its outer watchdog")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", errors="replace"))

    def test_exact_stdout_limit_and_truncated_stderr_remain_raw_bytes(self):
        self.run_probe("""
            limit = inspector.MAX_INSPECTION_TOOL_STDOUT_BYTES
            case.assertEqual(limit, 1024 * 1024)
            case.assertEqual(inspector.MAX_INSPECTION_TOOL_STDERR_BYTES, 2048)
            script = (
                "import os,signal; signal.alarm(4); "
                + "os.write(1, b'x' * " + str(limit - 4) + " + bytes((0,255,13,10))); "
                + "os.write(2, bytes((255,)) * 8192)"
            )
            started = time.monotonic()
            completed = inspector._run_bounded_tool([sys.executable, "-c", script], label="byte limits")
            case.assertLess(time.monotonic() - started, 2)
            case.assertEqual(completed.returncode, 0)
            case.assertIsInstance(completed.stdout, bytes)
            case.assertIsInstance(completed.stderr, bytes)
            case.assertEqual(completed.stdout, b'x' * (limit - 4) + bytes((0,255,13,10)))
            case.assertEqual(completed.stderr, bytes((255,)) * 2048)
        """)

    def test_overflow_closes_pipes_retained_by_a_live_escaped_descendant(self):
        self.run_probe("""
            script = "os.write(1, b'x' * " + str(inspector.MAX_INSPECTION_TOOL_STDOUT_BYTES + 1) + "); time.sleep(30)"
            with tool_descendant(script, escaped=True) as (command, roots, pid_file):
                started = time.monotonic()
                with case.assertRaisesRegex(inspector.ApkInspectionError, "output limit"):
                    inspector._run_bounded_tool(command, label="overflow")
                case.assertLess(time.monotonic() - started, 2)
                case.assertIsNotNone(roots[0].returncode, "overflow root was not reaped")
                pid = int(pid_file.read_text(encoding="ascii"))
                case.assertEqual(os.getpgid(pid), pid, "fixture child did not escape")
                case.assertNotIn(process_state(pid), (None, b"Z", b"X"))
            with case.assertRaises(ChildProcessError):
                os.waitid(os.P_PID, pid, wait_flags)
        """)

    def test_timeout_closes_pipes_retained_by_a_live_escaped_descendant(self):
        self.run_probe("""
            with tool_descendant("time.sleep(30)", escaped=True) as (command, roots, pid_file):
                started = time.monotonic()
                with case.assertRaisesRegex(inspector.ApkInspectionError, "timed out"):
                    inspector._run_bounded_tool(command, label="timeout")
                elapsed = time.monotonic() - started
                case.assertGreaterEqual(elapsed, inspector.MAX_INSPECTION_TOOL_SECONDS)
                case.assertLess(elapsed, 2)
                case.assertIsNotNone(roots[0].returncode, "timed-out root was not reaped")
                pid = int(pid_file.read_text(encoding="ascii"))
                case.assertEqual(os.getpgid(pid), pid, "fixture child did not escape")
                case.assertNotIn(process_state(pid), (None, b"Z", b"X"))
            with case.assertRaises(ChildProcessError):
                os.waitid(os.P_PID, pid, wait_flags)
        """)

    def test_normal_exit_with_escaped_pipe_writer_fails_at_the_drain_deadline(self):
        self.run_probe("""
            with tool_descendant("pass", escaped=True) as (command, roots, pid_file):
                started = time.monotonic()
                with case.assertRaisesRegex(inspector.ApkInspectionError, "cleanup timed out"):
                    inspector._run_bounded_tool(command, label="retained pipes")
                elapsed = time.monotonic() - started
                case.assertGreaterEqual(elapsed, inspector.INSPECTION_TOOL_CLEANUP_SECONDS)
                case.assertLess(elapsed, 2)
                case.assertEqual(roots[0].returncode, 0, "normal root was not reaped")
                pid = int(pid_file.read_text(encoding="ascii"))
                case.assertEqual(os.getpgid(pid), pid, "fixture child did not escape")
                case.assertNotIn(process_state(pid), (None, b"Z", b"X"))
            with case.assertRaises(ChildProcessError):
                os.waitid(os.P_PID, pid, wait_flags)
        """)

    def test_normal_exit_kills_owned_descendants_with_inherited_or_closed_pipes(self):
        self.run_probe("""
            for closed in (False, True):
                with tool_descendant("print('root complete', flush=True)", close_child_pipes=closed) as (command, roots, pid_file):
                    started = time.monotonic()
                    completed = inspector._run_bounded_tool(command, label="owned descendant")
                    case.assertLess(time.monotonic() - started, 2)
                    case.assertEqual(completed.returncode, 0)
                    case.assertEqual(completed.stdout, b"root complete\\n")
                    case.assertEqual(completed.stderr, b"")
                    pid = int(pid_file.read_text(encoding="ascii"))
                    case.assertEqual(os.getpgid(pid), roots[0].pid, "fixture child left the owned group")
                    case.assertIn(process_state(pid), (b"Z", b"X"), "owned descendant survived success")
                with case.assertRaises(ChildProcessError):
                    os.waitid(os.P_PID, pid, wait_flags)
        """)

    def test_escaped_child_cleanup_runs_when_fixture_body_raises(self):
        self.run_probe("""
            with case.assertRaisesRegex(RuntimeError, "fixture body"):
                with tool_descendant("pass", escaped=True) as (command, roots, pid_file):
                    with case.assertRaisesRegex(inspector.ApkInspectionError, "cleanup timed out"):
                        inspector._run_bounded_tool(command, label="fixture cleanup")
                    pid = int(pid_file.read_text(encoding="ascii"))
                    case.assertNotIn(process_state(pid), (None, b"Z", b"X"))
                    raise RuntimeError("fixture body")
            with case.assertRaises(ChildProcessError):
                os.waitid(os.P_PID, pid, wait_flags)
        """)

    def test_continuous_stderr_is_discarded_after_cap_until_finite_timeout(self):
        self.run_probe("""
            script = "import os,signal; signal.alarm(4)\\nwhile True: os.write(2, b'e' * 65536)"
            started = time.monotonic()
            with case.assertRaisesRegex(inspector.ApkInspectionError, "timed out"):
                inspector._run_bounded_tool([sys.executable, "-c", script], label="stderr flood")
            elapsed = time.monotonic() - started
            case.assertGreaterEqual(elapsed, inspector.MAX_INSPECTION_TOOL_SECONDS)
            case.assertLess(elapsed, 2)
        """)

    def test_capture_error_still_closes_pipes_and_reaps_the_root(self):
        self.run_probe("""
            selector = inspector.selectors.DefaultSelector()
            with tool_descendant("time.sleep(30)") as (command, roots, pid_file):
                started = time.monotonic()
                with mock.patch.object(inspector.selectors, "DefaultSelector", return_value=selector), \\
                        mock.patch.object(selector, "select", side_effect=OSError("fixture capture")), \\
                        case.assertRaisesRegex(inspector.ApkInspectionError, "Could not capture"):
                    inspector._run_bounded_tool(command, label="capture error")
                case.assertLess(time.monotonic() - started, 2)
                case.assertIsNotNone(roots[0].returncode, "capture-error root was not reaped")
                case.assertTrue(roots[0].stdout.closed)
                case.assertTrue(roots[0].stderr.closed)
        """)

    def test_pipe_close_errors_still_attempt_both_closes_reap_and_selector_close(self):
        self.run_probe("""
            selector = inspector.selectors.DefaultSelector()
            closes, waits = [], []
            class FailingClose:
                def __init__(self, stream, name):
                    self.stream, self.name = stream, name
                @property
                def closed(self):
                    return self.stream.closed
                def fileno(self):
                    return self.stream.fileno()
                def close(self):
                    if not self.stream.closed:
                        self.stream.close()
                        closes.append(self.name)
                        raise OSError("fixture raw close")
            with tool_descendant("time.sleep(30)") as (command, roots, pid_file):
                tracked_popen = inspector.subprocess.Popen
                def spawn(*args, **kwargs):
                    process = tracked_popen(*args, **kwargs)
                    process.stdout = FailingClose(process.stdout, "stdout")
                    process.stderr = FailingClose(process.stderr, "stderr")
                    def wait(timeout=None):
                        case.assertIsNotNone(timeout, "close error bypassed bounded reaping")
                        waits.append(timeout)
                        return real_wait(process, timeout=timeout)
                    process.wait = wait
                    return process
                started = time.monotonic()
                with mock.patch.object(inspector.subprocess, "Popen", side_effect=spawn), \\
                        mock.patch.object(inspector.selectors, "DefaultSelector", return_value=selector), \\
                        mock.patch.object(selector, "select", side_effect=OSError("fixture capture")), \\
                        mock.patch.object(selector, "close", wraps=selector.close) as close_selector, \\
                        case.assertRaises(inspector.ApkInspectionError) as failure:
                    inspector._run_bounded_tool(command, label="close failure")
                case.assertLess(time.monotonic() - started, 2)
                case.assertIsInstance(failure.exception.__cause__, OSError)
                case.assertCountEqual(closes, ("stdout", "stderr"))
                case.assertEqual(len(waits), 1)
                case.assertGreaterEqual(waits[0], 0)
                case.assertLessEqual(waits[0], inspector.INSPECTION_TOOL_CLEANUP_SECONDS)
                close_selector.assert_called_once_with()
                case.assertIsNotNone(roots[0].returncode, "close-error root was not reaped")
        """)

    def test_group_is_signalled_once_while_exited_leader_is_still_waitable(self):
        self.run_probe("""
            real_killpg = os.killpg
            roots, calls = [], []
            def spawn(*args, **kwargs):
                process = real_popen(*args, **kwargs)
                roots.append(process)
                return process
            def kill_group(pgid, sig):
                case.assertEqual(pgid, roots[0].pid)
                case.assertEqual(sig, signal.SIGKILL)
                case.assertIsNone(roots[0].returncode, "leader was reaped before group cleanup")
                status = os.waitid(os.P_PID, pgid, wait_flags)
                case.assertIsNotNone(status, "normal-exit leader must remain waitable")
                calls.append(pgid)
                real_killpg(pgid, sig)
            with mock.patch.object(inspector.subprocess, "Popen", side_effect=spawn), \\
                    mock.patch.object(inspector.os, "killpg", side_effect=kill_group):
                completed = inspector._run_bounded_tool([sys.executable, "-c", "pass"], label="identity pin")
            case.assertEqual(completed.returncode, 0)
            case.assertEqual(calls, [roots[0].pid])
            case.assertEqual(roots[0].returncode, 0)
        """)

    def test_unconfirmed_owned_group_cannot_report_success(self):
        self.run_probe("""
            started = time.monotonic()
            with mock.patch.object(inspector, "_tool_group_is_quiet", return_value=False), \\
                    case.assertRaisesRegex(inspector.ApkInspectionError, "cleanup timed out"):
                inspector._run_bounded_tool([sys.executable, "-c", "pass"], label="unconfirmed group")
            case.assertLess(time.monotonic() - started, 2)
        """)

    def test_reap_timeout_has_one_finite_wait_and_controlled_error(self):
        self.run_probe("""
            roots, waits = [], []
            def spawn(*args, **kwargs):
                process = real_popen(*args, **kwargs)
                roots.append(process)
                def delayed_wait(timeout=None):
                    case.assertIsNotNone(timeout, "cleanup wait must have a deadline")
                    waits.append(timeout)
                    time.sleep(timeout)
                    raise subprocess.TimeoutExpired(process.args, timeout)
                process.wait = delayed_wait
                return process
            started = time.monotonic()
            try:
                with mock.patch.object(inspector.subprocess, "Popen", side_effect=spawn), \\
                        case.assertRaisesRegex(inspector.ApkInspectionError, "cleanup timed out"):
                    inspector._run_bounded_tool([sys.executable, "-c", "pass"], label="reap deadline")
                case.assertEqual(len(waits), 1)
                case.assertGreaterEqual(waits[0], 0)
                case.assertLessEqual(waits[0], inspector.INSPECTION_TOOL_CLEANUP_SECONDS)
                case.assertLess(time.monotonic() - started, 2)
            finally:
                for process in roots:
                    real_wait(process, timeout=1)
        """)


class ApkInspectionHostedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core_temporary = tempfile.TemporaryDirectory(prefix="java-apk-core-producer-")
        cls.addClassCleanup(cls.core_temporary.cleanup)
        pair_dir = Path(cls.core_temporary.name)
        output = pair_dir / "capabilities.json"
        digest = pair_dir / "capabilities.sha256"
        # No Python JSON read or normalization of the source before Core.
        source = REPOSITORY / "toolchain/capabilities.json"
        run_core_producer(source, output, digest).check_returncode()
        run_core_producer(source, output, digest, check=True).check_returncode()
        cls.capability_pair = (output.read_bytes(), digest.read_bytes())

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="java-toolchain-apk-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.package = SyntheticPackage(self.root, self.capability_pair)

    def test_valid_dual_abi_package_has_canonical_manifest_and_exact_staged_inventory(self):
        report = self.package.inspect()

        self.assertEqual(report["verification"], "extension_apk_matches_generated_stage")
        self.assertEqual(report["expectedExtensionId"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(report["identity"]["packageName"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(report["abis"], ["arm64-v8a", "x86_64"])
        self.assertEqual(report["candidateState"], "development_candidate_pending_core_uid_receipt")
        self.assertEqual(report["authority"], {
            "nextRevision": 1, "amendment": 5,
            "commit": "67b384e0be946af43796852ceb920f15ee0b5c42",
        })
        self.assertNotIn("payloadSha256", report)
        self.assertEqual(report["manifest"]["toolchainManifestSha256"],
                         hashlib.sha256(self.package.manifest_bytes).hexdigest())
        self.assertEqual(report["manifest"]["capabilitiesSha256"],
                         hashlib.sha256(self.package.capability_bytes).hexdigest())
        self.assertEqual(report["identity"]["metadata"], self.package.metadata)
        self.assertEqual(report["apkInventory"]["expectedMemberCount"],
                         len(self.package.apk_members) - 1)
        self.assertEqual(
            {item["path"] for item in report["apkInventory"]["members"]},
            set(self.package.apk_members) - {"AndroidManifest.xml"},
        )
        self.assertEqual({row["abi"] for row in report["nativeFiles"]},
                         {"arm64-v8a", "x86_64"})
        self.assertEqual(len(report["nativeFiles"]), 12)
        self.assertEqual(report["sdk"]["zipalign"]["arguments"], ["-c", "-P", "16", "4"])
        self.assertEqual(report["manifest"]["member"], "AndroidManifest.xml")

    def test_noncanonical_raw_input_is_staged_as_exact_actual_core_output(self):
        source = self.root / "noncanonical-capabilities.json"
        original = (REPOSITORY / "toolchain/capabilities.json").read_bytes()
        self.assertIn(b'"language":', original)
        raw = b" \r\n" + original.replace(b'"language":', br'"\u006canguage" : ', 1) + b"\t"
        source.write_bytes(raw)
        output = self.root / "noncanonical-core.json"
        digest = self.root / "noncanonical-core.sha256"
        run_core_producer(source, output, digest).check_returncode()
        run_core_producer(source, output, digest, check=True).check_returncode()
        pair = (output.read_bytes(), digest.read_bytes())
        self.assertNotEqual(pair[0], raw)
        self.assertEqual(source.read_bytes(), raw, "Core must not rewrite the raw input")
        self.assertEqual(pair, self.capability_pair)
        self.assertFalse(pair[0].endswith(b"\n"))
        self.assertRegex(pair[1], rb"\A[0-9a-f]{64}\Z")
        self.assertEqual(pair[1], hashlib.sha256(pair[0]).hexdigest().encode("ascii"))
        package = SyntheticPackage(self.root / "noncanonical-package", pair)
        report = package.inspect()
        self.assertEqual((package.asset_dir / "capabilities.json").read_bytes(), pair[0])
        with zipfile.ZipFile(package.apk) as archive:
            self.assertEqual(archive.read("assets/qfli-toolchain/capabilities.json"), pair[0])
        self.assertEqual(report["manifest"]["capabilitiesSha256"], pair[1].decode("ascii"))

    def test_actual_core_rejects_raw_duplicates_and_number_lexemes_before_projection(self):
        original = (REPOSITORY / "toolchain/capabilities.json").read_bytes()
        cases = (
            ("duplicate", b'"schema":1', br'"schema":1,"\u0073chema":1'),
            ("fraction", b'"revision":1', b'"revision":1.0'),
            ("exponent", b'"revision":1', b'"revision":1e0'),
        )
        for name, token, replacement in cases:
            with self.subTest(name=name):
                self.assertEqual(original.count(token), 1)
                source = self.root / f"raw-{name}.json"
                output = self.root / f"rejected-{name}.json"
                digest = self.root / f"rejected-{name}.sha256"
                raw = original.replace(token, replacement, 1)
                source.write_bytes(raw)
                for check in (False, True):
                    completed = run_core_producer(source, output, digest, check=check)
                    self.assertNotEqual(completed.returncode, 0, "Actual Core admitted invalid raw input")
                    with self.assertRaises(subprocess.CalledProcessError):
                        completed.check_returncode()
                    self.assertFalse(output.exists())
                    self.assertFalse(digest.exists())
                self.assertEqual(source.read_bytes(), raw)

    def test_missing_core_pair_fails_without_using_sdk_commands_or_staged_fallback(self):
        for missing in ("output", "digest"):
            with self.subTest(missing=missing):
                runner = mock.Mock()
                output = self.package.capabilities_output
                digest = self.package.capabilities_digest
                with self.assertRaises((apk_inspector.ApkInspectionError, OSError)):
                    apk_inspector.inspect_apk(
                        self.package.apk, self.package.prepared,
                        capabilities_output=self.root / "absent.json" if missing == "output" else output,
                        capabilities_digest=self.root / "absent.sha256" if missing == "digest" else digest,
                        environ=self.package.environment, sdk_tools=self.package.sdk, runner=runner,
                    )
                runner.assert_not_called()

    def test_core_pair_byte_drift_is_rejected_without_repair(self):
        canonical, digest = self.capability_pair
        cases = (
            (canonical + b"\n", digest),
            (canonical + b"\n", hashlib.sha256(canonical + b"\n").hexdigest().encode("ascii")),
            (canonical, digest + b"\n"),
            (canonical, b"A" * 64),
            (canonical, b"g" * 64),
            (canonical, b"0" * 64),
            (canonical, digest[:-1]),
            (canonical, b" " + digest),
        )
        for index, (changed, changed_digest) in enumerate(cases):
            with self.subTest(case=index):
                self.package.capabilities_output.write_bytes(changed)
                self.package.capabilities_digest.write_bytes(changed_digest)
                runner = mock.Mock()
                with self.assertRaises(apk_inspector.ApkInspectionError):
                    self.package.inspect(runner=runner)
                runner.assert_not_called()
                self.assertEqual(self.package.capabilities_output.read_bytes(), changed)
                self.assertEqual(self.package.capabilities_digest.read_bytes(), changed_digest)
                self.assertEqual((self.package.asset_dir / "capabilities.json").read_bytes(), canonical)

    def test_other_valid_core_pair_cannot_match_stale_prepared_capabilities(self):
        original = (REPOSITORY / "toolchain/capabilities.json").read_bytes()
        self.assertEqual(original.count(b'"revision":1'), 1)
        source = self.root / "different-valid-source.json"
        source.write_bytes(original.replace(b'"revision":1', b'"revision":2', 1))
        run_core_producer(
            source, self.package.capabilities_output, self.package.capabilities_digest,
        ).check_returncode()
        run_core_producer(
            source, self.package.capabilities_output, self.package.capabilities_digest, check=True,
        ).check_returncode()
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "capability bytes differ"):
            self.package.inspect()

    def test_semantically_equal_staged_capability_bytes_must_match_core_exactly(self):
        path = self.package.asset_dir / "capabilities.json"
        canonical = self.package.capability_bytes
        for changed in (canonical + b"\n", b" " + canonical,
                        canonical.replace(b'"java"', br'"\u006aava"', 1)):
            with self.subTest(changed=changed[:30]):
                self.assertNotEqual(changed, canonical)
                path.write_bytes(changed)
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "capability bytes differ"):
                    self.package.inspect()

    def test_apk_capability_bytes_must_equal_core_and_prepared_bytes(self):
        member = "assets/qfli-toolchain/capabilities.json"
        canonical = self.package.capability_bytes
        members = dict(self.package.apk_members)
        members[member] = canonical.replace(b'"java"', b'"lava"', 1)
        self.assertNotEqual(members[member], canonical)
        self.assertEqual(len(members[member]), len(canonical))
        changed = self.package.write_apk(members=members, path=self.root / "capability-drift.apk")
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "APK bytes differ"):
            self.package.inspect(apk=changed)

    def test_core_pair_sidecars_are_not_packaged_assets(self):
        (self.package.asset_dir / "capabilities.sha256").write_bytes(self.capability_pair[1])
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "frozen Java asset layout"):
            self.package.inspect()

    def test_embedded_capability_projection_keeps_recursive_json_types(self):
        for field in ("schema", "revision", "nestedPath", "languages", "actions"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.package.manifest)
                projected = document["capabilities"]
                if field in ("schema", "revision"):
                    projected[field] = True
                elif field == "nestedPath":
                    projected["platforms"]["android"][field] = 0
                elif field == "languages":
                    projected[field] = "java"
                else:
                    projected["platforms"]["android"][field] = {}
                (self.package.asset_dir / "manifest.json").write_bytes(
                    assets.canonical_json_bytes(document),
                )
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "identity disagrees"):
                    self.package.inspect()

    def test_inspection_requires_github_actions(self):
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "GitHub Actions"):
            apk_inspector.inspect_apk(
                self.package.apk, self.package.prepared,
                capabilities_output=self.package.capabilities_output,
                capabilities_digest=self.package.capabilities_digest,
                environ={**self.package.environment, "GITHUB_ACTIONS": "false"},
                sdk_tools=self.package.sdk,
            )

    def test_manifest_decoder_rejects_invalid_utf8_bytes(self):
        runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout=b"\xff"))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "not valid UTF-8"):
            apk_inspector.decode_manifest(
                self.package.apk, tools=self.package.sdk, runner=runner,
            )

    def test_manifest_decoder_rejects_nonbytes_without_falsy_coercion(self):
        for body in (self.package.xml, "", None, 0, bytearray()):
            with self.subTest(body=body):
                runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout=body))
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "not raw UTF-8 bytes"):
                    apk_inspector.decode_manifest(
                        self.package.apk, tools=self.package.sdk, runner=runner,
                    )

    def test_manifest_decoder_rejects_empty_and_oversized_raw_bytes(self):
        for body in (b"", b"x" * (apk_inspector.MAX_MANIFEST_XML_BYTES + 1)):
            with self.subTest(size=len(body)):
                runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout=body))
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "byte limit"):
                    apk_inspector.decode_manifest(
                        self.package.apk, tools=self.package.sdk, runner=runner,
                    )

    def test_manifest_decoder_keeps_raw_runner_contract_and_capped_failure_diagnostic(self):
        runner = mock.Mock(return_value=subprocess.CompletedProcess(
            [], 9, stdout=b"", stderr=b"e" * 2048 + b"omitted diagnostic",
        ))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "exit code 9") as failure:
            apk_inspector.decode_manifest(self.package.apk, tools=self.package.sdk, runner=runner)
        self.assertTrue(str(failure.exception).endswith(b"e".decode("ascii") * 2048))
        self.assertNotIn("omitted diagnostic", str(failure.exception))
        self.assertEqual(runner.call_args.kwargs, {
            "capture_output": True, "text": False, "check": False,
            "timeout": apk_inspector.MAX_INSPECTION_TOOL_SECONDS,
        })

    def test_manifest_decoder_rejects_runner_timeout(self):
        runner = mock.Mock(side_effect=subprocess.TimeoutExpired(["java"], 1))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "timed out"):
            apk_inspector.decode_manifest(self.package.apk, tools=self.package.sdk, runner=runner)

    def test_accepts_unnamespaced_compiler_manifest_attributes(self):
        xml = self.package.manifest_xml(root_attributes={
            "platformBuildVersionCode": "36",
            "platformBuildVersionName": "VanillaIceCream",
        })
        report = self.package.inspect(xml=xml)
        self.assertEqual(report["identity"]["packageName"], "com.azurekiln.qfli.java.toolchain")

    def test_rejects_apk_byte_mutation_against_staged_sha256(self):
        members = dict(self.package.apk_members)
        path = "lib/x86_64/libqfli_java.so"
        members[path] = members[path][:-1] + bytes((members[path][-1] ^ 1,))
        changed = self.root / "changed.apk"
        self.package.write_apk(members=members, path=changed)
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "bytes differ"):
            self.package.inspect(apk=changed)

    def test_accepts_compressed_native_members_with_exact_decoded_hashes(self):
        compressed = self.root / "compressed.apk"
        self.package.write_apk(path=compressed, compress_native=True)
        report = self.package.inspect(apk=compressed)
        self.assertEqual(report["verification"], "extension_apk_matches_generated_stage")
        with zipfile.ZipFile(compressed) as archive:
            native = [info for info in archive.infolist() if info.filename.startswith("lib/")]
        self.assertTrue(native)
        self.assertTrue(all(info.compress_type == zipfile.ZIP_DEFLATED for info in native))

    def test_rejects_corrupted_compressed_native_member_by_decoded_hash(self):
        compressed = self.root / "corrupt-compressed.apk"
        self.package.write_apk(path=compressed, compress_native=True)
        with zipfile.ZipFile(compressed) as archive:
            info = archive.getinfo("lib/x86_64/libqfli_java.so")
            self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
        members = dict(self.package.apk_members)
        member = "lib/x86_64/libqfli_java.so"
        members[member] = members[member][:-1] + bytes((members[member][-1] ^ 1,))
        self.package.write_apk(members=members, path=compressed, compress_native=True)
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "bytes differ"):
            self.package.inspect(apk=compressed)

    def test_rejects_extra_abi_and_extra_native_members(self):
        for member in (
            "lib/armeabi-v7a/libforeign.so",
            "lib/x86_64/libforeign.so",
        ):
            with self.subTest(member=member):
                members = dict(self.package.apk_members)
                members[member] = b"foreign native member"
                changed = self.root / (member.replace("/", "-") + ".apk")
                self.package.write_apk(members=members, path=changed)
                with self.assertRaises(apk_inspector.ApkInspectionError):
                    self.package.inspect(apk=changed)

    def test_rejects_dex_payload(self):
        members = dict(self.package.apk_members)
        members["classes.dex"] = b"dex\n035\x00synthetic"
        changed = self.root / "dex.apk"
        self.package.write_apk(members=members, path=changed)
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "dex bytecode"):
            self.package.inspect(apk=changed)

    def test_rejects_extra_native_stage_file_even_when_not_in_manifest(self):
        path = self.package.jni_dir / "arm64-v8a/libextra.so"
        path.write_bytes(_elf_shared("arm64-v8a"))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "differ from the generated inventory"):
            self.package.inspect()

    def test_rejects_native_stage_hash_mutation(self):
        path = self.package.jni_dir / "x86_64/libqfli_toolchain.so"
        path.write_bytes(path.read_bytes() + b"changed")
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "differ from manifest inventory"):
            self.package.inspect()

    def test_rejects_noncanonical_generated_manifest(self):
        path = self.package.asset_dir / "manifest.json"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "canonical UTF-8 JSON"):
            self.package.inspect()

    def test_rejects_invalid_manifest_projection(self):
        document = dict(self.package.manifest)
        document["actions"] = ["compile", "analyze"]
        (self.package.asset_dir / "manifest.json").write_bytes(assets.canonical_json_bytes(document))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "projection|inconsistent"):
            self.package.inspect()

    def test_rejects_wrong_package_identity_and_version(self):
        for xml in (
            self.package.manifest_xml(package="com.azurekiln.qfli.jvmx"),
            self.package.manifest_xml(version_name="17.0.19"),
        ):
            with self.subTest(xml=xml[:100]), self.assertRaises(apk_inspector.ApkInspectionError):
                self.package.inspect(xml=xml)

    def test_rejects_every_android_component_by_explicit_name(self):
        for name in apk_inspector.FORBIDDEN_COMPONENTS:
            with self.subTest(placement="application", component=name):
                component = ET.Element(
                    name, {ANDROID_TAG + "name": f"example.{name.replace('-', '')}"})
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "component"):
                    self.package.inspect(xml=self.package.manifest_xml(app_children=[component]))
            with self.subTest(placement="root", component=name):
                component = ET.Element(
                    name, {ANDROID_TAG + "name": f"example.{name.replace('-', '')}"})
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "component"):
                    self.package.inspect(xml=self.package.manifest_xml(extra_root=[component]))

    def test_rejects_every_android_permission_element_by_explicit_name(self):
        for name in apk_inspector.FORBIDDEN_PERMISSION_ELEMENTS:
            with self.subTest(placement="root", element=name):
                element = ET.Element(name, {ANDROID_TAG + "name": "android.permission.INTERNET"})
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "permission"):
                    self.package.inspect(xml=self.package.manifest_xml(extra_root=[element]))
            with self.subTest(placement="application", element=name):
                element = ET.Element(name, {ANDROID_TAG + "name": "android.permission.INTERNET"})
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "permission"):
                    self.package.inspect(xml=self.package.manifest_xml(app_children=[element]))

    def test_component_and_permission_checks_accept_no_declaration(self):
        report = self.package.inspect()
        self.assertEqual(report["identity"]["metadata"], self.package.metadata)
        self.assertFalse(set(apk_inspector.FORBIDDEN_COMPONENTS)
                         & set(apk_inspector.FORBIDDEN_PERMISSION_ELEMENTS))

    def test_checked_in_extension_manifest_declares_no_component_or_permission(self):
        source = REPOSITORY / "android/toolchain/src/main/AndroidManifest.xml"
        self.assertTrue(source.is_file(), "Extension manifest source is missing")
        root = ET.parse(source).getroot()
        self.assertEqual(root.tag, "manifest")
        # Gradle injects `package` and `uses-sdk` from build.gradle.kts, so the
        # checked-in source carries neither. Its identity comes from there.
        self.assertIsNone(root.get("package"))
        self.assertEqual(root.findall("uses-sdk"), [])
        for element in root.iter():
            local = element.tag.rsplit("}", 1)[-1]
            self.assertNotIn(local.lower(), apk_inspector.FORBIDDEN_COMPONENTS, local)
            self.assertNotIn(local.lower(), apk_inspector.FORBIDDEN_PERMISSION_ELEMENTS, local)
        applications = root.findall("application")
        self.assertEqual(len(applications), 1)
        self.assertIsNone(applications[0].get(ANDROID_TAG + "permission"))
        self.assertIsNone(applications[0].get(ANDROID_TAG + "name"))
        self.assertEqual(applications[0].get(ANDROID_TAG + "hasCode"), "false")
        self.assertEqual(applications[0].get(ANDROID_TAG + "extractNativeLibs"), "true")
        children = [child.tag for child in applications[0]]
        self.assertTrue(children)
        self.assertEqual(set(children), {"meta-data"})
        # The injected identity the source relies on is still declared once.
        gradle = (REPOSITORY / "android/toolchain/build.gradle.kts").read_text(encoding="utf-8")
        self.assertEqual(gradle.count(
            f'applicationId = "{apk_inspector.EXPECTED_EXTENSION_ID}"'), 1)
        self.assertEqual(gradle.count("minSdk = 29"), 1)

    def test_checked_in_manifest_shape_is_accepted_by_the_production_validator(self):
        # `_validate_manifest` runs on the decoded APK, where Gradle has already
        # injected `package` and `uses-sdk`. Apply the same two injections to the
        # checked-in source and prove the resulting document is admitted with
        # its own metadata, so the source and the production validator agree.
        source = REPOSITORY / "android/toolchain/src/main/AndroidManifest.xml"
        ET.register_namespace("android", ANDROID)
        root = ET.parse(source).getroot()
        root.set("package", apk_inspector.EXPECTED_EXTENSION_ID)
        root.set(ANDROID_TAG + "versionCode", "1")
        root.set(ANDROID_TAG + "versionName", assets.TOOLCHAIN_VERSION)
        root.insert(0, ET.Element("uses-sdk", {
            ANDROID_TAG + "minSdkVersion": "29",
            ANDROID_TAG + "targetSdkVersion": "36",
        }))
        checked = apk_inspector._validate_manifest(root)
        self.assertEqual(checked["packageName"], apk_inspector.EXPECTED_EXTENSION_ID)
        self.assertEqual(checked["minSdkVersion"], 29)
        self.assertNotIn("debuggable", checked["metadata"])
        self.assertEqual(sorted(checked["metadata"]),
                         sorted(self.package.expected_metadata()))
        self.assertEqual(checked["metadata"]["com.azurekiln.qfli.toolchain.language"],
                         "java")
        # Every value the checked-in source hardcodes must agree with the
        # projection the real package is verified against.
        generated = self.package.expected_metadata()
        for name in ("com.azurekiln.qfli.toolchain.protocol",
                     "com.azurekiln.qfli.toolchain.language",
                     "com.azurekiln.qfli.toolchain.manifest"):
            with self.subTest(metadata=name):
                self.assertEqual(checked["metadata"][name], generated[name])

    def test_rejects_android_permission_declaration(self):
        permission = ET.Element("uses-permission", {ANDROID_TAG + "name": "android.permission.INTERNET"})
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "permission"):
            self.package.inspect(xml=self.package.manifest_xml(extra_root=[permission]))

    def test_rejects_application_component(self):
        activity = ET.Element("activity", {ANDROID_TAG + "name": "example.MainActivity"})
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "component"):
            self.package.inspect(xml=self.package.manifest_xml(app_children=[activity]))

    def test_each_forbidden_application_component_is_rejected_by_name(self):
        # Every component kind is rejected inside <application>. Each fixture
        # adds exactly one element, and the anchored pattern proves the failure
        # names that element rather than an earlier generic check.
        for element in ("activity", "activity-alias", "service", "provider", "receiver"):
            child = ET.Element(element, {ANDROID_TAG + "name": "example.Component"})
            with self.subTest(element=element):
                with self.assertRaisesRegex(
                        apk_inspector.ApkInspectionError,
                        "unexpected component: %s\\Z" % re.escape(element)):
                    self.package.inspect(xml=self.package.manifest_xml(app_children=[child]))

    def test_each_forbidden_manifest_component_is_rejected_by_name(self):
        # A component declared at manifest level is rejected as an unexpected
        # element, not silently ignored by the package or API-floor checks.
        for element in ("activity", "activity-alias", "service", "provider", "receiver"):
            child = ET.Element(element, {ANDROID_TAG + "name": "example.Component"})
            with self.subTest(element=element):
                with self.assertRaisesRegex(
                        apk_inspector.ApkInspectionError,
                        "unexpected component or element: %s\\Z" % re.escape(element)):
                    self.package.inspect(xml=self.package.manifest_xml(extra_root=[child]))

    def test_permission_element_kinds_are_rejected_at_both_scopes(self):
        # permission, uses-permission and permission-tree all reach the
        # permission branch, at manifest level and inside <application>.
        for element in ("permission", "uses-permission", "permission-tree"):
            child = ET.Element(element, {ANDROID_TAG + "name": "com.azurekiln.qfli.toolchain.P"})
            with self.subTest(element=element, scope="manifest"):
                with self.assertRaisesRegex(
                        apk_inspector.ApkInspectionError, "^Extension manifest declares"):
                    self.package.inspect(xml=self.package.manifest_xml(extra_root=[child]))
            with self.subTest(element=element, scope="application"):
                with self.assertRaisesRegex(
                        apk_inspector.ApkInspectionError, "^Extension application declares"):
                    self.package.inspect(xml=self.package.manifest_xml(app_children=[child]))

    def test_actual_committed_manifest_declares_no_component_or_permission(self):
        # The committed manifest is the Gradle input. It is parsed as data
        # here; no Gradle build, AAPT invocation or SDK tool runs.
        source = (Path(apk_inspector.__file__).resolve().parent.parent
                  / "android/toolchain/src/main/AndroidManifest.xml")
        root = ET.parse(source).getroot()
        self.assertEqual(root.tag, "manifest")
        self.assertEqual(list(root.attrib), [])
        self.assertEqual([child.tag for child in root], ["application"])
        application = root[0]
        self.assertEqual(set(application.attrib),
                         {ANDROID_TAG + "hasCode", ANDROID_TAG + "extractNativeLibs"})
        self.assertEqual(application.attrib[ANDROID_TAG + "hasCode"], "false")
        for child in application:
            self.assertEqual(child.tag, "meta-data")
            self.assertEqual(set(child.attrib),
                             {ANDROID_TAG + "name", ANDROID_TAG + "value"})
            self.assertTrue(child.attrib[ANDROID_TAG + "name"]
                            .startswith("com.azurekiln.qfli.toolchain."))

    def test_rejects_application_permission_and_unexpected_attributes(self):
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "permission"):
            self.package.inspect(xml=self.package.manifest_xml(
                app_attributes={ANDROID_TAG + "permission": "android.permission.INTERNET"}))
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "unexpected attribute"):
            self.package.inspect(xml=self.package.manifest_xml(
                app_attributes={ANDROID_TAG + "allowBackup": "true"}))

    def test_rejects_unexpected_or_mutated_metadata(self):
        values = dict(self.package.metadata)
        values["com.azurekiln.qfli.toolchain.version"] = "17.0.19"
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "metadata"):
            self.package.inspect(xml=self.package.manifest_xml(metadata=values))
        values = dict(self.package.metadata)
        values["com.foreign.extension.payload"] = "extra"
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "metadata"):
            self.package.inspect(xml=self.package.manifest_xml(metadata=values))

    def test_sdk_decoder_and_zipalign_are_resolved_only_inside_selected_sdk(self):
        sdk = self.root / "android-sdk"
        analyzer = sdk / "cmdline-tools/latest/bin/apkanalyzer"
        zipalign = sdk / "build-tools/36.0.0/zipalign"
        analyzer.parent.mkdir(parents=True)
        zipalign.parent.mkdir(parents=True)
        for executable in (analyzer, zipalign):
            executable.write_text("synthetic SDK tool\n", encoding="utf-8")
            executable.chmod(0o755)
        classpath = analyzer.parent.parent / "lib/apkanalyzer-classpath.jar"
        classpath.parent.mkdir()
        classpath.write_bytes(b"synthetic SDK parser classpath")
        environment = {"GITHUB_ACTIONS": "true", "ANDROID_HOME": str(sdk),
                      "ANDROID_SDK_ROOT": str(sdk)}
        selected = apk_inspector.resolve_sdk_tools(environment)
        self.assertEqual(selected["root"], sdk.resolve())
        self.assertEqual(selected["source"], "ANDROID_HOME+ANDROID_SDK_ROOT")
        self.assertEqual(selected["apkanalyzer"], analyzer.resolve())
        self.assertEqual(selected["zipalign"], zipalign.resolve())
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            output = self.package.xml if command[0] == "java" else ""
            return mock.Mock(returncode=0, stdout=output.encode("utf-8"))

        report = apk_inspector.inspect_apk(
            self.package.apk, self.package.prepared,
            capabilities_output=self.package.capabilities_output,
            capabilities_digest=self.package.capabilities_digest,
            environ=environment, sdk_tools=selected, runner=runner,
        )
        self.assertEqual(report["sdk"]["manifestTool"]["classpath"], str(classpath.resolve()))
        self.assertEqual(report["sdk"]["manifestTool"]["classpathSha256"],
                         hashlib.sha256(classpath.read_bytes()).hexdigest())
        self.assertEqual(report["sdk"]["manifestTool"]["sourceSha256"],
                         hashlib.sha256(apk_inspector.MANIFEST_DECODER_SOURCE.read_bytes()).hexdigest())
        self.assertEqual(report["sdk"]["zipalign"]["path"], str(zipalign.resolve()))
        self.assertEqual(calls[0], ["java", "-cp", str(classpath.resolve()),
                                  str(apk_inspector.MANIFEST_DECODER_SOURCE),
                                  str(self.package.apk.resolve())])
        self.assertEqual(calls[1][0], str(zipalign.resolve()))
        self.assertEqual(calls[1][1:], ["-c", "-P", "16", "4", str(self.package.apk.resolve())])
        self.assertTrue(Path(calls[0][2]).is_relative_to(sdk.resolve()))
        self.assertTrue(Path(calls[1][0]).is_relative_to(sdk.resolve()))

    def test_injected_sdk_decoder_cannot_escape_selected_sdk_root(self):
        outside = self.root / "outside-apkanalyzer"
        outside.write_text("outside", encoding="utf-8")
        outside.chmod(0o755)
        tools = dict(self.package.sdk)
        tools["apkanalyzer"] = outside
        runner = mock.Mock()
        with self.assertRaises(apk_inspector.ApkInspectionError):
            apk_inspector.inspect_apk(
                self.package.apk, self.package.prepared,
                capabilities_output=self.package.capabilities_output,
                capabilities_digest=self.package.capabilities_digest,
                environ=self.package.environment, sdk_tools=tools, runner=runner,
            )
        runner.assert_not_called()

    def test_sdk_tools_cannot_escape_through_symlinks(self):
        sdk, outside = self.root / "sdk-root", self.root / "outside-tool"
        sdk.mkdir()
        outside.write_text("outside", encoding="utf-8")
        outside.chmod(0o755)
        analyzer = sdk / "cmdline-tools/latest/bin/apkanalyzer"
        analyzer.parent.mkdir(parents=True)
        analyzer.symlink_to(outside)
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "apkanalyzer is required"):
            apk_inspector.resolve_sdk_tools({"ANDROID_HOME": str(sdk)})

    def test_conflicting_android_sdk_variables_are_rejected(self):
        first, second = self.root / "sdk-a", self.root / "sdk-b"
        first.mkdir()
        second.mkdir()
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "different SDK"):
            apk_inspector.resolve_sdk_tools({
                "GITHUB_ACTIONS": "true",
                "ANDROID_HOME": str(first), "ANDROID_SDK_ROOT": str(second),
            })

    def test_cli_requires_explicit_core_pair_paths_without_defaults(self):
        report_path = self.root / "missing-pair-report.json"
        base = ["inspect", "--apk", str(self.package.apk),
                "--prepared-dir", str(self.package.prepared), "--report", str(report_path)]
        for supplied in ([], ["--capabilities-output", str(self.package.capabilities_output)],
                         ["--capabilities-digest", str(self.package.capabilities_digest)]):
            with self.subTest(supplied=supplied), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    apk_inspector.main(base + supplied)
                self.assertEqual(failure.exception.code, 2)
                self.assertFalse(report_path.exists())

    def test_cli_inspect_writes_a_development_report_using_sdk_tools(self):
        report_path = self.root / "reports/apk.json"
        commands = []

        def sdk_runner(command, **kwargs):
            commands.append(command)
            output = self.package.xml if command[0] == "java" else ""
            return mock.Mock(returncode=0, stdout=output.encode("utf-8"))

        stdout = io.StringIO()
        stderr = io.StringIO()
        inspect_apk = apk_inspector.inspect_apk

        def inspect_with_sdk_runner(apk, prepared, **kwargs):
            return inspect_apk(apk, prepared, runner=sdk_runner, **kwargs)

        with mock.patch.dict(os.environ, self.package.environment, clear=True), \
                mock.patch.object(apk_inspector, "inspect_apk", side_effect=inspect_with_sdk_runner), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = apk_inspector.main([
                "inspect", "--apk", str(self.package.apk),
                "--prepared-dir", str(self.package.prepared),
                "--capabilities-output", str(self.package.capabilities_output),
                "--capabilities-digest", str(self.package.capabilities_digest),
                "--report", str(report_path),
            ])
        self.assertEqual(result, 0, stderr.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        summary = json.loads(stdout.getvalue())
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["packageName"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(report["releasePromotion"], "not_performed")
        self.assertNotIn("payloadSha256", report)
        self.assertEqual(len(commands), 2)
        self.assertEqual(commands[1][1:], ["-c", "-P", "16", "4", str(self.package.apk)])


if __name__ == "__main__":
    unittest.main()
