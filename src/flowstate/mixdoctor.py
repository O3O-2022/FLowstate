"""Mix Doctor: find common mix problems and propose fixes.

Pure functions over data the server reads from FL (mixer track details,
channels, and optionally peak levels measured while playing), so the rules
can be tested without FL. Each finding carries the bridge operations that fix
it; nothing is applied until the user approves (fl_mix_fix).
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

ROLE_WORDS = [
    ("bus", ("►", "bus", "group", " mix", "premaster")),
    ("kick", ("kick", "bd ")),
    # drum words before "808": "808 Clap" is a clap, "808 Bass" is a bass
    ("snare", ("snare", "clap", "rim")),
    ("hats", ("hat", "cymbal", "ride", "crash", "shaker", "perc", "tamb")),
    ("bass", ("sub", "808", "bass", "reese")),
    ("drums", ("drum", "beat", "fpc", "kit")),
    ("vocal", ("vocal", "vox", "voice")),
    ("fx", ("riser", "fx", "sweep", "impact", "reverse", "noise")),
    ("music", ("pad", "chord", "keys", "piano", "string", "lead", "synth", "pluck",
               "melody", "guitar", "bell", "organ", "arp", "brass")),
]
LOW_CUT_HZ = {"music": 150, "hats": 400, "vocal": 100, "fx": 200, "snare": 120}
SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


def classify(name: str, channel_names: list[str] | None = None) -> str:
    text = " ".join([name] + list(channel_names or [])).lower()
    if name.lower() == "master":
        return "master"
    for role, words in ROLE_WORDS:
        if any(w in f" {text} " for w in words):
            return role
    return "other"


@dataclass
class Finding:
    id: str
    severity: str           # critical | warning | info
    track: int | None
    track_name: str
    problem: str            # what is wrong, plain words
    why: str                # why it matters
    fix: str                # what the fix does
    ops: list[dict] = field(default_factory=list)  # bridge ops; empty = advice only

    def public(self) -> dict:
        return {"id": self.id, "severity": self.severity, "track": self.track,
                "track_name": self.track_name, "problem": self.problem, "why": self.why,
                "fix": self.fix, "auto_fix": bool(self.ops)}


def restore_ops(details: list[dict]) -> list[dict]:
    """Bridge ops that put mixer tracks back to the given mixer.detail state."""
    ops = []
    for d in details:
        t = d["index"]
        ops.append(_vol(t, d["volume_db"]))
        ops.append({"method": "mixer.set", "params": {"index": t, "pan": d["pan"],
                                                     "solo": bool(d.get("solo"))}})
        ops.append({"method": "mixer.set_extra",
                    "params": {"index": t, "stereo_sep": d.get("stereo_sep", 0.0)}})
        for b in d.get("eq", []):
            ops.append({"method": "mixer.set_eq", "params": {
                "index": t, "band": b["band"], "gain_db": b["gain_db"],
                "freq_hz": b["freq_hz"]}})
    return ops


def _vol(track: int, db: float) -> dict:
    return {"method": "mixer.set_volume_db",
            "params": {"index": track, "db": round(max(-60.0, min(5.6, db)), 1)}}


def diagnose(tracks: list[dict], channels: list[dict],
             peaks: dict[int, float] | None = None) -> list[Finding]:
    """tracks: mixer.detail results (Master + tracks in use).
    channels: channels.list results. peaks: {track: max peak dBFS} or None."""
    out: list[Finding] = []
    chans_by_track: dict[int, list[str]] = {}
    for c in channels:
        chans_by_track.setdefault(c.get("mixer_track", 0), []).append(c["name"])
    by_index = {t["index"]: t for t in tracks}
    roles = {t["index"]: classify(t["name"], chans_by_track.get(t["index"]))
             for t in tracks}

    def add(fid, sev, t, problem, why, fix, ops=()):
        name = by_index[t]["name"] if t in by_index else ""
        out.append(Finding(fid, sev, t, name, problem, why, fix, list(ops)))

    # ---- levels (needs a measurement while playing)
    if peaks:
        master_peak = peaks.get(0)
        if master_peak is not None and master_peak >= -0.1:
            cur = by_index.get(0, {}).get("volume_db", 0.0)
            add("master-clipping", "critical", 0,
                f"Master peaks at {master_peak:+.1f} dBFS (clipping).",
                "Clipping distorts the whole song and sounds harsh.",
                "Lower the master fader so peaks land around -6 dBFS.",
                [_vol(0, cur - (master_peak + 6.0))])
        elif master_peak is not None and master_peak > -3.0:
            cur = by_index.get(0, {}).get("volume_db", 0.0)
            add("master-headroom", "warning", 0,
                f"Master peaks at {master_peak:+.1f} dBFS: almost no headroom.",
                "Without headroom, mastering and limiting have no room to work.",
                "Lower the master fader so peaks land around -6 dBFS.",
                [_vol(0, cur - (master_peak + 6.0))])
        active = {t: p for t, p in peaks.items()
                  if t != 0 and t in roles and roles[t] not in ("bus",) and p > -60}
        if len(active) >= 3:
            median = statistics.median(active.values())
            for t, p in active.items():
                cur = by_index[t].get("volume_db", 0.0)
                if p >= 0.0:
                    add(f"clip-{t}", "critical", t,
                        f"Track peaks at {p:+.1f} dBFS (clipping).",
                        "A clipping track distorts before it even reaches the master.",
                        "Lower this track by enough to peak around -6 dBFS.",
                        [_vol(t, cur - (p + 6.0))])
                elif p > median + 8 and roles[t] not in ("kick", "bass"):
                    add(f"loud-{t}", "warning", t,
                        f"Much louder than the rest ({p - median:+.0f} dB above the "
                        "typical track).",
                        "One part covering everything makes the mix feel unbalanced.",
                        "Lower it to sit about 3 dB above the typical track.",
                        [_vol(t, cur - (p - (median + 3)))])
                elif p < median - 18:
                    raise_db = min(9.0, (median - 9) - p)
                    add(f"quiet-{t}", "info", t,
                        f"Very quiet compared with the rest ({p - median:+.0f} dB).",
                        "It may be buried and not heard at all.",
                        f"Raise it by {raise_db:.0f} dB.",
                        [_vol(t, cur + raise_db)])

    # ---- static checks (no playback needed)
    master = by_index.get(0)
    if master is not None:
        names = " ".join(e["name"].lower() for e in master.get("effects", []))
        if not any(w in names for w in ("limiter", "maximus", "compressor", "soft clipper",
                                        "soundgoodizer", "emphasizer", "multiband")):
            add("master-no-limiter", "info", 0,
                "No limiter on the master.",
                "A limiter stops sudden peaks from clipping the final song.",
                "Load Fruity Limiter in a master effect slot (FL's API cannot load "
                "plugins, so this one is manual).")

    for t, info in by_index.items():
        role = roles[t]
        if t == 0 or role == "bus":
            continue
        if info.get("solo"):
            add(f"solo-{t}", "warning", t, "This track is soloed.",
                "Solo mutes everything else; it is easy to forget it is on.",
                "Turn solo off.", [{"method": "mixer.set", "params": {"index": t,
                                                                     "solo": False}}])
        if role in ("kick", "bass"):
            ops = []
            if abs(info.get("pan", 0.0)) > 0.05:
                ops.append({"method": "mixer.set", "params": {"index": t, "pan": 0.0}})
            if abs(info.get("stereo_sep", 0.0)) > 0.05:
                ops.append({"method": "mixer.set_extra",
                            "params": {"index": t, "stereo_sep": 0.0}})
            if ops:
                add(f"center-{t}", "warning", t,
                    "Low end (kick/bass) is panned or widened.",
                    "Bass that is off-center or wide sounds weak on speakers and "
                    "phones and wastes headroom.",
                    "Put it in the center with normal stereo width.", ops)
        cut = LOW_CUT_HZ.get(role)
        if cut and info.get("eq"):
            low = info["eq"][0]
            has_eq_plugin = any("eq" in e["name"].lower() for e in info.get("effects", []))
            if low.get("gain_db", 0.0) > -1.0 and not has_eq_plugin:
                add(f"lowcut-{t}", "info", t,
                    "No low cut on a part that does not need deep bass.",
                    "Low rumble from pads, hats and leads muddies the kick and bass.",
                    f"Turn down the lows below about {cut} Hz with the built-in EQ.",
                    [{"method": "mixer.set_eq", "params": {
                        "index": t, "band": 0, "gain_db": -9.0, "freq_hz": cut}}])

    # boosts fighting for the same frequencies
    boosts = []
    for t, info in by_index.items():
        if t == 0 or roles[t] == "bus":
            continue
        for b in info.get("eq", []):
            if b.get("gain_db", 0.0) >= 2.0:
                boosts.append((t, b))
    seen = set()
    for i, (ta, ba) in enumerate(boosts):
        for tb, bb in boosts[i + 1:]:
            if ta == tb or (tb, ta) in seen:
                continue
            fa, fb = ba["freq_hz"], bb["freq_hz"]
            if fa > 0 and fb > 0 and max(fa, fb) / min(fa, fb) < 1.26:  # ~1/3 octave
                seen.add((ta, tb))
                weaker = tb if bb["gain_db"] <= ba["gain_db"] else ta
                band = bb if weaker == tb else ba
                add(f"eq-overlap-{ta}-{tb}", "warning", weaker,
                    f"Two tracks boost the same frequencies (~{fa:.0f} Hz).",
                    "Boosting one range on several parts makes them mask each other.",
                    "Take back the smaller boost.",
                    [{"method": "mixer.set_eq", "params": {
                        "index": weaker, "band": band["band"], "gain_db": 0.0}}])

    # every channel straight to master
    direct = [c for c in channels if c.get("mixer_track", 0) == 0]
    if len(direct) >= 2:
        add("channels-on-master", "info", None,
            f"{len(direct)} channels play straight into the master "
            f"({', '.join(c['name'] for c in direct[:4])}).",
            "Without their own mixer tracks they cannot be leveled or EQ'd separately.",
            "Give each one its own mixer track (fl_add_instrument does this for new "
            "instruments; for these, route them with fl_channel_set mixer_track=...).")

    out.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.id))
    return out
