import asyncio
import socket
import threading
import time

import pytest

from flowstate import daemon
from flowstate.client import DaemonTransport


class FakePort:
    def __init__(self):
        self.sent = []
        self.on_message = None

    def send(self, msg):
        self.sent.append(bytes(msg))


@pytest.fixture
def relay():
    fake = FakePort()
    holder = {}
    ready = threading.Event()

    def run():
        async def main():
            holder["relay"] = daemon.Relay(port=fake)
            server = await asyncio.start_server(holder["relay"].handle, "127.0.0.1", 0)
            holder["port"] = server.sockets[0].getsockname()[1]
            holder["loop"] = asyncio.get_running_loop()
            ready.set()
            async with server:
                await server.serve_forever()
        try:
            asyncio.run(main())
        except (asyncio.CancelledError, RuntimeError):
            pass

    t = threading.Thread(target=run, daemon=True)
    t.start()
    ready.wait(5)
    yield fake, holder
    holder["loop"].call_soon_threadsafe(holder["loop"].stop)


def test_relay_both_directions(relay):
    fake, holder = relay
    t = DaemonTransport(port=holder["port"])
    got = []
    t.on_message = got.append
    t.send(b"\xf0\x7d\x01\xf7")
    time.sleep(0.2)
    assert fake.sent == [b"\xf0\x7d\x01\xf7"]
    fake.on_message(b"\xf0\x7d\x02\xf7")      # FL answers on the virtual port
    time.sleep(0.2)
    assert got == [b"\xf0\x7d\x02\xf7"]
    t.close()


def test_non_sysex_and_http_are_rejected(relay):
    fake, holder = relay
    s = socket.create_connection(("127.0.0.1", holder["port"]), timeout=2)
    s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
    assert s.recv(100) == b""                  # closed without a reply
    s.close()
    t = DaemonTransport(port=holder["port"])
    t.send(b"\x90\x3c\x40")                    # a note, not SysEx: ignored
    time.sleep(0.2)
    assert fake.sent == []
    t.close()
