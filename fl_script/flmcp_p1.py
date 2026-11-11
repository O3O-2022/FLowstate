"""Extended handlers: batch + undo, plugins, mixer FX/EQ/routing, playlist,
markers, patterns and channel extras.

Crash safety: FL Studio crashes (not raises) when a plugins.* function is
called on a channel or mixer slot without a plugin. Every plugin access goes
through _plugin_target(), which checks plugins.isValid() first.
"""

from flmcp_core import (WRITES, RpcError, call, color_to_hex, fl, hex_to_color,
                        lin_to_db, rpc, solve_fader)

MIXER_SLOTS = 10


# ------------------------------------------------------------ batch / undo
def _checkpoint(name):
    general, midi = fl("general"), fl("midi")
    flags = (midi.UF_EEPR | midi.UF_PL | midi.UF_Knob | midi.UF_Plugin)
    general.saveUndo(str(name)[:60], flags)


@rpc("batch")
def _batch(p):
    ops = p.get("ops") or []
    if not isinstance(ops, list) or not ops:
        raise RpcError("ops must be a non-empty list")
    if any(op.get("method") == "batch" for op in ops):
        raise RpcError("batches cannot be nested")
    if any(op.get("method") in WRITES for op in ops):
        try:
            _checkpoint(p.get("undo_name") or "Claude edit")
        except Exception:
            pass
    stop = p.get("stop_on_error", True)
    results = []
    for op in ops:
        try:
            results.append({"result": call(op.get("method"), op.get("params"))})
        except Exception as e:
            results.append({"error": "%s" % e})
            if stop:
                break
    return results


@rpc("undo.checkpoint")
def _undo_checkpoint(p):
    _checkpoint(p.get("name") or "Claude checkpoint")
    return _undo_status({})


@rpc("undo.status")
def _undo_status(p):
    g = fl("general")
    return {"count": g.getUndoHistoryCount(), "position": g.getUndoHistoryPos(),
            "last": g.getUndoLevelHint()}


@rpc("undo.undo")
def _undo(p):
    g = fl("general")
    for _ in range(max(1, int(p.get("steps", 1)))):
        g.undoUp()
    return _undo_status({})


@rpc("undo.redo")
def _redo(p):
    g = fl("general")
    for _ in range(max(1, int(p.get("steps", 1)))):
        g.undoDown()
    return _undo_status({})


# ------------------------------------------------------------------ plugins
def _plugin_target(p):
    """Return (index, slot) for a channel generator or a mixer effect slot,
    after making sure a plugin is really there."""
    plugins = fl("plugins")
    if "channel" in p:
        index, slot = int(p["channel"]), -1
        if not 0 <= index < fl("channels").channelCount():
            raise RpcError("channel out of range: %d" % index)
    elif "mixer_track" in p:
        index, slot = int(p["mixer_track"]), int(p.get("slot", 0))
        if not 0 <= index < fl("mixer").trackCount():
            raise RpcError("mixer track out of range: %d" % index)
        if not 0 <= slot < MIXER_SLOTS:
            raise RpcError("slot must be 0..9")
    else:
        raise RpcError("give channel, or mixer_track and slot")
    if not plugins.isValid(index, slot):
        where = ("channel %d" % index if slot < 0
                 else "mixer track %d slot %d" % (index, slot))
        raise RpcError("no plugin on %s (sampler channels and empty slots "
                       "have no plugin parameters)" % where)
    return index, slot


def _plugin_info(index, slot):
    plugins = fl("plugins")
    info = {"name": plugins.getPluginName(index, slot),
            "user_name": plugins.getPluginName(index, slot, True),
            "param_count": plugins.getParamCount(index, slot)}
    try:
        info["preset_count"] = plugins.getPresetCount(index, slot)
    except Exception:
        pass
    return info


@rpc("plugins.list")
def _plugins_list(p):
    """Every plugin in the project: channel generators and mixer effects."""
    plugins, channels, mixer = fl("plugins"), fl("channels"), fl("mixer")
    gens = []
    for i in range(channels.channelCount()):
        entry = {"channel": i, "channel_name": channels.getChannelName(i)}
        if plugins.isValid(i, -1):
            entry.update(_plugin_info(i, -1))
        else:
            entry["name"] = None  # sampler / audio clip: no plugin
        gens.append(entry)
    fx = []
    for t in range(mixer.trackCount()):
        for s in range(MIXER_SLOTS):
            if plugins.isValid(t, s):
                e = {"mixer_track": t, "track_name": mixer.getTrackName(t),
                     "slot": s}
                e.update(_plugin_info(t, s))
                try:
                    e["mix"] = mixer.getPluginMixLevel(t, s)
                    e["enabled"] = bool(mixer.getPluginMuteState(t, s))
                except Exception:
                    pass
                fx.append(e)
    return {"generators": gens, "effects": fx}


@rpc("plugins.params")
def _plugins_params(p):
    """Named parameters of one plugin, optionally filtered by a search text."""
    plugins = fl("plugins")
    index, slot = _plugin_target(p)
    query = str(p.get("query", "")).lower()
    offset, limit = int(p.get("offset", 0)), min(int(p.get("limit", 200)), 1000)
    out, total = [], plugins.getParamCount(index, slot)
    matched = 0
    for i in range(total):
        name = plugins.getParamName(i, index, slot)
        if not name or name.startswith("Param ") and name[6:].isdigit():
            continue
        if query and query not in name.lower():
            continue
        matched += 1
        if matched <= offset or len(out) >= limit:
            continue
        out.append({"index": i, "name": name,
                    "value": round(plugins.getParamValue(i, index, slot), 5),
                    "display": plugins.getParamValueString(i, index, slot)})
    return {"plugin": plugins.getPluginName(index, slot), "total_params": total,
            "matched": matched, "params": out}


def _find_param(plugins, index, slot, p):
    if "param" in p:
        i = int(p["param"])
        if not 0 <= i < plugins.getParamCount(index, slot):
            raise RpcError("param index out of range: %d" % i)
        return i
    name = str(p.get("param_name", "")).lower()
    if not name:
        raise RpcError("give param (index) or param_name")
    exact, partial = None, []
    for i in range(plugins.getParamCount(index, slot)):
        n = (plugins.getParamName(i, index, slot) or "").lower()
        if n == name:
            exact = i
            break
        if name in n:
            partial.append(i)
    if exact is not None:
        return exact
    if len(partial) == 1:
        return partial[0]
    if not partial:
        raise RpcError("no parameter named like '%s'" % name)
    raise RpcError("'%s' matches several parameters: %s" % (name, ", ".join(
        plugins.getParamName(i, index, slot) for i in partial[:12])))


@rpc("plugins.set_param", write=True)
def _plugins_set_param(p):
    plugins = fl("plugins")
    index, slot = _plugin_target(p)
    i = _find_param(plugins, index, slot, p)
    value = float(p["value"])
    if not 0.0 <= value <= 1.0:
        raise RpcError("value is normalized: 0.0 .. 1.0")
    plugins.setParamValue(value, i, index, slot)
    return {"index": i, "name": plugins.getParamName(i, index, slot),
            "value": round(plugins.getParamValue(i, index, slot), 5),
            "display": plugins.getParamValueString(i, index, slot)}


@rpc("plugins.preset", write=True)
def _plugins_preset(p):
    plugins = fl("plugins")
    index, slot = _plugin_target(p)
    steps = int(p.get("steps", 1))
    for _ in range(abs(steps)):
        (plugins.nextPreset if steps > 0 else plugins.prevPreset)(index, slot)
    return _plugin_info(index, slot)


# -------------------------------------------------------------------- mixer
def _track(p, key="index"):
    i = int(p[key])
    if not 0 <= i < fl("mixer").trackCount():
        raise RpcError("mixer track out of range: %d" % i)
    return i


def _eq(i):
    m = fl("mixer")
    bands = []
    for b in range(m.getEqBandCount()):
        bands.append({"band": b,
                      "gain_db": round(m.getEqGain(i, b, 1), 2),
                      "freq_hz": round(m.getEqFrequency(i, b, 1), 1),
                      "gain": round(m.getEqGain(i, b), 4),
                      "freq": round(m.getEqFrequency(i, b), 4),
                      "bandwidth": round(m.getEqBandwidth(i, b), 4)})
    return bands


@rpc("mixer.detail")
def _mixer_detail(p):
    m, plugins = fl("mixer"), fl("plugins")
    i = _track(p)
    slots = []
    for s in range(MIXER_SLOTS):
        if plugins.isValid(i, s):
            slots.append({"slot": s, "name": plugins.getPluginName(i, s),
                          "user_name": plugins.getPluginName(i, s, True),
                          "mix": m.getPluginMixLevel(i, s),
                          "enabled": bool(m.getPluginMuteState(i, s))})
    routes = []
    for d in range(m.trackCount()):
        if d != i and m.getRouteSendActive(i, d):
            routes.append({"to": d, "to_name": m.getTrackName(d),
                           "level": round(m.getRouteToLevel(i, d), 4)})
    return {"index": i, "name": m.getTrackName(i),
            "color": color_to_hex(m.getTrackColor(i)),
            "volume": m.getTrackVolume(i), "volume_db": round(m.getTrackVolume(i, 1), 2),
            "pan": m.getTrackPan(i), "stereo_sep": m.getTrackStereoSep(i),
            "muted": bool(m.isTrackMuted(i)), "solo": bool(m.isTrackSolo(i)),
            "fx_enabled": bool(m.isTrackSlotsEnabled(i)),
            "eq": _eq(i), "effects": slots, "routes": routes}


@rpc("mixer.set_volume_db", write=True)
def _mixer_set_db(p):
    m = fl("mixer")
    i = _track(p)
    db = float(p["db"])
    if not -60.0 <= db <= 5.6:
        raise RpcError("db must be between -60 and +5.6")
    solve_fader(lambda v: m.setTrackVolume(i, v), lambda: m.getTrackVolume(i, 1), db)
    return {"index": i, "volume": m.getTrackVolume(i),
            "volume_db": round(m.getTrackVolume(i, 1), 2)}


@rpc("mixer.set_extra", write=True)
def _mixer_set_extra(p):
    m = fl("mixer")
    i = _track(p)
    if "color" in p:
        m.setTrackColor(i, hex_to_color(p["color"]))
    if "stereo_sep" in p:
        m.setTrackStereoSep(i, max(-1.0, min(1.0, float(p["stereo_sep"]))))
    if "fx_enabled" in p:
        m.enableTrackSlots(i, bool(p["fx_enabled"]))
    return _mixer_detail({"index": i})


@rpc("mixer.route", write=True)
def _mixer_route(p):
    m = fl("mixer")
    src, dst = _track(p, "from"), _track(p, "to")
    if src == dst:
        raise RpcError("cannot route a track to itself")
    if "enabled" in p:
        m.setRouteTo(src, dst, bool(p["enabled"]))
    if "level" in p:
        m.setRouteToLevel(src, dst, float(p["level"]))
    m.afterRoutingChanged()
    return {"from": src, "to": dst, "enabled": bool(m.getRouteSendActive(src, dst)),
            "level": round(m.getRouteToLevel(src, dst), 4)}


@rpc("mixer.set_eq", write=True)
def _mixer_set_eq(p):
    m = fl("mixer")
    i = _track(p)
    b = int(p["band"])
    if not 0 <= b < m.getEqBandCount():
        raise RpcError("band must be 0..%d" % (m.getEqBandCount() - 1))
    if "gain_db" in p:
        target = max(-18.0, min(18.0, float(p["gain_db"])))
        solve_fader(lambda v: m.setEqGain(i, b, v), lambda: m.getEqGain(i, b, 1), target)
    if "freq_hz" in p:
        hz = max(20.0, min(20000.0, float(p["freq_hz"])))
        solve_fader(lambda v: m.setEqFrequency(i, b, v),
                    lambda: m.getEqFrequency(i, b, 1), hz)
    if "bandwidth" in p:
        m.setEqBandwidth(i, b, max(0.0, min(1.0, float(p["bandwidth"]))))
    return _eq(i)[b]


@rpc("mixer.set_slot", write=True)
def _mixer_set_slot(p):
    m = fl("mixer")
    i, s = _plugin_target({"mixer_track": p["mixer_track"], "slot": p["slot"]})
    if "mix" in p:
        m.setPluginMixLevel(i, s, max(0.0, min(1.0, float(p["mix"]))))
    if "enabled" in p and bool(p["enabled"]) != bool(m.getPluginMuteState(i, s)):
        m.setPluginMuteState(i, s, bool(p["enabled"]))
    return {"mixer_track": i, "slot": s, "mix": m.getPluginMixLevel(i, s),
            "enabled": bool(m.getPluginMuteState(i, s))}


@rpc("mixer.peaks")
def _mixer_peaks(p):
    """Instant peak level of tracks in dBFS (sample it repeatedly while playing)."""
    m = fl("mixer")
    idx = p.get("tracks") or list(range(m.trackCount()))
    return {str(i): lin_to_db(m.getTrackPeaks(int(i), 2)) for i in idx}


# ----------------------------------------------------------------- playlist
def _pl_track(p):
    i = int(p["index"])
    if not 1 <= i <= fl("playlist").trackCount():
        raise RpcError("playlist track must be 1..%d" % fl("playlist").trackCount())
    return i


def _pl_info(i):
    pl = fl("playlist")
    return {"index": i, "name": pl.getTrackName(i),
            "color": color_to_hex(pl.getTrackColor(i)),
            "muted": bool(pl.isTrackMuted(i)), "solo": bool(pl.isTrackSolo(i))}


@rpc("playlist.list")
def _pl_list(p):
    pl = fl("playlist")
    out = []
    for i in range(1, pl.trackCount() + 1):
        info = _pl_info(i)
        if p.get("all") or info["name"] != "Track %d" % i or info["muted"] or info["solo"]:
            out.append(info)
    return {"track_count": pl.trackCount(), "tracks": out}


@rpc("playlist.set", write=True)
def _pl_set(p):
    pl = fl("playlist")
    i = _pl_track(p)
    if "name" in p:
        pl.setTrackName(i, str(p["name"]))
    if "color" in p:
        pl.setTrackColor(i, hex_to_color(p["color"]))
    if "muted" in p and bool(p["muted"]) != bool(pl.isTrackMuted(i)):
        pl.muteTrack(i)
    if "solo" in p and bool(p["solo"]) != bool(pl.isTrackSolo(i)):
        pl.soloTrack(i)
    return _pl_info(i)


@rpc("markers.add", write=True)
def _markers_add(p):
    general, arr = fl("general"), fl("arrangement")
    ppq = general.getRecPPQ()
    beats_per_bar = int(p.get("beats_per_bar", 4))
    ticks = int(round((float(p["bar"]) - 1) * beats_per_bar * ppq))
    arr.addAutoTimeMarker(ticks, str(p.get("name", "")))
    return {"bar": p["bar"], "ticks": ticks, "name": p.get("name", "")}


@rpc("project.info")
def _project_info(p):
    g = fl("general")
    info = {"title": g.getProjectTitle(), "author": g.getProjectAuthor(),
            "genre": g.getProjectGenre(), "ppq": g.getRecPPQ(),
            "changed": bool(g.getChangedFlag()),
            "song_length_bars": fl("transport").getSongLength(3)}
    return info


@rpc("project.time_signature", write=True)
def _time_sig(p):
    g = fl("general")
    g.setNumerator(int(p["numerator"]))
    g.setDenominator(int(p["denominator"]))
    return {"numerator": int(p["numerator"]), "denominator": int(p["denominator"])}


# ----------------------------------------------------------------- patterns
@rpc("patterns.set", write=True)
def _pt_set(p):
    pt = fl("patterns")
    i = int(p["index"])
    if not 1 <= i <= pt.patternMax():
        raise RpcError("pattern must be 1..%d" % pt.patternMax())
    if "name" in p:
        pt.setPatternName(i, str(p["name"]))
    if "color" in p:
        pt.setPatternColor(i, hex_to_color(p["color"]))
    if "length_beats" in p:
        pt.setPatternLength(i, int(p["length_beats"]))
    return {"index": i, "name": pt.getPatternName(i),
            "color": color_to_hex(pt.getPatternColor(i)),
            "length_beats": pt.getPatternLength(i)}


@rpc("patterns.create", write=True)
def _pt_create(p):
    pt, midi = fl("patterns"), fl("midi")
    pt.findFirstNextEmptyPat(midi.FFNEP_DontPromptName)
    i = pt.patternNumber()
    if "name" in p:
        pt.setPatternName(i, str(p["name"]))
    if "color" in p:
        pt.setPatternColor(i, hex_to_color(p["color"]))
    return {"index": i, "name": pt.getPatternName(i)}


@rpc("patterns.clone", write=True)
def _pt_clone(p):
    pt = fl("patterns")
    pt.clonePattern(int(p["index"]))
    return {"index": pt.patternNumber(), "name": pt.getPatternName(pt.patternNumber())}


# ----------------------------------------------------------------- channels
def _chan(p):
    i = int(p["index"])
    if not 0 <= i < fl("channels").channelCount():
        raise RpcError("channel index out of range: %d" % i)
    return i


CHANNEL_TYPES = {0: "sampler", 1: "hybrid", 2: "plugin", 3: "layer",
                 4: "audio_clip", 5: "automation_clip"}


@rpc("channels.detail")
def _ch_detail(p):
    c = fl("channels")
    i = _chan(p)
    info = {"index": i, "name": c.getChannelName(i),
            "type": CHANNEL_TYPES.get(c.getChannelType(i), "other"),
            "volume": c.getChannelVolume(i), "pan": c.getChannelPan(i),
            "pitch_cents": c.getChannelPitch(i, 1), "global_swing": c.getSwing(),
            "mixer_track": c.getTargetFxTrack(i), "muted": bool(c.isChannelMuted(i)),
            "solo": bool(c.isChannelSolo(i))}
    try:
        info["volume_db"] = round(c.getChannelVolume(i, 1), 2)
    except Exception:
        pass
    if fl("plugins").isValid(i, -1):
        info["plugin"] = fl("plugins").getPluginName(i, -1)
    return info


@rpc("channels.set_extra", write=True)
def _ch_set_extra(p):
    c = fl("channels")
    i = _chan(p)
    if "pitch_cents" in p:
        c.setChannelPitch(i, float(p["pitch_cents"]), 1)
    if "swing" in p:
        # Swing is global (channel rack), not per channel.
        c.setSwing(max(0.0, min(1.0, float(p["swing"]))))
    if "solo" in p and bool(p["solo"]) != bool(c.isChannelSolo(i)):
        c.soloChannel(i)
    if "volume_db" in p:
        db = float(p["volume_db"])
        solve_fader(lambda v: c.setChannelVolume(i, v),
                    lambda: c.getChannelVolume(i, 1), db)
    return _ch_detail({"index": i})


STEP_PARAMS = {"pitch": 0, "velocity": 1, "release": 2, "fine_pitch": 3,
               "pan": 4, "mod_x": 5, "mod_y": 6, "shift": 7}


@rpc("channels.set_step_params", write=True)
def _ch_step_params(p):
    """Per-step values, e.g. {"index":0, "param":"velocity", "values":{"0":100,"4":80}}."""
    c, pt = fl("channels"), fl("patterns")
    i = _chan(p)
    param = STEP_PARAMS.get(p["param"])
    if param is None:
        raise RpcError("param must be one of " + ", ".join(STEP_PARAMS))
    pat = int(p.get("pattern", pt.patternNumber()))
    for step, value in dict(p["values"]).items():
        c.setStepParameterByIndex(i, pat, int(step), param, int(value))
    return {"index": i, "pattern": pat, "param": p["param"], "count": len(p["values"])}


@rpc("pianoroll.open")
def _pianoroll_open(p):
    """Select a channel (and pattern) and bring its piano roll to the front,
    ready for the 'FLowstate' piano roll script."""
    c, pt, ui, midi = fl("channels"), fl("patterns"), fl("ui"), fl("midi")
    i = _chan(p)
    if "pattern" in p:
        pt.jumpToPattern(int(p["pattern"]))
    c.selectOneChannel(i)
    # Selecting a channel does not retarget an already open piano roll;
    # opening the channel's note event editor in piano roll mode does.
    ui.openEventEditor(c.getRecEventId(i) + midi.REC_Chan_PianoRoll, midi.EE_PR)
    ui.showWindow(midi.widPianoRoll)
    ui.setFocused(midi.widPianoRoll)
    return {"channel": i, "channel_name": c.getChannelName(i),
            "pattern": pt.patternNumber(),
            "focused": bool(ui.getFocused(midi.widPianoRoll))}


@rpc("channels.prepare_clone")
def _ch_prepare_clone(p):
    """Select one channel and focus the channel rack, so the MCP server can
    press Alt+C (FL's 'clone channel'; the scripting API cannot add channels)."""
    c, ui, midi, g = fl("channels"), fl("ui"), fl("midi"), fl("general")
    i = _chan(p)
    if not g.safeToEdit():
        raise RpcError("FL is busy (a dialog or menu is open); try again")
    ui.showWindow(midi.widChannelRack)
    c.selectOneChannel(i)
    ui.setFocused(midi.widChannelRack)
    return {"count": c.channelCount(), "selected": c.selectedChannel(),
            "focused": bool(ui.getFocused(midi.widChannelRack))}


@rpc("channels.audition")
def _ch_audition(p):
    """Play one note on a channel (note on now; send velocity 0 to stop)."""
    c = fl("channels")
    i = _chan(p)
    c.midiNoteOn(i, int(p.get("note", 60)), int(p.get("velocity", 100)))
    return True
