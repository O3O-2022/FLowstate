import pytest

from flowstate import arrange
from flowstate import theory as t


@pytest.mark.parametrize("genre", list(arrange.GENRES))
def test_every_genre_plans(genre):
    p = arrange.plan_song(genre, seed=1)
    assert p.length_beats == sum(arrange.SECTION_SHAPES[s][0] * 4
                                 for s in arrange.STRUCTURES["standard"])
    assert all(p.parts[r] for r in ("drums", "bass", "chords", "melody"))
    lo, hi = arrange.GENRES[genre].bpm
    assert lo <= p.bpm <= hi
    for notes in p.parts.values():
        assert all(0 <= n["start"] < p.length_beats and n["length"] > 0 for n in notes)
        assert all(0 <= n["pitch"] <= 127 and 1 <= n["velocity"] <= 127 for n in notes)


def test_korean_words_and_determinism():
    a = arrange.plan_song("로파이", mood="슬픈 느낌", seed=42)
    b = arrange.plan_song("lofi", mood="sad", seed=42)
    assert a.genre == "lofi" and a.mood == "sad"
    assert a.summary() == b.summary()
    assert "minor" in a.key


def test_sections_respect_parts():
    p = arrange.plan_song("pop", mood="happy", structure="short", seed=3)
    intro = p.sections[0]
    assert intro["name"] == "intro" and intro["parts"] == {"chords"}
    end_of_intro = intro["bars"] * 4
    assert not [n for n in p.parts["drums"] if n["start"] < end_of_intro]
    assert [m["name"] for m in p.markers] == ["Intro", "Verse", "Chorus", "Outro"]


def test_chorus_hook_repeats():
    p = arrange.plan_song("edm", structure="edm", seed=5)
    drops = [s for s in p.sections if s["name"] == "drop"]
    a, b = drops[0]["start"], drops[1]["start"]
    first = [(n["pitch"], n["start"] - a) for n in p.parts["melody"] if a <= n["start"] < a + 32]
    second = [(n["pitch"], n["start"] - b) for n in p.parts["melody"] if b <= n["start"] < b + 32]
    assert first and first == second


def test_melody_in_key_and_roles():
    p = arrange.plan_song("trap", key="F minor", seed=9)
    pcs = t.Key.parse("F minor").pitch_classes()
    assert all(n["pitch"] % 12 in pcs for n in p.parts["melody"])
    inst = [{"channel": 0, "name": "Drums", "plugin": "FPC"},
            {"channel": 1, "name": "Add. Drums", "plugin": "FPC"},
            {"channel": 2, "name": "Sub 1", "plugin": "3x Osc"},
            {"channel": 3, "name": "Synth 1", "plugin": "3x Osc"},
            {"channel": 7, "name": "Pad", "plugin": "Autogun"},
            {"channel": 8, "name": "Vocals 1", "plugin": "Slicex"}]
    assert arrange.map_roles(inst) == {"drums": 0, "bass": 2, "chords": 7, "melody": 3}
    chillout = [{"channel": 0, "name": "Drums", "plugin": "FPC"},
                {"channel": 1, "name": "Sub 1", "plugin": "3x Osc"},
                {"channel": 2, "name": "Pad 1", "plugin": "Harmless"},
                {"channel": 3, "name": "Pad 2", "plugin": "Harmless"},
                {"channel": 7, "name": "Piano", "plugin": "DirectWave Player"},
                {"channel": 9, "name": "Vocals 1", "plugin": "Slicex"}]
    assert arrange.map_roles(chillout) == {"drums": 0, "bass": 1, "chords": 2, "melody": 7}


def test_phonk_30_seconds():
    p = arrange.plan_song("퐁크", seconds=30, seed=1)
    s = p.summary()
    assert s["genre"] == "phonk" and s["mood"] == "dark"
    assert abs(s["duration_seconds"] - 30) <= 1.5
    lo, hi = arrange.GENRES["phonk"].bpm
    assert lo <= p.bpm <= hi
    assert [m["name"] for m in p.markers] == ["Intro", "Drop", "Outro"]
    # the cowbell riff is a steady 8th-note ostinato over the whole song
    starts = sorted(n["start"] for n in p.parts["melody"])
    assert starts[:4] == [0.0, 0.5, 1.0, 1.5]
    assert len(p.parts["melody"]) == 8 * int(p.length_beats // 4)
    assert all(n["length"] >= 2 for n in p.parts["bass"])  # long 808s


def test_fit_length_prefers_genre_tempo():
    g = arrange.GENRES["lofi"]
    structure, bpm = arrange.fit_length(60, g, None, None)
    beats = arrange.structure_bars(structure) * 4
    assert g.bpm[0] <= bpm <= g.bpm[1]
    assert abs(beats * 60 / bpm - 60) <= 6


def test_unknown_inputs():
    with pytest.raises(t.TheoryError):
        arrange.plan_song("polka")
    with pytest.raises(t.TheoryError):
        arrange.plan_song("pop", mood="zzz")
