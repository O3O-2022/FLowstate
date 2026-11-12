import pytest

from flowstate import client


def test_dedicated_port_preferred():
    outs = ["Microsoft GS Wavetable Synth 0", "loopMIDI Port 1", "FLowstate In 2"]
    ins = ["loopMIDI Port 0", "FLowstate In 1"]
    o, i, label = client.pick_ports(outs, ins)
    # FL answers on the output named like the script's input, so requests and
    # replies share the dedicated FLowstate port.
    assert outs[o].startswith("FLowstate In") and ins[i].startswith("FLowstate In")
    assert label == client.PORT_NAME


def test_legacy_single_port_fallback():
    o, i, label = client.pick_ports(["loopMIDI Port 1"], ["loopMIDI Port 0"])
    assert (o, i, label) == (0, 0, client.LEGACY_PORT)


def test_no_ports_explains_setup():
    with pytest.raises(client.FLBridgeError, match="flowstate-setup"):
        client.pick_ports(["Microsoft GS Wavetable Synth 0"], [])
