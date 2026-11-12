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


class DaemonTransport:
    """Talks to FL through flowstate-port, which owns the 'FLowstate' virtual
    MIDI port (FL's replies reach only FLowstate, never FL's own input)."""

    def __init__(self, host: str = "127.0.0.1", port: int | None = None):
        import socket

        from .daemon import HELLO_LINE, PORT, PORT_NAME

        self.port_name = f"{PORT_NAME} (flowstate-port)"
        self.on_message: Callable[[bytes], None] = lambda m: None
        self._sock = socket.create_connection((host, port or PORT), timeout=1.0)
        self._sock.sendall(HELLO_LINE)
        self._file = self._sock.makefile("rb")
        if self._file.readline() != HELLO_LINE:
            self._sock.close()
            raise OSError("not a flowstate-port relay")
        self._sock.settimeout(None)
        self._lock = threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        try:
            for line in self._file:
                try:
                    self.on_message(bytes.fromhex(line.strip().decode("ascii")))
                except ValueError:
                    continue
        except OSError:
            pass

    def send(self, msg: bytes) -> None:
        with self._lock:
            self._sock.sendall(bytes(msg).hex().encode() + b"\n")

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass


def start_daemon() -> None:
    """Start flowstate-port in the background (no window). It should keep
    running for as long as FL Studio does: FL does not reliably re-attach to
    the port if it disappears and comes back."""
    import subprocess
    import sys

    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")
    flags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
    subprocess.Popen([str(pyw if pyw.exists() else exe), "-m", "flowstate.daemon"],
                     creationflags=flags, close_fds=True)


def default_transport():
    """flowstate-port if it is already running, else the loopMIDI port.

    The MCP server does not start flowstate-port itself: a port that appears
    and disappears with Claude sessions confuses FL. Users who want it run
    `flowstate-setup --autostart` so it starts at login, before FL."""
    if os.environ.get("FLOWSTATE_NO_DAEMON") != "1":
        try:
            return DaemonTransport()
        except OSError:
            pass
    return MidiTransport()


class FLClient:
    def __init__(self, transport_factory: Callable[[], Any] = default_transport,
                 timeout: float = 10.0):
        import random

        self._factory = transport_factory
        self.timeout = timeout
        self._transport = None
        # several MCP servers may share flowstate-port: start ids apart
        self._ids = itertools.count(random.randint(1, 12000))
        self._lock = threading.Lock()
        self._inbox = protocol.Assembler(protocol.DIR_RESPONSE)
        self._waiting: dict[int, list] = {}

    def _ensure(self):
        if self._transport is None:
            t = self._factory()
            t.on_message = self._on_message
            self._transport = t
            if isinstance(t, DaemonTransport) and not self._probe():
                # FL is not listening on the FLowstate port (e.g. FL started
                # before the port existed): use the loopMIDI port instead.
                t.close()
                t = MidiTransport()
                t.on_message = self._on_message
                self._transport = t
        return self._transport

    def _probe(self, timeout: float = 3.0) -> bool:
        msg_id = next(self._ids) & protocol.MAX_ID
        event = threading.Event()
        self._waiting[msg_id] = [event]
        try:
            for chunk in protocol.encode(protocol.DIR_REQUEST, msg_id,
                                         {"method": "ping", "params": {}}):
                self._transport.send(chunk)
            return event.wait(timeout)
        finally:
            self._waiting.pop(msg_id, None)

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
                    # Pick the transport again next time (FL may have been
                    # restarted, or flowstate-port may have come up).
                    if self._factory is default_transport:
                        self.close()
                    raise FLBridgeError(NOT_RUNNING_HELP.format(port=port))
                resp = self._waiting[msg_id][1]
            finally:
                self._waiting.pop(msg_id, None)
        if "error" in resp:
            raise FLBridgeError(resp["error"].get("message", "unknown error"))
        return resp.get("result")
