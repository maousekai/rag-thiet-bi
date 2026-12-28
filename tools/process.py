"""Chỉ quản lý tiến trình con do chính phiên ứng dụng tạo."""

import os
import subprocess

import psutil

QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def windows_job(proc):
    import ctypes as c
    from ctypes import wintypes as w

    class Limits(c.Structure):
        _fields_ = [
            ("per_process", c.c_longlong),
            ("per_job", c.c_longlong),
            ("flags", w.DWORD),
            ("min_size", c.c_size_t),
            ("max_size", c.c_size_t),
            ("max_count", w.DWORD),
            ("mask", c.c_size_t),
            ("priority", w.DWORD),
            ("scheduling", w.DWORD),
        ]

    class Details(c.Structure):
        _fields_ = [
            ("basic", Limits),
            ("io", c.c_ulonglong * 6),
            ("memory", c.c_size_t * 4),
        ]

    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
    k.CreateJobObjectW.restype = w.HANDLE
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k.AssignProcessToJobObject.restype = w.BOOL
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.SetInformationJobObject.restype = w.BOOL
    k.CloseHandle.argtypes = [w.HANDLE]
    handle = k.CreateJobObjectW(None, None)
    if not handle:
        raise c.WinError(c.get_last_error())
    info = Details()
    info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (
        k.SetInformationJobObject(handle, 9, c.byref(info), c.sizeof(info))
        and k.AssignProcessToJobObject(handle, int(proc._handle))
    ):
        error = c.get_last_error()
        k.CloseHandle(handle)
        raise c.WinError(error)
    return lambda: k.CloseHandle(handle)


class OwnedProcess:
    def __init__(self, argv, **kwargs):
        self.process = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, creationflags=QUIET, **kwargs
        )
        self.close_job = None
        try:
            if os.name == "nt":
                self.close_job = windows_job(self.process)
        except OSError:
            self.stop()
            raise

    def stop(self):
        proc = self.process
        # Bao gồm tiến trình Python thực khi venv trên Windows tạo một tiến trình trung gian.
        children = []
        if proc.poll() is None:
            try:
                children = psutil.Process(proc.pid).children(recursive=True)
            except psutil.NoSuchProcess:
                children = []
        if self.close_job:
            self.close_job()
            self.close_job = None
        for child in reversed(children):
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                continue
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=4)
        if children:
            _, pending = psutil.wait_procs(children, timeout=3)
            for process in pending:
                try:
                    process.kill()
                except psutil.NoSuchProcess:
                    continue
