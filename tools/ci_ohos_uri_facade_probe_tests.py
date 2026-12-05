#!/usr/bin/env python3
"""Hosted Linux filesystem fixtures and mandatory selected-SDK readback.

Run after setup-ohos with ``python -B tools/ci_ohos_uri_facade_probe_tests.py``.
Synthetic facades exercise observation and safe IO only. Selected-SDK cases
require HOS_SDK_HOME and never substitute a fixture for the real SDK.
No compiler, package restore, network or device operation is invoked.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

if (os.environ.get('GITHUB_ACTIONS') != 'true'
        or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'
        or sys.platform != 'linux'):
    raise SystemExit('Run URI facade fixtures on GitHub-hosted Linux only')

import ci_ohos_uri_facade_probe as probe


SOURCE_ROOT = 'default/openharmony/ets/api'
METADATA_PATH = 'default/sdk-pkg.json'
FACADE_PATH = SOURCE_ROOT + '/@ohos.application.uriPermissionManager.d.ts'
FACADE_BYTES = 4096
REPORT_BYTES = 65536
METADATA = b'{\r\n "data":{"apiVersion":26},"fixture":"not an SDK archive"\r\n}\r\n'
FACADE = (
    '/* Synthetic facade 文档. */\r\n'
    'import type manager from \'./application/uriPermissionManager\';\n'
    'declare namespace uriPermissionManager {}\r\n'
    'export { manager };\r'
    'export default uriPermissionManager;'
).encode('utf-8')


class EvidenceAssertions:
    def assert_report(self, result, report):
        raw = report.read_bytes()
        self.assertLessEqual(len(raw), REPORT_BYTES)
        self.assertEqual(json.loads(raw.decode('utf-8')), result)
        self.assertEqual(result['schema'], 1)
        self.assertEqual(result['sourceRoot'], SOURCE_ROOT)
        self.assertEqual(result['publicStatus'], 'not_inferred')
        self.assertEqual(result['limits'], {
            'safeReadBytes': 2 * 1024 * 1024, 'facadeBytes': FACADE_BYTES,
            'reportBytes': REPORT_BYTES,
        })
        self.assertTrue(result['limitations'])
        for record in (result['metadata'], result['facade'], result.get('error')):
            if record is None or not record.get('path'):
                continue
            relative = record['path']
            self.assertIn(relative, (METADATA_PATH, FACADE_PATH))
            path = PurePosixPath(relative)
            self.assertFalse(path.is_absolute())
            self.assertNotIn('..', path.parts)
            self.assertNotIn('\\', relative)
            self.assertNotIn(':', relative)
        return result

    def assert_identity(self, record, relative, raw):
        self.assertEqual(record['path'], relative)
        self.assertEqual(record['bytes'], len(raw))
        self.assertEqual(record['sha256'], hashlib.sha256(raw).hexdigest())

    def assert_complete_facade(self, record, raw):
        self.assert_identity(record, FACADE_PATH, raw)
        self.assertEqual(record['status'], 'present')
        self.assertIs(record['complete'], True)
        self.assertLessEqual(len(raw), FACADE_BYTES)
        self.assertNotIn('evidenceOmitted', record)
        expected = raw.decode('utf-8', errors='strict').splitlines(keepends=True)
        self.assertEqual(record['lines'], [
            {'line': number, 'text': text} for number, text in enumerate(expected, 1)
        ])
        reconstructed = ''.join(line['text'] for line in record['lines']).encode('utf-8')
        self.assertEqual(reconstructed, raw)


class SDKUriFacadeFixtures(EvidenceAssertions, unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='ohos-uri-facade-fixtures-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sdk = self.root / 'sdk'
        self.report = self.root / 'reports' / 'facade.json'
        self.metadata = self.sdk / METADATA_PATH
        self.metadata.parent.mkdir(parents=True)
        self.metadata.write_bytes(METADATA)
        self.facade = self.sdk / FACADE_PATH
        self.facade.parent.mkdir(parents=True)
        self.facade.write_bytes(FACADE)

    def collect(self, **arguments):
        return probe.collect(arguments.get('sdk', self.sdk), arguments.get('report', self.report))

    def retained(self):
        return json.loads(self.report.read_bytes().decode('utf-8'))

    def assert_failure(self, code, relative='', **arguments):
        with self.assertRaises(probe.SDKUriFacadeError) as caught:
            self.collect(**arguments)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(caught.exception.path, relative)
        self.assertNotIn(str(self.root), str(caught.exception))
        result = self.assert_report(self.retained(), self.report)
        self.assertEqual(result['status'], 'failure')
        self.assertEqual(result['error'], {'code': code, 'path': relative, 'symbol': ''})
        self.assertNotIn(str(self.root), self.report.read_text(encoding='utf-8'))
        return result

    def test_complete_raw_text_keeps_crlf_lf_cr_unicode_and_missing_final_newline(self):
        result = self.assert_report(self.collect(), self.report)
        self.assertEqual(result['status'], 'success')
        self.assertNotIn('error', result)
        self.assert_identity(result['metadata'], METADATA_PATH, METADATA)
        self.assertEqual(result['metadata']['apiVersion'], 26)
        self.assert_complete_facade(result['facade'], FACADE)
        self.assertEqual([line['line'] for line in result['facade']['lines']], [1, 2, 3, 4, 5])
        self.assertEqual(result['facade']['lines'][1]['text'],
                         "import type manager from './application/uriPermissionManager';\n")
        self.assertEqual(result['facade']['lines'][3]['text'], 'export { manager };\r')

    def test_only_two_fixed_files_are_read_without_following_import_targets(self):
        private = self.root / 'private.d.ts'
        marker = b'PRIVATE_IMPORT_TARGET_NEVER_READ'
        private.write_bytes(marker)
        target = self.facade.parent / 'application' / 'uriPermissionManager.d.ts'
        target.parent.mkdir()
        target.symlink_to(private)
        with mock.patch.object(probe.identity, '_read', wraps=probe.identity._read) as read:
            result = self.collect()
        self.assertEqual(read.call_args_list, [
            mock.call(self.sdk, METADATA_PATH), mock.call(self.sdk, FACADE_PATH),
        ])
        self.assert_complete_facade(result['facade'], FACADE)
        self.assertNotIn(marker, self.report.read_bytes())
        self.assertNotIn(hashlib.sha256(marker).hexdigest(), self.report.read_text(encoding='utf-8'))

    def test_missing_fixed_facade_is_explicit_absence_without_a_neighbor_fallback(self):
        self.facade.rename(self.facade.with_name('@ohos.uriPermissionManager.d.ts'))
        result = self.assert_report(self.collect(), self.report)
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['facade'], {
            'path': FACADE_PATH, 'status': 'absent', 'absence': 'fixed_path_missing',
            'complete': False, 'lines': [],
        })

    def test_empty_source_is_observed_without_claiming_a_callable_api(self):
        self.facade.write_bytes(b'')
        result = self.collect()
        self.assertEqual(result['status'], 'success')
        self.assert_complete_facade(result['facade'], b'')
        self.assertEqual(result['publicStatus'], 'not_inferred')

    def test_exact_four_kibibyte_source_is_complete(self):
        raw = b'/* exact facade limit */\n' + b'x' * (FACADE_BYTES - 25)
        self.assertEqual(len(raw), FACADE_BYTES)
        self.facade.write_bytes(raw)
        self.assert_complete_facade(self.collect()['facade'], raw)

    def test_oversize_facade_retains_raw_identity_but_no_source_text(self):
        raw = b'x' * (FACADE_BYTES + 1)
        self.facade.write_bytes(raw)
        result = self.assert_failure('source_too_large', FACADE_PATH)
        self.assert_identity(result['facade'], FACADE_PATH, raw)
        self.assertIs(result['facade']['complete'], False)
        self.assertEqual(result['facade']['lines'], [])

    def test_invalid_utf8_retains_raw_identity_without_replacement_text(self):
        raw = b'/* invalid UTF-8 */\n\xff\xfe'
        self.facade.write_bytes(raw)
        result = self.assert_failure('invalid_utf8', FACADE_PATH)
        self.assert_identity(result['facade'], FACADE_PATH, raw)
        self.assertIs(result['facade']['complete'], False)
        self.assertEqual(result['facade']['lines'], [])
        self.assertNotIn('\ufffd', self.report.read_text(encoding='utf-8'))

    def test_dense_short_lines_fail_report_budget_without_truncated_success(self):
        raw = b'\n' * FACADE_BYTES
        self.facade.write_bytes(raw)
        result = self.assert_failure('report_limit')
        self.assert_identity(result['facade'], FACADE_PATH, raw)
        self.assertIs(result['facade']['complete'], False)
        self.assertEqual(result['facade']['lines'], [])
        self.assertEqual(result['facade']['evidenceOmitted'], 'report_limit')

    def test_missing_metadata_fails_before_facade_read(self):
        self.metadata.unlink()
        result = self.assert_failure('missing_file', METADATA_PATH)
        self.assertIsNone(result['metadata'])
        self.assertIsNone(result['facade'])

    def test_invalid_metadata_retains_its_identity_and_never_observes_facade(self):
        for raw, code in ((b'{"data":{"apiVersion":26,"apiVersion":25}}', 'invalid_metadata'),
                          (b'{"data":{"apiVersion":26.0}}', 'invalid_metadata'),
                          (b'\xff', 'invalid_utf8')):
            with self.subTest(code=code, raw=raw):
                self.metadata.write_bytes(raw)
                result = self.assert_failure(code, METADATA_PATH)
                self.assert_identity(result['metadata'], METADATA_PATH, raw)
                self.assertIsNone(result['facade'])

    def test_source_symlink_and_dangling_symlink_are_unsafe_instead_of_absent(self):
        private = self.root / 'private.d.ts'
        marker = b'PRIVATE_SOURCE_NEVER_READ'
        private.write_bytes(marker)
        for target in (private, self.root / 'missing.d.ts'):
            with self.subTest(target=target):
                self.facade.unlink()
                self.facade.symlink_to(target)
                result = self.assert_failure('unsafe_path', FACADE_PATH)
                self.assertIsNone(result['facade'])
                self.assertNotIn(marker, self.report.read_bytes())
                self.assertNotIn(hashlib.sha256(marker).hexdigest(),
                                 self.report.read_text(encoding='utf-8'))

    def test_hardlink_fifo_and_directory_sources_are_rejected_before_read(self):
        os.link(self.facade, self.root / 'facade-alias.d.ts')
        self.assert_failure('unsafe_path', FACADE_PATH)
        self.facade.unlink()
        os.mkfifo(self.facade)
        self.assert_failure('unsafe_path', FACADE_PATH)
        self.facade.unlink()
        self.facade.mkdir()
        self.assert_failure('unsafe_path', FACADE_PATH)

    def test_symlinked_sdk_and_source_ancestor_and_parent_traversal_fail(self):
        alias = self.root / 'sdk-alias'
        alias.symlink_to(self.sdk, target_is_directory=True)
        self.assert_failure('unsafe_path', sdk=alias)
        self.assert_failure('unsafe_path', sdk=self.sdk / '..' / 'sdk')
        source = self.sdk / SOURCE_ROOT
        moved = self.root / 'outside-api'
        source.rename(moved)
        source.symlink_to(moved, target_is_directory=True)
        self.assert_failure('unsafe_path', FACADE_PATH)

    def test_metadata_symlink_is_rejected_without_hashing_its_target(self):
        private = self.root / 'private.json'
        marker = b'{"data":{"apiVersion":26},"private":true}'
        private.write_bytes(marker)
        self.metadata.unlink()
        self.metadata.symlink_to(private)
        result = self.assert_failure('unsafe_path', METADATA_PATH)
        self.assertIsNone(result['metadata'])
        self.assertIsNone(result['facade'])
        self.assertNotIn(hashlib.sha256(marker).hexdigest(), self.report.read_text(encoding='utf-8'))

    def test_unsafe_report_destinations_preserve_existing_bytes(self):
        private = self.root / 'private.json'
        marker = b'PRESERVE_EXISTING_REPORT_TARGET'
        private.write_bytes(marker)
        linked = self.root / 'linked.json'
        linked.symlink_to(private)
        hardlinked = self.root / 'hardlinked.json'
        os.link(private, hardlinked)
        parent = self.root / 'linked-parent'
        parent.symlink_to(self.root, target_is_directory=True)
        directory = self.root / 'directory.json'
        directory.mkdir()
        for report in (self.facade, self.sdk / 'facade.json', linked, hardlinked,
                       parent / 'new.json', directory,
                       self.root / 'reports' / '..' / 'traversal.json'):
            with self.subTest(report=report):
                with self.assertRaises(probe.SDKUriFacadeError) as caught:
                    self.collect(report=report)
                self.assertEqual(caught.exception.code, 'unsafe_path')
                self.assertEqual(self.facade.read_bytes(), FACADE)
                self.assertEqual(private.read_bytes(), marker)
        self.assertFalse(self.report.exists())
        self.assertFalse((self.sdk / 'facade.json').exists())
        self.assertFalse((self.root / 'new.json').exists())
        self.assertFalse((self.root / 'traversal.json').exists())

    def test_nonhosted_calls_preserve_a_previous_report(self):
        self.collect()
        before = self.report.read_bytes()
        for environment in ({'GITHUB_ACTIONS': 'false'},
                            {'RUNNER_ENVIRONMENT': 'self-hosted'},
                            {'RUNNER_ENVIRONMENT': ''}):
            with self.subTest(environment=environment), mock.patch.dict(os.environ, environment):
                with self.assertRaises(probe.SDKUriFacadeError) as caught:
                    self.collect()
                self.assertEqual(caught.exception.code, 'hosted_only')
                self.assertEqual(self.report.read_bytes(), before)

    def test_failed_collection_replaces_stale_success_with_a_bounded_failure(self):
        self.collect()
        self.facade.write_bytes(b'\xff')
        result = self.assert_failure('invalid_utf8', FACADE_PATH)
        self.assertIs(result['facade']['complete'], False)
        self.assertEqual(result['facade']['lines'], [])

    def test_cli_retains_report_and_prints_only_a_bounded_relative_error(self):
        command = [sys.executable, '-B', str(Path(probe.__file__)),
                   '--sdk-home', str(self.sdk), '--report', str(self.report)]
        completed = subprocess.run(command, capture_output=True, timeout=30, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr.decode('utf-8'))
        self.assertEqual(completed.stdout, b'')
        self.assertEqual(completed.stderr, b'')
        self.assert_report(self.retained(), self.report)
        self.facade.write_bytes(b'\xff')
        completed = subprocess.run(command, capture_output=True, timeout=30, check=False)
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(completed.stdout, b'')
        self.assertIn(b'invalid_utf8', completed.stderr)
        self.assertNotIn(str(self.root).encode('utf-8'), completed.stderr)
        self.assertLessEqual(len(completed.stderr), 1024)
        self.assertEqual(self.retained()['status'], 'failure')


class SelectedSDKTests(EvidenceAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('HOS_SDK_HOME', '')
        if not selected:
            raise AssertionError('HOS_SDK_HOME is required after hosted setup-ohos; no fixture fallback')
        temporary = tempfile.TemporaryDirectory(prefix='ohos-selected-uri-facade-')
        cls.addClassCleanup(temporary.cleanup)
        cls.sdk = Path(selected)
        cls.report = Path(temporary.name) / 'facade.json'
        cls.result = probe.collect(cls.sdk, cls.report)

    def test_actual_sdk_metadata_raw_identity_and_api(self):
        self.assert_report(self.result, self.report)
        self.assertEqual(self.result['status'], 'success')
        raw = (self.sdk / METADATA_PATH).read_bytes()
        self.assert_identity(self.result['metadata'], METADATA_PATH, raw)
        self.assertEqual(self.result['metadata']['apiVersion'], 26)

    def test_actual_fixed_facade_is_present_bounded_and_complete(self):
        self.assert_report(self.result, self.report)
        raw = (self.sdk / FACADE_PATH).read_bytes()
        self.assertGreater(len(raw), 0)
        self.assertLessEqual(len(raw), FACADE_BYTES)
        self.assert_complete_facade(self.result['facade'], raw)
        self.assertEqual(self.result['publicStatus'], 'not_inferred')


if __name__ == '__main__':
    unittest.main(verbosity=2)
