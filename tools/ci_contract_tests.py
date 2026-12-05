#!/usr/bin/env python3
"""Cloud-only regression tests for packaging contracts (no SDK or network)."""

from contextlib import ExitStack, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

import ci_app_installers as installers
import ci_app_package as app
import ci_cloud_evidence as evidence
import ci_native_inputs as native


class PackagingContracts(unittest.TestCase):
    def test_exactly_six_platform_jobs(self):
        rows = app.select_targets('all')
        self.assertEqual({row['platform'] for row in rows},
                         {'android', 'ios', 'ohos', 'linux', 'windows', 'macos'})
        self.assertEqual(len(rows), 6)
        self.assertEqual(app.TARGETS['macos']['arch'], 'universal')
        self.assertEqual(app.TARGETS['android']['arch'], 'arm64-v8a-x86_64')
        with self.assertRaises(ValueError):
            app.select_targets('android-arm64-v8a')

    def test_android_release_explicitly_supports_two_reviewed_abis(self):
        manifest = {}
        app.preflight(SimpleNamespace(platform='android'), manifest)
        self.assertEqual(manifest['preflight'], 'passed')
        self.assertEqual(manifest['required_abis'], ['arm64-v8a', 'x86_64'])
        self.assertEqual(manifest['architecture_scope'], 'supported_arm64_v8a_and_x86_64_only')
        self.assertIn('armeabi-v7a', manifest['android_abi_follow_up'])
        self.assertIn('ELF32', manifest['android_abi_follow_up'])
        self.assertNotIn('blocker', manifest)
        command = app.build_command('android', 'arm64-v8a-x86_64')
        self.assertEqual(command[-1], 'android-arm64,android-x64')
        self.assertNotIn('--split-per-abi', command)
        self.assertIn('--release', command)
        self.assertEqual(set(app.ANDROID_ABIS), set(native.MACHINE))

    def test_android_package_retries_only_a_transient_delivery_failure(self):
        deadline = ('FAILURE: Build failed with an exception.\n'
                    "* What went wrong:\n"
                    "> Could not GET 'https://repo.maven.apache.org/maven2/org/jetbrains/"
                    "kotlin/kotlin-gradle-plugin-api/2.0.21/kotlin-gradle-plugin-api-2.0.21.pom'.\n"
                    "  > Received status code 429 from server: Too Many Requests\n"
                    'BUILD FAILED in 42s\n')
        compile_error = ('FAILURE: Build failed with an exception.\n'
                         '* What went wrong:\n'
                         'Execution failed for task \':app:compileReleaseKotlin\'.\n'
                         '> Compilation error. See log for more details\n'
                         'BUILD FAILED in 42s\n')
        mixed = deadline + "Execution failed for task ':app:processReleaseResources'.\n"
        for document, expected in (
                (deadline, True),
                (compile_error, False),
                (mixed, False),
                (deadline[:60], False),
                ('', False)):
            with self.subTest(expected=expected, sample=document[:48]), \
                    tempfile.TemporaryDirectory() as directory:
                log = Path(directory) / 'build-apk.log'
                log.write_text(document, encoding='utf-8')
                self.assertIs(app.transient_build_failure(log), expected)
        with tempfile.TemporaryDirectory() as directory:
            self.assertIs(app.transient_build_failure(Path(directory) / 'missing.log'), False)

    def test_android_package_build_retries_once_and_keeps_fault_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / 'reports'
            reports.mkdir(parents=True)
            (root / 'lib').mkdir()
            args = SimpleNamespace(platform='android', arch='arm64-v8a-x86_64', output=root,
                                   flutter_root=root / 'sdk', core=root / 'core')
            manifest = {'native_inputs': [{'abi': 'arm64-v8a'}], 'dependencies_prepared': True}
            calls = []

            def run_command(command, log, **options):
                calls.append(list(command))
                Path(log).parent.mkdir(parents=True, exist_ok=True)
                if len(calls) == 1:
                    Path(log).write_text(
                        'Received status code 429 from server: Too Many Requests\n'
                        'BUILD FAILED in 42s\n', encoding='utf-8')
                    raise RuntimeError('Command failed (1); see build-apk.log')
                Path(log).write_text('BUILD SUCCESSFUL\n', encoding='utf-8')
                return ''

            with mock.patch.object(app, 'git_head', return_value=app.CORE_COMMIT), \
                    mock.patch.object(app, 'FLUTTER_COMMIT', app.CORE_COMMIT), \
                    mock.patch.object(app, 'environment', return_value={}), \
                    mock.patch.object(app, 'annotate'), \
                    mock.patch.object(app, 'collect') as collect, \
                    mock.patch.object(app, 'run', side_effect=run_command):
                app.build(args, manifest)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0], calls[1])
            self.assertTrue((reports / 'build-apk-transient.log').is_file())
            self.assertEqual((reports / 'build-apk.log').read_text(encoding='utf-8'),
                             'BUILD SUCCESSFUL\n')
            collect.assert_called_once()
            self.assertEqual(manifest['status'], 'passed')

    def test_android_package_build_does_not_retry_a_deterministic_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / 'reports'
            reports.mkdir(parents=True)
            args = SimpleNamespace(platform='android', arch='arm64-v8a-x86_64', output=root,
                                   flutter_root=root / 'sdk', core=root / 'core')
            manifest = {'native_inputs': [{'abi': 'arm64-v8a'}], 'dependencies_prepared': True}
            calls = []

            def run_command(command, log, **options):
                calls.append(list(command))
                Path(log).parent.mkdir(parents=True, exist_ok=True)
                Path(log).write_text(
                    "Execution failed for task ':app:compileReleaseKotlin'.\n"
                    'BUILD FAILED in 42s\n', encoding='utf-8')
                raise RuntimeError('Command failed (1); see build-apk.log')

            with mock.patch.object(app, 'git_head', return_value=app.CORE_COMMIT), \
                    mock.patch.object(app, 'FLUTTER_COMMIT', app.CORE_COMMIT), \
                    mock.patch.object(app, 'environment', return_value={}), \
                    mock.patch.object(app, 'annotate'), \
                    mock.patch.object(app, 'collect'), \
                    mock.patch.object(app, 'run', side_effect=run_command), \
                    self.assertRaises(RuntimeError):
                app.build(args, manifest)
            self.assertEqual(len(calls), 1)
            self.assertFalse((reports / 'build-apk-transient.log').exists())
            self.assertNotEqual(manifest.get('status'), 'passed')

    def test_android_package_preserves_verified_native_bytes(self):
        gradle = (app.ROOT / 'android/app/build.gradle.kts').read_text(encoding='utf-8')
        self.assertIn('jniLibs.keepDebugSymbols += "**/*.so"', gradle)
        self.assertIn('abiFilters += listOf("arm64-v8a", "x86_64")', gradle)
        self.assertIn('signingConfig = signingConfigs.getByName("debug")', gradle)

    def test_ohos_assemble_app_uses_pinned_flutter_hvigor_properties(self):
        self.assertEqual(app.ohos_app_command(), [
            'hvigorw', 'assembleApp', '-p', 'product=default', '-p', 'buildMode=release',
            '--no-daemon', '-p', 'FLUTTER_TARGET=lib/main.dart',
            '-p', 'TARGET_PLATFORM=ohos-arm64', '-p', 'DART_OBFUSCATION=false',
            '-p', 'TRACK_WIDGET_CREATION=false', '-p', 'TREE_SHAKE_ICONS=true',
            '-p', 'PACKAGE_CONFIG=.dart_tool/package_config.json'])
        self.assertEqual(app.OHOS_APP_OUTPUT,
                         Path('ohos/build/outputs/default/ohos-default-unsigned.app'))
        profile = json.loads((app.ROOT / 'ohos/build-profile.json5').read_text(encoding='utf-8'))
        self.assertEqual(profile['app']['signingConfigs'], [])
        self.assertNotIn('signingConfig', profile['app']['products'][0])

    def test_android_restores_both_abis_from_one_verified_native_run(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(platform='android', arch='arm64-v8a-x86_64',
                                   output=Path(directory), native_run='')
            manifest = {}
            records = [{'abi': abi, 'run_id': 123} for abi in app.ANDROID_ABIS]
            with mock.patch.dict(os.environ, {'GITHUB_REPOSITORY': 'owner/repo',
                                              'GH_TOKEN': 'fixture-token'}), \
                    mock.patch.object(native, 'restore', side_effect=records) as restore:
                app.restore_native(args, manifest)
        self.assertEqual(manifest['native_inputs'], records)
        self.assertEqual([call.kwargs['abi'] for call in restore.call_args_list],
                         list(app.ANDROID_ABIS))
        self.assertEqual([call.kwargs['run_id'] for call in restore.call_args_list], ['', '123'])
        self.assertEqual({call.kwargs['platform'] for call in restore.call_args_list}, {'android'})

    def test_immutable_pins_and_portable_paths(self):
        self.assertEqual(app.CORE_COMMIT, '8e031313ffc8d531c5a6b4d131f721f35da04c86')
        self.assertEqual(app.FLUTTER_COMMIT, 'adaf911c35c9136a7d18fc424d714c9ec7724e60')
        self.assertEqual(app.FLUTTER_TAG, '3.41.10-ohos-1.0.1')
        app.preflight(SimpleNamespace(platform='linux'), {})
        with self.assertRaisesRegex(RuntimeError, 'pinned release'):
            app.validate_flutter_version({'frameworkRevision': '0' * 40,
                                          'dartSdkVersion': '3.11.5'})

    def test_resolved_dependency_lock_is_package_specific(self):
        self.assertEqual(app.APP_DEPENDENCY_PATHS, {
            'qfli_studio_core': '../qflistudio-core',
            're_editor': '../qflistudio-core/vendor/re_editor',
            'xterm': '../qflistudio-core/vendor/xterm',
        })
        records = []
        for package, path in app.APP_DEPENDENCY_PATHS.items():
            dependency = 'direct main' if package == 'qfli_studio_core' else 'direct overridden'
            records.append(f'  {package}:\n    dependency: "{dependency}"\n'
                           f'    description:\n      path: "{path}"\n      relative: true\n'
                           '    source: path\n    version: "1.0.0"\n')
        lock = 'packages:\n' + ''.join(records) + 'sdks:\n  dart: ">=3.11.5 <4.0.0"\n'
        app.validate_app_lock(lock)
        invalid = [
            '',
            lock.replace('    source: path', '    source: hosted', 1),
            lock.replace('../qflistudio-core/vendor/xterm', '../ignored') +
            '# ../qflistudio-core/vendor/xterm\n',
            lock.replace('      relative: true', '      relative: false', 1),
            lock + '  xterm:\n    source: hosted\n',
        ]
        for text in invalid:
            with self.subTest(lock=text), self.assertRaisesRegex(RuntimeError, 'Resolved app lock'):
                app.validate_app_lock(text)

    def test_resolved_lock_is_complete_in_logs_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, reports = root / 'pubspec.lock', root / 'reports'
            with self.assertRaisesRegex(RuntimeError, 'Missing or empty file'):
                app.report_resolved_lock(source, reports, 'app-pubspec.lock')
            text = '# complete public lock\n' + '# content before tail limit\n' * 800 + 'packages: {}\n'
            source.write_text(text, encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                resolved, receipt = app.report_resolved_lock(source, reports, 'app-pubspec.lock')
            self.assertEqual(resolved, text)
            self.assertIn(text, output.getvalue())
            self.assertEqual(receipt['sha256'], hashlib.sha256(text.encode('utf-8')).hexdigest())
            self.assertEqual((reports / 'app-pubspec.lock').read_text(encoding='utf-8'), text)
            self.assertIn('::stop-commands::qfli-lock-', output.getvalue())
            self.assertIn('QFLI_LOCK_END app-pubspec.lock', output.getvalue())
            source.write_text('url: https://user:password@example.invalid/repo\n', encoding='utf-8')
            with redirect_stdout(io.StringIO()) as rejected, self.assertRaisesRegex(RuntimeError, 'unsafe text'):
                app.report_resolved_lock(source, reports, 'unsafe.lock')
            self.assertEqual(rejected.getvalue(), '')
            self.assertFalse((reports / 'unsafe.lock').exists())

    def test_prepare_requires_a_lock_after_pub_get(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = SimpleNamespace(platform='linux', output=root / 'output', flutter_root=root / 'sdk')
            manifest = {'core': {}}
            with mock.patch.object(app, 'ROOT', root), \
                    mock.patch.object(app, 'prepare_packs', return_value={}), \
                    mock.patch.object(app, 'run'), \
                    self.assertRaisesRegex(RuntimeError, 'Missing or empty file'):
                app.prepare(args, manifest)
            self.assertNotIn('dependencies_prepared', manifest)

    def test_sdk_identity_and_tooling_locks_reject_partial_matches(self):
        app.validate_flutter_version({'frameworkRevision': app.FLUTTER_COMMIT,
                                      'dartSdkVersion': app.DART_VERSION + ' (stable)'})
        for version in ('3.11.50', '3.11.5-dev.1', ''):
            with self.subTest(version=version), self.assertRaisesRegex(RuntimeError, 'pinned release'):
                app.validate_flutter_version({'frameworkRevision': app.FLUTTER_COMMIT,
                                              'dartSdkVersion': version})
        lock = 'packages:\n' + ''.join(
            f'  {package}:\n    dependency: "direct overridden"\n    description:\n'
            f'      path: pkgs/{package}\n      ref: {app.TOOLING_COMMIT}\n'
            f'      resolved-ref: {app.TOOLING_COMMIT}\n      url: {app.TOOLING_REPOSITORY}\n'
            '    source: git\n    version: "1.0.0"\n'
            for package in ('code_assets', 'hooks_runner'))
        self.assertTrue(app.tooling_resolved([lock]))
        self.assertFalse(app.tooling_resolved([]))
        self.assertFalse(app.tooling_resolved([lock.replace(app.TOOLING_COMMIT, app.TOOLING_COMMIT + '0')]))
        self.assertFalse(app.tooling_resolved([lock, lock.replace(app.TOOLING_COMMIT, '0' * 40)]))
        self.assertFalse(app.tooling_resolved([lock.replace('pkgs/hooks_runner', 'pkgs/code_assets')]))
        self.assertFalse(app.tooling_resolved([lock.replace('    source: git', '    source: hosted')]))

    def test_setup_flutter_uses_active_lock_and_retains_both_lock_receipts(self):
        def tooling_lock(*, bad=False):
            records = []
            for package in ('code_assets', 'hooks_runner'):
                ref = '0' * 40 if bad and package == 'code_assets' else app.TOOLING_COMMIT
                records.append(
                    f'  {package}:\n    dependency: "direct overridden"\n'
                    f'    description:\n      path: "pkgs/{package}"\n'
                    f'      ref: "{ref}"\n      resolved-ref: "{ref}"\n'
                    f'      url: "{app.TOOLING_REPOSITORY}"\n'
                    '    source: git\n    version: "1.0.0"\n')
            return 'packages:\n' + ''.join(records) + 'sdks:\n  dart: ">=3.11.5 <4.0.0"\n'

        def setup(root_lock, active_lock, *, expected_error=False):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                sdk = root / 'flutter'
                (sdk / '.git').mkdir(parents=True)
                tools = sdk / 'packages/flutter_tools'
                tools.mkdir(parents=True)
                for name, value in (('engine.version', app.ENGINE_COMMIT),
                                    ('engine.ohos.version', app.OHOS_ENGINE_COMMIT),
                                    ('engine.ohos.har.version', app.OHOS_ENGINE_COMMIT)):
                    (sdk / 'bin/internal').mkdir(parents=True, exist_ok=True)
                    (sdk / 'bin/internal' / name).write_text(value + '\n', encoding='utf-8')
                (sdk / 'pubspec.lock').write_text(root_lock, encoding='utf-8')
                (tools / 'pubspec.lock').write_text(active_lock, encoding='utf-8')
                args = SimpleNamespace(platform='linux', flutter_root=sdk, output=root / 'out',
                                       core=root / 'qflistudio-core')
                (args.output / 'reports').mkdir(parents=True)
                manifest = {'flutter': {}}

                def run_command(command, *unused, **options):
                    if '--version' in command:
                        return json.dumps({'frameworkRevision': app.FLUTTER_COMMIT,
                                           'dartSdkVersion': app.DART_VERSION + ' (stable)'})
                    return ''

                with mock.patch.object(app, 'checkout_flutter_release'), \
                        mock.patch.object(app, 'environment', return_value={}), \
                        mock.patch.object(app, 'publish_environment'), \
                        mock.patch.object(app, 'run', side_effect=run_command), \
                        redirect_stdout(io.StringIO()):
                    if expected_error:
                        with self.assertRaisesRegex(RuntimeError, 'active Flutter tooling lock'):
                            app.setup_flutter(args, manifest)
                    else:
                        app.setup_flutter(args, manifest)
                self.assertEqual(len(manifest['flutter']['resolved_locks']), 2)
                self.assertTrue((args.output / 'reports/flutter-root-pubspec.lock').is_file())
                self.assertTrue((args.output / 'reports/flutter-tools-pubspec.lock').is_file())
                self.assertEqual(manifest['flutter']['lock_authority'],
                                 'packages/flutter_tools/pubspec.lock')
                self.assertEqual(manifest['flutter'].get('tooling_overrides_verified_in_lock', False),
                                 not expected_error)

        # The root SDK reference lock may use hosted records. The active tool
        # lock must satisfy the exact pinned git identity.
        setup('packages:\n  code_assets:\n    source: hosted\n', tooling_lock())
        # A correct root lock cannot hide a conflicting active tooling lock.
        setup(tooling_lock(), tooling_lock(bad=True), expected_error=True)

    def test_setup_flutter_prepares_ohos_core_after_lock_verification_and_propagates_failure(self):
        for platform in ('windows', 'ohos'):
            for rejected in (False, True):
                with self.subTest(platform=platform, rejected=rejected), \
                        tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    sdk = root / 'flutter'
                    (sdk / '.git').mkdir(parents=True)
                    (sdk / 'packages/flutter_tools').mkdir(parents=True)
                    (sdk / 'bin/internal').mkdir(parents=True)
                    for name, value in (('engine.version', app.ENGINE_COMMIT),
                                        ('engine.ohos.version', app.OHOS_ENGINE_COMMIT),
                                        ('engine.ohos.har.version', app.OHOS_ENGINE_COMMIT)):
                        (sdk / 'bin/internal' / name).write_text(value + '\n', encoding='utf-8')
                    for path in (sdk / 'pubspec.lock', sdk / 'packages/flutter_tools/pubspec.lock'):
                        path.write_text('packages: {}\n', encoding='utf-8')
                    args = SimpleNamespace(platform=platform, flutter_root=sdk, output=root / 'out',
                                           core=root / 'qflistudio-core')
                    reports = args.output / 'reports'
                    reports.mkdir(parents=True)
                    manifest = {'flutter': {}}
                    env = {'QFLI_TEST_ENV': 'preserved'}
                    failure = RuntimeError('core preparation rejected the SDK')
                    command = [app.sys.executable, '-B', args.core / 'tool/ci/prepare_flutter_core.py',
                               '--flavor', 'ohos', '--sdk-root', sdk,
                               '--sdk-revision', app.FLUTTER_COMMIT]

                    def run_command(actual, log, **options):
                        if '--version' in actual:
                            return json.dumps({'frameworkRevision': app.FLUTTER_COMMIT,
                                               'dartSdkVersion': app.DART_VERSION + ' (stable)'})
                        if actual == command:
                            self.assertTrue(manifest['flutter']['tooling_overrides_verified_in_lock'])
                            self.assertEqual(log, reports / 'core-flutter-preparation.log')
                            self.assertIs(options['env'], env)
                            if rejected:
                                raise failure
                        return ''

                    with mock.patch.object(app, 'checkout_flutter_release'), \
                            mock.patch.object(app, 'environment', return_value=env), \
                            mock.patch.object(app, 'publish_environment'), \
                            mock.patch.object(app, 'tooling_resolved', return_value=True), \
                            mock.patch.object(app, 'run', side_effect=run_command) as run, \
                            redirect_stdout(io.StringIO()):
                        if rejected:
                            with self.assertRaises(RuntimeError) as caught:
                                app.setup_flutter(args, manifest)
                            self.assertIs(caught.exception, failure)
                        else:
                            app.setup_flutter(args, manifest)
                    expected = mock.call(command, reports / 'core-flutter-preparation.log', env=env)
                    self.assertEqual(run.call_args_list.count(expected), 1)
                    self.assertEqual(run.call_args_list[-1], expected)

    def test_host_contract_workflow_installs_the_required_transpiler(self):
        workflow = (app.ROOT / '.github/workflows/cloud-checks.yml').read_text(encoding='utf-8')
        self.assertIn('typescript@4.9.5', workflow)
        self.assertIn('QFLI_TYPESCRIPT:', workflow)
        self.assertLess(workflow.index('typescript@4.9.5'), workflow.index('node --test'))
        for path in ('ohos/**', 'scripts/**', 'tool/verify_*'):
            self.assertIn("- '" + path + "'", workflow)

    def test_sanitized_ohos_profile_is_idempotent(self):
        profile = {'app': {'signingConfigs': [], 'products': [{
            'targetSdkVersion': app.OHOS_TARGET_SDK,
            'compatibleSdkVersion': app.OHOS_COMPATIBLE_SDK}]}}
        self.assertEqual(app.strip_signing(json.loads(json.dumps(profile))), profile)
        dirty = json.loads(json.dumps(profile))
        dirty['app']['signingConfigs'] = [{'name': 'do-not-use'}]
        dirty['app']['products'][0]['signingConfig'] = 'do-not-use'
        self.assertEqual(app.strip_signing(dirty), profile)

    def test_unsafe_archive_paths_and_checksums_are_rejected(self):
        for name in ('../escape', '/absolute', 'C:/escape', 'a\\escape', ''):
            with self.subTest(name=name), self.assertRaises(ValueError):
                native.safe_name(name)
        with self.assertRaises(ValueError):
            native.read_checksums('0' * 64 + '  provenance.json\n' +
                                  '0' * 64 + '  provenance.json\n')
        with self.assertRaises(ValueError):
            native.require_https('http://storage.invalid/archive')
        with self.assertRaises(ValueError):
            native.require_https('https://user:pass@storage.invalid/archive')

    def test_native_provenance_mismatch_is_rejected(self):
        args = dict(platform='ohos', abi='arm64-v8a', repository='owner/repo',
                    commit='a' * 40, recipe='b' * 64, inputs={'version': 1})
        value = {'platform': 'ohos', 'abi': 'arm64-v8a', 'repository': 'owner/repo',
                 'commit': 'a' * 40, 'recipe_sha256': 'b' * 64,
                 'retained_inputs': {'version': 1}}
        self.assertIsNone(native.check_provenance(value, **args))
        value['recipe_sha256'] = 'c' * 64
        self.assertIsNotNone(native.check_provenance(value, **args))
        self.assertIn('native/openjdk/ci', native.recipe_paths('ohos'))
        self.assertIn('native/openjdk/stage.ps1', native.recipe_paths('ohos'))

    def test_artifact_checksum_corruption_is_rejected(self):
        body = io.BytesIO()
        names = {'openjdk-ohos-arm64-v8a-image.tar.gz': b'image',
                 'openjdk-ohos-arm64-v8a-staged.tar.gz': b'staged',
                 'provenance.json': b'{}'}
        with zipfile.ZipFile(body, 'w') as archive:
            for name, data in names.items():
                archive.writestr(name, data)
            archive.writestr('SHA256SUMS', ''.join(
                f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in names.items()))
        body.seek(0)
        with zipfile.ZipFile(body) as archive:
            provenance, staged = native.open_artifact(archive, 'ohos', 'arm64-v8a')
            self.assertEqual(provenance, {})
            self.assertTrue(staged.endswith('-staged.tar.gz'))
        broken = io.BytesIO()
        with zipfile.ZipFile(broken, 'w') as archive:
            for name, data in names.items():
                archive.writestr(name, data)
            archive.writestr('SHA256SUMS', ''.join(
                f'{"0" * 64}  {name}\n' for name in names))
        broken.seek(0)
        with zipfile.ZipFile(broken) as archive, self.assertRaisesRegex(ValueError, 'Checksum'):
            native.open_artifact(archive, 'ohos', 'arm64-v8a')

    def test_staged_wrong_architecture_rejected(self):
        data = bytearray(64)
        data[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<H', data, 18, 62)
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode='w:gz') as archive:
            info = tarfile.TarInfo('native/build/ohos/jniLibs/arm64-v8a/libjvm.so')
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        stream.seek(0)
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, 'ELF'):
            native.extract_staged(stream, Path(directory), 'ohos', 'arm64-v8a')

    @staticmethod
    def mobile_fixture(root, platform='ohos', abi='arm64-v8a'):
        """Create source-only synthetic mobile inputs for hosted contract tests."""
        library_dir, data_dir, staged_dir = app.MOBILE_LAYOUT[platform][:3]

        def elf(payload):
            header = bytearray(64)
            header[:6] = b'\x7fELF\x02\x01'
            struct.pack_into('<H', header, 18, native.MACHINE[abi])
            return bytes(header) + payload

        prefixes, data_files = native.allowed_members(platform, abi)
        runtime = {name: elf(name.encode('ascii'))
                   for name in ('libjvm.so', 'libqfli_java.so', 'libqfli_javac.so')}
        data = {'zip': b'verified JDK data archive', 'json': b'{"version":1}'}
        files = {}
        for prefix in prefixes:
            for name, body in runtime.items():
                files[prefix + name] = hashlib.sha256(body).hexdigest()
                path = root / (prefix + name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
        for name in data_files:
            body = data[name.rsplit('.', 1)[1]]
            files[name] = hashlib.sha256(body).hexdigest()
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        records = [{'platform': platform, 'abi': abi, 'files': files}]
        payload = {f'{library_dir}/{abi}/{name}': body for name, body in runtime.items()}
        payload.update({f'{data_dir}/jdk-{abi}.{kind}': body for kind, body in data.items()})
        if platform == 'ohos':
            payload[app.MOBILE_MARKER[platform]] = json.dumps({
                'app': {'bundleName': app.OHOS_BUNDLE_NAME}}).encode('utf-8')
            payload['pack.info'] = json.dumps({
                'summary': {'app': {'bundleName': app.OHOS_BUNDLE_NAME}},
                'packages': []}).encode('utf-8')
        else:
            payload[app.MOBILE_MARKER[platform]] = b'{}'
        for pack in app.PACK_ASSETS:
            payload[f'resources/rawfile/flutter_assets/{pack}/fixture'] = b'asset'
        for name in ('libapp.so', 'libflutter.so', 'libqfli_ohos.so', 'libplugin.so'):
            original = elf(b'same-build unstripped ' + name.encode('ascii'))
            # Model packaging changing a Flutter/plugin ELF, without claiming
            # these synthetic bytes reproduce any real Hvigor strip algorithm.
            payload[f'{library_dir}/{abi}/{name}'] = elf(b'same-build packaged ' + name.encode('ascii'))
            path = root / f'{staged_dir}/{abi}/{name}'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(original)
        return records, payload

    @staticmethod
    def write_mobile_fixture(package, payload):
        with zipfile.ZipFile(package, 'w') as archive:
            for name, body in payload.items():
                archive.writestr(name, body)

    @staticmethod
    def write_ohos_app_fixture(package, embedded_hap, bundle_name=app.OHOS_BUNDLE_NAME,
                               embedded_haps=None):
        pack_info = json.dumps({'summary': {'app': {'bundleName': bundle_name}},
                                'packages': []}).encode('utf-8')
        with zipfile.ZipFile(package, 'w') as archive:
            archive.writestr('pack.info', pack_info)
            if embedded_haps is None:
                archive.write(embedded_hap, 'entry-default-unsigned.hap')
            else:
                for index, inner_hap in enumerate(embedded_haps):
                    archive.write(inner_hap, f'entry-{index}.hap')

    def test_ohos_app_checks_inner_hap_and_all_payload_members(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            abi = 'arm64-v8a'
            standalone = root / 'entry-default-unsigned.hap'
            self.write_mobile_fixture(standalone, payload)
            embedded_payload = dict(payload)
            embedded_payload['pack.info'] = json.dumps({
                'summary': {'app': {'bundleName': app.OHOS_BUNDLE_NAME}},
                'packages': [], 'rewritten': True}).encode('utf-8')
            embedded = root / 'embedded.hap'
            self.write_mobile_fixture(embedded, embedded_payload)
            package = root / 'unsigned.app'
            self.write_ohos_app_fixture(package, embedded)
            scratch = root / 'scratch'
            scratch.mkdir()
            result = app.inspect_ohos_app(package, standalone, abi, records, scratch)
            self.assertEqual(result['bundle_name'], app.OHOS_BUNDLE_NAME)
            self.assertEqual(result['payload_comparison'],
                             'all_inner_hap_members_sha256_except_pack.info')
            self.assertEqual(result['inner_hap_inspection']['native_comparison'],
                             'verified_prebuild_native_inputs_files_sha256')

            for inner_haps, expected in (([], 'exactly one HAP, found 0'),
                                         ([embedded, embedded], 'exactly one HAP, found 2')):
                with self.subTest(inner_hap_count=len(inner_haps)):
                    self.write_ohos_app_fixture(
                        package, None, embedded_haps=inner_haps)
                    with self.assertRaisesRegex(RuntimeError, expected):
                        app.inspect_ohos_app(package, standalone, abi, records, scratch)

            changed_payload = dict(embedded_payload)
            changed_payload[f'libs/{abi}/libapp.so'] += b'tampered Flutter payload'
            self.write_mobile_fixture(embedded, changed_payload)
            self.write_ohos_app_fixture(package, embedded)
            with self.assertRaisesRegex(RuntimeError, 'payload differs'):
                app.inspect_ohos_app(package, standalone, abi, records, scratch)

            self.write_ohos_app_fixture(package, standalone, 'com.example.changed')
            with self.assertRaisesRegex(RuntimeError, 'APP bundleName'):
                app.inspect_ohos_app(package, standalone, abi, records, scratch)

    def test_ohos_unsigned_inspection_rejects_signature_metadata_and_gap_blocks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            abi = 'arm64-v8a'
            package = root / 'unsigned.hap'
            asset_payload = dict(payload)
            asset_payload.update({'resources/rawfile/ca.pem': b'CA certificate asset',
                                  'resources/rawfile/ca.der': b'DER certificate asset',
                                  'resources/rawfile/ca.mf': b'application asset'})
            self.write_mobile_fixture(package, asset_payload)
            with zipfile.ZipFile(package) as archive:
                app.assert_unsigned_ohos_archive(package, archive)
                app.archive_payload_hashes(archive)
            self.assertEqual(app.inspect_mobile(package, 'ohos', abi, records)['abi'], abi)

            signed_entry = dict(payload)
            signed_entry['META-INF/CERT.P7B'] = b'certificate'
            self.write_mobile_fixture(package, signed_entry)
            with zipfile.ZipFile(package) as archive, self.assertRaisesRegex(
                    RuntimeError, 'signature metadata'):
                app.assert_unsigned_ohos_archive(package, archive)

            self.write_mobile_fixture(package, payload)
            raw = package.read_bytes()
            with zipfile.ZipFile(package) as archive:
                central = archive.start_dir
            eocd = raw.rfind(b'PK\x05\x06')
            signature_block = b'OpenHarmony signed package block'
            changed = bytearray(raw[:central] + signature_block + raw[central:])
            moved_eocd = eocd + len(signature_block)
            central_offset = struct.unpack_from('<I', raw, eocd + 16)[0]
            struct.pack_into('<I', changed, moved_eocd + 16,
                             central_offset + len(signature_block))
            package.write_bytes(changed)
            with zipfile.ZipFile(package) as archive, self.assertRaisesRegex(
                    RuntimeError, 'signing block'):
                app.assert_unsigned_ohos_archive(package, archive)

    def test_android_package_requires_exact_dual_abi_coverage_and_saved_native_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = [], {}
            for abi in app.ANDROID_ABIS:
                restored, entries = self.mobile_fixture(root, 'android', abi)
                records += restored
                payload.update(entries)
            package = root / 'release.apk'
            for abi in app.ANDROID_ABIS:
                self.write_mobile_fixture(package, payload)
                result = app.inspect_mobile(package, 'android', abi, records)
                self.assertEqual(result['abi'], abi)
                self.assertEqual(result['packaged_elf']['libjvm.so']['machine'], native.MACHINE[abi])
                self.assertEqual(result['native_comparison'],
                                 'verified_prebuild_native_inputs_files_sha256')
                changed = dict(payload)
                changed[f'lib/{abi}/libjvm.so'] += b'tampered'
                self.write_mobile_fixture(package, changed)
                with self.assertRaisesRegex(RuntimeError, 'native library differs'):
                    app.inspect_mobile(package, 'android', abi, records)
            for abi in app.ANDROID_ABIS:
                changed = {name: body for name, body in payload.items()
                           if not name.startswith(f'lib/{abi}/')}
                self.write_mobile_fixture(package, changed)
                with self.assertRaisesRegex(RuntimeError, 'package holds ABIs'):
                    app.inspect_mobile(package, 'android', app.ANDROID_ABIS[0], records)
            changed = dict(payload)
            changed['lib/armeabi-v7a/libjvm.so'] = b'unsupported ABI'
            self.write_mobile_fixture(package, changed)
            with self.assertRaisesRegex(RuntimeError, 'package holds ABIs'):
                app.inspect_mobile(package, 'android', app.ANDROID_ABIS[0], records)

    def test_mobile_jdk_uses_prebuild_hashes_not_flutter_output_glob(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            abi = 'arm64-v8a'
            package = root / 'build/ohos/hap/entry-default-unsigned.hap'
            package.parent.mkdir(parents=True)
            # This package fixture exercises byte identity. The OHOS workflow
            # obtains the real pair from the pinned producer before compilation.
            capability = b'{"fixture":true}'
            member = 'resources/rawfile/' + app.OHOS_CAPABILITIES_NAME
            payload[member] = capability
            staged = root / app.MOBILE_LAYOUT['ohos'][3] / app.OHOS_CAPABILITIES_NAME
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(capability)
            report = root / 'output/reports/capabilities/capabilities.sha256'
            report.parent.mkdir(parents=True)
            report.write_bytes(hashlib.sha256(capability).hexdigest().encode('ascii'))
            self.write_mobile_fixture(package, payload)
            app_package = root / app.OHOS_APP_OUTPUT
            app_package.parent.mkdir(parents=True)
            self.write_ohos_app_fixture(app_package, package)
            (root / 'pubspec.yaml').write_text('version: 1.0.0+1\n', encoding='utf-8')
            args = SimpleNamespace(platform='ohos', arch=abi, output=root / 'output')
            manifest = {'native_inputs': records}
            with mock.patch.object(app, 'ROOT', root):
                app.collect(args, manifest)
                self.assertEqual(manifest['ohos_capabilities'], {
                    'member': member, 'bytes': len(capability),
                    'sha256': hashlib.sha256(capability).hexdigest()})
                for value in (None, b'{"fixture":null}', b'{}'):
                    with self.subTest(capability=value):
                        changed = root / 'different-resource.hap'
                        with zipfile.ZipFile(changed, 'w') as archive:
                            if value is not None:
                                archive.writestr(member, value)
                        with self.assertRaisesRegex(RuntimeError, 'capability'):
                            app.inspect_ohos_capabilities(changed, args.output / 'reports')
            inspections = json.loads(
                (args.output / 'reports/package-inspection.json').read_text(encoding='utf-8'))
            result = next(item for item in inspections if item['format'] == 'hap')
            self.assertEqual({item['format'] for item in inspections}, {'hap', 'app'})
            self.assertEqual({item['format'] for item in manifest['packages']}, {'hap', 'app'})
            packaged_names = {Path(item['path']).name for item in manifest['packages']}
            package_directory = args.output / 'packages'
            self.assertEqual({path.name for path in package_directory.iterdir()}, packaged_names)
            self.assertEqual(len(packaged_names), 2)
            self.assertNotIn('app-entry.hap', packaged_names)
            with zipfile.ZipFile(args.output / manifest['flutter_intermediate']) as embedded:
                self.assertEqual(embedded.read(f'libs/{abi}/libapp.so'), payload[f'libs/{abi}/libapp.so'])
                self.assertEqual(embedded.read(f'libs/{abi}/libflutter.so'), payload[f'libs/{abi}/libflutter.so'])
            self.assertEqual(result['staged_jdk_libraries'],
                             ['libjvm.so', 'libqfli_java.so', 'libqfli_javac.so'])
            self.assertEqual(result['native_comparison'],
                             'verified_prebuild_native_inputs_files_sha256')
            self.assertNotEqual(app.digest(root / f'ohos/entry/libs/{abi}/libapp.so'),
                                result['packaged_elf']['libapp.so']['sha256'])
            for name in ('libapp.so', 'libflutter.so', 'libqfli_ohos.so', 'libplugin.so'):
                self.assertNotIn(name, result['staged_jdk_libraries'])
                self.assertNotIn(f'libs/{abi}/{name}', result['native_files_sha256'])
                identity = result['packaged_elf'][name]
                self.assertEqual(identity['member'], f'libs/{abi}/{name}')
                self.assertEqual(identity['elf_class'], 64)
                self.assertEqual(identity['byte_order'], 'little')
                self.assertEqual(identity['machine'], native.MACHINE[abi])
                self.assertEqual(identity['sha256'], hashlib.sha256(payload[identity['member']]).hexdigest())
                self.assertEqual(identity['bytes'], len(payload[identity['member']]))

    def test_mobile_native_provenance_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            package = root / 'unsigned.hap'
            self.write_mobile_fixture(package, payload)
            abi = 'arm64-v8a'
            canonical = f'native/build/ohos/jniLibs/{abi}/libjvm.so'
            mirror = f'ohos/entry/libs/{abi}/libjvm.so'
            invalid = [None, [], {}, [records[0], records[0]],
                       [{'platform': 'ohos', 'abi': 'x86_64', 'files': records[0]['files']}],
                       [{'platform': 'ohos', 'abi': abi}],
                       [{'platform': 'ohos', 'abi': abi, 'files': []}]]
            for missing in (canonical, mirror, f'native/build/ohos/assets/jdk-{abi}.zip',
                            f'ohos/entry/src/main/resources/rawfile/jdk-{abi}.json'):
                changed = json.loads(json.dumps(records))
                del changed[0]['files'][missing]
                invalid.append(changed)
            for path, value in ((canonical, 'not-a-digest'), (mirror, '0' * 64),
                                (f'native/build/ohos/jniLibs/{abi}/nested/extra.so', '0' * 64),
                                (f'native/build/ohos/jniLibs/{abi}/libapp.so', '0' * 64),
                                ('unexpected/path', '0' * 64)):
                changed = json.loads(json.dumps(records))
                changed[0]['files'][path] = value
                invalid.append(changed)
            for index, value in enumerate(invalid):
                with self.subTest(case=index), self.assertRaisesRegex(RuntimeError, 'native-input provenance'):
                    app.inspect_mobile(package, 'ohos', abi, value)

    def test_mobile_native_tamper_cannot_redefine_saved_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            abi = 'arm64-v8a'
            cases = [(f'libs/{abi}/libjvm.so',
                      (f'native/build/ohos/jniLibs/{abi}/libjvm.so',
                       f'ohos/entry/libs/{abi}/libjvm.so'), 'native library differs'),
                     (f'resources/rawfile/jdk-{abi}.json',
                      (f'native/build/ohos/assets/jdk-{abi}.json',
                       f'ohos/entry/src/main/resources/rawfile/jdk-{abi}.json'), 'JDK manifest differs'),
                     (f'resources/rawfile/jdk-{abi}.zip',
                      (f'native/build/ohos/assets/jdk-{abi}.zip',
                       f'ohos/entry/src/main/resources/rawfile/jdk-{abi}.zip'), 'JDK archive differs')]
            package = root / 'tampered.hap'
            for member, staged_paths, error in cases:
                with self.subTest(member=member):
                    changed = dict(payload)
                    changed[member] += b'tampered after native restore'
                    # Mutating both source copies must not bless changed package
                    # bytes. Only the saved restore hashes remain authoritative.
                    for path in staged_paths:
                        (root / path).write_bytes(changed[member])
                    self.write_mobile_fixture(package, changed)
                    with mock.patch.object(app, 'ROOT', root), self.assertRaisesRegex(RuntimeError, error):
                        app.inspect_mobile(package, 'ohos', abi, records)

    def test_mobile_flutter_and_plugin_elf_identity_is_not_a_hash_bypass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, payload = self.mobile_fixture(root)
            package = root / 'bad-elf.hap'
            abi = 'arm64-v8a'
            for name in ('libapp.so', 'libflutter.so', 'libqfli_ohos.so', 'libplugin.so'):
                member = f'libs/{abi}/{name}'
                wrong_machine = bytearray(payload[member])
                struct.pack_into('<H', wrong_machine, 18, 62)
                wrong_class = bytearray(payload[member])
                wrong_class[4] = 1
                wrong_endian = bytearray(payload[member])
                wrong_endian[5] = 2
                for body in (b'not ELF', wrong_machine, wrong_class, wrong_endian):
                    with self.subTest(name=name, header=bytes(body[:20])):
                        changed = dict(payload)
                        changed[member] = bytes(body)
                        self.write_mobile_fixture(package, changed)
                        with self.assertRaisesRegex(RuntimeError, 'packaged ELF'):
                            app.inspect_mobile(package, 'ohos', abi, records)

    def test_ipa_keeps_modes_links_and_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / 'Runner.app'
            bundle.mkdir()
            (bundle / 'Runner').write_bytes(b'unsigned-test-payload')
            (bundle / 'Runner').chmod(0o755)
            (bundle / 'alias').symlink_to('Runner')
            destination = root / 'test.ipa'
            installers.create_ipa(bundle, destination)
            with zipfile.ZipFile(destination) as archive:
                self.assertEqual(archive.read('Payload/Runner.app/Runner'), b'unsigned-test-payload')
                self.assertTrue(stat.S_ISLNK(archive.getinfo('Payload/Runner.app/alias').external_attr >> 16))

    def test_collect_installer_scratch_parent_is_windows_only(self):
        for platform in ('windows', 'linux', 'macos', 'ios'):
            for has_runner_temp in (True, False):
                with self.subTest(platform=platform, has_runner_temp=has_runner_temp), \
                        tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    args = SimpleNamespace(platform=platform, arch=app.TARGETS[platform]['arch'],
                                           output=root / 'checkout/build/app-package' / platform)
                    args.output.mkdir(parents=True)
                    (root / 'pubspec.yaml').write_text('version: 1.0.0+1\n', encoding='utf-8')
                    runner_temp = root / 'runner-temp'
                    runner_temp.mkdir()
                    manifest = {}
                    failure = RuntimeError('Installer boundary reached')
                    with ExitStack() as stack:
                        stack.enter_context(mock.patch.object(app, 'ROOT', root))
                        stack.enter_context(mock.patch.dict(os.environ, {'RUNNER_TEMP': str(runner_temp)}))
                        if not has_runner_temp:
                            del os.environ['RUNNER_TEMP']
                        stack.enter_context(mock.patch.object(app, 'inspect_bundle', return_value={}))
                        stack.enter_context(mock.patch.object(installers, 'prepare_windows_runtime',
                                                             return_value={}))
                        stack.enter_context(mock.patch.object(app, 'zip_directory'))
                        stack.enter_context(mock.patch.object(app, 'archive_directory'))
                        stack.enter_context(mock.patch.object(app, 'receipt', return_value={}))
                        create = stack.enter_context(mock.patch.object(installers, 'create',
                                                                      side_effect=failure))
                        scratch = stack.enter_context(mock.patch.object(
                            app.tempfile, 'TemporaryDirectory', wraps=tempfile.TemporaryDirectory))
                        expected_calls = [mock.call(prefix='app-package-', dir=args.output.parent)]
                        if platform == 'windows' and not has_runner_temp:
                            with self.assertRaises(KeyError) as caught:
                                app.collect(args, manifest)
                            self.assertEqual(caught.exception.args, ('RUNNER_TEMP',))
                            create.assert_not_called()
                        else:
                            with self.assertRaises(RuntimeError) as caught:
                                app.collect(args, manifest)
                            self.assertIs(caught.exception, failure)
                            parent = runner_temp if platform == 'windows' else args.output.parent
                            expected_calls.append(mock.call(prefix='app-installer-', dir=parent,
                                                            ignore_cleanup_errors=True))
                            create.assert_called_once()
                            options = create.call_args.kwargs
                            self.assertEqual(options['work'].parent, parent)
                            self.assertTrue(options['work'].name.startswith('app-installer-'))
                            self.assertEqual(options['bundle'], root / app.BUNDLES[platform])
                            self.assertEqual(options['staging'].parent, args.output.parent)
                            self.assertEqual(options['reports'], args.output / 'reports')
                            self.assertIs(options['run'], app.run)
                            self.assertIs(options['redact'], app.redact)
                        self.assertEqual(scratch.call_args_list, expected_calls)
                    self.assertFalse((args.output / 'packages').exists())
                    self.assertNotIn('packages', manifest)

    def windows_install_failure(self, *, sidecar=None, broken_diagnostics=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler = root / 'programs/Inno Setup 6/ISCC.exe'
            compiler.parent.mkdir(parents=True)
            compiler.write_bytes(b'compiler is mocked, never executed')
            bundle, staging, reports, work = [root / name for name in
                                             ('bundle', 'staging', 'reports', 'work')]
            for path in (bundle, staging, reports, work):
                path.mkdir()
            install_error = RuntimeError('Install command failed (5)')

            def run_command(command, log, **options):
                if Path(command[0]) == compiler:
                    return ''
                self.assertEqual(Path(command[0]), staging / 'qflijvmx-windows-x64-setup.exe')
                self.assertIn('/VERYSILENT', command)
                self.assertIn('/DIR=' + str(work / 'installed'), command)
                log.write_text('Mock installer stdout\n', encoding='utf-8')
                if sidecar is not None:
                    (reports / 'inno-install.log').write_bytes(sidecar)
                raise install_error

            output = io.StringIO()
            with ExitStack() as stack:
                stack.enter_context(mock.patch.dict(os.environ, {'GITHUB_ACTIONS': 'true'}))
                stack.enter_context(mock.patch.object(installers, 'program_files',
                                                     return_value=[root / 'programs']))
                stack.enter_context(mock.patch.object(installers.shutil, 'which', return_value=None))
                compare = stack.enter_context(mock.patch.object(installers, 'same_tree'))
                inventory = stack.enter_context(mock.patch.object(installers, 'inventory'))
                run = mock.Mock(side_effect=run_command)
                if broken_diagnostics:
                    stack.enter_context(mock.patch.object(Path, 'read_bytes',
                                                         side_effect=OSError('diagnostic read failed')))
                stack.enter_context(redirect_stdout(output))
                with self.assertRaises(RuntimeError) as raised:
                    installers.create(platform='windows', arch='x64', bundle=bundle,
                                      staging=staging, reports=reports, work=work,
                                      version={'name': '1.0.0', 'build': '1'}, run=run,
                                      root=root, redact=app.redact)
                self.assertIs(raised.exception, install_error)
                self.assertEqual(run.call_count, 2)  # Compile and install, never uninstall.
                compare.assert_not_called()
                inventory.assert_not_called()
            retained = reports / 'inno-install.log'
            return output.getvalue(), (retained.read_text(encoding='utf-8')
                                       if retained.is_file() and not broken_diagnostics else None)

    def test_windows_install_failure_exposes_complete_sanitized_utf16_sidecar(self):
        prefix = 'Detailed installation failure before the old tail limit\n'
        content = (prefix + 'Public installer context\n' * 800
                   + 'token=do-not-publish-this-value\n'
                   + '::error::literal installer diagnostic\n'
                   + 'Detailed installation failure at the end\n')
        self.assertGreater(len(content), 12000)
        output, retained = self.windows_install_failure(sidecar=content.encode('utf-16'))
        expected = content.replace('token=do-not-publish-this-value',
                                   '[sensitive diagnostic line redacted]')
        self.assertEqual(retained, expected)
        self.assertIn(expected, output)
        self.assertNotIn('do-not-publish-this-value', output)
        lines = output.splitlines()
        for name in ('inno-run.log', 'inno-install.log'):
            begin = lines.index('WINDOWS_INSTALL_DIAGNOSTIC_BEGIN ' + name)
            end = lines.index('WINDOWS_INSTALL_DIAGNOSTIC_END ' + name)
            stop = lines[begin - 1]
            self.assertRegex(stop, r'^::stop-commands::qfli-inno-[0-9a-f]{32}$')
            self.assertEqual(lines[end + 1], '::' + stop.removeprefix('::stop-commands::') + '::')
        self.assertLess(lines.index('WINDOWS_INSTALL_DIAGNOSTIC_BEGIN inno-install.log'),
                        lines.index('::error::literal installer diagnostic'))
        self.assertLess(lines.index('::error::literal installer diagnostic'),
                        lines.index('WINDOWS_INSTALL_DIAGNOSTIC_END inno-install.log'))

    def test_windows_install_failure_reports_missing_sidecar_without_hiding_failure(self):
        output, retained = self.windows_install_failure()
        self.assertIsNone(retained)
        self.assertIn('Windows installer diagnostic unavailable: inno-install.log', output)
        self.assertIn('Mock installer stdout', output)

    def test_windows_install_failure_survives_diagnostic_read_error(self):
        output, _ = self.windows_install_failure(broken_diagnostics=True)
        self.assertIn('Windows installer diagnostics could not be emitted.', output)

    def test_evidence_distinguishes_workflow_and_checkout_sha(self):
        repository = os.environ['GITHUB_REPOSITORY']
        class API:
            def json(self, path):
                if path.endswith('/jobs?per_page=100&page=1'):
                    return {'total_count': 1, 'jobs': [{'id': 2, 'name': 'Package / linux',
                            'status': 'completed', 'conclusion': 'success',
                            'html_url': 'https://github.com/example/job', 'steps': []}]}
                return {'name': 'Application packages', 'repository': {'full_name': repository},
                        'status': 'completed', 'conclusion': 'failure', 'id': 1,
                        'run_attempt': 1, 'head_sha': 'a' * 40, 'head_branch': 'main',
                        'html_url': 'https://github.com/example/run', 'event': 'workflow_run'}
            def artifacts(self, run_id):
                return [{'id': 3, 'name': 'packages-linux-' + 'b' * 40 + '-1', 'expired': False}]
        report = evidence.collect(API(), '1')
        self.assertEqual(report['head_sha'], 'a' * 40)
        self.assertEqual(report['platforms']['linux']['package_checkout_commits'], ['b' * 40])
        self.assertTrue(report['platforms']['linux']['available'])
        self.assertEqual(report['platforms']['android']['acceptance'],
                         'pending_content_and_runtime_review')
        self.assertEqual(report['platforms']['android']['supported_abis'], ['arm64-v8a', 'x86_64'])
        self.assertIn('armeabi-v7a', report['platforms']['android']['follow_up'])

    def test_tar_and_zip_payloads_are_read_back(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / 'bundle'
            bundle.mkdir()
            (bundle / 'app').write_bytes(b'compiled-payload')
            (bundle / 'app').chmod(0o755)
            app.archive_directory(bundle, root / 'bundle.tar.gz', 'bundle')
            app.zip_directory(bundle, root / 'bundle.zip', 'bundle')
            self.assertTrue((root / 'bundle.tar.gz').is_file())
            self.assertTrue((root / 'bundle.zip').is_file())

    def test_package_checksums_do_not_reference_other_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'packages').mkdir()
            (root / 'packages/app.zip').write_bytes(b'package')
            (root / 'reports').mkdir()
            (root / 'reports/log.txt').write_text('diagnostic', encoding='utf-8')
            (root / 'provenance.json').write_text('{}', encoding='utf-8')
            app.write_checksums(root)
            sums = native.read_checksums((root / 'SHA256SUMS').read_text(encoding='utf-8'))
            self.assertEqual(set(sums), {'packages/app.zip', 'provenance.json'})


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Run regression tests on GitHub Actions only; local validation is prohibited')
    unittest.main(verbosity=2)
