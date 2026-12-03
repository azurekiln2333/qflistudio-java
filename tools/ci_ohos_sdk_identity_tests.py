#!/usr/bin/env python3
"""Hosted behavioral fixtures for bounded OHOS SDK declaration evidence.

These synthetic declaration files exercise the collector, not an SDK compiler or
an installed device. Run this entrypoint on GitHub Actions; it downloads nothing.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import unittest
from unittest import mock

if os.environ.get('GITHUB_ACTIONS') != 'true':
    raise SystemExit('Run SDK identity fixtures on GitHub Actions only')

import ci_ohos_sdk_identity as identity


SOURCE_ROOT = 'default/openharmony/ets/api'
METADATA_PATH = 'default/sdk-pkg.json'
WANT_PATH = '@ohos.app.ability.Want.d.ts'
MANAGER_PATH = '@ohos.bundle.bundleManager.d.ts'
BUNDLE_PATH = 'bundleManager/BundleInfo.d.ts'
APPLICATION_PATH = 'bundleManager/ApplicationInfo.d.ts'
DECLARATION_PATHS = (WANT_PATH, MANAGER_PATH, BUNDLE_PATH, APPLICATION_PATH)
SDK_RELEASE = '26.0.0.821'
ARCHIVE_SHA256 = hashlib.sha256(b'synthetic archive identity; no SDK archive').hexdigest()
EXPECTED_API = 26
FILE_BYTES = 2 * 1024 * 1024
EXCERPT_LINES = 32
EXCERPT_BYTES = 8192
REPORT_BYTES = 65536

# Minimal class shape from interface_sdk-js at
# 3de42ffeecdcc26d28995e2503bac4b9ef757792/api/@ohos.app.ability.Want.d.ts.
WANT_SOURCE = '''/* SDK fixture: caller identity 文档. */
import type WantParams from './@ohos.app.ability.WantParams';
export default class Want {
  /**
   * System-assigned values. Manual settings do not take effect.
   * ohos.aafwk.param.callerBundleName: string, caller bundle name.
   * ohos.aafwk.param.callerUid: number, caller UID.
   * ohos.aafwk.param.callerToken: string, caller access token.
   */
  parameters?: Record<string, Object>;
}
'''

MANAGER_SOURCE = '''/* SDK fixture: installed-self lookup. */
import type { BundleInfo } from './bundleManager/BundleInfo';
import type { AsyncCallback } from './@ohos.base';
declare namespace bundleManager {
  export enum BundleFlag {
    GET_BUNDLE_INFO_DEFAULT = 0x00000000,
    GET_BUNDLE_INFO_WITH_APPLICATION = 0x00000001,
  }
  function getBundleInfoForSelf(bundleFlags: number): Promise<BundleInfo>;
  function getBundleInfoForSelf(bundleFlags: number, callback: AsyncCallback<BundleInfo>): void;
  function getBundleInfoForSelfSync(bundleFlags: number): BundleInfo;
}
export default bundleManager;
'''

BUNDLE_SOURCE = '''/* SDK fixture: installed bundle fields. */
import type { ApplicationInfo } from './ApplicationInfo';
export interface BundleInfo {
  name: string;
  versionCode: number;
  appInfo: ApplicationInfo;
}
'''

APPLICATION_SOURCE = '''/* SDK fixture: installed application fields. */
export interface ApplicationInfo {
  uid: number;
  accessTokenId: number;
}
'''

SOURCES = {
    WANT_PATH: WANT_SOURCE,
    MANAGER_PATH: MANAGER_SOURCE,
    BUNDLE_PATH: BUNDLE_SOURCE,
    APPLICATION_PATH: APPLICATION_SOURCE,
}

EXPECTED_MATCHES = {
    WANT_PATH: {
        'Want.parameters': ('Record<string,Object>', 10, 10),
        'Want.systemAssigned': ('system-assigned', 5, 5),
        'Want.ohos.aafwk.param.callerBundleName': ('string', 6, 6),
        'Want.ohos.aafwk.param.callerUid': ('number', 7, 7),
        'Want.ohos.aafwk.param.callerToken': ('string', 8, 8),
    },
    MANAGER_PATH: {
        'bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT': ('0', 6, 6),
        'bundleManager.BundleFlag.GET_BUNDLE_INFO_WITH_APPLICATION': ('1', 7, 7),
        'bundleManager.getBundleInfoForSelf.promise': ('Promise<BundleInfo>', 9, 9),
        'bundleManager.getBundleInfoForSelf.callback': ('void', 10, 10),
        'bundleManager.getBundleInfoForSelfSync': ('BundleInfo', 11, 11),
    },
    BUNDLE_PATH: {
        'BundleInfo.name': ('string', 4, 4),
        'BundleInfo.versionCode': ('number', 5, 5),
        'BundleInfo.appInfo': ('ApplicationInfo', 6, 6),
    },
    APPLICATION_PATH: {
        'ApplicationInfo.uid': ('number', 3, 3),
        'ApplicationInfo.accessTokenId': ('number', 4, 4),
    },
}


class SDKIdentityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='ohos-sdk-identity-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sdk = self.root / 'sdk'
        self.report = self.root / 'reports' / 'identity.json'
        self.source_bytes = {}
        # CRLF and non-ASCII bytes distinguish raw-file hashing from a decoded
        # or newline-normalized reconstruction of the same declarations.
        for relative, source in SOURCES.items():
            self.write_source(relative, source.replace('\n', '\r\n').encode('utf-8'))
        self.write_metadata(b'{\r\n  "data": {"apiVersion": 26}, "fixture": "SDK"\r\n}\r\n')

    def source_path(self, relative):
        return self.sdk / SOURCE_ROOT / relative

    def write_source(self, relative, raw):
        if isinstance(raw, str):
            raw = raw.encode('utf-8')
        path = self.source_path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        self.source_bytes[relative] = raw
        return path

    def write_metadata(self, raw):
        self.metadata_bytes = raw
        path = self.sdk / METADATA_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def collect(self, **changes):
        options = {
            'sdk_home': self.sdk,
            'report_path': self.report,
            'sdk_release': SDK_RELEASE,
            'archive_sha256': ARCHIVE_SHA256,
            'expected_api': EXPECTED_API,
        }
        options.update(changes)
        return identity.collect_sdk_identity(**options)

    def read_report(self):
        raw = self.report.read_bytes()
        self.assertLessEqual(len(raw), REPORT_BYTES)
        report = json.loads(raw.decode('utf-8'))
        self.assertEqual(report['schema'], 1)
        self.assertEqual(report['sourceRoot'], SOURCE_ROOT)
        self.assertEqual(report['sdk'], {
            'release': SDK_RELEASE,
            'archiveSha256': ARCHIVE_SHA256,
            'expectedApi': EXPECTED_API,
        })
        self.assertEqual(report['limits'], {
            'fileBytes': FILE_BYTES,
            'excerptLinesPerFile': EXCERPT_LINES,
            'excerptBytesPerFile': EXCERPT_BYTES,
            'reportBytes': REPORT_BYTES,
        })
        # Inspect structured path fields as well as serialization: neither
        # host paths nor rejected external source contents belong in evidence.
        self.assertNotIn(str(self.root), raw.decode('utf-8'))
        for row in [report.get('metadata'), *report['declarations'], report.get('error')]:
            if row is None or not row.get('path'):
                continue
            relative = row['path']
            self.assertFalse(PurePosixPath(relative).is_absolute())
            self.assertNotIn('..', PurePosixPath(relative).parts)
            self.assertNotIn('\\', relative)
            self.assertNotIn(':', relative)
        return report

    def record(self, report, relative):
        matches = [row for row in report['declarations']
                   if row['path'] == f'{SOURCE_ROOT}/{relative}']
        self.assertEqual(len(matches), 1, relative)
        return matches[0]

    def assert_record(self, record, relative, expected=None):
        raw = self.source_bytes[relative]
        self.assertEqual(record['path'], f'{SOURCE_ROOT}/{relative}')
        self.assertEqual(record['bytes'], len(raw))
        self.assertEqual(record['sha256'], hashlib.sha256(raw).hexdigest())
        lines = raw.decode('utf-8').splitlines()
        numbers = [item['line'] for item in record['excerpts']]
        self.assertEqual(numbers, sorted(set(numbers)))
        self.assertLessEqual(len(numbers), EXCERPT_LINES)
        self.assertLessEqual(sum(len(item['text'].encode('utf-8'))
                                 for item in record['excerpts']), EXCERPT_BYTES)
        for item in record['excerpts']:
            self.assertIs(type(item['line']), int)
            self.assertGreaterEqual(item['line'], 1)
            self.assertLessEqual(item['line'], len(lines))
            self.assertEqual(item['text'], lines[item['line'] - 1])
        for match in record['matches']:
            self.assertIs(type(match['lineStart']), int)
            self.assertIs(type(match['lineEnd']), int)
            self.assertGreaterEqual(match['lineStart'], 1)
            self.assertGreaterEqual(match['lineEnd'], match['lineStart'])
            self.assertLessEqual(match['lineEnd'], len(lines))
        if expected is not None:
            observed = {}
            for match in record['matches']:
                self.assertNotIn(match['symbol'], observed)
                observed[match['symbol']] = (match['type'], match['lineStart'], match['lineEnd'])
            self.assertEqual(observed, expected)
            required_lines = {number for _, start, end in expected.values()
                              for number in range(start, end + 1)}
            self.assertTrue(required_lines.issubset(numbers))

    def assert_failure(self, code, relative=None, symbol=None, **changes):
        with self.assertRaises(identity.SDKIdentityError) as caught:
            self.collect(**changes)
        error = caught.exception
        self.assertEqual(error.code, code)
        self.assertIsInstance(error.path, str)
        self.assertIsInstance(error.symbol, str)
        if relative is not None:
            self.assertEqual(error.path, relative)
        if symbol is not None:
            self.assertEqual(error.symbol, symbol)
        report = self.read_report()
        self.assertEqual(report['status'], 'failure')
        self.assertEqual(report['error'], {
            'code': error.code, 'path': error.path, 'symbol': error.symbol,
        })
        return report

    def test_success_retains_exact_raw_hashes_and_numbered_relative_evidence(self):
        result = self.collect()
        retained = self.read_report()
        self.assertEqual(result, retained)
        self.assertEqual(result['status'], 'success')
        self.assertNotIn('error', result)
        self.assertEqual(result['metadata'], {
            'path': METADATA_PATH,
            'bytes': len(self.metadata_bytes),
            'sha256': hashlib.sha256(self.metadata_bytes).hexdigest(),
            'apiVersion': EXPECTED_API,
        })
        self.assertEqual([row['path'] for row in result['declarations']],
                         [f'{SOURCE_ROOT}/{path}' for path in DECLARATION_PATHS])
        self.assertTrue(result['limitations'])
        self.assertTrue(all(isinstance(item, str) and item for item in result['limitations']))
        for relative in DECLARATION_PATHS:
            self.assert_record(self.record(result, relative), relative, EXPECTED_MATCHES[relative])

    def test_raw_hash_changes_for_a_non_declaration_byte_change(self):
        first = self.collect()
        before = self.record(first, WANT_PATH)
        self.write_source(WANT_PATH, self.source_bytes[WANT_PATH] + b'// trailing fixture comment\r\n')
        second = self.collect()
        after = self.record(second, WANT_PATH)
        self.assertNotEqual(before['sha256'], after['sha256'])
        self.assertEqual(before['matches'], after['matches'])
        self.assert_record(after, WANT_PATH, EXPECTED_MATCHES[WANT_PATH])

    def test_canonical_metadata_integer_and_numeric_string_are_accepted(self):
        for value in (26, '26'):
            with self.subTest(apiVersion=value):
                self.write_metadata(json.dumps({'data': {'apiVersion': value}}).encode('utf-8'))
                report = self.collect()
                self.assertEqual(report['metadata']['apiVersion'], EXPECTED_API)
                self.assertIs(type(report['metadata']['apiVersion']), int)
                self.assertEqual(report['metadata']['sha256'],
                                 hashlib.sha256(self.metadata_bytes).hexdigest())

    def test_numeric_aliases_and_readonly_fields_keep_the_observed_sdk_types(self):
        self.write_source(MANAGER_PATH, MANAGER_SOURCE.replace('bundleFlags: number', 'bundleFlags: int'))
        self.write_source(BUNDLE_PATH, BUNDLE_SOURCE.replace('versionCode: number;',
                                                           'readonly versionCode: long;'))
        self.write_source(APPLICATION_PATH, APPLICATION_SOURCE.replace('uid: number;', 'readonly uid: int;')
                          .replace('accessTokenId: number;', 'readonly accessTokenId: long;'))
        report = self.collect()
        for relative, expected in ((BUNDLE_PATH, {'BundleInfo.versionCode': 'long'}),
                                   (APPLICATION_PATH, {'ApplicationInfo.uid': 'int',
                                                       'ApplicationInfo.accessTokenId': 'long'})):
            record = self.record(report, relative)
            observed = {row['symbol']: row['type'] for row in record['matches']}
            for symbol, type_name in expected.items():
                self.assertEqual(observed[symbol], type_name)
            self.assert_record(record, relative)

    def test_official_dynamic_and_static_variants_retain_each_documented_fact(self):
        static_block = '''  /**
   * System-assigned values. Manual settings do not take effect.
   * ohos.aafwk.param.callerBundleName: string, caller bundle name.
   * ohos.aafwk.param.callerUid: number, caller UID.
   * ohos.aafwk.param.callerToken: string, caller access token.
   */
  parameters?: Record<string, RecordData>;
'''
        self.write_source(WANT_PATH, WANT_SOURCE.removesuffix('}\n') + static_block + '}\n')
        self.write_source(BUNDLE_PATH, BUNDLE_SOURCE.replace(
            '  appInfo: ApplicationInfo;\n',
            '  appInfo: ApplicationInfo;\n  appInfo: ApplicationInfo | null;\n'))
        report = self.collect()
        want = self.record(report, WANT_PATH)
        self.assert_record(want, WANT_PATH)
        observed = {(row['symbol'], row['variant']):
                    (row['type'], row['lineStart'], row['lineEnd'])
                    for row in want['matches']}
        expected = {(symbol, 'dynamic'): value
                    for symbol, value in EXPECTED_MATCHES[WANT_PATH].items()}
        expected.update({
            ('Want.parameters', 'static'): ('Record<string,RecordData>', 17, 17),
            ('Want.systemAssigned', 'static'): ('system-assigned', 12, 12),
            ('Want.ohos.aafwk.param.callerBundleName', 'static'): ('string', 13, 13),
            ('Want.ohos.aafwk.param.callerUid', 'static'): ('number', 14, 14),
            ('Want.ohos.aafwk.param.callerToken', 'static'): ('string', 15, 15),
        })
        self.assertEqual(len(want['matches']), 10)
        self.assertEqual(observed, expected)
        bundle = self.record(report, BUNDLE_PATH)
        self.assert_record(bundle, BUNDLE_PATH)
        app_info = [row for row in bundle['matches'] if row['symbol'] == 'BundleInfo.appInfo']
        self.assertEqual([(row['type'], row['lineStart'], row['lineEnd']) for row in app_info],
                         [('ApplicationInfo', 6, 6), ('ApplicationInfo|null', 7, 7)])

    def test_official_want_docs_preserve_wrapped_uid_and_ignore_cross_device_mentions(self):
        # Source-shaped excerpt from the same official Want class cited above.
        # The cross-device note mentions the keys again without declaring facts.
        doc = '''  /**
   * List of parameters in the Want object.
   *
   * 1. The values of the following keys are assigned by the system. Manual settings do not take effect, since the
   * system automatically changes the values to the actual values during data transfer.
   *
   * - **ohos.aafwk.param.callerBundleName**: bundle name of the caller. The value is a string.
   * - **ohos.aafwk.param.callerToken**: token of the caller. The value is a string.
   * - **ohos.aafwk.param.callerUid**: UID in [BundleInfo]{@link ./bundleManager/BundleInfo:BundleInfo}, that is,
   * the application's UID in the bundle information. The value is a number.
   *
   * **NOTE**
   *
   * In cross-device scenarios, the following fields do not take effect and cannot be used for identity or permission
   * verification: **ohos.aafwk.param.callerPid**, **ohos.aafwk.param.callerToken**, and **ohos.aafwk.param.callerUid**.
   */
'''
        source = ('export default class Want {\n'
                  + doc + '  parameters?: Record<string, Object>;\n'
                  + doc + '  parameters?: Record<string, RecordData>;\n}\n')
        self.write_source(WANT_PATH, source)
        result = self.collect()
        self.assertEqual(result, self.read_report())
        self.assertEqual(result['status'], 'success')
        want = self.record(result, WANT_PATH)
        self.assert_record(want, WANT_PATH)
        expected = {
            ('Want.parameters', 'dynamic'): ('Record<string,Object>', 18, 18),
            ('Want.systemAssigned', 'dynamic'): ('system-assigned', 5, 5),
            ('Want.ohos.aafwk.param.callerBundleName', 'dynamic'): ('string', 8, 8),
            ('Want.ohos.aafwk.param.callerUid', 'dynamic'): ('number', 10, 11),
            ('Want.ohos.aafwk.param.callerToken', 'dynamic'): ('string', 9, 9),
            ('Want.parameters', 'static'): ('Record<string,RecordData>', 35, 35),
            ('Want.systemAssigned', 'static'): ('system-assigned', 22, 22),
            ('Want.ohos.aafwk.param.callerBundleName', 'static'): ('string', 25, 25),
            ('Want.ohos.aafwk.param.callerUid', 'static'): ('number', 27, 28),
            ('Want.ohos.aafwk.param.callerToken', 'static'): ('string', 26, 26),
        }
        self.assertEqual(len(want['matches']), 10)
        self.assertEqual({(row['symbol'], row['variant']):
                          (row['type'], row['lineStart'], row['lineEnd'])
                          for row in want['matches']}, expected)
        # Include both UID lines without selecting the later cross-device note.
        selected = [5, 8, 9, 10, 11, 18, 22, 25, 26, 27, 28, 35]
        lines = source.splitlines()
        self.assertEqual(want['excerpts'], [
            {'line': number, 'text': lines[number - 1]} for number in selected
        ])

    def test_interface_want_remains_a_supported_compatibility_shape(self):
        source = WANT_SOURCE.replace('export default class Want {', 'interface Want {')
        source += 'export default Want;\n'
        self.write_source(WANT_PATH, source)
        report = self.collect()
        self.assert_record(self.record(report, WANT_PATH), WANT_PATH, EXPECTED_MATCHES[WANT_PATH])

    def test_duplicate_class_or_interface_want_is_ambiguous_in_either_order(self):
        for duplicate in ('class Want {\n}\n', 'interface Want {\n}\n'):
            for first in (False, True):
                with self.subTest(duplicate=duplicate, duplicate_first=first):
                    source = duplicate + WANT_SOURCE if first else WANT_SOURCE + duplicate
                    self.write_source(WANT_PATH, source)
                    self.assert_failure('ambiguous_declaration', f'{SOURCE_ROOT}/{WANT_PATH}', 'Want')

    def test_duplicate_interface_want_is_ambiguous(self):
        source = WANT_SOURCE.replace('export default class Want {', 'interface Want {')
        source += 'interface Want {\n}\nexport default Want;\n'
        self.write_source(WANT_PATH, source)
        self.assert_failure('ambiguous_declaration', f'{SOURCE_ROOT}/{WANT_PATH}', 'Want')

    def test_multiline_type_has_an_exact_inclusive_source_range(self):
        self.write_source(APPLICATION_PATH, APPLICATION_SOURCE.replace(
            '  uid: number;', '  uid:\n    number\n  ;'))
        report = self.collect()
        self.assert_record(self.record(report, APPLICATION_PATH), APPLICATION_PATH, {
            'ApplicationInfo.uid': ('number', 3, 5),
            'ApplicationInfo.accessTokenId': ('number', 6, 6),
        })

    def test_missing_fixed_file_does_not_fall_back_to_a_neighboring_tree(self):
        target = self.source_path(APPLICATION_PATH)
        target.rename(target.with_name('ApplicationInfo.backup.d.ts'))
        self.assert_failure('missing_file', f'{SOURCE_ROOT}/{APPLICATION_PATH}')

    def test_each_required_declaration_is_observed_in_its_actual_named_scope(self):
        cases = (
            (WANT_PATH, '  parameters?: Record<string, Object>;\n', 'Want.parameters'),
            (MANAGER_PATH, '    GET_BUNDLE_INFO_DEFAULT = 0x00000000,\n',
             'bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT'),
            (MANAGER_PATH, '    GET_BUNDLE_INFO_WITH_APPLICATION = 0x00000001,\n',
             'bundleManager.BundleFlag.GET_BUNDLE_INFO_WITH_APPLICATION'),
            (MANAGER_PATH, '  function getBundleInfoForSelf(bundleFlags: number): Promise<BundleInfo>;\n',
             'bundleManager.getBundleInfoForSelf.promise'),
            (MANAGER_PATH, '  function getBundleInfoForSelf(bundleFlags: number, callback: AsyncCallback<BundleInfo>): void;\n',
             'bundleManager.getBundleInfoForSelf.callback'),
            (MANAGER_PATH, '  function getBundleInfoForSelfSync(bundleFlags: number): BundleInfo;\n',
             'bundleManager.getBundleInfoForSelfSync'),
            (BUNDLE_PATH, '  name: string;\n', 'BundleInfo.name'),
            (BUNDLE_PATH, '  versionCode: number;\n', 'BundleInfo.versionCode'),
            (BUNDLE_PATH, '  appInfo: ApplicationInfo;\n', 'BundleInfo.appInfo'),
            (APPLICATION_PATH, '  uid: number;\n', 'ApplicationInfo.uid'),
            (APPLICATION_PATH, '  accessTokenId: number;\n', 'ApplicationInfo.accessTokenId'),
        )
        for relative, declaration, symbol in cases:
            with self.subTest(symbol=symbol):
                source = SOURCES[relative].replace(declaration, '')
                # Real declaration shapes in a comment and an unrelated
                # named scope must not repair the missing authoritative API.
                decoy = f'interface Unrelated {{\n{declaration}}}\n'
                if relative == MANAGER_PATH:
                    if 'GET_BUNDLE_INFO_' in declaration:
                        decoy = ('declare namespace Unrelated {\n  enum BundleFlag {\n'
                                 + declaration + '  }\n}\n')
                    else:
                        decoy = f'declare namespace Unrelated {{\n{declaration}}}\n'
                source += f'/*\n{declaration}*/\n{decoy}'
                self.write_source(relative, source)
                try:
                    self.assert_failure('missing_declaration', f'{SOURCE_ROOT}/{relative}', symbol)
                finally:
                    self.write_source(relative, SOURCES[relative])

    def test_nested_shadow_interface_does_not_supply_application_identity(self):
        source = APPLICATION_SOURCE.replace('  accessTokenId: number;\n', '')
        source += ('declare namespace Unrelated {\n'
                   '  interface ApplicationInfo {\n'
                   '    accessTokenId: number;\n'
                   '  }\n}\n')
        self.write_source(APPLICATION_PATH, source)
        self.assert_failure('missing_declaration', f'{SOURCE_ROOT}/{APPLICATION_PATH}',
                            'ApplicationInfo.accessTokenId')

    def test_wrong_property_types_flag_values_and_return_shapes_fail(self):
        cases = (
            (WANT_PATH, 'Record<string, Object>', 'Map<string, Object>', 'Want.parameters'),
            (MANAGER_PATH, 'GET_BUNDLE_INFO_DEFAULT = 0x00000000',
             'GET_BUNDLE_INFO_DEFAULT = 2', 'bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT'),
            (MANAGER_PATH, 'GET_BUNDLE_INFO_WITH_APPLICATION = 0x00000001',
             'GET_BUNDLE_INFO_WITH_APPLICATION = 0',
             'bundleManager.BundleFlag.GET_BUNDLE_INFO_WITH_APPLICATION'),
            (MANAGER_PATH, '): Promise<BundleInfo>;', '): Promise<ApplicationInfo>;',
             'bundleManager.getBundleInfoForSelf.promise'),
            (MANAGER_PATH, 'getBundleInfoForSelf(bundleFlags: number): Promise<BundleInfo>',
             'getBundleInfoForSelf(bundleFlags: string): Promise<BundleInfo>',
             'bundleManager.getBundleInfoForSelf.promise'),
            (MANAGER_PATH, 'callback: AsyncCallback<BundleInfo>): void',
             'callback: AsyncCallback<string>): void', 'bundleManager.getBundleInfoForSelf.callback'),
            (MANAGER_PATH, 'getBundleInfoForSelfSync(bundleFlags: number): BundleInfo',
             'getBundleInfoForSelfSync(bundleFlags: string): BundleInfo',
             'bundleManager.getBundleInfoForSelfSync'),
            (BUNDLE_PATH, 'versionCode: number;', 'versionCode: string;', 'BundleInfo.versionCode'),
            (BUNDLE_PATH, 'name: string;', 'name: number;', 'BundleInfo.name'),
            (BUNDLE_PATH, 'appInfo: ApplicationInfo;', 'appInfo: string;', 'BundleInfo.appInfo'),
            (APPLICATION_PATH, 'uid: number;', 'uid: string;', 'ApplicationInfo.uid'),
            (APPLICATION_PATH, 'accessTokenId: number;', 'accessTokenId: string;',
             'ApplicationInfo.accessTokenId'),
        )
        for relative, old, new, symbol in cases:
            with self.subTest(symbol=symbol):
                self.write_source(relative, SOURCES[relative].replace(old, new))
                try:
                    self.assert_failure('declaration_mismatch', f'{SOURCE_ROOT}/{relative}', symbol)
                finally:
                    self.write_source(relative, SOURCES[relative])

    def test_duplicate_and_conflicting_declarations_are_ambiguous(self):
        cases = (
            (WANT_PATH, '  parameters?: Record<string, Object>;\n',
             '  parameters?: Record<string, Object>;\n', 'Want.parameters'),
            (BUNDLE_PATH, '  versionCode: number;\n', '  versionCode: number;\n',
             'BundleInfo.versionCode'),
            (APPLICATION_PATH, '  uid: number;\n', '  uid: string;\n', 'ApplicationInfo.uid'),
            (MANAGER_PATH, '  function getBundleInfoForSelfSync(bundleFlags: number): BundleInfo;\n',
             '  function getBundleInfoForSelfSync(bundleFlags: number): BundleInfo;\n',
             'bundleManager.getBundleInfoForSelfSync'),
        )
        for relative, declaration, duplicate, symbol in cases:
            with self.subTest(symbol=symbol):
                self.write_source(relative, SOURCES[relative].replace(declaration, declaration + duplicate))
                try:
                    self.assert_failure('ambiguous_declaration', f'{SOURCE_ROOT}/{relative}', symbol)
                finally:
                    self.write_source(relative, SOURCES[relative])

    def test_caller_token_id_cannot_replace_the_documented_caller_token(self):
        self.write_source(WANT_PATH, WANT_SOURCE.replace('param.callerToken:', 'param.callerTokenId:'))
        self.assert_failure('missing_declaration', f'{SOURCE_ROOT}/{WANT_PATH}',
                            'Want.ohos.aafwk.param.callerToken')

    def test_duplicate_documented_caller_fact_is_not_counted_as_a_variant(self):
        line = '   * ohos.aafwk.param.callerUid: number, caller UID.\n'
        self.write_source(WANT_PATH, WANT_SOURCE.replace(line, line + line))
        self.assert_failure('ambiguous_declaration', f'{SOURCE_ROOT}/{WANT_PATH}',
                            'Want.ohos.aafwk.param.callerUid')

    def test_wrong_caller_documentation_type_is_not_normalized_into_a_runtime_claim(self):
        self.write_source(WANT_PATH, WANT_SOURCE.replace('param.callerToken: string',
                                                        'param.callerToken: number'))
        self.assert_failure('declaration_mismatch', f'{SOURCE_ROOT}/{WANT_PATH}',
                            'Want.ohos.aafwk.param.callerToken')

    def test_caller_fact_without_system_assignment_is_not_identity_evidence(self):
        self.write_source(WANT_PATH, WANT_SOURCE.replace(
            '   * System-assigned values. Manual settings do not take effect.\n', ''))
        self.assert_failure('missing_declaration', f'{SOURCE_ROOT}/{WANT_PATH}', 'Want.systemAssigned')

    def test_invalid_utf8_is_not_lossily_repaired_and_keeps_raw_identity(self):
        raw = self.source_bytes[APPLICATION_PATH] + b'// invalid byte: \xff\n'
        self.write_source(APPLICATION_PATH, raw)
        report = self.assert_failure('invalid_utf8', f'{SOURCE_ROOT}/{APPLICATION_PATH}')
        row = self.record(report, APPLICATION_PATH)
        self.assertEqual(row['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(row['bytes'], len(raw))

    def test_oversized_source_is_rejected_before_unbounded_evidence_is_collected(self):
        raw = APPLICATION_SOURCE.encode('utf-8') + b' ' * FILE_BYTES
        self.write_source(APPLICATION_PATH, raw)
        report = self.assert_failure('source_too_large', f'{SOURCE_ROOT}/{APPLICATION_PATH}')
        for relative in DECLARATION_PATHS[:3]:
            self.assert_record(self.record(report, relative), relative, EXPECTED_MATCHES[relative])
        # A file rejected at the read budget need not have a full hash. It must
        # never contribute matches or excerpts based on a truncated prefix.
        for row in report['declarations']:
            if row['path'] == f'{SOURCE_ROOT}/{APPLICATION_PATH}':
                self.assertEqual(row['matches'], [])
                self.assertEqual(row['excerpts'], [])

    def test_excerpts_select_evidence_instead_of_copying_the_entire_source(self):
        prefix = '// unrelated SDK documentation 文档\n' * 120
        suffix = '// trailing SDK documentation\n' * 120
        self.write_source(APPLICATION_PATH, prefix + APPLICATION_SOURCE + suffix)
        report = self.collect()
        record = self.record(report, APPLICATION_PATH)
        self.assert_record(record, APPLICATION_PATH, {
            'ApplicationInfo.uid': ('number', 123, 123),
            'ApplicationInfo.accessTokenId': ('number', 124, 124),
        })
        self.assertLess(len(record['excerpts']), len((prefix + APPLICATION_SOURCE + suffix).splitlines()))

    def test_one_overlong_evidence_line_fails_with_a_bounded_partial_report(self):
        source = APPLICATION_SOURCE.replace('  uid: number;',
                                             '  uid: number; // ' + '界' * 3000)
        self.write_source(APPLICATION_PATH, source)
        self.assert_failure('excerpt_limit', f'{SOURCE_ROOT}/{APPLICATION_PATH}')

    def test_multiline_evidence_over_the_line_limit_retains_only_bounded_failure_evidence(self):
        source = APPLICATION_SOURCE.replace(
            '  uid: number;', '  uid:\n' + '\n' * (EXCERPT_LINES + 1) + '    number;')
        self.write_source(APPLICATION_PATH, source)
        report = self.assert_failure('excerpt_limit', f'{SOURCE_ROOT}/{APPLICATION_PATH}')
        failed = self.record(report, APPLICATION_PATH)
        self.assert_record(failed, APPLICATION_PATH)
        self.assertEqual(failed['excerpts'], [])

    def test_utf8_byte_budget_applies_to_all_excerpt_lines_not_each_line_separately(self):
        source = APPLICATION_SOURCE.replace('  uid: number;',
                                             '  uid: number; // ' + '界' * 1500)
        source = source.replace('  accessTokenId: number;',
                                '  accessTokenId: number; // ' + '界' * 1500)
        self.write_source(APPLICATION_PATH, source)
        self.assert_failure('excerpt_limit', f'{SOURCE_ROOT}/{APPLICATION_PATH}')

    def test_metadata_api_mismatch_retains_metadata_hash_without_scanning_declarations(self):
        self.write_metadata(b'{"data":{"apiVersion":25}}')
        report = self.assert_failure('metadata_api_mismatch', METADATA_PATH)
        self.assertEqual(report['metadata']['sha256'], hashlib.sha256(self.metadata_bytes).hexdigest())
        self.assertEqual(report['declarations'], [])

    def test_metadata_requires_strict_unambiguous_canonical_integer_json(self):
        invalid = (
            b'{"data":{"apiVersion":true}}',
            b'{"data":{"apiVersion":26.0}}',
            b'{"data":{"apiVersion":2.6e1}}',
            b'{"data":{"apiVersion":"026"}}',
            b'{"data":{"apiVersion":"+26"}}',
            b'{"data":{"apiVersion":" 26"}}',
            b'{"data":{"apiVersion":0}}',
            b'{"data":{"apiVersion":-26}}',
            b'{"data":{"apiVersion":26,"apiVersion":26}}',
            b'{"data":{"apiVersion":26},"data":{"apiVersion":26}}',
            b'{"data":{"apiVersion":NaN}}',
            b'{"data":{"apiVersion":Infinity}}',
            b'{"data":{"apiVersion":null}}',
            b'{"data":{}}',
            b'[]',
            b'{"data":{"apiVersion":26}} trailing',
        )
        for raw in invalid:
            with self.subTest(metadata=raw):
                self.write_metadata(raw)
                report = self.assert_failure('invalid_metadata', METADATA_PATH)
                self.assertEqual(report['metadata']['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(report['declarations'], [])

    def test_missing_metadata_and_nonregular_source_retain_failure_reports(self):
        (self.sdk / METADATA_PATH).unlink()
        self.assert_failure('missing_file', METADATA_PATH)
        self.write_metadata(self.metadata_bytes)
        target = self.source_path(APPLICATION_PATH)
        target.unlink()
        target.mkdir()
        self.assert_failure('unsafe_path', f'{SOURCE_ROOT}/{APPLICATION_PATH}')

    def test_late_parse_failure_preserves_completed_files_and_failed_file_hash(self):
        self.collect()
        self.write_source(APPLICATION_PATH, APPLICATION_SOURCE.replace('  accessTokenId: number;\n', ''))
        report = self.assert_failure('missing_declaration', f'{SOURCE_ROOT}/{APPLICATION_PATH}',
                                     'ApplicationInfo.accessTokenId')
        self.assertEqual(len(report['declarations']), 4)
        for relative in DECLARATION_PATHS[:3]:
            self.assert_record(self.record(report, relative), relative, EXPECTED_MATCHES[relative])
        failed = self.record(report, APPLICATION_PATH)
        self.assertEqual(failed['sha256'], hashlib.sha256(self.source_bytes[APPLICATION_PATH]).hexdigest())
        self.assertTrue(any(row['symbol'] == 'ApplicationInfo.uid' for row in failed['matches']))

    def test_symlinked_declaration_cannot_read_or_publish_an_external_file(self):
        outside = self.root / 'private.d.ts'
        marker = b'PRIVATE_SOURCE_MUST_NOT_BE_READ'
        outside.write_bytes(marker + b'\n' + APPLICATION_SOURCE.encode('utf-8'))
        target = self.source_path(APPLICATION_PATH)
        target.unlink()
        target.symlink_to(outside)
        report = self.assert_failure('unsafe_path', f'{SOURCE_ROOT}/{APPLICATION_PATH}')
        retained = self.report.read_bytes()
        self.assertNotIn(marker, retained)
        self.assertNotIn(hashlib.sha256(outside.read_bytes()).hexdigest(), retained.decode('utf-8'))
        self.assertFalse(any(row['path'] == f'{SOURCE_ROOT}/{APPLICATION_PATH}'
                             for row in report['declarations']))

    def test_symlinked_source_directory_and_sdk_home_fail_closed(self):
        target = self.source_path('bundleManager')
        moved = self.root / 'outside-bundleManager'
        target.rename(moved)
        target.symlink_to(moved, target_is_directory=True)
        self.assert_failure('unsafe_path')
        alias = self.root / 'sdk-alias'
        alias.symlink_to(self.sdk, target_is_directory=True)
        self.assert_failure('unsafe_path', sdk_home=alias)

    def test_metadata_symlink_and_hardlinked_declaration_are_rejected(self):
        metadata = self.sdk / METADATA_PATH
        saved_metadata = self.root / 'outside-metadata.json'
        metadata.rename(saved_metadata)
        metadata.symlink_to(saved_metadata)
        self.assert_failure('unsafe_path', METADATA_PATH)
        metadata.unlink()
        metadata.write_bytes(self.metadata_bytes)
        target = self.source_path(APPLICATION_PATH)
        linked = self.root / 'application-hardlink.d.ts'
        os.link(target, linked)
        self.assert_failure('unsafe_path', f'{SOURCE_ROOT}/{APPLICATION_PATH}')

    def test_lexical_parent_traversal_in_sdk_home_is_rejected(self):
        self.assert_failure('unsafe_path', sdk_home=self.sdk / '..' / 'sdk')

    def test_unsafe_report_targets_are_never_overwritten(self):
        marker = b'preserve existing bytes'
        outside = self.root / 'external-report.json'
        outside.write_bytes(marker)
        linked_report = self.root / 'linked-report.json'
        linked_report.symlink_to(outside)
        inside = self.source_path(WANT_PATH)
        original = inside.read_bytes()
        for report_path in (linked_report, inside, self.sdk / 'identity.json',
                            self.root / 'reports' / '..' / 'identity.json'):
            with self.subTest(report_path=report_path):
                with self.assertRaises(identity.SDKIdentityError) as caught:
                    self.collect(report_path=report_path)
                self.assertEqual(caught.exception.code, 'unsafe_path')
                self.assertEqual(outside.read_bytes(), marker)
                self.assertEqual(inside.read_bytes(), original)
        self.assertFalse((self.sdk / 'identity.json').exists())

    def test_symlinked_report_parent_never_writes_into_its_destination(self):
        outside = self.root / 'outside-reports'
        outside.mkdir()
        parent = self.root / 'linked-reports'
        parent.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(identity.SDKIdentityError) as caught:
            self.collect(report_path=parent / 'identity.json')
        self.assertEqual(caught.exception.code, 'unsafe_path')
        self.assertFalse((outside / 'identity.json').exists())

    def test_non_hosted_call_fails_before_reading_or_writing_sdk_evidence(self):
        self.collect()
        before = self.report.read_bytes()
        with mock.patch.dict(os.environ, {'GITHUB_ACTIONS': ''}):
            with self.assertRaises(identity.SDKIdentityError) as caught:
                self.collect()
        self.assertEqual(caught.exception.code, 'hosted_only')
        self.assertEqual(self.report.read_bytes(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
