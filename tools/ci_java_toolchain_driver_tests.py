#!/usr/bin/env python3
"""Hosted black-box tests for the real Java toolchain request driver.

GitHub Actions supplies QFLI_DRIVER and its sibling libqfli_java.so launcher.
The tests compile only Java sources with the runner JDK; they never build the
C++ driver or launcher. Every request uses private owned roots and the driver's
actual request-file, JSONL, snapshot, process and Java-helper paths.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import select
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
import uuid
import zipfile
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
HELPER_SOURCE = REPOSITORY / "native/toolchain/java/QfliToolchain.java"
JAVA_LAUNCHER_NAME = "libqfli_java.so"
PACKAGE_NAME = "com.azurekiln.qfli.java.toolchain"
PROTOCOL = "qfli-toolchain/1"
MANIFEST_SHA256 = "a" * 64
REQUEST_DIAGNOSTIC = b"qfli-toolchain: request rejected\n"
PROCESS_TIMEOUT_SECONDS = 25
JAVA_COMPILE_TIMEOUT_SECONDS = 90

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise SystemExit("ci_java_toolchain_driver_tests.py may run only on GitHub Actions")


class HostedDriverFixture:
    """One isolated request with exact ownership, modes and real driver bytes."""

    def __init__(self, test: unittest.TestCase):
        self.test = test
        self.temporary = tempfile.TemporaryDirectory(prefix="qfli-driver-blackbox-")
        self.root = Path(self.temporary.name).resolve(strict=True)
        self.session = self.root / "session"
        self.session.mkdir(mode=0o700)
        self.project = self.session / "project"
        self.output = self.session / "output"
        self.assets = self.session / "assets"
        self.request_parent = self.session / "request-parent"
        for directory in (self.project, self.output, self.assets, self.request_parent):
            directory.mkdir(mode=0o700)
            directory.chmod(0o700)
        self.session.chmod(0o700)
        self.jdk_home = self.assets / "jdk"
        self.jdk_home.mkdir(mode=0o700)
        self.jdk_home.chmod(0o700)
        self.request_path = self.request_parent / "request.json"
        self.request_path.write_bytes(b"")
        self.request_path.chmod(0o600)
        self.session_id = uuid.uuid4().hex
        self.abi = _host_abi()
        self.helper_jar = _HELPER_JAR
        shutil.copyfile(self.helper_jar, self.assets / "qfli-toolchain.jar")
        (self.assets / "qfli-toolchain.jar").chmod(0o600)

    def close(self) -> None:
        self.temporary.cleanup()

    def request(self, *, action="run", entry="Main.java", timeout_ms=10000,
                stdin_present=False, argv=None, **overrides):
        document = {
            "protocol": PROTOCOL,
            "sessionId": self.session_id,
            "action": action,
            "language": "java",
            "projectRoot": str(self.project),
            "entry": entry,
            "outputDir": str(self.output),
            "assetsRoot": str(self.assets),
            "timeoutMs": timeout_ms,
            "stdinPresent": stdin_present,
            "argv": [] if argv is None else argv,
            "lease": {
                "packageName": PACKAGE_NAME,
                "longVersionCode": "1",
                "abi": self.abi,
                "manifestSha256": MANIFEST_SHA256,
            },
        }
        document.update(overrides)
        return document

    def write_request(self, document=None, *, raw=None) -> None:
        if raw is None:
            raw = json.dumps(document or self.request(), ensure_ascii=True,
                              separators=(",", ":")).encode("utf-8")
        self.request_path.write_bytes(raw)
        self.request_path.chmod(0o600)
        self.request_parent.chmod(0o700)

    def invoke(self, document=None, *, raw=None, stdin=b""):
        self.write_request(document, raw=raw)
        return subprocess.run(
            [str(_DRIVER), "--qfli-request", str(self.request_path)],
            cwd=self.project,
            input=stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=PROCESS_TIMEOUT_SECONDS,
        )

    def write_source(self, relative: str, contents: str) -> Path:
        source = self.project / relative
        source.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        source.write_text(contents, encoding="utf-8", newline="\n")
        return source

    def assert_events(self, result, expected_status=None):
        if expected_status is not None:
            self.test.assertEqual(result.returncode, expected_status, result.stderr)
        self.test.assertEqual(result.stderr, b"")
        self.test.assertLessEqual(len(result.stdout), 1_048_576)
        lines = result.stdout.splitlines(keepends=True)
        self.test.assertTrue(lines, "driver emitted no protocol frames")
        self.test.assertTrue(all(line.endswith(b"\n") for line in lines))
        self.test.assertTrue(all(len(line) <= 65_536 for line in lines))
        self.test.assertLessEqual(len(lines), 8192)
        events = [json.loads(line[:-1].decode("utf-8", errors="strict")) for line in lines]
        self.test.assertEqual([event.get("seq") for event in events],
                              list(range(1, len(events) + 1)))
        self.test.assertTrue(all(event.get("protocol") == PROTOCOL for event in events))
        self.test.assertTrue(all(event.get("sessionId") == self.session_id for event in events))
        self.test.assertEqual(events[0].get("event"), "accepted")
        self.test.assertEqual(events[0].get("lease"), {
            "packageName": PACKAGE_NAME,
            "longVersionCode": "1",
            "abi": self.abi,
            "manifestSha256": MANIFEST_SHA256,
        })
        terminals = [event for event in events if event.get("event") in ("done", "error")]
        self.test.assertEqual(len(terminals), 1)
        self.test.assertIs(events[-1], terminals[0])
        self.test.assertEqual(terminals[0].get("exitCode"), result.returncode)
        return events

    def assert_preaccept_rejection(self, result):
        self.test.assertEqual(result.returncode, 2)
        self.test.assertEqual(result.stdout, b"")
        self.test.assertEqual(result.stderr, REQUEST_DIAGNOSTIC)
        self.test.assertLessEqual(len(result.stderr), 4096)


def _host_abi() -> str:
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        return "x86_64"
    if machine in ("aarch64", "arm64"):
        return "arm64-v8a"
    raise RuntimeError("Hosted driver tests require a revision-1 Linux ABI")


def _resolve_driver() -> Path:
    value = os.environ.get("QFLI_DRIVER", "")
    if not value:
        raise RuntimeError("QFLI_DRIVER must name the compiled hosted driver")
    supplied = Path(value)
    if not supplied.is_absolute():
        raise RuntimeError("QFLI_DRIVER must be an absolute path")
    try:
        driver = supplied.resolve(strict=True)
    except OSError as error:
        raise RuntimeError("QFLI_DRIVER does not name a readable executable") from error
    if supplied != driver or not driver.is_file() or not os.access(driver, os.X_OK):
        raise RuntimeError("QFLI_DRIVER must be a real absolute executable file")
    launcher = driver.parent / JAVA_LAUNCHER_NAME
    if launcher.is_symlink() or not launcher.is_file() or not os.access(launcher, os.X_OK):
        raise RuntimeError("QFLI_DRIVER sibling libqfli_java.so launcher is missing")
    return driver


def _host_tool(name: str) -> str:
    value = shutil.which(name)
    if not value:
        raise RuntimeError(f"GitHub-hosted runner must provide {name}")
    path = Path(value).resolve(strict=True)
    if not path.is_file() or not os.access(path, os.X_OK):
        raise RuntimeError(f"GitHub-hosted {name} is not an executable file")
    return str(path)


def _linux_process_stat(pid: int):
    try:
        value = Path(f"/proc/{pid}/stat").read_bytes()
    except (FileNotFoundError, ProcessLookupError):
        return None
    fields = value[value.rfind(b")") + 2:].split()
    return {
        "pid": pid,
        "ppid": int(fields[1]),
        "pgid": int(fields[2]),
        "sid": int(fields[3]),
        "starttime": int(fields[19]),
    }


def _build_test_helper_jar(javac: str, destination: Path) -> None:
    classes = destination.parent / "helper-classes"
    classes.mkdir(mode=0o700)
    result = subprocess.run(
        [javac, "--release", "17", "-encoding", "UTF-8", "-d", str(classes),
         str(HELPER_SOURCE)],
        cwd=destination.parent,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=JAVA_COMPILE_TIMEOUT_SECONDS,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError("Hosted javac failed to compile the committed helper:\n" + result.stderr[-8000:])
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for class_file in sorted(classes.rglob("*.class")):
            archive.write(class_file, class_file.relative_to(classes).as_posix())
    if not destination.is_file() or not 0 < destination.stat().st_size <= 4 * 1024 * 1024:
        raise AssertionError("Hosted javac produced an invalid helper JAR")


def _compile_fixture_sources(javac: str, destination: Path, sources: list[Path]) -> None:
    destination.mkdir(mode=0o700, parents=True)
    result = subprocess.run(
        [javac, "--release", "17", "-encoding", "UTF-8", "-d", str(destination),
         *(str(source) for source in sources)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=JAVA_COMPILE_TIMEOUT_SECONDS,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError("Hosted javac failed to compile a class-file fixture:\n" + result.stderr[-8000:])


def _mutate_internal_name(class_bytes: bytes, old_name: bytes, new_name: bytes) -> bytes:
    """Replace one exact CONSTANT_Utf8 payload without changing class layout."""
    if len(old_name) != len(new_name) or class_bytes[:4] != b"\xca\xfe\xba\xbe":
        raise AssertionError("Invalid class identity mutation fixture")
    count = int.from_bytes(class_bytes[8:10], "big")
    offset = 10
    replacements = 0
    index = 1
    while index < count:
        tag = class_bytes[offset]
        offset += 1
        if tag == 1:
            length = int.from_bytes(class_bytes[offset:offset + 2], "big")
            offset += 2
            if class_bytes[offset:offset + length] == old_name:
                mutable = bytearray(class_bytes)
                mutable[offset:offset + length] = new_name
                class_bytes = bytes(mutable)
                replacements += 1
            offset += length
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            offset += 4
        elif tag in (5, 6):
            offset += 8
            index += 1
        elif tag in (7, 8, 16, 19, 20):
            offset += 2
        elif tag == 15:
            offset += 3
        else:
            raise AssertionError(f"Unknown constant-pool tag in javac fixture: {tag}")
        if offset > len(class_bytes):
            raise AssertionError("Truncated constant pool in javac fixture")
        index += 1
    if replacements != 1:
        raise AssertionError(f"Expected one class internal-name constant, got {replacements}")
    return class_bytes


class JavaToolchainDriverBlackBoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise RuntimeError("Java driver black-box tests may run only on GitHub Actions")
        global _DRIVER, _HELPER_JAR, _JAVAC, _JAVA
        _DRIVER = _resolve_driver()
        _JAVAC = _host_tool("javac")
        _JAVA = _host_tool("java")
        cls.temporary = tempfile.TemporaryDirectory(prefix="qfli-driver-test-assets-")
        cls.test_assets = Path(cls.temporary.name).resolve(strict=True)
        _HELPER_JAR = cls.test_assets / "qfli-toolchain.jar"
        _build_test_helper_jar(_JAVAC, _HELPER_JAR)
        cls.helper_sha256 = hashlib.sha256(_HELPER_JAR.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "temporary"):
            cls.temporary.cleanup()

    def setUp(self):
        self.fixture = HostedDriverFixture(self)
        self.addCleanup(self.fixture.close)

    def _error(self, result, code: str, exit_code: int):
        events = self.fixture.assert_events(result, expected_status=exit_code)
        terminal = events[-1]
        self.assertEqual(terminal.get("event"), "error")
        self.assertEqual(terminal.get("code"), code)
        self.assertEqual(terminal.get("exitCode"), exit_code)
        return events

    @staticmethod
    def _stream_text(events, event_name: str) -> str:
        return "".join(event.get("text", "") for event in events
                       if event.get("event") == event_name)

    def test_compile_only_library_emits_real_class_artifact_and_digest(self):
        self.fixture.write_source(
            "src/lib/Utility.java",
            "package lib; public final class Utility { public static int value() { return 17; } }\n",
        )
        result = self.fixture.invoke(self.fixture.request(
            action="compile", entry="src/lib/Utility.java"))
        events = self.fixture.assert_events(result, expected_status=0)
        self.assertEqual(events[-1].get("event"), "done")
        self.assertEqual(events[-1].get("exitCode"), 0)
        artifacts = [event["artifact"] for event in events if event.get("event") == "artifact"]
        self.assertEqual(len(artifacts), 1)
        artifact = artifacts[0]
        class_file = self.fixture.output / "classes/lib/Utility.class"
        class_bytes = class_file.read_bytes()
        self.assertEqual(artifact["id"], "class-1")
        self.assertEqual(artifact["path"], "classes/lib/Utility.class")
        self.assertEqual(artifact["type"], "java-class")
        self.assertEqual(artifact["size"], len(class_bytes))
        self.assertEqual(artifact["sha256"], hashlib.sha256(class_bytes).hexdigest())
        self.assertEqual(artifact["abi"], "none")
        self.assertEqual(artifact["runMode"], "vm")

    def test_source_run_preserves_utf8_argv_binary_streams_and_finite_stdin(self):
        self.fixture.write_source(
            "Main.java",
            r'''import java.nio.charset.StandardCharsets;
public final class Main {
  public static void main(String[] args) throws Exception {
    byte[] input = System.in.readAllBytes();
    System.out.print("UTF8=雪\n");
    System.out.print("ARGV=" + String.join("|", args) + "\n");
    System.out.print("INPUT=" + new String(input, StandardCharsets.UTF_8));
    System.out.write(new byte[] {(byte) 0xff, 65, 0, (byte) 0xfe});
    System.out.flush();
    System.err.print("ERR=雪\n");
    System.err.write(new byte[] {(byte) 0xff});
    System.err.flush();
    System.exit(7);
  }
}
''',
        )
        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="Main.java", stdin_present=True,
            argv=["α", "two words"]), stdin="finíté\n".encode("utf-8"))
        events = self.fixture.assert_events(result, expected_status=7)
        self.assertEqual(events[-1].get("event"), "done")
        self.assertEqual(events[-1].get("exitCode"), 7)
        stdout = self._stream_text(events, "stdout")
        stderr = self._stream_text(events, "stderr")
        self.assertIn("UTF8=雪\n", stdout)
        self.assertIn("ARGV=α|two words\n", stdout)
        self.assertIn("INPUT=finíté\n", stdout)
        self.assertTrue(stdout.endswith("�A\x00�"), repr(stdout))
        self.assertTrue(stderr.startswith("ERR=雪\n�"), repr(stderr))
        self.assertEqual(result.returncode, 7)

    def test_failed_compile_never_runs_a_valid_entry_from_the_same_snapshot(self):
        marker = self.fixture.project / "executed.marker"
        self.fixture.write_source(
            "Main.java",
            "import java.nio.file.*; public class Main { "
            "static { try { Files.writeString(Path.of(\"executed.marker\"), \"ran\"); } "
            "catch (Exception e) { throw new RuntimeException(e); } } "
            "public static void main(String[] args) {} }\n",
        )
        self.fixture.write_source(
            "Broken.java",
            "public final class Broken { public static int value() { return Missing.value(); } }\n",
        )
        result = self.fixture.invoke(self.fixture.request(action="run", entry="Main.java"))
        events = self._error(result, "compile_failed", 1)
        self.assertIn("error", self._stream_text(events, "stderr").lower())
        self.assertFalse(marker.exists(), "failed compilation must not execute user code")

    def test_source_free_prefixed_class_snapshot_loads_in_snapshot_sibling(self):
        compile_root = self.fixture.root / "fixture-source"
        package = compile_root / "src/app"
        package.mkdir(mode=0o700, parents=True)
        main_source = package / "Entry.java"
        sibling_source = package / "Sibling.java"
        main_source.write_text(
            "package app; public final class Entry { public static void main(String[] a) "
            "{ System.out.print(Sibling.message()); } }\n", encoding="utf-8")
        sibling_source.write_text(
            "package app; final class Sibling { static String message() { return \"SNAPSHOT_SIBLING\"; } }\n",
            encoding="utf-8")
        compiled = compile_root / "classes"
        _compile_fixture_sources(_JAVAC, compiled, [main_source, sibling_source])
        snapshot_package = self.fixture.project / "complete/prefix/app"
        snapshot_package.mkdir(mode=0o700, parents=True)
        shutil.copyfile(compiled / "app/Entry.class", snapshot_package / "Entry.class")
        shutil.copyfile(compiled / "app/Sibling.class", snapshot_package / "Sibling.class")
        self.assertFalse(any(self.fixture.project.rglob("*.java")))

        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="complete/prefix/app/Entry.class"))
        events = self.fixture.assert_events(result, expected_status=0)
        self.assertEqual(events[-1].get("event"), "done")
        self.assertEqual(self._stream_text(events, "stdout"), "SNAPSHOT_SIBLING")

    def _compiled_class_tree(self, main_body: str = "System.out.print(\"CLASS_RAN\");") -> Path:
        source_root = self.fixture.root / "class-source"
        package = source_root / "src/app"
        package.mkdir(mode=0o700, parents=True)
        main = package / "Main.java"
        main.write_text(
            "package app; public final class Main { public static void main(String[] a) { "
            + main_body + " } }\n", encoding="utf-8")
        output = source_root / "classes"
        _compile_fixture_sources(_JAVAC, output, [main])
        return output

    def test_rejects_this_class_path_mismatch_before_execution(self):
        compiled = self._compiled_class_tree()
        target = self.fixture.project / "prefix/app/Wrong.class"
        target.parent.mkdir(mode=0o700, parents=True)
        shutil.copyfile(compiled / "app/Main.class", target)
        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="prefix/app/Wrong.class"))
        events = self._error(result, "bad_request", 1)
        self.assertIn("class path", self._stream_text(events, "stderr"))
        self.assertEqual(self._stream_text(events, "stdout"), "")

    def test_rejects_invalid_class_internal_name(self):
        compiled = self._compiled_class_tree()
        class_bytes = (compiled / "app/Main.class").read_bytes()
        invalid = _mutate_internal_name(class_bytes, b"app/Main", b"app/-ain")
        target = self.fixture.project / "app/Main.class"
        target.parent.mkdir(mode=0o700)
        target.write_bytes(invalid)
        target.chmod(0o600)
        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="app/Main.class"))
        events = self._error(result, "bad_request", 1)
        self.assertIn("identifier", self._stream_text(events, "stderr"))
        self.assertEqual(self._stream_text(events, "stdout"), "")

    def test_rejects_traversal_entry_after_correlation(self):
        outside = self.fixture.root / "outside/Main.class"
        outside.parent.mkdir(mode=0o700)
        outside.write_bytes(b"must not be opened")
        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="../outside/Main.class"))
        events = self._error(result, "bad_request", 1)
        self.assertEqual(len(events), 2)
        self.assertFalse((self.fixture.output / "home").exists())

    def test_external_sibling_class_is_not_loaded_outside_project_snapshot(self):
        source_root = self.fixture.root / "outside-class-source"
        package = source_root / "src/app"
        package.mkdir(mode=0o700, parents=True)
        main_source = package / "Main.java"
        sibling_source = package / "Sibling.java"
        main_source.write_text(
            "package app; public final class Main { public static void main(String[] a) "
            "{ System.out.print(Sibling.message()); } }\n", encoding="utf-8")
        sibling_source.write_text(
            "package app; final class Sibling { static String message() { return \"EXTERNAL_LOADED\"; } }\n",
            encoding="utf-8")
        compiled = source_root / "classes"
        _compile_fixture_sources(_JAVAC, compiled, [main_source, sibling_source])
        snapshot = self.fixture.project / "run-root/app"
        snapshot.mkdir(mode=0o700, parents=True)
        shutil.copyfile(compiled / "app/Main.class", snapshot / "Main.class")
        external = self.fixture.root / "external/app/Sibling.class"
        external.parent.mkdir(mode=0o700, parents=True)
        shutil.copyfile(compiled / "app/Sibling.class", external)

        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="run-root/app/Main.class"))
        events = self.fixture.assert_events(result, expected_status=1)
        self.assertEqual(events[-1].get("event"), "done")
        self.assertEqual(events[-1].get("exitCode"), 1)
        self.assertNotIn("EXTERNAL_LOADED", self._stream_text(events, "stdout"))
        self.assertIn("NoClassDefFoundError", self._stream_text(events, "stderr"))

    def test_unsafe_request_parent_mode_is_rejected_before_acceptance(self):
        self.fixture.write_request(self.fixture.request())
        self.fixture.request_parent.chmod(0o755)
        result = subprocess.run(
            [str(_DRIVER), "--qfli-request", str(self.fixture.request_path)],
            cwd=self.fixture.project, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False, timeout=PROCESS_TIMEOUT_SECONDS)
        self.fixture.assert_preaccept_rejection(result)

    def test_unsafe_request_file_mode_is_rejected_before_acceptance(self):
        self.fixture.write_request(self.fixture.request())
        self.fixture.request_path.chmod(0o644)
        result = subprocess.run(
            [str(_DRIVER), "--qfli-request", str(self.fixture.request_path)],
            cwd=self.fixture.project, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False, timeout=PROCESS_TIMEOUT_SECONDS)
        self.fixture.assert_preaccept_rejection(result)

    def test_other_abi_lease_is_rejected_before_acceptance(self):
        other_abi = "arm64-v8a" if self.fixture.abi == "x86_64" else "x86_64"
        request = self.fixture.request()
        request["lease"]["abi"] = other_abi
        result = self.fixture.invoke(request)
        self.fixture.assert_preaccept_rejection(result)

    def test_invalid_abi_lease_is_rejected_before_acceptance(self):
        request = self.fixture.request()
        request["lease"]["abi"] = "armeabi-v7a"
        result = self.fixture.invoke(request)
        self.fixture.assert_preaccept_rejection(result)

    def test_nul_entry_and_argument_are_correlated_bad_requests(self):
        entry = self.fixture.invoke(self.fixture.request(
            action="run", entry="Main\x00.java"))
        self._error(entry, "bad_request", 1)

        argv = self.fixture.invoke(self.fixture.request(
            action="run", entry="Main.java", argv=["before\x00after"]))
        self._error(argv, "bad_request", 1)

    def test_java_timeout_emits_timeout_error(self):
        self.fixture.write_source(
            "Main.java",
            "public final class Main { public static void main(String[] a) throws Exception "
            "{ Thread.sleep(10000); } }\n",
        )
        result = self.fixture.invoke(self.fixture.request(
            action="run", entry="Main.java", timeout_ms=3000))
        events = self._error(result, "timeout", 124)
        self.assertEqual(events[-1].get("exitCode"), 124)

    def test_supervisor_group_cancellation_stops_real_jvm_and_descendant(self):
        """Host group ownership is separate from installed Next UID acceptance."""
        self.assertTrue(hasattr(os, "pidfd_open"), "Hosted Linux must provide pidfds")
        self.assertTrue(hasattr(signal, "pidfd_send_signal"))
        sleep = _host_tool("sleep")
        marker = self.fixture.root / "cancellation-ready"
        token = uuid.uuid4().hex
        self.fixture.write_source(
            "Main.java",
            '''import java.nio.file.*;
public final class Main {
  public static void main(String[] args) throws Exception {
    Process child = new ProcessBuilder(args[2], "60").inheritIO().start();
    Files.writeString(Path.of(args[0]), args[1], StandardOpenOption.CREATE_NEW);
    child.waitFor();
  }
}
''',
        )
        request = self.fixture.request(timeout_ms=60000, argv=[str(marker), token, sleep])
        self.fixture.write_request(request)
        process = subprocess.Popen(
            [str(_DRIVER), "--qfli-request", str(self.fixture.request_path)],
            cwd=self.fixture.project, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        pidfds = {}
        root_starttime = None
        group_signalled = False

        def exited(fd):
            return bool(select.select([fd], [], [], 0)[0])

        def wait_for_exits(timeout):
            pending = set(pidfds.values())
            deadline = time.monotonic() + timeout
            while pending:
                ready, _, _ = select.select(list(pending), [], [],
                                            max(0, deadline - time.monotonic()))
                if not ready:
                    return pending
                pending.difference_update(ready)
            return pending

        def command(pid):
            try:
                executable = os.readlink(f"/proc/{pid}/exe")
                arguments = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            except (FileNotFoundError, ProcessLookupError):
                return None, []
            return executable, arguments

        def cancel_owned_group():
            nonlocal group_signalled
            # Never poll/wait the direct child before this final group signal.
            # Its unreaped identity pins the PGID, including assertion failures.
            if group_signalled or process.returncode is not None:
                return False
            current = _linux_process_stat(process.pid)
            if (current is None or current["ppid"] != os.getpid()
                    or current["pgid"] != process.pid or current["sid"] != process.pid
                    or (root_starttime is not None
                        and current["starttime"] != root_starttime)):
                return False
            group_signalled = True
            os.killpg(process.pid, signal.SIGKILL)
            return True

        try:
            pidfds["driver"] = os.pidfd_open(process.pid)
            root = _linux_process_stat(process.pid)
            self.assertIsNotNone(root)
            root_starttime = root["starttime"]
            self.assertEqual((root["ppid"], root["pgid"], root["sid"]),
                             (os.getpid(), process.pid, process.pid))
            observed = None
            deadline = time.monotonic() + PROCESS_TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                self.assertFalse(exited(pidfds["driver"]),
                                 "Driver exited before the real JVM fixture was ready")
                if marker.is_file() and marker.read_bytes() == token.encode("ascii"):
                    snapshot = [record for name in os.listdir("/proc") if name.isdecimal()
                                if (record := _linux_process_stat(int(name))) is not None]
                    jvms = []
                    for record in snapshot:
                        if record["ppid"] == process.pid:
                            executable, arguments = command(record["pid"])
                            if executable == _JAVA and token.encode("ascii") in arguments:
                                jvms.append(record)
                    self.assertLessEqual(len(jvms), 1)
                    if jvms:
                        children = [record for record in snapshot
                                    if record["ppid"] == jvms[0]["pid"]
                                    and command(record["pid"])
                                    == (sleep, [os.fsencode(sleep), b"60", b""])]
                        self.assertLessEqual(len(children), 1)
                        if children:
                            observed = (("JVM", jvms[0]), ("descendant", children[0]))
                            break
                time.sleep(0.025)
            self.assertIsNotNone(observed, "No OS-observed ready JVM and finite descendant")
            for name, record in observed:
                fd = os.pidfd_open(record["pid"])
                try:
                    self.assertEqual(_linux_process_stat(record["pid"]), record,
                                     f"{name} identity changed while opening its pidfd")
                except BaseException:
                    os.close(fd)
                    raise
                pidfds[name] = fd
            for name, record in observed:
                self.assertEqual((record["pgid"], record["sid"]),
                                 (process.pid, process.pid),
                                 f"{name} escaped the owned driver group")
            self.assertTrue(all(not exited(fd) for fd in pidfds.values()),
                            "Every observed process must be live before cancellation")
            self.assertTrue(cancel_owned_group())
            self.assertFalse(wait_for_exits(5),
                             "Group cancellation left an observed process alive")
            # communicate() must reach both transport EOFs and reap the driver.
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, -signal.SIGKILL)
            self.assertEqual(stderr, b"")
            lines = stdout.splitlines(keepends=True)
            self.assertTrue(lines)
            self.assertTrue(all(line.endswith(b"\n") for line in lines))
            events = [json.loads(line.decode("utf-8", errors="strict")) for line in lines]
            self.assertEqual(events[0].get("event"), "accepted")
            self.assertEqual(events[0].get("lease"), request["lease"])
            self.assertEqual([event.get("seq") for event in events],
                             list(range(1, len(events) + 1)))
            self.assertTrue(all(event.get("protocol") == PROTOCOL
                                and event.get("sessionId") == self.fixture.session_id
                                for event in events))
            self.assertFalse(any(event.get("event") in ("done", "error") for event in events),
                             "Force-cancelled live work must not publish a terminal frame")
        finally:
            try:
                try:
                    cancel_owned_group()
                except ProcessLookupError:
                    pass
                # Stable handles also clean up an observed member if a group
                # invariant regresses; never signal a PID supplied by stdout.
                for fd in pidfds.values():
                    if not exited(fd):
                        try:
                            signal.pidfd_send_signal(fd, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                remaining = wait_for_exits(5)
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.stdout.close()
                    process.stderr.close()
                    process.wait(timeout=5)
                self.assertFalse(remaining, "Fixture cleanup left an observed process alive")
            finally:
                for fd in pidfds.values():
                    os.close(fd)

    def test_ordinary_exit_137_is_not_reported_as_a_signal(self):
        self.fixture.write_source(
            "Main.java",
            "public final class Main { public static void main(String[] a) { System.exit(137); } }\n",
        )
        result = self.fixture.invoke(self.fixture.request(action="run", entry="Main.java"))
        events = self.fixture.assert_events(result, expected_status=137)
        self.assertEqual(events[-1].get("event"), "done")
        self.assertEqual(events[-1].get("exitCode"), 137)

    def test_actual_sigkill_is_reported_distinctly_from_ordinary_exit_137(self):
        self.fixture.write_source(
            "Main.java",
            "public final class Main { public static void main(String[] a) throws Exception { "
            "new ProcessBuilder(\"/bin/kill\", \"-KILL\", "
            "Long.toString(ProcessHandle.current().pid())).start().waitFor(); } }\n",
        )
        result = self.fixture.invoke(self.fixture.request(action="run", entry="Main.java"))
        events = self._error(result, "run_failed", 137)
        self.assertEqual(events[-1].get("exitCode"), 137)


_DRIVER: Path
_HELPER_JAR: Path
_JAVAC: str
_JAVA: str


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Run Java driver black-box tests on GitHub Actions only")
    unittest.main()
