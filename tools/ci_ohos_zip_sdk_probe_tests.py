#!/usr/bin/env python3
"""Hosted fixtures and actual selected-SDK memory-inflate declarations.

Run after setup-ohos with python -B tools/ci_ohos_zip_sdk_probe_tests.py.
Fixtures stay under RUNNER_TEMP. The selected-SDK tests require the actual
HOS_SDK_HOME and every primitive, with no fixture replacement or SDK restore.
No compiler, ZIP decode or device is invoked here.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

if (os.environ.get('GITHUB_ACTIONS') != 'true'
        or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'
        or sys.platform != 'linux'):
    raise SystemExit('Run ZIP SDK declaration fixtures on GitHub-hosted Linux only')

import ci_ohos_zip_sdk_probe as probe


ZLIB = 'default/openharmony/ets/api/@ohos.zlib.d.ts'
KIT = 'default/openharmony/ets/kits/@kit.BasicServicesKit.d.ts'
METADATA = 'default/sdk-pkg.json'
INFLATE = 'inflate(strm: ZStream, flush: CompressFlushMode): Promise<ReturnStatus>;'
INIT = 'inflateInit2(strm: ZStream, windowBits: number): Promise<ReturnStatus>;'
ZLIB_SOURCE = '''/**
 * In-memory compression module. 文档
 * @syscap SystemCapability.BundleManager.Zlib
 * @since 12
 */
declare namespace zlib {
  /** @since 12 */
  function createZipSync(): Zip;
  /** @since 12 */
  export class Zip {
    /**
     * Initializes the native stream.
     * @param { ZStream } strm - Input and caller-owned output buffers.
     * @param { number } windowBits - Use -15 for raw DEFLATE.
     * @returns { Promise<ReturnStatus> } Native completion status.
     * @since 12
     */
    inflateInit2(strm: ZStream, windowBits: number): Promise<ReturnStatus>;
    /** @since 12 */
    inflate(strm: ZStream, flush: CompressFlushMode): Promise<ReturnStatus>;
    /** @since 12 */
    getZStream(): Promise<ZStream>;
    /** @since 12 */
    inflateEnd(strm: ZStream): Promise<ReturnStatus>;
  }
  /** @since 12 */
  export interface ZStream {
    nextIn?: ArrayBuffer;
    availableIn?: number;
    totalIn?: number;
    nextOut?: ArrayBuffer;
    availableOut?: number;
    totalOut?: number;
  }
  export enum ReturnStatus {
    OK = 0,
    STREAM_END = 1,
    NEED_DICT = 2,
    BUF_ERROR = -5,
  }
  export enum CompressFlushMode {
    NO_FLUSH = 0,
    FINISH = 4,
  }
}
export default zlib;
'''
KIT_SOURCE = '''/**
 * Kit export retained as source evidence.
 * @kit BasicServicesKit
 * @syscap SystemCapability.BundleManager.Zlib
 * @since 12
 */
export { default as zlib } from '@ohos.zlib';
'''


def row_for(result, path):
    rows = [row for row in result['declarations'] if row['path'] == path]
    if len(rows) != 1:
        raise AssertionError('Expected one fixed-path identity: ' + path)
    return rows[0]


def matches(result, path, symbol, kind=None):
    return [item for item in row_for(result, path)['matches']
            if item['symbol'] == symbol and (kind is None or item['kind'] == kind)]


class EvidenceAssertions:
    def assert_report(self, result, sdk, destination):
        raw = destination.read_bytes()
        self.assertLessEqual(len(raw), 65536)
        self.assertEqual(json.loads(raw), result)
        self.assertEqual(result['schema'], 1)
        self.assertEqual(result['sourceRoot'], 'default/openharmony/ets')
        self.assertEqual(result['publicStatus'], 'not_inferred')
        self.assertNotIn(str(sdk), raw.decode('utf-8'))
        self.assertEqual(result['limits']['fileBytes'], 2 * 1024 * 1024)
        self.assertEqual(result['limits']['reportBytes'], 65536)
        for row in result['declarations']:
            relative = PurePosixPath(row['path'])
            self.assertFalse(relative.is_absolute())
            self.assertNotIn('..', relative.parts)
            self.assertNotIn('\\', row['path'])
            if row['status'] == 'absent':
                self.assertEqual(row['absence'], 'fixed_path_missing')
                self.assertNotIn('sha256', row)
                self.assertEqual(row['matches'], [])
                self.assertEqual(row['excerpts'], [])
                continue
            source = (sdk / row['path']).read_bytes()
            self.assertEqual(row['bytes'], len(source))
            self.assertEqual(row['sha256'], hashlib.sha256(source).hexdigest())
            try:
                text = source.decode('utf-8', errors='strict')
            except UnicodeDecodeError:
                self.assertEqual(row['matches'], [])
                continue
            lines = [line.removesuffix('\r') for line in text.split('\n')]
            original_lines = text.splitlines(keepends=True)
            numbers = [item['line'] for item in row['excerpts']]
            self.assertEqual(numbers, sorted(set(numbers)))
            self.assertLessEqual(len(numbers), 384)
            self.assertLessEqual(sum(len(item['text'].encode('utf-8'))
                                     for item in row['excerpts']), 24 * 1024)
            for item in row['excerpts']:
                self.assertEqual(item['text'], lines[item['line'] - 1])
            for item in row['matches']:
                self.assertEqual(item['publicStatus'], 'not_inferred')
                self.assertLessEqual(len(item['signature'].encode('utf-8')), 2048)
                first, last = item['lineStart'], item['lineEnd']
                self.assertGreaterEqual(first, 1)
                self.assertGreaterEqual(last, first)
                self.assertLessEqual(last, len(lines))
                self.assertIn(item['signature'], ''.join(original_lines[first - 1:last]))
                ranges = [[first, last], *item['restrictions']]
                for tag, spans in item['annotations'].items():
                    self.assertNotIn(tag, item['annotationAbsence'])
                    ranges.extend(spans)
                for start, end in ranges:
                    self.assertTrue(set(range(start, end + 1)).issubset(numbers))
                for start, end in item['documentation']:
                    self.assertGreaterEqual(start, 1)
                    self.assertLessEqual(end, len(lines))
            for absent in row['absences']:
                self.assertEqual(absent['publicStatus'], 'not_inferred')
        return result

    def assert_symbol(self, result, path, symbol, kind=None):
        found = matches(result, path, symbol, kind)
        self.assertTrue(found, (path, symbol, row_for(result, path).get('absences')))
        return found


class ZipSDKFixtures(EvidenceAssertions, unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='ohos-zip-sdk-fixtures-', dir=os.environ['RUNNER_TEMP'])
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sdk = self.root / 'sdk'
        self.report = self.root / 'reports' / 'zip.json'
        self.metadata = b'{\r\n "data":{"apiVersion":26},"fixture":"not the selected SDK"\r\n}\r\n'
        self.write(METADATA, self.metadata)
        self.write(ZLIB, ZLIB_SOURCE.replace('\n', '\r\n'))
        self.write(KIT, KIT_SOURCE.replace('\n', '\r\n'))

    def write(self, path, content):
        destination = self.sdk / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content.encode('utf-8') if isinstance(content, str) else content)
        return destination

    def collect(self):
        return probe.collect(self.sdk, self.report)

    def retained(self):
        return json.loads(self.report.read_bytes())

    def assert_failure(self, code, path=None, sdk=None):
        with self.assertRaises(probe.SDKZipProbeError) as caught:
            probe.collect(self.sdk if sdk is None else sdk, self.report)
        self.assertEqual(caught.exception.code, code)
        if path is not None:
            self.assertEqual(caught.exception.path, path)
        self.assertNotIn(str(self.root), str(caught.exception))
        result = self.retained()
        self.assertEqual(result['status'], 'failure')
        self.assertEqual(result['error'], {'code': caught.exception.code,
                                          'path': caught.exception.path, 'symbol': caught.exception.symbol})
        self.assertLessEqual(self.report.stat().st_size, 65536)
        self.assertNotIn(str(self.root), self.report.read_text(encoding='utf-8'))
        return result

    def test_raw_identities_scoped_primitives_and_exact_ranges(self):
        result = self.collect()
        self.assert_report(result, self.sdk, self.report)
        self.assertEqual(result['status'], 'success')
        self.assertEqual([row['path'] for row in result['declarations']], [ZLIB, KIT])
        self.assertEqual(result['metadata'], {
            'path': METADATA, 'bytes': len(self.metadata),
            'sha256': hashlib.sha256(self.metadata).hexdigest(), 'apiVersion': 26,
        })
        self.assert_symbol(result, ZLIB, 'zlib.createZipSync', 'function')
        for name in ('inflateInit2', 'inflate', 'getZStream', 'inflateEnd'):
            self.assert_symbol(result, ZLIB, 'zlib.Zip.' + name, 'method')
        for name in ('nextIn', 'availableIn', 'totalIn', 'nextOut', 'availableOut', 'totalOut'):
            item = self.assert_symbol(result, ZLIB, 'zlib.ZStream.' + name, 'field')[0]
            self.assertTrue(item['optional'])
        for enum, values in (('ReturnStatus', {'OK': 0, 'STREAM_END': 1, 'NEED_DICT': 2, 'BUF_ERROR': -5}),
                             ('CompressFlushMode', {'NO_FLUSH': 0, 'FINISH': 4})):
            for name, expected in values.items():
                item = self.assert_symbol(result, ZLIB, 'zlib.' + enum + '.' + name, 'enum_member')[0]
                self.assertEqual(item['numericValue'], expected)
        self.assert_symbol(result, ZLIB, 'zlib.defaultExport', 'default_export')
        exported = self.assert_symbol(result, KIT, 'BasicServicesKit.zlib', 'reexport')[0]
        self.assertEqual(exported['moduleSpecifier'], '@ohos.zlib')
        self.assertEqual(exported['importedName'], 'default')
        self.assertEqual(exported['exportedName'], 'zlib')
        self.assertIn('Use -15 for raw DEFLATE', self.report.read_text(encoding='utf-8'))

    def test_permissions_syscap_versions_and_context_are_unevaluated(self):
        source = ZLIB_SOURCE.replace('  /** @since 12 */\n  export class Zip',
                                    '  /** @systemapi System application only. */\n'
                                    '  /** @since 12 */\n  export class Zip')
        source = source.replace('    /** @since 12 */\n    inflate(',
                                '    /** @permission ohos.permission.EXAMPLE */\n'
                                '    /** @since 23 static */\n    inflate(')
        self.write(ZLIB, source)
        result = self.collect()
        parent = self.assert_symbol(result, ZLIB, 'zlib.Zip')[0]
        child = self.assert_symbol(result, ZLIB, 'zlib.Zip.inflate', 'method')[0]
        namespace = self.assert_symbol(result, ZLIB, 'zlib', 'namespace')[0]
        self.assertIn('systemapi', parent['annotations'])
        self.assertIn('syscap', namespace['annotations'])
        self.assertIn('permission', child['annotations'])
        self.assertIn('systemapi', child['annotationAbsence'])
        self.assertEqual(child['context'], ['zlib', 'Zip'])
        self.assertEqual(child['publicStatus'], 'not_inferred')
        self.assert_report(result, self.sdk, self.report)

    def test_interface_and_dynamic_static_overloads_keep_original_signatures(self):
        source = ZLIB_SOURCE.replace('export class Zip', 'export interface Zip')
        source = source.replace(INIT, INIT + '\n    /** @since 23 static */\n    '
                                + INIT.replace('number', 'int'))
        source = source.replace('    totalIn?: number;',
                                '    totalIn?: number;\n    /** @since 23 static */\n    totalIn?: long;')
        self.write(ZLIB, source)
        result = self.collect()
        self.assert_symbol(result, ZLIB, 'zlib.Zip', 'interface')
        methods = self.assert_symbol(result, ZLIB, 'zlib.Zip.inflateInit2', 'method')
        self.assertEqual(len(methods), 2)
        self.assertIn('windowBits: number', methods[0]['signature'])
        self.assertIn('windowBits: int', methods[1]['signature'])
        fields = self.assert_symbol(result, ZLIB, 'zlib.ZStream.totalIn', 'field')
        self.assertEqual([item['observedType'] for item in fields], ['number', 'long'])
        self.assert_report(result, self.sdk, self.report)

    def test_comment_literal_foreign_and_nested_method_decoys_are_absent(self):
        base = ZLIB_SOURCE.replace(INFLATE, '')
        decoys = ('/* ' + INFLATE + ' */', '// ' + INFLATE + '\n',
                  'const decoy = "' + INFLATE + '";',
                  'declare class Other { ' + INFLATE + ' }',
                  'declare namespace Foreign { class Zip { ' + INFLATE + ' } }')
        for decoy in decoys:
            with self.subTest(decoy=decoy):
                self.write(ZLIB, base + '\n' + decoy)
                result = self.collect()
                self.assertEqual(matches(result, ZLIB, 'zlib.Zip.inflate'), [])
                self.assertTrue(any(item['symbol'] == 'zlib.Zip.inflate'
                                    for item in row_for(result, ZLIB)['absences']))
        self.write(ZLIB, base.replace('  export interface ZStream',
                                     '  namespace Nested { class Zip { ' + INFLATE + ' } }\n'
                                     '  export interface ZStream'))
        self.assertEqual(matches(self.collect(), ZLIB, 'zlib.Zip.inflate'), [])

    def test_nested_field_and_comment_namespace_do_not_supply_a_primitive(self):
        source = ZLIB_SOURCE.replace('    nextOut?: ArrayBuffer;',
                                    '    nested: { nextOut: ArrayBuffer; };\n'
                                    '    /** nextOut?: ArrayBuffer; */')
        self.write(ZLIB, source)
        self.assertEqual(matches(self.collect(), ZLIB, 'zlib.ZStream.nextOut'), [])
        # A commented namespace cannot supply the missing actual direct scope.
        comment = '/* declare namespace zlib { function createZipSync(): Zip; } */\n'
        self.write(ZLIB, comment + ZLIB_SOURCE.replace('namespace zlib', 'namespace Foreign'))
        result = self.collect()
        self.assertEqual(matches(result, ZLIB, 'zlib.createZipSync'), [])
        self.assertEqual(row_for(result, ZLIB)['status'], 'present')

    def test_kit_export_requires_actual_top_level_exact_module_and_binding(self):
        export = "export { default as zlib } from '@ohos.zlib';"
        for decoy in ('/* ' + export + ' */', '// ' + export,
                      'const decoy = "' + export + '";',
                      'declare namespace Nested { ' + export + ' }',
                      export.replace('@ohos.zlib', '@ohos.other'),
                      export.replace('as zlib', 'as other'),
                      "export { zlib } from '@ohos.zlib';"):
            with self.subTest(decoy=decoy):
                self.write(KIT, decoy)
                result = self.collect()
                self.assertEqual(matches(result, KIT, 'BasicServicesKit.zlib'), [])
                absent = row_for(result, KIT)['absences']
                self.assertEqual(absent[0]['reason'], 'exact_reexport_missing')
                self.assertEqual(absent[0]['publicStatus'], 'not_inferred')
        self.write(KIT, 'export {\n default as zlib\n} from "@ohos.zlib";\n')
        result = self.collect()
        item = self.assert_symbol(result, KIT, 'BasicServicesKit.zlib', 'reexport')[0]
        self.assertEqual((item['lineStart'], item['lineEnd']), (1, 3))
        self.assert_report(result, self.sdk, self.report)

    def test_kit_default_import_and_grouped_export_prove_the_same_binding(self):
        source = '''/** @syscap SystemCapability.BundleManager.Zlib */
import zlib from '@ohos.zlib';
import other from '@ohos.other';
/** @since 12 */
export {
  other, zlib,
};
'''
        self.write(KIT, source)
        result = self.collect()
        item = self.assert_symbol(result, KIT, 'BasicServicesKit.zlib', 'reexport')[0]
        origin = self.assert_symbol(result, KIT, 'BasicServicesKit.zlibImport', 'import')[0]
        self.assertEqual(item['bindingForm'], 'default_import_grouped_export')
        self.assertEqual(item['moduleSpecifier'], '@ohos.zlib')
        self.assertEqual(item['localName'], 'zlib')
        self.assertTrue(item['sameBindingIdentity'])
        self.assertEqual((item['importLineStart'], item['importLineEnd']),
                         (origin['lineStart'], origin['lineEnd']))
        self.assertEqual(item['signature'], 'export {\n  other, zlib,\n};')
        self.assert_report(result, self.sdk, self.report)

    def test_kit_same_origin_conditional_import_export_pairs_are_both_observed(self):
        source = ("import zlib from '@ohos.zlib';\nexport { zlib };\n"
                  + '/*** if arkts static */\n'
                  + "import zlib from '@ohos.zlib';\nexport { zlib, other };\n"
                  + '/*** endif */\n')
        self.write(KIT, source)
        result = self.collect()
        imports = self.assert_symbol(result, KIT, 'BasicServicesKit.zlibImport', 'import')
        exported = self.assert_symbol(result, KIT, 'BasicServicesKit.zlib', 'reexport')
        self.assertEqual(len(imports), 2)
        self.assertEqual(len(exported), 2)
        self.assertEqual([item['importLineStart'] for item in exported],
                         [item['lineStart'] for item in imports])
        self.assertTrue(all(item['sameBindingIdentity'] for item in exported))
        self.assert_report(result, self.sdk, self.report)

    def test_kit_grouped_export_without_the_same_import_is_absence(self):
        sources = ("export { zlib };\n",
                   "import other from '@ohos.zlib';\nexport { zlib };\n",
                   "/* import zlib from '@ohos.zlib'; */\nexport { zlib };\n",
                   "const decoy = \"import zlib from '@ohos.zlib';\";\nexport { zlib };\n",
                   "declare namespace Nested { import zlib from '@ohos.zlib'; }\nexport { zlib };\n")
        for source in sources:
            with self.subTest(source=source):
                self.write(KIT, source)
                result = self.collect()
                self.assertEqual(matches(result, KIT, 'BasicServicesKit.zlib'), [])
                self.assertEqual(row_for(result, KIT)['absences'][0]['reason'], 'default_import_missing')
        self.write(KIT, "import zlib from '@ohos.zlib';\nexport { zlib as other };\n")
        self.assertEqual(matches(self.collect(), KIT, 'BasicServicesKit.zlib'), [])

    def test_kit_wrong_origin_aliases_and_shadow_bindings_fail_closed(self):
        sources = (
            ("import zlib from '@ohos.other';\nexport { zlib };", 'ambiguous_declaration'),
            ("import other from '@ohos.zlib';\nexport { other as zlib };", 'declaration_mismatch'),
            ("import { other as zlib } from '@ohos.other';\nexport { zlib };", 'ambiguous_declaration'),
            ("import * as zlib from '@ohos.zlib';\nexport { zlib };", 'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nimport zlib from '@ohos.other';\nexport { zlib };",
             'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nconst zlib = other;\nexport { zlib };", 'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nconst { zlib } = other;\nexport { zlib };", 'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nconst other = 0, zlib = fake;\nexport { zlib };",
             'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nfunction*zlib() {}\nexport { zlib };", 'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nexport { zlib, zlib };", 'ambiguous_declaration'),
            ("import zlib from '@ohos.zlib';\nexport { zlib };\n"
             + "export { default as zlib } from '@ohos.other';", 'ambiguous_declaration'),
            (KIT_SOURCE + "export { zlib } from '@ohos.other';", 'ambiguous_declaration'),
            (KIT_SOURCE + "import zlib from '@ohos.zlib';\nexport { zlib };", 'ambiguous_declaration'),
        )
        for source, code in sources:
            with self.subTest(source=source):
                self.write(KIT, source)
                self.assert_failure(code, KIT)

    def test_kit_grouped_export_remains_subject_to_signature_and_variant_limits(self):
        source = "import zlib from '@ohos.zlib';\nexport { " + 'other, ' * 350 + 'zlib };\n'
        self.write(KIT, source)
        self.assert_failure('signature_limit', KIT)
        self.write(KIT, "import zlib from '@ohos.zlib';\n" + 'export { zlib };\n' * 17)
        self.assert_failure('match_limit', KIT)

    def test_missing_fixed_files_never_search_neighbor_or_nested_copies(self):
        for path, source in ((ZLIB, ZLIB_SOURCE), (KIT, KIT_SOURCE)):
            target = self.sdk / path
            target.rename(target.with_name('backup-' + target.name))
            self.write(str(PurePosixPath(path).parent / 'nested' / PurePosixPath(path).name), source)
        result = self.collect()
        self.assertEqual(result['status'], 'success')
        self.assertTrue(all(row['status'] == 'absent' for row in result['declarations']))
        self.assertNotIn('backup-', self.report.read_text(encoding='utf-8'))
        self.assert_report(result, self.sdk, self.report)

    def test_ambiguous_scopes_enums_and_exports_fail_closed(self):
        sources = ((ZLIB, ZLIB_SOURCE + 'declare namespace zlib {}'),
                   (ZLIB, ZLIB_SOURCE.replace('  export interface ZStream',
                                             '  interface Zip {}\n  export interface ZStream')),
                   (ZLIB, ZLIB_SOURCE.replace('    BUF_ERROR = -5,', '    BUF_ERROR = -5,\n    BUF_ERROR = -5,')),
                   (KIT, KIT_SOURCE + KIT_SOURCE))
        for path, source in sources:
            with self.subTest(path=path, source=source):
                self.write(ZLIB, ZLIB_SOURCE)
                self.write(KIT, KIT_SOURCE)
                self.write(path, source)
                self.assert_failure('ambiguous_declaration', path)

    def test_negative_hex_binary_enum_values_are_literal_observations(self):
        self.write(ZLIB, ZLIB_SOURCE.replace('OK = 0,', 'OK = 0x00,')
                   .replace('STREAM_END = 1,', 'STREAM_END = 0b1,')
                   .replace('BUF_ERROR = -5,', 'BUF_ERROR = -0x5,'))
        result = self.collect()
        item = self.assert_symbol(result, ZLIB, 'zlib.ReturnStatus.BUF_ERROR', 'enum_member')[0]
        self.assertEqual(item['numericValue'], -5)
        self.assertEqual(item['signature'], 'BUF_ERROR = -0x5,')
        self.write(ZLIB, ZLIB_SOURCE.replace('BUF_ERROR = -5,', 'BUF_ERROR = -(2 + 3),'))
        self.assert_failure('declaration_mismatch', ZLIB)

    def test_broken_structure_literals_and_nested_budget_fail(self):
        for source in (ZLIB_SOURCE + '{', ZLIB_SOURCE + '/*',
                       ZLIB_SOURCE + 'const x = "unterminated',
                       ZLIB_SOURCE + '{' * 129 + '}' * 129):
            with self.subTest(source=source[-50:]):
                self.write(ZLIB, source)
                self.assert_failure('declaration_mismatch', ZLIB)

    def test_file_signature_document_excerpt_and_overload_budgets(self):
        sources = ((b' ' * (2 * 1024 * 1024 + 1), 'source_too_large'),
                   (ZLIB_SOURCE.replace(INFLATE, INFLATE.replace('ZStream', 'LongType' * 400)), 'signature_limit'),
                   (ZLIB_SOURCE.replace('    ' + INIT, '    /**\n' + '     * restriction\n' * 161
                                        + '     */\n    ' + INIT), 'documentation_limit'),
                   (ZLIB_SOURCE.replace('    ' + INFLATE, '    /** ' + '界' * 8300
                                        + ' */\n    ' + INFLATE), 'excerpt_limit'),
                   (ZLIB_SOURCE.replace(INFLATE, ('\n    ' + INFLATE) * 17), 'match_limit'))
        for source, code in sources:
            with self.subTest(code=code):
                self.write(ZLIB, source)
                self.assert_failure(code, ZLIB)

    def test_excerpt_line_annotation_and_total_match_limits(self):
        source = ZLIB_SOURCE
        for declaration in (INIT, INFLATE, 'getZStream(): Promise<ZStream>;'):
            source = source.replace(declaration, '/**\n' + ' * observed prose\n' * 130
                                    + ' */\n    ' + declaration)
        self.write(ZLIB, source)
        self.assert_failure('excerpt_limit', ZLIB)
        source = ZLIB_SOURCE.replace(INIT, '/**\n' + ' * @example observed\n' * 33
                                     + ' */\n    ' + INIT)
        self.write(ZLIB, source)
        self.assert_failure('documentation_limit', ZLIB)
        source = ZLIB_SOURCE
        for declaration in (INIT, INFLATE, 'getZStream(): Promise<ZStream>;'):
            source = source.replace(declaration, '\n    '.join([declaration] * 16))
        self.write(ZLIB, source)
        self.assert_failure('match_limit', ZLIB)

    def test_raw_mutation_changes_identity_without_fabricating_declarations(self):
        before = row_for(self.collect(), ZLIB)
        self.write(ZLIB, (self.sdk / ZLIB).read_bytes() + b'// unrelated change\r\n')
        after = row_for(self.collect(), ZLIB)
        self.assertNotEqual(before['sha256'], after['sha256'])
        self.assertEqual(before['matches'], after['matches'])
        self.assertEqual(before['excerpts'], after['excerpts'])

    def test_invalid_utf8_replaces_stale_success_with_bounded_failure(self):
        self.collect()
        invalid = KIT_SOURCE.encode('utf-8') + b'\xff'
        self.write(KIT, invalid)
        result = self.assert_failure('invalid_utf8', KIT)
        self.assertEqual(row_for(result, KIT)['sha256'], hashlib.sha256(invalid).hexdigest())
        self.assertTrue(row_for(result, ZLIB)['matches'])
        self.assert_report(result, self.sdk, self.report)

    def test_metadata_is_mandatory_strict_and_raw_hashed(self):
        for raw in (b'{"data":{"apiVersion":26.0}}', b'{"data":{"apiVersion":true}}',
                    b'{"data":{"apiVersion":26,"apiVersion":26}}', b'{"data":{"apiVersion":NaN}}'):
            with self.subTest(raw=raw):
                self.write(METADATA, raw)
                result = self.assert_failure('invalid_metadata', METADATA)
                self.assertEqual(result['metadata']['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(result['declarations'], [])
        (self.sdk / METADATA).unlink()
        self.assert_failure('missing_file', METADATA)

    def test_missing_ets_root_is_failure_not_a_complete_absence_observation(self):
        root = self.sdk / 'default/openharmony/ets'
        root.rename(root.with_name('ets-backup'))
        self.assert_failure('missing_file', 'default/openharmony/ets')

    def test_linked_special_and_directory_sources_fail_before_read(self):
        target = self.sdk / ZLIB
        outside = self.root / 'outside.d.ts'
        marker = b'PRIVATE_SOURCE_NEVER_PUBLISH'
        outside.write_bytes(marker)
        target.unlink()
        target.symlink_to(outside)
        self.assert_failure('unsafe_path', ZLIB)
        self.assertNotIn(marker, self.report.read_bytes())
        target.unlink()
        target.symlink_to(self.root / 'missing.d.ts')
        self.assert_failure('unsafe_path', ZLIB)
        target.unlink()
        self.write(ZLIB, ZLIB_SOURCE)
        os.link(target, self.root / 'hardlink.d.ts')
        self.assert_failure('unsafe_path', ZLIB)
        target.unlink()
        os.mkfifo(target)
        self.assert_failure('unsafe_path', ZLIB)
        target.unlink()
        target.mkdir()
        self.assert_failure('unsafe_path', ZLIB)

    def test_linked_source_ancestors_and_parent_traversal_are_unsafe(self):
        alias = self.root / 'sdk-alias'
        alias.symlink_to(self.sdk, target_is_directory=True)
        self.assert_failure('unsafe_path', sdk=alias)
        self.assert_failure('unsafe_path', sdk=self.sdk / '..' / 'sdk')
        source = self.sdk / 'default/openharmony/ets'
        moved = self.root / 'outside-ets'
        source.rename(moved)
        source.symlink_to(moved, target_is_directory=True)
        self.assert_failure('unsafe_path', 'default/openharmony/ets')

    def test_unsafe_report_destinations_preserve_every_existing_byte(self):
        source = self.sdk / ZLIB
        original = source.read_bytes()
        outside = self.root / 'outside.json'
        marker = b'PRESERVE_EXISTING_BYTES'
        outside.write_bytes(marker)
        linked = self.root / 'linked.json'
        linked.symlink_to(outside)
        hardlinked = self.root / 'hardlinked.json'
        os.link(outside, hardlinked)
        parent = self.root / 'report-parent'
        parent.symlink_to(self.root, target_is_directory=True)
        for destination in (source, self.sdk / 'zip.json', linked, hardlinked,
                            parent / 'new.json', self.root / 'reports' / '..' / 'bad.json'):
            with self.subTest(destination=destination):
                with self.assertRaises(probe.SDKZipProbeError) as caught:
                    probe.collect(self.sdk, destination)
                self.assertEqual(caught.exception.code, 'unsafe_path')
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(outside.read_bytes(), marker)
        self.assertFalse((self.sdk / 'zip.json').exists())
        self.assertFalse((self.root / 'new.json').exists())

    def test_nonhosted_calls_preserve_existing_report(self):
        self.collect()
        before = self.report.read_bytes()
        for environment in ({'GITHUB_ACTIONS': 'false'}, {'RUNNER_ENVIRONMENT': 'self-hosted'},
                            {'RUNNER_ENVIRONMENT': ''}):
            with self.subTest(environment=environment), mock.patch.dict(os.environ, environment):
                with self.assertRaises(probe.SDKZipProbeError) as caught:
                    self.collect()
                self.assertEqual(caught.exception.code, 'hosted_only')
                self.assertEqual(self.report.read_bytes(), before)

    def test_cli_has_required_paths_bounded_output_and_nonzero_failure(self):
        command = [sys.executable, '-B', str(Path(probe.__file__)),
                   '--sdk-home', str(self.sdk), '--report', str(self.report)]
        completed = subprocess.run(command, capture_output=True, timeout=30, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr.decode('utf-8'))
        self.assertEqual(completed.stdout, b'')
        self.assert_report(self.retained(), self.sdk, self.report)
        self.write(KIT, b'\xff')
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
            raise AssertionError('HOS_SDK_HOME must name the restored selected SDK; no fixture fallback')
        temporary = tempfile.TemporaryDirectory(prefix='ohos-selected-zip-sdk-', dir=os.environ['RUNNER_TEMP'])
        cls.addClassCleanup(temporary.cleanup)
        cls.sdk = Path(selected)
        cls.report = Path(temporary.name) / 'zip.json'
        cls.result = probe.collect(cls.sdk, cls.report)

    def test_selected_sdk_raw_metadata_identities_and_exact_excerpt_readback(self):
        self.assert_report(self.result, self.sdk, self.report)
        self.assertEqual(self.result['status'], 'success')
        raw = (self.sdk / METADATA).read_bytes()
        self.assertEqual(self.result['metadata']['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.result['metadata']['bytes'], len(raw))
        self.assertEqual(self.result['metadata']['apiVersion'], 26)
        self.assertEqual(json.loads(raw)['data']['version'], '26.0.0.105')
        self.assertEqual([row['path'] for row in self.result['declarations']], [ZLIB, KIT])
        self.assertTrue(all(row['status'] == 'present' for row in self.result['declarations']))

    def test_selected_sdk_requires_memory_inflate_methods_buffers_and_counters(self):
        factory = self.assert_symbol(self.result, ZLIB, 'zlib.createZipSync', 'function')
        self.assertTrue(any(re.search(r'createZipSync\s*\([^)]*\)\s*:\s*Zip\s*;', item['signature'])
                            for item in factory))
        for name, result_type in (('inflateInit2', 'ReturnStatus'), ('inflate', 'ReturnStatus'),
                                  ('getZStream', 'ZStream'), ('inflateEnd', 'ReturnStatus')):
            found = self.assert_symbol(self.result, ZLIB, 'zlib.Zip.' + name, 'method')
            self.assertTrue(any('Promise<' + result_type + '>' in re.sub(r'\s+', '', item['signature'])
                                for item in found), name)
            if name != 'getZStream':
                self.assertTrue(any(re.search(r'\bstrm\s*:\s*ZStream\b', item['signature'])
                                    for item in found), name)
        init = self.assert_symbol(self.result, ZLIB, 'zlib.Zip.inflateInit2', 'method')
        self.assertTrue(any(re.search(r'\bwindowBits\s*:\s*(?:number|int)\b', item['signature'])
                            for item in init))
        lines = {item['line']: item['text'] for item in row_for(self.result, ZLIB)['excerpts']}
        window_docs = ['\n'.join(lines[number] for first, last in item['documentation']
                                 for number in range(first, last + 1)) for item in init]
        self.assertTrue(any(re.search(r'(?<![0-9])-15(?![0-9])', text) for text in window_docs),
                        'Selected inflateInit2 documentation does not retain its raw windowBits mode')
        for name in ('nextIn', 'nextOut'):
            found = self.assert_symbol(self.result, ZLIB, 'zlib.ZStream.' + name, 'field')
            self.assertTrue(any(item['observedType'] == 'ArrayBuffer' for item in found), name)
        for name in ('availableIn', 'totalIn', 'availableOut', 'totalOut'):
            found = self.assert_symbol(self.result, ZLIB, 'zlib.ZStream.' + name, 'field')
            self.assertTrue(any(item['observedType'] in ('number', 'int', 'long') for item in found), name)

    def test_selected_sdk_requires_status_flush_constants_and_exact_kit_export(self):
        for enum, values in (('ReturnStatus', {'OK': 0, 'STREAM_END': 1, 'NEED_DICT': 2, 'BUF_ERROR': -5}),
                             ('CompressFlushMode', {'NO_FLUSH': 0, 'FINISH': 4})):
            for name, expected in values.items():
                item = self.assert_symbol(self.result, ZLIB, 'zlib.' + enum + '.' + name, 'enum_member')
                self.assertEqual([entry['numericValue'] for entry in item], [expected])
        self.assert_symbol(self.result, ZLIB, 'zlib.defaultExport', 'default_export')
        exported = self.assert_symbol(self.result, KIT, 'BasicServicesKit.zlib', 'reexport')
        self.assertTrue(1 <= len(exported) <= 16)
        for item in exported:
            self.assertEqual(item['moduleSpecifier'], '@ohos.zlib')
            self.assertEqual(item['importedName'], 'default')
            self.assertEqual(item['exportedName'], 'zlib')
            self.assertEqual(item['publicStatus'], 'not_inferred')
            if item['bindingForm'] == 'default_import_grouped_export':
                self.assertTrue(item['sameBindingIdentity'])
                self.assertEqual(item['localName'], 'zlib')
                origins = matches(self.result, KIT, 'BasicServicesKit.zlibImport', 'import')
                self.assertTrue(any((origin['lineStart'], origin['lineEnd'])
                                    == (item['importLineStart'], item['importLineEnd']) for origin in origins))
            else:
                self.assertEqual(item['bindingForm'], 'direct_reexport')


if __name__ == '__main__':
    unittest.main(verbosity=2)
