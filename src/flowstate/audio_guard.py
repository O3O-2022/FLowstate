"""Headphones-only guard: refuse to make sound when FL would play on speakers.

Enabled with FLOWSTATE_HEADPHONES_ONLY=1 (set in the MCP server config). It reads
which Windows endpoint "FL Studio ASIO" outputs to and refuses playback when
that endpoint is a speaker, or when FL follows the Windows default device
and that default is a speaker.
"""

from __future__ import annotations

import os
import winreg

ASIO_KEY = r"Software\Image-Line\ASIO"
RENDER = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
NAME_PROP = "{a45c254e-df1c-4efd-8020-67d146a850e0},2"
IFACE_PROP = "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"
FL_AUDIO_KEY = r"Software\Image-Line\FL Studio 26\Devices\Audio output"
SPEAKER_WORDS = ("speaker", "스피커", "realtek", "hdmi", "nvidia", "display", "monitor")


def enabled() -> bool:
    return os.environ.get("FLOWSTATE_HEADPHONES_ONLY", "").lower() in ("1", "true", "yes")


def _read(root, path, name):
    try:
        with winreg.OpenKey(root, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def endpoint_name(endpoint_id: str) -> str | None:
    guid = endpoint_id.rsplit(".", 1)[-1]
    props = RENDER + "\\" + guid + "\\Properties"
    name = _read(winreg.HKEY_LOCAL_MACHINE, props, NAME_PROP)
    iface = _read(winreg.HKEY_LOCAL_MACHINE, props, IFACE_PROP)
    if name is None:
        return None
    return f"{name} ({iface})" if iface else name


def fl_output() -> str:
    """Human readable description of where FL Studio's audio goes."""
    device = _read(winreg.HKEY_CURRENT_USER, FL_AUDIO_KEY, "Device name") or ""
    if "FL Studio ASIO" not in device:
        return f"driver '{device.lstrip('0123456789')}'"
    ep = _read(winreg.HKEY_CURRENT_USER, ASIO_KEY, "outputEndPoint") or ""
    if not ep:
        return "Windows default device"
    state = _read(winreg.HKEY_LOCAL_MACHINE, RENDER + "\\" + ep.rsplit(".", 1)[-1],
                  "DeviceState")
    if state != 1:  # DEVICE_STATE_ACTIVE; disconnected headphones -> FL may fall back
        return f"unknown endpoint {ep} (not connected)"
    return endpoint_name(ep) or f"unknown endpoint {ep}"


def check() -> str | None:
    """Return a refusal message, or None when playing is allowed."""
    if not enabled():
        return None
    out = fl_output()
    low = out.lower()
    if out == "Windows default device" or any(w in low for w in SPEAKER_WORDS) \
            or low.startswith("driver") or low.startswith("unknown"):
        return (f"Headphones-only mode: FL Studio outputs to {out}, which may be a "
                "speaker. Set FL Studio ASIO's output to headphones first.")
    return None
