#!/usr/bin/env python3
"""Build QFLIJVMX application packages on GitHub Actions and keep the evidence.

Each job builds one target with the pinned Flutter-OH SDK. The helper stores
packages, reports, provenance and checksums below build/app-package/<target>.

Commands, in workflow order:

    targets        write the job matrix for the selected target
    init           create the output directory and the manifest
    setup-ohos     download and verify the OHOS command-line tools
    setup-flutter  check out and verify the pinned Flutter-OH SDK
    native-inputs  restore the bundled JDK from a Native OpenJDK artifact
    prepare-ohos-receiver  synchronize the accepted shared receiver source
    build          build, inspect and package the application
    finalize       write provenance, checksums and the job summary

Signing: the helper never reads local signing material. See SIGNING.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import traceback
import zipfile

import ci_android_package_identity as android_identity
import ci_app_installers as installers
from ci_java_toolchain_assets import load_capability_outputs
import ci_native_inputs as native_inputs
import ci_ohos_diagnostics as ohos_diagnostics
import ci_ohos_sdk_identity as ohos_sdk_identity
import ci_ohos_receiver as ohos_receiver

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = installers.PRODUCT
PACKAGE = installers.PACKAGE
BINARY = installers.BINARY
CORE_REPOSITORY = 'azurekiln2333/qflistudio-core'
CORE_COMMIT = '8e031313ffc8d531c5a6b4d131f721f35da04c86'
CORE_ACCEPTANCE = 'authorized_final_core_ref_wave_2_20261128'
FLUTTER_REPOSITORY = 'https://gitcode.com/openharmony-tpc/flutter_flutter.git'
FLUTTER_TAG = '3.41.10-ohos-1.0.1'
FLUTTER_COMMIT = 'adaf911c35c9136a7d18fc424d714c9ec7724e60'
TOOLING_REPOSITORY = 'https://gitcode.com/openharmony-sig/fluttertpc_dart_native'
TOOLING_COMMIT = '9d2eaf45940e5042637b3387b18292ed39223a4a'
ENGINE_COMMIT = '42d3d75a56efe1a2e9902f52dc8006099c45d937'
OHOS_ENGINE_COMMIT = '3fb08d34b6f96a15fbb219b903c9d0ab37b6c2e0'
DART_VERSION = '3.11.5'
APP_DEPENDENCY_PATHS = {
    'qfli_studio_core': '../qflistudio-core',
    're_editor': '../qflistudio-core/vendor/re_editor',
    'xterm': '../qflistudio-core/vendor/xterm',
}
OHOS_SDK_RELEASE = '26.0.0.821'
OHOS_SDK_BASE = 'https://github.com/ErBWs/ohos-sdk/releases/download/' + OHOS_SDK_RELEASE
OHOS_SDK_SHA256 = '0cbdf7ac5c1be1e42694d448ffaee0c0be0ba9a948197e2bc5b61ca5bdc481f2'
OHOS_SDK_PARTS = {
    'aa': '4321eb328558169e9531594139910a42b1c88057fb09f852be85ff2487e6adbc',
    'ab': '26e9ae251e761fbc9ec4e7ad780b5b291130e7824af2324167530941e11ad592',
}
OHOS_API = '26'
OHOS_BUNDLE_NAME = 'com.azurekiln.qfli.java'
OHOS_APP_OUTPUT = Path('ohos/build/outputs/default/ohos-default-unsigned.app')

ANDROID_ABIS = ('arm64-v8a', 'x86_64')
ANDROID_FOLLOW_UP = ('Add a separately reviewed armeabi-v7a native JDK recipe, dependency '
                     'inputs, ELF32 staging/restore, runtime selection and hosted acceptance '
                     'before offering a three-ABI universal APK.')

# One row for each package job. The workflow matrix is generated from this table.
TARGETS = {
    'android': {'platform': 'android', 'arch': 'arm64-v8a-x86_64', 'runner': 'ubuntu-24.04'},
    'ios': {'platform': 'ios', 'arch': 'arm64', 'runner': 'macos-15-intel'},
    'ohos': {'platform': 'ohos', 'arch': 'arm64-v8a', 'runner': 'ubuntu-24.04'},
    'linux': {'platform': 'linux', 'arch': 'x64', 'runner': 'ubuntu-24.04'},
    'windows': {'platform': 'windows', 'arch': 'x64', 'runner': 'windows-2025'},
    'macos': {'platform': 'macos', 'arch': 'universal', 'runner': 'macos-15-intel'},
}
SIGNING = {
    'android': 'debug_key_for_testing_not_store_release',
    'ios': 'unsigned_requires_signing_before_device_installation',
    'ohos': 'unsigned_requires_signing_before_device_installation',
    'macos': 'ad_hoc_not_notarized',
    'linux': 'unsigned_package',
    'windows': 'unsigned_executable_and_installer',
}
# Android and OHOS bundle the JDK. Desktop packages use a JDK of the host.
JAVA_RUNTIME = {
    'android': 'bundled_openjdk_from_native_artifact',
    'ohos': 'bundled_openjdk_from_native_artifact',
    'ios': 'none_ios_cannot_run_java',
    'linux': 'host_jdk_required',
    'windows': 'host_jdk_required',
    'macos': 'host_jdk_required',
}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def redact(text):
    """Remove credentials from a diagnostic before it leaves the job."""
    text = re.sub(r'(?s)-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----',
                  '[private key redacted]', text)
    text = re.sub(
        r'(?im)^.*(?:authorization\s*:|\b(?:[a-z_]*password|[a-z_]*token|'
        r'[a-z_]*secret|keypass|storepass|private[_-]?key)["\']?\s*[:=]).*$',
        '[sensitive diagnostic line redacted]', text)

    def redact_url(match):
        value = re.sub(r'(https?://)[^/@]+@', r'\1[redacted]@', match.group(0), flags=re.IGNORECASE)
        return value.split('?', 1)[0] + ('?[redacted]' if '?' in value else '')

    text = re.sub(r'https?://[^\s<>"\']+', redact_url, text, flags=re.IGNORECASE)
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)


def annotate(level, message):
    """Report through the checks API, which is readable without a job log."""
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        return
    message = redact(message)[-4000:]
    # Escape data, in this order, so that output cannot become a workflow command.
    message = message.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    print(f'::{level}::{message}', flush=True)


def run(command, log, *, cwd=ROOT, env=None, timeout=3600, level='error'):
    """Keep the complete output in a report and propagate a command failure."""
    command = [str(part) for part in command]
    print('+ ' + ' '.join(command), flush=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    try:
        with log.open('w', encoding='utf-8') as stream:
            stream.write('Command: ' + repr(command) + '\n\n')
            stream.flush()
            result = subprocess.run(command, cwd=cwd, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=timeout, check=False)
    finally:
        # Also sanitize retained diagnostics when process startup or timeout raises.
        output = redact(log.read_text(encoding='utf-8', errors='replace')) if log.exists() else ''
        log.write_text(output, encoding='utf-8')
        print(output[-12000:], flush=True)
    body = output.split('\n\n', 1)[1] if '\n\n' in output else ''
    if result.returncode:
        annotate(level, f'Command failed ({result.returncode}); see {log.name}\n{body}')
        raise RuntimeError(f'Command failed ({result.returncode}); see {log.name}')
    return body


def run_retry(command, log, *, attempts=3, pause=5, **options):
    """Repeat a network command. Only the failure of the last attempt is an error."""
    for attempt in range(1, attempts + 1):
        last = attempt == attempts
        try:
            return run(command, log.with_name(f'{log.stem}-{attempt}{log.suffix}'),
                       level='error' if last else 'warning', **options)
        except (RuntimeError, subprocess.TimeoutExpired):
            if last:
                raise
            time.sleep(pause)


# Dependency-mirror throttling is transient and host-side. A rebuild is allowed
# only when the retained log names such a fault and names no task, compile,
# resource or verification failure. The inputs are unchanged in that case.
_TRANSIENT_BUILD_MARKERS = (
    'status code 429', 'status code 502', 'status code 503', 'status code 504',
    'too many requests', 'read timed out', 'connect timed out',
    'connection reset', 'temporary failure in name resolution',
    'could not resolve all artifacts for configuration',
    'could not resolve all files for configuration',
    'could not get resource',
)
_DETERMINISTIC_BUILD_MARKERS = (
    'execution failed for task', 'compilation error', 'cannot find symbol',
    'duplicate class', 'resource linking failed', 'failed to process',
    'verification failed', 'tests failed',
)


def transient_build_failure(log):
    """Report whether a failed build log holds only a delivery fault.

    A build that reached a task, compiler, resource or verification failure is
    never retried, because the same inputs would fail again in the same way.
    """
    if not log.is_file():
        return False
    text = log.read_text(encoding='utf-8', errors='replace').lower()
    if 'build failed' not in text:
        return False
    if any(marker in text for marker in _DETERMINISTIC_BUILD_MARKERS):
        return False
    return any(marker in text for marker in _TRANSIENT_BUILD_MARKERS)


def git_head(directory):
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=directory, text=True).strip()


def flutter(args):
    return args.flutter_root / 'bin' / ('flutter.bat' if os.name == 'nt' else 'flutter')


def environment(platform):
    result = os.environ.copy()
    result.update({
        'FLUTTER_STORAGE_BASE_URL': 'https://storage.googleapis.com',
        'FLUTTER_OHOS_STORAGE_BASE_URL': 'https://flutter-ohos.obs.cn-south-1.myhuaweicloud.com',
        'PUB_HOSTED_URL': 'https://pub.dev',
        'FLUTTER_SUPPRESS_ANALYTICS': 'true',
        'CI': 'true',
    })
    # Gradle and hvigor need Java 17. The hosted Linux image provides it.
    java = result.get('JAVA_HOME_17_X64')
    if platform in ('android', 'ohos') and java:
        result['JAVA_HOME'] = java
        result['PATH'] = str(Path(java) / 'bin') + os.pathsep + result['PATH']
    # The native-input step uses this token. A build command must not receive it.
    result.pop('GH_TOKEN', None)
    return result


def publish_environment(values, paths=()):
    """Export variables and PATH entries to this process and to later steps."""
    for key, value in values.items():
        os.environ[key] = str(value)
    if paths:
        os.environ['PATH'] = os.pathsep.join(map(str, paths)) + os.pathsep + os.environ['PATH']
    if 'GITHUB_ENV' in os.environ:
        with open(os.environ['GITHUB_ENV'], 'a', encoding='utf-8') as stream:
            for key, value in values.items():
                stream.write(f'{key}={value}\n')
    if 'GITHUB_PATH' in os.environ:
        with open(os.environ['GITHUB_PATH'], 'a', encoding='utf-8') as stream:
            for path in paths:
                stream.write(str(path) + '\n')


def select_targets(selection):
    """Return the matrix rows for one target name, or for all targets."""
    if selection in ('', 'all'):
        names = list(TARGETS)
    elif selection in TARGETS:
        names = [selection]
    else:
        raise ValueError(f'Unknown target: {selection}')
    return [{'target': name, **TARGETS[name]} for name in names]


def write_targets(selection):
    matrix = json.dumps({'include': select_targets(selection)})
    print(matrix)
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as stream:
            stream.write('matrix=' + matrix + '\n')
            stream.write('core_ref=' + CORE_COMMIT + '\n')


def initial_manifest(args):
    server = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')
    repository = os.environ.get('GITHUB_REPOSITORY', '')
    run_id = os.environ.get('GITHUB_RUN_ID', '')
    return {
        'schema': 1,
        'product': PRODUCT,
        'target': args.target,
        'platform': args.platform,
        'arch': args.arch,
        'status': 'incomplete',
        'repository': repository,
        'commit': git_head(ROOT),
        'ref': os.environ.get('GITHUB_REF', ''),
        'run': {'id': run_id, 'attempt': os.environ.get('GITHUB_RUN_ATTEMPT', ''),
                'url': f'{server}/{repository}/actions/runs/{run_id}' if run_id else ''},
        'runner': {'os': os.environ.get('RUNNER_OS', ''), 'arch': os.environ.get('RUNNER_ARCH', ''),
                   'image': os.environ.get('ImageOS', ''),
                   'image_version': os.environ.get('ImageVersion', '')},
        'core': {'repository': CORE_REPOSITORY, 'commit': CORE_COMMIT,
                 'acceptance': CORE_ACCEPTANCE,
                 'baseline_check_run': '45689025146'},
        'flutter': {'repository': FLUTTER_REPOSITORY, 'tag': FLUTTER_TAG, 'commit': FLUTTER_COMMIT,
                    'engine': ENGINE_COMMIT, 'ohos_engine': OHOS_ENGINE_COMMIT,
                    'tooling_dependency_override': TOOLING_COMMIT},
        'signing': SIGNING[args.platform],
        'java_runtime': JAVA_RUNTIME[args.platform],
        'device_runtime_verified': False,
        'analysis_and_tests': 'not_run_by_this_workflow',
        'native_inputs': None,
        'packages': [],
        'artifact_retention_days': 14,
        'cloud_validation': 'pending_actual_job_execution',
    }


def preflight(args, manifest):
    if args.platform == 'android':
        # User-approved release scope, 2026-12-02. This is not a three-ABI
        # universal APK and does not establish ARMv7 runtime support.
        manifest['required_abis'] = list(ANDROID_ABIS)
        manifest['architecture_scope'] = 'supported_arm64_v8a_and_x86_64_only'
        manifest['android_abi_follow_up'] = ANDROID_FOLLOW_UP
    pubspec = (ROOT / 'pubspec.yaml').read_text(encoding='utf-8')
    for required in ('path: ../qflistudio-core\n',
                     'path: ../qflistudio-core/vendor/re_editor',
                     'path: ../qflistudio-core/vendor/xterm'):
        if required not in pubspec:
            raise RuntimeError('Portable core, re_editor, and xterm sibling paths are not integrated')
    manifest['preflight'] = 'passed'


def init(args, manifest):
    core = git_head(args.core)
    if core != CORE_COMMIT:
        raise RuntimeError(f'The core checkout is at {core}, not at the pinned commit')
    manifest['core']['checkout_verified'] = True
    if args.core.resolve() != ROOT.parent / 'qflistudio-core':
        raise RuntimeError('Core must be checked out as the qflistudio-core sibling')


def checkout_flutter_release(sdk, reports):
    tag_ref = 'refs/tags/' + FLUTTER_TAG
    # Flutter derives its SDK version from the release tag. A fetch into
    # FETCH_HEAD keeps the commit but loses that version.
    run_retry(['git', 'fetch', '--depth', '1', 'origin', f'{tag_ref}:{tag_ref}'],
              reports / 'sdk-fetch.log', cwd=sdk, timeout=900)
    tagged = run(['git', 'rev-parse', tag_ref + '^{commit}'],
                 reports / 'sdk-tag-commit.log', cwd=sdk).strip()
    if tagged != FLUTTER_COMMIT:
        raise RuntimeError('The Flutter tag no longer matches the pinned commit')
    run(['git', 'checkout', '--detach', tag_ref], reports / 'sdk-checkout.log', cwd=sdk)
    if git_head(sdk) != FLUTTER_COMMIT:
        raise RuntimeError('The Flutter checkout differs from the verified release tag')


def validate_flutter_version(version):
    # The verified Git tag is authoritative; the fork may report the upstream
    # frameworkVersion. Still require the actual immutable framework revision.
    if (version.get('frameworkRevision') != FLUTTER_COMMIT
            or version.get('dartSdkVersion', '').split()[:1] != [DART_VERSION]):
        raise RuntimeError('The Flutter or Dart version differs from the pinned release')


def write_tooling_overrides(path, overrides):
    """Apply the pinned native-tooling override to one SDK package root."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(overrides, encoding='utf-8')


def sdk_lock_sources(sdk):
    """Return SDK locks and identify the lock used by Flutter's bootstrap."""
    return (
        (sdk / 'pubspec.lock', 'flutter-root-pubspec.lock', False),
        (sdk / 'packages/flutter_tools/pubspec.lock', 'flutter-tools-pubspec.lock', True),
    )


def tooling_overrides():
    text = 'dependency_overrides:\n'
    for package in ('code_assets', 'hooks_runner'):
        text += (f'  {package}:\n    git:\n'
                 f'      url: {TOOLING_REPOSITORY}\n'
                 f'      path: pkgs/{package}\n      ref: {TOOLING_COMMIT}\n')
    return text


def lock_package_blocks(lock, package):
    """Read package records from Pub's generated lock format, not arbitrary YAML."""
    return re.findall(r'(?ms)^  ' + re.escape(package) + r':\n(.*?)'
                      r'(?=^[^ \t]|^  [a-zA-Z_][a-zA-Z0-9_]*:|\Z)', lock)


def lock_scalar(block, key, indent):
    values = re.findall(r'(?m)^' + ' ' * indent + re.escape(key) + r': *([^\r\n]+?) *$', block)
    if len(values) != 1:
        return None
    value = values[0]
    if len(value) >= 2 and value[0] in ('"', "'") and value[-1] == value[0]:
        value = value[1:-1]
    return value


def validate_app_lock(lock):
    """Require each effective path dependency in its own resolved package record."""
    for package, path in APP_DEPENDENCY_PATHS.items():
        blocks = lock_package_blocks(lock, package)
        dependency = 'direct main' if package == 'qfli_studio_core' else 'direct overridden'
        fields = ((4, 'source', 'path'), (4, 'dependency', dependency),
                  (6, 'path', path), (6, 'relative', 'true'))
        if len(blocks) != 1 or any(lock_scalar(blocks[0], key, indent) != expected
                                   for indent, key, expected in fields):
            raise RuntimeError('Resolved app lock must use the portable path for ' + package + ': ' + path)


def report_resolved_lock(source, reports, name):
    """Expose the full public lock in job logs without the command runner's tail cap."""
    required_file(source)
    text = source.read_text(encoding='utf-8')
    if redact(text) != text:
        raise RuntimeError('Resolved dependency lock contains sensitive or unsafe text; refusing to log it')
    reports.mkdir(parents=True, exist_ok=True)
    (reports / name).write_text(text, encoding='utf-8', newline='\n')
    checksum = hashlib.sha256(text.encode('utf-8')).hexdigest()
    size = len(text.encode('utf-8'))
    # Stop Actions command parsing while printing complete source text. The
    # random token cannot be supplied by a package record or a dependency URL.
    token = 'qfli-lock-' + secrets.token_hex(16)
    print('::group::Resolved dependency lock: ' + name, flush=True)
    print('::stop-commands::' + token, flush=True)
    try:
        print(f'QFLI_LOCK_BEGIN {name} sha256={checksum} bytes={size}', flush=True)
        print(text, end='' if text.endswith('\n') else '\n', flush=True)
        print('QFLI_LOCK_END ' + name, flush=True)
    finally:
        print(f'::{token}::', flush=True)
        print('::endgroup::', flush=True)
    return text, {'report': 'reports/' + name, 'sha256': checksum, 'bytes': size,
                  'encoding': 'utf-8', 'newlines': 'LF', 'job_log_marker': 'QFLI_LOCK_BEGIN ' + name}


def tooling_resolved(locks):
    """Reject missing, conflicting or partially matching tooling override identities."""
    for package in ('code_assets', 'hooks_runner'):
        blocks = [block for lock in locks for block in lock_package_blocks(lock, package)]
        fields = ((4, 'source', 'git'), (6, 'url', TOOLING_REPOSITORY),
                  (6, 'path', 'pkgs/' + package), (6, 'ref', TOOLING_COMMIT),
                  (6, 'resolved-ref', TOOLING_COMMIT))
        if not blocks or any(lock_scalar(block, key, indent) != expected
                             for block in blocks for indent, key, expected in fields):
            return False
    return True


def setup_flutter(args, manifest):
    sdk = args.flutter_root
    reports = args.output / 'reports'
    sdk.mkdir(parents=True, exist_ok=True)
    if not (sdk / '.git').exists():
        run(['git', 'init', sdk], reports / 'sdk-init.log')
        run(['git', 'remote', 'add', 'origin', FLUTTER_REPOSITORY],
            reports / 'sdk-remote.log', cwd=sdk)
    checkout_flutter_release(sdk, reports)
    for name, expected in (('engine.version', ENGINE_COMMIT),
                           ('engine.ohos.version', OHOS_ENGINE_COMMIT),
                           ('engine.ohos.har.version', OHOS_ENGINE_COMMIT)):
        if (sdk / 'bin/internal' / name).read_text(encoding='utf-8').strip() != expected:
            raise RuntimeError(f'Unexpected Flutter engine identity: {name}')
    overrides = tooling_overrides()
    # Flutter's bin/internal/shared.sh runs pub upgrade in flutter_tools. The
    # root lock is a repository reference lock, not the active tool graph.
    write_tooling_overrides(
        sdk / 'packages/flutter_tools/pubspec_overrides.yaml', overrides)
    (reports / 'flutter-tool-pubspec-overrides.yaml').write_text(overrides, encoding='utf-8')
    env = environment(args.platform)
    publish_environment({'QFLI_FLUTTER_ROOT': sdk}, [sdk / 'bin'])
    # Pub get regenerates every enabled platform. A job for another platform
    # must not need an OHOS SDK only because the application has an ohos directory.
    ohos_flag = '--enable-ohos' if args.platform == 'ohos' else '--no-enable-ohos'
    run([flutter(args), 'config', '--no-analytics', ohos_flag], reports / 'flutter-config.log', env=env)
    version = json.loads(run([flutter(args), '--version', '--machine'],
                             reports / 'flutter-version.log', env=env))
    validate_flutter_version(version)
    manifest['flutter']['version'] = version
    desktop = {'windows': '--enable-windows-desktop', 'linux': '--enable-linux-desktop',
               'macos': '--enable-macos-desktop'}.get(args.platform)
    if desktop:
        run([flutter(args), 'config', desktop], reports / 'flutter-platform-config.log', env=env)
    run([flutter(args), 'config', '--list'], reports / 'flutter-effective-config.log', env=env)
    run([flutter(args), 'precache', '--' + args.platform], reports / 'flutter-precache.log', env=env)
    locks = []
    active_locks = []
    manifest['flutter']['resolved_locks'] = []
    manifest['flutter']['lock_authority'] = 'packages/flutter_tools/pubspec.lock'
    for source, name, active in sdk_lock_sources(sdk):
        if source.exists():
            text, evidence = report_resolved_lock(source, reports, name)
            locks.append(text)
            if active:
                active_locks.append(text)
            manifest['flutter']['resolved_locks'].append(evidence)
    if len(locks) != 2 or len(active_locks) != 1:
        raise RuntimeError('The Flutter SDK bootstrap must expose root and flutter_tools locks')
    # Flutter's bin/internal/shared.sh runs pub upgrade in flutter_tools. The
    # root lock is a repository reference lock and is not the active tool
    # package graph. Validate its evidence, but do not require its unrelated
    # development graph to match the active tooling override.
    if not tooling_resolved(active_locks):
        raise RuntimeError('The active Flutter tooling lock did not resolve the pinned override')
    manifest['flutter']['tooling_overrides_verified_in_lock'] = True
    # Every Java target uses the pinned OHOS SDK, including desktop jobs.
    run([sys.executable, '-B', args.core / 'tool/ci/prepare_flutter_core.py',
         '--flavor', 'ohos', '--sdk-root', sdk, '--sdk-revision', FLUTTER_COMMIT],
        reports / 'core-flutter-preparation.log', env=env)


def validate_ohos_sdk_metadata(metadata):
    data = metadata.get('data', {}) if isinstance(metadata, dict) else {}
    if not isinstance(data, dict) or str(data.get('apiVersion')) != OHOS_API:
        raise RuntimeError('The OHOS SDK does not contain the expected API release')


def setup_ohos(args, manifest):
    if args.platform != 'ohos':
        raise ValueError('The OHOS setup is valid only for the OHOS job')
    reports = args.output / 'reports'
    sdk_dir = Path(os.environ['RUNNER_TEMP']) / 'qfli-harmonyos-sdk'
    sdk_dir.mkdir(parents=True, exist_ok=True)
    archive = sdk_dir / 'ohos-sdk-linux-amd64.tar.gz'
    with archive.open('wb') as combined:
        for part, expected in OHOS_SDK_PARTS.items():
            target = archive.with_name(archive.name + '.' + part)
            run(['curl', '--fail', '--location', '--retry', '3', '--max-time', '1800',
                 OHOS_SDK_BASE + '/' + target.name, '-o', target],
                reports / f'ohos-download-{part}.log')
            if digest(target) != expected:
                raise RuntimeError(f'OHOS SDK checksum mismatch: part {part}')
            with target.open('rb') as stream:
                shutil.copyfileobj(stream, combined, 1024 * 1024)
            target.unlink()
    if digest(archive) != OHOS_SDK_SHA256:
        raise RuntimeError('Combined OHOS SDK checksum mismatch')
    with tarfile.open(archive, 'r:gz') as package:
        package.extractall(sdk_dir, filter='data')
    archive.unlink()
    tools = sdk_dir / 'command-line-tools'
    metadata = json.loads((tools / 'sdk/default/sdk-pkg.json').read_text(encoding='utf-8'))
    validate_ohos_sdk_metadata(metadata)
    write_json(reports / 'ohos-sdk-pkg.json', metadata)
    ohos_sdk_identity.collect_sdk_identity(
        sdk_home=tools / 'sdk',
        report_path=reports / 'ohos-sdk-identity-api.json',
        sdk_release=OHOS_SDK_RELEASE,
        archive_sha256=OHOS_SDK_SHA256,
        expected_api=int(OHOS_API),
    )
    publish_environment({'HOS_SDK_HOME': tools / 'sdk', 'DEVECO_SDK_HOME': tools / 'sdk',
                         'DEVECO_NODE_HOME': tools / 'tool/node'},
                        [tools / 'bin', tools / 'tool/node/bin'])
    run([tools / 'bin/ohpm', '--version'], reports / 'ohpm-version.log')
    run([tools / 'bin/hvigorw', '--version'], reports / 'hvigor-version.log')
    manifest['ohos_sdk'] = {'release': OHOS_SDK_RELEASE, 'source': OHOS_SDK_BASE,
                            'provenance': 'third_party_repackaged_mirror',
                            'sha256': OHOS_SDK_SHA256, 'api': OHOS_API}


OHOS_TARGET_SDK = '6.1.1(24)'
OHOS_COMPATIBLE_SDK = '5.1.0(18)'
ANDROID_PLATFORM = {'arm64-v8a': 'android-arm64', 'x86_64': 'android-x64'}
XCODE_ARCH = {'arm64': 'arm64', 'x64': 'x86_64', 'universal': 'arm64 x86_64'}
PACK_ASSETS = ('assets/javaee8', 'assets/spring_boot/3.5.16')
# platform: library directory and JDK data directory in the package, then the
# staged library directory and the staged JDK data directory in the checkout.
MOBILE_LAYOUT = {
    'android': ('lib', 'assets', 'native/build/android/jniLibs', 'native/build/android/assets'),
    'ohos': ('libs', 'resources/rawfile', 'ohos/entry/libs',
             'ohos/entry/src/main/resources/rawfile'),
}
MOBILE_MARKER = {'android': 'AndroidManifest.xml', 'ohos': 'module.json'}
OHOS_CAPABILITIES_NAME = 'qfli-toolchain-capabilities.json'
BUNDLES = {
    'windows': 'build/windows/x64/runner/Release',
    'linux': 'build/linux/x64/release/bundle',
    'macos': f'build/macos/Build/Products/Release/{PRODUCT}.app',
    'ios': 'build/ios/iphoneos/Runner.app',
}
BUNDLE_FILES = {
    'windows': (BINARY + '.exe', 'flutter_windows.dll', 'data/app.so', 'data/icudtl.dat'),
    'linux': (BINARY, 'lib/libflutter_linux_gtk.so', 'lib/libapp.so', 'data/icudtl.dat'),
    'macos': ('Contents/MacOS/' + PRODUCT, 'Contents/Info.plist',
              'Contents/Frameworks/FlutterMacOS.framework/FlutterMacOS',
              'Contents/Frameworks/App.framework/App'),
    'ios': ('Runner', 'Info.plist', 'Frameworks/Flutter.framework/Flutter',
            'Frameworks/App.framework/App'),
}


def strip_signing(profile):
    """Remove every signing reference from an OHOS project profile."""
    app = profile['app']
    app['signingConfigs'] = []
    for product in app['products']:
        product.pop('signingConfig', None)
        if (product.get('targetSdkVersion') != OHOS_TARGET_SDK
                or product.get('compatibleSdkVersion') != OHOS_COMPATIBLE_SDK):
            raise RuntimeError('Unexpected OHOS SDK targets. Review them before a build.')
        # Hvigor selects the API of the verified command-line tools. An explicit
        # numeric API conflicts with its version check.
        product.pop('compileSdkVersion', None)
    return profile


def unsigned_ohos_profile():
    """Change only a clean, disposable Actions checkout. Never change a developer profile."""
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('The unsigned OHOS profile requires a GitHub Actions checkout')
    name = 'ohos/build-profile.json5'
    status = subprocess.check_output(['git', 'status', '--porcelain', '--', name],
                                     cwd=ROOT, text=True)
    if status.strip():
        raise RuntimeError('Refusing to overwrite a modified OHOS build profile')
    path = ROOT / name
    profile = strip_signing(json.loads(path.read_text(encoding='utf-8')))
    path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')


def prepare_packs(reports, env):
    """Create the ignored Java EE packs that pubspec.yaml declares as assets."""
    report = reports / 'javaee-packs.json'
    run_retry([sys.executable, ROOT / 'tools/prepare_javaee_packs.py', '--packs', 'all',
               '--budget', '900', '--report', report],
              reports / 'javaee-packs.log', pause=10, env=env, timeout=1200)
    packs = json.loads(report.read_text(encoding='utf-8'))['packs']
    return {name: pack['manifestEntries'] for name, pack in packs.items()}


def build_command(platform, arch):
    common = ['--release', '--target', 'lib/main.dart', '--no-pub']
    if platform == 'android':
        return ['apk', *common, '--target-platform',
                ','.join(ANDROID_PLATFORM[abi] for abi in ANDROID_ABIS)]
    if platform == 'ios':
        return ['ios', *common, '--no-codesign']
    if platform == 'ohos':
        return ['hap', *common, '--no-codesign', '--target-platform', 'ohos-arm64']
    return [platform, *common]


def ohos_app_command():
    """Assemble the unsigned app container with the pinned Hvigor wrapper."""
    return ['hvigorw', 'assembleApp', '-p', 'product=default', '-p', 'buildMode=release',
            '--no-daemon', '-p', 'FLUTTER_TARGET=lib/main.dart',
            '-p', 'TARGET_PLATFORM=ohos-arm64', '-p', 'DART_OBFUSCATION=false',
            '-p', 'TRACK_WIDGET_CREATION=false', '-p', 'TREE_SHAKE_ICONS=true',
            '-p', 'PACKAGE_CONFIG=.dart_tool/package_config.json']


def required_file(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f'Missing or empty file: {path}')


def pack_assets(names):
    """Count the Java EE pack files among the Flutter assets of a package."""
    counts = {}
    for pack in PACK_ASSETS:
        marker = f'flutter_assets/{pack}/'
        counts[pack] = sum(1 for name in names if marker in name and not name.endswith('/'))
        if not counts[pack]:
            raise RuntimeError(f'The package holds no file from {pack}')
    return counts


def member_digest(archive, name):
    hasher = hashlib.sha256()
    with archive.open(name) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def mobile_native_hashes(records, platform, abi):
    """Bind packaged JDK files to the verified restore, before Flutter writes libs."""
    error = f'Invalid native-input provenance for {platform}/{abi}'
    if not isinstance(records, list):
        raise RuntimeError(f'{error}: missing restore records')
    matches = [item for item in records if isinstance(item, dict)
               and item.get('platform') == platform and item.get('abi') == abi]
    if len(matches) != 1:
        raise RuntimeError(f'{error}: expected exactly one restore record')
    files = matches[0].get('files')
    if not isinstance(files, dict) or not files:
        raise RuntimeError(f'{error}: missing pre-build file hashes')
    prefixes, data_files = native_inputs.allowed_members(platform, abi)
    libraries = {name[len(prefixes[0]):]: value for name, value in files.items()
                 if isinstance(name, str) and name.startswith(prefixes[0])}
    if not {'libqfli_java.so', 'libqfli_javac.so', 'libjvm.so'} <= libraries.keys():
        raise RuntimeError(f'{error}: incomplete JDK library inventory')
    if any(not re.fullmatch(r'[^/\\:]+\.so', name) for name in libraries):
        raise RuntimeError(f'{error}: invalid JDK library path')
    if {'libapp.so', 'libflutter.so'} & libraries.keys():
        raise RuntimeError(f'{error}: Flutter libraries are not native JDK inputs')
    canonical = {prefixes[0] + name: value for name, value in libraries.items()}
    canonical.update({name: files.get(name) for name in data_files[:2]})
    expected_files = dict(canonical)
    if platform == 'ohos':
        expected_files.update({prefixes[1] + name: value for name, value in libraries.items()})
        expected_files.update({mirror: canonical[source]
                               for source, mirror in zip(data_files[:2], data_files[2:])})
    if set(files) != set(expected_files):
        raise RuntimeError(f'{error}: incomplete or unexpected restored paths')
    if any(not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{64}', value)
           or files[name] != value for name, value in expected_files.items()):
        raise RuntimeError(f'{error}: invalid hashes or unequal OHOS mirrors')
    library_dir, data_dir = MOBILE_LAYOUT[platform][:2]
    packaged = {f'{library_dir}/{abi}/{name}': value for name, value in libraries.items()}
    packaged.update({f'{data_dir}/jdk-{abi}.{kind}': canonical[source]
                     for kind, source in zip(('zip', 'json'), data_files[:2])})
    return libraries, packaged


def inspect_mobile(package, platform, abi, native_records):
    """Inspect packaged ELF files separately from the pre-build JDK inventory."""
    library_dir, data_dir = MOBILE_LAYOUT[platform][:2]
    native_libraries, expected_hashes = mobile_native_hashes(native_records, platform, abi)
    staged = sorted(native_libraries)
    required_file(package)
    with zipfile.ZipFile(package) as archive:
        if platform == 'ohos':
            assert_unsigned_ohos_archive(package, archive)
        damaged = archive.testzip()
        if damaged:
            raise RuntimeError(f'Damaged package entry: {damaged}')
        names = set(archive.namelist())
        if len(names) != len(archive.namelist()):
            raise RuntimeError('Duplicate mobile package members')
        libraries = {}
        for name in names:
            parts = name.split('/')
            if len(parts) == 3 and parts[0] == library_dir and parts[2].endswith('.so'):
                libraries.setdefault(parts[1], set()).add(parts[2])
        expected_abis = set(ANDROID_ABIS) if platform == 'android' else {abi}
        if set(libraries) != expected_abis:
            raise RuntimeError(f'The package holds ABIs {sorted(libraries)}, expected {sorted(expected_abis)}')
        present = libraries[abi]
        missing = sorted({'libflutter.so', 'libapp.so', *staged} - present)
        if missing:
            raise RuntimeError(f'The package lacks the libraries {missing}')
        if not any(name.startswith('libqfli_') for name in present):
            raise RuntimeError('The package holds no libqfli_* library')
        archive_name = f'{data_dir}/jdk-{abi}.zip'
        for name in (archive_name, f'{data_dir}/jdk-{abi}.json', MOBILE_MARKER[platform]):
            if name not in names:
                raise RuntimeError(f'The package lacks {name}')
        if platform == 'ohos':
            try:
                module = json.loads(archive.read(MOBILE_MARKER[platform]))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise RuntimeError('OHOS module metadata is invalid JSON') from error
            if module.get('app', {}).get('bundleName') != OHOS_BUNDLE_NAME:
                raise RuntimeError('The HAP bundleName differs from the approved application')
            if any(is_ohos_signature_metadata(name) for name in names):
                raise RuntimeError('Unsigned HAP unexpectedly contains signature metadata')
        packaged_elf = {}
        for name in sorted(present):
            member = f'{library_dir}/{abi}/{name}'
            with archive.open(member) as stream:
                header = stream.read(64)
            if (len(header) < 64 or header[:6] != b'\x7fELF\x02\x01'
                    or struct.unpack_from('<H', header, 18)[0] != native_inputs.MACHINE[abi]):
                raise RuntimeError(f'The packaged ELF is not {abi}: {member}')
            packaged_elf[name] = {
                'member': member, 'elf_class': 64, 'byte_order': 'little',
                'machine': struct.unpack_from('<H', header, 18)[0],
                'bytes': archive.getinfo(member).file_size, 'sha256': member_digest(archive, member),
            }
        for name in staged:
            if packaged_elf[name]['sha256'] != native_libraries[name]:
                raise RuntimeError(f'The packaged native library differs: {name}')
        manifest_name = f'{data_dir}/jdk-{abi}.json'
        if member_digest(archive, manifest_name) != expected_hashes[manifest_name]:
            raise RuntimeError('The packaged JDK manifest differs from verified native input')
        packaged = member_digest(archive, archive_name)
        if packaged != expected_hashes[archive_name]:
            raise RuntimeError('The packaged JDK archive differs from verified native input')
    return {'package': package.name, 'format': {'android': 'apk', 'ohos': 'hap'}[platform],
            'abi': abi, 'libraries': sorted(present),
            'staged_jdk_libraries': staged, 'jdk_archive_sha256': packaged,
            'native_comparison': 'verified_prebuild_native_inputs_files_sha256',
            'native_files_sha256': expected_hashes, 'packaged_elf': packaged_elf,
            'javaee_pack_files': pack_assets(names), 'entries': len(names)}


OHOS_SIGNATURE_METADATA_SUFFIXES = ('.RSA', '.DSA', '.EC', '.SF', '.P7B', '.SIG')
OHOS_SIGNATURE_METADATA_NAMES = frozenset({
    'certificate', 'signature', 'app-certificate', 'app-signature',
})


def is_ohos_signature_metadata(name):
    """Match signer files in the conventional archive-root META-INF directory."""
    parts = name.replace('\\', '/').split('/')
    if len(parts) != 2 or parts[0].casefold() != 'meta-inf':
        return False
    basename = parts[1]
    return (basename.casefold() in OHOS_SIGNATURE_METADATA_NAMES
            or basename.upper().endswith(OHOS_SIGNATURE_METADATA_SUFFIXES))


def archive_payload_hashes(archive):
    """Validate ZIP member names and return exact hashes for regular files."""
    if archive.testzip():
        raise RuntimeError('Damaged OHOS package entry')
    infos = archive.infolist()
    names = [info.filename for info in infos]
    if len(names) != len(set(names)):
        raise RuntimeError('Duplicate OHOS package members')
    files = {}
    for info in infos:
        name = info.filename
        relative = name[:-1] if info.is_dir() and name.endswith('/') else name
        try:
            if native_inputs.safe_name(relative) != relative:
                raise ValueError('Non-canonical member')
        except ValueError as error:
            raise RuntimeError(f'Unsafe OHOS package member: {name!r}') from error
        if info.is_dir():
            continue
        if is_ohos_signature_metadata(name):
            raise RuntimeError(f'Unsigned OHOS package contains signature metadata: {name}')
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise RuntimeError(f'OHOS package contains a symbolic link: {name}')
        files[name] = member_digest(archive, name)
    return files


def assert_unsigned_ohos_archive(path, archive):
    """Reject signature entries and unexplained bytes before the ZIP directory."""
    for info in archive.infolist():
        if is_ohos_signature_metadata(info.filename):
            raise RuntimeError('Unsigned OHOS package contains signature metadata')
    ranges = []
    with Path(path).open('rb') as stream:
        for info in archive.infolist():
            stream.seek(info.header_offset)
            header = stream.read(30)
            if len(header) != 30 or header[:4] != b'PK\x03\x04':
                raise RuntimeError('Invalid local ZIP header in OHOS package')
            flags = int.from_bytes(header[6:8], 'little')
            name_size = int.from_bytes(header[26:28], 'little')
            extra_size = int.from_bytes(header[28:30], 'little')
            end = info.header_offset + 30 + name_size + extra_size + info.compress_size
            if flags & 0x08:
                stream.seek(end)
                descriptor = stream.read(4)
                if descriptor == b'PK\x07\x08':
                    end += 4
                end += 20 if info.file_size > 0xFFFFFFFF or info.compress_size > 0xFFFFFFFF else 12
            ranges.append((info.header_offset, end))
    ranges.sort()
    cursor = 0
    for start, end in ranges:
        if start != cursor or end < start:
            raise RuntimeError('Unsigned OHOS package contains gaps or overlapping ZIP members')
        cursor = end
    if cursor != archive.start_dir:
        raise RuntimeError('Unsigned OHOS package contains a signing block or trailing ZIP data')


def bundle_names(value):
    """Read the application identity from the pack.info summary."""
    if not isinstance(value, dict):
        return None
    summary = value.get('summary')
    if not isinstance(summary, dict):
        return None
    application = summary.get('app')
    if not isinstance(application, dict):
        return None
    return application.get('bundleName')


def inspect_ohos_capabilities(hap, reports):
    resource = ROOT / MOBILE_LAYOUT['ohos'][3] / OHOS_CAPABILITIES_NAME
    expected, sha256, _ = load_capability_outputs(
        resource, reports / 'capabilities' / 'capabilities.sha256')
    member = f'resources/rawfile/{OHOS_CAPABILITIES_NAME}'
    with zipfile.ZipFile(hap) as package:
        matches = [item for item in package.infolist() if item.filename == member]
        if len(matches) != 1 or matches[0].file_size != len(expected):
            raise RuntimeError('OHOS HAP must contain one complete Core capability resource')
        if package.read(matches[0]) != expected:
            raise RuntimeError('OHOS HAP capability bytes differ from the Core output')
    return {'member': member, 'bytes': len(expected), 'sha256': sha256}


def inspect_ohos_app(package, hap, abi, native_records, scratch):
    """Verify an unsigned APP embeds the inspected standalone HAP payload."""
    required_file(package)
    required_file(hap)
    with zipfile.ZipFile(package) as app_archive:
        assert_unsigned_ohos_archive(package, app_archive)
        app_hashes = archive_payload_hashes(app_archive)
        app_pack_info = app_hashes.get('pack.info')
        if app_pack_info is None:
            raise RuntimeError('OHOS APP lacks pack.info')
        try:
            app_info = json.loads(app_archive.read('pack.info'))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RuntimeError('OHOS APP pack.info is invalid JSON') from error
        if bundle_names(app_info) != OHOS_BUNDLE_NAME:
            raise RuntimeError('The APP bundleName differs from the approved application')
        hap_infos = [info for info in app_archive.infolist()
                     if not info.is_dir() and info.filename.lower().endswith('.hap')]
        if len(hap_infos) != 1:
            raise RuntimeError(f'OHOS APP must contain exactly one HAP, found {len(hap_infos)}')
        inner = scratch / 'app-entry.hap'
        with app_archive.open(hap_infos[0]) as source, inner.open('wb') as destination:
            shutil.copyfileobj(source, destination, 1024 * 1024)
    inner_inspection = inspect_mobile(inner, 'ohos', abi, native_records)
    with zipfile.ZipFile(hap) as standalone, zipfile.ZipFile(inner) as embedded:
        standalone_hashes = archive_payload_hashes(standalone)
        embedded_hashes = archive_payload_hashes(embedded)
    if 'pack.info' not in embedded_hashes:
        raise RuntimeError('APP HAP lacks pack.info')
    standalone_payload = {name: value for name, value in standalone_hashes.items()
                          if name != 'pack.info'}
    embedded_payload = {name: value for name, value in embedded_hashes.items()
                        if name != 'pack.info'}
    if standalone_payload != embedded_payload:
        raise RuntimeError('APP HAP payload differs from the standalone HAP outside pack.info')
    return {'package': package.name, 'format': 'app', 'bundle_name': OHOS_BUNDLE_NAME,
            'inner_hap': hap_infos[0].filename, 'inner_hap_inspection': inner_inspection,
            'pack_info_sha256': app_pack_info,
            'payload_comparison': 'all_inner_hap_members_sha256_except_pack.info',
            'payload_members': len(standalone_payload), 'unsigned': True}


def inspect_bundle(bundle, args, reports):
    """Check the engine, the application code and the assets of a built bundle."""
    if not bundle.is_dir():
        raise RuntimeError(f'Flutter did not produce {bundle.name}')
    for name in BUNDLE_FILES[args.platform]:
        required_file(bundle / name)
    names = [path.relative_to(bundle).as_posix() for path in bundle.rglob('*') if path.is_file()]
    result = {'bundle': bundle.name, 'files': len(names), 'javaee_pack_files': pack_assets(names)}
    if args.platform == 'linux':
        for path in sorted(bundle.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            with path.open('rb') as stream:
                header = stream.read(64)
            if header.startswith(b'\x7fELF') and (
                    len(header) < 64 or header[:6] != b'\x7fELF\x02\x01'
                    or struct.unpack_from('<H', header, 18)[0] != 62):
                raise RuntimeError(f'Linux bundle has a non-x86_64 ELF: {path.name}')
        result['architectures'] = ['x86_64']
    if args.platform == 'windows':
        for path in sorted(bundle.rglob('*')):
            if not path.is_file() or path.suffix.lower() not in ('.exe', '.dll'):
                continue
            with path.open('rb') as stream:
                dos = stream.read(64)
                if len(dos) < 64 or dos[:2] != b'MZ':
                    raise RuntimeError(f'Invalid Windows executable: {path.name}')
                stream.seek(struct.unpack_from('<I', dos, 60)[0])
                pe = stream.read(6)
            if len(pe) != 6 or pe[:4] != b'PE\0\0' or struct.unpack_from('<H', pe, 4)[0] != 0x8664:
                raise RuntimeError(f'Windows bundle has a non-x86_64 PE: {path.name}')
        result['architectures'] = ['x86_64']
    if args.platform in ('macos', 'ios'):
        expected = set(XCODE_ARCH[args.arch].split())
        binaries = []
        # Every shipped Mach-O (including plugins and framework executables)
        # must contain both slices in the universal macOS distribution.
        magic = {b'\xcf\xfa\xed\xfe', b'\xfe\xed\xfa\xcf',
                 b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca',
                 b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca'}
        for path in sorted(bundle.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            with path.open('rb') as stream:
                if stream.read(4) not in magic:
                    continue
            archs = run(['lipo', '-archs', path],
                        reports / f'binary-archs-{len(binaries)}.log').split()
            if set(archs) != expected:
                raise RuntimeError(f'{path.relative_to(bundle)} has {archs}, expected {sorted(expected)}')
            binaries.append(path.relative_to(bundle).as_posix())
        if not binaries:
            raise RuntimeError('No Mach-O executable found in application bundle')
        result['architectures'] = sorted(expected)
        result['inspected_macho'] = binaries
    if args.platform == 'macos':
        run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', bundle],
            reports / 'codesign-verify.log')
        run(['codesign', '--display', '--verbose=4', bundle], reports / 'codesign-identity.log')
        result['signature'] = 'ad_hoc_deep_strict_verification_passed'
    return result


def archive_directory(directory, destination, top):
    # Tar keeps the executable modes of the Linux bundle through the artifact upload.
    with tarfile.open(destination, 'w:gz', dereference=False) as archive:
        archive.add(directory, arcname=top)
    actual = {}
    with tarfile.open(destination, 'r:gz') as archive:
        for member in archive:
            if member.isdir():
                continue
            if not member.name.startswith(top + '/'):
                raise RuntimeError('Unexpected tar payload path')
            name = member.name[len(top) + 1:]
            if name in actual:
                raise RuntimeError('Duplicate tar payload path')
            if member.issym():
                actual[name] = ('link', member.linkname)
            elif member.islnk():
                target = member.linkname.removeprefix(top + '/')
                if not member.linkname.startswith(top + '/') or target not in actual:
                    raise RuntimeError('Invalid tar hardlink target')
                actual[name] = actual[target]
            elif member.isfile():
                with archive.extractfile(member) as stream:
                    actual[name] = ('file', hashlib.file_digest(stream, 'sha256').hexdigest(),
                                    bool(member.mode & 0o111))
            else:
                raise RuntimeError('Unsupported tar payload entry')
    installers.same_tree(installers.inventory(directory), actual)


def zip_directory(directory, destination, top):
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(directory.rglob('*')):
            if path.is_symlink():
                raise RuntimeError('Portable Windows ZIP cannot dereference a bundle link')
            if path.is_file():
                archive.write(path, f'{top}/{path.relative_to(directory).as_posix()}')
    actual = {}
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip():
            raise RuntimeError('Portable ZIP integrity check failed')
        for info in archive.infolist():
            name = info.filename.removeprefix(top + '/')
            if name in actual or not info.filename.startswith(top + '/'):
                raise RuntimeError('Unexpected or duplicate portable ZIP member')
            with archive.open(info) as stream:
                actual[name] = ('file', hashlib.file_digest(stream, 'sha256').hexdigest(), False)
    installers.same_tree(installers.inventory(directory), actual, modes=False)


def receipt(path, kind, verification):
    return {'path': 'packages/' + path.name, 'format': kind, 'bytes': path.stat().st_size,
            'sha256': digest(path), 'verification': verification}


def mobile_package(args, stem):
    if args.platform == 'android':
        return [ROOT / 'build/app/outputs/flutter-apk/app-release.apk'], stem + '.apk'
    return [ROOT / 'build/ohos/hap/entry-default-unsigned.hap',
            ROOT / 'ohos/entry/build/default/outputs/default/entry-default-unsigned.hap'
            ], stem + '-unsigned.hap'


def collect(args, manifest):
    reports = args.output / 'reports'
    packages = args.output / 'packages'
    if packages.exists():
        raise RuntimeError('Refusing to stage into an existing packages directory')
    version = installers.app_version(ROOT / 'pubspec.yaml')
    manifest['application_version'] = f"{version['name']}+{version['build']}"
    stem = f'{PACKAGE}-{args.platform}-{args.arch}'
    # Every output is complete and inspected before its directory becomes uploadable.
    with tempfile.TemporaryDirectory(prefix='app-package-', dir=args.output.parent) as staging:
        staging = Path(staging)
        receipts = []
        if args.platform == 'android':
            choices, name = mobile_package(args, stem)
            source = next((path for path in choices if path.is_file()), None)
            if source is None:
                raise RuntimeError('Flutter did not produce the expected package')
            manifest['android_package_identity'] = android_identity.verify_apk_identity(source)
            inspection = [inspect_mobile(source, args.platform, abi, manifest.get('native_inputs'))
                          for abi in ANDROID_ABIS]
            intermediate = args.output / 'intermediates'
            intermediate.mkdir(exist_ok=True)
            with zipfile.ZipFile(source) as built, zipfile.ZipFile(
                    intermediate / 'flutter-embedded.zip', 'w', zipfile.ZIP_DEFLATED) as saved:
                selected = [item for item in built.infolist() if not item.is_dir() and (
                    'flutter_assets/' in item.filename or item.filename.endswith(
                        ('/libapp.so', '/libflutter.so')))]
                if not selected:
                    raise RuntimeError('Mobile package contains no Flutter intermediate payload')
                for item in selected:
                    native_inputs.safe_name(item.filename)
                    with built.open(item) as src, saved.open(item.filename, 'w') as dst:
                        shutil.copyfileobj(src, dst, 1024 * 1024)
            manifest['flutter_intermediate'] = 'intermediates/flutter-embedded.zip'
            shutil.copy2(source, staging / name)
            receipts.append(receipt(staging / name, name.rsplit('.', 1)[1],
                                    'content_inspected_installation_not_run'))
        elif args.platform == 'ohos':
            choices, hap_name = mobile_package(args, stem)
            hap = next((path for path in choices if path.is_file()), None)
            app_package = ROOT / OHOS_APP_OUTPUT
            if hap is None:
                raise RuntimeError('Flutter did not produce the expected unsigned HAP')
            try:
                hap_inspection = inspect_mobile(hap, 'ohos', args.arch, manifest.get('native_inputs'))
            except Exception:
                try:
                    ohos_diagnostics.capture_failure(
                        package=hap, abi=args.arch, native_records=manifest.get('native_inputs'),
                        root=ROOT, reports=reports, redact=redact,
                        validate_native=mobile_native_hashes)
                except Exception:
                    pass  # Preserve the original HAP inspection error.
                raise
            if not app_package.is_file():
                raise RuntimeError('Hvigor did not produce the expected unsigned APP')
            with tempfile.TemporaryDirectory(prefix='ohos-app-inspection-',
                                             dir=args.output.parent) as inspection_scratch:
                app_inspection = inspect_ohos_app(
                    app_package, hap, args.arch, manifest.get('native_inputs'),
                    Path(inspection_scratch))
            # inspect_ohos_app already compared this member in the embedded HAP.
            capability = inspect_ohos_capabilities(hap, reports)
            hap_inspection['capabilities'] = capability
            app_inspection['inner_hap_inspection']['capabilities'] = capability
            manifest['ohos_capabilities'] = capability
            print(f'OHOS HAP and APP capability resource: {json.dumps(capability, sort_keys=True)}', flush=True)
            inspection = [hap_inspection, app_inspection]
            intermediate = args.output / 'intermediates'
            intermediate.mkdir(exist_ok=True)
            with zipfile.ZipFile(hap) as built, zipfile.ZipFile(
                    intermediate / 'flutter-embedded.zip', 'w', zipfile.ZIP_DEFLATED) as saved:
                selected = [item for item in built.infolist() if not item.is_dir() and (
                    'flutter_assets/' in item.filename or item.filename.endswith(
                        ('/libapp.so', '/libflutter.so')))]
                if not selected:
                    raise RuntimeError('Mobile package contains no Flutter intermediate payload')
                for item in selected:
                    native_inputs.safe_name(item.filename)
                    with built.open(item) as src, saved.open(item.filename, 'w') as dst:
                        shutil.copyfileobj(src, dst, 1024 * 1024)
            manifest['flutter_intermediate'] = 'intermediates/flutter-embedded.zip'
            app_name = stem + '-unsigned.app'
            shutil.copy2(hap, staging / hap_name)
            shutil.copy2(app_package, staging / app_name)
            receipts.append(receipt(staging / hap_name, 'hap',
                                    'unsigned_inner_hap_and_native_payload_inspected'))
            receipts.append(receipt(staging / app_name, 'app',
                                    'unsigned_app_inner_hap_and_payload_inspected'))
        else:
            bundle = ROOT / BUNDLES[args.platform]
            if args.platform == 'windows':
                manifest['windows_vc_runtime'] = installers.prepare_windows_runtime(bundle)
            inspection = inspect_bundle(bundle, args, reports)
            if args.platform == 'linux':
                archive_directory(bundle, staging / (stem + '.tar.gz'), stem)
                receipts.append(receipt(staging / (stem + '.tar.gz'), 'tar.gz',
                                        'archive_read_back_payload_matched'))
            elif args.platform == 'windows':
                zip_directory(bundle, staging / (stem + '.zip'), stem)
                receipts.append(receipt(staging / (stem + '.zip'), 'zip',
                                        'archive_read_back_payload_matched'))
            # Packaging tools work in a scratch directory that is never uploaded.
            # Keep Inno's install-validation destination below a short runner path.
            installer_parent = (Path(os.environ['RUNNER_TEMP']) if args.platform == 'windows'
                                else args.output.parent)
            with tempfile.TemporaryDirectory(prefix='app-installer-', dir=installer_parent,
                                             ignore_cleanup_errors=True) as work:
                created = installers.create(
                    platform=args.platform, arch=args.arch, bundle=bundle, staging=staging,
                    reports=reports, work=Path(work), version=version, run=run, root=ROOT,
                    redact=redact)
            # Capture the finalized payload, including unsigned iOS frameworks,
            # after platform installer preparation has finished.
            intermediate = args.output / 'intermediates'
            intermediate.mkdir(exist_ok=True)
            archive_directory(bundle, intermediate / (stem + '-flutter-bundle.tar.gz'), bundle.name)
            manifest['flutter_intermediate'] = 'intermediates/' + stem + '-flutter-bundle.tar.gz'
            write_json(reports / 'installer-inspection.json', created)
            receipts += [receipt(staging / item['file'], item['format'], item['verification'])
                         for item in created]
        write_json(reports / 'package-inspection.json', inspection)
        shutil.move(str(staging), packages)
    manifest['packages'] = receipts


def prepare(args, manifest):
    reports = args.output / 'reports'
    env = environment(args.platform)
    manifest['javaee_packs'] = prepare_packs(reports, env)
    run([flutter(args), 'pub', 'get'], reports / 'pub-get.log', env=env)
    lock, evidence = report_resolved_lock(ROOT / 'pubspec.lock', reports, 'app-pubspec.lock')
    manifest['resolved_app_lock'] = evidence
    validate_app_lock(lock)
    manifest['core']['resolved_overrides'] = ['re_editor', 'xterm']
    manifest['core']['resolved_dependency_paths'] = dict(APP_DEPENDENCY_PATHS)
    manifest['dependencies_prepared'] = True


def prepare_ohos_receiver(args, manifest):
    if args.platform != 'ohos':
        raise ValueError('Shared receiver preparation is only for OHOS')
    manifest['ohos_receiver'] = ohos_receiver.prepare(
        args.receiver_core, ROOT / 'ohos/entry/src/main/ets', args.output / 'reports')
    manifest['ohos_receiver_checks'] = {}


def check_ohos_receiver(args, manifest, phase):
    prepared = manifest.get('ohos_receiver', {})
    if prepared.get('status') != 'checked' or prepared.get('checkStatus') != 'passed':
        raise RuntimeError('The accepted OHOS receiver preparation did not pass')
    current = ohos_receiver.check(
        args.receiver_core, ROOT / 'ohos/entry/src/main/ets', args.output / 'reports', phase)
    for field in ('sourceRevision', 'sourcePath', 'destination', 'syncToolBlob',
                  'manifestSha256', 'fileCount'):
        if current[field] != prepared.get(field):
            raise RuntimeError(f'The OHOS receiver preparation differs at {field}')
    manifest.setdefault('ohos_receiver_checks', {})[phase] = current


def build(args, manifest):
    if git_head(args.core) != CORE_COMMIT:
        raise RuntimeError('The core checkout differs from the pinned commit')
    if git_head(args.flutter_root) != FLUTTER_COMMIT:
        raise RuntimeError('The Flutter checkout differs from the pinned commit')
    if args.platform in MOBILE_LAYOUT and not manifest.get('native_inputs'):
        raise RuntimeError('The native-inputs step did not restore the bundled JDK')
    reports = args.output / 'reports'
    env = environment(args.platform)
    if args.platform == 'ohos':
        unsigned_ohos_profile()
    if args.platform == 'ios':
        # Do not allow an Xcode project default to introduce a signing identity.
        env.update({'FLUTTER_XCODE_CODE_SIGNING_ALLOWED': 'NO',
                    'FLUTTER_XCODE_CODE_SIGNING_REQUIRED': 'NO'})
    if args.platform == 'macos':
        # Release mode uses a generic macOS destination and both slices.
        env.update({'FLUTTER_XCODE_ARCHS': XCODE_ARCH[args.arch],
                    'FLUTTER_XCODE_ONLY_ACTIVE_ARCH': 'NO',
                    'FLUTTER_XCODE_CODE_SIGN_IDENTITY': '-',
                    'FLUTTER_XCODE_CODE_SIGN_STYLE': 'Manual',
                    'FLUTTER_XCODE_CODE_SIGNING_REQUIRED': 'YES',
                    'FLUTTER_XCODE_MACOSX_DEPLOYMENT_TARGET': '11.0'})
    if not manifest.get('dependencies_prepared'):
        prepare(args, manifest)
    if args.platform == 'ohos':
        check_ohos_receiver(args, manifest, 'before-build')
    command = build_command(args.platform, args.arch)
    build_log = reports / f'build-{command[0]}.log'
    try:
        run([flutter(args), 'build', *command], build_log, env=env, timeout=5400)
    except RuntimeError:
        if not transient_build_failure(build_log):
            raise
        # Keep the fault evidence and retry the identical command once.
        os.replace(build_log, build_log.with_name(build_log.stem + '-transient' + build_log.suffix))
        annotate('warning', 'The package build met a transient dependency delivery fault; '
                            'retrying once with unchanged inputs.')
        run([flutter(args), 'build', *command], build_log, env=env, timeout=5400)
    if args.platform == 'ohos':
        run(ohos_app_command(), reports / 'build-app.log', cwd=ROOT / 'ohos',
            env=env, timeout=5400)
        check_ohos_receiver(args, manifest, 'after-build')
    if args.platform == 'macos':
        run(['codesign', '--force', '--deep', '--preserve-metadata=entitlements,requirements,flags',
             '--sign', '-', ROOT / BUNDLES['macos']],
            reports / 'codesign-ad-hoc.log', env=env)
    collect(args, manifest)
    manifest['status'] = 'passed'
    manifest['cloud_validation'] = 'release_build_and_package_content_inspection_passed'


def invalidate_packages(args, manifest):
    """Withdraw every package of this attempt after any failure."""
    manifest['status'] = 'failed'
    manifest['cloud_validation'] = 'failed_or_incomplete_not_accepted'
    manifest['packages'] = []
    (args.output / 'SHA256SUMS').unlink(missing_ok=True)
    packages = args.output / 'packages'
    if packages.exists():
        # Delete only the directory of this attempt. Refuse a link to another place.
        if packages.is_symlink() or packages.resolve().parent != args.output.resolve():
            raise RuntimeError('Refusing to clean packages outside the output directory')
        shutil.rmtree(packages)


def summary_lines(target, manifest):
    """Describe the result, the signing state and the validation scope of one job."""
    def cell(value):
        return redact(str(value)).replace('|', '\\|').replace('\r', ' ').replace('\n', ' ')

    lines = [f'### {PRODUCT} `{target}`: {manifest["status"]}', '', '| Item | Value |', '|---|---|',
             f'| Commit | `{manifest["commit"]}` |',
             f'| Signing | `{manifest["signing"]}` |',
             f'| Java runtime | `{manifest["java_runtime"]}` |',
             f'| Validation scope | {manifest.get("cloud_validation", "not established")} |',
             '| Device execution | not verified |',
             '| Analysis and tests | not run by this workflow |']
    native = manifest.get('native_inputs')
    if native:
        for item in native:
            lines.append(f'| Native JDK source ({item["abi"]}) | run `{item["run_id"]}`, artifact '
                         f'`{item["artifact"]}`, check `{item["recipe_check"]}` |')
    lines += [
        f'| Core pin | `{CORE_COMMIT}` (authorized second core wave, 2026-11-28) |',
        '| Artifact retention | requested 14 days; expired artifacts require regeneration |',
    ]
    if manifest.get('required_abis'):
        lines.append('| Supported package ABIs | ' + ', '.join(manifest['required_abis']) + ' |')
    receiver = manifest.get('ohos_receiver')
    if receiver:
        lines.append('| Derived OHOS receiver source | `' + cell(receiver['sourceRevision'])
                     + '`; source synchronization only, adapter/runtime acceptance pending |')
    if manifest.get('android_abi_follow_up'):
        lines.append('| ARMv7 follow-up | ' + cell(manifest['android_abi_follow_up']) + ' |')
    if manifest.get('error'):
        lines.append(f'| Failure | {cell(manifest["error"])[-600:]} |')
    if manifest.get('package_artifact_url'):
        lines += ['', '[Download accepted packages](' + manifest['package_artifact_url'] + ')']
    if manifest['packages']:
        lines += ['', '| Package | Format | Bytes | SHA-256 |', '|---|---|---|---|']
        lines += [f'| `{Path(item["path"]).name}` | {item["format"]} | {item["bytes"]} | '
                  f'`{item["sha256"]}` |' for item in manifest['packages']]
    return lines


def finalize(args, manifest):
    if args.job_status != 'success' or manifest.get('status') != 'passed':
        manifest.setdefault('error', 'A step failed before the package was complete. '
                                     'See the annotations and the reports of this job.')
        invalidate_packages(args, manifest)
    licenses = args.output / 'licenses'
    licenses.mkdir(exist_ok=True)
    for source, name in ((ROOT / 'LICENSE', 'GPL-3.0.txt'), (args.core / 'LICENSE', 'Core-LICENSE.txt')):
        if source.is_file():
            shutil.copy2(source, licenses / name)
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
            stream.write('\n'.join(summary_lines(args.target, manifest)) + '\n')


def write_checksums(output):
    # The package artifact must not reference logs/intermediates uploaded elsewhere.
    paths = [output / 'provenance.json']
    paths += [path for directory in ('packages', 'licenses')
              for path in (output / directory).rglob('*') if path.is_file()]
    content = ''.join(f'{digest(path)}  {path.relative_to(output).as_posix()}\n'
                      for path in sorted(paths))
    (output / 'SHA256SUMS').write_text(content, encoding='utf-8', newline='\n')
    intermediate = output / 'intermediates'
    if intermediate.is_dir():
        shutil.copy2(output / 'provenance.json', intermediate / 'provenance.json')
        content = ''.join(f'{digest(path)}  {path.name}\n'
                          for path in sorted(intermediate.iterdir())
                          if path.is_file() and path.name != 'SHA256SUMS')
        (intermediate / 'SHA256SUMS').write_text(content, encoding='utf-8', newline='\n')


def restore_native(args, manifest):
    if args.platform not in MOBILE_LAYOUT:
        raise ValueError('Only Android and OHOS packages bundle the native JDK')
    abis = ANDROID_ABIS if args.platform == 'android' else (args.arch,)
    restored = []
    source_run = args.native_run
    for abi in abis:
        item = native_inputs.restore(
            platform=args.platform, abi=abi, root=ROOT, reports=args.output / 'reports',
            repository=os.environ['GITHUB_REPOSITORY'], token=os.environ.get('GH_TOKEN', ''),
            run_id=source_run, annotate=annotate)
        source_run = str(item['run_id'])
        restored.append(item)
    manifest['native_inputs'] = restored


COMMANDS = {'init': init, 'preflight': preflight, 'setup-flutter': setup_flutter,
            'setup-ohos': setup_ohos, 'prepare': prepare,
            'prepare-ohos-receiver': prepare_ohos_receiver,
            'native-inputs': restore_native, 'build': build, 'finalize': finalize}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('targets', *COMMANDS))
    parser.add_argument('--target', default=os.environ.get('QFLI_TARGET', ''))
    parser.add_argument('--selection', default='all', help='target filter for the matrix')
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--core', type=Path, default=ROOT.parent / 'qflistudio-core')
    parser.add_argument('--receiver-core', type=Path,
                        default=ROOT.parent / 'qfli-toolchain-core')
    parser.add_argument('--flutter-root', type=Path, default=Path(os.environ.get(
        'QFLI_FLUTTER_ROOT',
        str(Path(os.environ.get('RUNNER_TEMP', tempfile.gettempdir())) / 'qfli-flutter-oh'))))
    parser.add_argument('--native-run', default='', help='Native OpenJDK run to take inputs from')
    parser.add_argument('--job-status', default='success',
                        choices=('success', 'failure', 'cancelled'))
    args = parser.parse_args()
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        parser.error('This helper runs only on GitHub Actions; local validation is prohibited')
    if args.command == 'targets':
        try:
            write_targets(args.selection)
        except ValueError as error:
            annotate('error', str(error))
            raise
        return
    if args.target not in TARGETS:
        parser.error('--target (or QFLI_TARGET) must name one of: ' + ', '.join(TARGETS))
    args.platform = TARGETS[args.target]['platform']
    args.arch = TARGETS[args.target]['arch']
    args.output = (args.output_dir or ROOT / 'build/app-package' / args.target).resolve()
    path = args.output / 'provenance.json'
    if args.command == 'init' or not path.exists():
        args.output.mkdir(parents=True, exist_ok=True)
        manifest = initial_manifest(args)
    else:
        manifest = json.loads(path.read_text(encoding='utf-8'))
    try:
        manifest['stage'] = args.command
        if args.command in ('native-inputs', 'setup-ohos', 'setup-flutter', 'prepare',
                            'prepare-ohos-receiver', 'build'):
            preflight(args, manifest)
        COMMANDS[args.command](args, manifest)
        write_json(path, manifest)
        if args.command == 'finalize':
            write_checksums(args.output)
    except Exception as error:
        manifest['error'] = f'{args.command}: {error}'
        failure = traceback.format_exc()
        try:
            invalidate_packages(args, manifest)
        except Exception as cleanup_error:
            manifest['package_cleanup_error'] = str(cleanup_error)
        report = args.output / 'reports' / f'{args.command}-failure.txt'
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(redact(failure), encoding='utf-8')
        write_json(path, manifest)
        annotate('error', f'{args.target}: {args.command} failed: {error}')
        raise


if __name__ == '__main__':
    main()
