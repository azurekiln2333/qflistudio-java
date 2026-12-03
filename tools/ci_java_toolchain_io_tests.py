#!/usr/bin/env python3
"""Hosted-only native descriptor confinement and artifact hash regressions."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class NativeIoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true':
            raise RuntimeError('Run native checks on GitHub Actions only')
        if os.geteuid() == 0:
            raise RuntimeError('Search-only ancestor coverage requires non-root')
        cls.probe = str(Path(os.environ['QFLI_IO_PROBE']).resolve(strict=True))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)

    def request(self, payload=b'{}'):
        request = self.root / 'request.json'
        request.write_bytes(payload)
        request.chmod(0o600)
        return request

    def invoke(self, *args):
        return subprocess.run([self.probe, *map(str, args)], capture_output=True,
                              check=False, timeout=10)

    def reject(self, *args):
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 2, result)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(result.stderr, b'Unsafe toolchain input\n')

    def test_exact_request_and_limit(self):
        request = self.request(b'x' * 65536)
        result = self.invoke('request', request)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'x' * 65536)
        request.write_bytes(b'x' * 65537)
        self.reject('request', request)

    def test_unsafe_file_mode(self):
        request = self.request()
        for mode in (0o400, 0o640, 0o660, 0o644, 0o1600):
            with self.subTest(mode=oct(mode)):
                request.chmod(mode)
                self.reject('request', request)

    def test_unsafe_session_mode(self):
        request = self.request()
        self.root.chmod(0o755)
        self.reject('request', request)

    def test_final_and_parent_symlinks(self):
        request = self.request()
        alias = self.root / 'alias.json'
        alias.symlink_to(request)
        self.reject('request', alias)
        real = self.root / 'real'
        real.mkdir(mode=0o700)
        inner = real / 'request.json'
        inner.write_bytes(b'{}')
        inner.chmod(0o600)
        link = self.root / 'linked'
        link.symlink_to(real, target_is_directory=True)
        self.reject('request', link / 'request.json')

    def test_hardlink_and_fifo(self):
        request = self.request()
        os.link(request, self.root / 'other.json')
        self.reject('request', request)
        fifo = self.root / 'pipe'
        os.mkfifo(fifo, 0o600)
        self.reject('request', fifo)

    def test_search_only_ancestor(self):
        ancestor = self.root / 'search-only'
        ancestor.mkdir(mode=0o700)
        session = ancestor / 'session'
        session.mkdir(mode=0o700)
        request = session / 'request.json'
        request.write_bytes(b'{"owned":true}')
        request.chmod(0o600)
        ancestor.chmod(0o111)
        try:
            result = self.invoke('request', request)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b'{"owned":true}')
        finally:
            ancestor.chmod(0o700)

    def test_noncanonical_paths(self):
        request = self.request()
        for path in (str(self.root) + '/./request.json',
                     str(self.root) + '//request.json',
                     str(self.root) + '/../' + self.root.name + '/request.json',
                     str(request) + '/', 'request.json'):
            with self.subTest(path=path):
                self.reject('request', path)

    def test_sha256_matches_independent_implementation(self):
        fixture = self.root / 'artifact'
        for payload in (b'', b'abc', b'a' * 55, b'a' * 56, b'a' * 63,
                        b'a' * 64, b'a' * 65, b'a' * 1000000,
                        bytes(range(256)) * 257):
            with self.subTest(length=len(payload)):
                fixture.write_bytes(payload)
                result = self.invoke('digest', self.root, 'artifact')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.decode().strip(),
                                 hashlib.sha256(payload).hexdigest())

    def test_artifact_confinement(self):
        fixture = self.root / 'artifact'
        fixture.write_bytes(b'owned')
        link = self.root / 'link'
        link.symlink_to(fixture)
        for relative in ('../artifact', '/artifact', 'link', 'a:b', 'a\\b'):
            with self.subTest(relative=relative):
                self.reject('digest', self.root, relative)


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('Run native checks on GitHub Actions only')
    unittest.main()
