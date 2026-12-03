#!/usr/bin/env python3
"""Hosted-only adversarial checks for the Java extension APK inspector.

The package and native inputs are synthetic ZIP/ELF/XML data. SDK command
execution is mocked; these tests do not build APKs or install an Android SDK.
"""

from __future__ import annotations

import contextlib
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
import zipfile
import xml.etree.ElementTree as ET

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise RuntimeError("Java toolchain APK inspector tests run on GitHub Actions only")

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_android_package_identity
import ci_java_toolchain_apk as apk_inspector
import ci_java_toolchain_assets as assets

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

    def __init__(self, root: Path):
        self.root = root
        self.prepared = root / "build/toolchain"
        self.asset_dir = self.prepared / "assets/qfli-toolchain"
        self.jni_dir = self.prepared / "jniLibs"
        self.asset_dir.mkdir(parents=True)
        self.capabilities = json.loads((REPOSITORY / "toolchain/capabilities.json").read_text(
            encoding="utf-8"))
        self.capability_bytes = assets.canonical_json_bytes(self.capabilities)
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
            runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout=stdout))
        return apk_inspector.inspect_apk(
            apk or self.apk, self.prepared, environ=self.environment,
            runner=runner, sdk_tools=self.sdk,
        )


class ApkInspectionHostedTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="java-toolchain-apk-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.package = SyntheticPackage(self.root)

    def test_valid_dual_abi_package_has_canonical_manifest_and_exact_staged_inventory(self):
        report = self.package.inspect()

        self.assertEqual(report["verification"], "extension_apk_matches_generated_stage")
        self.assertEqual(report["expectedExtensionId"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(report["identity"]["packageName"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(report["abis"], ["arm64-v8a", "x86_64"])
        self.assertEqual(report["candidateState"], "development_candidate_pending_core_uid_receipt")
        self.assertEqual(report["authority"], {
            "nextRevision": 1, "amendment": 4,
            "commit": "bd9a9e5fd29ed2fbdaef3309efb719ea43fcbfcd",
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

    def test_inspection_requires_github_actions(self):
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "GitHub Actions"):
            apk_inspector.inspect_apk(
                self.package.apk, self.package.prepared,
                environ={**self.package.environment, "GITHUB_ACTIONS": "false"},
                sdk_tools=self.package.sdk,
            )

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

    def test_rejects_android_permission_declaration(self):
        permission = ET.Element("uses-permission", {ANDROID_TAG + "name": "android.permission.INTERNET"})
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "permission"):
            self.package.inspect(xml=self.package.manifest_xml(extra_root=[permission]))

    def test_rejects_application_component(self):
        activity = ET.Element("activity", {ANDROID_TAG + "name": "example.MainActivity"})
        with self.assertRaisesRegex(apk_inspector.ApkInspectionError, "component"):
            self.package.inspect(xml=self.package.manifest_xml(app_children=[activity]))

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
            output = self.package.xml if command[1:3] == ["manifest", "print"] else ""
            return mock.Mock(returncode=0, stdout=output)

        report = apk_inspector.inspect_apk(
            self.package.apk, self.package.prepared, environ=environment,
            sdk_tools=selected, runner=runner,
        )
        self.assertEqual(report["sdk"]["manifestTool"]["path"], str(analyzer.resolve()))
        self.assertEqual(report["sdk"]["zipalign"]["path"], str(zipalign.resolve()))
        self.assertEqual(calls[0][0], str(analyzer.resolve()))
        self.assertEqual(calls[0][1:3], ["manifest", "print"])
        self.assertEqual(calls[1][0], str(zipalign.resolve()))
        self.assertEqual(calls[1][1:], ["-c", "-P", "16", "4", str(self.package.apk.resolve())])
        self.assertTrue(Path(calls[0][0]).is_relative_to(sdk.resolve()))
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

    def test_cli_inspect_writes_a_development_report_using_sdk_tools(self):
        report_path = self.root / "reports/apk.json"
        commands = []

        def sdk_runner(command, **kwargs):
            commands.append(command)
            output = self.package.xml if command[1:3] == ["manifest", "print"] else ""
            return mock.Mock(returncode=0, stdout=output)

        stdout = io.StringIO()
        stderr = io.StringIO()
        with mock.patch.dict(os.environ, self.package.environment, clear=True), \
                mock.patch.object(apk_inspector.subprocess, "run", side_effect=sdk_runner), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = apk_inspector.main([
                "inspect", "--apk", str(self.package.apk),
                "--prepared-dir", str(self.package.prepared), "--report", str(report_path),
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
