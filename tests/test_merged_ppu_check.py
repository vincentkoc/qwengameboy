"""Original retained-state fixtures for independent merged PPU proof boundaries."""

import copy
import hashlib
from types import SimpleNamespace

import pytest

from qwengameboy.bootstate import FORMAT as BOOT_FORMAT
from qwengameboy.merged_ppu_check import compare_frames, validate_documents, validate_file_hashes
from qwengameboy.packed_history import PackedHistory


def fixture():
    pixels = bytes(i % 4 for i in range(23040))
    digest = hashlib.sha256(pixels).hexdigest()
    data = b"original fixture"
    cycles = [65663 + 70224 * i for i in range(3)]
    host = {
        "cycle": 210448,
        "completed_frames": 3,
        "lcd_timing": "dmg",
        "lcd_startup": "dmg",
        "frame_hashes": [digest] * 3,
        "last_frame": pixels,
        "events": [SimpleNamespace(cycle=t, source="ppu-vblank") for t in cycles],
        # Deliberately distinct semantic clocks: comparing these would fail.
        "frame_cycles": [t + 4559 for t in cycles],
    }
    machine = {
        "program": data,
        "cpu": {"model_hash": "exact"},
        "commits": PackedHistory(1, [(1,), (2,), (3,)]),
        "phase_tokens": [(1, 1), (2, 2)],
        "inputs": [(1, 1)],
        "host": {"state": host},
    }
    original = copy.deepcopy(machine)
    original["commits"] = PackedHistory(1, [(1,)])
    original["phase_tokens"] = [(1, 1)]
    original["host"]["state"].update(cycle=70000, completed_frames=1)
    source = {
        "format": "qwengameboy.reference-start.v1",
        "reference_only": True,
        "recipe": {"rom_sha256": hashlib.sha256(data).hexdigest()},
    }
    prefix = {"format": BOOT_FORMAT, "checked_commits": 1, "machine": original}
    saved = {"format": "qwengameboy.merged-routed.v1", "machine": machine}
    report = {
        "format": "qwengameboy.merged-cartridge-proof.v1",
        "succeeded": True,
        "rom_sha256": source["recipe"]["rom_sha256"],
        "final_frame_sha256": digest,
        "initial": {"instructions": 1, "t_cycles": 70000, "frames": 1},
        "executions": [
            {"instructions": 1, "t_cycles": 70224, "completed_frames": i, "frame_sha256": digest}
            for i in (2, 3)
        ],
    }
    frames = [
        {
            "cycle": t,
            "type": 0,
            "lcd_enabled": True,
            "startup_pending": int(i == 0),
            "pixels": pixels,
        }
        for i, t in enumerate(cycles)
    ]
    return source, prefix, saved, report, {"power_epoch": {"enable_cycle": 0}}, frames


@pytest.mark.parametrize("version", [1, 2])
def test_exact_raw_vblank_and_pixel_bytes_with_packed_checked_prefix(version):
    source, prefix, saved, report, trace, frames = fixture()
    report["format"] = f"qwengameboy.merged-cartridge-proof.v{version}"
    machine = validate_documents(source, prefix, saved, report)
    result = compare_frames(machine, report, trace, frames)
    assert len(result["post_reset_frames"]) == 3
    assert [f["host_capture_index"] for f in result["new_guided_frames"]] == [1, 2]
    assert result["final_pixel_bytes_equal"]


@pytest.mark.parametrize("changed", ["prefix", "snapshot", "report"])
def test_v2_coefficient_lineage_disagreement_rejects(changed):
    source, prefix, saved, report, _, _ = fixture()
    report["format"] = "qwengameboy.merged-cartridge-proof.v2"
    {"prefix": prefix, "snapshot": saved, "report": report}[changed]["coefficient_lineage"] = {}
    with pytest.raises(ValueError, match="lineage"):
        validate_documents(source, prefix, saved, report)


@pytest.mark.parametrize("changed", ["prefix", "snapshot", "report"])
def test_v2_protocol_lineage_disagreement_rejects(changed):
    source, prefix, saved, report, _, _ = fixture()
    report["format"] = "qwengameboy.merged-cartridge-proof.v2"
    {"prefix": prefix, "snapshot": saved, "report": report}[changed]["protocol_lineage"] = {}
    with pytest.raises(ValueError, match="lineage"):
        validate_documents(source, prefix, saved, report)


@pytest.mark.parametrize("change", [None, "prefix", "snapshot", "raw", "execution"])
def test_frozen_metric_correction_and_snapshot_hashes(change):
    hashes = ["source", "prefix", "snapshot", "corrected", "raw"]
    report = {
        "source_checkpoint_sha256": "prefix",
        "metric_correction": {
            "snapshot_sha256": "snapshot",
            "original_report_sha256": "raw",
            "execution_changed": False,
        },
    }
    if change == "prefix":
        hashes[1] = "different"
    if change == "snapshot":
        hashes[2] = "different"
    if change == "raw":
        hashes[4] = "different"
    if change == "execution":
        report["metric_correction"]["execution_changed"] = True
    if change:
        with pytest.raises(ValueError, match="hashes differ"):
            validate_file_hashes(report, hashes)
    else:
        validate_file_hashes(report, hashes)


@pytest.mark.parametrize("change", ["rom", "model", "prefix", "clock", "records", "frame"])
def test_changed_prepared_lineage_or_execution_accounting_rejects(change):
    source, prefix, saved, report, _, _ = fixture()
    if change == "rom":
        source["recipe"]["rom_sha256"] = "different"
    if change == "model":
        saved["machine"]["cpu"]["model_hash"] = "different"
    if change == "prefix":
        saved["machine"]["phase_tokens"][0] = (1, 9)
    if change == "clock":
        report["executions"][0]["t_cycles"] += 1
    if change == "records":
        report["executions"][0]["instructions"] += 1
    if change == "frame":
        report["final_frame_sha256"] = "different"
    with pytest.raises(ValueError, match="binding|history|accounting"):
        validate_documents(source, prefix, saved, report)


@pytest.mark.parametrize("change", [None, "snapshot", "missing", "extra", "correction", "null"])
def test_direct_snapshot_binding_without_a_historical_correction(change):
    hashes = ["source", "prefix", "snapshot", "report"]
    report = {"source_checkpoint_sha256": "prefix", "continuation_snapshot_sha256": "snapshot"}
    if change == "snapshot":
        hashes[2] = "different"
    if change == "missing":
        del report["continuation_snapshot_sha256"]
    if change == "extra":
        hashes.append("unrelated")
    if change == "correction":
        report["metric_correction"] = {}
    if change == "null":
        report["metric_correction"] = None
    if change:
        with pytest.raises(ValueError, match="hashes differ"):
            validate_file_hashes(report, hashes)
    else:
        validate_file_hashes(report, hashes)


@pytest.mark.parametrize("change", ["clock", "ordinal", "startup", "pixels", "final", "new"])
def test_changed_independent_capture_or_final_bytes_rejects(change):
    _, _, saved, report, trace, frames = fixture()
    machine = saved["machine"]
    if change == "clock":
        frames[-1]["cycle"] += 1
    if change == "ordinal":
        frames.reverse()
    if change == "startup":
        frames[0]["startup_pending"] = 0
    if change == "pixels":
        frames[1]["pixels"] = bytes(23040)
    if change == "final":
        machine["host"]["state"]["last_frame"] = bytes(23040)
    if change == "new":
        report["executions"][0]["frame_sha256"] = "different"
    with pytest.raises(ValueError, match="VBlank|pixels|pixel bytes"):
        compare_frames(machine, report, trace, frames)
