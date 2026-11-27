#!/usr/bin/env python3
"""Bounded, non-accepting OHOS failure diagnostics on GitHub Actions only."""

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import zipfile


MAX_LIBRARY_BYTES = 512 * 1024 * 1024
MAX_SOURCE_BYTES = 512 * 1024
SOURCE_TERMS = re.compile(r'nativeLib|debugSymbol|\bstrip\b|\bexclude\b|llvm-strip')
SOURCE_NAMES = ('native-strip', 'native-lib', 'build-profile', 'schema')


def confined_file(path, boundary):
    """Never follow a diagnostic input outside its explicit source boundary."""
    resolved = Path(path).resolve(strict=True)
    if not resolved.is_relative_to(Path(boundary).resolve(strict=True)):
        raise ValueError('resolved path leaves the allowed root')
    if not stat.S_ISREG(resolved.stat().st_mode):
        raise ValueError('input is not a regular file')
    return resolved


def hash_stream(stream, limit):
    hasher, size = hashlib.sha256(), 0
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        size += len(block)
        if size > limit:
            raise ValueError('diagnostic byte limit exceeded')
        hasher.update(block)
    return {'bytes': size, 'sha256': hasher.hexdigest()}


def file_identity(path, root):
    result = {'path': str(path)}
    try:
        source = confined_file(path, root)
        if source.stat().st_size > MAX_LIBRARY_BYTES:
            raise ValueError('diagnostic byte limit exceeded')
        with source.open('rb') as stream:
            result.update(hash_stream(stream, MAX_LIBRARY_BYTES))
    except Exception as error:
        result['unavailable'] = f'{type(error).__name__}: {error}'
    return result


def library_evidence(package, root, abi, libraries):
    """Expected hashes remain the restore receipt, even if both disk copies changed."""
    result = []
    try:
        archive = zipfile.ZipFile(confined_file(package, root))
    except Exception as error:
        archive, archive_error = None, f'{type(error).__name__}: {error}'
    try:
        names = archive.namelist() if archive else []
        for name, expected in sorted(libraries.items()):
            canonical = root / f'native/build/ohos/jniLibs/{abi}/{name}'
            mirror = root / f'ohos/entry/libs/{abi}/{name}'
            member = f'libs/{abi}/{name}'
            packaged = {'member': member}
            try:
                if archive is None:
                    raise ValueError(archive_error)
                if names.count(member) != 1:
                    raise ValueError('expected exactly one HAP member')
                if archive.getinfo(member).file_size > MAX_LIBRARY_BYTES:
                    raise ValueError('diagnostic byte limit exceeded')
                with archive.open(member) as stream:
                    packaged.update(hash_stream(stream, MAX_LIBRARY_BYTES))
            except Exception as error:
                packaged['unavailable'] = f'{type(error).__name__}: {error}'
            row = {'library': name, 'saved_sha256': expected,
                   'canonical': file_identity(canonical, root),
                   'project_mirror': file_identity(mirror, root), 'hap': packaged}
            for location in ('canonical', 'project_mirror', 'hap'):
                observed = row[location]
                observed['matches_saved'] = (observed['sha256'] == expected
                                              if 'sha256' in observed else None)
            result.append(row)
    finally:
        if archive is not None:
            archive.close()
    return result


def source_excerpt(path, boundary, *, complete=False):
    result = {'path': str(path)}
    try:
        source = confined_file(path, boundary)
        with source.open('rb') as stream:
            raw = stream.read(MAX_SOURCE_BYTES + 1)
        if len(raw) > MAX_SOURCE_BYTES:
            raise ValueError('source exceeds 512 KiB diagnostic limit')
        lines = raw.decode('utf-8').splitlines()
        selected = set(range(len(lines))) if complete else {
            index for match, line in enumerate(lines) if SOURCE_TERMS.search(line)
            for index in range(max(0, match - 4), min(len(lines), match + 5))}
        numbered = [f'{index + 1}: {lines[index]}' for index in sorted(selected)]
        result.update({'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                       'matched_lines': len(selected),
                       'excerpt': '\n'.join(numbered[:160])[:20000],
                       'truncated': len(numbered) > 160 or
                                    len('\n'.join(numbered[:160])) > 20000})
        if not selected:
            result['unavailable'] = 'no nativeLib/debugSymbol/strip/exclude source terms found'
    except Exception as error:
        result['unavailable'] = f'{type(error).__name__}: {error}'
    return result


def package_sources(package, boundary):
    """Inspect one named installed package, with finite traversal and output limits."""
    result = {'path': str(package), 'sources': [], 'discovery_limit':
              '1024 directory entries; depth 6; 12 matching sources; no nested dependencies'}
    try:
        resolved = package.resolve(strict=True)
        if not resolved.is_relative_to(boundary.resolve(strict=True)):
            raise ValueError('installed package resolves outside the allowed root')
        identity = confined_file(package / 'package.json', boundary)
        if identity.stat().st_size > MAX_SOURCE_BYTES:
            raise ValueError('package metadata exceeds diagnostic byte limit')
        metadata = json.loads(identity.read_text(encoding='utf-8'))
        result['name'], result['version'] = metadata.get('name'), metadata.get('version')
        pending, visited = [(resolved, 0)], 0
        while pending:
            directory, depth = pending.pop()
            with os.scandir(directory) as entries:
                for entry in entries:
                    visited += 1
                    if visited > 1024 or len(result['sources']) >= 12:
                        result['incomplete'] = 'directory-entry or matching-source limit reached'
                        return result
                    if entry.is_symlink():
                        result['skipped_links'] = result.get('skipped_links', 0) + 1
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in ('node_modules', '.git', '.cache'):
                            continue
                        if depth < 6:
                            pending.append((Path(entry.path), depth + 1))
                        else:
                            result['incomplete'] = 'depth limit reached'
                    elif (entry.is_file(follow_symlinks=False)
                          and entry.name.endswith(('.js', '.json', '.json5', '.d.ts'))
                          and any(part in entry.name.lower() for part in SOURCE_NAMES)):
                        result['sources'].append(source_excerpt(Path(entry.path), resolved))
        if not result['sources']:
            result['unavailable'] = 'no relevant source filenames in bounded package search'
    except Exception as error:
        result['unavailable'] = f'{type(error).__name__}: {error}'
    return result


def toolchain_evidence(root, reports):
    result = {
        'limits': 'Known project/SDK package paths only; no HOME, PATH or global-cache scan. '
                  'Installed source is not proof a task ran or a configuration was effective.',
        'version_log': source_excerpt(reports / 'hvigor-version.log', reports, complete=True),
        'module_profile': source_excerpt(root / 'ohos/entry/build-profile.json5', root),
        'packages': [],
    }
    candidates = [(root / 'ohos/node_modules/@ohos/hvigor-ohos-plugin', root)]
    sdk = os.environ.get('HOS_SDK_HOME')
    runner_temp = os.environ.get('RUNNER_TEMP')
    if not sdk or not runner_temp:
        result['sdk_unavailable'] = 'HOS_SDK_HOME or RUNNER_TEMP absent'
    else:
        try:
            tools = Path(sdk).resolve(strict=True).parent
            allowed = Path(runner_temp).resolve(strict=True) / 'qfli-harmonyos-sdk/command-line-tools'
            if tools != allowed.resolve(strict=True):
                raise ValueError('SDK home does not match the setup_ohos command-line-tools root')
            for relative in ('tool/hvigor/node_modules/@ohos/hvigor-ohos-plugin',
                             'hvigor/node_modules/@ohos/hvigor-ohos-plugin',
                             'tool/hvigor/hvigor-ohos-plugin', 'hvigor/hvigor-ohos-plugin'):
                candidates.append((tools / relative, tools))
        except Exception as error:
            result['sdk_unavailable'] = f'{type(error).__name__}: {error}'
    for package, boundary in candidates:
        result['packages'].append(package_sources(package, boundary))
    return result


def sanitize(value, redact):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [sanitize(item, redact) for item in value]
    if isinstance(value, dict):
        return {redact(str(key)): sanitize(item, redact) for key, item in value.items()}
    return value


def capture_failure(*, package, abi, native_records, root, reports, redact, validate_native):
    """Best effort only: caller must still re-raise its original inspection failure."""
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        return
    result = {'scope': 'OHOS inspection failure diagnostics; not acceptance or strip proof',
              'abi': abi, 'libraries': [], 'limits':
              '128 JDK libraries; 512 MiB per copy/member; no intermediate discovery. '
              'Missing, denied, duplicate, oversized or out-of-root inputs remain unknown.'}
    try:
        root, reports = Path(root), Path(reports)
        try:
            libraries, _ = validate_native(native_records, 'ohos', abi)
            if len(libraries) > 128:
                raise ValueError('JDK library count exceeds diagnostic limit')
            result['libraries'] = library_evidence(Path(package), root, abi, libraries)
        except Exception as error:
            result['native_unavailable'] = f'{type(error).__name__}: {error}'
        result['toolchain'] = toolchain_evidence(root, reports)
        text = json.dumps(sanitize(result, redact), ensure_ascii=False, indent=2) + '\n'
        try:
            reports.mkdir(parents=True, exist_ok=True)
            (reports / 'ohos-native-failure.json').write_text(text, encoding='utf-8')
        except Exception as error:
            result['report_write_unavailable'] = f'{type(error).__name__}: {error}'
            text = json.dumps(sanitize(result, redact), ensure_ascii=False, indent=2) + '\n'
        token = secrets.token_hex(24)
        print(f'::stop-commands::{token}', flush=True)
        try:
            print('QFLI_OHOS_DIAGNOSTICS_BEGIN\n' + text +
                  'QFLI_OHOS_DIAGNOSTICS_END', flush=True)
        finally:
            print(f'::{token}::', flush=True)
    except Exception:
        # Filesystem, redactor and logging failures cannot replace inspection failure.
        return
