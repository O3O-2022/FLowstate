"""Send FL Studio's "run last piano roll script" shortcut (Ctrl+Alt+Y).

FL's scripting API cannot run piano roll scripts, so the MCP server presses
the shortcut for the user: it brings FL to the front for ~0.2 s, sends the
keys, and gives focus back to the window that had it. No mouse movement.
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

VK_CONTROL, VK_MENU, VK_Y = 0x11, 0x12, 0x59
KEYEVENTF_KEYUP = 0x0002
INPUT_KEYBOARD = 1
FL_CLASS = "TFruityLoopsMainForm"


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.BringWindowToTop.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]


def find_fl_window() -> int | None:
    hwnd = user32.FindWindowW(FL_CLASS, None)
    return hwnd or None


def _key(vk: int, up: bool) -> INPUT:
    i = INPUT(type=INPUT_KEYBOARD)
    i.u.ki = KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP if up else 0, 0, 0)
    return i


def _force_foreground(hwnd: int) -> bool:
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    this_thread = kernel32.GetCurrentThreadId()
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    user32.AttachThreadInput(this_thread, fg_thread, True)
    try:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    finally:
        user32.AttachThreadInput(this_thread, fg_thread, False)
    time.sleep(0.05)
    return user32.GetForegroundWindow() == hwnd


def send_shortcut(*vks: int) -> bool:
    """Press a key combination in FL Studio (modifiers first), then give focus
    back to the window that had it."""
    hwnd = find_fl_window()
    if not hwnd:
        return False
    previous = user32.GetForegroundWindow()
    try:
        if not _force_foreground(hwnd):
            return False
        seq = [_key(vk, False) for vk in vks] + [_key(vk, True) for vk in reversed(vks)]
        arr = (INPUT * len(seq))(*seq)
        sent = user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))
        time.sleep(0.15)
        return sent == len(seq)
    finally:
        if previous and previous != hwnd:
            _force_foreground(previous)


def run_last_pianoroll_script() -> bool:
    """Press Ctrl+Alt+Y in FL Studio and restore the previous focus."""
    hwnd = find_fl_window()
    if not hwnd:
        return False
    previous = user32.GetForegroundWindow()
    try:
        if not _force_foreground(hwnd):
            return False
        seq = [_key(VK_CONTROL, False), _key(VK_MENU, False), _key(VK_Y, False),
               _key(VK_Y, True), _key(VK_MENU, True), _key(VK_CONTROL, True)]
        arr = (INPUT * len(seq))(*seq)
        sent = user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))
        time.sleep(0.15)
        return sent == len(seq)
    finally:
        if previous and previous != hwnd:
            _force_foreground(previous)
