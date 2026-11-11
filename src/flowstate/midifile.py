"""Minimal Standard MIDI File (type 1) writer, no dependencies.

Drag the result into FL Studio's channel rack or piano roll.
"""

from __future__ import annotations

import struct
from pathlib import Path

PPQ = 480


def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _track(events: list[tuple[int, bytes]]) -> bytes:
    events.sort(key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80))  # note-offs first
    data, last = b"", 0
    for tick, msg in events:
        data += _vlq(tick - last) + msg
        last = tick
    data += b"\x00\xFF\x2F\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + data


def write_midi(path: str | Path, tracks: dict[str, list[dict]], bpm: float = 120,
               numerator: int = 4, denominator: int = 4) -> Path:
    """tracks: {"Chords": [note dicts], ...}; times in beats."""
    path = Path(path)
    tempo = int(round(60_000_000 / bpm))
    dd = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4}[denominator]
    meta = [(0, b"\xFF\x51\x03" + tempo.to_bytes(3, "big")),
            (0, bytes([0xFF, 0x58, 0x04, numerator, dd, 24, 8]))]
    chunks = [_track(meta)]
    for ch_index, (name, notes) in enumerate(tracks.items()):
        channel = 9 if name.lower().startswith("drum") else ch_index % 9
        enc = name.encode("utf-8")[:120]
        ev = [(0, b"\xFF\x03" + _vlq(len(enc)) + enc)]
        for n in notes:
            on = int(round(n["start"] * PPQ))
            off = max(on + 1, int(round((n["start"] + n["length"]) * PPQ)))
            pitch = max(0, min(127, int(n["pitch"])))
            vel = max(1, min(127, int(n.get("velocity", 100))))
            ev.append((on, bytes([0x90 | channel, pitch, vel])))
            ev.append((off, bytes([0x80 | channel, pitch, 0])))
        chunks.append(_track(ev))
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + b"".join(chunks))
    return path
