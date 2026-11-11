import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fl_script"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_fl  # noqa: E402
import test_bridge  # noqa: E402,F401  (installs the fake FL modules)

from flmcp_core import RpcError, call  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def p1_state():
    state = test_bridge.STATE
    fake_fl.install_p1(state)
    return state


def test_plugin_calls_never_reach_empty_slots(p1_state):
    # Channel 0 is a sampler: FL would crash, the bridge must refuse.
    with pytest.raises(RpcError, match="no plugin"):
        call("plugins.params", {"channel": 0})
    with pytest.raises(RpcError, match="crash"):
        call("api.call", {"module": "plugins", "function": "getPluginName", "args": [0]})
    with pytest.raises(RpcError, match="crash"):
        call("api.call", {"module": "plugins", "function": "setParamValue",
                          "args": [0.5, 0, 0, -1]})
    assert call("api.call", {"module": "plugins", "function": "getPluginName",
                             "args": [1]}) == "3x Osc"


def test_plugins_list_and_params(p1_state):
    lst = call("plugins.list", {})
    assert [g["name"] for g in lst["generators"]] == [None, "3x Osc"]
    assert lst["effects"][0]["name"] == "Fruity Reeverb 2"
    r = call("plugins.params", {"channel": 1, "query": "level"})
    assert [p["name"] for p in r["params"]] == ["Osc 1 level", "Osc 2 level"]
    assert r["matched"] == 2


def test_set_param_by_name(p1_state):
    r = call("plugins.set_param", {"mixer_track": 1, "slot": 0,
                                   "param_name": "wet", "value": 0.25})
    assert r["name"] == "Wet" and r["value"] == 0.25 and r["display"] == "25%"
    with pytest.raises(RpcError, match="several"):
        call("plugins.set_param", {"channel": 1, "param_name": "level", "value": 0.1})
    with pytest.raises(RpcError, match="0.0 .. 1.0"):
        call("plugins.set_param", {"channel": 1, "param": 0, "value": 3})


def test_volume_db_bisection(p1_state):
    r = call("mixer.set_volume_db", {"index": 1, "db": -6})
    assert abs(r["volume_db"] + 6) < 0.05
    r = call("channels.set_extra", {"index": 0, "volume_db": -3})
    assert abs(r["volume_db"] + 3) < 0.05


def test_eq_route_detail(p1_state):
    b = call("mixer.set_eq", {"index": 1, "band": 0, "gain_db": -4.5, "freq_hz": 120})
    assert abs(b["gain_db"] + 4.5) < 0.05 and abs(b["freq_hz"] - 120) < 1
    r = call("mixer.route", {"from": 1, "to": 2, "enabled": True, "level": 0.5})
    assert r["enabled"] and r["level"] == 0.5
    d = call("mixer.detail", {"index": 1})
    assert {x["to"] for x in d["routes"]} == {0, 2}
    assert d["effects"][0]["name"] == "Fruity Reeverb 2"
    assert d["color"].startswith("#") and len(d["color"]) == 7


def test_batch_makes_one_undo_step(p1_state):
    before = len(p1_state["undo"])
    res = call("batch", {"undo_name": "Pan drums", "ops": [
        {"method": "mixer.set", "params": {"index": 1, "pan": -0.2}},
        {"method": "mixer.set", "params": {"index": 2, "pan": 0.2}},
        {"method": "mixer.set", "params": {"index": 99, "pan": 0.2}},
        {"method": "mixer.set", "params": {"index": 1, "pan": 0.9}},
    ]})
    assert len(p1_state["undo"]) == before + 1 and p1_state["undo"][-1] == "Pan drums"
    assert "error" in res[2] and len(res) == 3  # stopped at the error
    reads = call("batch", {"ops": [{"method": "mixer.list", "params": {}}]})
    assert len(p1_state["undo"]) == before + 1  # read-only batch: no checkpoint
    assert reads[0]["result"]


def test_playlist_markers_steps(p1_state):
    names = [t["name"] for t in call("playlist.list", {})["tracks"]]
    assert names == ["Drums"]
    assert call("playlist.set", {"index": 2, "name": "Bass", "color": "#00FF00"})["name"] == "Bass"
    call("markers.add", {"bar": 17, "name": "Chorus"})
    assert p1_state["markers"][-1] == (16 * 4 * 96, "Chorus")
    call("channels.set_step_params", {"index": 0, "param": "velocity",
                                      "values": {"0": 120, "4": 90}})
    assert len(p1_state["step_params"]) == 2
    with pytest.raises(RpcError, match="param must be"):
        call("channels.set_step_params", {"index": 0, "param": "x", "values": {}})
