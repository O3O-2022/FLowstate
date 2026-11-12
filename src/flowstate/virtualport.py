"""A MIDI port owned by FLowstate, through the teVirtualMIDI driver that
loopMIDI installs.

Unlike a loopMIDI loopback port, a teVirtualMIDI port is point-to-point:
what FLowstate sends appears as input to other apps (FL), and what FL sends
to the port reaches only FLowstate's callback. FL therefore never hears its
own replies. The port exists while this process holds it open.
"""

from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes
from typing import Callable

TE_VM_FLAGS_PARSE_RX = 1
TE_VM_FLAGS_PARSE_TX = 2
TE_VM_FLAGS_INSTANTIATE_BOTH = 12
MAX_SYSEX = 65535

_CALLBACK = ctypes.WINFUNCTYPE(None, ctypes.c_void_p, ctypes.POINTER(ctypes.c_ubyte),
                               wintypes.DWORD, ctypes.c_size_t)


def _load():
    try:
        dll = ctypes.WinDLL("teVirtualMIDI64.dll")
    except OSError:
        return None
    dll.virtualMIDICreatePortEx2.restype = ctypes.c_void_p
    dll.virtualMIDICreatePortEx2.argtypes = [wintypes.LPCWSTR, _CALLBACK, ctypes.c_size_t,
                                            wintypes.DWORD, wintypes.DWORD]
    dll.virtualMIDISendData.restype = wintypes.BOOL
    dll.virtualMIDISendData.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ubyte),
                                        wintypes.DWORD]
    dll.virtualMIDIClosePort.restype = None
    dll.virtualMIDIClosePort.argtypes = [ctypes.c_void_p]
    return dll


_dll = _load()


def available() -> bool:
    return _dll is not None


class VirtualPort:
    """Create and own the port `name`. Raises OSError if it cannot (driver
    missing, or another process already owns a port with that name)."""

    def __init__(self, name: str):
        if _dll is None:
            raise OSError("teVirtualMIDI driver not found (install loopMIDI)")
        self.port_name = name
        self.on_message: Callable[[bytes], None] = lambda m: None
        self._lock = threading.Lock()

        def cb(_port, data, length, _inst):
            if data and length:
                self.on_message(bytes(data[:length]))

        self._cb = _CALLBACK(cb)  # keep a reference: the driver calls it later
        self._port = _dll.virtualMIDICreatePortEx2(
            name, self._cb, 0, MAX_SYSEX,
            TE_VM_FLAGS_PARSE_RX | TE_VM_FLAGS_PARSE_TX | TE_VM_FLAGS_INSTANTIATE_BOTH)
        if not self._port:
            err = ctypes.get_last_error() or ctypes.GetLastError()
            raise OSError(f"could not create virtual MIDI port '{name}' (error {err})")

    def send(self, msg: bytes) -> None:
        buf = (ctypes.c_ubyte * len(msg)).from_buffer_copy(bytes(msg))
        with self._lock:
            if not _dll.virtualMIDISendData(self._port, buf, len(msg)):
                raise OSError("virtual MIDI send failed")

    def close(self) -> None:
        if self._port:
            _dll.virtualMIDIClosePort(self._port)
            self._port = None
