"""Original pixels and traces; final equality does not erase clock differences."""

import copy
import hashlib
from types import SimpleNamespace

import pytest
from test_controlled_state import prepared  # noqa: F401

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


def test_runtime_implementation_is_checked_against_declared_git_commit():
    import subprocess

    from qwengameboy.retained_ppu_check import validate_implementation

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    data = subprocess.check_output(["git", "show", f"{commit}:qwengameboy/bootproof.py"])
    report = {
        "execution_commit": commit,
        "runtime_source_sha256": {"bootproof.py": hashlib.sha256(data).hexdigest()},
    }
    actual = validate_implementation(report)
    assert actual["verified_files"] == 1 and actual["execution_commit"] == commit
    report["runtime_source_sha256"]["bootproof.py"] = "0" * 64
    with pytest.raises(ValueError, match="declared commit"):
        validate_implementation(report)
    assert "absent" in validate_implementation({})["status"]


@pytest.mark.parametrize("change", ["commit", "filename", "digest", "empty", "missing"])
def test_malformed_or_missing_runtime_identity_rejects(change):
    from qwengameboy.retained_ppu_check import validate_implementation

    report = {"execution_commit": "1" * 40, "runtime_source_sha256": {"bootproof.py": "2" * 64}}
    if change == "commit":
        report["execution_commit"] = "not a commit"
    if change == "filename":
        report["runtime_source_sha256"] = {"../private.py": "2" * 64}
    if change == "digest":
        report["runtime_source_sha256"]["bootproof.py"] = "x"
    if change == "empty":
        report["runtime_source_sha256"] = {}
    with pytest.raises(ValueError, match="execution"):
        validate_implementation(report)


@pytest.mark.parametrize("key", ["coefficient_lineage", "protocol_lineage", "controller_lineage"])
def test_extra_or_invalid_transition_ledger_cannot_be_exported(key):
    saved, report, _ = fixture()
    report[key] = {"unsupported": True}
    with pytest.raises(ValueError, match="lineage"):
        validate_snapshot(saved, report)
    saved[key] = report.pop(key)
    with pytest.raises((ValueError, KeyError), match="lineage|machine|cpu|projection"):
        validate_snapshot(saved, report)


def test_genuine_script_ledger_is_bound_to_frame_report(prepared):  # noqa: F811
    # Admission-only fixture: real checked homebrew prefix/projection, with
    # synthetic pixel metadata. No independent pixel or full-frame claim.
    saved = copy.deepcopy(prepared[3])
    machine = saved["machine"]
    host = machine["host"]["state"]
    host["frame_hashes"] = [hashlib.sha256(host["last_frame"]).hexdigest()]
    digest, count = cpu_trace(machine["commits"])
    report = {
        "succeeded": True,
        "rom_sha256": saved["rom_sha256"],
        "instructions": saved["checked_commits"],
        "t_cycles": host["cycle"],
        "trace_sha256": digest,
        "cpu_record_tokens": count,
        "phase_trace_sha256": phase_trace(machine["phase_tokens"]),
        "completed_frames": host["completed_frames"],
        "frame_hashes": host["frame_hashes"],
        "controller_lineage": copy.deepcopy(saved["controller_lineage"]),
    }
    assert validate_snapshot(saved, report) is machine
    del report["controller_lineage"]
    with pytest.raises(ValueError, match="lineage"):
        validate_snapshot(saved, report)
    report["controller_lineage"] = copy.deepcopy(saved["controller_lineage"])
    saved["controller_lineage"]["boundary"]["phase_sha256"] = "0" * 64
    report["controller_lineage"] = copy.deepcopy(saved["controller_lineage"])
    with pytest.raises(ValueError, match="lineage"):
        validate_snapshot(saved, report)
