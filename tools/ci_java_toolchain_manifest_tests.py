#!/usr/bin/env python3
"""Hosted-only SDK 36 AAPT2 fixtures for the structured APK manifest decoder.

Use the already installed SDK, not a private binary XML parser or repaired
apkanalyzer text. Fixture compilation and Java source-file execution happen
only on GitHub-hosted runners, with all scratch files under RUNNER_TEMP.
"""

from __future__ import annotations

import os

GUARD_MESSAGE = (
    "Java manifest fixture tests require GITHUB_ACTIONS=true and "
    "RUNNER_ENVIRONMENT=github-hosted"
)
if (os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
    raise SystemExit(GUARD_MESSAGE)

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "tools"))

import ci_java_toolchain_apk as apk_inspector

ANDROID_NS = "http://schemas.android.com/apk/res/android"
ANDROID = "{" + ANDROID_NS + "}"
METADATA_PREFIX = "com.azurekiln.qfli.toolchain."
JSON_VALUE = {
    "actions": ["compile", "run"],
    "quoted": 'say "hello"',
    "path": "C:\\qfli\\jdk\\bin",
    "markup": "a&b<c>d",
}
METADATA = {
    METADATA_PREFIX + "protocol": "qfli-toolchain/1",
    METADATA_PREFIX + "language": "java",
    METADATA_PREFIX + "version": "17.0.20",
    METADATA_PREFIX + "actions": '["compile","run"]',
    METADATA_PREFIX + "commands": "{}",
    METADATA_PREFIX + "assetsVersion": "jdk-17.0.20-r1",
    METADATA_PREFIX + "manifest": "qfli-toolchain/manifest.json",
    METADATA_PREFIX + "fixtureJson": json.dumps(
        JSON_VALUE, ensure_ascii=False, separators=(",", ":"),
    ),
    METADATA_PREFIX + "fixtureText": (
        'quotes "double" and \'single\'; backslash \\; ampersand &; less-than <; '
        'literal &quot; and &#9;'
    ),
    METADATA_PREFIX + "fixtureWhitespace": " \tleading  middle\tend\nnext\rreturn  \t ",
}
RESOURCE_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="fixture_value">resource-indirect payload</string>
    <attr name="fixture_attribute" format="string" />
</resources>
"""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class ManifestDecoderSdk36HostedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if (os.environ.get("GITHUB_ACTIONS") != "true"
                or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
            raise RuntimeError(GUARD_MESSAGE)
        cls.tools = apk_inspector.resolve_sdk_tools()
        cls.sdk_root = Path(cls.tools["root"])
        cls.aapt2 = cls.sdk_root / "build-tools/36.0.0/aapt2"
        cls.android_jar = cls.sdk_root / "platforms/android-36/android.jar"
        cls.classpath = apk_inspector.manifest_decoder_classpath(cls.tools)
        cls.decoder = apk_inspector.MANIFEST_DECODER_SOURCE
        expected_classpath = (
            Path(cls.tools["apkanalyzer"]).parent.parent / "lib/apkanalyzer-classpath.jar"
        )
        if cls.classpath != expected_classpath:
            raise AssertionError("Decoder classpath must belong to the selected apkanalyzer")
        for label, path in (
            ("SDK 36 AAPT2", cls.aapt2),
            ("Android 36 platform android.jar", cls.android_jar),
            ("selected SDK parser classpath", cls.classpath),
            ("production manifest decoder source", cls.decoder),
        ):
            if not path.is_file() or path.stat().st_size == 0:
                raise AssertionError(f"Installed {label} is required: {path}")
        if not os.access(cls.aapt2, os.X_OK):
            raise AssertionError(f"Installed SDK 36 AAPT2 is not executable: {cls.aapt2}")
        for path in (cls.aapt2, cls.android_jar, cls.classpath):
            if not path.resolve(strict=True).is_relative_to(cls.sdk_root.resolve(strict=True)):
                raise AssertionError(f"Fixture input escapes the selected SDK: {path}")
        runner_temp = os.environ.get("RUNNER_TEMP", "")
        if not runner_temp or not Path(runner_temp).is_dir():
            raise AssertionError("The hosted runner must provide an existing RUNNER_TEMP")
        cls.temporary = tempfile.TemporaryDirectory(
            prefix="java-manifest-sdk36-", dir=runner_temp,
        )
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        version = apk_inspector._run_bounded_tool(
            [str(cls.aapt2), "version"], label="SDK 36 AAPT2 version",
        )
        if version.returncode != 0:
            raise AssertionError(f"SDK 36 AAPT2 version failed: {version.stderr!r}")
        print("SDK36_MANIFEST_FIXTURE_INPUTS=" + json.dumps({
            "sourceRevision": os.environ.get("GITHUB_SHA"),
            "runId": os.environ.get("GITHUB_RUN_ID"),
            "runAttempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "sdkRoot": str(cls.sdk_root),
            "sdkSource": cls.tools["source"],
            "aapt2": {"path": str(cls.aapt2), "sha256": _sha256(cls.aapt2),
                      "version": version.stdout.decode("utf-8", errors="strict").strip()},
            "androidJar": {"path": str(cls.android_jar), "sha256": _sha256(cls.android_jar)},
            "classpath": {"path": str(cls.classpath), "sha256": _sha256(cls.classpath)},
            "decoder": {"path": str(cls.decoder), "sha256": _sha256(cls.decoder)},
            "fixtures": {"path": str(Path(__file__).resolve()),
                         "sha256": _sha256(Path(__file__).resolve())},
        }, sort_keys=True), flush=True)

    def _run_successfully(self, command: list[str], label: str) -> bytes:
        result = apk_inspector._run_bounded_tool(command, label=label)
        self.assertEqual(
            result.returncode, 0,
            f"{label} failed: {command!r}\n{result.stderr.decode('utf-8', errors='replace')}",
        )
        return result.stdout

    def _compile_fixture(
        self, *, metadata: dict[str, str] | None = None, prefix: str = "android",
        resources: bool = False, forbidden_element: str | None = None,
    ) -> Path:
        case = Path(tempfile.mkdtemp(prefix="fixture-", dir=self.work))
        ET.register_namespace(prefix, ANDROID_NS)
        root = ET.Element("manifest", {
            "package": "com.azurekiln.qfli.java.toolchain",
            ANDROID + "versionCode": "123",
            ANDROID + "versionName": "17.0.20",
        })
        ET.SubElement(root, "uses-sdk", {
            ANDROID + "minSdkVersion": "29",
            ANDROID + "targetSdkVersion": "36",
        })
        application = ET.SubElement(root, "application", {
            ANDROID + "hasCode": "false",
            ANDROID + "extractNativeLibs": "true",
            ANDROID + "debuggable": "false",
        })
        for name, value in (METADATA if metadata is None else metadata).items():
            # AAPT2 StringBuilder(preserve_spaces=true) still consumes escapes.
            # Double input backslashes only; quotes/whitespace stay literal.
            # AOSP frameworks/base a59c3a5a3a218573fd293d5f3494c6f17903a1b4:
            # tools/aapt2/flatten/XmlFlattener.cpp:257-280,
            # tools/aapt2/util/Util.cpp:345-411. ElementTree handles XML escaping.
            ET.SubElement(application, "meta-data", {
                ANDROID + "name": name, ANDROID + "value": value.replace("\\", "\\\\"),
            })
        if forbidden_element == "uses-permission":
            ET.SubElement(root, "uses-permission", {
                ANDROID + "name": "android.permission.INTERNET",
            })
        elif forbidden_element == "activity":
            ET.SubElement(application, "activity", {
                ANDROID + "name": "com.azurekiln.qfli.java.toolchain.FixtureActivity",
                ANDROID + "exported": "false",
            })
        elif forbidden_element is not None:
            raise AssertionError(f"Unsupported fixture element: {forbidden_element}")
        manifest = case / "AndroidManifest.xml"
        # ElementTree escapes source attribute whitespace as character references.
        # Never repair or normalize the decoder's output before asserting values.
        manifest.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
        resource_arguments = []
        if resources:
            resource_dir = case / "res/values"
            resource_dir.mkdir(parents=True)
            (resource_dir / "fixtures.xml").write_text(RESOURCE_XML, encoding="utf-8")
            compiled_resources = case / "resources.zip"
            self._run_successfully([
                str(self.aapt2), "compile", "--dir", str(case / "res"),
                "-o", str(compiled_resources),
            ], "SDK 36 AAPT2 fixture resource compilation")
            resource_arguments.append(str(compiled_resources))
        apk = case / "fixture.apk"
        # No --keep-raw-values: AAPT2 must produce the ordinary typed-only
        # integer SDK/version and boolean application attributes used in APKs.
        self._run_successfully([
            str(self.aapt2), "link", "-I", str(self.android_jar),
            "--manifest", str(manifest), "-o", str(apk), *resource_arguments,
        ], "SDK 36 AAPT2 fixture link")
        self.assertTrue(apk.is_file(), "AAPT2 did not produce the fixture APK")
        return apk

    def _decoder_command(self, apk: Path) -> list[str]:
        return ["java", "-cp", str(self.classpath), str(self.decoder), str(apk)]

    def test_actual_aapt2_decodes_typed_scalars_and_unnamespaced_elements(self) -> None:
        apk = self._compile_fixture()
        decoded, identity = apk_inspector.decode_manifest(apk, tools=self.tools)
        root = ET.fromstring(decoded)

        self.assertEqual(root.tag, "manifest")
        self.assertEqual([child.tag for child in root], ["uses-sdk", "application"])
        self.assertEqual({element.tag for element in root.iter()}, {
            "manifest", "uses-sdk", "application", "meta-data",
        })
        self.assertEqual(root.attrib[ANDROID + "versionCode"], "123")
        self.assertEqual(root.find("uses-sdk").attrib, {
            ANDROID + "minSdkVersion": "29", ANDROID + "targetSdkVersion": "36",
        })
        self.assertEqual(root.find("application").attrib, {
            ANDROID + "hasCode": "false", ANDROID + "extractNativeLibs": "true",
            ANDROID + "debuggable": "false",
        })
        self.assertEqual(identity, {
            "packageName": "com.azurekiln.qfli.java.toolchain",
            "versionCode": 123, "versionName": "17.0.20",
            "minSdkVersion": 29, "targetSdkVersion": 36, "metadata": METADATA,
        })

    def test_metadata_preserves_json_escaping_markup_and_attribute_whitespace(self) -> None:
        apk = self._compile_fixture()
        decoded, identity = apk_inspector.decode_manifest(apk, tools=self.tools)
        root = ET.fromstring(decoded)
        metadata = {
            element.attrib[ANDROID + "name"]: element.attrib[ANDROID + "value"]
            for element in root.find("application")
        }

        self.assertEqual(metadata, METADATA)
        self.assertEqual(identity["metadata"], METADATA)
        for name, expected in METADATA.items():
            with self.subTest(metadata=name):
                self.assertEqual(metadata[name].encode("utf-8"), expected.encode("utf-8"))
        self.assertEqual(json.loads(metadata[METADATA_PREFIX + "actions"]), ["compile", "run"])
        self.assertEqual(json.loads(metadata[METADATA_PREFIX + "fixtureJson"]), JSON_VALUE)
        self.assertIn('"', metadata[METADATA_PREFIX + "fixtureJson"])
        self.assertIn("\\", metadata[METADATA_PREFIX + "fixtureJson"])
        self.assertIn("&", metadata[METADATA_PREFIX + "fixtureText"])
        self.assertIn("<", metadata[METADATA_PREFIX + "fixtureText"])
        self.assertIn("&quot;", metadata[METADATA_PREFIX + "fixtureText"])
        for whitespace in ("\t", "\n", "\r", "  "):
            self.assertIn(whitespace, metadata[METADATA_PREFIX + "fixtureWhitespace"])

    def test_android_namespace_alias_preserves_expanded_attribute_names(self) -> None:
        apk = self._compile_fixture(prefix="sdk")
        decoded, identity = apk_inspector.decode_manifest(apk, tools=self.tools)
        root = ET.fromstring(decoded)

        self.assertEqual(root.tag, "manifest")
        self.assertEqual(root.attrib["package"], "com.azurekiln.qfli.java.toolchain")
        self.assertEqual(root.attrib[ANDROID + "versionCode"], "123")
        self.assertNotIn("versionCode", root.attrib)
        for element in root.find("application"):
            self.assertEqual(element.tag, "meta-data")
            self.assertEqual(set(element.attrib), {ANDROID + "name", ANDROID + "value"})
        self.assertEqual(identity["metadata"], METADATA)

    def test_compiled_resource_and_attribute_references_are_rejected(self) -> None:
        for reference in ("@string/fixture_value", "@android:string/ok", "?attr/fixture_attribute"):
            with self.subTest(reference=reference):
                metadata = {**METADATA, METADATA_PREFIX + "fixtureIndirect": reference}
                apk = self._compile_fixture(metadata=metadata, resources=True)
                result = apk_inspector._run_bounded_tool(
                    self._decoder_command(apk), label="resource-indirect manifest fixture",
                )
                self.assertNotEqual(result.returncode, 0, "Decoder accepted an indirect value")
                self.assertEqual(result.stdout, b"", "Decoder emitted XML for a rejected APK")
                self.assertIn(b"indirect/resource value: value", result.stderr)
                with self.assertRaisesRegex(
                    apk_inspector.ApkInspectionError, "indirect/resource value: value",
                ):
                    apk_inspector.decode_manifest(apk, tools=self.tools)

    def test_strict_inspector_rejects_real_compiled_permissions_and_components(self) -> None:
        for element, diagnostic in (("uses-permission", "permission"), ("activity", "component")):
            with self.subTest(element=element):
                apk = self._compile_fixture(forbidden_element=element)
                decoded = self._run_successfully(
                    self._decoder_command(apk), "forbidden-element manifest fixture decoding",
                )
                self.assertEqual(ET.fromstring(decoded).tag, "manifest")
                with self.assertRaisesRegex(apk_inspector.ApkInspectionError, diagnostic):
                    apk_inspector.decode_manifest(apk, tools=self.tools)

    def test_entrypoint_refuses_missing_or_inexact_hosted_flags(self) -> None:
        for actions, runner in (
            (None, None), (None, "github-hosted"), ("false", "github-hosted"),
            ("TRUE", "github-hosted"), ("true", None), ("true", "self-hosted"),
            ("true", "GITHUB-HOSTED"),
        ):
            with self.subTest(GITHUB_ACTIONS=actions, RUNNER_ENVIRONMENT=runner):
                environment = dict(os.environ)
                for key, value in (("GITHUB_ACTIONS", actions), ("RUNNER_ENVIRONMENT", runner)):
                    if value is None:
                        environment.pop(key, None)
                    else:
                        environment[key] = value
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve())], env=environment,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    check=False, timeout=15,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr.decode("utf-8").strip(), GUARD_MESSAGE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
