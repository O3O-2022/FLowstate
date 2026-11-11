"""Start a new song from one of FL Studio's bundled genre templates.

FL's scripting API cannot add channels or load plugins, but FL ships genre
templates with instruments, effects and a routed mixer already set up.
Opening one gives a beginner a full band to work with.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

def _find_fl_dir() -> Path:
    env = os.environ.get("FLOWSTATE_FL_DIR")
    if env:
        return Path(env)
    base = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Image-Line"
    found = sorted(base.glob("FL Studio */FL64.exe"))
    return found[-1].parent if found else base / "FL Studio 2026"


FL_DIR = _find_fl_dir()
TEMPLATES = FL_DIR / "Data" / "Templates"

_user32 = ctypes.WinDLL("user32")
_user32.FindWindowW.restype = wintypes.HWND
_user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                 wintypes.LPARAM]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumChildWindows.argtypes = [wintypes.HWND, _ENUM, wintypes.LPARAM]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]

BM_CLICK, WM_CLOSE = 0x00F5, 0x0010


def list_templates() -> dict[str, Path]:
    """{'trap': Path(...), 'edm-house': ..., 'basic with limiter': ...}"""
    out = {}
    for p in sorted(TEMPLATES.rglob("*.flp")):
        out.setdefault(p.stem.lower(), p)
    return out


def find_template(name: str) -> Path:
    temps = list_templates()
    key = name.lower().strip()
    aliases = {"hiphop": "hiphop-trap", "hip hop": "hiphop-trap", "edm": "edm-house",
               "house": "edm-house", "dnb": "drum & bass", "drum and bass": "drum & bass",
               "lofi": "chillout", "lo-fi": "chillout", "ambient": "chillout-ambient",
               "empty": "basic with limiter", "blank": "basic with limiter"}
    key = aliases.get(key, key)
    if key in temps:
        return temps[key]
    matches = [k for k in temps if key in k]
    if len(matches) == 1:
        return temps[matches[0]]
    raise KeyError(f"no template '{name}'. Available: {', '.join(temps)}")


def _click_button(dialog: int, captions: tuple[str, ...]) -> bool:
    found = []

    @_ENUM
    def cb(hwnd, _):
        buf = ctypes.create_unicode_buffer(64)
        _user32.GetWindowTextW(hwnd, buf, 64)
        if buf.value.replace("&", "") in captions:
            found.append(hwnd)
            return False
        return True

    _user32.EnumChildWindows(dialog, cb, 0)
    if found:
        _user32.PostMessageW(found[0], BM_CLICK, 0, 0)
        return True
    return False


def open_project(path: Path, discard_changes: bool, answer_no=None,
                 timeout: float = 30.0) -> None:
    """Open an .flp in the running FL Studio (or start FL with it).

    answer_no() answers FL's "Save changes?" dialog with No (the bridge's
    ui.no); FL draws its own buttons, so Win32 clicks do not reach them.
    """
    subprocess.Popen([str(FL_DIR / "FL64.exe"), str(path)])
    end = time.monotonic() + timeout
    answered = False
    while time.monotonic() < end:
        confirm = _user32.FindWindowW("TMsgForm", "Confirm")
        if confirm and _user32.IsWindowVisible(confirm) and not answered:
            # "Save changes to ...?" Only reached when the caller allowed it.
            if not discard_changes or answer_no is None:
                raise RuntimeError("FL asks to save the current project")
            answer_no()
            answered = True
        title = ctypes.create_unicode_buffer(256)
        main = _user32.FindWindowW("TFruityLoopsMainForm", None)
        _user32.GetWindowTextW(main, title, 256)
        if path.stem.lower() in title.value.lower():
            close_info_popups(3.0)
            return
        time.sleep(0.2)
    raise RuntimeError("FL did not open the template in time")


STARTUP_DIALOGS = ("Cloud path warning",)


def dismiss_startup_dialogs() -> list[str]:
    """Close FL's informational startup dialogs that block scripts."""
    closed = []
    for title in STARTUP_DIALOGS:
        h = _user32.FindWindowW("TMsgForm", title)
        if h and _user32.IsWindowVisible(h):
            _user32.PostMessageW(h, WM_CLOSE, 0, 0)
            closed.append(title)
    return closed


def close_info_popups(seconds: float) -> None:
    """Templates pop up a 'Song info' window, sometimes after a delay."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        info = _user32.FindWindowW("TInfoForm", None)
        if info and _user32.IsWindowVisible(info):
            _user32.PostMessageW(info, WM_CLOSE, 0, 0)
        time.sleep(0.2)
