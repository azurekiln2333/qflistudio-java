#!/usr/bin/env python3
"""Hosted Linux fixtures plus read-back of the actual selected HOS_SDK_HOME.

Run immediately after setup-ohos on the GitHub runner. Fixtures are isolated
under runner temporary storage. No SDK restore, compiler or device is invoked.
The selected-SDK suite requires HOS_SDK_HOME; it never substitutes fixture SDKs
for that gate. Run with ``python -B tools/ci_ohos_sdk_ports_tests.py``.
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
    raise SystemExit('Run SDK port fixtures on GitHub-hosted Linux only')

import ci_ohos_sdk_ports as ports


SOURCE_ROOT = 'default/openharmony/ets/api'
METADATA_PATH = 'default/sdk-pkg.json'
WANT = '@ohos.app.ability.wantConstant.d.ts'
LEGACY_WANT = '@ohos.ability.wantConstant.d.ts'
URI = '@ohos.file.fileuri.d.ts'
IO = '@ohos.file.fs.d.ts'
CLOCK = '@ohos.systemDateTime.d.ts'
MANAGER = '@ohos.application.uriPermissionManager.d.ts'
SHORT_MANAGER = '@ohos.uriPermissionManager.d.ts'
SHARE = '@ohos.fileshare.d.ts'
PATHS = (WANT, LEGACY_WANT, URI, IO, CLOCK, MANAGER, SHORT_MANAGER, SHARE)

# Deliberately small source-shaped declarations, not a substitute SDK. CRLF,
# non-ASCII comments, callback/sync overloads and wrappers are varied below.
WANT_SOURCE = '''declare namespace wantConstant {
  export enum Flags {
    /** Temporarily grants the receiver read permission for the URI. */
    FLAG_AUTH_READ_URI_PERMISSION = 0x00000001,
  }
}
export default wantConstant;
'''
URI_SOURCE = '''/** @syscap SystemCapability.FileManagement.AppFileService */
declare namespace fileUri {
  /**
   * Get the URI from a path in the app sandbox. 文档
   * @since 9
   */
  function getUriFromPath(path: string): string;
}
export default fileUri;
'''
IO_SOURCE = '''declare namespace fileIo {
  /** @since 9 */
  function open(path: string, mode?: number): Promise<File>;
  function open(path: string, callback: AsyncCallback<File>): void;
  function openSync(path: string, mode?: number): File;
  function read(fd: number, buffer: ArrayBuffer, options?: ReadOptions): Promise<number>;
  function read(fd: number, buffer: ArrayBuffer, callback: AsyncCallback<number>): void;
  function readSync(fd: number, buffer: ArrayBuffer, options?: ReadOptions): number;
  function close(file: number | File): Promise<void>;
  function close(file: number | File, callback: AsyncCallback<void>): void;
  function closeSync(file: number | File): void;
  function copy(srcUri: string, destUri: string, options?: CopyOptions): Promise<void>;
  function copyFile(src: string | number, dest: string | number, mode?: number): Promise<void>;
  function copyFileSync(src: string | number, dest: string | number, mode?: number): void;
}
export default fileIo;
'''
CLOCK_SOURCE = '''declare namespace systemDateTime {
  enum TimeType {
    /** Milliseconds since startup, including deep sleep. */
    STARTUP = 0,
    ACTIVE = 1,
  }
  /**
   * Obtains elapsed time since startup synchronously.
   * @param { TimeType } timeType - STARTUP or ACTIVE.
   * @param { boolean } [isNanoseconds] - Default false returns milliseconds.
   * @since 10
   */
  function getUptime(timeType: TimeType, isNanoseconds?: boolean): number;
}
export default systemDateTime;
'''
MANAGER_SOURCE = '''declare namespace uriPermissionManager {
  /**
   * Grants file URI permission. Use a URI obtained through getUriFromPath.
   * The permission is revoked when the target application exits.
   * @permission ohos.permission.PROXY_AUTHORIZATION_URI
   * @systemapi hide this for inner system use.
   * @since 10
   */
  function grantUriPermission(uri: string, flag: wantConstant.Flags, targetBundleName: string): Promise<number>;
  /**
   * Revokes the URI permission from the target application.
   * @permission ohos.permission.PROXY_AUTHORIZATION_URI [since 10 - 11]
   * @systemapi hide this for inner system use
   * @since 10
   */
  function revokeUriPermission(uri: string, targetBundleName: string): Promise<number>;
}
export default uriPermissionManager;
'''
SHARE_SOURCE = '''declare namespace fileShare {
  export enum OperationMode {
    READ_MODE = 0b1,
  }
  export interface PolicyInfo {
    uri: string;
    operationMode: number;
  }
  /**
   * @throws { BusinessError } 202 - The caller is not a system application.
   * @systemapi
   * @since 9
   */
  function grantUriPermission(uri: string, bundleName: string, flag: wantConstant.Flags): Promise<void>;
  /**
   * @permission ohos.permission.FILE_ACCESS_PERSIST
   * @since 11
   */
  function persistPermission(policies: Array<PolicyInfo>): Promise<void>;
  /** @permission ohos.permission.FILE_ACCESS_PERSIST */
  function revokePermission(policies: Array<PolicyInfo>): Promise<void>;
  /** @permission ohos.permission.FILE_ACCESS_PERSIST */
  function activatePermission(policies: Array<PolicyInfo>): Promise<void>;
  /** @permission ohos.permission.FILE_ACCESS_PERSIST */
  function deactivatePermission(policies: Array<PolicyInfo>): Promise<void>;
}
export default fileShare;
'''
SOURCES = {WANT: WANT_SOURCE, LEGACY_WANT: WANT_SOURCE, URI: URI_SOURCE,
           IO: IO_SOURCE, CLOCK: CLOCK_SOURCE, MANAGER: MANAGER_SOURCE, SHARE: SHARE_SOURCE}


def row_for(result, relative):
    rows = [row for row in result['declarations'] if row['path'] == SOURCE_ROOT + '/' + relative]
    if len(rows) != 1:
        raise AssertionError('Expected one fixed-path row: ' + relative)
    return rows[0]


def matches(row, symbol, kind=None):
    return [match for match in row['matches']
            if match['symbol'] == symbol and (kind is None or match['kind'] == kind)]


class EvidenceAssertions:
    def assert_report(self, result, sdk, report):
        raw = report.read_bytes()
        self.assertLessEqual(len(raw), 65536)
        self.assertEqual(json.loads(raw.decode('utf-8')), result)
        self.assertEqual(result['schema'], 1)
        self.assertEqual(result['sourceRoot'], SOURCE_ROOT)
        self.assertEqual(result['publicStatus'], 'not_inferred')
        self.assertEqual(result['limits']['fileBytes'], 2 * 1024 * 1024)
        self.assertEqual(result['limits']['reportBytes'], 65536)
        self.assertTrue(result['limitations'])
        self.assertNotIn(str(sdk), raw.decode('utf-8'))
        for row in result['declarations']:
            path = PurePosixPath(row['path'])
            self.assertFalse(path.is_absolute())
            self.assertNotIn('..', path.parts)
            self.assertNotIn('\\', row['path'])
            if row['status'] == 'absent':
                self.assertEqual(row['absence'], 'fixed_path_missing')
                self.assertNotIn('sha256', row)
                self.assertNotIn('bytes', row)
                self.assertEqual(row['matches'], [])
                self.assertEqual(row['excerpts'], [])
                continue
            source = (sdk / path).read_bytes()
            self.assertEqual(row['bytes'], len(source))
            self.assertEqual(row['sha256'], hashlib.sha256(source).hexdigest())
            # Invalid UTF-8 files still have identities in failure reports.
            try:
                lines = source.decode('utf-8', errors='strict').split('\n')
            except UnicodeDecodeError:
                self.assertEqual(row['matches'], [])
                continue
            lines = [line.removesuffix('\r') for line in lines]
            excerpts = row['excerpts']
            numbers = [item['line'] for item in excerpts]
            self.assertEqual(numbers, sorted(set(numbers)))
            self.assertLessEqual(len(excerpts), 384)
            self.assertLessEqual(sum(len(item['text'].encode('utf-8')) for item in excerpts), 24 * 1024)
            for item in excerpts:
                self.assertGreaterEqual(item['line'], 1)
                self.assertLessEqual(item['line'], len(lines))
                self.assertEqual(item['text'], lines[item['line'] - 1])
            for item in row['matches']:
                self.assertEqual(item['publicStatus'], 'not_inferred')
                self.assertLessEqual(len(item['signature'].encode('utf-8')), 2048)
                self.assertGreaterEqual(item['lineStart'], 1)
                self.assertGreaterEqual(item['lineEnd'], item['lineStart'])
                self.assertLessEqual(item['lineEnd'], len(lines))
                spans = [[item['lineStart'], item['lineEnd']], *item['restrictions']]
                for tag, ranges in item['annotations'].items():
                    self.assertNotIn(tag, item['annotationAbsence'])
                    spans.extend(ranges)
                for first, last in spans:
                    self.assertGreaterEqual(first, 1)
                    self.assertGreaterEqual(last, first)
                    self.assertLessEqual(last, len(lines))
                    self.assertTrue(set(range(first, last + 1)).issubset(numbers))
                for first, last in item['documentation']:
                    self.assertGreaterEqual(first, 1)
                    self.assertGreaterEqual(last, first)
                    self.assertLessEqual(last, len(lines))
            for absent in row['absences']:
                self.assertEqual(absent['publicStatus'], 'not_inferred')
        return result

    def assert_symbol(self, result, relative, symbol, kind=None):
        row = row_for(result, relative)
        found = matches(row, symbol, kind)
        self.assertTrue(found, (relative, symbol, row.get('absences')))
        return found


class SDKPortsFixtures(EvidenceAssertions, unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='ohos-sdk-ports-fixtures-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sdk = self.root / 'sdk'
        self.report = self.root / 'reports' / 'ports.json'
        self.metadata = b'{\r\n "data":{"apiVersion":26},"fixture":"not an SDK archive"\r\n}\r\n'
        path = self.sdk / METADATA_PATH
        path.parent.mkdir(parents=True)
        path.write_bytes(self.metadata)
        for relative, source in SOURCES.items():
            self.write_source(relative, source.replace('\n', '\r\n'))

    def path(self, relative):
        return self.sdk / SOURCE_ROOT / relative

    def write_source(self, relative, source):
        path = self.path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode('utf-8') if isinstance(source, str) else source)
        return path

    def collect(self):
        return ports.collect(self.sdk, self.report)

    def retained(self):
        return json.loads(self.report.read_text(encoding='utf-8'))

    def assert_failure(self, code, relative=None, **arguments):
        with self.assertRaises(ports.SDKPortsError) as caught:
            ports.collect(arguments.get('sdk', self.sdk), arguments.get('report', self.report))
        self.assertEqual(caught.exception.code, code)
        self.assertNotIn(str(self.root), str(caught.exception))
        if relative is not None:
            self.assertEqual(caught.exception.path, relative)
        result = self.retained()
        self.assertEqual(result['status'], 'failure')
        self.assertEqual(result['error'], {'code': caught.exception.code,
                                          'path': caught.exception.path,
                                          'symbol': caught.exception.symbol})
        self.assertLessEqual(self.report.stat().st_size, 65536)
        self.assertNotIn(str(self.root), self.report.read_text(encoding='utf-8'))
        return result

    def test_raw_bytes_numbered_excerpts_and_selected_symbols(self):
        result = self.collect()
        self.assert_report(result, self.sdk, self.report)
        self.assertEqual(result['status'], 'success')
        self.assertEqual([row['path'] for row in result['declarations']],
                         [SOURCE_ROOT + '/' + path for path in PATHS])
        self.assertEqual(result['metadata'], {
            'path': METADATA_PATH, 'bytes': len(self.metadata),
            'sha256': hashlib.sha256(self.metadata).hexdigest(), 'apiVersion': 26,
        })
        want = self.assert_symbol(result, WANT, 'wantConstant.Flags.FLAG_AUTH_READ_URI_PERMISSION')[0]
        self.assertEqual(want['signature'], 'FLAG_AUTH_READ_URI_PERMISSION = 0x00000001,')
        self.assertEqual((want['lineStart'], want['lineEnd']), (4, 4))
        for relative, symbol in ((URI, 'fileUri.getUriFromPath'),
                                 (IO, 'fileIo.open'), (IO, 'fileIo.read'), (IO, 'fileIo.close'),
                                 (IO, 'fileIo.copy'), (IO, 'fileIo.copyFile'),
                                 (CLOCK, 'systemDateTime.getUptime'),
                                 (CLOCK, 'systemDateTime.TimeType.STARTUP'),
                                 (MANAGER, 'uriPermissionManager.grantUriPermission'),
                                 (MANAGER, 'uriPermissionManager.revokeUriPermission'),
                                 (SHARE, 'fileShare.PolicyInfo.operationMode')):
            self.assert_symbol(result, relative, symbol)
        self.assertEqual(len(matches(row_for(result, IO), 'fileIo.open', 'function')), 2)
        self.assertEqual(len(matches(row_for(result, IO), 'fileIo.read', 'function')), 2)
        self.assertEqual(row_for(result, SHORT_MANAGER)['status'], 'absent')
        uri = matches(row_for(result, URI), 'fileUri.getUriFromPath')[0]
        self.assertEqual(uri['annotationAbsence'], ['systemapi', 'permission'])
        self.assertEqual(uri['publicStatus'], 'not_inferred')
        self.assertIn({'line': 5, 'text': '   * @since 9'}, row_for(result, URI)['excerpts'])

    def test_restrictions_and_version_ranges_are_preserved_not_reclassified(self):
        result = self.collect()
        for name in ('grantUriPermission', 'revokeUriPermission'):
            item = self.assert_symbol(result, MANAGER, 'uriPermissionManager.' + name)[0]
            self.assertIn('systemapi', item['annotations'])
            self.assertIn('permission', item['annotations'])
            self.assertEqual(item['annotationAbsence'], [])
            self.assertTrue(item['restrictions'])
        retained = self.report.read_text(encoding='utf-8')
        self.assertIn('PROXY_AUTHORIZATION_URI [since 10 - 11]', retained)
        self.assertIn('FILE_ACCESS_PERSIST', retained)
        self.assertIn('not a system application', retained)
        item = self.assert_symbol(result, SHARE, 'fileShare.persistPermission')[0]
        self.assertIn('systemapi', item['annotationAbsence'])
        self.assertIn('permission', item['annotations'])
        self.assertEqual(item['publicStatus'], 'not_inferred')

    def test_adjacent_docs_and_wrapped_restrictions_are_not_dropped(self):
        source = URI_SOURCE.replace('  /**\n', '''  /** @systemapi hide this for inner system use. */
  /**
''').replace('   * @since 9', '''   * @permission ohos.permission.EXAMPLE
   *   and ohos.permission.SECOND [since 10 - 11]
   * @since 9''')
        self.write_source(URI, source)
        result = self.collect()
        item = self.assert_symbol(result, URI, 'fileUri.getUriFromPath')[0]
        self.assertEqual(len(item['documentation']), 2)
        self.assertIn('systemapi', item['annotations'])
        self.assertIn('permission', item['annotations'])
        self.assertIn('and ohos.permission.SECOND [since 10 - 11]', self.report.read_text(encoding='utf-8'))
        self.assert_report(result, self.sdk, self.report)

    def test_namespace_restriction_has_explicit_context_without_local_public_inference(self):
        self.write_source(URI, URI_SOURCE.replace(
            '/** @syscap SystemCapability.FileManagement.AppFileService */',
            '/** @systemapi Namespace restricted to system applications. */'))
        result = self.collect()
        parent = self.assert_symbol(result, URI, 'fileUri')[0]
        child = self.assert_symbol(result, URI, 'fileUri.getUriFromPath')[0]
        self.assertIn('systemapi', parent['annotations'])
        self.assertIn('systemapi', child['annotationAbsence'])
        self.assertEqual(child['context'], ['fileUri'])
        self.assertEqual(child['publicStatus'], 'not_inferred')

    def test_missing_fixed_file_is_explicit_absence_not_neighbor_fallback(self):
        original = self.path(MANAGER)
        original.rename(self.path('manager-backup.d.ts'))
        self.write_source('nested/' + MANAGER, MANAGER_SOURCE)
        result = self.collect()
        absent = row_for(result, MANAGER)
        self.assertEqual(absent['status'], 'absent')
        self.assertNotIn('sha256', absent)
        self.assertNotIn('manager-backup', self.report.read_text(encoding='utf-8'))
        self.assertEqual(result['status'], 'success')

    def test_missing_source_root_is_failure_not_a_complete_absence_report(self):
        source = self.sdk / SOURCE_ROOT
        source.rename(source.with_name('api-backup'))
        self.assert_failure('missing_file', SOURCE_ROOT)

    def test_comment_literal_nested_and_foreign_scope_decoys_do_not_supply_a_symbol(self):
        declaration = 'function getUriFromPath(path: string): string;'
        cases = (
            '/* ' + declaration + ' */\n',
            '// ' + declaration + '\n',
            'const decoy = "' + declaration + '";\n',
            'declare namespace Other { ' + declaration + ' }\n',
            'declare namespace fileUri { namespace Nested { ' + declaration + ' } }\n',
        )
        for decoy in cases:
            with self.subTest(decoy=decoy):
                base = '' if 'namespace fileUri' in decoy else 'declare namespace fileUri {}\n'
                self.write_source(URI, base + decoy)
                result = self.collect()
                row = row_for(result, URI)
                self.assertEqual(matches(row, 'fileUri.getUriFromPath'), [])
                self.assertEqual([item['symbol'] for item in row['absences']], ['fileUri.getUriFromPath'])

    def test_fileio_top_level_definitions_require_the_actual_namespace_reexport(self):
        definitions = '''/** @systemapi restricted global declaration. */
declare function open(path: string, mode?: number): Promise<File>;
declare function open(path: string, callback: AsyncCallback<File>): void;
'''
        self.write_source(IO, 'declare namespace fileIo { export { open }; }\n' + definitions)
        result = self.collect()
        row = row_for(result, IO)
        functions = matches(row, 'fileIo.open', 'function')
        self.assertEqual(len(functions), 2)
        self.assertEqual(len(matches(row, 'fileIo.open', 'reexport')), 1)
        self.assertIn('systemapi', functions[0]['annotations'])
        self.assert_report(result, self.sdk, self.report)
        self.write_source(IO, 'declare namespace fileIo {}\n' + definitions)
        row = row_for(self.collect(), IO)
        self.assertEqual(matches(row, 'fileIo.open'), [])
        self.assertIn({'symbol': 'fileIo.open', 'reason': 'not_reexported',
                       'context': ['fileIo'], 'publicStatus': 'not_inferred'}, row['absences'])

    def test_multiline_fileio_signatures_keep_exact_inclusive_ranges(self):
        self.write_source(IO, '''declare namespace fileIo {
  export { read };
}
/** @since 9 */
declare function read(
  fd: number,
  buffer: ArrayBuffer,
  options?: ReadOptions
): Promise<number>;
''')
        result = self.collect()
        item = matches(row_for(result, IO), 'fileIo.read', 'function')[0]
        self.assertEqual((item['lineStart'], item['lineEnd']), (5, 9))
        self.assertIn('options?: ReadOptions\n', item['signature'])
        self.assert_report(result, self.sdk, self.report)

    def test_reexport_without_definition_does_not_satisfy_a_function_requirement(self):
        self.write_source(IO, 'declare namespace fileIo { export { open }; }\n')
        result = self.collect()
        row = row_for(result, IO)
        self.assertEqual(len(matches(row, 'fileIo.open', 'reexport')), 1)
        self.assertIn({'symbol': 'fileIo.open', 'reason': 'declaration_missing',
                       'context': ['fileIo'], 'publicStatus': 'not_inferred'}, row['absences'])
        with self.assertRaises(AssertionError):
            self.assert_symbol(result, IO, 'fileIo.open', 'function')

    def test_dynamic_static_overloads_retain_each_annotation_and_observed_type(self):
        self.write_source(MANAGER, '''declare namespace uriPermissionManager {
/** @systemapi Dynamic restriction. */
/** @since 10 dynamic */
function revokeUriPermission(uri: string, targetBundleName: string): Promise<number>;
/** @since 23 static */
/** @systemapi Static restriction. */
function revokeUriPermission(uri: string, targetBundleName: string): Promise<void>;
}
''')
        result = self.collect()
        items = self.assert_symbol(result, MANAGER, 'uriPermissionManager.revokeUriPermission')
        self.assertEqual(len(items), 2)
        self.assertIn('Promise<number>', items[0]['signature'])
        self.assertIn('Promise<void>', items[1]['signature'])
        self.assertTrue(all('systemapi' in item['annotations'] for item in items))
        self.assert_report(result, self.sdk, self.report)

    def test_namespace_ambiguity_and_broken_structure_fail_closed(self):
        for source, code in ((URI_SOURCE + 'declare namespace fileUri {}\n', 'ambiguous_declaration'),
                             (URI_SOURCE + '{', 'declaration_mismatch'),
                             (URI_SOURCE + '/*', 'declaration_mismatch')):
            with self.subTest(code=code):
                self.write_source(URI, source)
                result = self.assert_failure(code, SOURCE_ROOT + '/' + URI)
                failed = row_for(result, URI)
                self.assertEqual(failed['sha256'], hashlib.sha256(source.encode('utf-8')).hexdigest())

    def test_raw_identity_changes_without_fabricating_new_declarations(self):
        before = row_for(self.collect(), URI)
        self.write_source(URI, self.path(URI).read_bytes() + b'// unrelated change\r\n')
        after = row_for(self.collect(), URI)
        self.assertNotEqual(before['sha256'], after['sha256'])
        self.assertEqual(before['matches'], after['matches'])
        self.assertEqual(before['excerpts'], after['excerpts'])

    def test_invalid_utf8_retains_failed_file_hash_and_previous_records(self):
        raw = SHARE_SOURCE.encode('utf-8') + b'\xff'
        self.write_source(SHARE, raw)
        result = self.assert_failure('invalid_utf8', SOURCE_ROOT + '/' + SHARE)
        self.assertEqual(row_for(result, SHARE)['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertTrue(row_for(result, URI)['matches'])
        self.assertEqual(row_for(result, SHARE)['matches'], [])

    def test_noncanonical_metadata_is_not_substituted_or_normalized(self):
        for raw in (b'{"data":{"apiVersion":26.0}}', b'{"data":{"apiVersion":true}}',
                    b'{"data":{"apiVersion":"026"}}', b'{"data":{"apiVersion":NaN}}',
                    b'{"data":{"apiVersion":26,"apiVersion":26}}'):
            with self.subTest(metadata=raw):
                (self.sdk / METADATA_PATH).write_bytes(raw)
                result = self.assert_failure('invalid_metadata', METADATA_PATH)
                self.assertEqual(result['declarations'], [])
                self.assertEqual(result['metadata']['sha256'], hashlib.sha256(raw).hexdigest())

    def test_missing_metadata_is_failure(self):
        (self.sdk / METADATA_PATH).unlink()
        self.assert_failure('missing_file', METADATA_PATH)

    def test_input_signature_and_document_budgets_fail_with_bounded_reports(self):
        cases = (
            (b' ' * (2 * 1024 * 1024 + 1), 'source_too_large'),
            (('declare namespace fileUri { function getUriFromPath(path: '
              + 'VeryLongType' * 220 + '): string; }').encode('utf-8'), 'signature_limit'),
            (('declare namespace fileUri {\n/**\n' + ' * restriction\n' * 161
              + ' */\nfunction getUriFromPath(path: string): string;\n}').encode('utf-8'),
             'documentation_limit'),
            (('declare namespace fileUri {\n/** ' + '界' * 8300
              + ' */\nfunction getUriFromPath(path: string): string;\n}').encode('utf-8'),
             'excerpt_limit'),
        )
        for raw, code in cases:
            with self.subTest(code=code):
                self.write_source(URI, raw)
                self.assert_failure(code, SOURCE_ROOT + '/' + URI)

    def test_report_budget_never_publishes_truncated_success_restrictions(self):
        raw = ('declare namespace uriPermissionManager {\n'
               + ''.join('/** ' + ('x' * 1500) + ' */\n'
                         + 'function grantUriPermission(uri: string): Promise<void>;\n'
                         for _ in range(14)) + '}\n')
        # Fill several independent files below their own byte/excerpt limits,
        # but over the aggregate report limit without patching a production limit.
        sources = {MANAGER: raw, SHORT_MANAGER: raw,
                   URI: 'declare namespace fileUri {\n'
                   + ''.join('/** ' + ('y' * 1500) + ' */\n'
                             + 'function getUriFromPath(path: string): string;\n'
                             for _ in range(14)) + '}\n'}
        # Each declaration must succeed alone. This prevents a per-file parse
        # or excerpt error from being hidden by the later report-size error.
        for relative, source in sources.items():
            self.write_source(relative, source)
            self.assertEqual(self.collect()['status'], 'success')
            if relative in SOURCES:
                self.write_source(relative, SOURCES[relative])
            else:
                self.path(relative).unlink()
        for relative, source in sources.items():
            self.write_source(relative, source)
        result = self.assert_failure('report_limit')
        self.assertTrue(all(row.get('evidenceOmitted') == 'report_limit'
                            for row in result['declarations']))
        self.assertTrue(all(not row['matches'] and not row['excerpts']
                            for row in result['declarations']))

    def test_source_file_symlink_and_dangling_symlink_are_unsafe_not_absence(self):
        secret = self.root / 'outside.d.ts'
        marker = b'PRIVATE_SOURCE_NEVER_PUBLISH'
        secret.write_bytes(marker + b'\n' + URI_SOURCE.encode('utf-8'))
        path = self.path(URI)
        path.unlink()
        path.symlink_to(secret)
        self.assert_failure('unsafe_path', SOURCE_ROOT + '/' + URI)
        self.assertNotIn(marker, self.report.read_bytes())
        self.assertNotIn(hashlib.sha256(secret.read_bytes()).hexdigest(), self.report.read_text(encoding='utf-8'))
        path.unlink()
        path.symlink_to(self.root / 'does-not-exist.d.ts')
        self.assert_failure('unsafe_path', SOURCE_ROOT + '/' + URI)

    def test_hardlink_fifo_and_directory_sources_fail_before_read(self):
        path = self.path(URI)
        os.link(path, self.root / 'alias.d.ts')
        self.assert_failure('unsafe_path', SOURCE_ROOT + '/' + URI)
        path.unlink()
        os.mkfifo(path)
        self.assert_failure('unsafe_path', SOURCE_ROOT + '/' + URI)
        path.unlink()
        path.mkdir()
        self.assert_failure('unsafe_path', SOURCE_ROOT + '/' + URI)

    def test_symlinked_sdk_source_ancestor_and_parent_traversal_are_rejected(self):
        alias = self.root / 'sdk-alias'
        alias.symlink_to(self.sdk, target_is_directory=True)
        self.assert_failure('unsafe_path', sdk=alias)
        self.assert_failure('unsafe_path', sdk=self.sdk / '..' / 'sdk')
        source = self.sdk / SOURCE_ROOT
        moved = self.root / 'outside-api'
        source.rename(moved)
        source.symlink_to(moved, target_is_directory=True)
        self.assert_failure('unsafe_path', SOURCE_ROOT)

    def test_report_inside_sdk_or_linked_destinations_preserve_every_existing_byte(self):
        source = self.path(URI)
        original = source.read_bytes()
        outside = self.root / 'outside.json'
        marker = b'PRESERVE_REPORT_TARGET'
        outside.write_bytes(marker)
        linked = self.root / 'linked.json'
        linked.symlink_to(outside)
        hardlinked = self.root / 'hardlinked.json'
        os.link(outside, hardlinked)
        parent = self.root / 'report-alias'
        parent.symlink_to(self.root, target_is_directory=True)
        for report in (source, self.sdk / 'ports.json', linked, hardlinked,
                       parent / 'new.json', self.root / 'reports' / '..' / 'bad.json'):
            with self.subTest(report=report):
                with self.assertRaises(ports.SDKPortsError) as caught:
                    ports.collect(self.sdk, report)
                self.assertEqual(caught.exception.code, 'unsafe_path')
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(outside.read_bytes(), marker)
        self.assertFalse((self.sdk / 'ports.json').exists())
        self.assertFalse((self.root / 'new.json').exists())

    def test_nonhosted_call_preserves_previous_report(self):
        self.collect()
        before = self.report.read_bytes()
        for invalid in ({'GITHUB_ACTIONS': 'false'},
                        {'RUNNER_ENVIRONMENT': 'self-hosted'},
                        {'RUNNER_ENVIRONMENT': ''}):
            with self.subTest(environment=invalid), mock.patch.dict(os.environ, invalid):
                with self.assertRaises(ports.SDKPortsError) as caught:
                    self.collect()
                self.assertEqual(caught.exception.code, 'hosted_only')
                self.assertEqual(self.report.read_bytes(), before)

    def test_cli_uses_exact_arguments_and_does_not_print_unbounded_evidence(self):
        command = [sys.executable, '-B', str(Path(ports.__file__)),
                   '--sdk-home', str(self.sdk), '--report', str(self.report)]
        completed = subprocess.run(command, capture_output=True, timeout=30, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr.decode('utf-8'))
        self.assertEqual(completed.stdout, b'')
        self.assert_report(self.retained(), self.sdk, self.report)
        source = self.path(URI)
        source.write_bytes(b'\xff')
        completed = subprocess.run(command, capture_output=True, timeout=30, check=False)
        self.assertEqual(completed.returncode, 1)
        self.assertIn(b'invalid_utf8', completed.stderr)
        self.assertNotIn(str(self.root).encode('utf-8'), completed.stderr)
        self.assertEqual(self.retained()['status'], 'failure')


class SelectedSDKTests(EvidenceAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('HOS_SDK_HOME', '')
        if not selected:
            raise AssertionError('HOS_SDK_HOME is required after hosted setup-ohos; no fixture fallback')
        temporary = tempfile.TemporaryDirectory(prefix='ohos-selected-sdk-ports-')
        cls.addClassCleanup(temporary.cleanup)
        cls.sdk = Path(selected)
        cls.report = Path(temporary.name) / 'ports.json'
        cls.result = ports.collect(cls.sdk, cls.report)

    def test_actual_selected_sdk_raw_identities_and_exact_excerpt_readback(self):
        self.assert_report(self.result, self.sdk, self.report)
        self.assertEqual(self.result['status'], 'success')
        raw = (self.sdk / METADATA_PATH).read_bytes()
        self.assertEqual(self.result['metadata']['bytes'], len(raw))
        self.assertEqual(self.result['metadata']['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.result['metadata']['apiVersion'], 26)
        self.assertEqual(len(self.result['declarations']), len(PATHS))
        for relative in PATHS:
            row = row_for(self.result, relative)
            if row['status'] == 'absent':
                self.assertFalse((self.sdk / SOURCE_ROOT / relative).exists())

    def test_actual_selected_sdk_read_uri_fileio_and_startup_declarations(self):
        wants = [row_for(self.result, relative) for relative in (WANT, LEGACY_WANT)]
        self.assertTrue(any(matches(row, 'wantConstant.Flags.FLAG_AUTH_READ_URI_PERMISSION')
                            for row in wants), 'Selected SDK has no observed Want read-grant enum')
        self.assert_symbol(self.result, URI, 'fileUri.getUriFromPath', 'function')
        for name in ('open', 'read', 'close', 'copyFile'):
            self.assert_symbol(self.result, IO, 'fileIo.' + name, 'function')
        self.assert_symbol(self.result, CLOCK, 'systemDateTime.getUptime', 'function')
        self.assert_symbol(self.result, CLOCK, 'systemDateTime.TimeType.STARTUP')

    def test_actual_grant_alternatives_report_restrictions_or_explicit_scoped_absence(self):
        for relative, namespace, names in (
            (MANAGER, 'uriPermissionManager', ('grantUriPermission', 'revokeUriPermission')),
            (SHORT_MANAGER, 'uriPermissionManager', ('grantUriPermission', 'revokeUriPermission')),
            (SHARE, 'fileShare', ('grantUriPermission', 'revokeUriPermission',
                                 'persistPermission', 'revokePermission',
                                 'activatePermission', 'deactivatePermission')),
        ):
            row = row_for(self.result, relative)
            if row['status'] == 'absent':
                self.assertEqual(row['absence'], 'fixed_path_missing')
                continue
            for name in names:
                symbol = namespace + '.' + name
                present = matches(row, symbol, 'function')
                absent = [item for item in row['absences'] if item['symbol'] == symbol]
                self.assertNotEqual(bool(present), bool(absent), symbol)
                for item in present:
                    self.assertEqual(item['publicStatus'], 'not_inferred')
                    self.assertEqual(set(item['annotationAbsence']),
                                     {'systemapi', 'permission'} - set(item['annotations']))
                    # Explicit tags must have numbered exact excerpts. The
                    # shared readback assertion checks all such ranges, including
                    # conditional/historical permission restrictions.
                    for tag in ('systemapi', 'permission'):
                        if tag in item['annotations']:
                            self.assertTrue(item['annotations'][tag])


if __name__ == '__main__':
    unittest.main(verbosity=2)
