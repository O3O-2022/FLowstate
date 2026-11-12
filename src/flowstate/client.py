"""Client that talks to the bridge script inside FL Studio over MIDI SysEx."""

from __future__ import annotations

import importlib.util
import itertools
import os
import threading
from pathlib import Path
from typing import Any, Callable

# FL sends a script's MIDI output to the output port with the same name as the
# script's input (verified on FL 2026), so replies come back on the same
# loopMIDI port the requests go to. A port owned by a FLowstate process
# (teVirtualMIDI) would avoid FL hearing its own replies; see ROADMAP.
TO_FL = os.environ.get("FLOWSTATE_MIDI_TO_FL", "FLowstate In")
FROM_FL = os.environ.get("FLOWSTATE_MIDI_FROM_FL", TO_FL)
LEGACY_PORT = os.environ.get("FLOWSTATE_MIDI_PORT", "loopMIDI")  # single-port setups
PORT_NAME = f"{TO_FL} / {FROM_FL}"
NOT_RUNNING_HELP = (
    "FL Studio did not answer. Make sure FL Studio and loopMIDI are open. "
    "If it keeps failing, close FL Studio and run `flowstate-setup` again "
    "(it creates the '{port}' MIDI ports and sets FL's MIDI settings)."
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


def pick_ports(outputs: list[str], inputs: list[str]) -> tuple[int, int, str]:
    """(output index to send on, input index to listen on, label).

    Prefers the two-port setup; falls back to one shared legacy port.
    """
    def find(ports, name):
        return next((i for i, p in enumerate(ports) if name.lower() in p.lower()), None)

    o, i = find(outputs, TO_FL), find(inputs, FROM_FL)
    if o is not None and i is not None:
        return o, i, PORT_NAME
    o, i = find(outputs, LEGACY_PORT), find(inputs, LEGACY_PORT)
    if o is not None and i is not None:
        return o, i, LEGACY_PORT
    raise FLBridgeError(
        f"MIDI ports '{TO_FL}' and '{FROM_FL}' not found. Start loopMIDI, or close "
        f"FL Studio and run `flowstate-setup` to create them (outputs: "
        f"{', '.join(outputs) or 'none'}; inputs: {', '.join(inputs) or 'none'}).")


class MidiTransport:
    """Sends SysEx to FL on one virtual MIDI port and listens on another."""

    def __init__(self):
        import rtmidi

        self._out = rtmidi.MidiOut()
        self._in = rtmidi.MidiIn()
        self._in.ignore_types(sysex=False, timing=True, active_sense=True)
        o, i, self.port_name = pick_ports(self._out.get_ports(), self._in.get_ports())
        self._out.open_port(o)
        self._in.open_port(i)
        self.on_message: Callable[[bytes], None] = lambda m: None
        self._in.set_callback(lambda ev, _data: self.on_message(bytes(ev[0])))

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
