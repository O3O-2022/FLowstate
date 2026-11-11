"""SysEx framing shared by the FL Studio bridge and the MCP client.

FL Studio's MIDI scripting sandbox blocks sockets and file writes, so JSON
messages travel as MIDI System Exclusive messages over a virtual MIDI port
(loopMIDI). A message is base64 encoded (7-bit safe) and split into chunks:

  F0 7D 46 4D <dir> <id:2> <index:2> <count:2> <base64 chunk> F7

7D is the MIDI "non-commercial" manufacturer ID, 46 4D is "FM". Two-byte
fields are 14-bit big endian (7 bits per byte). dir is DIR_REQUEST for
client -> FL and DIR_RESPONSE for FL -> client. With a single loopback port
both sides also hear their own messages, which the dir byte filters out.

This file must stay compatible with Python 3.10+ and has no dependencies.
"""

import base64
import json

HEADER = bytes([0xF0, 0x7D, 0x46, 0x4D])
DIR_REQUEST = 0x01
DIR_RESPONSE = 0x02
# Windows MME input buffers in rtmidi are ~1 KB; keep each message below it.
CHUNK = 900
MAX_ID = 0x3FFF


def _u14(n):
    return bytes([(n >> 7) & 0x7F, n & 0x7F])


def _r14(b, i):
    return (b[i] << 7) | b[i + 1]


def encode(direction, msg_id, obj):
    """Return the list of SysEx messages (bytes) carrying obj as JSON."""
    data = base64.b64encode(
        json.dumps(obj, separators=(",", ":"), default=str).encode("utf-8"))
    chunks = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)] or [b""]
    if len(chunks) > MAX_ID:
        raise ValueError("message too large")
    head = HEADER + bytes([direction]) + _u14(msg_id & MAX_ID)
    return [head + _u14(i) + _u14(len(chunks)) + c + b"\xF7"
            for i, c in enumerate(chunks)]


def parse(msg):
    """Return (direction, id, index, count, chunk) or None if not ours."""
    msg = bytes(msg)
    if len(msg) < 12 or not msg.startswith(HEADER) or msg[-1] != 0xF7:
        return None
    return msg[4], _r14(msg, 5), _r14(msg, 7), _r14(msg, 9), msg[11:-1]


class Assembler:
    """Collects chunks of one direction and yields complete JSON objects."""

    def __init__(self, direction):
        self.direction = direction
        self.parts = {}

    def feed(self, msg):
        """Feed one SysEx message. Returns (id, obj) when a message completes,
        None otherwise. Raises ValueError on a corrupt message."""
        p = parse(msg)
        if p is None or p[0] != self.direction:
            return None
        _d, msg_id, index, count, chunk = p
        if count == 0 or index >= count:
            raise ValueError("bad chunk header")
        if index == 0:
            self.parts[msg_id] = [None] * count
        slots = self.parts.get(msg_id)
        if slots is None or len(slots) != count:
            return None  # missed the first chunk; drop
        slots[index] = chunk
        if any(s is None for s in slots):
            return None
        del self.parts[msg_id]
        raw = base64.b64decode(b"".join(slots))
        return msg_id, json.loads(raw.decode("utf-8"))
