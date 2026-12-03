#!/usr/bin/env python3
"""Hosted adversarial tests for Java toolchain asset preparation.

Run only as part of the GitHub Actions validation workflow. Fixtures use small
synthetic ELF/ZIP inputs and never invoke native binaries or download artifacts.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
from pathlib import Path
import struct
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


# Normative primitive fixtures transcribed from qflistudio-next, not the producer.
# Commit: 2ceb001003b4185b01544242116bb7fb0d07e1e4
# Blob: e08296014837f5095f462db3e62af126d8a6bb85
# Path: .trellis/tasks/12-02-cross-app-toolchains/research/capability-canonical-vectors.json
# These inputs test canonicalization primitives, not the full capability schema.
CANONICAL_VALID_VECTORS = (
    (
        "escape-spelling",
        rb'{"s":"\"\\\/\b\t\n\f\r\u0001\u001f"}',
        35,
        "7b2273223a225c225c5c2f5c625c745c6e5c665c725c75303030315c7530303166227d",
        "56b4b7ebd1f5728c1b15db55fc5817aea601450711bb434a11a57c60af0f17d6",
    ),
    (
        "literal-unicode",
        rb'{"s":"\u00e9\u4e2d\u0065\u0301\u2028\u2029\ud83d\ude00\u007f"}',
        27,
        "7b2273223a22c3a9e4b8ad65cc81e280a8e280a9f09f98807f227d",
        "ee5ca9709ee6f94566ac103a2c469f1223458cb9463d027e4a5ea39ba78ec106",
    ),
    (
        "code-point-key-order",
        rb'{"\ud800\udc00":"supplementary","\ue000":"bmp","a":"ascii"}',
        48,
        "7b2261223a226173636969222c22ee8080223a22626d70222c22f0908080223a22737570706c656d656e74617279227d",
        "144a1806534e5d25e81ad0b41219da80b94a75a737eb6b43658f489a26861d24",
    ),
    (
        "recursive-order-and-array",
        rb'{"z":[{"b":2,"a":1},"e\u0301","\u00e9"],"a":true}',
        41,
        "7b2261223a747275652c227a223a5b7b2261223a312c2262223a327d2c2265cc81222c22c3a9225d7d",
        "37a073eae0b076a8b80773178f658e64709ce6d9bdf5c18bfef2d85889386ad8",
    ),
)
CANONICAL_REJECT_VECTORS = (
    ("nul-value", rb'{"s":"\u0000"}'),
    ("nul-key", rb'{"\u0000":"x"}'),
    ("lone-high-surrogate", rb'{"s":"\ud800"}'),
    ("lone-low-surrogate", rb'{"s":"\udc00"}'),
    ("decoded-duplicate", rb'{"a":1,"\u0061":2}'),
    ("fraction-token", rb'{"n":1.0}'),
    ("exponent-token", rb'{"n":1e0}'),
)


class CapabilityCanonicalVectorTests(unittest.TestCase):
    def test_frozen_primitive_bytes_lengths_and_digests(self) -> None:
        for name, source, length, expected_hex, expected_sha256 in CANONICAL_VALID_VECTORS:
            with self.subTest(vector=name):
                decoded = assets.parse_contract_json(source)
                actual = assets.canonical_json_bytes(decoded)
                expected = bytes.fromhex(expected_hex)
                self.assertEqual(actual, expected)
                self.assertEqual(len(actual), length)
                self.assertEqual(hashlib.sha256(actual).hexdigest(), expected_sha256)
                self.assertFalse(actual.startswith(b"\xef\xbb\xbf"))
                self.assertFalse(actual.endswith(b"\n"))

    def test_frozen_primitive_rejections(self) -> None:
        for name, source in CANONICAL_REJECT_VECTORS:
            with self.subTest(vector=name), self.assertRaises(assets.AssetPreparationError):
                assets.canonical_json_bytes(assets.parse_contract_json(source))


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


def _capabilities_bytes() -> bytes:
    value = {
        "schema": 1,
        "protocol": assets.PROTOCOL,
        "revision": 1,
        "language": "java",
        "languages": ["java"],
        "platforms": {
            "android": {
                "actions": [
                    {"action": "compile", "engine": "openjdk-17.0.20",
                     "inputs": ["source"], "languages": ["java"],
                     "mode": "artifact", "outputs": ["java-class"],
                     "acceptedExtensions": [".java"], "stdinPolicy": "none"},
                    {"action": "run", "engine": "openjdk-17.0.20",
                     "inputs": ["java-class", "source"], "languages": ["java"],
                     "mode": "vm", "outputs": [], "stdinPolicy": "request-only"},
                ],
                "commands": {}, "delivery": "jsonl", "nestedPath": False,
                "presentation": "caller",
            },
            "ohos": {
                "actions": [], "commands": {}, "delivery": "none",
                "nestedPath": False, "presentation": "receiver",
            },
        },
    }
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True).encode("utf-8") + b"\n"


def _capabilities_with_engine_json(engine_json: bytes) -> bytes:
    marker = b'"openjdk-17.0.20"'
    source = _capabilities_bytes()
    if source.count(marker) != 2:
        raise AssertionError("Capability fixture engine count changed")
    return source.replace(marker, engine_json)


class CapabilityEngineTokenTests(unittest.TestCase):
    def _validate_engine_json(self, engine_json: bytes) -> str:
        document = assets.parse_contract_json(
            _capabilities_with_engine_json(engine_json)
        )
        engine = document["platforms"]["android"]["actions"][0]["engine"]
        assets.validate_capabilities(document)
        return engine

    def test_a45_accepts_each_visible_ascii_engine_token(self) -> None:
        for codepoint in range(0x21, 0x7F):
            engine = chr(codepoint)
            with self.subTest(codepoint=codepoint):
                self.assertEqual(
                    self._validate_engine_json(json.dumps(engine).encode("ascii")),
                    engine,
                )

    def test_a45_accepts_unicode_escaped_64_character_engine(self) -> None:
        engine = "".join(chr(codepoint) for codepoint in range(0x21, 0x21 + 64))
        escaped = b'"' + "".join(f"\\u{ord(char):04x}" for char in engine).encode("ascii") + b'"'
        self.assertEqual(self._validate_engine_json(escaped), engine)

    def test_a45_accepts_escaped_quote_and_backslash(self) -> None:
        vectors = ((br'"\""', '"'), (br'"\\"', "\\"))
        for engine_json, expected in vectors:
            with self.subTest(expected=expected):
                self.assertEqual(self._validate_engine_json(engine_json), expected)

    def test_a45_preserves_case_and_opaque_punctuation_exactly(self) -> None:
        for engine in ("A", "a", "/", "%2F"):
            with self.subTest(engine=engine):
                self.assertEqual(
                    self._validate_engine_json(json.dumps(engine).encode("ascii")),
                    engine,
                )
        self.assertNotEqual(
            self._validate_engine_json(b'"/"'),
            self._validate_engine_json(b'"%2F"'),
        )

    def test_a45_rejects_non_full_matches_wrong_types_and_outliers(self) -> None:
        invalid_engines = [""]
        invalid_engines.extend(chr(codepoint) for codepoint in range(0x00, 0x21))
        invalid_engines.extend(("!\n", "\x7f", "é", "\u0080", "!" * 65))
        for engine in invalid_engines:
            engine_json = json.dumps(engine, ensure_ascii=True).encode("ascii")
            with self.subTest(engine=repr(engine)), self.assertRaises(
                assets.AssetPreparationError,
            ):
                document = assets.parse_contract_json(
                    _capabilities_with_engine_json(engine_json)
                )
                assets.validate_capabilities(document)

        for engine_json in (b'1', b'true', b'null', b'[]', b'{}'):
            with self.subTest(engine_json=engine_json), self.assertRaises(
                assets.AssetPreparationError,
            ):
                document = assets.parse_contract_json(
                    _capabilities_with_engine_json(engine_json)
                )
                assets.validate_capabilities(document)


class AssetPreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="java-toolchain-assets-")
        self.root = Path(self.temporary.name)
        (self.root / "toolchain").mkdir()
        (self.root / "toolchain/capabilities.json").write_bytes(_capabilities_bytes())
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
            driver_dir=self.driver_dir,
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
        self.assertEqual(capabilities, assets.canonical_json_bytes(
            assets.parse_canonical_json(capabilities)))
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
            "capabilities": json.loads(_capabilities_bytes()), "actions": ["compile", "run"],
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

    def test_capability_copy_uses_recursive_canonical_bytes(self) -> None:
        canonical = assets.canonical_json_bytes(
            assets.parse_contract_json(_capabilities_bytes()))
        self.assertEqual(assets._load_capabilities(self.root)[0], canonical)
        self.assertFalse(canonical.endswith(b"\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
