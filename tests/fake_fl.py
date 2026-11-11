"""Minimal in-memory stand-ins for FL Studio's scripting modules."""

import sys
import types


def install():
    state = {
        "playing": False, "recording": False, "loop": 0, "pos_ms": 0,
        "tempo": 140000,
        "channels": [{"name": "Kick", "vol": 0.78, "pan": 0.0, "mute": False,
                      "color": 0x5F7581, "fx": 1, "grid": [0] * 64},
                     {"name": "Snare", "vol": 0.78, "pan": 0.0, "mute": False,
                      "color": 0x5F7581, "fx": 2, "grid": [0] * 64}],
        "tracks": [{"name": "Master", "vol": 0.8, "pan": 0.0, "mute": False, "solo": False},
                   {"name": "Drums", "vol": 0.8, "pan": 0.0, "mute": False, "solo": False},
                   {"name": "Insert 2", "vol": 0.8, "pan": 0.0, "mute": False, "solo": False}],
        "patterns": ["Pattern 1", "Pattern 2"], "cur_pattern": 1, "hint": "",
    }

    def mod(name, **fns):
        m = types.ModuleType(name)
        for k, v in fns.items():
            setattr(m, k, v)
        sys.modules[name] = m
        return m

    ch = state["channels"]
    tr = state["tracks"]

    def toggle(d, k):
        d[k] = not d[k]

    mod("transport",
        start=lambda: state.__setitem__("playing", not state["playing"]),
        stop=lambda: state.__setitem__("playing", False),
        record=lambda: toggle(state, "recording"),
        isPlaying=lambda: state["playing"], isRecording=lambda: state["recording"],
        getLoopMode=lambda: state["loop"],
        setLoopMode=lambda: state.__setitem__("loop", 1 - state["loop"]),
        getSongPos=lambda mode=-1: state["pos_ms"] if mode == 0 else 1,
        setSongPos=lambda pos, mode=-1: state.__setitem__("pos_ms", pos))
    mod("mixer",
        getCurrentTempo=lambda asInt=0: state["tempo"],
        trackCount=lambda: len(tr),
        getTrackName=lambda i: tr[i]["name"],
        setTrackName=lambda i, n: tr[i].__setitem__("name", n),
        getTrackVolume=lambda i: tr[i]["vol"],
        setTrackVolume=lambda i, v: tr[i].__setitem__("vol", v),
        getTrackPan=lambda i: tr[i]["pan"],
        setTrackPan=lambda i, v: tr[i].__setitem__("pan", v),
        isTrackMuted=lambda i: tr[i]["mute"], muteTrack=lambda i: toggle(tr[i], "mute"),
        isTrackSolo=lambda i: tr[i]["solo"], soloTrack=lambda i: toggle(tr[i], "solo"),
        getTrackPeaks=lambda i, mode: 0.5)
    mod("channels",
        channelCount=lambda g=0: len(ch),
        getChannelName=lambda i: ch[i]["name"],
        setChannelName=lambda i, n: ch[i].__setitem__("name", n),
        getChannelVolume=lambda i: ch[i]["vol"],
        setChannelVolume=lambda i, v: ch[i].__setitem__("vol", v),
        getChannelPan=lambda i: ch[i]["pan"],
        setChannelPan=lambda i, v: ch[i].__setitem__("pan", v),
        isChannelMuted=lambda i: ch[i]["mute"], muteChannel=lambda i: toggle(ch[i], "mute"),
        getChannelColor=lambda i: ch[i]["color"],
        setChannelColor=lambda i, c: ch[i].__setitem__("color", c),
        getTargetFxTrack=lambda i: ch[i]["fx"],
        setTargetFxTrack=lambda i, t: ch[i].__setitem__("fx", t),
        getGridBit=lambda i, s: ch[i]["grid"][s],
        setGridBit=lambda i, s, v: ch[i]["grid"].__setitem__(s, v))
    mod("patterns",
        patternCount=lambda: len(state["patterns"]),
        patternMax=lambda: 999,
        isPatternDefault=lambda i: i > len(state["patterns"]),
        getPatternLength=lambda i: 16,
        patternNumber=lambda: state["cur_pattern"],
        getPatternName=lambda i: state["patterns"][i - 1],
        jumpToPattern=lambda i: state.__setitem__("cur_pattern", i))

    def process_rec(event, value, flags):
        if event == 0x10005:
            state["tempo"] = value

    mod("general", getVersion=lambda: 40, getRecPPQ=lambda: 96,
        processRECEvent=process_rec)
    mod("midi", REC_Tempo=0x10005, REC_Control=1, REC_UpdateControl=16)
    mod("ui", getVersion=lambda mode=0: "26.1.7",
        setHintMsg=lambda t: state.__setitem__("hint", t))
    for name in ("playlist", "arrangement", "plugins", "device", "launchMapPages"):
        mod(name)
    return state


class FLCrash(Exception):
    """Stands in for FL Studio crashing (plugin call on an empty slot)."""


def install_p1(state):
    """Add the functions used by flmcp_p1 to the fake modules."""
    import math

    m, c = sys.modules["mixer"], sys.modules["channels"]
    tr, ch = state["tracks"], state["channels"]
    for t in tr:
        t.update(color=0x5F7581, sep=0.0, slots_on=True,
                 eq=[{"gain": 0.5, "freq": 0.1, "bw": 0.3} for _ in range(3)],
                 routes={0: 0.8})
    tr[0]["routes"] = {}
    # Plugins: channel 1 is a plugin generator, track 1 slot 0 has an effect.
    state["plugins"] = {
        (1, -1): {"name": "3x Osc", "params": ["Osc 1 level", "Osc 2 level", "Cutoff", ""],
                  "values": [0.5, 0.5, 0.7, 0.0], "preset": 0},
        (1, 0): {"name": "Fruity Reeverb 2", "params": ["Low cut", "High cut", "Wet"],
                 "values": [0.1, 0.9, 0.3], "preset": 0},
    }
    pl = state["plugins"]

    def plug(index, slot=-1):
        if (index, slot) not in pl:
            raise FLCrash("FL Studio crashed: no plugin at %r" % ((index, slot),))
        return pl[(index, slot)]

    def fader_db(v):  # monotonic stand-in for FL's fader curve, 0.8 -> 0 dB
        return -200.0 if v <= 0 else 40 * math.log10(v / 0.8)

    plugins = sys.modules["plugins"]
    plugins.isValid = lambda i, s=-1, g=0: (i, s) in pl
    plugins.getPluginName = lambda i, s=-1, user=False, g=0: plug(i, s)["name"]
    plugins.getParamCount = lambda i, s=-1, g=0: len(plug(i, s)["params"])
    plugins.getParamName = lambda p, i, s=-1, g=0: plug(i, s)["params"][p]
    plugins.getParamValue = lambda p, i, s=-1, g=0: plug(i, s)["values"][p]
    plugins.getParamValueString = lambda p, i, s=-1, pm=0, g=0: "%d%%" % (
        plug(i, s)["values"][p] * 100)
    plugins.setParamValue = lambda v, p, i, s=-1, pm=0, g=0: plug(i, s)["values"].__setitem__(p, v)
    plugins.getPresetCount = lambda i, s=-1, g=0: 10
    plugins.nextPreset = lambda i, s=-1, g=0: plug(i, s).__setitem__("preset", plug(i, s)["preset"] + 1)
    plugins.prevPreset = lambda i, s=-1, g=0: plug(i, s).__setitem__("preset", plug(i, s)["preset"] - 1)

    m.getTrackVolume = lambda i, mode=0: fader_db(tr[i]["vol"]) if mode else tr[i]["vol"]
    m.getTrackColor = lambda i: tr[i]["color"] - (1 << 24)  # FL returns negatives
    m.setTrackColor = lambda i, col: tr[i].__setitem__("color", col)
    m.getTrackStereoSep = lambda i: tr[i]["sep"]
    m.setTrackStereoSep = lambda i, v: tr[i].__setitem__("sep", v)
    m.isTrackSlotsEnabled = lambda i: tr[i]["slots_on"]
    m.enableTrackSlots = lambda i, v: tr[i].__setitem__("slots_on", v)
    m.getEqBandCount = lambda: 3
    m.getEqGain = lambda i, b, mode=0: ((tr[i]["eq"][b]["gain"] - 0.5) * 36 if mode
                                       else tr[i]["eq"][b]["gain"])
    m.setEqGain = lambda i, b, v: tr[i]["eq"][b].__setitem__("gain", v)
    m.getEqFrequency = lambda i, b, mode=0: (20 * 1000 ** tr[i]["eq"][b]["freq"] if mode
                                            else tr[i]["eq"][b]["freq"])
    m.setEqFrequency = lambda i, b, v: tr[i]["eq"][b].__setitem__("freq", v)
    m.getEqBandwidth = lambda i, b: tr[i]["eq"][b]["bw"]
    m.setEqBandwidth = lambda i, b, v: tr[i]["eq"][b].__setitem__("bw", v)
    m.getRouteSendActive = lambda i, d: d in tr[i]["routes"]
    m.getRouteToLevel = lambda i, d: tr[i]["routes"].get(d, 0.0)

    def set_route(i, d, on, update=False):
        if on:
            tr[i]["routes"].setdefault(d, 0.8)
        else:
            tr[i]["routes"].pop(d, None)

    m.setRouteTo = set_route
    m.setRouteToLevel = lambda i, d, v: tr[i]["routes"].__setitem__(d, v)
    m.afterRoutingChanged = lambda: None
    m.getPluginMixLevel = lambda i, s: 1.0
    m.getPluginMuteState = lambda i, s: 1
    m.getTrackPeaks = lambda i, mode: 0.5

    c.getChannelType = lambda i: 2 if i == 1 else 0
    c.getChannelPitch = lambda i, mode=0: 0.0
    c.getSwing = lambda: state.get("swing", 0.0)
    c.setSwing = lambda v: state.__setitem__("swing", v)
    c.isChannelSolo = lambda i: False
    c.getChannelVolume = lambda i, mode=0: fader_db(ch[i]["vol"]) if mode else ch[i]["vol"]
    state["step_params"] = []
    c.setStepParameterByIndex = lambda *a: state["step_params"].append(a)

    g = sys.modules["general"]
    state["undo"] = []
    g.saveUndo = lambda name, flags, update=True: state["undo"].append(name)
    g.getUndoHistoryCount = lambda: len(state["undo"])
    g.getUndoHistoryPos = lambda: 0
    g.getUndoLevelHint = lambda: state["undo"][-1] if state["undo"] else ""

    midi = sys.modules["midi"]
    for k, v in dict(UF_EEPR=3, UF_PL=4, UF_Knob=32, UF_Plugin=4096,
                     FFNEP_DontPromptName=2).items():
        setattr(midi, k, v)

    plist = [{"name": "Track %d" % i, "color": 0x485156, "mute": False, "solo": False}
             for i in range(1, 501)]
    plist[0]["name"] = "Drums"
    p = sys.modules["playlist"]
    p.trackCount = lambda: len(plist)
    p.getTrackName = lambda i: plist[i - 1]["name"]
    p.setTrackName = lambda i, n: plist[i - 1].__setitem__("name", n)
    p.getTrackColor = lambda i: plist[i - 1]["color"]
    p.setTrackColor = lambda i, col: plist[i - 1].__setitem__("color", col)
    p.isTrackMuted = lambda i: plist[i - 1]["mute"]
    p.muteTrack = lambda i: plist[i - 1].__setitem__("mute", not plist[i - 1]["mute"])
    p.isTrackSolo = lambda i: plist[i - 1]["solo"]
    p.soloTrack = lambda i: plist[i - 1].__setitem__("solo", not plist[i - 1]["solo"])
    state["markers"] = []
    sys.modules["arrangement"].addAutoTimeMarker = lambda t, n: state["markers"].append((t, n))
