"""Private Windows Job containment for one suspended, handle-owned root.

Based on the same-machine Web run-web-owned-window.py Job primitive. No
breakaway flags are enabled: descendants remain accounted for after root exit.
"""
from __future__ import annotations

import ctypes as C
from ctypes import wintypes as W
import os
import subprocess


class _Limits(C.Structure):
    _fields_ = [
        ("processTime", C.c_longlong), ("jobTime", C.c_longlong),
        ("flags", W.DWORD), ("minWs", C.c_size_t), ("maxWs", C.c_size_t),
        ("activeLimit", W.DWORD), ("affinity", C.c_size_t),
        ("priority", W.DWORD), ("scheduling", W.DWORD),
    ]


class _ExtendedLimits(C.Structure):
    _fields_ = [
        ("basic", _Limits), ("io", C.c_ulonglong * 6),
        ("processMemory", C.c_size_t), ("jobMemory", C.c_size_t),
        ("peakProcess", C.c_size_t), ("peakJob", C.c_size_t),
    ]


class _Accounting(C.Structure):
    _fields_ = [
        ("times", C.c_longlong * 4), ("faults", W.DWORD),
        ("total", W.DWORD), ("active", W.DWORD), ("terminated", W.DWORD),
    ]


class WindowsJob:
    """Never run the child before assignment, or kill by a rediscovered PID."""

    def __init__(self):
        if os.name != "nt":
            raise OSError("Windows Job containment requires Windows")
        self.k = C.WinDLL("kernel32", use_last_error=True)
        signatures = {
            "CreateJobObjectW": ([C.c_void_p, W.LPCWSTR], W.HANDLE),
            "SetInformationJobObject": ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
            "QueryInformationJobObject": ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL),
            "AssignProcessToJobObject": ([W.HANDLE, W.HANDLE], W.BOOL),
            "TerminateJobObject": ([W.HANDLE, W.UINT], W.BOOL),
            "TerminateProcess": ([W.HANDLE, W.UINT], W.BOOL),
            "ResumeThread": ([W.HANDLE], W.DWORD),
            "CloseHandle": ([W.HANDLE], W.BOOL),
            "WaitForSingleObject": ([W.HANDLE, W.DWORD], W.DWORD),
            "GetExitCodeProcess": ([W.HANDLE, C.POINTER(W.DWORD)], W.BOOL),
            "GetProcessId": ([W.HANDLE], W.DWORD),
            "GetProcessTimes": ([W.HANDLE] + [C.POINTER(W.FILETIME)] * 4, W.BOOL),
        }
        for name, (arguments, result) in signatures.items():
            function = getattr(self.k, name)
            function.argtypes, function.restype = arguments, result
        self.process = None
        self.record = {"rootCreated": False, "assignedBeforeResume": False}
        self.job = self.k.CreateJobObjectW(None, None)
        self.check(self.job)
        try:
            limits = _ExtendedLimits()
            # KILL_ON_JOB_CLOSE; neither BREAKAWAY_OK nor SILENT_BREAKAWAY_OK.
            limits.basic.flags = 0x2000
            self.check(self.k.SetInformationJobObject(
                self.job, 9, C.byref(limits), C.sizeof(limits)))
        except BaseException:
            self.k.CloseHandle(self.job)
            self.job = None
            raise

    @staticmethod
    def check(value):
        if not value:
            raise C.WinError(C.get_last_error())

    def _creation_time(self):
        stamps = [W.FILETIME() for _ in range(4)]
        self.check(self.k.GetProcessTimes(
            self.process, *(C.byref(stamp) for stamp in stamps)))
        return str((stamps[0].dwHighDateTime << 32) | stamps[0].dwLowDateTime)

    def start(self, command, cwd, stdout, stderr=None, env=None):
        import _winapi
        import msvcrt

        if self.process is not None:
            raise RuntimeError("A WindowsJob owns only one root")
        stderr = stdout if stderr is None else stderr
        with open(os.devnull, "rb") as null:
            handles = [msvcrt.get_osfhandle(file.fileno())
                       for file in (null, stdout, stderr)]
            unique_handles = list(dict.fromkeys(handles))
            previous = {handle: os.get_handle_inheritable(handle)
                        for handle in unique_handles}
            thread = None
            try:
                for handle in unique_handles:
                    os.set_handle_inheritable(handle, True)
                startup = subprocess.STARTUPINFO()
                startup.dwFlags = subprocess.STARTF_USESTDHANDLES
                startup.hStdInput, startup.hStdOutput, startup.hStdError = handles
                startup.lpAttributeList = {"handle_list": unique_handles}
                hp, thread, pid, tid = _winapi.CreateProcess(
                    None, subprocess.list2cmdline([str(arg) for arg in command]),
                    None, None, True,
                    0x00000004 | 0x08000000,  # CREATE_SUSPENDED | CREATE_NO_WINDOW.
                    os.environ.copy() if env is None else env, str(cwd), startup)
                self.process = hp
                self.record.update(
                    rootCreated=True, pid=pid, threadId=tid,
                    processHandle=str(int(hp)), createdSuspended=True)
                self.record["creationFiletime100ns"] = self._creation_time()
                if self.k.GetProcessId(hp) != pid:
                    raise RuntimeError("Owned process handle/PID identity mismatch")
                self.check(self.k.AssignProcessToJobObject(self.job, hp))
                self.record["assignedBeforeResume"] = True
                if self.k.ResumeThread(thread) != 1:
                    raise RuntimeError("Root did not resume from its single suspension")
                self.record["resumed"] = True
            finally:
                if thread is not None:
                    self.k.CloseHandle(thread)
                for handle, inheritable in previous.items():
                    os.set_handle_inheritable(handle, inheritable)

    def snapshot(self):
        info = _Accounting()
        self.check(self.k.QueryInformationJobObject(
            self.job, 1, C.byref(info), C.sizeof(info), None))
        self.record.update(
            jobActiveProcesses=int(info.active),
            jobTotalProcesses=int(info.total),
            jobTerminatedProcesses=int(info.terminated))
        terminal = self.process is None
        identity_verified = self.process is None
        if self.process is not None:
            identity_verified = (
                self.k.GetProcessId(self.process) == self.record["pid"]
                and self._creation_time() == self.record["creationFiletime100ns"])
            state = self.k.WaitForSingleObject(self.process, 0)
            if state == 0xFFFFFFFF:
                raise C.WinError(C.get_last_error())
            if state not in (0, 258):
                raise RuntimeError(f"Unexpected owned process wait state {state}")
            terminal = state == 0
            if terminal:
                code = W.DWORD()
                self.check(self.k.GetExitCodeProcess(self.process, C.byref(code)))
                self.record["exitCode"] = int(code.value)
        self.record.update(rootTerminal=terminal, rootIdentityVerified=identity_verified)
        self.record["terminalConfirmed"] = (
            terminal and identity_verified and info.active == 0)
        return dict(self.record)

    def empty(self):
        return self.snapshot()["terminalConfirmed"]

    def terminate(self):
        self.record["terminationRequested"] = True
        try:
            self.check(self.k.TerminateJobObject(self.job, 124))
        finally:
            # Even failure of the Job operation must not strand our own
            # never-resumed root if assignment itself failed.
            if self.process is not None and not self.record["assignedBeforeResume"]:
                state = self.k.WaitForSingleObject(self.process, 0)
                if state == 258:
                    self.check(self.k.TerminateProcess(self.process, 124))
                elif state == 0xFFFFFFFF:
                    raise C.WinError(C.get_last_error())

    def close(self):
        # If proof failed, closing this private job still requests kernel-owned
        # cleanup, but the caller must retain HOLD rather than infer a release.
        try:
            if self.process is not None and not self.record["assignedBeforeResume"]:
                if self.k.WaitForSingleObject(self.process, 0) == 258:
                    self.check(self.k.TerminateProcess(self.process, 124))
        finally:
            if self.job is not None:
                self.k.CloseHandle(self.job)
                self.job = None
            if self.process is not None:
                self.k.CloseHandle(self.process)
                self.process = None
