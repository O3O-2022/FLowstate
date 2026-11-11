"""Live check of the P1 handlers against a running FL Studio.

Every change is reverted at the end. Usage: uv run python scripts/live_p1.py
"""

import json

from flowstate.client import FLBridgeError, FLClient

c = FLClient(timeout=5)


def show(label, value):
    text = json.dumps(value, ensure_ascii=False)
    print(f"{label}: {text[:600]}", flush=True)


def step(label, method, **params):
    try:
        r = c.call(method, **params)
        show(label, r)
        return r
    except FLBridgeError as e:
        print(f"{label}: ERROR {e}", flush=True)
        return None


step("ping", "ping")
step("project.info", "project.info")
step("undo.status", "undo.status")
plugins = step("plugins.list", "plugins.list")
gen = next((g for g in (plugins or {}).get("generators", []) if g.get("name")), None)
if gen:
    step("plugin params", "plugins.params", channel=gen["channel"], limit=8)
step("plugins.params on sampler (must refuse)", "plugins.params", channel=0)
step("guarded api.call (must refuse)", "api.call", module="plugins",
     function="getPluginName", args=[0])

d = step("mixer.detail 1", "mixer.detail", index=1)
if d:
    vol, eq0 = d["volume"], d["eq"][0]
    step("set -6 dB", "mixer.set_volume_db", index=1, db=-6)
    step("eq low -3 dB @ 100 Hz", "mixer.set_eq", index=1, band=0, gain_db=-3, freq_hz=100)
    step("restore", "batch", ops=[
        {"method": "mixer.set", "params": {"index": 1, "volume": vol}},
        {"method": "api.call", "params": {"module": "mixer", "function": "setEqGain",
                                          "args": [1, 0, eq0["gain"]]}},
        {"method": "api.call", "params": {"module": "mixer", "function": "setEqFrequency",
                                          "args": [1, 0, eq0["freq"]]}},
    ])

# Undo: change the pan of track 1 inside a batch (one checkpoint), then undo.
pan = c.call("mixer.detail", index=1)["pan"]
step("batch pan", "batch", undo_name="Claude pan test",
     ops=[{"method": "mixer.set", "params": {"index": 1, "pan": 0.5}}])
step("undo.status after batch", "undo.status")
step("undo", "undo.undo")
after = c.call("mixer.detail", index=1)["pan"]
print(f"pan before={pan} after undo={after} -> undo {'WORKS' if abs(after - pan) < 1e-3 else 'DID NOT restore'}")
if abs(after - pan) >= 1e-3:
    c.call("mixer.set", index=1, pan=pan)

step("playlist.list", "playlist.list")
step("channels.detail 0", "channels.detail", index=0)
step("mixer.peaks", "mixer.peaks", tracks=[0, 1, 2])
