import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fl_script"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_fl  # noqa: E402

STATE = fake_fl.install()

import flmcp_bridge  # noqa: E402
import flmcp_protocol as protocol  # noqa: E402
from flowstate.client import FLBridgeError, FLClient  # noqa: E402


class LoopbackPort:
    """Imitates a single loopMIDI port: every message reaches every listener,
    including the sender (FL hears its own responses, the client its own
    requests)."""

    def __init__(self, bridge):
        self.bridge = bridge
        self.on_message = lambda m: None
        self.port_name = "fake"
        self.sent_by_fl = []
        bridge.send = self._from_fl

    def _deliver(self, msg):
        self.bridge.on_sysex(msg)
        self.on_message(msg)

    def _from_fl(self, msg):
        assert len(msg) <= 1000, "SysEx chunk too large for WinMM buffers"
        self.sent_by_fl.append(msg)
        self._deliver(msg)

    def send(self, msg):  # client -> port
        self._deliver(msg)

    def close(self):
        pass


@pytest.fixture
def port():
    b = flmcp_bridge.Bridge()
    p = LoopbackPort(b)
    b.start()
    return p


@pytest.fixture
def client(port):
    return FLClient(transport_factory=lambda: port, timeout=1)


def test_protocol_roundtrip_multichunk():
    obj = {"text": "한글 ✓ " * 2000}
    msgs = protocol.encode(protocol.DIR_RESPONSE, 77, obj)
    assert len(msgs) > 1
    assert all(m[0] == 0xF0 and m[-1] == 0xF7 for m in msgs)
    assert all(b < 0x80 for m in msgs for b in m[1:-1])
    asm = protocol.Assembler(protocol.DIR_RESPONSE)
    results = [asm.feed(m) for m in msgs]
    assert results[:-1] == [None] * (len(msgs) - 1)
    assert results[-1] == (77, obj)


def test_foreign_sysex_ignored(port):
    assert port.bridge.on_sysex(bytes([0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7])) is False


def test_ping(client):
    r = client.call("ping")
    assert r["pong"] and r["fl_version"] == "26.1.7"


def test_tempo_roundtrip(client):
    assert client.call("tempo.set", bpm=92.5)["bpm"] == 92.5
    assert client.call("tempo.get")["bpm"] == 92.5
    with pytest.raises(FLBridgeError, match="bpm"):
        client.call("tempo.set", bpm=1000)


def test_channels_and_steps(client):
    chans = client.call("channels.list")
    assert [c["name"] for c in chans][1] == "Snare"
    r = client.call("channels.set", index=0, name="808 Kick", muted=True, color="#FF0000")
    assert r["name"] == "808 Kick" and r["muted"] and r["color"] == "#FF0000"
    steps = [i % 4 == 0 for i in range(16)]
    assert client.call("channels.set_steps", index=0, steps=steps) == steps
    with pytest.raises(FLBridgeError, match="out of range"):
        client.call("channels.set", index=9, name="x")


def test_mixer_hides_default_tracks(client):
    names = [t["name"] for t in client.call("mixer.list")]
    assert names == ["Master", "Drums"]
    assert len(client.call("mixer.list", include_unnamed=True)) == 3
    assert client.call("mixer.set", index=1, solo=True)["solo"] is True


def test_snapshot_and_generic_api(client):
    snap = client.call("project.snapshot")
    assert set(snap) == {"transport", "channels", "mixer", "patterns"}
    assert client.call("api.call", module="mixer", function="getTrackPeaks",
                       args=[0, 0]) == 0.5
    with pytest.raises(FLBridgeError, match="unknown module"):
        client.call("api.call", module="os", function="system", args=["calc"])
    with pytest.raises(FLBridgeError, match="private"):
        client.call("api.call", module="mixer", function="__class__")


def test_large_response_is_chunked(client, port):
    port.sent_by_fl.clear()
    client.call("api.list", module="mixer")
    client.call("ui.hint", text="x" * 5000)
    assert all(len(m) <= 1000 for m in port.sent_by_fl)


def test_timeout_when_fl_silent():
    class Silent:
        port_name = "loopMIDI Port"
        on_message = None

        def send(self, msg):
            pass

        def close(self):
            pass

    c = FLClient(transport_factory=Silent, timeout=0.2)
    with pytest.raises(FLBridgeError, match="did not answer"):
        c.call("ping")
