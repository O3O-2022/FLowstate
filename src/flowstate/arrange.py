"""Song builder: genre + mood -> a full arrangement for drums, bass, chords
and melody, with sections (intro, verse, chorus, ...).

FL's scripting API cannot place patterns in the playlist, so the whole song
lives in one long pattern: every instrument gets its full part, and section
names become piano roll markers.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from . import theory as t

# ------------------------------------------------------------------ presets
@dataclass
class Genre:
    name: str
    template: str            # FL template to open
    bpm: tuple[int, int]
    drums: str               # theory.GROOVES key
    bass: str                # theory.BASS_STYLES key
    bass_octave: int
    chord_rhythm: str        # theory.RHYTHMS key
    melody_density: float
    swing: float = 0.0
    progressions: dict[str, list[list[str]]] = field(default_factory=dict)
    melody_style: str = "phrase"  # "phrase" (sung line) or "riff" (repeating ostinato)
    default_mood: str = ""


MINOR = {
    "sad": [["i", "VI", "III", "VII"], ["i", "iv", "VI", "V"], ["i", "VII", "VI", "VII"]],
    "dark": [["i", "bII", "i", "VII"], ["i", "iv", "i", "V"], ["i", "VI", "iv", "V"]],
    "chill": [["i7", "iv7", "VII", "III"], ["i7", "VI", "III", "VII"], ["ii°", "V7", "i", "i"]],
    "epic": [["i", "VI", "III", "VII"], ["VI", "VII", "i", "i"], ["i", "III", "VII", "VI"]],
}
MAJOR = {
    "happy": [["I", "V", "vi", "IV"], ["I", "IV", "V", "IV"], ["vi", "IV", "I", "V"]],
    "dreamy": [["IV7", "iii7", "vi7", "I7"], ["I7", "IV7", "I7", "IV7"], ["ii7", "V7", "I7", "vi7"]],
    "uplifting": [["IV", "V", "vi", "I"], ["I", "V", "vi", "IV"], ["vi", "IV", "I", "V"]],
}

GENRES = {
    "lofi": Genre("lofi", "chillout", (72, 90), "lofi", "root", 2, "whole", 0.35, 0.3),
    "chillout": Genre("chillout", "chillout", (80, 100), "lofi", "root_fifth", 2, "half", 0.4),
    "trap": Genre("trap", "trap", (130, 150), "trap", "808", 1, "whole", 0.3),
    "hiphop": Genre("hiphop", "hiphop-trap", (85, 98), "boom_bap", "syncopated", 2, "half", 0.35, 0.2),
    "house": Genre("house", "edm-house", (120, 126), "house", "octave", 2, "offbeat", 0.45),
    "edm": Genre("edm", "edm-house", (124, 128), "four_on_floor", "octave", 2, "pulse8", 0.5),
    "dnb": Genre("dnb", "drum & bass", (170, 176), "drum_and_bass", "syncopated", 1, "whole", 0.45),
    "reggaeton": Genre("reggaeton", "trap", (88, 98), "reggaeton", "root", 2, "reggaeton", 0.4),
    "pop": Genre("pop", "basic with limiter", (96, 116), "four_on_floor", "root_fifth", 2, "quarter", 0.5),
    "rock": Genre("rock", "rock", (110, 140), "rock", "octave", 2, "pulse8", 0.45),
    # drift phonk: cowbell riff over long 808s, hard drums
    "phonk": Genre("phonk", "trap", (126, 140), "phonk", "808", 1, "whole", 0.7,
                   melody_style="riff", default_mood="dark"),
}
ALIASES = {"lo-fi": "lofi", "로파이": "lofi", "트랩": "trap", "힙합": "hiphop", "하우스": "house",
           "edm": "edm", "드럼앤베이스": "dnb", "drum and bass": "dnb", "팝": "pop", "록": "rock",
           "락": "rock", "칠아웃": "chillout", "레게톤": "reggaeton", "boom bap": "hiphop",
           "퐁크": "phonk", "폰크": "phonk", "드리프트 퐁크": "phonk", "drift phonk": "phonk",
           "drift": "phonk"}
MOOD_ALIASES = {"슬픈": "sad", "우울": "sad", "어두운": "dark", "다크": "dark", "잔잔": "chill",
                "편안": "chill", "웅장": "epic", "신나는": "happy", "밝은": "happy", "행복": "happy",
                "몽환": "dreamy", "희망": "uplifting", "calm": "chill", "relaxed": "chill",
                "melancholic": "sad", "bright": "happy"}

SECTION_SHAPES = {
    # name: (bars, which parts play, energy 0..1)
    "intro": (4, {"chords"}, 0.5),
    "verse": (8, {"drums", "bass", "chords"}, 0.7),
    "pre": (4, {"bass", "chords", "melody"}, 0.75),
    "chorus": (8, {"drums", "bass", "chords", "melody"}, 1.0),
    "bridge": (4, {"chords", "melody"}, 0.6),
    "drop": (8, {"drums", "bass", "chords", "melody"}, 1.0),
    "outro": (4, {"chords", "melody"}, 0.5),
    "hook": (4, {"chords", "melody"}, 0.6),  # intro that already plays the hook
}
SECTION_LABELS = {"pre": "Pre-chorus", "hook": "Intro"}
STRUCTURES = {
    "clip": ["hook", "drop", "outro"],  # 16 bars: short clips (~30 s)
    "short": ["intro", "verse", "chorus", "outro"],
    "standard": ["intro", "verse", "chorus", "verse", "chorus", "outro"],
    "full": ["intro", "verse", "pre", "chorus", "verse", "pre", "chorus", "bridge", "chorus", "outro"],
    "edm": ["intro", "verse", "drop", "bridge", "drop", "outro"],
    "loop": ["chorus"],
}


def resolve_genre(name: str) -> Genre:
    key = name.lower().strip()
    key = ALIASES.get(key, key)
    if key not in GENRES:
        raise t.TheoryError(f"unknown genre '{name}'. Known: {', '.join(GENRES)}")
    return GENRES[key]


def resolve_mood(mood: str | None, genre: Genre) -> str:
    if not mood and genre.default_mood:
        return genre.default_mood
    if not mood:
        return {"trap": "dark", "lofi": "chill", "chillout": "chill", "house": "happy",
                "edm": "uplifting", "pop": "happy", "dnb": "dark", "rock": "epic",
                "hiphop": "dark", "reggaeton": "happy"}[genre.name]
    m = mood.lower().strip()
    for k, v in MOOD_ALIASES.items():
        if k in m:
            return v
    if m in MINOR or m in MAJOR:
        return m
    raise t.TheoryError(f"unknown mood '{mood}'. Known: {', '.join(list(MINOR) + list(MAJOR))}")


# --------------------------------------------------------------- planning
@dataclass
class SongPlan:
    genre: str
    mood: str
    key: str
    bpm: int
    progression: list[str]
    sections: list[dict]
    parts: dict[str, list[dict]]
    markers: list[dict]
    length_beats: float

    def summary(self) -> dict:
        return {"genre": self.genre, "mood": self.mood, "key": self.key, "bpm": self.bpm,
                "progression": self.progression, "length_bars": int(self.length_beats // 4),
                "duration_seconds": round(self.length_beats * 60 / self.bpm, 1),
                "sections": [{"name": s["name"], "bar": int(s["start"] // 4) + 1,
                              "bars": s["bars"], "parts": sorted(s["parts"])}
                             for s in self.sections],
                "note_counts": {k: len(v) for k, v in self.parts.items()}}


def structure_bars(structure: str) -> int:
    return sum(SECTION_SHAPES[s][0] for s in STRUCTURES[structure])


def fit_length(seconds: float, genre: Genre, bpm: int | None,
               structure: str | None) -> tuple[str, int]:
    """Pick a structure and tempo so the song lasts about `seconds`.

    Prefers the genre's tempo range; among structures that fit, takes the one
    whose tempo lands closest to the middle of that range.
    """
    lo, hi = genre.bpm
    names = [structure] if structure else list(STRUCTURES)
    best = None
    for name in names:
        beats = structure_bars(name) * 4
        ideal = beats * 60 / seconds
        tempo = bpm or round(min(max(ideal, lo), hi))  # stay in the genre's tempo
        error = abs(beats * 60 / tempo - seconds)
        score = (round(error, 1), abs(tempo - (lo + hi) / 2))
        if best is None or score < best[0]:
            best = (score, name, tempo)
    if best is None:
        raise t.TheoryError(f"cannot fit {seconds} s; try another length or tempo")
    return best[1], int(best[2])


def plan_song(genre: str, mood: str | None = None, key: str | None = None,
              bpm: int | None = None, structure: str | None = None,
              progression: list[str] | None = None, seed: int | None = None,
              seconds: float | None = None) -> SongPlan:
    g = resolve_genre(genre)
    m = resolve_mood(mood, g)
    if seconds:
        structure, bpm = fit_length(float(seconds), g, bpm, structure)
    structure = structure or "standard"
    rng = random.Random(seed)
    minor = m in MINOR
    if key is None:
        tonic = rng.choice(["A", "C", "D", "E", "F", "G"] if minor else ["C", "D", "F", "G", "A", "Bb"])
        key = f"{tonic} {'minor' if minor else 'major'}"
    k = t.Key.parse(key)
    if progression is None:
        pool = (MINOR if k.mode in ("minor", "dorian", "phrygian", "harmonic_minor") else MAJOR)
        moods = pool.get(m) or next(iter(pool.values()))
        progression = rng.choice(moods)
    bpm = int(bpm or rng.randint(*g.bpm))
    if structure not in STRUCTURES:
        raise t.TheoryError(f"unknown structure '{structure}'. Known: {', '.join(STRUCTURES)}")

    parts: dict[str, list[dict]] = {"drums": [], "bass": [], "chords": [], "melody": []}
    sections, markers = [], []
    cursor = 0.0
    chorus_melody = None
    for idx, name in enumerate(STRUCTURES[structure]):
        bars, active, energy = SECTION_SHAPES[name]
        start = cursor
        reps = max(1, bars // len(progression))  # progression is one chord per bar
        prog = progression * reps
        last = idx == len(STRUCTURES[structure]) - 1
        vel = int(70 + 40 * energy)

        if "chords" in active:
            rhythm = "whole" if name in ("intro", "outro", "bridge", "hook") else g.chord_rhythm
            ch = t.chord_track(prog, key, 1, rhythm, velocity=vel - 10, humanize=0.25,
                               seed=rng.randrange(1 << 30))
            parts["chords"] += _shift(ch["notes"], start)
        if "bass" in active:
            b = t.bass_line(prog, key, 1, g.bass, g.bass_octave, velocity=vel,
                            seed=rng.randrange(1 << 30))
            parts["bass"] += _shift(b["notes"], start)
        if "drums" in active:
            d = t.drum_groove(g.drums, bars, g.swing, fill=not last, velocity=vel + 5,
                              seed=rng.randrange(1 << 30))
            parts["drums"] += _shift([{k2: v for k2, v in n.items() if k2 != "instrument"}
                                      for n in d["notes"]], start)
        if "melody" in active:
            if g.melody_style == "riff":
                # one ostinato for the whole song (phonk cowbell, arps); the
                # quiet sections play it softer
                mel = t.riff(key, prog, bars, 5, "phonk",
                             velocity=int(80 + 30 * energy))["notes"]
            elif name in ("chorus", "drop") and chorus_melody is not None:
                mel = chorus_melody  # the hook comes back the same way
            else:
                mel = t.melody(key, bars, g.melody_density * (1.2 if energy >= 1 else 0.8),
                               5 if energy >= 1 else 4, prog, "arch",
                               seed=rng.randrange(1 << 30))["notes"]
                if name in ("chorus", "drop"):
                    chorus_melody = mel
            parts["melody"] += _shift(mel, start)
        if name == "outro":
            parts["chords"] = _fade(parts["chords"], start, start + bars * 4)
        sections.append({"name": name, "start": start, "bars": bars, "parts": active})
        markers.append({"start": start,
                        "name": SECTION_LABELS.get(name, name.capitalize())})
        cursor += bars * 4
    return SongPlan(g.name, m, str(k), bpm, progression, sections, parts, markers, cursor)


def _shift(notes: list[dict], offset: float) -> list[dict]:
    return [dict(n, start=round(n["start"] + offset, 4)) for n in notes]


def _fade(notes: list[dict], a: float, b: float) -> list[dict]:
    out = []
    for n in notes:
        if a <= n["start"] < b:
            f = 1 - 0.6 * (n["start"] - a) / (b - a)
            n = dict(n, velocity=max(1, int(n["velocity"] * f)))
        out.append(n)
    return out


# ------------------------------------------------------- instrument roles
ROLE_WORDS = {
    "drums": ["drum", "fpc", "kit", "beat", "perc"],
    "bass": ["sub", "bass", "808"],
    "chords": ["pad", "chord", "keys", "piano", "string", "organ"],
    "melody": ["lead", "synth", "pluck", "melody", "bell", "guitar", "piano", "string"],
}
NOT_MELODIC = ("vocal", "slicex", "fruity slicer", "fpc", "drum", "fx", "riser", "crash")


def map_roles(instruments: list[dict]) -> dict[str, int]:
    """Pick a channel per role from [{"channel", "name", "plugin"}]."""
    taken: set[int] = set()
    roles: dict[str, int] = {}
    for role in ("drums", "bass", "chords", "melody"):
        for inst in instruments:
            if inst["channel"] in taken or not inst.get("plugin"):
                continue
            text = f"{inst['name']} {inst.get('plugin') or ''}".lower()
            if role == "drums" and "add." in text:
                continue  # templates have an extra 'Add. Drums' FPC
            if any(w in text for w in ROLE_WORDS[role]):
                roles[role] = inst["channel"]
                taken.add(inst["channel"])
                break
    # Fall back to any unused melodic instrument for chords / melody.
    for role in ("chords", "melody"):
        if role in roles:
            continue
        for inst in instruments:
            text = f"{inst['name']} {inst.get('plugin') or ''}".lower()
            if (inst["channel"] not in taken and inst.get("plugin")
                    and not any(w in text for w in NOT_MELODIC)):
                roles[role] = inst["channel"]
                taken.add(inst["channel"])
                break
    return roles
