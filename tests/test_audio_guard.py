import pytest

from flowstate import audio_guard


@pytest.mark.parametrize("out,allowed", [
    ("헤드폰 (AMD Bluetooth Render Audio Device)", True),
    ("Headphones (AirPods Pro)", True),
    ("Speaker (Realtek(R) Audio)", False),
    ("스피커 (Realtek(R) Audio)", False),
    ("Windows default device", False),
    ("driver 'Primary sound driver'", False),
])
def test_guard(monkeypatch, out, allowed):
    monkeypatch.setenv("FLOWSTATE_HEADPHONES_ONLY", "1")
    monkeypatch.setattr(audio_guard, "fl_output", lambda: out)
    assert (audio_guard.check() is None) == allowed


def test_guard_off_by_default(monkeypatch):
    monkeypatch.delenv("FLOWSTATE_HEADPHONES_ONLY", raising=False)
    monkeypatch.setattr(audio_guard, "fl_output", lambda: "Speaker (Realtek(R) Audio)")
    assert audio_guard.check() is None
