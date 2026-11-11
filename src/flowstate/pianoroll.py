"""Piano roll bridge.

FL's MIDI scripting API cannot write piano roll notes, and FL's Python
sandbox blocks sockets, files, pipes, shared memory and ctypes (verified on
FL Studio 2026). So for every job the MCP server regenerates the 'FLowstate'
piano roll script with the job embedded, then presses Ctrl+Alt+Y (run last
script). Success is checked by watching for FL's script error dialog.

FL gives no way to read piano roll notes back, so the server remembers what
it wrote per channel and pattern.
"""

from __future__ import annotations

import ctypes
import time
import uuid
from ctypes import wintypes
from pathlib import Path

from .client import _fl_script_dir

SCRIPT_NAME = "FLowstate.pyscript"

# (channel, pattern) -> notes Claude wrote there
written: dict[tuple[int, int], list[dict]] = {}


def pianoroll_dir() -> Path:
    from .install import hardware_dir
    d = hardware_dir().parent / "Piano roll scripts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def render_script(job: dict) -> str:
    template = (_fl_script_dir() / "pianoroll" / "template.pyscript").read_text(encoding="utf-8")
    # repr() of plain dict/list/str/int/float/bool is a valid Python literal.
    return template.replace("__JOB__", repr(job))


def install_scripts(directory: Path | None = None) -> list[Path]:
    """Write the script with an empty job so it shows up in FL's menu."""
    directory = directory or pianoroll_dir()
    path = directory / SCRIPT_NAME
    path.write_text(render_script({"id": "install", "mode": "add", "notes": []}),
                    encoding="utf-8")
    return [path]


def clean_notes(notes: list[dict]) -> list[dict]:
    clean = []
    for n in notes:
        if not 0 <= int(n["pitch"]) <= 127:
            raise ValueError(f"pitch out of range: {n['pitch']}")
        if n["length"] <= 0 or n["start"] < 0:
            raise ValueError("start must be >= 0 and length > 0")
        d = {"pitch": int(n["pitch"]), "start": float(n["start"]),
             "length": float(n["length"]), "velocity": int(n.get("velocity", 100))}
        for k in ("pan", "release"):
            if k in n:
                d[k] = float(n[k])
        for k in ("color", "fine_pitch"):
            if k in n:
                d[k] = int(n[k])
        for k in ("slide", "porta"):
            if n.get(k):
                d[k] = True
        clean.append(d)
    return clean


def write_job(notes: list[dict], mode: str = "replace", markers: list[dict] | None = None,
              range_beats: tuple[float, float] | None = None,
              directory: Path | None = None) -> str:
    if mode not in ("replace", "add", "replace_range"):
        raise ValueError("mode must be replace, add or replace_range")
    job_id = uuid.uuid4().hex[:12]
    job = {"id": job_id, "mode": mode, "notes": clean_notes(notes),
           "markers": [{"start": float(m["start"]), "name": str(m.get("name", ""))}
                       for m in (markers or [])]}
    if range_beats:
        job["range"] = [float(range_beats[0]), float(range_beats[1])]
    path = (directory or pianoroll_dir()) / SCRIPT_NAME
    tmp = path.with_suffix(".tmp")
    tmp.write_text(render_script(job), encoding="utf-8")
    tmp.replace(path)
    return job_id


def remember(channel: int, pattern: int, notes: list[dict], mode: str,
             range_beats: tuple[float, float] | None = None) -> list[dict]:
    key = (channel, pattern)
    old = written.get(key, [])
    if mode == "replace":
        new = list(notes)
    elif mode == "replace_range" and range_beats:
        a, b = range_beats
        new = [n for n in old if not a <= n["start"] < b] + list(notes)
    else:
        new = old + list(notes)
    written[key] = sorted(new, key=lambda n: (n["start"], n["pitch"]))
    return written[key]


# ------------------------------------------------------------ error check
_user32 = ctypes.WinDLL("user32")
_user32.FindWindowW.restype = wintypes.HWND
_user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                 wintypes.LPARAM]


def fl_error_dialog() -> int | None:
    """FL shows script errors in a 'Python message' window."""
    h = _user32.FindWindowW("TMsgForm", "Python message")
    return h if h and _user32.IsWindowVisible(h) else None


def wait_for_error(seconds: float = 0.8) -> bool:
    """True if FL showed a script error dialog within `seconds`; closes it."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        h = fl_error_dialog()
        if h:
            _user32.PostMessageW(h, 0x0010, 0, 0)  # WM_CLOSE
            return True
        time.sleep(0.05)
    return False
