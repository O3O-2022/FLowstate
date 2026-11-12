"""MCP server exposing FL Studio to Claude."""

from __future__ import annotations

import time
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import (__version__, arrange, audio_guard, instruments, midifile, mixdoctor,
               pianoroll, songs, theory, winkeys)
from .client import FLBridgeError, FLClient

mcp = MCPServer(
    "flowstate",
    version=__version__,
    instructions=(
        "Tools to control a running FL Studio instance. Start with "
        "fl_project_snapshot to see channels, mixer tracks and patterns. "
        "Channel and mixer indexes are 0-based; mixer track 0 is Master. "
        "Volumes are FL's normalized 0..1 values (mixer: 0.8 = 0 dB, "
        "channel: 0.78 = default). Pan is -1 (left) .. 1 (right). "
        "Prefer dB tools (fl_mixer_set_volume_db, fl_mixer_eq) over raw values. "
        "Group related edits with fl_batch (one round trip). FL's own undo "
        "history does not record changes made through scripting; mix fixes "
        "from fl_mix_fix can be reverted with fl_mix_undo. To check a mix, "
        "use fl_mix_doctor. "
        "For anything without a dedicated tool, use fl_api_list and fl_api_call "
        "(plugin calls are checked first, because FL crashes on empty slots)."
    ),
)

_client = FLClient()


def _call(method: str, **params: Any) -> Any:
    try:
        try:
            return _client.call(method, **params)
        except FLBridgeError:
            # A startup warning in FL blocks the script; close it and retry once.
            if not songs.dismiss_startup_dialogs():
                raise
            time.sleep(1.0)
            return _client.call(method, **params)
    except FLBridgeError as e:
        # ToolError messages reach Claude; other exceptions are hidden.
        raise ToolError(str(e)) from None


def _guard_sound() -> None:
    msg = audio_guard.check()
    if msg:
        raise ToolError(msg)


def _clean(**kw: Any) -> dict[str, Any]:
    return {k: v for k, v in kw.items() if v is not None}


# ---------------------------------------------------------------- general
@mcp.tool()
def fl_ping() -> dict:
    """Check that FL Studio is reachable; returns FL and bridge versions."""
    return _call("ping")


@mcp.tool()
def fl_project_snapshot() -> dict:
    """Return transport state, all channels, named mixer tracks and patterns."""
    return _call("project.snapshot")


@mcp.tool()
def fl_show_hint(text: str) -> bool:
    """Show a short message in FL Studio's hint bar."""
    return _call("ui.hint", text=text)


# -------------------------------------------------------------- transport
@mcp.tool()
def fl_transport(action: Literal["play", "stop", "record", "status"]) -> dict:
    """Play, stop or toggle recording, or read transport status.

    'play' while already playing pauses in FL Studio.
    """
    if action in ("play", "record"):
        _guard_sound()
    method = {"play": "transport.start", "stop": "transport.stop",
              "record": "transport.record", "status": "transport.status"}[action]
    return _call(method)


@mcp.tool()
def fl_set_loop_mode(mode: Literal["pattern", "song"]) -> dict:
    """Switch between pattern mode and song mode."""
    return _call("transport.set_loop_mode", mode=mode)


@mcp.tool()
def fl_set_position(bar: float | None = None, ms: int | None = None) -> dict:
    """Move the playhead to a 1-based bar (4/4 assumed) or a time in milliseconds."""
    return _call("transport.set_position", **_clean(bar=bar, ms=ms))


@mcp.tool()
def fl_tempo(bpm: float | None = None) -> dict:
    """Get the project tempo, or set it when bpm is given (10-522)."""
    if bpm is None:
        return _call("tempo.get")
    return _call("tempo.set", bpm=bpm)


# --------------------------------------------------------------- channels
@mcp.tool()
def fl_channels_list() -> list:
    """List channel rack channels with name, volume, pan, mute, color, mixer track."""
    return _call("channels.list")


@mcp.tool()
def fl_channel_set(index: int, name: str | None = None, volume: float | None = None,
                   pan: float | None = None, muted: bool | None = None,
                   color: str | None = None, mixer_track: int | None = None) -> dict:
    """Change one channel. color is '#RRGGBB'. Only given fields are changed."""
    return _call("channels.set", **_clean(index=index, name=name, volume=volume, pan=pan,
                                          muted=muted, color=color,
                                          mixer_track=mixer_track))


@mcp.tool()
def fl_channel_steps(index: int, steps: list[bool] | None = None,
                     length: int = 16) -> list:
    """Read or write a channel's step sequencer in the current pattern.

    Pass steps (e.g. 16 booleans) to write them; omit to read `length` steps.
    """
    if steps is None:
        return _call("channels.get_steps", index=index, length=length)
    return _call("channels.set_steps", index=index, steps=steps)


# ------------------------------------------------------------------ mixer
@mcp.tool()
def fl_mixer_list(include_unnamed: bool = False) -> list:
    """List mixer tracks (Master plus named ones unless include_unnamed)."""
    return _call("mixer.list", include_unnamed=include_unnamed)


@mcp.tool()
def fl_mixer_set(index: int, name: str | None = None, volume: float | None = None,
                 pan: float | None = None, muted: bool | None = None,
                 solo: bool | None = None) -> dict:
    """Change one mixer track. Only given fields are changed."""
    return _call("mixer.set", **_clean(index=index, name=name, volume=volume, pan=pan,
                                       muted=muted, solo=solo))


# --------------------------------------------------------------- patterns
@mcp.tool()
def fl_patterns_list() -> dict:
    """List patterns (1-based) and the currently selected one."""
    return _call("patterns.list")


@mcp.tool()
def fl_pattern_select(index: int) -> dict:
    """Select a pattern by its 1-based number."""
    return _call("patterns.select", index=index)


# ------------------------------------------------------------ raw FL API
@mcp.tool()
def fl_api_list(module: str | None = None) -> list:
    """List FL scripting API modules, or the functions in one module.

    Modules: transport, mixer, channels, patterns, playlist, arrangement,
    plugins, ui, general, device.
    """
    return _call("api.list", **_clean(module=module))


@mcp.tool()
def fl_api_call(module: str, function: str, args: list | None = None) -> Any:
    """Call any FL Studio scripting API function, e.g. module='mixer',
    function='getTrackPeaks', args=[0, 0]. Use fl_api_list to discover names."""
    return _call("api.call", module=module, function=function, args=args or [])


# ---------------------------------------------------------- batch / undo
@mcp.tool()
def fl_batch(ops: list[dict], undo_name: str | None = None,
             stop_on_error: bool = True) -> list:
    """Run many bridge operations in one round trip.

    Note: FL's undo history does not record changes made through scripting,
    so fl_undo cannot be relied on to revert them.

    ops: [{"method": "mixer.set", "params": {"index": 1, "pan": -0.2}}, ...].
    Methods are the bridge names behind the other tools (e.g. tempo.set,
    channels.set, mixer.set_volume_db, mixer.set_eq, plugins.set_param,
    playlist.set, patterns.set, markers.add).
    """
    return _call("batch", ops=ops, stop_on_error=stop_on_error,
                 **_clean(undo_name=undo_name))


@mcp.tool()
def fl_undo(action: Literal["undo", "redo", "status", "checkpoint"] = "undo",
            steps: int = 1, name: str | None = None) -> dict:
    """Undo/redo in FL Studio's own history, read it, or save a checkpoint.

    FL records edits made in its UI, but not mixer or plugin changes made
    through scripting (verified on FL 2026): use fl_mix_undo for mix fixes.
    """
    if action == "status":
        return _call("undo.status")
    if action == "checkpoint":
        return _call("undo.checkpoint", **_clean(name=name))
    return _call("undo." + action, steps=steps)


# -------------------------------------------------------------- plugins
@mcp.tool()
def fl_plugins_list() -> dict:
    """List every plugin: channel generators and mixer effects (track, slot)."""
    return _call("plugins.list")


@mcp.tool()
def fl_plugin_params(channel: int | None = None, mixer_track: int | None = None,
                     slot: int | None = None, query: str | None = None,
                     offset: int = 0, limit: int = 200) -> dict:
    """List a plugin's named parameters with values and display text.

    Target a generator with channel, or an effect with mixer_track + slot.
    query filters by name (e.g. 'cutoff').
    """
    return _call("plugins.params", **_clean(channel=channel, mixer_track=mixer_track,
                                            slot=slot, query=query),
                 offset=offset, limit=limit)


@mcp.tool()
def fl_plugin_set_param(value: float, param: int | None = None,
                        param_name: str | None = None, channel: int | None = None,
                        mixer_track: int | None = None, slot: int | None = None) -> dict:
    """Set one plugin parameter (normalized 0..1) by index or name.

    Returns FL's display text so you can check the real unit (Hz, dB, %).
    """
    return _call("plugins.set_param", value=value, **_clean(
        param=param, param_name=param_name, channel=channel,
        mixer_track=mixer_track, slot=slot))


@mcp.tool()
def fl_plugin_preset(steps: int = 1, channel: int | None = None,
                     mixer_track: int | None = None, slot: int | None = None) -> dict:
    """Step through a plugin's presets (positive = next, negative = previous)."""
    return _call("plugins.preset", steps=steps, **_clean(
        channel=channel, mixer_track=mixer_track, slot=slot))


# ---------------------------------------------------------- mixer (deep)
@mcp.tool()
def fl_mixer_detail(index: int) -> dict:
    """Everything about one mixer track: dB volume, pan, stereo, EQ bands,
    effect slots and routing."""
    return _call("mixer.detail", index=index)


@mcp.tool()
def fl_mixer_set_volume_db(index: int, db: float) -> dict:
    """Set a mixer track fader in dB (-60 .. +5.6)."""
    return _call("mixer.set_volume_db", index=index, db=db)


@mcp.tool()
def fl_mixer_eq(index: int, band: int, gain_db: float | None = None,
                freq_hz: float | None = None, bandwidth: float | None = None) -> dict:
    """Set the built-in 3-band EQ of a mixer track (band 0 low, 1 mid, 2 high).
    gain_db -18..18, freq_hz 20..20000, bandwidth 0..1."""
    return _call("mixer.set_eq", index=index, band=band, **_clean(
        gain_db=gain_db, freq_hz=freq_hz, bandwidth=bandwidth))


@mcp.tool()
def fl_mixer_route(from_track: int, to_track: int, enabled: bool | None = None,
                   level: float | None = None) -> dict:
    """Create/remove a route (send) between mixer tracks and set its level."""
    return _call("mixer.route", **{"from": from_track, "to": to_track},
                 **_clean(enabled=enabled, level=level))


@mcp.tool()
def fl_mixer_style(index: int, color: str | None = None, stereo_sep: float | None = None,
                   fx_enabled: bool | None = None) -> dict:
    """Set a mixer track's color ('#RRGGBB'), stereo separation (-1..1) or
    turn all its effects on/off."""
    return _call("mixer.set_extra", index=index, **_clean(
        color=color, stereo_sep=stereo_sep, fx_enabled=fx_enabled))


@mcp.tool()
def fl_mixer_slot(mixer_track: int, slot: int, mix: float | None = None,
                  enabled: bool | None = None) -> dict:
    """Set an effect slot's wet/dry mix (0..1) or enable/disable it."""
    return _call("mixer.set_slot", mixer_track=mixer_track, slot=slot,
                 **_clean(mix=mix, enabled=enabled))


@mcp.tool()
def fl_mixer_meter(seconds: float = 4.0, tracks: list[int] | None = None,
                   play: bool = True) -> dict:
    """Measure peak levels (dBFS) per mixer track over time while playing.

    Returns max peak and how often each track came within 1 dB of 0 dBFS.
    Starts playback if needed and stops it again afterwards.
    """
    seconds = max(0.5, min(seconds, 60.0))
    if play:
        _guard_sound()
    status = _call("transport.status")
    started = False
    if play and not status["playing"]:
        _call("transport.start")
        started = True
    params = _clean(tracks=tracks)
    maxes: dict[str, float] = {}
    hot: dict[str, int] = {}
    samples = 0
    end = time.monotonic() + seconds
    try:
        while time.monotonic() < end:
            for k, db in _call("mixer.peaks", **params).items():
                maxes[k] = max(maxes.get(k, -200.0), db)
                if db > -1.0:
                    hot[k] = hot.get(k, 0) + 1
            samples += 1
            time.sleep(0.05)
    finally:
        if started:
            _call("transport.stop")
    names = {str(t["index"]): t["name"] for t in _call("mixer.list", include_unnamed=True)}
    report = [{"track": int(k), "name": names.get(k, ""), "peak_db": round(v, 1),
               "near_clip_ratio": round(hot.get(k, 0) / samples, 3)}
              for k, v in maxes.items() if v > -120]
    report.sort(key=lambda r: -r["peak_db"])
    return {"seconds": seconds, "samples": samples, "tracks": report}


# ------------------------------------------------------ channels (deep)
@mcp.tool()
def fl_channel_detail(index: int) -> dict:
    """One channel: type (sampler/plugin/...), plugin, dB volume, pitch, swing."""
    return _call("channels.detail", index=index)


@mcp.tool()
def fl_channel_tune(index: int, pitch_cents: float | None = None,
                    swing: float | None = None, volume_db: float | None = None,
                    solo: bool | None = None) -> dict:
    """Set a channel's pitch (cents), volume in dB, or solo. swing (0..1) is
    the channel rack's global swing and affects all channels."""
    return _call("channels.set_extra", index=index, **_clean(
        pitch_cents=pitch_cents, swing=swing, volume_db=volume_db, solo=solo))


@mcp.tool()
def fl_channel_step_params(index: int, param: Literal[
        "pitch", "velocity", "release", "fine_pitch", "pan", "mod_x", "mod_y", "shift"],
        values: dict[str, int], pattern: int | None = None) -> dict:
    """Set per-step values in the step sequencer, e.g. velocity accents:
    values={"0": 120, "4": 90, "8": 110}. Steps are 0-based."""
    return _call("channels.set_step_params", index=index, param=param, values=values,
                 **_clean(pattern=pattern))


@mcp.tool()
def fl_channel_audition(index: int, note: int = 60, velocity: int = 100) -> bool:
    """Play a note on a channel to hear it (velocity 0 releases the note)."""
    if velocity > 0:
        _guard_sound()
    return _call("channels.audition", index=index, note=note, velocity=velocity)


# ------------------------------------------------- playlist / patterns
@mcp.tool()
def fl_playlist_tracks(all_tracks: bool = False) -> dict:
    """List playlist tracks that are named, muted or soloed (or all of them)."""
    return _call("playlist.list", all=all_tracks)


@mcp.tool()
def fl_playlist_track_set(index: int, name: str | None = None, color: str | None = None,
                          muted: bool | None = None, solo: bool | None = None) -> dict:
    """Rename, color, mute or solo a playlist track (1-based)."""
    return _call("playlist.set", index=index, **_clean(
        name=name, color=color, muted=muted, solo=solo))


@mcp.tool()
def fl_add_marker(bar: float, name: str) -> dict:
    """Add a playlist time marker at a 1-based bar (e.g. 'Chorus' at bar 17)."""
    return _call("markers.add", bar=bar, name=name)


@mcp.tool()
def fl_pattern(action: Literal["create", "set", "clone"], index: int | None = None,
               name: str | None = None, color: str | None = None,
               length_beats: int | None = None) -> dict:
    """Create a new pattern, change one (name/color/length), or clone it."""
    if action == "create":
        return _call("patterns.create", **_clean(name=name, color=color))
    if index is None:
        raise ToolError("index is required for set and clone")
    if action == "clone":
        return _call("patterns.clone", index=index)
    return _call("patterns.set", index=index, **_clean(
        name=name, color=color, length_beats=length_beats))


@mcp.tool()
def fl_project_info() -> dict:
    """Project title, author, genre, song length and whether it has unsaved changes."""
    return _call("project.info")


@mcp.tool()
def fl_time_signature(numerator: int, denominator: int) -> dict:
    """Set the project time signature, e.g. 3/4 or 6/8."""
    return _call("project.time_signature", numerator=numerator, denominator=denominator)


# ------------------------------------------------------- P2: composition
def _apply_notes(channel: int, notes: list[dict], mode: str, pattern: int | None,
                 auto_apply: bool, markers: list[dict] | None = None,
                 range_beats: tuple[float, float] | None = None) -> dict:
    try:
        job_id = pianoroll.write_job(notes, mode, markers, range_beats)
    except ValueError as e:
        raise ToolError(str(e)) from None
    opened = _call("pianoroll.open", index=channel, **_clean(pattern=pattern))
    result = {"job": job_id, "notes": len(notes), "mode": mode, "target": opened}
    if not auto_apply:
        result["next_step"] = ("In FL's piano roll press Ctrl+Alt+Y (or Tools > "
                               "Scripting > FLowstate) to apply.")
        return result
    if not winkeys.run_last_pianoroll_script():
        result["applied"] = False
        result["next_step"] = "Could not focus FL Studio. Is it minimized to the tray?"
        return result
    if pianoroll.wait_for_error():
        result["applied"] = False
        result["next_step"] = "FL reported a script error; nothing was written."
        return result
    result["applied"] = True
    result["note"] = ("If nothing appeared, another piano roll script was run last: "
                      "run Tools > Scripting > FLowstate once.")
    pianoroll.remember(channel, opened["pattern"], pianoroll.clean_notes(notes),
                       mode, range_beats)
    return result


@mcp.tool()
def fl_write_notes(channel: int, notes: list[dict],
                   mode: Literal["replace", "add", "replace_range"] = "replace",
                   pattern: int | None = None, range_start: float | None = None,
                   range_end: float | None = None, auto_apply: bool = True) -> dict:
    """Write notes into a channel's piano roll (current or given pattern).

    notes: [{"pitch": 60 or "C4", "start": beats, "length": beats,
    "velocity": 1..127, optional "pan" 0..1, "slide", "porta", "color" 0..15}].
    mode 'replace' clears the pattern's notes for this channel first; 'add'
    keeps them; 'replace_range' only clears range_start..range_end (beats).
    auto_apply presses Ctrl+Alt+Y in FL for you (focus returns afterwards).
    """
    parsed = [dict(n, pitch=theory.note_number(n["pitch"])) for n in notes]
    rng = (range_start, range_end) if mode == "replace_range" else None
    if mode == "replace_range" and (range_start is None or range_end is None):
        raise ToolError("replace_range needs range_start and range_end")
    return _apply_notes(channel, parsed, mode, pattern, auto_apply, range_beats=rng)


@mcp.tool()
def fl_read_notes(channel: int, pattern: int | None = None) -> dict:
    """Notes Claude has written to a channel's piano roll in this session,
    plus a key/range analysis. FL cannot report notes back to scripts, so
    edits made by hand in FL are not included."""
    if pattern is None:
        pattern = _call("patterns.list")["current"]
    notes = pianoroll.written.get((channel, pattern), [])
    return {"channel": channel, "pattern": pattern, "notes": notes,
            "analysis": theory.analyze_notes(notes),
            "source": "notes written by Claude this session"}


def _theory(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except theory.TheoryError as e:
        raise ToolError(str(e)) from None


@mcp.tool()
def fl_theory(key: str, sevenths: bool = False) -> dict:
    """Scale notes and diatonic chords of a key, e.g. 'A minor', 'F# dorian'."""
    k = _theory(theory.Key.parse, key)
    chords = []
    for d in range(len(k.scale)):
        ch = theory.diatonic_chord(k, d, sevenths)
        chords.append({"degree": d + 1, "notes": [theory.NOTE_NAMES[pc] for pc in
                                                   ch.pitch_classes()]})
    return {"key": str(k), "scale": [theory.NOTE_NAMES[pc] for pc in
                                    sorted(k.pitch_classes(), key=lambda p: (p - k.tonic) % 12)],
            "diatonic_chords": chords,
            "scales_available": list(theory.SCALES),
            "rhythms": list(theory.RHYTHMS), "bass_styles": list(theory.BASS_STYLES),
            "grooves": list(theory.GROOVES)}


@mcp.tool()
def fl_compose_chords(progression: list[str], channel: int | None = None,
                      key: str | None = None, bars_per_chord: float = 1,
                      rhythm: str = "whole", low: str = "E3", high: str = "E5",
                      voices: int = 4, velocity: int = 90, humanize: float = 0.2,
                      mode: Literal["replace", "add"] = "replace",
                      pattern: int | None = None) -> dict:
    """Voice-led chord progression. progression: symbols ('Am7','F','C/E') or
    romans with key ('i','VI','III','VII'). Writes to the channel's piano
    roll when channel is given, otherwise only returns the notes."""
    r = _theory(theory.chord_track, progression, key, bars_per_chord, rhythm,
                theory.note_number(low), theory.note_number(high), voices, velocity,
                humanize)
    out = {"chords": r["chords"], "length_beats": r["length_beats"]}
    if channel is None:
        out["notes"] = r["notes"]
        return out
    out["write"] = _apply_notes(channel, r["notes"], mode, pattern, True)
    return out


@mcp.tool()
def fl_compose_bass(progression: list[str], channel: int | None = None,
                    key: str | None = None, bars_per_chord: float = 1,
                    style: str = "root_fifth", octave: int = 2, velocity: int = 100,
                    mode: Literal["replace", "add"] = "replace",
                    pattern: int | None = None, seed: int | None = None) -> dict:
    """Bass line that follows the chords. style: root, root_fifth, octave,
    walking, syncopated, 808 (long notes for 808 glides)."""
    r = _theory(theory.bass_line, progression, key, bars_per_chord, style, octave,
                velocity, seed)
    if channel is None:
        return r
    return {"length_beats": r["length_beats"],
            "write": _apply_notes(channel, r["notes"], mode, pattern, True)}


@mcp.tool()
def fl_compose_melody(key: str, bars: int = 4, channel: int | None = None,
                      chords: list[str] | None = None, density: float = 0.5,
                      octave: int = 5, contour: Literal["arch", "rise", "fall", "wave"] = "arch",
                      mode: Literal["replace", "add"] = "replace",
                      pattern: int | None = None, seed: int | None = None) -> dict:
    """Singable melody in a key, landing on chord tones when chords are given."""
    r = _theory(theory.melody, key, bars, density, octave, chords, contour, seed)
    if channel is None:
        return r
    return {"length_beats": r["length_beats"],
            "write": _apply_notes(channel, r["notes"], mode, pattern, True)}


_DRUM_ALIASES = {"kick": ["kick", "bd", "bass drum"], "snare": ["snare", "sd"],
                 "clap": ["clap"], "hat": ["hihat", "hi hat", "hat", "hh"],
                 "open_hat": ["open hat", "openhat", "oh"], "ride": ["ride"],
                 "crash": ["crash"], "perc": ["perc", "shaker", "tamb"],
                 "rim": ["rim"]}


@mcp.tool()
def fl_drum_groove(style: str, bars: int = 1, swing: float = 0.0, fill: bool = False,
                   channels_map: dict[str, int] | None = None,
                   write_steps: bool = True, fpc_channel: int | None = None) -> dict:
    """Program a drum groove into the channel rack step sequencer, or, with
    fpc_channel, as notes into a drum plugin like FPC (genre templates).

    style: four_on_floor, boom_bap, trap, lofi, house, drum_and_bass,
    reggaeton, rock. Channels are matched by name (Kick, Snare, Clap, HiHat...)
    unless channels_map gives {"kick": 0, "snare": 3, ...}. Velocities and
    ghost notes are set per step.
    """
    g = _theory(theory.drum_groove, style, bars, swing, fill)
    if fpc_channel is not None:
        # FPC / drum sampler plugins: write the groove as piano roll notes
        # (General MIDI drum numbers, which FPC's default layout follows).
        notes = [{k: v for k, v in n.items() if k != "instrument"} for n in g["notes"]]
        return {"style": style, "bars": bars,
                "write": _apply_notes(fpc_channel, notes, "replace", None, True)}
    if not write_steps:
        return g
    chans = _call("channels.list")
    mapping = dict(channels_map or {})
    for inst in g["steps"]:
        if inst in mapping:
            continue
        for c in chans:
            name = c["name"].lower()
            if inst == "hat" and "open" in name:
                continue
            if any(a in name for a in _DRUM_ALIASES.get(inst, [inst])):
                mapping[inst] = c["index"]
                break
    ops, missing = [], []
    for inst, row in g["steps"].items():
        if inst not in mapping:
            missing.append(inst)
            continue
        idx = mapping[inst]
        ops.append({"method": "channels.set_steps",
                    "params": {"index": idx, "steps": [v > 0 for v in row]}})
        vel = {str(s): int(v) for s, v in enumerate(row) if v > 0}
        if vel:
            ops.append({"method": "channels.set_step_params",
                        "params": {"index": idx, "param": "velocity", "values": vel}})
    if bars > 1:
        cur = _call("patterns.list")["current"]
        ops.insert(0, {"method": "patterns.set",
                       "params": {"index": cur, "length_beats": bars * 4}})
    results = _call("batch", ops=ops, undo_name=f"Claude drums: {style}",
                    stop_on_error=False) if ops else []
    errors = [r["error"] for r in results if "error" in r]
    return {"style": style, "bars": bars, "mapped": mapping, "missing": missing,
            "errors": errors,
            "hint": ("Add channels for missing instruments or pass channels_map."
                     if missing else None)}


@mcp.tool()
def fl_export_midi(tracks: dict[str, list[dict]], filename: str = "claude_idea.mid",
                   bpm: float | None = None) -> dict:
    """Save note lists as a .mid file (one track per key) to drag into FL.
    Notes use the same format as fl_write_notes. Saved in Documents/FL Studio MCP."""
    from .install import documents_dir
    if bpm is None:
        try:
            bpm = _call("tempo.get")["bpm"]
        except ToolError:
            bpm = 120.0
    parsed = {name: [dict(n, pitch=theory.note_number(n["pitch"])) for n in notes]
              for name, notes in tracks.items()}
    safe = "".join(ch for ch in filename if ch not in '<>:"/\\|?*') or "claude_idea.mid"
    if not safe.lower().endswith(".mid"):
        safe += ".mid"
    path = midifile.write_midi(documents_dir() / "FL Studio MCP" / safe, parsed, bpm)
    return {"path": str(path), "tracks": list(parsed), "bpm": bpm}


@mcp.tool()
def fl_analyze_notes(notes: list[dict]) -> dict:
    """Guess key, range and density of a note list."""
    return theory.analyze_notes([dict(n, pitch=theory.note_number(n["pitch"]))
                                 for n in notes])


# ------------------------------------------------------------ new song
@mcp.tool()
def fl_new_song(genre: str = "trap", discard_unsaved: bool = False) -> dict:
    """Start a new song from an FL genre template with instruments, effects
    and a routed mixer ready: trap, hiphop-trap, edm-house, drum & bass,
    dubstep, electro, breakbeat, chillout, chillout-ambient, funk, jazz,
    rock, metal, or basic/empty.

    Refuses when the open project has unsaved changes unless discard_unsaved
    is true (ask the user first!).
    """
    try:
        path = songs.find_template(genre)
    except KeyError as e:
        raise ToolError(str(e)) from None
    try:
        info = _call("project.info")
        if info.get("changed") and not discard_unsaved:
            raise ToolError("The open project has unsaved changes. Ask the user to save, "
                            "or call again with discard_unsaved=true if they agree.")
    except ToolError as e:
        if "unsaved" in str(e):
            raise
    try:
        songs.open_project(path, discard_unsaved, answer_no=lambda: _client.call(
            "api.call", module="ui", function="no", args=[]))
    except RuntimeError as e:
        raise ToolError(str(e)) from None
    for _ in range(40):
        try:
            _client.close()
            snap = _call("project.snapshot")
            break
        except ToolError:
            time.sleep(0.5)
    else:
        raise ToolError("FL did not come back after opening the template.")
    plugins = _call("plugins.list")
    instruments = [{"channel": g["channel"], "name": g["channel_name"],
                    "plugin": g.get("name")} for g in plugins["generators"]]
    pianoroll.written.clear()
    return {"template": path.stem, "tempo": snap["transport"]["tempo"],
            "instruments": instruments,
            "mixer_tracks": [t["name"] for t in snap["mixer"]],
            "hint": ("FPC channels take drum notes (36 kick, 38 snare, 42 hat...). "
                     "Use fl_compose_* with channel= to write parts.")}


# ------------------------------------------------------- add instruments
def _free_mixer_track(exclude: set[int]) -> int | None:
    for t in _call("mixer.list", include_unnamed=True):
        if t["index"] > 0 and t["index"] not in exclude and t["name"].startswith("Insert "):
            return t["index"]
    return None


@mcp.tool()
def fl_add_instrument(role: Literal["bass", "sub", "pad", "chords", "lead", "melody",
                                    "pluck", "keys"],
                      name: str | None = None, source_channel: int | None = None) -> dict:
    """Add a new instrument channel for a role, even to an empty project.

    FL's API cannot create channels, so this clones a synth channel that is
    already in the project (3x Osc preferred, then FLEX, DX10, ...) with FL's
    Alt+C, renames and colors it, gives it its own mixer track and, for
    3x Osc, shapes the sound for the role (saw bass, detuned pad, square
    lead, ...). FL comes to the front for a moment.
    """
    gens = _call("plugins.list")["generators"]
    if source_channel is not None:
        src = next((g for g in gens if g["channel"] == source_channel), None)
        if not src or not src.get("name"):
            raise ToolError(f"channel {source_channel} has no synth plugin to clone")
    else:
        src = instruments.pick_source(gens)
    if src is None:
        raise ToolError("No synth channel to clone in this project. Start from a genre "
                        "template (fl_new_song) or add any synth to the channel rack once.")
    prep = _call("channels.prepare_clone", index=src["channel"])
    if not winkeys.send_shortcut(0x12, 0x43):  # Alt+C: clone channel
        raise ToolError("Could not focus FL Studio to clone the channel.")
    for _ in range(20):
        count = len(_call("channels.list"))
        if count > prep["count"]:
            break
        time.sleep(0.1)
    else:
        raise ToolError("FL did not clone the channel (is a menu or dialog open?).")
    new = src["channel"] + 1  # FL inserts the clone right after the original
    label = name or role.capitalize()
    used = {c["mixer_track"] for c in _call("channels.list") if c.get("mixer_track")}
    track = _free_mixer_track(used)
    ops = [{"method": "channels.set", "params": _clean(
        index=new, name=label, color=instruments.ROLE_COLORS.get(role), mixer_track=track)}]
    if track is not None:
        ops.append({"method": "mixer.set", "params": {"index": track, "name": label}})
        ops.append({"method": "mixer.set_extra", "params": {
            "index": track, "color": instruments.ROLE_COLORS.get(role, "#888888")}})
    for pname, value in instruments.recipe_for(role, src["name"]).items():
        ops.append({"method": "plugins.set_param", "params": {
            "channel": new, "param_name": pname, "value": round(value, 4)}})
    results = _call("batch", ops=ops, undo_name=f"Claude: add {label}", stop_on_error=False)
    errors = [r["error"] for r in results if "error" in r]
    return {"channel": new, "name": label, "role": role, "cloned_from": src["channel_name"],
            "plugin": src["name"], "mixer_track": track,
            "sound": {"3x osc": "synthesized for the role by a 3x Osc recipe",
                      "flex": "FLEX preset of the source, envelope shaped for the role"}
            .get(src["name"].lower(), "copy of the source sound (shape it with "
                 "fl_plugin_set_param)"),
            "errors": errors}


def _drums_to_steps(notes: list[dict], total_steps: int) -> dict[str, list[int]]:
    """Song-builder drum notes -> per-instrument step velocities (16ths)."""
    by_pitch = {v: k for k, v in theory.DRUMS.items()}
    rows: dict[str, list[int]] = {}
    for n in notes:
        inst = by_pitch.get(n["pitch"])
        step = int(round(n["start"] * 4))
        if inst is None or not 0 <= step < total_steps:
            continue
        row = rows.setdefault(inst, [0] * total_steps)
        row[step] = max(row[step], int(n["velocity"]))
    return rows


# --------------------------------------------------------- song builder
@mcp.tool()
def fl_song_plan(genre: str, mood: str | None = None, key: str | None = None,
                 bpm: int | None = None, structure: str | None = None,
                 progression: list[str] | None = None, seed: int | None = None,
                 seconds: float | None = None) -> dict:
    """Preview a full song without touching FL: key, tempo, chord progression,
    sections and duration. genre: lofi, chillout, trap, hiphop, house, edm,
    dnb, reggaeton, pop, rock, phonk (Korean names work too: 퐁크, 로파이...).
    mood: sad, dark, chill, epic, happy, dreamy, uplifting (or 슬픈, 신나는, 몽환).
    structure: clip (16 bars), short, standard, full, edm, loop.
    seconds: target length (e.g. 30); picks structure and tempo to fit.
    Same seed = same song."""
    p = _theory(arrange.plan_song, genre, mood, key, bpm, structure, progression, seed,
                seconds)
    return p.summary()


INSTRUMENT_MODES = {
    "template": "Open FL's genre template (instruments, effects and mixer ready). "
                "Replaces the open project.",
    "existing": "Use only the channels already in the project (yours).",
    "auto": "Keep the project and add any missing instruments automatically "
            "(cloned synths shaped for bass, chords, lead).",
}


@mcp.tool()
def fl_song_questions() -> dict:
    """Questions to ask the user BEFORE making a song, with choices.

    Ask them (as multiple-choice questions if your client supports it), then
    call fl_song_plan to show the plan, and fl_make_song after the user agrees.
    Includes the channels already in the project so the user can pick which
    of their own sounds to use.
    """
    try:
        gens = _call("plugins.list")["generators"]
        channels = [{"channel": g["channel"], "name": g["channel_name"],
                     "plugin": g.get("name") or "sampler"} for g in gens]
    except ToolError:
        channels = []
    return {"questions": [
        {"id": "genre", "question": "What style should the song be?",
         "choices": list(arrange.GENRES)},
        {"id": "mood", "question": "What feeling?",
         "choices": list(arrange.MINOR) + list(arrange.MAJOR)},
        {"id": "tempo", "question": "How fast?",
         "choices": ["genre default", "slower", "faster", "exact BPM"]},
        {"id": "length", "question": "How long / which structure?",
         "choices": list(arrange.STRUCTURES)},
        {"id": "instruments", "question": "Which instruments should I use?",
         "choices": [{"value": k, "description": v} for k, v in INSTRUMENT_MODES.items()]},
        {"id": "roles", "question": "(existing/auto) Which of your channels for drums, "
         "bass, chords and melody? Leave empty to let FLowstate choose.",
         "channels_in_project": channels},
    ], "after": "Summarize the answers, call fl_song_plan, confirm, then fl_make_song."}


@mcp.tool()
def fl_make_song(genre: str, mood: str | None = None, key: str | None = None,
                 bpm: int | None = None, structure: str | None = None,
                 progression: list[str] | None = None, seed: int | None = None,
                 seconds: float | None = None,
                 instruments_mode: Literal["template", "existing", "auto"] = "template",
                 discard_unsaved: bool = False,
                 roles: dict[str, int] | None = None) -> dict:
    """Make a whole song: drums, bass, chords and melody for every section
    (intro, verse, chorus, ...) in one long pattern with section markers.

    Ask the user first (fl_song_questions) unless they already said what they
    want. instruments_mode:
    - "template": open the matching FL genre template (instruments ready).
    - "existing": use only channels already in the project; roles can map
      {"drums": 0, "bass": 2, "chords": 7, "melody": 4}.
    - "auto": keep the project and add missing instruments (fl_add_instrument);
      drum samples on the step sequencer (Kick/Snare/Clap/Hat names) are used
      when there is no drum plugin.
    It does not start playback.
    """
    plan = _theory(arrange.plan_song, genre, mood, key, bpm, structure, progression, seed,
                   seconds)
    added = []
    if instruments_mode == "template":
        g = arrange.resolve_genre(genre)
        inst = fl_new_song(g.template, discard_unsaved)["instruments"]
    else:
        inst = [{"channel": x["channel"], "name": x["channel_name"], "plugin": x.get("name")}
                for x in _call("plugins.list")["generators"]]
    mapping = dict(arrange.map_roles(inst))
    mapping.update(roles or {})
    step_drums = None
    if instruments_mode in ("existing", "auto") and "drums" not in mapping:
        names = {c["index"]: c["name"].lower() for c in _call("channels.list")}
        if any(any(w in n for w in ("kick", "snare", "clap", "hat")) for n in names.values()):
            step_drums = True
    if instruments_mode == "auto":
        for role in ("bass", "chords", "melody"):
            if role not in mapping:
                res = fl_add_instrument("lead" if role == "melody" else role)
                added.append(res)
                mapping[role] = res["channel"]
                # cloning inserts a channel: shift indexes after it
                mapping = {r: (i + 1 if i >= res["channel"] and r != role else i)
                           for r, i in mapping.items()}
    _call("transport.stop")
    _call("transport.set_loop_mode", mode="pattern")
    _call("tempo.set", bpm=plan.bpm)
    current = _call("patterns.list")["current"]
    _call("patterns.set", index=current, length_beats=int(plan.length_beats),
          name=f"{plan.genre} {plan.mood} ({plan.key})")
    written, missing = {}, []
    first = True
    for role in ("chords", "drums", "bass", "melody"):
        notes = plan.parts[role]
        if not notes:
            continue
        if role == "drums" and role not in mapping and step_drums:
            rows = _drums_to_steps(notes, int(plan.length_beats * 4))
            ops = []
            names = {c["index"]: c["name"].lower() for c in _call("channels.list")}
            used = []
            for drum, row in rows.items():
                aliases = _DRUM_ALIASES.get(drum, [drum])
                ch = next((i for i, n in names.items() if any(a in n for a in aliases)
                           and not (drum == "hat" and "open" in n)), None)
                if ch is None:
                    continue
                used.append(drum)
                ops.append({"method": "channels.set_steps",
                            "params": {"index": ch, "steps": [v > 0 for v in row]}})
                ops.append({"method": "channels.set_step_params", "params": {
                    "index": ch, "param": "velocity",
                    "values": {str(s): v for s, v in enumerate(row) if v}}})
            _call("batch", ops=ops, undo_name="Claude drums", stop_on_error=False)
            written["drums"] = {"step_sequencer": used, "applied": True}
            continue
        if role not in mapping:
            missing.append(role)
            continue
        res = _apply_notes(mapping[role], notes, "replace", current, True,
                           markers=plan.markers if first else None)
        first = False
        written[role] = {"channel": mapping[role], "notes": len(notes),
                         "applied": res.get("applied")}
    out = plan.summary()
    out.update({"pattern": current, "instruments_mode": instruments_mode,
                "instruments": mapping, "added_instruments": added, "written": written,
                "missing_roles": missing,
                "next": ("Ask the user to listen (fl_transport play, headphones). "
                         "Then refine: fl_mixer_*, fl_plugin_*, or regenerate a "
                         "part with fl_compose_* using the same key and progression.")})
    return out


# ------------------------------------------------------------ mix doctor
_last_findings: dict[str, mixdoctor.Finding] = {}


@mcp.tool()
def fl_mix_doctor(measure: bool = True, seconds: float = 6.0) -> dict:
    """Check the mix for common problems and propose fixes (nothing changes).

    Looks at every mixer track in use: clipping and headroom, tracks far too
    loud or quiet, kick/bass off-center, missing low cut on parts that don't
    need bass, EQ boosts fighting each other, forgotten solo, no limiter on
    the master, channels without their own mixer track. measure=True plays
    the song for `seconds` to read peak levels (headphones-only mode applies;
    ask the user first). Show the findings, then apply the ones the user
    approves with fl_mix_fix(ids). For loudness (LUFS) and true peak of an
    exported file, use the earshot tools if available.
    """
    channels = _call("channels.list")
    all_tracks = _call("mixer.list", include_unnamed=True)
    used = {0} | {c.get("mixer_track", 0) for c in channels}
    named = {t["index"] for t in all_tracks
             if t["index"] > 0 and not t["name"].startswith("Insert ") and t["name"].strip()}
    wanted = sorted(used | named)[:48]
    res = _call("batch", ops=[{"method": "mixer.detail", "params": {"index": i}}
                              for i in wanted], stop_on_error=False)
    tracks = [r["result"] for r in res if "result" in r]
    peaks, measured = None, {"measured": False}
    if measure:
        try:
            m = fl_mixer_meter(seconds=seconds, tracks=wanted)
            peaks = {t["track"]: t["peak_db"] for t in m["tracks"]}
            peaks.setdefault(0, -200.0)
            measured = {"measured": True, "seconds": m["seconds"],
                        "silent": not any(p > -60 for p in peaks.values())}
        except ToolError as e:
            measured = {"measured": False, "reason": str(e)}
    findings = mixdoctor.diagnose(tracks, channels, peaks)
    _last_findings.clear()
    _last_findings.update({f.id: f for f in findings})
    counts = {s: sum(f.severity == s for f in findings) for s in ("critical", "warning", "info")}
    return {"tracks_checked": len(tracks), "level_check": measured, "summary": counts,
            "findings": [f.public() for f in findings],
            "next": ("Explain the findings in plain words, ask which to fix, then call "
                     "fl_mix_fix with their ids; fl_mix_undo reverts them.")}


@mcp.tool()
def fl_mix_fix(ids: list[str]) -> dict:
    """Apply fixes from the last fl_mix_doctor run (by finding id) and report
    the changed tracks. The previous values are saved so fl_mix_undo can put
    them back. Only call after the user agrees."""
    if not _last_findings:
        raise ToolError("Run fl_mix_doctor first.")
    unknown = [i for i in ids if i not in _last_findings]
    if unknown:
        raise ToolError(f"Unknown finding ids: {', '.join(unknown)}")
    chosen = [_last_findings[i] for i in ids]
    advice = [f.id for f in chosen if not f.ops]
    ops = [op for f in chosen for op in f.ops]
    touched = sorted({op["params"]["index"] for op in ops})
    # FL's undo history does not record changes made through the scripting
    # API, so remember the previous values and restore them ourselves.
    before = {t: _call("mixer.detail", index=t) for t in touched}
    results = _call("batch", ops=ops, undo_name="Claude mix fixes",
                    stop_on_error=False) if ops else []
    errors = [r["error"] for r in results if "error" in r]
    _mix_undo_stack.append(mixdoctor.restore_ops(list(before.values())))
    after = [_call("mixer.detail", index=t) for t in touched]
    return {"applied": [f.id for f in chosen if f.ops], "advice_only": advice,
            "errors": errors,
            "after": [{"index": a["index"], "name": a["name"], "volume_db": a["volume_db"],
                       "pan": a["pan"], "eq": a["eq"]} for a in after],
            "undo": "fl_mix_undo puts these tracks back exactly as they were."}


_mix_undo_stack: list[list[dict]] = []


@mcp.tool()
def fl_mix_undo() -> dict:
    """Revert the last fl_mix_fix: volume, pan, width, solo and EQ of the
    touched mixer tracks go back to their previous values. (FL's own undo
    does not record changes made through its scripting API.)"""
    if not _mix_undo_stack:
        raise ToolError("Nothing to revert: no mix fix was applied in this session.")
    ops = _mix_undo_stack.pop()
    results = _call("batch", ops=ops, undo_name="Claude revert mix fixes",
                    stop_on_error=False)
    errors = [r["error"] for r in results if "error" in r]
    return {"reverted_tracks": sorted({op["params"]["index"] for op in ops}),
            "errors": errors, "remaining_undo_steps": len(_mix_undo_stack)}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
