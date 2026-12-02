#!/usr/bin/env python3
"""Hosted unit tests for Android APK application identity inspection."""

import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import ci_android_package_identity as identity


class AndroidSdkResolution(unittest.TestCase):
    def make_tool(self, sdk, relative):
        path = sdk / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
        path.chmod(0o755)
        return path.resolve()

    def test_sdk_environment_must_identify_one_existing_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / 'sdk'
            sdk.mkdir()
            self.assertEqual(identity.resolve_android_sdk({'ANDROID_HOME': str(sdk)}),
                             (sdk.resolve(), 'ANDROID_HOME'))
            self.assertEqual(identity.resolve_android_sdk({
                'ANDROID_HOME': str(sdk), 'ANDROID_SDK_ROOT': str(sdk)}),
                (sdk.resolve(), 'ANDROID_HOME+ANDROID_SDK_ROOT'))
            with self.assertRaisesRegex(identity.PackageIdentityError, 'required'):
                identity.resolve_android_sdk({})
            with self.assertRaisesRegex(identity.PackageIdentityError, 'does not identify'):
                identity.resolve_android_sdk({'ANDROID_HOME': str(sdk),
                                              'ANDROID_SDK_ROOT': str(Path(directory) / 'missing')})

    def test_conflicting_sdk_environment_values_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / 'sdk-a', Path(directory) / 'sdk-b'
            first.mkdir()
            second.mkdir()
            with self.assertRaisesRegex(identity.PackageIdentityError, 'different SDK'):
                identity.resolve_android_sdk({'ANDROID_HOME': str(first),
                                              'ANDROID_SDK_ROOT': str(second)})

    def test_apkanalyzer_is_preferred_and_must_reside_under_sdk(self):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / 'sdk'
            analyzer = self.make_tool(sdk, Path('cmdline-tools/latest/bin/apkanalyzer'))
            self.make_tool(sdk, Path('build-tools/36.0.0/aapt2'))
            selected = identity.resolve_android_tool(sdk)
            self.assertEqual(selected, {'name': 'apkanalyzer', 'path': analyzer})

    def test_highest_numeric_build_tools_version_supplies_aapt2_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / 'sdk'
            selected_path = self.make_tool(sdk, Path('build-tools/35.0.0/aapt2'))
            self.make_tool(sdk, Path('build-tools/9.0.0/aapt2'))
            selected = identity.resolve_android_tool(sdk)
            self.assertEqual(selected, {'name': 'aapt2', 'path': selected_path})

    def test_missing_sdk_apk_inspection_tool_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(identity.PackageIdentityError, 'no executable'):
                identity.resolve_android_tool(Path(directory))

    def test_non_numeric_build_tools_directories_are_not_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / 'sdk'
            self.make_tool(sdk, Path('build-tools/preview/aapt2'))
            with self.assertRaisesRegex(identity.PackageIdentityError, 'no executable'):
                identity.resolve_android_tool(sdk)

    def test_tool_symlink_cannot_escape_android_sdk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk, outside = root / 'sdk', root / 'outside'
            sdk.mkdir()
            outside.write_text('not an SDK tool', encoding='utf-8')
            tool = sdk / 'cmdline-tools/latest/bin/apkanalyzer'
            tool.parent.mkdir(parents=True)
            tool.symlink_to(outside)
            with self.assertRaisesRegex(identity.PackageIdentityError, 'no executable'):
                identity.resolve_android_tool(sdk)


class ApplicationIdParsing(unittest.TestCase):
    def test_apkanalyzer_requires_one_plain_application_id(self):
        self.assertEqual(identity.parse_application_id(
            'apkanalyzer', identity.EXPECTED_APPLICATION_ID + '\n'),
            identity.EXPECTED_APPLICATION_ID)
        for output in ('', '\n', 'package: ' + identity.EXPECTED_APPLICATION_ID,
                       identity.EXPECTED_APPLICATION_ID + '\nother.package\n',
                       'com.invalid-application.id\n'):
            with self.subTest(output=output), self.assertRaisesRegex(
                    identity.PackageIdentityError, 'application ID'):
                identity.parse_application_id('apkanalyzer', output)

    def test_aapt2_packagename_requires_one_plain_application_id(self):
        self.assertEqual(identity.parse_application_id(
            'aapt2', identity.EXPECTED_APPLICATION_ID + '\n'),
            identity.EXPECTED_APPLICATION_ID)
        for output in ('', '\n', 'package: name=\'com.example.app\'',
                       identity.EXPECTED_APPLICATION_ID + '\nother.package\n',
                       'com.invalid-application.id\n'):
            with self.subTest(output=output), self.assertRaisesRegex(
                    identity.PackageIdentityError, 'application ID'):
                identity.parse_application_id('aapt2', output)

    def test_unknown_tool_output_format_fails_closed(self):
        with self.assertRaisesRegex(identity.PackageIdentityError, 'Unsupported'):
            identity.parse_application_id('other', 'com.example.app\n')


class ApkIdentityVerification(unittest.TestCase):
    def make_analyzer(self, sdk):
        tool = sdk / 'cmdline-tools/12.0/bin/apkanalyzer'
        tool.parent.mkdir(parents=True)
        tool.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
        tool.chmod(0o755)
        return tool.resolve()

    def test_verification_uses_sdk_tool_and_returns_auditable_source_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk, apk = root / 'android-sdk', root / 'app-release.apk'
            sdk.mkdir()
            apk.write_bytes(b'APK fixture; parser is stubbed')
            tool = self.make_analyzer(sdk)
            completed = mock.Mock(returncode=0, stdout=identity.EXPECTED_APPLICATION_ID + '\n')
            runner = mock.Mock(return_value=completed)
            result = identity.verify_apk_identity(
                apk, environ={'ANDROID_SDK_ROOT': str(sdk)}, runner=runner)
            runner.assert_called_once_with(
                [str(tool), 'manifest', 'application-id', str(apk.resolve())],
                capture_output=True, text=True, encoding='utf-8', errors='replace',
                check=False, timeout=120)
            self.assertEqual(result, {
                'schema': 1,
                'verification': 'application_id_matches',
                'apk_path': str(apk.resolve()),
                'expected_application_id': identity.EXPECTED_APPLICATION_ID,
                'application_id': identity.EXPECTED_APPLICATION_ID,
                'sdk': {'path': str(sdk.resolve()), 'source': 'ANDROID_SDK_ROOT'},
                'tool': {'name': 'apkanalyzer', 'path': str(tool)},
            })

    def test_aapt2_packagename_fallback_verifies_the_embedded_application_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk, apk = root / 'android-sdk', root / 'app-release.apk'
            sdk.mkdir()
            apk.write_bytes(b'APK fixture; parser is stubbed')
            tool = sdk / 'build-tools/35.0.0/aapt2'
            tool.parent.mkdir(parents=True)
            tool.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
            tool.chmod(0o755)
            runner = mock.Mock(return_value=mock.Mock(
                returncode=0, stdout=identity.EXPECTED_APPLICATION_ID + '\n'))
            result = identity.verify_apk_identity(
                apk, environ={'ANDROID_HOME': str(sdk)}, runner=runner)
            runner.assert_called_once_with(
                [str(tool.resolve()), 'dump', 'packagename', str(apk.resolve())],
                capture_output=True, text=True, encoding='utf-8', errors='replace',
                check=False, timeout=120)
            self.assertEqual(result['tool']['name'], 'aapt2')
            self.assertEqual(result['application_id'], identity.EXPECTED_APPLICATION_ID)

    def test_wrong_application_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk, apk = root / 'sdk', root / 'release.apk'
            sdk.mkdir()
            apk.write_bytes(b'apk')
            self.make_analyzer(sdk)
            runner = mock.Mock(return_value=mock.Mock(returncode=0, stdout='com.other.product\n'))
            with self.assertRaisesRegex(identity.PackageIdentityError, 'expected'):
                identity.verify_apk_identity(apk, environ={'ANDROID_HOME': str(sdk)}, runner=runner)

    def test_tool_failure_or_unparseable_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk, apk = root / 'sdk', root / 'release.apk'
            sdk.mkdir()
            apk.write_bytes(b'apk')
            self.make_analyzer(sdk)
            for result, message in ((mock.Mock(returncode=2, stdout=''), 'exit code 2'),
                                    (mock.Mock(returncode=0, stdout='not an ID\n'), 'application ID')):
                with self.subTest(result=result), self.assertRaisesRegex(
                        identity.PackageIdentityError, message):
                    identity.verify_apk_identity(
                        apk, environ={'ANDROID_HOME': str(sdk)},
                        runner=mock.Mock(return_value=result))

    def test_missing_or_empty_non_apk_input_is_rejected_before_tool_use(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk = root / 'sdk'
            sdk.mkdir()
            runner = mock.Mock()
            for path in (root / 'missing.apk', root / 'empty.apk', root / 'not-an-apk.zip'):
                if path.name == 'empty.apk':
                    path.touch()
                elif path.suffix == '.zip':
                    path.write_bytes(b'not an apk')
                with self.subTest(path=path), self.assertRaises(identity.PackageIdentityError):
                    identity.verify_apk_identity(path, environ={'ANDROID_HOME': str(sdk)}, runner=runner)
            runner.assert_not_called()

    def test_cli_is_cloud_only(self):
        with mock.patch.dict(os.environ, {'GITHUB_ACTIONS': ''}):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                identity.main(['missing.apk'])
        self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
