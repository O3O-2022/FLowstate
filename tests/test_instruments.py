from flowstate import instruments
from flowstate.server import _drums_to_steps


def test_pick_source_prefers_3x_osc():
    gens = [{"channel": 0, "channel_name": "Drums", "name": "FPC"},
            {"channel": 1, "channel_name": "Kick", "name": None},
            {"channel": 2, "channel_name": "Lead", "name": "FLEX"},
            {"channel": 3, "channel_name": "Sub", "name": "3x Osc"}]
    assert instruments.pick_source(gens)["channel"] == 3
    assert instruments.pick_source(gens[:3])["channel"] == 2
    assert instruments.pick_source(gens[:2]) is None  # drum plugin / sampler only


def test_recipes_are_normalized_and_only_for_3x_osc():
    for role, recipe in instruments.RECIPES.items():
        assert recipe, role
        assert all(0.0 <= v <= 1.0 for v in recipe.values()), role
    assert instruments.recipe_for("bass", "DirectWave") == {}
    assert instruments.recipe_for("pad", "FLEX")["Volume envelope attack"] > 0.5
    assert instruments.recipe_for("bass", "3x Osc")["Osc 1 shape"] == instruments.SHAPE["saw"]
    assert instruments.SEMI(-12) == 0.25 and instruments.SEMI(0) == 0.5


def test_drum_notes_to_steps():
    notes = [{"pitch": 36, "start": 0.0, "velocity": 110},
             {"pitch": 36, "start": 1.0, "velocity": 100},
             {"pitch": 38, "start": 1.0, "velocity": 90},
             {"pitch": 42, "start": 0.25, "velocity": 70},
             {"pitch": 99, "start": 0.0, "velocity": 70},     # unknown drum: ignored
             {"pitch": 36, "start": 64.0, "velocity": 70}]    # past the end: ignored
    rows = _drums_to_steps(notes, 16)
    assert rows["kick"][0] == 110 and rows["kick"][4] == 100
    assert rows["snare"][4] == 90 and rows["hat"][1] == 70
    assert set(rows) == {"kick", "snare", "hat"}
