"""The WAVE adapters of the differential harness: normalization, comparison, the hand-built
files, and every installed adapter on a few hand-built files.

Adapters whose tool is missing are skipped (harness/differential/build.sh, group `media`).
"""
from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path

import pytest

from harness.differential import handmade, registry, wave
from harness.differential.core import OK

ROOT = Path(__file__).resolve().parents[1]


# WAVE -----------------------------------------------------------------------------------------


def test_wave_samples_compare_left_justified_at_any_width():
    as_s32 = {"channels": 1, "rate": 8000, "bits": 16, "format": "pcm", "frames": 2,
              "s32": struct.pack("<2i", 1 << 16, -(1 << 31)).hex()}
    as_s64 = dict(as_s32, s64=struct.pack("<2q", 1 << 48, -(1 << 63)).hex())
    del as_s64["s32"]
    a, b = wave.normalize_wave(as_s32), wave.normalize_wave(as_s64)
    assert a["samples"] == b["samples"] and a["head"] == [65536, -(1 << 31)]
    floats = wave.normalize_wave({"channels": 1, "rate": 8000, "bits": 32, "format": "float",
                                  "frames": 1, "f64": struct.pack("<d", 0.5).hex()})
    assert floats["head"] == [(0.5).hex()]
    with pytest.raises(ValueError):
        wave.normalize_wave(dict(as_s32, frames=3))


def test_wave_bits_agree_within_the_header_widths():
    raw = handmade.wave([0, 1], bits=24, channels=1, rate=8000)
    extensible = handmade.wave([0, 256], bits=32, channels=1, rate=8000, extensible=True, valid=24)
    assert wave.header_bits(raw) == {24}
    assert wave.header_bits(extensible) == {24, 32}
    assert wave._bits_agree(24, 32, extensible) and not wave._bits_agree(24, 32, raw)
    assert wave._bits_agree(None, 32, raw)
    comparator = wave.comparator()
    base = {"channels": 1, "rate": 8000, "frames": 1, "samples": "x", "head": []}
    alaw = dict(base, format="alaw")
    assert comparator.agree(dict(alaw, bits=8), dict(alaw, bits=16), raw)
    pcm = dict(base, format="pcm")
    assert comparator.explain(dict(pcm, bits=24), dict(pcm, bits=16), raw) == "bits"


def test_handmade_waves_lie_in_the_bounded_language():
    files = handmade.wave_files()
    assert sum(not name.startswith("outside-") for name in files) > 100
    handmade.check(files, "wave")


# Registry and adapters ------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["wave"])
def test_wave_has_five_or_more_adapters(name):
    adapters = registry.implementations(name)
    assert len(adapters) >= 5
    assert len({a.name for a in adapters}) == len(adapters)
    assert registry.comparator(name) is not None


def _adapters(name):
    for adapter in registry.implementations(name):
        yield pytest.param(adapter, id=f"{name}-{adapter.name}")


def _ramp(bits, count):
    return [((i * 37) % (1 << bits)) - (1 << (bits - 1)) for i in range(count)]


WAVE_INPUTS = [
    (handmade.wave(_ramp(8, 24), bits=8, channels=2, rate=8000), 8, _ramp(8, 24)),
    (handmade.wave(_ramp(16, 12), bits=16, channels=1, rate=44100), 16, _ramp(16, 12)),
    (handmade.wave(_ramp(24, 16), bits=24, channels=2, rate=48000, extensible=True), 24,
     _ramp(24, 16)),
    (handmade.wave(_ramp(32, 6), bits=32, channels=1, rate=22050, extensible=True, mask=0), 32,
     _ramp(32, 6)),
]


@pytest.mark.parametrize("adapter", list(_adapters("wave")))
def test_installed_wave_adapters_decode_hand_built_files(adapter):
    if not adapter.available():
        pytest.skip(f"{adapter.name} is not installed (harness/differential/build.sh media)")
    outcomes = adapter.run([raw for raw, _, _ in WAVE_INPUTS], "wav")
    assert [o.kind for o in outcomes] == [OK] * len(WAVE_INPUTS), outcomes
    for (raw, bits, samples), outcome in zip(WAVE_INPUTS, outcomes):
        value = outcome.value
        assert value["format"] == "pcm"
        assert value["head"] == [s << (32 - bits) for s in samples][:wave.HEAD], adapter.name
        assert value["frames"] * value["channels"] == len(samples)
