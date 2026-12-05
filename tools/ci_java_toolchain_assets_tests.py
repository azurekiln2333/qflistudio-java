#!/usr/bin/env python3
"""Hosted adversarial tests for Java toolchain asset preparation.

Run only on GitHub-hosted runners with the accepted Core checkout and its Dart
package context already prepared. Capability fixtures come from the actual Core
CLI, including --check, never a Python generator. Native/ZIP fixtures remain
synthetic; these tests do not download inputs or execute the native fixtures.
"""

from __future__ import annotations

import copy
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import warnings
import zipfile

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise RuntimeError("Java toolchain asset tests may run only on GitHub Actions")

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_java_toolchain_assets as assets
import ci_native_inputs


RUN_ID = 123456789
COMMIT = "a" * 40
RUN_URL = f"https://github.com/azurekiln/qflistudio-java/actions/runs/{RUN_ID}"


CORE_PRODUCER_REF = "97cad7ed134f6f9f3f1dae00a1a4a51586b4a524"
CORE_PRODUCER_PATH = "tool/interop/canonicalize_capabilities.dart"
CORE_PRODUCER_BLOB = "a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd"


@lru_cache(maxsize=1)
def _core_producer_root() -> Path:
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise RuntimeError("Real Core producer tests require a GitHub-hosted runner")
    value = os.environ.get("QFLI_TOOLCHAIN_CORE_ROOT")
    if not value or not Path(value).is_absolute():
        raise RuntimeError("QFLI_TOOLCHAIN_CORE_ROOT must name the accepted Core checkout")
    root = Path(value)
    for revision, expected in (
        ("HEAD", CORE_PRODUCER_REF),
        (f"HEAD:{CORE_PRODUCER_PATH}", CORE_PRODUCER_BLOB),
    ):
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", revision],
            check=True, capture_output=True, text=True, timeout=30,
        )
        if result.stdout.strip() != expected:
            raise RuntimeError(f"Core producer checkout differs at {revision}")
    source = root / CORE_PRODUCER_PATH
    committed = subprocess.run(
        ["git", "-C", str(root), "show", f"{CORE_PRODUCER_REF}:{CORE_PRODUCER_PATH}"],
        check=True, capture_output=True, timeout=30,
    ).stdout
    if source.is_symlink() or not source.is_file() or source.read_bytes() != committed:
        raise RuntimeError("Core producer working source differs from accepted blob")
    return root


def run_core_producer(
    input_path: Path, output_path: Path, digest_path: Path, *, check=False,
) -> subprocess.CompletedProcess:
    """Invoke the actual accepted CLI; callers must inspect/raise on its exit."""
    root = _core_producer_root()
    arguments = [
        "dart", "run", CORE_PRODUCER_PATH,
        "--input", str(input_path.absolute()),
        "--output", str(output_path.absolute()),
        "--digest-output", str(digest_path.absolute()),
    ]
    if check:
        arguments.append("--check")
    return subprocess.run(
        arguments, cwd=root, capture_output=True, timeout=120,
    )


def generate_and_check_capability_outputs(
    input_path: Path, output_path: Path, digest_path: Path,
) -> None:
    """Model the workflow's fail-closed generation/check sequence, without mocks."""
    run_core_producer(input_path, output_path, digest_path).check_returncode()
    run_core_producer(input_path, output_path, digest_path, check=True).check_returncode()


@lru_cache(maxsize=1)
def _accepted_capability_fixture() -> tuple[bytes, bytes, bytes]:
    source = REPOSITORY / "toolchain/capabilities.json"
    original = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="java-core-capabilities-") as directory:
        output = Path(directory) / "capabilities.json"
        digest = Path(directory) / "capabilities.sha256"
        generate_and_check_capability_outputs(source, output, digest)
        if source.read_bytes() != original:
            raise AssertionError("Core producer changed the original Java input")
        return original, output.read_bytes(), digest.read_bytes()


def _pie(abi: str) -> bytes:
    """Build a compact structurally valid Android ELF64 PIE fixture."""
    machine = assets.MACHINE[abi]
    image = bytearray(256)
    image[:16] = b"\x7fELF\x02\x01\x01" + b"\x00" * 9
    struct.pack_into("<HHIQQQIHHHHHH", image, 16,
                     3, machine, 1, 0x4000, 64, 0, 0, 64, 56, 2, 64, 0, 0)
    struct.pack_into("<IIQQQQQQ", image, 64,
                     1, 5, 0, 0x4000, 0x4000, 256, 256, 16_384)
    interpreter = b"/system/bin/linker64\x00"
    struct.pack_into("<IIQQQQQQ", image, 120,
                     3, 4, 200, 0x40C8, 0x40C8, len(interpreter), len(interpreter), 1)
    image[200:200 + len(interpreter)] = interpreter
    return bytes(image)


def _shared(abi: str) -> bytes:
    """Build a compact structurally valid Android ELF64 shared object fixture."""
    image = bytearray(128)
    image[:16] = b"\x7fELF\x02\x01\x01" + b"\x00" * 9
    struct.pack_into("<HHIQQQIHHHHHH", image, 16,
                     3, assets.MACHINE[abi], 1, 0, 64, 0, 0, 64, 56, 1, 64, 0, 0)
    struct.pack_into("<IIQQQQQQ", image, 64,
                     1, 4, 0, 0, 0, len(image), len(image), 16_384)
    return bytes(image)


def _helper_jar() -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        info = zipfile.ZipInfo("QfliToolchain.class", (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100644 << 16)
        archive.writestr(info, b"\xca\xfe\xba\xbe\x00\x00\x00\x3dfixture")
    return output.getvalue()


class AssetPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.original_input, cls.core_capability_bytes, cls.core_digest_bytes = (
            _accepted_capability_fixture()
        )

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="java-toolchain-assets-")
        self.root = Path(self.temporary.name)
        (self.root / "toolchain").mkdir()
        self.capabilities_input = self.root / "toolchain/capabilities.json"
        self.capabilities_input.write_bytes(self.original_input)
        pair = self.root / "core-capabilities"
        pair.mkdir()
        self.capabilities_output = pair / "capabilities.json"
        self.capabilities_digest = pair / "capabilities.sha256"
        self.capabilities_output.write_bytes(self.core_capability_bytes)
        self.capabilities_digest.write_bytes(self.core_digest_bytes)
        self.records = []
        self.native_bytes = {}
        self.archives = {}
        self.archive_entries = {}
        self.layouts = {}
        self.drivers = {}
        for abi in assets.ABIS:
            self._stage_abi(abi)
        self.output = self.root / "build/toolchain"
        self.driver_dir = self.output / "drivers"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _stage_abi(self, abi: str) -> None:
        prefixes, data_files = ci_native_inputs.allowed_members("android", abi)
        jni_root = self.root / "native/build/android/jniLibs" / abi
        asset_root = self.root / "native/build/android/assets"
        jni_root.mkdir(parents=True)
        asset_root.mkdir(parents=True, exist_ok=True)

        libraries = {
            "libqfli_java.so": _pie(abi),
            "libqfli_javac.so": _pie(abi),
            "libjvm.so": _shared(abi),
        }
        for name, body in libraries.items():
            (jni_root / name).write_bytes(body)
        layout = {
            "version": 1,
            "id": f"android-{abi}-" + hashlib.sha256(abi.encode()).hexdigest(),
            "libraries": [{"path": "lib/server/libjvm.so", "library": "libjvm.so"}],
        }
        layout_bytes = assets.canonical_json_bytes(layout)
        archive_path = asset_root / f"jdk-{abi}.zip"
        entries = {
            "layout.json": layout_bytes,
            "lib/modules": b"fixture module image",
            "release": b"JAVA_VERSION=\"17.0.20\"\n",
            "legal/java/NOTICE": b"OpenJDK fixture notice\n",
        }
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, body in entries.items():
                archive.writestr(name, body)
        self.archive_entries[abi] = entries
        self.layouts[abi] = layout
        layout_path = asset_root / f"jdk-{abi}.json"
        layout_path.write_bytes(layout_bytes)

        hashes = {prefixes[0] + name: assets.sha256_bytes(body)
                  for name, body in libraries.items()}
        hashes[data_files[0]] = assets.sha256_file(archive_path)
        hashes[data_files[1]] = assets.sha256_file(layout_path)
        self.records.append({
            "platform": "android", "abi": abi, "run_id": RUN_ID,
            "commit": COMMIT, "run_url": RUN_URL, "files": hashes,
        })
        self.native_bytes[abi] = libraries
        self.archives[abi] = archive_path.read_bytes()

        driver = self.root / "build/toolchain/drivers" / abi / assets.DRIVER_NAME
        driver.parent.mkdir(parents=True, exist_ok=True)
        driver.write_bytes(_pie(abi))
        self.drivers[abi] = driver.read_bytes()

    def prepare(self):
        return assets.prepare_toolchain_assets(
            root=self.root, native_records=self.records, helper_jar=_helper_jar(),
            driver_dir=self.driver_dir, capabilities_output=self.capabilities_output,
            capabilities_digest=self.capabilities_digest,
        )

    def refresh_hash(self, abi: str, relative: str) -> None:
        record = next(item for item in self.records if item["abi"] == abi)
        record["files"][relative] = hashlib.sha256((self.root / relative).read_bytes()).hexdigest()

    def replace_archive(self, entries, abi="arm64-v8a") -> Path:
        relative = f"native/build/android/assets/jdk-{abi}.zip"
        path = self.root / relative
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
                for name, body in entries:
                    archive.writestr(name, body)
        self.refresh_hash(abi, relative)
        return path

    def test_each_abi_stages_the_same_verified_jdk_inputs_the_product_carries(self) -> None:
        # Frozen design: "Product and extension use the same verified staged JDK
        # libraries/data." Existing tests compare the staged bytes with the test
        # fixture's own copies. This compares them with the two hashes the
        # product native record verified, so a stage that re-created a
        # look-alike archive cannot pass. Each ABI is checked against its own
        # record; the architectures have distinct native bytes, so nothing is
        # compared across ABIs.
        self.prepare()
        assets_root = self.output / "assets/qfli-toolchain"
        for abi in assets.ABIS:
            with self.subTest(abi=abi):
                record = next(item for item in self.records if item["abi"] == abi)
                archive = assets_root / f"jdk-{abi}.zip"
                self.assertEqual(assets.sha256_file(archive),
                                 record["files"][f"native/build/android/assets/jdk-{abi}.zip"])
                self.assertEqual(assets.sha256_file(archive),
                                 assets.sha256_file(self.root / "native/build/android/assets"
                                                    / f"jdk-{abi}.zip"))
                # The producer stages the archive only; the layout travels inside
                # it, so the staged layout is the member the record verified.
                with zipfile.ZipFile(archive) as entries:
                    self.assertEqual(entries.read("layout.json"),
                                     assets.canonical_json_bytes(self.layouts[abi]))
                self.assertEqual(record["commit"], COMMIT)
                self.assertEqual(record["run_id"], RUN_ID)

    def test_prepares_exact_canonical_manifest_and_separate_driver_copies(self) -> None:
        report = self.prepare()

        assets_root = self.output / "assets/qfli-toolchain"
        manifest_bytes = (assets_root / "manifest.json").read_bytes()
        manifest = assets.parse_canonical_json(manifest_bytes)
        self.assertEqual(manifest_bytes, assets.canonical_json_bytes(manifest))
        self.assertEqual(manifest["packageName"], assets.PACKAGE_NAME)
        self.assertEqual(manifest["actions"], ["compile", "run"])
        self.assertEqual(manifest["commands"], {})
        self.assertEqual(manifest["driver"], {"file": assets.DRIVER_NAME, "kind": "pie"})
        self.assertEqual(len(manifest["nativeFiles"]), 8)
        for abi in assets.ABIS:
            rows = [row for row in manifest["nativeFiles"] if row["abi"] == abi]
            self.assertEqual({row["file"] for row in rows}, {
                "libqfli_java.so", "libqfli_javac.so", "libjvm.so", assets.DRIVER_NAME,
            })
            self.assertEqual(next(row for row in rows if row["file"] == assets.DRIVER_NAME)["kind"], "pie")
            for name, original in self.native_bytes[abi].items():
                self.assertEqual((self.output / "jniLibs" / abi / name).read_bytes(), original)
            self.assertEqual((self.output / "jniLibs" / abi / assets.DRIVER_NAME).read_bytes(),
                             self.drivers[abi])
            self.assertEqual((assets_root / f"jdk-{abi}.zip").read_bytes(), self.archives[abi])
            self.assertEqual(assets.sha256_file(self.root / "native/build/android/jniLibs"
                                                 / abi / "libqfli_java.so"),
                             next(row for row in rows if row["file"] == "libqfli_java.so")["sha256"])
        capabilities = (assets_root / "capabilities.json").read_bytes()
        self.assertFalse(capabilities.endswith(b"\n"))
        self.assertEqual(capabilities, self.core_capability_bytes)
        self.assertEqual(manifest["capabilities"], json.loads(self.core_capability_bytes))
        self.assertEqual(manifest["languages"], manifest["capabilities"]["languages"])
        self.assertEqual(report["capabilitiesSha256"], self.core_digest_bytes.decode("ascii"))
        self.assertEqual(hashlib.sha256(capabilities).hexdigest().encode("ascii"),
                         self.core_digest_bytes)
        self.assertEqual(self.capabilities_input.read_bytes(), self.original_input)
        self.assertEqual(self.capabilities_output.read_bytes(), self.core_capability_bytes)
        self.assertEqual(self.capabilities_digest.read_bytes(), self.core_digest_bytes)
        self.assertEqual(report["abis"], list(assets.ABIS))
        self.assertEqual(report["manifestSha256"], hashlib.sha256(manifest_bytes).hexdigest())
        self.assertEqual(report["nativeSource"], {
            "runId": RUN_ID, "commit": COMMIT, "runUrl": RUN_URL,
        })

        expected_native = []
        expected_archives = []
        expected_files = [{
            "abi": "common", "path": "qfli-toolchain.jar", "size": len(_helper_jar()),
            "sha256": hashlib.sha256(_helper_jar()).hexdigest(),
            "source": {"assetPath": "qfli-toolchain/qfli-toolchain.jar"},
        }]
        expected_links = []
        for abi in ("arm64-v8a", "x86_64"):
            for name, body in {**self.native_bytes[abi],
                               "libqfli_toolchain.so": self.drivers[abi]}.items():
                expected_native.append({
                    "abi": abi, "file": name, "kind": "shared" if name == "libjvm.so" else "pie",
                    "size": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                })
            expected_archives.append({
                "abi": abi, "id": f"jdk-{abi}", "assetPath": f"qfli-toolchain/jdk-{abi}.zip",
                "size": len(self.archives[abi]),
                "sha256": hashlib.sha256(self.archives[abi]).hexdigest(),
            })
            for name, body in self.archive_entries[abi].items():
                expected_files.append({
                    "abi": abi, "path": f"jdk/{name}", "size": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "source": {"archive": f"jdk-{abi}", "entry": name},
                })
            for name, target in (("bin/java", "libqfli_java.so"),
                                 ("bin/javac", "libqfli_javac.so"),
                                 ("lib/server/libjvm.so", "libjvm.so")):
                expected_links.append({"abi": abi, "path": f"jdk/{name}", "nativeFile": target})
            # Source provenance remains product-only after destination generation.
            self.assertEqual({path.name for path in (self.root / "native/build/android/jniLibs" / abi).iterdir()},
                             {"libqfli_java.so", "libqfli_javac.so", "libjvm.so"})
        expected = {
            "schema": 1, "platform": "android", "packageName": "com.azurekiln.qfli.java.toolchain",
            "languages": ["java"], "toolchainVersion": "17.0.20",
            "capabilities": json.loads(self.core_capability_bytes), "actions": ["compile", "run"],
            "commands": {}, "driver": {"file": "libqfli_toolchain.so", "kind": "pie"},
            "nativeFiles": sorted(expected_native, key=lambda row: (row["abi"], row["file"])),
            "assets": {
                "version": "jdk-17.0.20-r1",
                "archives": sorted(expected_archives, key=lambda row: row["id"]),
                "files": sorted(expected_files, key=lambda row: (row["abi"], row["path"])),
                "links": sorted(expected_links, key=lambda row: (row["abi"], row["path"], row["nativeFile"])),
            },
            "limits": {
                "argvBytes": 16384, "argvCount": 64, "artifactBytes": 33554432,
                "artifactFiles": 64, "assetBytes": 2147483648, "assetFiles": 100000,
                "eventLineBytes": 65536, "retainedOutputBytes": 131072,
                "stdinBytes": 1048576, "timeoutMs": 120000,
            },
        }
        expected_bytes = json.dumps(expected, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode("utf-8")
        self.assertEqual(manifest_bytes, expected_bytes)
        self.assertEqual({path.relative_to(assets_root).as_posix() for path in assets_root.rglob("*")
                          if path.is_file()},
                         {"manifest.json", "capabilities.json", "qfli-toolchain.jar",
                          "jdk-arm64-v8a.zip", "jdk-x86_64.zip"})
        self.assertFalse(any(path.is_symlink() for path in self.output.rglob("*")))
        self.assertEqual(self.prepare(), report)

    def test_rejects_extra_product_jni_library_in_staged_directory(self) -> None:
        (self.root / "native/build/android/jniLibs/arm64-v8a/libextra.so").write_bytes(
            _shared("arm64-v8a"))
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_native_hash_mismatch(self) -> None:
        self.records[0]["files"]["native/build/android/jniLibs/arm64-v8a/libjvm.so"] = "0" * 64
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_cross_abi_driver(self) -> None:
        wrong = self.driver_dir / "arm64-v8a" / assets.DRIVER_NAME
        wrong.write_bytes(_pie("x86_64"))
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_each_abi_inventory_reports_its_own_jdk_entry_digests(self) -> None:
        # Frozen design: one verified staged runtime per ABI, so the manifest
        # must report each ABI's own archive entries. Equality between ABIs is
        # not asserted: the peer unit froze per-ABI identity, and the production
        # code compares each ABI only against its own native record
        # (`ci_java_toolchain_assets.py:_verify_native_record`).
        self.prepare()
        manifest = json.loads((self.output / "assets/qfli-toolchain/manifest.json").read_bytes())
        archives = {row["abi"]: row for row in manifest["assets"]["archives"]}
        self.assertEqual(set(archives), set(assets.ABIS))
        for abi in assets.ABIS:
            entries = {row["path"]: (row["size"], row["sha256"])
                       for row in manifest["assets"]["files"]
                       if row.get("source", {}).get("archive") == archives[abi]["id"]}
            # Every archive entry reaches this ABI's file inventory exactly once.
            self.assertEqual(set(entries), {f"jdk/{name}" for name in self.archive_entries[abi]})
            for destination, (size, digest) in entries.items():
                with self.subTest(abi=abi, entry=destination):
                    body = self.archive_entries[abi][destination[len("jdk/"):]]
                    self.assertEqual(digest, assets.sha256_bytes(body))
                    self.assertEqual(size, len(body))

    def test_both_abis_package_a_real_pie_driver_and_pie_runtime_launchers(self) -> None:
        # The driver is a generated PIE in each ABI, the JDK launchers are PIE,
        # and each ABI's runtime libraries come from verified native bytes.
        self.prepare()
        manifest = json.loads((self.output / "assets/qfli-toolchain/manifest.json").read_bytes())
        self.assertEqual(manifest["driver"], {"file": assets.DRIVER_NAME, "kind": "pie"})
        by_abi = {abi: {} for abi in assets.ABIS}
        for row in manifest["nativeFiles"]:
            by_abi[row["abi"]][row["file"]] = row
        self.assertEqual(set(by_abi), set(assets.ABIS))
        for abi in assets.ABIS:
            with self.subTest(abi=abi):
                rows = by_abi[abi]
                self.assertEqual(rows[assets.DRIVER_NAME]["kind"], "pie")
                self.assertEqual(rows["libqfli_java.so"]["kind"], "pie")
                self.assertEqual(rows["libqfli_javac.so"]["kind"], "pie")
                self.assertEqual(rows["libjvm.so"]["kind"], "shared")
                staged = self.output / "jniLibs" / abi
                for name, row in rows.items():
                    self.assertEqual(assets.sha256_file(staged / name), row["sha256"])
                    self.assertEqual((staged / name).stat().st_size, row["size"])
                self.assertEqual(assets.inspect_elf_file(staged / assets.DRIVER_NAME, abi), "pie")
                for name in ("libqfli_java.so", "libqfli_javac.so"):
                    self.assertEqual(assets.inspect_elf_file(staged / name, abi), "pie")
                for name in ("libqfli_java.so", "libqfli_javac.so", "libjvm.so"):
                    self.assertEqual(assets.sha256_bytes(self.native_bytes[abi][name]),
                                     rows[name]["sha256"])

    def test_each_abi_archive_container_bytes_are_distinct(self) -> None:
        # The archives are separate ZIP files whose layout identity embeds the
        # ABI (`android-<abi>-<digest>`), so the container digests must differ.
        # This is container identity, not a claim about member data equality.
        self.prepare()
        manifest = json.loads((self.output / "assets/qfli-toolchain/manifest.json").read_bytes())
        archives = {row["abi"]: row for row in manifest["assets"]["archives"]}
        self.assertEqual(len({row["id"] for row in archives.values()}), len(assets.ABIS))
        self.assertNotEqual(archives["arm64-v8a"]["sha256"], archives["x86_64"]["sha256"])
        for abi in assets.ABIS:
            with self.subTest(abi=abi):
                self.assertEqual(archives[abi]["id"], f"jdk-{abi}")
                self.assertEqual(archives[abi]["assetPath"], f"qfli-toolchain/jdk-{abi}.zip")
                staged = self.output / "assets" / archives[abi]["assetPath"]
                self.assertEqual(assets.sha256_file(staged), archives[abi]["sha256"])
                self.assertEqual(staged.stat().st_size, archives[abi]["size"])

    def test_rejects_cross_run_native_provenance(self) -> None:
        self.records[1]["run_id"] += 1
        self.records[1]["run_url"] = f"https://github.com/azurekiln/qflistudio-java/actions/runs/{RUN_ID + 1}"
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_unsafe_zip_traversal(self) -> None:
        archive_path = self.root / "native/build/android/assets/jdk-arm64-v8a.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("../escape", b"unsafe")
        self.records[0]["files"]["native/build/android/assets/jdk-arm64-v8a.zip"] = \
            assets.sha256_file(archive_path)
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_zip_symbolic_link(self) -> None:
        archive_path = self.root / "native/build/android/assets/jdk-arm64-v8a.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            entry = zipfile.ZipInfo("lib/link.so")
            entry.create_system = 3
            entry.external_attr = (0o120777 << 16)
            archive.writestr(entry, b"libjvm.so")
        self.records[0]["files"]["native/build/android/assets/jdk-arm64-v8a.zip"] = \
            assets.sha256_file(archive_path)
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_elf_hidden_in_data_archive(self) -> None:
        archive_path = self.root / "native/build/android/assets/jdk-arm64-v8a.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_STORED) as archive:
            layout = {"version": 1, "id": "android-arm64-v8a-" + "a" * 64, "libraries": []}
            archive.writestr("layout.json", assets.canonical_json_bytes(layout))
            archive.writestr("lib/modules", _pie("arm64-v8a"))
            archive.writestr("release", b"release")
            archive.writestr("legal/NOTICE", b"notice")
        self.records[0]["files"]["native/build/android/assets/jdk-arm64-v8a.zip"] = \
            assets.sha256_file(archive_path)
        (self.root / "native/build/android/assets/jdk-arm64-v8a.json").write_bytes(
            assets.canonical_json_bytes(layout))
        self.records[0]["files"]["native/build/android/assets/jdk-arm64-v8a.json"] = \
            assets.sha256_file(self.root / "native/build/android/assets/jdk-arm64-v8a.json")
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_rejects_stale_and_unowned_output_files(self) -> None:
        stale = self.output / "assets/qfli-toolchain/foreign.bin"
        stale.parent.mkdir(parents=True, exist_ok=True)
        stale.write_bytes(b"stale")
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()
        self.assertEqual(stale.read_bytes(), b"stale")

    def test_rejects_archive_hash_change_after_provenance_creation(self) -> None:
        archive = self.root / "native/build/android/assets/jdk-x86_64.zip"
        archive.write_bytes(archive.read_bytes() + b"tamper")
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_both_abi_runtime_hash_and_machine_mismatch_fail_before_outputs(self) -> None:
        for abi in ("arm64-v8a", "x86_64"):
            with self.subTest(abi=abi):
                relative = f"native/build/android/jniLibs/{abi}/libjvm.so"
                path = self.root / relative
                original = path.read_bytes()
                path.write_bytes(original + b"tamper")
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
                other = "x86_64" if abi == "arm64-v8a" else "arm64-v8a"
                path.write_bytes(_shared(other))
                self.refresh_hash(abi, relative)
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
                path.write_bytes(original)
                self.refresh_hash(abi, relative)
        self.assertFalse((self.output / "assets").exists())

    def test_generated_driver_cannot_enter_verified_product_input(self) -> None:
        for abi in ("arm64-v8a", "x86_64"):
            path = self.root / "native/build/android/jniLibs" / abi / assets.DRIVER_NAME
            path.write_bytes(self.drivers[abi])
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_missing_duplicate_or_foreign_abi_records_are_rejected(self) -> None:
        good = copy.deepcopy(self.records)
        for records in (good[:1], [good[0], good[0]], good + [good[0]],
                        [{**good[0], "abi": "armeabi-v7a"}, good[1]]):
            with self.subTest(records=records):
                self.records = records
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
        self.records = good

    def test_native_report_directory_and_app_provenance_match_restore_interface(self) -> None:
        reports = self.root / assets.DEFAULT_PROVENANCE
        reports.mkdir(parents=True)
        for record in self.records:
            report = reports / f"native-android-{record['abi']}.json"
            report.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(assets._read_provenance_records(self.root, assets.DEFAULT_PROVENANCE),
                         self.records)
        application = reports.parent / "provenance.json"
        application.write_text(json.dumps({"native_inputs": self.records}), encoding="utf-8")
        self.assertEqual(assets._read_provenance_records(self.root, application), self.records)

    def test_zip_duplicate_prefix_conflict_and_local_header_corruption_are_rejected(self) -> None:
        original = list(self.archive_entries["arm64-v8a"].items())
        cases = (
            original + [("release", b"duplicate")],
            original + [("lib", b"file conflicts with lib/modules")],
            original + [("empty//file", b"bad path")],
            original + [("C:/escape", b"drive")],
            original + [("lib\\escape", b"backslash")],
            original + [("lib/\x7f", b"control")],
        )
        for entries in cases:
            with self.subTest(last=entries[-1][0]):
                self.replace_archive(entries)
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
        path = self.replace_archive(original)
        content = bytearray(path.read_bytes())
        content[30] ^= 1  # Local name differs from the central-directory name.
        path.write_bytes(content)
        self.refresh_hash("arm64-v8a", "native/build/android/assets/jdk-arm64-v8a.zip")
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()

    def test_zip_encryption_flags_crc_and_trailing_bytes_are_rejected(self) -> None:
        original = list(self.archive_entries["arm64-v8a"].items())
        for corruption in ("encrypted", "crc", "trailing", "size"):
            with self.subTest(corruption=corruption):
                path = self.replace_archive(original)
                content = bytearray(path.read_bytes())
                central = content.index(b"PK\x01\x02")
                if corruption == "encrypted":
                    struct.pack_into("<H", content, 6, 1)
                    struct.pack_into("<H", content, central + 8, 1)
                elif corruption == "crc":
                    struct.pack_into("<I", content, 14, 0)
                    struct.pack_into("<I", content, central + 16, 0)
                elif corruption == "size":
                    struct.pack_into("<I", content, 22, 0x7fffffff)
                    struct.pack_into("<I", content, central + 24, 0x7fffffff)
                else:
                    content.extend(b"unlisted")
                path.write_bytes(content)
                self.refresh_hash("arm64-v8a", "native/build/android/assets/jdk-arm64-v8a.zip")
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()

    def test_jdk_layout_requires_matching_abi_and_exact_link_target(self) -> None:
        layout_path = self.root / "native/build/android/assets/jdk-arm64-v8a.json"
        for mutation in ("abi", "target", "duplicate", "data-collision", "bin-collision"):
            with self.subTest(mutation=mutation):
                layout = copy.deepcopy(self.layouts["arm64-v8a"])
                if mutation == "abi":
                    layout["id"] = "android-x86_64-" + "a" * 64
                elif mutation == "target":
                    layout["libraries"][0]["library"] = "libmissing.so"
                elif mutation == "duplicate":
                    layout["libraries"].append(copy.deepcopy(layout["libraries"][0]))
                elif mutation == "data-collision":
                    layout["libraries"][0]["path"] = "lib/modules"
                else:
                    layout["libraries"][0]["path"] = "bin/java"
                entries = dict(self.archive_entries["arm64-v8a"])
                entries["layout.json"] = json.dumps(layout).encode()
                self.replace_archive(entries.items())
                layout_path.write_bytes(entries["layout.json"])
                self.refresh_hash("arm64-v8a", "native/build/android/assets/jdk-arm64-v8a.json")
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()

    def test_common_plus_each_abi_destination_collisions_are_rejected(self) -> None:
        same = [{"abi": "arm64-v8a", "path": "jdk/lib/modules"},
                {"abi": "x86_64", "path": "jdk/lib/modules"}]
        assets._check_path_collisions(same, [])
        for common_path in ("jdk/lib/modules", "jdk/lib", "jdk/lib/modules/nested"):
            with self.subTest(common=common_path):
                with self.assertRaises(assets.AssetPreparationError):
                    assets._check_path_collisions(same + [{"abi": "common", "path": common_path}], [])
        with self.assertRaises(assets.AssetPreparationError):
            assets._check_path_collisions(same, [{"abi": "arm64-v8a", "path": "jdk/lib/modules"}])

    def test_driver_must_be_real_pie_not_renamed_shared_or_misaligned(self) -> None:
        driver = self.driver_dir / "arm64-v8a" / assets.DRIVER_NAME
        bad_load = bytearray(_pie("arm64-v8a"))
        struct.pack_into("<Q", bad_load, 112, 4096)
        for image in (_shared("arm64-v8a"), bytes(bad_load), b"not ELF"):
            with self.subTest(image=image[:8]):
                driver.write_bytes(image)
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()

    def test_limits_are_enforced_before_writing_outputs(self) -> None:
        for limit, value in (("MAX_NATIVE_FILES", 7), ("MAX_ASSET_LINKS", 5),
                             ("MAX_ASSET_FILES", 8), ("MAX_ASSET_BYTES", 32),
                             ("MAX_MANIFEST_BYTES", 16), ("MAX_ZIP_ENTRIES", 3)):
            with self.subTest(limit=limit), mock.patch.object(assets, limit, value):
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
        self.assertFalse((self.output / "assets").exists())

    def test_input_and_output_symlinks_are_rejected(self) -> None:
        source = self.root / "native/build/android/jniLibs/arm64-v8a/libjvm.so"
        moved = source.with_name("original.bin")
        source.rename(moved)
        source.symlink_to(moved)
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()
        source.unlink()
        moved.rename(source)
        outside = self.root / "outside"
        outside.mkdir()
        (self.output / "assets").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(assets.AssetPreparationError):
            self.prepare()
        self.assertEqual(list(outside.iterdir()), [])

    def test_prepare_and_compile_refuse_non_actions_invocation(self) -> None:
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "false"}):
            with self.assertRaises(RuntimeError):
                assets.require_github_actions()
            with self.assertRaises(RuntimeError):
                assets.compile_helper_jar(root=self.root)

    def test_elf_byte_and_file_inspection_share_pie_and_shared_contract(self) -> None:
        for abi in assets.ABIS:
            with self.subTest(abi=abi):
                pie = _pie(abi)
                shared = _shared(abi)
                pie_path = self.root / f"{abi}-driver.elf"
                shared_path = self.root / f"{abi}-shared.elf"
                pie_path.write_bytes(pie)
                shared_path.write_bytes(shared)
                self.assertEqual(assets.inspect_elf(pie, abi), "pie")
                self.assertEqual(assets.inspect_elf_file(pie_path, abi), "pie")
                self.assertEqual(assets.inspect_elf(shared, abi), "shared")
                self.assertEqual(assets.inspect_elf_file(shared_path, abi), "shared")
                other = "x86_64" if abi == "arm64-v8a" else "arm64-v8a"
                with self.assertRaises(assets.AssetPreparationError):
                    assets.inspect_elf(pie, other)
                wrong_arch = self.root / f"{abi}-wrong-arch.elf"
                mismatch = bytearray(pie)
                struct.pack_into("<H", mismatch, 18, assets.MACHINE[other])
                wrong_arch.write_bytes(mismatch)
                with self.assertRaises(assets.AssetPreparationError):
                    assets.inspect_elf_file(wrong_arch, abi)
                interpreter = b"/system/bin/linker64\x00"
                self.assertEqual(pie[200:200 + len(interpreter)], interpreter)
                entry = struct.unpack_from("<Q", pie, 24)[0]
                load_start = struct.unpack_from("<Q", pie, 64 + 16)[0]
                load_size = struct.unpack_from("<Q", pie, 64 + 40)[0]
                self.assertGreaterEqual(entry, load_start)
                self.assertLess(entry, load_start + load_size)
                bad_entry = bytearray(pie)
                struct.pack_into("<Q", bad_entry, 24, load_start + load_size)
                with self.assertRaises(assets.AssetPreparationError):
                    assets.inspect_elf(bytes(bad_entry), abi)
                broken = bytearray(pie)
                broken[200:200 + len(interpreter)] = b"/system/bin/linker64\\x00"
                pie_path.write_bytes(broken)
                with self.assertRaises(assets.AssetPreparationError):
                    assets.inspect_elf(bytes(broken), abi)
                with self.assertRaises(assets.AssetPreparationError):
                    assets.inspect_elf_file(pie_path, abi)

    def test_actual_core_a45_engine_tokens_preserve_identity_and_staged_bytes(self) -> None:
        # Frozen Next 67b384e0be946af43796852ceb920f15ee0b5c42, implement.md section 9.
        marker = b'"openjdk-17.0.20"'
        self.assertEqual(self.original_input.count(marker), 2)
        cases = (
            ("first-visible", b'"!"', "!"),
            ("escaped-first-visible", br'"\u0021"', "!"),
            ("last-visible", b'"~"', "~"),
            ("slash", b'"/"', "/"),
            ("escaped-slash", br'"\/"', "/"),
            ("unicode-slash", br'"\u002f"', "/"),
            ("backslash", br'"\\"', "\\"),
            ("quote", br'"\""', '"'),
            ("colon", b'":"', ":"),
            ("path-spelling", b'"../x"', "../x"),
            ("uppercase", b'"A"', "A"),
            ("lowercase", b'"a"', "a"),
            ("percent-uppercase", b'"%2F"', "%2F"),
            ("percent-lowercase", b'"%2f"', "%2f"),
            ("literal-64", b'"' + b"A" * 64 + b'"', "A" * 64),
            ("quotes-64", b'"' + br'\"' * 64 + b'"', '"' * 64),
            ("backslashes-64", b'"' + br'\\' * 64 + b'"', "\\" * 64),
            ("unicode-64", b'"' + br"\u0021" * 64 + b'"', "!" * 64),
        )
        outputs_by_engine = {}
        for name, wire, expected in cases:
            with self.subTest(name=name):
                raw = b" \n\t" + self.original_input.replace(marker, wire) + b"\r\n"
                self.capabilities_input.write_bytes(raw)
                generate_and_check_capability_outputs(
                    self.capabilities_input, self.capabilities_output, self.capabilities_digest,
                )
                body, digest, document = assets.load_capability_outputs(
                    self.capabilities_output, self.capabilities_digest,
                )
                self.assertEqual(self.capabilities_input.read_bytes(), raw)
                self.assertFalse(body.endswith(b"\n"))
                self.assertEqual(len(self.capabilities_digest.read_bytes()), 64)
                self.assertEqual(hashlib.sha256(body).hexdigest(), digest)
                self.assertEqual(self.capabilities_digest.read_bytes(), digest.encode("ascii"))
                self.assertEqual(
                    [action["engine"] for action in document["platforms"]["android"]["actions"]],
                    [expected, expected],
                )
                pair = (body, digest)
                self.assertEqual(outputs_by_engine.setdefault(expected, pair), pair)
                report = self.prepare()
                staged = self.output / "assets/qfli-toolchain"
                self.assertEqual((staged / "capabilities.json").read_bytes(), body)
                self.assertEqual(json.loads((staged / "manifest.json").read_bytes())["capabilities"],
                                 document)
                self.assertEqual(report["capabilitiesSha256"], digest)
                self.assertEqual(self.capabilities_input.read_bytes(), raw)
        self.assertEqual(len({digest for _body, digest in outputs_by_engine.values()}),
                         len(outputs_by_engine))

    def test_actual_core_a45_invalid_engines_cannot_consume_a_stale_pair(self) -> None:
        marker = b'"openjdk-17.0.20"'
        self.assertEqual(self.original_input.count(marker), 2)
        cases = (
            ("empty", b'""'),
            ("space", b'" "'),
            ("leading-space", b'" leading"'),
            ("trailing-space", b'"trailing "'),
            ("embedded-space", b'"a b"'),
            ("nul", br'"\u0000"'),
            ("tab", br'"a\tb"'),
            ("cr", br'"\r"'),
            ("trailing-lf", br'"valid\n"'),
            ("del", br'"\u007f"'),
            ("non-ascii-control", br'"\u0080"'),
            ("escaped-non-ascii", br'"\u00e9"'),
            ("literal-non-ascii", '"中"'.encode("utf-8")),
            ("literal-65", b'"' + b"x" * 65 + b'"'),
            ("escaped-65", b'"' + br"\u0021" * 65 + b'"'),
            ("null", b"null"),
            ("number", b"1"),
            ("boolean", b"true"),
            ("array", b"[]"),
            ("object", b"{}"),
        )
        for name, wire in cases:
            with self.subTest(name=name):
                raw = b"\n\t" + self.original_input.replace(marker, wire) + b"\r\n"
                self.capabilities_input.write_bytes(raw)
                with self.assertRaises(subprocess.CalledProcessError):
                    generate_and_check_capability_outputs(
                        self.capabilities_input, self.capabilities_output, self.capabilities_digest,
                    )
                    self.prepare()
                self.assertNotEqual(run_core_producer(
                    self.capabilities_input, self.capabilities_output,
                    self.capabilities_digest, check=True,
                ).returncode, 0)
                self.assertEqual(self.capabilities_input.read_bytes(), raw)
                self.assertEqual(self.capabilities_output.read_bytes(), self.core_capability_bytes)
                self.assertEqual(self.capabilities_digest.read_bytes(), self.core_digest_bytes)
                self.assertFalse((self.output / "assets").exists())

    def test_pair_loader_preserves_actual_core_bytes_digest_and_projection(self) -> None:
        body, digest, document = assets.load_capability_outputs(
            self.capabilities_output, self.capabilities_digest,
        )
        self.assertEqual(body, self.core_capability_bytes)
        self.assertEqual(digest.encode("ascii"), self.core_digest_bytes)
        self.assertEqual(document, json.loads(body))
        self.assertFalse(body.endswith(b"\n"))
        self.assertFalse(self.core_digest_bytes.endswith(b"\n"))

    def test_missing_pair_member_fails_before_staging_without_fallback(self) -> None:
        for path in (self.capabilities_output, self.capabilities_digest):
            with self.subTest(path=path.name):
                saved = path.with_suffix(".saved")
                path.rename(saved)
                try:
                    with self.assertRaises(assets.AssetPreparationError):
                        self.prepare()
                    self.assertFalse((self.output / "assets").exists())
                    self.assertEqual(self.capabilities_input.read_bytes(), self.original_input)
                finally:
                    saved.rename(path)

    def test_corrupt_pair_and_nonexact_digest_fail_before_staging(self) -> None:
        valid_body, valid_digest = self.core_capability_bytes, self.core_digest_bytes
        cases = (
            (valid_body, b""),
            (valid_body, valid_digest + b"\n"),
            (valid_body, valid_digest + b"\r\n"),
            (valid_body, b" " + valid_digest),
            (valid_body, valid_digest.upper()),
            (valid_body, b"0" * 64),
            (valid_body, b"g" * 64),
            (valid_body, b"\xff" * 64),
            (valid_body + b" ", valid_digest),
            (valid_body + b"\n", hashlib.sha256(valid_body + b"\n").hexdigest().encode("ascii")),
            (b"not JSON", hashlib.sha256(b"not JSON").hexdigest().encode("ascii")),
            (b"\xff", hashlib.sha256(b"\xff").hexdigest().encode("ascii")),
        )
        for body, digest in cases:
            with self.subTest(body=body[-8:], digest=digest[:8]):
                self.capabilities_output.write_bytes(body)
                self.capabilities_digest.write_bytes(digest)
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
                self.assertFalse((self.output / "assets").exists())
        self.assertEqual(self.capabilities_input.read_bytes(), self.original_input)

    def test_pair_requires_regular_files_and_unlinked_ancestors(self) -> None:
        for path in (self.capabilities_output, self.capabilities_digest):
            saved = path.with_suffix(".saved")
            path.rename(saved)
            try:
                path.mkdir()
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
                path.rmdir()
                path.symlink_to(saved)
                with self.assertRaises(assets.AssetPreparationError):
                    self.prepare()
                path.unlink()
                if hasattr(os, "mkfifo"):
                    os.mkfifo(path)
                    with self.assertRaises(assets.AssetPreparationError):
                        self.prepare()
                    path.unlink()
            finally:
                if path.exists() or path.is_symlink():
                    if path.is_dir() and not path.is_symlink():
                        path.rmdir()
                    else:
                        path.unlink()
                saved.rename(path)
        linked = self.root / "linked-core"
        linked.symlink_to(self.capabilities_output.parent, target_is_directory=True)
        for output in (
            linked / self.capabilities_output.name,
            linked / ".." / self.capabilities_output.parent.name / self.capabilities_output.name,
        ):
            with self.subTest(output=output), self.assertRaises(assets.AssetPreparationError):
                assets.load_capability_outputs(output, self.capabilities_digest)
        self.assertFalse((self.output / "assets").exists())

    def test_core_rejects_untouched_raw_duplicate_and_numeric_lexemes(self) -> None:
        # These are boundary wiring checks, not a second capability grammar suite.
        source = self.original_input
        cases = [("decoded-duplicate", source.replace(
            b'"schema":1', b'"schema":1,"\\u0073chema":1', 1,
        ))]
        for field in (b"schema", b"revision"):
            marker = b'"' + field + b'":1'
            self.assertEqual(source.count(marker), 1)
            for number in (b"1.0", b"1e0"):
                cases.append(((field + number).decode("ascii"), source.replace(
                    marker, b'"' + field + b'":' + number, 1,
                )))
        for name, original in cases:
            with self.subTest(name=name):
                directory = self.root / name
                directory.mkdir()
                input_path = directory / "input.json"
                output_path = directory / "output.json"
                digest_path = directory / "digest.sha256"
                input_path.write_bytes(original)
                result = run_core_producer(input_path, output_path, digest_path)
                self.assertNotEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
                self.assertNotEqual(run_core_producer(
                    input_path, output_path, digest_path, check=True,
                ).returncode, 0)
                self.assertFalse(output_path.exists())
                self.assertFalse(digest_path.exists())
                self.assertEqual(input_path.read_bytes(), original)

    def test_failed_real_generation_does_not_consume_even_an_existing_pair(self) -> None:
        original = self.original_input.replace(b'"schema":1', b'"schema":1e0', 1)
        self.assertNotEqual(original, self.original_input)
        self.capabilities_input.write_bytes(original)
        # Existing valid outputs must not make a failed producer sequence pass.
        with self.assertRaises(subprocess.CalledProcessError):
            generate_and_check_capability_outputs(
                self.capabilities_input, self.capabilities_output, self.capabilities_digest,
            )
            self.prepare()
        self.assertFalse((self.output / "assets").exists())
        self.assertEqual(self.capabilities_output.read_bytes(), self.core_capability_bytes)
        self.assertEqual(self.capabilities_digest.read_bytes(), self.core_digest_bytes)
        self.assertEqual(self.capabilities_input.read_bytes(), original)

    def test_failed_real_check_does_not_consume_or_repair_drift(self) -> None:
        for path, corrupted in (
            (self.capabilities_output, self.core_capability_bytes + b" "),
            (self.capabilities_digest, self.core_digest_bytes + b"\n"),
        ):
            with self.subTest(path=path.name):
                generate_and_check_capability_outputs(
                    self.capabilities_input, self.capabilities_output, self.capabilities_digest,
                )
                path.write_bytes(corrupted)
                with self.assertRaises(subprocess.CalledProcessError):
                    run_core_producer(
                        self.capabilities_input, self.capabilities_output,
                        self.capabilities_digest, check=True,
                    ).check_returncode()
                    self.prepare()
                self.assertEqual(path.read_bytes(), corrupted)
                self.assertFalse((self.output / "assets").exists())
                self.assertEqual(self.capabilities_input.read_bytes(), self.original_input)

    def test_large_whitespace_input_reaches_real_core_without_python_normalization(self) -> None:
        original = b" " * (17 * 1024) + self.original_input + b"\n\t"
        self.capabilities_input.write_bytes(original)
        generate_and_check_capability_outputs(
            self.capabilities_input, self.capabilities_output, self.capabilities_digest,
        )
        self.assertEqual(self.capabilities_input.read_bytes(), original)
        self.assertEqual(self.capabilities_output.read_bytes(), self.core_capability_bytes)
        self.assertEqual(self.capabilities_digest.read_bytes(), self.core_digest_bytes)
        report = self.prepare()
        self.assertEqual((self.output / "assets/qfli-toolchain/capabilities.json").read_bytes(),
                         self.core_capability_bytes)
        self.assertEqual(report["capabilitiesSha256"].encode("ascii"), self.core_digest_bytes)
        self.assertEqual(self.capabilities_input.read_bytes(), original)

    def test_prepare_cli_requires_both_output_paths_before_other_work(self) -> None:
        base = [sys.executable, str(REPOSITORY / "tools/ci_java_toolchain_assets.py"),
                "prepare", "--root", str(self.root)]
        for flags, missing in (
            ([], "--capabilities-output"),
            (["--capabilities-output", str(self.capabilities_output)], "--capabilities-digest"),
            (["--capabilities-digest", str(self.capabilities_digest)], "--capabilities-output"),
        ):
            with self.subTest(missing=missing):
                result = subprocess.run(base + flags, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 2)
                self.assertIn(missing.encode("ascii"), result.stderr)
        self.assertFalse((self.output / "assets").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
