"""Music theory engine: keys, chords, voice leading, bass lines, drum grooves.

Everything returns plain note dicts so the same output can go to the FL
piano roll bridge, the step sequencer or a .mid file:

    {"pitch": 60, "start": 0.0, "length": 1.0, "velocity": 100}

Times and lengths are in beats (quarter notes).
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic_minor": [0, 2, 3, 5, 7, 9, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
    "major_pentatonic": [0, 2, 4, 7, 9],
    "minor_pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
}

CHORD_QUALITIES = {
    "": [0, 4, 7], "maj": [0, 4, 7], "m": [0, 3, 7], "min": [0, 3, 7],
    "dim": [0, 3, 6], "aug": [0, 4, 8], "sus2": [0, 2, 7], "sus4": [0, 5, 7],
    "5": [0, 7], "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9],
    "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10],
    "mmaj7": [0, 3, 7, 11], "dim7": [0, 3, 6, 9], "m7b5": [0, 3, 6, 10],
    "9": [0, 4, 7, 10, 14], "maj9": [0, 4, 7, 11, 14], "m9": [0, 3, 7, 10, 14],
    "add9": [0, 4, 7, 14], "madd9": [0, 3, 7, 14], "11": [0, 4, 7, 10, 14, 17],
    "m11": [0, 3, 7, 10, 14, 17], "13": [0, 4, 7, 10, 14, 21],
    "7sus4": [0, 5, 7, 10],
}

ROMAN = {"I": 0, "II": 1, "III": 2, "IV": 3, "V": 4, "VI": 5, "VII": 6}


class TheoryError(ValueError):
    pass


def note_number(name: str) -> int:
    """'C4' -> 60, 'F#2' -> 42, 'Bb3' -> 58. Plain ints pass through."""
    if isinstance(name, int):
        return name
    m = re.fullmatch(r"([A-Ga-g])([#b]*)(-?\d+)?", str(name).strip())
    if not m:
        raise TheoryError(f"bad note name: {name!r}")
    letter, acc, octave = m.groups()
    pc = _PC[letter.upper()] + acc.count("#") - acc.count("b")
    return 12 * (int(octave if octave is not None else 4) + 1) + pc


def pitch_class(name: str) -> int:
    return note_number(re.sub(r"-?\d+$", "", str(name)) + "4") % 12


def note_name(n: int) -> str:
    return f"{NOTE_NAMES[n % 12]}{n // 12 - 1}"


@dataclass
class Key:
    tonic: int  # pitch class
    mode: str = "minor"

    @classmethod
    def parse(cls, text: str) -> "Key":
        """'A minor', 'F# dorian', 'Eb', 'C#m'."""
        parts = text.replace("_", " ").split()
        root = parts[0]
        mode = "major"
        if len(parts) > 1:
            mode = "_".join(parts[1:]).lower()
        elif root.endswith("m") and len(root) > 1:
            root, mode = root[:-1], "minor"
        mode = {"maj": "major", "min": "minor", "ionian": "major",
                "aeolian": "minor"}.get(mode, mode)
        if mode not in SCALES:
            raise TheoryError(f"unknown scale '{mode}'. Known: {', '.join(SCALES)}")
        return cls(pitch_class(root), mode)

    @property
    def scale(self) -> list[int]:
        return SCALES[self.mode]

    def pitch_classes(self) -> set[int]:
        return {(self.tonic + s) % 12 for s in self.scale}

    def degree_pitch(self, degree: int, octave: int = 4) -> int:
        """Scale degree (0-based, may exceed the scale length) to MIDI pitch."""
        n = len(self.scale)
        o, d = divmod(degree, n)
        return 12 * (octave + 1 + o) + self.tonic + self.scale[d]

    def snap(self, pitch: int) -> int:
        """Move a pitch to the nearest scale tone (ties go down)."""
        pcs = self.pitch_classes()
        for off in (0, -1, 1, -2, 2):
            if (pitch + off) % 12 in pcs:
                return pitch + off
        return pitch

    def __str__(self) -> str:
        return f"{NOTE_NAMES[self.tonic]} {self.mode}"


# ------------------------------------------------------------------ chords
@dataclass
class Chord:
    root: int        # pitch class
    intervals: list[int]
    bass: int | None = None  # slash-chord bass pitch class
    symbol: str = ""

    def pitch_classes(self) -> list[int]:
        return [(self.root + i) % 12 for i in self.intervals]


_SYMBOL = re.compile(r"([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$")


def parse_chord(text: str, key: Key | None = None) -> Chord:
    """Chord symbol ('Am7', 'F#m7b5', 'C/E') or roman numeral in a key
    ('vi', 'IV', 'V7', 'ii7', 'bVII')."""
    text = text.strip()
    m = _SYMBOL.fullmatch(text)
    if m:
        root, qual, bass = m.groups()
        q = qual.replace("min", "m").replace("M7", "maj7")
        if q not in CHORD_QUALITIES:
            raise TheoryError(f"unknown chord quality '{qual}' in '{text}'")
        return Chord(pitch_class(root), CHORD_QUALITIES[q],
                     pitch_class(bass) if bass else None, text)
    if key is None:
        raise TheoryError(f"'{text}' looks like a roman numeral; give a key")
    return _parse_roman(text, key)


_ROMAN_RE = re.compile(r"([b#]?)(VII|VI|V|IV|III|II|I|vii|vi|v|iv|iii|ii|i)(°|o|dim|\+|aug)?(.*)$")


def _parse_roman(text: str, key: Key) -> Chord:
    m = _ROMAN_RE.fullmatch(text)
    if not m:
        raise TheoryError(f"cannot read chord '{text}'")
    acc, numeral, special, ext = m.groups()
    degree = ROMAN[numeral.upper()]
    root = (key.tonic + key.scale[degree % len(key.scale)]
            + (1 if acc == "#" else -1 if acc == "b" else 0)) % 12
    if special in ("°", "o", "dim"):
        qual = "dim7" if ext == "7" else "m7b5" if ext == "ø7" else "dim"
        ext = ""
    elif special in ("+", "aug"):
        qual = "aug"
    elif numeral.isupper():
        qual = ""
    else:
        qual = "m"
    if ext:
        if ext in ("7", "9", "11", "13"):
            if numeral.isupper():
                # In a major key I7/IV7 are maj7 chords; V7 is dominant.
                diatonic = {(key.tonic + s) % 12 for s in key.scale}
                maj7 = (root + 11) % 12 in diatonic
                qual = ("maj" + ext) if maj7 and ext in ("7", "9") else ext
            else:
                qual = "m" + ext
        else:
            qual = qual + ext
    if qual not in CHORD_QUALITIES:
        raise TheoryError(f"unknown chord '{text}'")
    return Chord(root, CHORD_QUALITIES[qual], None, text)


def diatonic_chord(key: Key, degree: int, sevenths: bool = False) -> Chord:
    """Stack thirds on a scale degree (0-based) using only scale tones."""
    tones = [key.degree_pitch(degree + 2 * k, 0) for k in range(4 if sevenths else 3)]
    root = tones[0]
    intervals = [t - root for t in tones]
    return Chord(root % 12, intervals, None, f"deg{degree + 1}")


# --------------------------------------------------------------- voicing
def voice_progression(chords: list[Chord], low: int = 52, high: int = 76,
                      voices: int = 4, root_bass: bool = False) -> list[list[int]]:
    """Choose chord voicings with smooth voice leading.

    The first chord is voiced close around the middle of the range; every
    next chord picks, among all inversions in range, the one with the least
    total movement from the previous voicing.
    """
    result: list[list[int]] = []
    prev: list[int] | None = None
    for ch in chords:
        pcs = ch.pitch_classes()
        # Keep the most important tones when the chord has more notes than voices.
        if len(pcs) > voices:
            keep = [pcs[0], pcs[1]] + pcs[3:] + [pcs[2]]  # drop the 5th first
            pcs = keep[:voices]
        candidates = _voicings(pcs, low, high, voices, root_bass=root_bass)
        if not candidates:
            raise TheoryError("range too small for this chord")
        if prev is None:
            center = (low + high) / 2
            best = min(candidates, key=lambda v: abs(sum(v) / len(v) - center))
        else:
            best = min(candidates, key=lambda v: _movement(prev, v))
        result.append(best)
        prev = best
    return result


def _voicings(pcs: list[int], low: int, high: int, voices: int,
              max_span: int = 16, root_bass: bool = False) -> list[list[int]]:
    """All voicings in range that contain every chord tone (doubling allowed
    when there are more voices than tones), within max_span semitones, with
    the lowest two voices at least a minor third apart. Inversions are
    allowed unless root_bass (the bass line usually carries the root)."""
    from itertools import combinations

    pool = [p for p in range(low, high + 1) if p % 12 in pcs]
    need = set(pcs) if len(pcs) <= voices else set(pcs[:voices])
    out = []
    for combo in combinations(pool, voices):
        if combo[-1] - combo[0] > max_span:
            continue
        got = {p % 12 for p in combo}
        if not need <= got:
            continue
        if root_bass and combo[0] % 12 != pcs[0]:
            continue
        if combo[1] - combo[0] < 3:
            continue  # avoid muddy clusters in the low voices
        out.append(list(combo))
    return out


def _movement(a: list[int], b: list[int]) -> float:
    sa, sb = sorted(a), sorted(b)
    n = min(len(sa), len(sb))
    return sum(abs(x - y) for x, y in zip(sa[:n], sb[:n])) + 0.5 * abs(len(sa) - len(sb))


# --------------------------------------------------------------- patterns
RHYTHMS = {
    # (start, length) pairs within one bar of 4 beats
    "whole": [(0, 4)],
    "half": [(0, 2), (2, 2)],
    "quarter": [(b, 1) for b in range(4)],
    "pulse8": [(b * 0.5, 0.5) for b in range(8)],
    "offbeat": [(b + 0.5, 0.5) for b in range(4)],
    "charleston": [(0, 1.5), (1.5, 2.5)],
    "push": [(0, 1.75), (1.75, 2.25)],
    "reggaeton": [(0, 0.75), (0.75, 0.75), (1.5, 0.5), (2, 0.75), (2.75, 0.75), (3.5, 0.5)],
}


def chord_track(progression: list[str], key: str | None = None, bars_per_chord: float = 1,
                rhythm: str = "whole", low: int = 52, high: int = 76, voices: int = 4,
                velocity: int = 90, humanize: float = 0.0, seed: int | None = None) -> dict:
    """Chord progression -> voiced, rhythmic notes plus a chord timeline."""
    k = Key.parse(key) if key else None
    chords = [parse_chord(c, k) for c in progression]
    voicings = voice_progression(chords, low, high, voices)
    pattern = RHYTHMS.get(rhythm)
    if pattern is None:
        raise TheoryError(f"unknown rhythm '{rhythm}'. Known: {', '.join(RHYTHMS)}")
    notes, timeline = [], []
    span = 4 * bars_per_chord
    for i, (ch, voicing) in enumerate(zip(chords, voicings)):
        t0 = i * span
        timeline.append({"chord": ch.symbol, "start": t0, "length": span,
                         "notes": [note_name(n) for n in voicing]})
        for rep in range(int(bars_per_chord) or 1):
            for start, length in pattern:
                s = t0 + rep * 4 + start
                if s >= t0 + span:
                    continue
                for n in voicing:
                    notes.append({"pitch": n, "start": s,
                                  "length": min(length, t0 + span - s), "velocity": velocity})
        if ch.bass is not None:
            b = 36 + (ch.bass - 36) % 12
            notes.append({"pitch": b + 12, "start": t0, "length": span, "velocity": velocity})
    if humanize:
        notes = humanize_notes(notes, humanize, seed)
    return {"notes": notes, "chords": timeline, "length_beats": len(chords) * span}


BASS_STYLES = ("root", "root_fifth", "octave", "walking", "syncopated", "808")


def bass_line(progression: list[str], key: str | None = None, bars_per_chord: float = 1,
              style: str = "root_fifth", octave: int = 2, velocity: int = 100,
              seed: int | None = None) -> dict:
    """A bass line that follows the chords."""
    if style not in BASS_STYLES:
        raise TheoryError(f"unknown bass style '{style}'. Known: {', '.join(BASS_STYLES)}")
    k = Key.parse(key) if key else None
    chords = [parse_chord(c, k) for c in progression]
    rng = random.Random(seed)
    span = 4 * bars_per_chord
    notes = []
    for i, ch in enumerate(chords):
        t0 = i * span
        root_pc = ch.bass if ch.bass is not None else ch.root
        root = 12 * (octave + 1) + root_pc
        fifth = root + 7
        nxt = chords[(i + 1) % len(chords)]
        nxt_root = 12 * (octave + 1) + (nxt.bass if nxt.bass is not None else nxt.root)
        if style == "root" or style == "808":
            length = span if style == "808" else 1
            starts = [0] if style == "808" else [b for b in range(int(span))]
            for s in starts:
                notes.append({"pitch": root, "start": t0 + s, "length": length,
                              "velocity": velocity})
        elif style == "root_fifth":
            for b in range(int(span)):
                notes.append({"pitch": root if b % 2 == 0 else fifth, "start": t0 + b,
                              "length": 1, "velocity": velocity if b % 2 == 0 else velocity - 15})
        elif style == "octave":
            for e in range(int(span * 2)):
                notes.append({"pitch": root + (12 if e % 2 else 0), "start": t0 + e / 2,
                              "length": 0.5, "velocity": velocity - (10 if e % 2 else 0)})
        elif style == "syncopated":
            for s, l in [(0, 0.75), (0.75, 0.75), (1.5, 1), (3, 0.5), (3.5, 0.5)]:
                for rep in range(int(bars_per_chord) or 1):
                    st = rep * 4 + s
                    if st < span:
                        notes.append({"pitch": root if s < 3 else fifth, "start": t0 + st,
                                      "length": l, "velocity": velocity})
        elif style == "walking":
            beats = int(span)
            chord_tones = sorted({root + iv for iv in ch.intervals if iv < 12})
            for b in range(beats):
                if b == 0:
                    p = root
                elif b == beats - 1:
                    p = nxt_root + rng.choice([-1, 1])  # chromatic approach
                else:
                    p = rng.choice(chord_tones)
                notes.append({"pitch": p, "start": t0 + b, "length": 1,
                              "velocity": velocity - (0 if b == 0 else 12)})
    return {"notes": notes, "length_beats": len(chords) * span}


# Drum maps: General MIDI numbers, and FL channel names used by step grids.
DRUMS = {"kick": 36, "snare": 38, "clap": 39, "hat": 42, "open_hat": 46,
         "ride": 51, "crash": 49, "tom_low": 45, "tom_hi": 50, "rim": 37, "perc": 56}

GROOVES = {
    # 16 steps per bar, "x" = hit, "o" = soft hit (ghost)
    "four_on_floor": {"kick": "x...x...x...x...", "clap": "....x.......x...",
                      "hat": "..x...x...x...x.", "open_hat": "..............x."},
    "boom_bap": {"kick": "x.........x.x...", "snare": "....x.......x...",
                 "hat": "x.x.x.x.x.x.x.x."},
    "trap": {"kick": "x......x..x.....", "snare": "........x.......",
             "hat": "x.xxx.x.x.xxx.x.", "clap": "........x......."},
    "lofi": {"kick": "x......x..x.....", "snare": "....x.......x..o",
             "hat": "x.x.x.xox.x.x.xo"},
    "house": {"kick": "x...x...x...x...", "clap": "....x.......x...",
              "hat": "..x...x...x...x.", "perc": "...x......x...x."},
    "drum_and_bass": {"kick": "x.........x.....", "snare": "....x.......x...",
                      "hat": "x.x.x.x.x.x.x.x."},
    "reggaeton": {"kick": "x...x...x...x...", "snare": "...x..x....x..x.",
                  "hat": "x.x.x.x.x.x.x.x."},
    "rock": {"kick": "x.......x.x.....", "snare": "....x.......x...",
             "hat": "x.x.x.x.x.x.x.x.", "crash": "x..............."},
    # drift phonk: driving kick, hard clap on 2 and 4, busy hats with accents
    "phonk": {"kick": "x.....x...x...x.", "clap": "....x.......x...",
              "snare": "....x.......x..o", "hat": "xoxoxoxoxoxoxoxx",
              "open_hat": "......x.......x."},
}


def drum_groove(style: str, bars: int = 1, swing: float = 0.0, fill: bool = False,
                velocity: int = 110, seed: int | None = None) -> dict:
    """Drum pattern as step grids (for the channel rack) and as notes."""
    groove = GROOVES.get(style)
    if groove is None:
        raise TheoryError(f"unknown groove '{style}'. Known: {', '.join(GROOVES)}")
    rng = random.Random(seed)
    steps: dict[str, list[int]] = {}
    notes = []
    for inst, grid in groove.items():
        row = []
        for bar in range(bars):
            g = grid
            if fill and bar == bars - 1 and inst in ("snare", "clap"):
                g = grid[:12] + "xxxx"
            for s, ch in enumerate(g):
                vel = 0 if ch == "." else velocity if ch == "x" else int(velocity * 0.45)
                if vel and inst in ("hat", "open_hat"):
                    vel = int(vel * (0.9 if s % 4 == 0 else 0.7)) + rng.randint(-6, 6)
                row.append(max(0, min(127, vel)))
                if vel:
                    start = bar * 4 + s / 4
                    if s % 2 == 1:
                        start += swing * 0.125  # delay off-beat 16ths
                    notes.append({"pitch": DRUMS[inst], "start": start, "length": 0.25,
                                  "velocity": vel, "instrument": inst})
        steps[inst] = row
    return {"steps": steps, "notes": notes, "length_beats": bars * 4}


def melody(key: str, bars: int = 4, density: float = 0.5, octave: int = 5,
           chords: list[str] | None = None, contour: str = "arch",
           seed: int | None = None) -> dict:
    """A singable melody in a key: mostly stepwise, chord tones on strong
    beats when chords are given, phrases that breathe every 2 bars."""
    k = Key.parse(key)
    rng = random.Random(seed)
    chord_objs = [parse_chord(c, k) for c in chords] if chords else []
    n = len(k.scale)
    degree = 0
    notes = []
    total = bars * 4
    t = 0.0
    while t < total - 1e-9:
        bar = int(t // 4)
        phrase_pos = (t % 8) / 8
        if (t % 8) >= 7 and rng.random() < 0.7:  # breathe at phrase end
            t = (int(t // 8) + 1) * 8
            continue
        length = rng.choice([0.5, 0.5, 1, 1, 1.5, 2] if density < 0.5 else [0.25, 0.5, 0.5, 1])
        if rng.random() > density + 0.3:
            t += length
            continue
        target = {"arch": 4 * (1 - abs(phrase_pos - 0.5) * 2), "rise": 4 * phrase_pos,
                  "fall": 4 * (1 - phrase_pos), "wave": 2}.get(contour, 2)
        step = rng.choice([-1, 1, 1, -1, 2, -2, 0])
        if degree < target - 1:
            step = abs(step) or 1
        elif degree > target + 1:
            step = -abs(step) or -1
        degree = max(-3, min(n + 3, degree + step))
        pitch = k.degree_pitch(degree, octave - 1)
        if chord_objs and t % 2 == 0:
            ch = chord_objs[bar % len(chord_objs)]
            pcs = ch.pitch_classes()
            if pitch % 12 not in pcs:
                pitch = min((pitch + d for d in range(-2, 3) if (pitch + d) % 12 in pcs),
                            key=lambda p: abs(p - pitch), default=pitch)
        notes.append({"pitch": pitch, "start": t, "length": min(length, total - t),
                      "velocity": 95 if t % 1 == 0 else 80})
        t += length
    return {"notes": notes, "length_beats": total}


RIFF_SHAPES = {
    # positions in the chord-tone ladder for 8 eighth notes (one bar)
    "phonk": [0, 2, 1, 2, 0, 2, 3, 2],
    "arp": [0, 1, 2, 3, 2, 1, 0, 1],
    "pulse": [0, 0, 2, 0, 0, 2, 1, 2],
}


def riff(key: str, chords: list[str], bars: int = 4, octave: int = 5,
         shape: str = "phonk", velocity: int = 105, accent_every: int = 4) -> dict:
    """A repeating 8th-note ostinato over chord tones (phonk cowbell, arps).

    Each bar follows its chord; the same shape repeats so the hook sticks.
    """
    k = Key.parse(key)
    chord_objs = [parse_chord(c, k) for c in chords]
    steps = RIFF_SHAPES.get(shape)
    if steps is None:
        raise TheoryError(f"unknown riff shape '{shape}'. Known: {', '.join(RIFF_SHAPES)}")
    notes = []
    for bar in range(bars):
        ch = chord_objs[bar % len(chord_objs)]
        base = 12 * (octave + 1) + ch.root
        ladder = sorted({base + iv for iv in ch.intervals[:3]})
        ladder += [ladder[0] + 12]  # top of the ladder: root an octave up
        for i, pos in enumerate(steps):
            notes.append({"pitch": ladder[min(pos, len(ladder) - 1)],
                          "start": bar * 4 + i * 0.5, "length": 0.4,
                          "velocity": velocity if i % accent_every == 0 else velocity - 20})
    return {"notes": notes, "length_beats": bars * 4}


def humanize_notes(notes: list[dict], amount: float = 0.3, seed: int | None = None) -> list[dict]:
    """Small random timing and velocity changes (amount 0..1)."""
    rng = random.Random(seed)
    out = []
    for n in notes:
        m = dict(n)
        if m["start"] > 0:
            m["start"] = max(0.0, m["start"] + rng.uniform(-0.02, 0.02) * amount * 2)
        m["velocity"] = max(1, min(127, int(m["velocity"] + rng.uniform(-12, 12) * amount)))
        out.append(m)
    return out


def transpose(notes: list[dict], semitones: int) -> list[dict]:
    return [dict(n, pitch=n["pitch"] + semitones) for n in notes]


def analyze_notes(notes: list[dict]) -> dict:
    """Guess the key of a set of notes and report range and density."""
    if not notes:
        return {"note_count": 0}
    weights = [0.0] * 12
    for n in notes:
        weights[n["pitch"] % 12] += n.get("length", 1)
    best = None
    for tonic in range(12):
        for mode in ("major", "minor"):
            pcs = {(tonic + s) % 12 for s in SCALES[mode]}
            score = sum(w for pc, w in enumerate(weights) if pc in pcs)
            score += 0.5 * weights[tonic]
            if best is None or score > best[0]:
                best = (score, tonic, mode)
    end = max(n["start"] + n.get("length", 0) for n in notes)
    outside = sum(1 for n in notes if n["pitch"] % 12 not in
                  {(best[1] + s) % 12 for s in SCALES[best[2]]})
    return {"note_count": len(notes), "likely_key": f"{NOTE_NAMES[best[1]]} {best[2]}",
            "out_of_key_notes": outside,
            "lowest": note_name(min(n["pitch"] for n in notes)),
            "highest": note_name(max(n["pitch"] for n in notes)),
            "length_beats": end, "notes_per_beat": round(len(notes) / end, 2) if end else 0}
