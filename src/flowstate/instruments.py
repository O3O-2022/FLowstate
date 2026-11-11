"""Adding instruments when the project lacks them.

FL's scripting API cannot create channels, so FLowstate clones an existing
synth channel with FL's own shortcut (Alt+C in the channel rack), renames and
colors it, and, for 3x Osc (included in every FL edition), dials in a sound
for the role from a parameter recipe. Plugin parameters are set by name.
"""

from __future__ import annotations

# 3x Osc shape knob: sine, triangle, square, saw, rounded saw, noise, custom
SHAPE = {"sine": 0.0, "triangle": 1 / 6, "square": 2 / 6, "saw": 3 / 6,
         "rounded_saw": 4 / 6, "noise": 5 / 6}
# coarse pitch knob spans -24..+24 semitones
SEMI = lambda s: (s + 24) / 48  # noqa: E731
CENT = lambda c: (c + 100) / 200  # fine pitch -100..+100 cents  # noqa: E731

_ENV_ON = {"Volume envelope - Use envelope": 1.0}

RECIPES: dict[str, dict[str, float]] = {
    "bass": {"Osc 1 shape": SHAPE["saw"], "Osc 1 coarse pitch": SEMI(0),
             "Osc 2 shape": SHAPE["square"], "Osc 2 coarse pitch": SEMI(-12),
             "Osc 2 mix level": 0.45, "Osc 3 shape": SHAPE["sine"],
             "Osc 3 coarse pitch": SEMI(-12), "Osc 3 mix level": 0.6,
             **_ENV_ON, "Volume envelope - Attack time": 0.0,
             "Volume envelope - Decay time": 0.45, "Volume envelope - Sustain level": 0.7,
             "Volume envelope - Release time": 0.12},
    "sub": {"Osc 1 shape": SHAPE["sine"], "Osc 1 coarse pitch": SEMI(0),
            "Osc 2 mix level": 0.0, "Osc 3 mix level": 0.0, **_ENV_ON,
            "Volume envelope - Attack time": 0.0, "Volume envelope - Sustain level": 1.0,
            "Volume envelope - Release time": 0.15},
    "pad": {"Osc 1 shape": SHAPE["saw"], "Osc 1 coarse pitch": SEMI(0),
            "Osc 2 shape": SHAPE["saw"], "Osc 2 coarse pitch": SEMI(0),
            "Osc 2 fine pitch": CENT(9), "Osc 2 mix level": 0.6,
            "Osc 3 shape": SHAPE["triangle"], "Osc 3 coarse pitch": SEMI(12),
            "Osc 3 mix level": 0.35, "Osc 1 stereo detune": 0.58,
            **_ENV_ON, "Volume envelope - Attack time": 0.45,
            "Volume envelope - Decay time": 0.6, "Volume envelope - Sustain level": 0.85,
            "Volume envelope - Release time": 0.55},
    "chords": {"Osc 1 shape": SHAPE["rounded_saw"], "Osc 1 coarse pitch": SEMI(0),
               "Osc 2 shape": SHAPE["triangle"], "Osc 2 coarse pitch": SEMI(12),
               "Osc 2 mix level": 0.4, "Osc 3 mix level": 0.0, **_ENV_ON,
               "Volume envelope - Attack time": 0.05, "Volume envelope - Decay time": 0.5,
               "Volume envelope - Sustain level": 0.6, "Volume envelope - Release time": 0.35},
    "lead": {"Osc 1 shape": SHAPE["square"], "Osc 1 coarse pitch": SEMI(0),
             "Osc 2 shape": SHAPE["saw"], "Osc 2 coarse pitch": SEMI(0),
             "Osc 2 fine pitch": CENT(-7), "Osc 2 mix level": 0.5,
             "Osc 3 mix level": 0.0, **_ENV_ON, "Volume envelope - Attack time": 0.02,
             "Volume envelope - Decay time": 0.4, "Volume envelope - Sustain level": 0.75,
             "Volume envelope - Release time": 0.2},
    "pluck": {"Osc 1 shape": SHAPE["saw"], "Osc 1 coarse pitch": SEMI(0),
              "Osc 2 shape": SHAPE["triangle"], "Osc 2 coarse pitch": SEMI(12),
              "Osc 2 mix level": 0.3, "Osc 3 mix level": 0.0, **_ENV_ON,
              "Volume envelope - Attack time": 0.0, "Volume envelope - Decay time": 0.28,
              "Volume envelope - Sustain level": 0.0, "Volume envelope - Release time": 0.2},
    "keys": {"Osc 1 shape": SHAPE["triangle"], "Osc 1 coarse pitch": SEMI(0),
             "Osc 2 shape": SHAPE["sine"], "Osc 2 coarse pitch": SEMI(12),
             "Osc 2 mix level": 0.35, "Osc 3 mix level": 0.0, **_ENV_ON,
             "Volume envelope - Attack time": 0.0, "Volume envelope - Decay time": 0.55,
             "Volume envelope - Sustain level": 0.3, "Volume envelope - Release time": 0.3},
}
RECIPES["melody"] = RECIPES["lead"]

ROLE_COLORS = {"bass": "#7C5CFF", "sub": "#5B3FD9", "pad": "#2EC4B6", "chords": "#2EC4B6",
               "lead": "#FF5E8A", "melody": "#FF5E8A", "pluck": "#FFB347", "keys": "#4DA3FF",
               "drums": "#FF8A1F"}
PREFERRED_SOURCES = ("3x osc", "flex", "fruity dx10", "boobass", "simsynth", "sytrus",
                     "harmless", "directwave")


def pick_source(generators: list[dict]) -> dict | None:
    """Best channel to clone: a synth we can shape, 3x Osc first."""
    synths = [g for g in generators if g.get("name")
              and g["name"].lower() not in ("fpc", "slicex", "fruity slicer", "audio clip")]
    for want in PREFERRED_SOURCES:
        for g in synths:
            if g["name"].lower() == want:
                return g
    return synths[0] if synths else None


# FLEX keeps its preset's sound; its envelope knobs (0.5 = preset value)
# still give each role a different feel.
FLEX_RECIPES: dict[str, dict[str, float]] = {
    "pad": {"Volume envelope attack": 0.8, "Volume envelope release": 0.8,
            "Volume envelope sustain": 0.7},
    "chords": {"Volume envelope attack": 0.55, "Volume envelope release": 0.65},
    "keys": {"Volume envelope decay": 0.45, "Volume envelope release": 0.55},
    "pluck": {"Volume envelope decay": 0.25, "Volume envelope sustain": 0.2,
              "Volume envelope release": 0.35},
    "lead": {"Volume envelope attack": 0.45, "Volume envelope release": 0.5},
    "bass": {"Volume envelope attack": 0.4, "Volume envelope release": 0.4},
    "sub": {"Volume envelope attack": 0.4},
}
FLEX_RECIPES["melody"] = FLEX_RECIPES["lead"]


def recipe_for(role: str, plugin: str) -> dict[str, float]:
    p = plugin.lower()
    if p == "3x osc":
        return RECIPES.get(role, RECIPES["lead"])
    if p == "flex":
        return FLEX_RECIPES.get(role, {})
    return {}
