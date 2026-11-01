import copy

import pytest
from test_controlled_state import prepared  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy.controlled_state_proof import controller_equal, qualify, restored


def test_physical_script_proof_and_fresh_loader_tail(prepared, tmp_path):  # noqa: F811
    source_weights, _, packet, converted, _, _, _, source_path = prepared
    packet_path, projected = tmp_path / "bank.safetensors", tmp_path / "projected.safetensors"
    checkpoint.save(packet, packet_path)
    checkpoint.save_snapshot(converted, projected)
    work = tmp_path / "proof"
    report = qualify(source_weights, source_path, packet_path, projected, work, records=16)
    assert report["succeeded"]
    assert report["new_checked_records_per_variant"] == 16
    assert report["fresh_tail_checked_records_per_variant"] == 8
    assert report["final_checked_records"] == converted["checked_commits"] + 24
    assert report["historical_bindings_unchanged"]
    assert report["numeric_forward_replay"] is False
    stages = report["physical_differential_execution"]
    assert stages["four_tap_token"]["physical_forwards"] > stages["packet"]["physical_forwards"] > 0
    assert all(stage["new_checked_records"] == 16 for stage in stages.values())
    saved = checkpoint.load_snapshot(work / "continuation.safetensors")
    assert saved["checked_commits"] == converted["checked_commits"] + 16
    assert saved["controller_lineage"] == converted["controller_lineage"]
    assert saved["controller"]["completed"] == converted["controller"]["completed"]
    assert (work / "continuation.safetensors").stat().st_mode & 0o777 == 0o600
    with pytest.raises(ValueError, match="fresh private"):
        qualify(source_weights, source_path, packet_path, projected, work, records=16)


def test_script_comparison_keeps_deadlines_and_history(prepared, monkeypatch):  # noqa: F811
    source_weights, _, _, _, _, _, _, source_path = prepared
    _, _, controller = restored(source_weights, source_path)
    original = controller.snapshot()
    changed = copy.deepcopy(original)
    changed["pending"]["target_frames"] += 1
    monkeypatch.setattr(controller, "snapshot", lambda: changed)

    class Original:
        def snapshot(self):
            return original

    with pytest.raises(AssertionError, match="deadline"):
        controller_equal(Original(), controller)
