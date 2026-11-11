"""Client that talks to the bridge script inside FL Studio over MIDI SysEx."""

from __future__ import annotations

import importlib.util
import itertools
import os
import threading
from pathlib import Path
from typing import Any, Callable

PORT_NAME = os.environ.get("FLOWSTATE_MIDI_PORT", "loopMIDI")
NOT_RUNNING_HELP = (
    "FL Studio did not answer. Make sure FL Studio is open and, in Options > "
    "MIDI settings, the '{port}' input uses Controller type 'FLowstate' and "
    "the '{port}' output has the same Port number as that input (run "
    "`flowstate-setup` with FL closed to set this up)."
)


class FLBridgeError(RuntimeError):
    """FL Studio returned an error, or the bridge could not be reached."""


def _fl_script_dir() -> Path:
    here = Path(__file__).resolve().parent
    for cand in (here / "fl_script", here.parents[1] / "fl_script"):
        if (cand / "flmcp_protocol.py").exists():
            return cand
    raise FileNotFoundError("fl_script folder not found next to the package")


def _load_protocol():
    path = _fl_script_dir() / "flmcp_protocol.py"
    spec = importlib.util.spec_from_file_location("flmcp_protocol", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


protocol = _load_protocol()


class MidiTransport:
    """Sends SysEx to, and receives SysEx from, one virtual MIDI port."""

    def __init__(self, port_name: str = PORT_NAME):
        import rtmidi

        self.port_name = port_name
        self._out = rtmidi.MidiOut()
        self._in = rtmidi.MidiIn()
        self._in.ignore_types(sysex=False, timing=True, active_sense=True)
        self._out.open_port(self._find(self._out.get_ports(), "output"))
        self._in.open_port(self._find(self._in.get_ports(), "input"))
        self.on_message: Callable[[bytes], None] = lambda m: None
        self._in.set_callback(lambda ev, _data: self.on_message(bytes(ev[0])))

    def _find(self, ports: list[str], kind: str) -> int:
        for i, name in enumerate(ports):
            if self.port_name.lower() in name.lower():
                return i
        raise FLBridgeError(
            f"No MIDI {kind} named like '{self.port_name}'. Start loopMIDI and "
            f"create a port (available: {', '.join(ports) or 'none'}).")

    def send(self, msg: bytes) -> None:
        self._out.send_message(list(msg))

    def close(self) -> None:
        self._in.close_port()
        self._out.close_port()


class FLClient:
    def __init__(self, transport_factory: Callable[[], Any] = MidiTransport,
                 timeout: float = 10.0):
        self._factory = transport_factory
        self.timeout = timeout
        self._transport = None
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self._inbox = protocol.Assembler(protocol.DIR_RESPONSE)
        self._waiting: dict[int, list] = {}

    def _ensure(self):
        if self._transport is None:
            t = self._factory()
            t.on_message = self._on_message
            self._transport = t
        return self._transport

    def _on_message(self, msg: bytes) -> None:
        try:
            done = self._inbox.feed(msg)
        except ValueError:
            return
        if done is None:
            return
        msg_id, resp = done
        slot = self._waiting.get(msg_id)
        if slot is not None:
            slot.append(resp)
            slot[0].set()

    def close(self) -> None:
        if self._transport is not None:
            self._transport.close()
            self._transport = None

    def call(self, method: str, **params: Any) -> Any:
        with self._lock:
            t = self._ensure()
            msg_id = next(self._ids) & protocol.MAX_ID
            event = threading.Event()
            self._waiting[msg_id] = [event]
            try:
                for chunk in protocol.encode(protocol.DIR_REQUEST, msg_id,
                                             {"method": method, "params": params}):
                    t.send(chunk)
                if not event.wait(self.timeout):
                    port = getattr(t, "port_name", PORT_NAME)
                    raise FLBridgeError(NOT_RUNNING_HELP.format(port=port))
                resp = self._waiting[msg_id][1]
            finally:
                self._waiting.pop(msg_id, None)
        if "error" in resp:
            raise FLBridgeError(resp["error"].get("message", "unknown error"))
        return resp.get("result")
