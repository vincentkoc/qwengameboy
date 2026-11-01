"""Original pixels and traces; final equality does not erase clock differences."""

import copy
import hashlib
from types import SimpleNamespace

import pytest

from qwengameboy.bootstate import FORMAT
from qwengameboy.retained_ppu_check import compare_final_frame, validate_snapshot
from qwengameboy.trace_hash import cpu_trace, phase_trace


def fixture():
    pixels = bytes(i % 4 for i in range(23040))
    digest = hashlib.sha256(pixels).hexdigest()
    machine = {
        "program": b"original test",
        "commits": [(1, 2)],
        "phase_tokens": [(1, 2)],
        "host": {
            "state": {
                "cycle": 100,
                "completed_frames": 1,
                "last_frame": pixels,
                "frame_hashes": [digest],
                "events": [SimpleNamespace(source="ppu-vblank", cycle=99)],
            }
        },
    }
    rom = hashlib.sha256(machine["program"]).hexdigest()
    saved = {
        "format": FORMAT,
        "machine": machine,
        "rom_sha256": rom,
        "checked_commits": 1,
        "cpu": {"cycles": 100},
        "bus": {"clock": 100},
    }
    report = {
        "succeeded": True,
        "rom_sha256": rom,
        "instructions": 1,
        "t_cycles": 100,
        "trace_sha256": cpu_trace(machine["commits"])[0],
        "cpu_record_tokens": 2,
        "phase_trace_sha256": phase_trace(machine["phase_tokens"]),
        "completed_frames": 1,
        "frame_hashes": [digest],
    }
    frames = [{"type": 0, "lcd_enabled": True, "cycle": 98, "pixels": pixels}]
    return saved, report, frames


def test_final_pixels_preserve_raw_clock_difference():
    saved, report, frames = fixture()
    machine = validate_snapshot(saved, report)
    result = compare_final_frame(machine["host"]["state"], frames)
    assert result["pixel_match"] and result["different_pixels"] == 0
    assert not result["final_capture_clocks_equal"] and not result["timing_equivalence"]


@pytest.mark.parametrize(
    "key",
    [
        "trace_sha256",
        "phase_trace_sha256",
        "rom_sha256",
        "instructions",
        "t_cycles",
        "cpu_record_tokens",
    ],
)
def test_changed_cpu_boundary_or_hash_rejects(key):
    saved, report, _ = fixture()
    report[key] = "different"
    with pytest.raises(ValueError, match="provenance"):
        validate_snapshot(saved, report)


@pytest.mark.parametrize("change", ["pixels", "later", "disabled", "empty", "truncated"])
def test_final_capture_selection_never_searches_for_a_matching_image(change):
    saved, _, frames = fixture()
    if change == "pixels":
        other = copy.deepcopy(frames[-1])
        other.update(cycle=99, pixels=bytes(23040))
        frames.append(other)
    if change == "later":
        frames[-1]["cycle"] = 101
    if change == "disabled":
        frames[-1]["lcd_enabled"] = False
    if change == "empty":
        frames = []
    if change == "truncated":
        frames[-1]["pixels"] = b""
    with pytest.raises(ValueError, match="capture|pixel bytes"):
        compare_final_frame(saved["machine"]["host"]["state"], frames)
