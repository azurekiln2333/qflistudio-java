#!/usr/bin/env python3
"""Verify the application ID embedded in a built Android APK on GitHub Actions.

The verifier prefers Android SDK ``apkanalyzer`` for its unambiguous
``manifest application-id`` output. It falls back to ``aapt2 dump packagename``
when the command-line tools package is absent. Both tools come from the SDK
selected by ANDROID_HOME or ANDROID_SDK_ROOT; the verified SDK/tool paths are
included in the result.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

EXPECTED_APPLICATION_ID = 'com.azurekiln.qfli.jvmx'
_APPLICATION_ID = re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+')


class PackageIdentityError(RuntimeError):
    """The Android SDK, APK, or embedded application identity is invalid."""


def _path_from_environment(value, variable):
    try:
        path = Path(value).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise PackageIdentityError(f'{variable} does not identify an existing Android SDK directory') from error
    if not path.is_dir():
        raise PackageIdentityError(f'{variable} does not identify an Android SDK directory')
    return path


def resolve_android_sdk(environ=None):
    """Return the one SDK selected by the hosted runner's Android environment."""
    environ = os.environ if environ is None else environ
    values = [(name, environ.get(name, '').strip())
              for name in ('ANDROID_HOME', 'ANDROID_SDK_ROOT') if environ.get(name, '').strip()]
    if not values:
        raise PackageIdentityError('ANDROID_HOME or ANDROID_SDK_ROOT is required')
    resolved = [(name, _path_from_environment(value, name)) for name, value in values]
    roots = {path for _, path in resolved}
    if len(roots) != 1:
        raise PackageIdentityError('ANDROID_HOME and ANDROID_SDK_ROOT resolve to different SDK directories')
    source = '+'.join(name for name, _ in resolved)
    return resolved[0][1], source


def _numeric_version(name):
    if not re.fullmatch(r'\d+(?:\.\d+)*', name):
        return None
    return tuple(int(part) for part in name.split('.'))


def _executable(path, sdk_root):
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(sdk_root)
    except (OSError, RuntimeError, ValueError):
        return None
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        return None
    return resolved


def _versioned_directories(parent, *, latest_first=False):
    if not parent.is_dir():
        return []
    try:
        entries = [entry for entry in parent.iterdir() if entry.is_dir()]
    except OSError:
        return []
    versions = [(version, entry) for entry in entries
                if (version := _numeric_version(entry.name)) is not None]
    versions.sort(key=lambda item: item[0], reverse=True)
    result = [entry for _, entry in versions]
    latest = parent / 'latest'
    if latest_first and latest.is_dir():
        result.insert(0, latest)
    return result


def resolve_android_tool(sdk_root):
    """Resolve a usable SDK APK identity tool, preferring apkanalyzer."""
    sdk_root = Path(sdk_root).resolve(strict=True)
    if not sdk_root.is_dir():
        raise PackageIdentityError('Resolved Android SDK path is not a directory')

    for tools_version in _versioned_directories(sdk_root / 'cmdline-tools', latest_first=True):
        candidate = _executable(tools_version / 'bin' / 'apkanalyzer', sdk_root)
        if candidate is not None:
            return {'name': 'apkanalyzer', 'path': candidate}

    for build_tools_version in _versioned_directories(sdk_root / 'build-tools'):
        candidate = _executable(build_tools_version / 'aapt2', sdk_root)
        if candidate is not None:
            return {'name': 'aapt2', 'path': candidate}

    raise PackageIdentityError(
        'Android SDK has no executable apkanalyzer or build-tools aapt2 under its SDK root')


def parse_application_id(tool_name, stdout):
    """Extract exactly one syntactically valid application ID from tool output."""
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if tool_name == 'apkanalyzer':
        if len(lines) != 1 or not _APPLICATION_ID.fullmatch(lines[0]):
            raise PackageIdentityError('apkanalyzer returned an empty, malformed, or ambiguous application ID')
        return lines[0]
    if tool_name == 'aapt2':
        if len(lines) != 1 or not _APPLICATION_ID.fullmatch(lines[0]):
            raise PackageIdentityError('aapt2 returned an empty, malformed, or ambiguous application ID')
        return lines[0]
    raise PackageIdentityError(f'Unsupported Android package identity tool: {tool_name}')


def verify_apk_identity(apk, *, environ=None, runner=None):
    """Read and verify the ID embedded in an APK; return auditable source paths."""
    environ = os.environ if environ is None else environ
    runner = subprocess.run if runner is None else runner
    try:
        apk_path = Path(apk).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise PackageIdentityError('Android APK path does not exist') from error
    if apk_path.suffix.lower() != '.apk' or not apk_path.is_file() or apk_path.stat().st_size == 0:
        raise PackageIdentityError('Android APK path must name a nonempty .apk file')

    sdk_root, sdk_source = resolve_android_sdk(environ)
    tool = resolve_android_tool(sdk_root)
    if tool['name'] == 'apkanalyzer':
        command = [str(tool['path']), 'manifest', 'application-id', str(apk_path)]
    else:
        command = [str(tool['path']), 'dump', 'packagename', str(apk_path)]
    try:
        completed = runner(command, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', check=False, timeout=120)
    except subprocess.TimeoutExpired as error:
        raise PackageIdentityError(f'Android SDK tool {tool["name"]} timed out') from error
    except OSError as error:
        raise PackageIdentityError(f'Could not execute Android SDK tool {tool["name"]}') from error
    if completed.returncode != 0:
        raise PackageIdentityError(
            f'Android SDK tool {tool["name"]} failed with exit code {completed.returncode}')
    application_id = parse_application_id(tool['name'], completed.stdout or '')
    if application_id != EXPECTED_APPLICATION_ID:
        raise PackageIdentityError(
            f'APK application ID is {application_id!r}, expected {EXPECTED_APPLICATION_ID!r}')
    return {
        'schema': 1,
        'verification': 'application_id_matches',
        'apk_path': str(apk_path),
        'expected_application_id': EXPECTED_APPLICATION_ID,
        'application_id': application_id,
        'sdk': {'path': str(sdk_root), 'source': sdk_source},
        'tool': {'name': tool['name'], 'path': str(tool['path'])},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path, help='built APK to inspect')
    args = parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        parser.error('APK identity inspection runs on GitHub Actions only')
    try:
        result = verify_apk_identity(args.apk)
    except (OSError, PackageIdentityError) as error:
        print(f'Android package identity check failed: {error}', file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
