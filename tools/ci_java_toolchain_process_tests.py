#!/usr/bin/env python3
"""Hosted-only process transport checks; Android supervision has separate gates."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest


class ProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true':
            raise RuntimeError('Run native checks on GitHub Actions only')
        cls.probe = str(Path(os.environ['QFLI_PROCESS_PROBE']).resolve(strict=True))

    def run_child(self, source, *, data=b'', timeout=5000, status=False):
        with tempfile.TemporaryDirectory() as cwd:
            environment = dict(os.environ)
            if status:
                environment['QFLI_PROCESS_STATUS'] = '1'
            return subprocess.run([self.probe, str(timeout), cwd, sys.executable,
                                   '-c', source], input=data, capture_output=True,
                                  check=False, timeout=10, env=environment)

    def test_finite_binary_stdin_and_eof(self):
        data = bytes(range(256)) * 4096
        result = self.run_child('import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())',
                                data=data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, data)
        self.assertEqual(result.stderr, b'')

    def test_empty_stdin_is_eof(self):
        result = self.run_child('import sys; print(len(sys.stdin.buffer.read()))')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'0\n')

    def test_interleaved_full_pipes_do_not_deadlock(self):
        result = self.run_child(
            'import os\nfor _ in range(256):\n os.write(1,b"a"*4096)\n os.write(2,b"b"*4096)')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b'a' * 1048576)
        self.assertEqual(result.stderr, b'b' * 1048576)

    def test_exit_status_and_utf8(self):
        result = self.run_child('import sys; print("你好"); sys.exit(23)')
        self.assertEqual(result.returncode, 23)
        self.assertEqual(result.stdout, '你好\n'.encode())

    def test_child_can_close_stdin_early(self):
        result = self.run_child('import os; os.close(0); print("closed")', data=b'x' * 1048576)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'closed\n')

    def test_timeout_and_signal_status(self):
        result = self.run_child('import time; time.sleep(30)', timeout=100)
        self.assertEqual(result.returncode, 124)
        result = self.run_child('import os,signal; os.kill(os.getpid(),signal.SIGTERM)')
        self.assertEqual(result.returncode, 128 + signal.SIGTERM)

    def test_environment_is_allowlisted(self):
        result = self.run_child('import os; print(os.environ.get("GITHUB_TOKEN","absent"))')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b'absent\n')

    def test_signal_is_distinct_from_equal_program_exit(self):
        killed = self.run_child('import os,signal; os.kill(os.getpid(),signal.SIGTERM)',
                                status=True)
        ordinary = self.run_child('import sys; sys.exit(143)', status=True)
        self.assertEqual(killed.returncode, ordinary.returncode)
        self.assertEqual(killed.stderr, b'SIGNAL\n')
        self.assertEqual(ordinary.stderr, b'EXIT\n')


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('Run native checks on GitHub Actions only')
    unittest.main()
