"""Restore the Jan window belonging to the current launch session."""

import ctypes as c
from ctypes import wintypes as w
import os
import sys


def main(pid, expected_exe):
    kernel = c.WinDLL("kernel32")
    user = c.WinDLL("user32")
    kernel.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return
    try:
        buffer = c.create_unicode_buffer(32768)
        length = w.DWORD(len(buffer))
        if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, c.byref(length)):
            return
        if os.path.normcase(buffer.value) != os.path.normcase(expected_exe):
            return
    finally:
        kernel.CloseHandle(handle)

    callback_type = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumWindows.argtypes = (callback_type, w.LPARAM)
    user.GetWindowThreadProcessId.argtypes = (w.HWND, c.POINTER(w.DWORD))
    user.GetClassNameW.argtypes = (w.HWND, w.LPWSTR, c.c_int)
    user.GetWindowTextW.argtypes = (w.HWND, w.LPWSTR, c.c_int)
    user.ShowWindowAsync.argtypes = (w.HWND, c.c_int)
    user.SetForegroundWindow.argtypes = (w.HWND,)

    @callback_type
    def restore(hwnd, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(owner))
        class_name = c.create_unicode_buffer(128)
        if owner.value == pid and user.GetClassNameW(hwnd, class_name, len(class_name)):
            title = c.create_unicode_buffer(128)
            user.GetWindowTextW(hwnd, title, len(title))
            if class_name.value == "Tauri Window" and title.value == "Jan":
                user.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
                user.SetForegroundWindow(hwnd)
                return False
        return True

    user.EnumWindows(restore, 0)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
