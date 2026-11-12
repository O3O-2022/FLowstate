"""flowstate-port (EXPERIMENTAL): keeps FLowstate's own MIDI port open and
relays it.

WARNING: if this process stops while FL Studio has the port open, FL Studio
crashes inside the Windows MIDI driver (wdmaud2.drv, verified twice on FL
2026). It must outlive FL: start it at login (`flowstate-setup --autostart`)
and never end it while FL runs. The default transport is the loopMIDI port.

It owns a teVirtualMIDI port named "FLowstate" (point-to-point: FL's replies
reach only this process, never FL's own input) and relays SysEx between that
port and FLowstate MCP servers over 127.0.0.1. Started at Windows login by
flowstate-setup so the port exists before FL Studio starts.

Wire format on the socket: one hex-encoded SysEx message per line. The first
line from a client must be HELLO_LINE; anything else (e.g. an HTTP request
from a web page) closes the connection. Messages from FL are sent to every
connected client; clients pick their replies by message id.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

HOST = "127.0.0.1"
PORT = int(os.environ.get("FLOWSTATE_DAEMON_PORT", "47011"))
PORT_NAME = os.environ.get("FLOWSTATE_VIRTUAL_PORT", "FLowstate")
HELLO_LINE = b"FLOWSTATE-HELLO 1\n"
MAX_LINE = 1 << 20


class Relay:
    def __init__(self, port=None, port_name: str = PORT_NAME):
        self.loop = asyncio.get_running_loop()
        self.clients: set[asyncio.StreamWriter] = set()
        if port is None:
            from .virtualport import VirtualPort
            port = VirtualPort(port_name)
        self.port = port
        self.port.on_message = self._from_fl  # called on a driver thread

    def _from_fl(self, msg: bytes) -> None:
        line = msg.hex().encode() + b"\n"
        self.loop.call_soon_threadsafe(self._broadcast, line)

    def _broadcast(self, line: bytes) -> None:
        for w in list(self.clients):
            try:
                w.write(line)
            except Exception:  # noqa: BLE001 - client went away
                self.clients.discard(w)

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            hello = await asyncio.wait_for(reader.readline(), timeout=5)
            if hello != HELLO_LINE:
                return
            writer.write(HELLO_LINE)
            self.clients.add(writer)
            while True:
                line = await reader.readline()
                if not line or len(line) > MAX_LINE:
                    return
                try:
                    msg = bytes.fromhex(line.strip().decode("ascii"))
                except ValueError:
                    return
                if msg[:1] == b"\xf0" and msg[-1:] == b"\xf7":
                    self.port.send(msg)
        except (asyncio.TimeoutError, ConnectionError, OSError):
            pass
        finally:
            self.clients.discard(writer)
            writer.close()


async def serve(host: str, port: int, idle: float) -> None:
    # Take the socket first: if another flowstate-port already runs, stop
    # before creating a second MIDI port with the same name.
    holder: dict = {}

    async def handle(r, w):
        await holder["relay"].handle(r, w)

    server = await asyncio.start_server(handle, host, port)
    relay = holder["relay"] = Relay()
    print(f"flowstate-port: MIDI port '{PORT_NAME}' open, relaying on {host}:{port}",
          flush=True)
    async with server:
        if idle <= 0:
            await server.serve_forever()
            return
        await server.start_serving()
        quiet = 0.0
        while quiet < idle:  # exit after `idle` seconds with no client
            await asyncio.sleep(5)
            quiet = 0.0 if relay.clients else quiet + 5
        relay.port.close()


def main() -> None:
    ap = argparse.ArgumentParser(prog="flowstate-port", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--idle", type=float, default=0,
                    help="exit after this many seconds without clients (0 = never, the "
                         "default: FL does not re-attach reliably to a port that comes back)")
    args = ap.parse_args()
    try:
        asyncio.run(serve(HOST, args.port, args.idle))
    except OSError as e:
        # Another flowstate-port already runs (socket or MIDI port taken).
        print(f"flowstate-port: {e}", file=sys.stderr, flush=True)
        os._exit(1)  # the MIDI driver's thread would keep a plain exit alive
    except KeyboardInterrupt:
        pass
    os._exit(0)


if __name__ == "__main__":
    main()
