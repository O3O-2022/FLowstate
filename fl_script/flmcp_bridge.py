"""FL Studio side of the FL Studio MCP bridge.

Runs inside FL Studio's embedded Python (MIDI scripting). FL's sandbox
blocks sockets and file writes, so requests arrive as SysEx on the script's
MIDI input (OnSysEx) and responses leave through device.midiOutSysex. See
flmcp_protocol.py for the framing. Everything runs on FL's main thread.

  request : {"method": "transport.start", "params": {...}}
  response: {"result": ...}  or  {"error": {"message": ...}}
"""

import traceback

import flmcp_protocol as protocol
from flmcp_core import HANDLERS, RpcError, call, rpc, set_logger  # noqa: F401
from flmcp_core import fl as _fl
from flmcp_core import log as _log

BRIDGE_VERSION = "0.4.0"
FL_MODULES = (
    "transport", "mixer", "channels", "patterns", "playlist",
    "arrangement", "plugins", "ui", "general", "device", "launchMapPages",
)


def _tempo():
    mixer = _fl("mixer")
    v = mixer.getCurrentTempo()
    return v / 1000.0 if v > 1000 else float(v)


@rpc("ping")
def _ping(p):
    general = _fl("general")
    info = {"pong": True, "bridge_version": BRIDGE_VERSION,
            "api_version": general.getVersion()}
    try:
        info["fl_version"] = _fl("ui").getVersion()
    except Exception:
        pass
    return info


# -- transport
@rpc("transport.start")
def _t_start(p):
    _fl("transport").start()
    return {"playing": bool(_fl("transport").isPlaying())}


@rpc("transport.stop")
def _t_stop(p):
    _fl("transport").stop()
    return {"playing": False}


@rpc("transport.record")
def _t_record(p):
    _fl("transport").record()
    return {"recording": bool(_fl("transport").isRecording())}


@rpc("transport.status")
def _t_status(p):
    t = _fl("transport")
    return {
        "playing": bool(t.isPlaying()),
        "recording": bool(t.isRecording()),
        "loop_mode": "song" if t.getLoopMode() else "pattern",
        "song_pos_ms": t.getSongPos(0),
        "bar": t.getSongPos(3),
        "step": t.getSongPos(4),
        "tick": t.getSongPos(5),
        "tempo": _tempo(),
    }


@rpc("transport.set_loop_mode")
def _t_loop(p):
    t = _fl("transport")
    want_song = p.get("mode", "song") == "song"
    if bool(t.getLoopMode()) != want_song:
        t.setLoopMode()
    return {"loop_mode": "song" if t.getLoopMode() else "pattern"}


@rpc("transport.set_position")
def _t_setpos(p):
    t = _fl("transport")
    if "bar" in p:
        # 1-based bar, assumes 4 beats per bar.
        ppq = _fl("general").getRecPPQ()
        t.setSongPos(int((float(p["bar"]) - 1) * 4 * ppq), 2)
    elif "ms" in p:
        t.setSongPos(int(p["ms"]), 0)
    else:
        t.setSongPos(float(p.get("fraction", 0.0)))
    return {"song_pos_ms": t.getSongPos(0)}


@rpc("tempo.get")
def _tempo_get(p):
    return {"bpm": _tempo()}


@rpc("tempo.set", write=True)
def _tempo_set(p):
    bpm = float(p["bpm"])
    if not 10.0 <= bpm <= 522.0:
        raise RpcError("bpm must be between 10 and 522")
    general, midi = _fl("general"), _fl("midi")
    general.processRECEvent(midi.REC_Tempo, int(round(bpm * 1000)),
                            midi.REC_Control | midi.REC_UpdateControl)
    return {"bpm": _tempo()}


# -- channels
def _channel_info(i):
    c = _fl("channels")
    info = {"index": i, "name": c.getChannelName(i),
            "volume": c.getChannelVolume(i), "pan": c.getChannelPan(i),
            "muted": bool(c.isChannelMuted(i)),
            "color": "#%06X" % (c.getChannelColor(i) & 0xFFFFFF)}
    try:
        info["mixer_track"] = c.getTargetFxTrack(i)
    except Exception:
        pass
    return info


def _chan_index(p):
    i = int(p["index"])
    if not 0 <= i < _fl("channels").channelCount():
        raise RpcError("channel index out of range: %d" % i)
    return i


@rpc("channels.list")
def _ch_list(p):
    c = _fl("channels")
    return [_channel_info(i) for i in range(c.channelCount())]


@rpc("channels.set", write=True)
def _ch_set(p):
    c, i = _fl("channels"), _chan_index(p)
    if "name" in p:
        c.setChannelName(i, str(p["name"]))
    if "volume" in p:
        c.setChannelVolume(i, float(p["volume"]))
    if "pan" in p:
        c.setChannelPan(i, float(p["pan"]))
    if "muted" in p and bool(p["muted"]) != bool(c.isChannelMuted(i)):
        c.muteChannel(i)
    if "color" in p:
        c.setChannelColor(i, int(str(p["color"]).lstrip("#"), 16))
    if "mixer_track" in p:
        c.setTargetFxTrack(i, int(p["mixer_track"]))
    return _channel_info(i)


@rpc("channels.get_steps")
def _ch_get_steps(p):
    c, i = _fl("channels"), _chan_index(p)
    n = int(p.get("length", 16))
    return [bool(c.getGridBit(i, s)) for s in range(n)]


@rpc("channels.set_steps", write=True)
def _ch_set_steps(p):
    c, i = _fl("channels"), _chan_index(p)
    steps = p["steps"]
    for s, on in enumerate(steps):
        c.setGridBit(i, s, 1 if on else 0)
    return [bool(c.getGridBit(i, s)) for s in range(len(steps))]


# -- mixer
def _track_info(i):
    m = _fl("mixer")
    return {"index": i, "name": m.getTrackName(i),
            "volume": m.getTrackVolume(i), "pan": m.getTrackPan(i),
            "muted": bool(m.isTrackMuted(i)), "solo": bool(m.isTrackSolo(i))}


def _track_index(p):
    i = int(p["index"])
    if not 0 <= i < _fl("mixer").trackCount():
        raise RpcError("mixer track out of range: %d" % i)
    return i


@rpc("mixer.list")
def _mx_list(p):
    m = _fl("mixer")
    include_empty = bool(p.get("include_unnamed", False))
    out = []
    for i in range(m.trackCount()):
        info = _track_info(i)
        name = info["name"]
        default = name in ("", "Master", "Current") or name.startswith("Insert ")
        if include_empty or i == 0 or not default:
            out.append(info)
    return out


@rpc("mixer.set", write=True)
def _mx_set(p):
    m, i = _fl("mixer"), _track_index(p)
    if "name" in p:
        m.setTrackName(i, str(p["name"]))
    if "volume" in p:
        m.setTrackVolume(i, float(p["volume"]))
    if "pan" in p:
        m.setTrackPan(i, float(p["pan"]))
    if "muted" in p and bool(p["muted"]) != bool(m.isTrackMuted(i)):
        m.muteTrack(i)
    if "solo" in p and bool(p["solo"]) != bool(m.isTrackSolo(i)):
        m.soloTrack(i)
    return _track_info(i)


# -- patterns
@rpc("patterns.list")
def _pt_list(p):
    # patternCount() ignores empty patterns, so scan for non-default ones and
    # always include the current pattern.
    pt = _fl("patterns")
    current = pt.patternNumber()
    out, empty_run = [], 0
    for i in range(1, pt.patternMax() + 1):
        if i == current or not pt.isPatternDefault(i):
            out.append({"index": i, "name": pt.getPatternName(i),
                        "length_beats": pt.getPatternLength(i)})
            empty_run = 0
        else:
            empty_run += 1
            if empty_run > 64 and i > current:
                break
    return {"current": current, "patterns": out}


@rpc("patterns.select")
def _pt_select(p):
    pt = _fl("patterns")
    pt.jumpToPattern(int(p["index"]))
    return {"current": pt.patternNumber()}


# -- project snapshot
@rpc("project.snapshot")
def _snapshot(p):
    return {"transport": _t_status({}), "channels": _ch_list({}),
            "mixer": _mx_list({}), "patterns": _pt_list({})}


@rpc("ui.hint")
def _ui_hint(p):
    _fl("ui").setHintMsg(str(p.get("text", "")))
    return True


# -- generic access to the whole FL API
@rpc("api.list")
def _api_list(p):
    mod = p.get("module")
    if not mod:
        return list(FL_MODULES)
    if mod not in FL_MODULES:
        raise RpcError("unknown module: %s" % mod)
    m = _fl(mod)
    out = []
    for name in sorted(dir(m)):
        if name.startswith("_"):
            continue
        doc = (getattr(getattr(m, name), "__doc__", None) or "").strip()
        out.append({"name": name, "doc": doc.splitlines()[0] if doc else ""})
    return out


@rpc("api.call", write=True)
def _api_call(p):
    mod, fn = p["module"], p["function"]
    if mod not in FL_MODULES:
        raise RpcError("unknown module: %s" % mod)
    if fn.startswith("_"):
        raise RpcError("private functions are not callable")
    f = getattr(_fl(mod), fn, None)
    if not callable(f):
        raise RpcError("%s.%s is not a function" % (mod, fn))
    args = list(p.get("args", []))
    if mod == "plugins":
        _guard_plugin_call(fn, args)
    return f(*args)


# Where the plugin index / slot sit in each plugins.* signature.
_PLUGIN_ARG_POS = {"setParamValue": 2, "getParamName": 1, "getParamValue": 1,
                   "getParamValueString": 1}


def _guard_plugin_call(fn, args):
    """FL crashes when plugins.* targets a channel/slot without a plugin."""
    if fn == "isValid":
        return
    pos = _PLUGIN_ARG_POS.get(fn, 0)
    if len(args) <= pos:
        raise RpcError("plugins.%s needs the plugin index argument" % fn)
    index = int(args[pos])
    slot = int(args[pos + 1]) if len(args) > pos + 1 else -1
    if not _fl("plugins").isValid(index, slot):
        raise RpcError("no plugin at index %d slot %d; calling plugins.%s there "
                       "would crash FL Studio" % (index, slot, fn))


# ------------------------------------------------------------------ bridge
class Bridge:
    """Turns incoming SysEx requests into outgoing SysEx responses."""

    def __init__(self, send=None):
        # send(bytes) transmits one SysEx message; inside FL that is
        # device.midiOutSysex.
        self.send = send
        self.inbox = protocol.Assembler(protocol.DIR_REQUEST)
        self.answered = False
        self.reload_requested = False

    def start(self):
        if self.send is None:
            device = _fl("device")
            self.send = lambda msg: device.midiOutSysex(bytes(msg))
        port = None
        try:
            port = _fl("device").getPortNumber()
        except Exception:
            pass
        _log("ready (bridge %s, port %s)" % (BRIDGE_VERSION, port))
        if port is None or port < 0:
            _log("set a Port number on this input and the same number on the "
                 "loopMIDI output, or responses cannot reach Claude")

    def stop(self):
        self.inbox = protocol.Assembler(protocol.DIR_REQUEST)

    def on_sysex(self, data):
        """Handle one SysEx message. Returns True if it belonged to us."""
        if protocol.parse(data) is None:
            return False
        try:
            done = self.inbox.feed(data)
        except ValueError as e:
            _log("dropped corrupt message: %s" % e)
            return True
        if done is not None:
            msg_id, req = done
            resp = self.handle(req)
            if not self.answered:
                self.answered = True
                port = None
                try:
                    port = _fl("device").getPortNumber()
                except Exception:
                    pass
                _log("first request received (%s), answering on output port %s"
                     % (req.get("method") if isinstance(req, dict) else "?", port))
            for chunk in protocol.encode(protocol.DIR_RESPONSE, msg_id, resp):
                self.send(chunk)
        return True

    def handle(self, req):
        try:
            if not isinstance(req, dict):
                raise RpcError("request must be a JSON object")
            if req.get("method") == "bridge.reload":
                # The device script reloads the modules after this answer is sent.
                self.reload_requested = True
                return {"result": {"reloading": True, "from_version": BRIDGE_VERSION}}
            return {"result": call(req.get("method"), req.get("params"))}
        except RpcError as e:
            return {"error": {"message": str(e)}}
        except Exception as e:
            return {"error": {"message": "%s: %s" % (type(e).__name__, e),
                              "trace": traceback.format_exc(limit=3)}}


# Register the extended handlers (plugins, mixer FX, playlist, batch, ...).
import flmcp_p1  # noqa: E402,F401
