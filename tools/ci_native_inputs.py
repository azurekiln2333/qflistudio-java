#!/usr/bin/env python3
"""Restore the bundled JDK of a mobile package from a Native OpenJDK artifact.

The application job does not compile OpenJDK. It takes the staged files from an
artifact of the `Native OpenJDK` workflow. An artifact is accepted only when its
recipe equals the recipe of the packaged commit:

1. `provenance.json` names the SHA-256 of `native/openjdk/<platform>/build.sh`
   and the retained inputs. Both must equal the files of this checkout.
2. The recipe directory and the shared staging files must not differ between
   the artifact commit and this checkout. Documentation files are ignored.

The API token goes to api.github.com only. The storage download receives no
credential.
"""

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

API = 'https://api.github.com'
MACHINE = {'arm64-v8a': 183, 'x86_64': 62}
MAX_PAGES = 5
MAX_ARTIFACT_BYTES = 2 * 1024 ** 3


def sha256_file(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def sha256_stream(stream):
    hasher = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        hasher.update(block)
    return hasher.hexdigest()


def safe_name(name):
    """Return a normalized relative POSIX name, or refuse a name that escapes."""
    path = PurePosixPath(name)
    if (path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name
            or not path.parts):
        raise ValueError(f'Unsafe archive member: {name!r}')
    return path.as_posix()


def recipe_paths(platform):
    """Paths whose content decides the staged files of one platform."""
    return [f'native/openjdk/{platform}', 'native/openjdk/android',
            'native/openjdk/ci', 'native/openjdk/app-layout.patch',
            'native/openjdk/stage.ps1']


def expected_recipe(root, platform):
    recipe = root / 'native/openjdk' / platform / 'build.sh'
    inputs = root / 'native/openjdk/ci/inputs.lock.json'
    for path in (recipe, inputs):
        if not path.is_file():
            raise RuntimeError(f'This checkout has no {path.relative_to(root).as_posix()}')
    return sha256_file(recipe), json.loads(inputs.read_text(encoding='utf-8'))


def allowed_members(platform, abi):
    """Return the directory prefixes and the exact files a staged archive may hold."""
    prefixes = [f'native/build/{platform}/jniLibs/{abi}/']
    files = [f'native/build/{platform}/assets/jdk-{abi}.{kind}' for kind in ('zip', 'json')]
    if platform == 'ohos':
        prefixes.append(f'ohos/entry/libs/{abi}/')
        files += [f'ohos/entry/src/main/resources/rawfile/jdk-{abi}.{kind}'
                  for kind in ('zip', 'json')]
    return prefixes, files


def check_provenance(provenance, *, platform, abi, repository, commit, recipe, inputs):
    """Return the reason that rejects an artifact, or None when it matches."""
    expected = {'platform': platform, 'abi': abi, 'repository': repository, 'commit': commit}
    for key, value in expected.items():
        if provenance.get(key) != value:
            return f'provenance {key} is {provenance.get(key)!r}'
    if provenance.get('recipe_sha256') != recipe:
        return 'the build script differs from the build script of this checkout'
    if provenance.get('retained_inputs') != inputs:
        return 'the retained inputs differ from the inputs lock of this checkout'
    return None


def read_checksums(text):
    checks = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        value, name = line.split(maxsplit=1)
        name = name.lstrip('*')
        if safe_name(name) != name or name in checks or not re.fullmatch(r'[a-f0-9]{64}', value):
            raise ValueError('Malformed SHA256SUMS in the artifact')
        checks[name] = value
    return checks


def open_artifact(archive, platform, abi):
    """Verify the artifact layout and its checksums. Return the provenance."""
    stem = f'openjdk-{platform}-{abi}'
    staged = f'{stem}-staged.tar.gz'
    members = {f'{stem}-image.tar.gz', staged, 'provenance.json'}
    if set(archive.namelist()) != members | {'SHA256SUMS'}:
        raise ValueError(f'Unexpected artifact members: {sorted(archive.namelist())}')
    checks = read_checksums(archive.read('SHA256SUMS').decode('utf-8'))
    if set(checks) != members:
        raise ValueError('SHA256SUMS does not cover exactly the artifact files')
    for name, expected in checks.items():
        with archive.open(name) as stream:
            if sha256_stream(stream) != expected:
                raise ValueError(f'Checksum mismatch in the artifact: {name}')
    return json.loads(archive.read('provenance.json')), staged


def extract_staged(stream, root, platform, abi):
    """Write the staged files below the checkout. Accept only the expected paths."""
    prefixes, files = allowed_members(platform, abi)
    written = {}
    unpacked = 0
    with tarfile.open(fileobj=stream, mode='r|gz') as archive:
        for member in archive:
            name = safe_name(member.name)
            if member.isdir():
                continue
            if not member.isfile():
                raise ValueError(f'Unexpected member type in the staged archive: {name}')
            if name in written:
                raise ValueError(f'Duplicate member in the staged archive: {name}')
            library = any(name.startswith(prefix) and '/' not in name[len(prefix):]
                          for prefix in prefixes)
            if not library and name not in files:
                raise ValueError(f'Unexpected path in the staged archive: {name}')
            unpacked += member.size
            if member.size > MAX_ARTIFACT_BYTES or unpacked > 4 * MAX_ARTIFACT_BYTES:
                raise ValueError('Staged archive exceeds the unpacked restore limit')
            body = archive.extractfile(member).read()
            if library:
                # Existing supported ABIs are ELF64 only; do not infer 32-bit support.
                if (len(body) < 64 or body[:6] != b'\x7fELF\x02\x01'
                        or struct.unpack_from('<H', body, 18)[0] != MACHINE[abi]):
                    raise ValueError(f'{name} is not an ELF file of {abi}')
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            written[name] = hashlib.sha256(body).hexdigest()
    missing = [name for name in files if name not in written]
    if missing or not any(name.startswith(prefixes[0]) for name in written):
        raise ValueError(f'The staged archive is incomplete: {missing or prefixes[0]}')
    if platform == 'ohos':
        # The OHOS project copies must equal the staged originals.
        for name, value in list(written.items()):
            if name.startswith(prefixes[0]):
                copy = prefixes[1] + name[len(prefixes[0]):]
            elif name in files[:2]:
                copy = files[2 + files.index(name)]
            else:
                continue
            if written.get(copy) != value:
                raise ValueError(f'The OHOS project copy differs from the staged file: {copy}')
    return written


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep the API credential out of every redirected request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def require_https(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
        raise ValueError('The artifact storage must use HTTPS without URL credentials')


class GitHub:
    def __init__(self, repository, token):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
            raise ValueError('Expected an owner/repository name')
        if not token:
            raise ValueError('GH_TOKEN is required to read workflow artifacts')
        self.base = f'{API}/repos/{repository}'
        self.headers = {'Accept': 'application/vnd.github+json',
                        'Authorization': f'Bearer {token}',
                        'X-GitHub-Api-Version': '2022-11-28',
                        'User-Agent': 'qfli-app-package'}
        self.opener = urllib.request.build_opener(NoRedirect())

    def request(self, path):
        return urllib.request.Request(self.base + path, headers=self.headers)

    def json(self, path):
        try:
            with self.opener.open(self.request(path), timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f'The GitHub API failed with HTTP {error.code}') from None
        except urllib.error.URLError:
            raise RuntimeError('The GitHub API connection failed') from None

    def artifacts(self, run_id):
        """List artifacts of one run, or the newest artifacts of the repository."""
        base = f'/actions/runs/{run_id}/artifacts' if run_id else '/actions/artifacts'
        found = []
        for page in range(1, MAX_PAGES + 1):
            result = self.json(f'{base}?per_page=100&page={page}')
            found += result['artifacts']
            if len(found) >= result['total_count']:
                return found
            if not result['artifacts']:
                raise RuntimeError('Artifact API pagination ended before total_count')
        raise RuntimeError('Artifact inventory exceeds the bounded pagination limit')

    def download(self, artifact, destination):
        expected = artifact.get('digest') or ''
        size = artifact.get('size_in_bytes')
        if not re.fullmatch(r'sha256:[a-f0-9]{64}', expected):
            raise ValueError('The artifact metadata has no SHA-256 digest')
        if not isinstance(size, int) or not 0 < size <= MAX_ARTIFACT_BYTES:
            raise ValueError('The artifact metadata has an invalid size')
        try:
            with self.opener.open(self.request(f"/actions/artifacts/{artifact['id']}/zip"),
                                  timeout=60):
                raise RuntimeError('The artifact endpoint did not redirect')
        except urllib.error.HTTPError as error:
            if error.code != 302:
                raise RuntimeError(f'The artifact endpoint failed with HTTP {error.code}') from None
            location = error.headers.get('Location', '')
        except urllib.error.URLError:
            raise RuntimeError('The artifact endpoint connection failed') from None
        require_https(location)
        # This opener holds no API header, so the credential cannot cross hosts.
        storage = urllib.request.build_opener(SecureRedirect())
        hasher = hashlib.sha256()
        received = 0
        try:
            with storage.open(location, timeout=120) as response, destination.open('wb') as output:
                while chunk := response.read(1024 * 1024):
                    received += len(chunk)
                    if received > size:
                        raise ValueError('The artifact exceeds its recorded size')
                    hasher.update(chunk)
                    output.write(chunk)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            # The signed storage URL must not reach an exception message.
            raise RuntimeError('The artifact storage download failed') from None
        if received != size or 'sha256:' + hasher.hexdigest() != expected:
            raise ValueError('The artifact size or SHA-256 digest differs from its metadata')


def require_cloud():
    import os
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Native input restoration is allowed only on GitHub Actions')


def recipe_matches(root, commit, platform):
    """Compare complete recipe inputs, not the truncated compare API file list."""
    known = subprocess.run(['git', 'cat-file', '-e', commit + '^{commit}'],
                           cwd=root, capture_output=True, check=False)
    if known.returncode:
        subprocess.run(['git', 'fetch', '--no-tags', '--depth', '1', 'origin', commit],
                       cwd=root, check=True, capture_output=True)
    changed = subprocess.check_output(
        ['git', 'diff', '--name-only', commit, 'HEAD', '--', *recipe_paths(platform)],
        cwd=root, text=True).splitlines()
    return not [name for name in changed if not name.endswith('.md')]


def inspect_restored(root, platform, abi):
    """Check staged runtime completeness, legal data and embedded layout identity."""
    base = root / f'native/build/{platform}'
    libs = base / f'jniLibs/{abi}'
    for name in ('libqfli_java.so', 'libqfli_javac.so', 'libjvm.so'):
        if not (libs / name).is_file():
            raise ValueError(f'The restored JDK lacks {name}')
    layout = json.loads((base / f'assets/jdk-{abi}.json').read_text(encoding='utf-8'))
    with zipfile.ZipFile(base / f'assets/jdk-{abi}.zip') as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate paths in JDK data archive')
        for name in names:
            safe_name(name)
        if archive.testzip():
            raise ValueError('Damaged JDK data archive')
        if 'lib/modules' not in names or 'release' not in names:
            raise ValueError('The restored JDK lacks modules or release metadata')
        if not any(name.startswith('legal/') and not name.endswith('/') for name in names):
            raise ValueError('The restored JDK lacks legal notices')
        if json.loads(archive.read('layout.json')) != layout:
            raise ValueError('The restored JDK layout manifest differs from its archive')
        for item in layout.get('libraries', []):
            if not (libs / safe_name(item['library'])).is_file():
                raise ValueError('The JDK layout references a missing library')
    return {'libraries': len(list(libs.glob('*.so'))), 'data_entries': len(names),
            'layout_id': layout.get('id'), 'device_runtime_verified': False}


def restore(*, platform, abi, root, reports, repository, token, run_id='', annotate):
    """Restore one verified ABI from a successful trusted native workflow run."""
    require_cloud()
    if platform not in ('android', 'ohos') or abi not in MACHINE:
        raise ValueError(f'Unsupported native input {platform}/{abi}; reviewed recipes are required')
    if run_id and not str(run_id).isdigit():
        raise ValueError('Native run ID must contain decimal digits only')
    root, reports = Path(root), Path(reports)
    reports.mkdir(parents=True, exist_ok=True)
    api = GitHub(repository, token)
    workflow = api.json('/actions/workflows/native-build.yml')
    recipe, inputs = expected_recipe(root, platform)
    if run_id:
        runs = [api.json(f'/actions/runs/{run_id}')]
    else:
        runs = api.json('/actions/workflows/native-build.yml/runs?branch=main&status=success&per_page=30')['workflow_runs']
    reasons = []
    selected = None
    for candidate in runs:
        source_id = candidate['id']
        commit = candidate.get('head_sha', '')
        if (candidate.get('workflow_id') != workflow['id']
                or candidate.get('status') != 'completed'
                or candidate.get('conclusion') != 'success'
                or candidate.get('head_branch') != 'main'
                or candidate.get('head_repository', {}).get('full_name') != repository
                or not re.fullmatch(r'[a-f0-9]{40}', commit)):
            reasons.append(f'run {source_id}: not a successful trusted main native workflow')
            continue
        name = f'native-{platform}-{abi}-{commit}'
        artifacts = [item for item in api.artifacts(source_id)
                     if item.get('name') == name and not item.get('expired')]
        if len(artifacts) != 1:
            reasons.append(f'run {source_id}: expected one unexpired artifact {name}')
            continue
        if not recipe_matches(root, commit, platform):
            reasons.append(f'run {source_id}: native recipe/staging inputs changed')
            continue
        selected = candidate, artifacts[0]
        break
    if selected is None:
        message = ('No compatible verified native artifact. Dispatch Native OpenJDK on main, '
                   'wait for success, then pass its run ID. ' + '; '.join(reasons[-5:]))
        annotate('error', message)
        raise RuntimeError(message)
    source, artifact = selected
    with tempfile.TemporaryDirectory(prefix='native-restore-') as work:
        path = Path(work) / 'artifact.zip'
        api.download(artifact, path)
        with zipfile.ZipFile(path) as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError('Duplicate members in native artifact')
            if sum(item.file_size for item in archive.infolist()) > 4 * 1024 ** 3:
                raise ValueError('Native artifact uncompressed size exceeds restore limit')
            provenance, staged = open_artifact(archive, platform, abi)
            reason = check_provenance(provenance, platform=platform, abi=abi,
                                      repository=repository, commit=source['head_sha'],
                                      recipe=recipe, inputs=inputs)
            if reason:
                raise ValueError('Native artifact rejected: ' + reason)
            if platform == 'ohos':
                # Reuse the existing independent image/staged/legal verifier.
                # It is loaded as source, not invoked as a local download CLI.
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    'qfli_ohos_verifier', root / 'scripts/verify-ohos-artifact.py')
                verifier = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(verifier)
                independent = verifier.verify(path, abi, source['head_sha'], repository,
                                               source['html_url'])
                (reports / f'native-{platform}-{abi}-independent.json').write_text(
                    json.dumps(independent, indent=2) + '\n', encoding='utf-8')
            with archive.open(staged) as stream:
                files = extract_staged(stream, root, platform, abi)
    inspection = inspect_restored(root, platform, abi)
    result = {'platform': platform, 'abi': abi, 'run_id': source['id'],
              'run_url': source['html_url'], 'commit': source['head_sha'],
              'artifact': artifact['name'], 'artifact_id': artifact['id'],
              'artifact_digest': artifact['digest'], 'expires_at': artifact['expires_at'],
              'recipe_check': 'identical_recipe_and_staging_inputs',
              'inspection': inspection, 'files': files}
    (reports / f'native-{platform}-{abi}.json').write_text(
        json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
