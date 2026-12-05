#!/usr/bin/env python3
"""Hosted Linux real-process proof of the production OHOS lifecycle header.

Compile native/toolchain/ohos/process_probe.cpp on a GitHub-hosted Linux runner
with -std=c++17 -pthread -DQFLI_JDK_PROCESS_TESTING=1. Set
QFLI_OHOS_PROCESS_PROBE to that executable, then run this file with python3.
This does not compile an OHOS SDK target, load NAPI, or prove device behavior.

The probe owns its fixture children. This independent outer subreaper owns
watchdog cleanup if a probe fails, crashes, or deadlocks. No cleanup result can
turn an incomplete production cleanup assertion into a passing test.
"""

import ctypes
from dataclasses import dataclass
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest


CASES = (
    'ready', 'finite', 'nonzero', 'signal', 'immediate', 'normal-tree',
    'cancel-tree', 'stopped', 'escaped', 'handles', 'exhaustion', 'setup',
    'gate', 'stdio', 'host-policy', 'parent-death',
)
CASE_TIMEOUT_SECONDS = 25.0
CLEANUP_TIMEOUT_SECONDS = 5.0
SUITE_TIMEOUT_SECONDS = 180.0
MAX_LOG_BYTES = 1024 * 1024
PR_SET_CHILD_SUBREAPER = 36
PR_GET_CHILD_SUBREAPER = 37


@dataclass(frozen=True)
class Identity:
    pid: int
    parent: int
    start: int
    state: str


def stat_identity(pid):
    """Use the final ')' because a Linux process comm can contain ')' or LF."""
    try:
        text = Path('/proc', str(pid), 'stat').read_bytes()
    except (FileNotFoundError, ProcessLookupError):
        return None
    end = text.rfind(b')')
    if end < 0:
        raise RuntimeError(f'unparseable test process identity: {pid}')
    fields = text[end + 1:].split()
    if len(fields) < 20:
        raise RuntimeError(f'truncated test process identity: {pid}')
    return Identity(pid, int(fields[1]), int(fields[19]), fields[0].decode('ascii'))


def descendants():
    """Discover only this TEST owner's descendants, including escaped sessions."""
    inventory = {}
    for path in Path('/proc').iterdir():
        if not path.name.isdecimal():
            continue
        identity = stat_identity(int(path.name))
        if identity is not None:
            inventory[identity.pid] = identity
    owned = {os.getpid()}
    changed = True
    while changed:
        changed = False
        for identity in inventory.values():
            if identity.parent in owned and identity.pid not in owned:
                owned.add(identity.pid)
                changed = True
    return {pid: inventory[pid] for pid in owned if pid != os.getpid()}


def same_process(identity):
    current = stat_identity(identity.pid)
    return current is not None and current.start == identity.start


def become_subreaper():
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.restype = ctypes.c_int
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), 'outer watchdog PR_SET_CHILD_SUBREAPER')
    enabled = ctypes.c_int()
    if libc.prctl(PR_GET_CHILD_SUBREAPER, ctypes.byref(enabled), 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), 'outer watchdog PR_GET_CHILD_SUBREAPER')
    if enabled.value != 1:
        raise RuntimeError('outer watchdog did not become a subreaper')
    # Never auto-reap or run an inherited reaper while ownership is asserted.
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)


def has_no_children():
    try:
        os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return True
    # None means live children remain. A status means an unreaped zombie remains.
    return False


def reap_nonblocking(process=None):
    reaped = []
    for _ in range(4096):
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except InterruptedError:
            continue
        except ChildProcessError:
            return reaped, True
        if pid == 0:
            return reaped, False
        reaped.append(pid)
        if process is not None and pid == process.pid:
            process.returncode = os.waitstatus_to_exitcode(status)
    return reaped, False


def cleanup_test_owned(process, known):
    """Finite positive-PID test cleanup, never a production kill/wait stand-in.

    Return whether ANY intervention was needed. Such intervention fails the
    test even when the watchdog successfully prevents a leak in the runner.
    """
    deadline = time.monotonic() + CLEANUP_TIMEOUT_SECONDS
    intervention = False
    last = {}
    while True:
        last = descendants()
        for identity in last.values():
            known[(identity.pid, identity.start)] = identity
        if process is not None:
            process.poll()  # Reap only the probe, not any private supervisor.
        for identity in list(known.values()):
            if identity.pid <= 1 or identity.pid == os.getpid():
                raise RuntimeError('unsafe PID in outer test cleanup')
            if not same_process(identity):
                continue
            intervention = True
            try:
                os.kill(identity.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        reaped, no_children = reap_nonblocking(process)
        intervention = intervention or bool(reaped)
        survivors = {key: value for key, value in known.items() if same_process(value)}
        if no_children and not survivors and not descendants():
            return intervention
        if time.monotonic() >= deadline:
            raise RuntimeError(
                'outer cleanup watchdog: test-owned descendants remain: '
                + repr([(item.pid, item.parent, item.start) for item in survivors.values()]))
        time.sleep(0.02)


def abort_with_cleanup(signum, _frame):
    # finally blocks still run on an external workflow timeout or Ctrl-C.
    raise KeyboardInterrupt(f'outer process test interrupted by signal {signum}')


class OhosProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true' or not sys.platform.startswith('linux'):
            raise RuntimeError('Run real OHOS-core host proofs on GitHub-hosted Linux only')
        cls.probe = str(Path(os.environ['QFLI_OHOS_PROCESS_PROBE']).resolve(strict=True))
        if not os.access(cls.probe, os.X_OK):
            raise RuntimeError('QFLI_OHOS_PROCESS_PROBE is not executable')
        become_subreaper()
        cls.suite_deadline = time.monotonic() + SUITE_TIMEOUT_SECONDS
        if not has_no_children() or descendants():
            raise RuntimeError('outer test owner already has unrelated children')

    def run_case(self, case):
        self.assertLess(time.monotonic(), self.suite_deadline, 'outer suite watchdog expired')
        with tempfile.TemporaryDirectory(prefix=f'qfli-ohos-process-{case}-') as directory:
            stdout_path = Path(directory, 'probe.stdout')
            stderr_path = Path(directory, 'probe.stderr')
            known = {}
            process = None
            timed_out = False
            overflow = False
            intervention = False
            try:
                with stdout_path.open('wb') as stdout, stderr_path.open('wb') as stderr:
                    process = subprocess.Popen(
                        [self.probe, '--case', case, directory], stdin=subprocess.DEVNULL,
                        stdout=stdout, stderr=stderr, start_new_session=True, close_fds=True)
                    initial = stat_identity(process.pid)
                    if initial is not None:
                        known[(initial.pid, initial.start)] = initial
                    deadline = min(self.suite_deadline, time.monotonic() + CASE_TIMEOUT_SECONDS)
                    while True:
                        for identity in descendants().values():
                            known[(identity.pid, identity.start)] = identity
                        if process.poll() is not None:
                            break
                        if stdout_path.stat().st_size > MAX_LOG_BYTES or stderr_path.stat().st_size > MAX_LOG_BYTES:
                            overflow = True
                            break
                        if time.monotonic() >= deadline:
                            timed_out = True
                            break
                        time.sleep(0.02)
            finally:
                # This must run even when process creation, output collection,
                # inventory, assertions or an external SIGTERM interrupts us.
                intervention = cleanup_test_owned(process, known)
            stdout = stdout_path.read_bytes()
            stderr = stderr_path.read_bytes()
            diagnostic = (
                f'case={case}, code={None if process is None else process.returncode}, '
                f'watchdog={timed_out}, cleanup_intervention={intervention}\n'
                f'stdout={stdout[:MAX_LOG_BYTES]!r}\nstderr={stderr[:MAX_LOG_BYTES]!r}')
            self.assertFalse(timed_out, diagnostic)
            self.assertFalse(overflow, diagnostic)
            self.assertFalse(intervention, 'outer watchdog found a leaked fixture process\n' + diagnostic)
            self.assertTrue(has_no_children(), diagnostic)
            self.assertEqual(descendants(), {}, diagnostic)
            self.assertIsNotNone(process, diagnostic)
            self.assertEqual(process.returncode, 0, diagnostic)
            self.assertEqual(stderr, b'', diagnostic)
            self.assertLessEqual(len(stdout), MAX_LOG_BYTES, diagnostic)
            frames = stdout.decode('utf-8', errors='strict').splitlines()
            self.assertEqual(len(frames), 1, diagnostic)
            receipt = json.loads(frames[0])
            self.assertEqual(receipt, {
                'case': case, 'ok': True, 'hostOnly': True,
                'cleanup': 'ECHILD', 'reason': '',
            }, diagnostic)
            print('QFLI_OHOS_PROCESS_HOST ' + json.dumps(receipt, sort_keys=True), flush=True)


def add_case(case):
    def test(self):
        self.run_case(case)
    test.__name__ = 'test_' + case.replace('-', '_')
    test.__doc__ = 'Real fork/exec production-core fixture: ' + case
    setattr(OhosProcessTests, test.__name__, test)


for _case in CASES:
    add_case(_case)


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true' or not sys.platform.startswith('linux'):
        sys.exit('Run real OHOS-core host proofs on GitHub-hosted Linux only')
    signal.signal(signal.SIGTERM, abort_with_cleanup)
    signal.signal(signal.SIGINT, abort_with_cleanup)
    unittest.main(verbosity=2)
