from flowstate import mixdoctor as md


def track(index, name, volume_db=0.0, pan=0.0, sep=0.0, solo=False, eq=None, effects=()):
    return {"index": index, "name": name, "volume_db": volume_db, "pan": pan,
            "stereo_sep": sep, "solo": solo, "muted": False,
            "eq": eq or [{"band": 0, "gain_db": 0.0, "freq_hz": 90.0},
                         {"band": 1, "gain_db": 0.0, "freq_hz": 1500.0},
                         {"band": 2, "gain_db": 0.0, "freq_hz": 8000.0}],
            "effects": [{"slot": i, "name": n} for i, n in enumerate(effects)],
            "routes": []}


TRACKS = [
    track(0, "Master", effects=["Fruity Limiter"]),
    track(1, "Kick"), track(2, "Sub 1", pan=0.4), track(3, "Pad"),
    track(4, "Lead", solo=True), track(5, "Hi-Hats"), track(6, "Drums ► Mix"),
]
CHANNELS = [{"name": "Kick", "mixer_track": 1}, {"name": "Sub", "mixer_track": 2},
            {"name": "Pad", "mixer_track": 3}, {"name": "Lead", "mixer_track": 4},
            {"name": "Hats", "mixer_track": 5}]


def ids(findings):
    return {f.id for f in findings}


def test_classify():
    assert md.classify("Master") == "master"
    assert md.classify("Kick 1") == "kick"
    assert md.classify("Sub 1") == "bass"
    assert md.classify("Hi-Hats") == "hats"
    assert md.classify("Drums ► Mix") == "bus"
    assert md.classify("Insert 7", ["Rhodes Piano"]) == "music"
    assert md.classify("808 Clap") == "snare"
    assert md.classify("808 HiHat") == "hats"
    assert md.classify("808 Astronomic") == "bass"
    assert md.classify("808 Kick") == "kick"


def test_static_checks_without_measurement():
    f = md.diagnose(TRACKS, CHANNELS, None)
    got = ids(f)
    assert {"center-2", "solo-4", "lowcut-3", "lowcut-5"} <= got
    assert "lowcut-1" not in got and "lowcut-2" not in got   # kick/bass keep their lows
    assert not any(i.startswith("clip") or i.startswith("master-c") for i in got)
    assert "master-no-limiter" not in got                     # limiter present
    assert all(x.track != 6 for x in f)                       # buses are skipped
    center = next(x for x in f if x.id == "center-2")
    assert center.ops == [{"method": "mixer.set", "params": {"index": 2, "pan": 0.0}}]


def test_level_checks_with_measurement():
    peaks = {0: 0.4, 1: -6.0, 2: -7.0, 3: -10.0, 4: 2.0, 5: -40.0}
    f = {x.id: x for x in md.diagnose(TRACKS, CHANNELS, peaks)}
    assert f["master-clipping"].severity == "critical"
    assert f["master-clipping"].ops[0]["params"]["db"] == -6.4
    assert f["clip-4"].ops[0]["params"]["db"] == -8.0
    assert "quiet-5" in f
    order = [x.severity for x in f.values()]
    assert order == sorted(order, key=md.SEVERITY_ORDER.get)


def test_restore_ops_cover_everything_a_fix_can_touch():
    t = track(3, "Pad", volume_db=-4.5, pan=0.2, sep=0.1, solo=True)
    ops = md.restore_ops([t])
    methods = [o["method"] for o in ops]
    assert methods.count("mixer.set_eq") == 3
    assert {"method": "mixer.set_volume_db", "params": {"index": 3, "db": -4.5}} in ops
    assert {"method": "mixer.set", "params": {"index": 3, "pan": 0.2, "solo": True}} in ops
    fixed_methods = {op["method"] for f in md.diagnose(TRACKS, CHANNELS, {0: 1.0, 1: -6,
                     2: -7, 3: -9, 4: 2.0, 5: -40}) for op in f.ops}
    assert fixed_methods <= set(methods)  # every kind of fix can be reverted


def test_no_limiter_eq_overlap_and_direct_channels():
    tracks = [track(0, "Master"),
              track(3, "Pad", eq=[{"band": 0, "gain_db": -9, "freq_hz": 150},
                                  {"band": 1, "gain_db": 4.0, "freq_hz": 2000},
                                  {"band": 2, "gain_db": 0, "freq_hz": 8000}]),
              track(4, "Lead", eq=[{"band": 0, "gain_db": -9, "freq_hz": 150},
                                   {"band": 1, "gain_db": 3.0, "freq_hz": 2200},
                                   {"band": 2, "gain_db": 0, "freq_hz": 8000}])]
    chans = [{"name": "A", "mixer_track": 0}, {"name": "B", "mixer_track": 0}]
    f = {x.id: x for x in md.diagnose(tracks, chans, None)}
    assert "master-no-limiter" in f and not f["master-no-limiter"].ops
    overlap = f["eq-overlap-3-4"]
    assert overlap.track == 4 and overlap.ops[0]["params"]["gain_db"] == 0.0
    assert "channels-on-master" in f
