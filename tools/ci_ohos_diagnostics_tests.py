#!/usr/bin/env python3
"""Hosted regressions for OHOS failure evidence; no SDK or native execution."""

from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

import ci_app_package as app
import ci_ohos_diagnostics as diagnostics


class OhosDiagnosticsTests(unittest.TestCase):
    def fixture(self, root):
        abi, original = 'arm64-v8a', b'original verified native bytes'
        saved = hashlib.sha256(original).hexdigest()
        files = {}
        for name in ('libqfli_java.so', 'libqfli_javac.so', 'libjvm.so'):
            for prefix in (f'native/build/ohos/jniLibs/{abi}', f'ohos/entry/libs/{abi}'):
                relative = f'{prefix}/{name}'
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(original)
                files[relative] = saved
        for kind in ('zip', 'json'):
            for prefix in ('native/build/ohos/assets', 'ohos/entry/src/main/resources/rawfile'):
                files[f'{prefix}/jdk-{abi}.{kind}'] = saved
        package = root / 'entry.hap'
        with zipfile.ZipFile(package, 'w') as archive:
            for name in ('libqfli_java.so', 'libqfli_javac.so', 'libjvm.so'):
                archive.writestr(f'libs/{abi}/{name}', b'transformed' if name == 'libjvm.so' else original)
        records = [{'platform': 'ohos', 'abi': abi, 'files': files}]
        return package, records, saved

    def capture(self, root, package, records, **changes):
        options = dict(package=package, abi='arm64-v8a', native_records=records,
                       root=root, reports=root / 'reports', redact=app.redact,
                       validate_native=app.mobile_native_hashes)
        options.update(changes)
        output = io.StringIO()
        with mock.patch.dict(os.environ, {'GITHUB_ACTIONS': 'true'}, clear=True), redirect_stdout(output):
            diagnostics.capture_failure(**options)
        return output.getvalue()

    def test_saved_hash_survives_mutated_copies_and_hap(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package, records, saved = self.fixture(root)
            for prefix in ('native/build/ohos/jniLibs', 'ohos/entry/libs'):
                (root / prefix / 'arm64-v8a/libjvm.so').write_bytes(b'transformed')
            output = self.capture(root, package, records)
            report = json.loads((root / 'reports/ohos-native-failure.json').read_text())
            row = next(item for item in report['libraries'] if item['library'] == 'libjvm.so')
            self.assertEqual(row['saved_sha256'], saved)
            for location in ('canonical', 'project_mirror', 'hap'):
                self.assertFalse(row[location]['matches_saved'])
            self.assertIn('::stop-commands::', output)
            self.assertIn('QFLI_OHOS_DIAGNOSTICS_BEGIN', output)
            self.assertIn('HOS_SDK_HOME or RUNNER_TEMP absent', output)

    def test_missing_duplicate_and_outside_inputs_remain_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package, records, _ = self.fixture(root)
            (root / 'native/build/ohos/jniLibs/arm64-v8a/libjvm.so').unlink()
            with zipfile.ZipFile(package, 'a') as archive:
                archive.writestr('libs/arm64-v8a/libjvm.so', b'duplicate')
            self.capture(root, package, records)
            report = json.loads((root / 'reports/ohos-native-failure.json').read_text())
            row = next(item for item in report['libraries'] if item['library'] == 'libjvm.so')
            self.assertIsNone(row['canonical']['matches_saved'])
            self.assertIsNone(row['hap']['matches_saved'])
            self.assertIn('exactly one HAP member', row['hap']['unavailable'])
            self.capture(root, package, records + records)
            report = json.loads((root / 'reports/ohos-native-failure.json').read_text())
            self.assertEqual(report['libraries'], [])
            self.assertIn('exactly one restore record', report['native_unavailable'])
            with tempfile.TemporaryDirectory() as outside:
                source = Path(outside) / 'private.js'
                source.write_text('private')
                link = root / 'escaped.js'
                link.symlink_to(source)
                result = diagnostics.source_excerpt(link, root)
                self.assertIn('leaves the allowed root', result['unavailable'])
                self.assertNotIn('excerpt', result)

    def test_source_evidence_is_bounded_sanitized_and_not_executed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package, records, _ = self.fixture(root)
            installed = root / 'ohos/node_modules/@ohos/hvigor-ohos-plugin'
            worker = installed / 'src/tasks/worker/native-strip.js'
            worker.parent.mkdir(parents=True)
            (installed / 'package.json').write_text('{"name":"hvigor-ohos-plugin","version":"fixture"}')
            worker.write_text('throw new Error("must never execute");\n'
                              'const strip = false;\nconst token = "do-not-publish";\n'
                              '::warning::untrusted source text\n')
            (root / 'reports').mkdir()
            (root / 'reports/hvigor-version.log').write_text('fixture version\n')
            output = self.capture(root, package, records)
            retained = (root / 'reports/ohos-native-failure.json').read_text()
            self.assertNotIn('do-not-publish', output + retained)
            self.assertIn('must never execute', retained)
            self.assertIn('fixture version', retained)
            self.assertLess(output.index('::stop-commands::'), output.index('::warning::'))
            self.assertIn('fixture', retained)

    def test_diagnostic_failure_cannot_replace_inspection_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'output'
            output.mkdir()
            package = root / 'entry.hap'
            package.write_bytes(b'not needed by mocked inspection')
            args = SimpleNamespace(output=output, platform='ohos', arch='arm64-v8a')
            original = RuntimeError('original native mismatch')
            with mock.patch.object(app, 'ROOT', root), \
                    mock.patch.object(app.installers, 'app_version', return_value={'name': '1', 'build': '0'}), \
                    mock.patch.object(app, 'mobile_package', return_value=([package], 'entry.hap')), \
                    mock.patch.object(app, 'inspect_mobile', side_effect=original), \
                    mock.patch.object(diagnostics, 'capture_failure', side_effect=OSError('diagnostics failed')):
                with self.assertRaises(RuntimeError) as caught:
                    app.collect(args, {'native_inputs': []})
                self.assertIs(caught.exception, original)
            self.assertFalse((output / 'packages').exists())

    def test_non_cloud_call_does_not_read_or_write(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(diagnostics, 'toolchain_evidence') as toolchain:
            diagnostics.capture_failure(package=None, abi=None, native_records=None,
                                        root=None, reports=None, redact=None, validate_native=None)
            toolchain.assert_not_called()


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Run regression tests on GitHub Actions only; local validation is prohibited')
    unittest.main(verbosity=2)
