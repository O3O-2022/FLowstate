import pytest

from flowstate import theory as t
from flowstate.midifile import write_midi


def test_note_names():
    assert t.note_number("C4") == 60
    assert t.note_number("F#2") == 42
    assert t.note_number("Bb3") == 58
    assert t.note_name(61) == "C#4"


def test_key_parse_and_scale():
    k = t.Key.parse("A minor")
    assert k.tonic == 9 and k.mode == "minor"
    assert t.Key.parse("C#m").mode == "minor"
    assert t.Key.parse("F# dorian").tonic == 6
    assert k.pitch_classes() == {9, 11, 0, 2, 4, 5, 7}
    with pytest.raises(t.TheoryError):
        t.Key.parse("C bogus")


def test_chord_symbols_and_romans():
    assert t.parse_chord("Am7").pitch_classes() == [9, 0, 4, 7]
    assert t.parse_chord("C/E").bass == 4
    k = t.Key.parse("C major")
    assert t.parse_chord("vi", k).pitch_classes() == [9, 0, 4]
    assert t.parse_chord("V7", k).pitch_classes() == [7, 11, 2, 5]      # dominant
    assert t.parse_chord("IV7", k).pitch_classes() == [5, 9, 0, 4]      # maj7
    assert t.parse_chord("bVII", k).pitch_classes() == [10, 2, 5]
    assert t.parse_chord("vii°", k).pitch_classes() == [11, 2, 5]
    with pytest.raises(t.TheoryError):
        t.parse_chord("vi")  # roman without a key


def test_voice_leading_is_smooth():
    chords = [t.parse_chord(c) for c in ["C", "Am", "F", "G"]]
    v = t.voice_progression(chords, voices=4)
    assert all(52 <= n <= 76 for voicing in v for n in voicing)
    for a, b in zip(v, v[1:]):
        assert t._movement(a, b) <= 8  # no big jumps between chords
    for voicing, ch in zip(v, chords):
        assert {n % 12 for n in voicing} <= set(ch.pitch_classes())


def test_chord_track_and_bass():
    r = t.chord_track(["i", "VI", "III", "VII"], key="A minor", rhythm="half")
    assert r["length_beats"] == 16 and len(r["chords"]) == 4
    assert r["chords"][0]["notes"]
    b = t.bass_line(["Am", "F", "C", "G"], style="walking", seed=1)
    assert len(b["notes"]) == 16 and b["notes"][0]["pitch"] == 45  # A2
    for style in t.BASS_STYLES:
        assert t.bass_line(["Am", "F"], style=style)["notes"]


def test_drums_and_melody():
    d = t.drum_groove("trap", bars=2, fill=True)
    assert len(d["steps"]["kick"]) == 32
    assert d["steps"]["snare"][-4:] == [110] * 4
    m = t.melody("A minor", bars=4, chords=["Am", "F", "C", "G"], seed=3)
    pcs = t.Key.parse("A minor").pitch_classes()
    assert m["notes"] and all(n["pitch"] % 12 in pcs for n in m["notes"])
    assert max(n["start"] + n["length"] for n in m["notes"]) <= 16


def test_analyze_and_midi(tmp_path):
    r = t.chord_track(["Am", "Dm", "E7", "Am"])
    a = t.analyze_notes(r["notes"])
    assert a["likely_key"] in ("A minor", "C major")
    p = write_midi(tmp_path / "x.mid", {"Chords": r["notes"]}, bpm=90)
    data = p.read_bytes()
    assert data[:4] == b"MThd" and data.count(b"MTrk") == 2
