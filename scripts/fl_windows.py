"""List FL Studio's visible top-level windows (to spot dialogs)."""

import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32")
psapi = ctypes.WinDLL("psapi")
kernel32 = ctypes.WinDLL("kernel32")


def proc_name(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)
    buf = ctypes.create_unicode_buffer(260)
    size = wintypes.DWORD(260)
    kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    kernel32.CloseHandle(h)
    return buf.value.rsplit("\\", 1)[-1]


out = []


@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def cb(hwnd, _):
    if not user32.IsWindowVisible(hwnd):
        return True
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    title = ctypes.create_unicode_buffer(256)
    cls = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, title, 256)
    user32.GetClassNameW(hwnd, cls, 256)
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    if r.right - r.left > 100:
        out.append((proc_name(pid.value), title.value, cls.value,
                    (r.left, r.top, r.right, r.bottom)))
    return True


user32.EnumWindows(cb, 0)
for row in out:
    print(row)
