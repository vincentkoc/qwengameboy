import copy
import json

import pytest
from test_reference_play import original_cartridge

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import validate
from qwengameboy.frame_compare import compare_frame, parse_transition
from qwengameboy.frame_export import export_frame
from qwengameboy.player import Action
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay, png
from qwengameboy.sparse_weights import emit


def test_actual_new_frame_matches_separate_c_replay_and_guest_written_marker(tmp_path):
    data = bytearray(original_cartridge())
    # The reference guest writes its marker and draws stripes through ordinary
    # instructions before its declared RAM initial condition is exported.
    data[36:50] = bytes([0x3E, 99, 0xEA, 0, 0xC0, 0x3E, 1, 0xEA, 255, 255, 0xFB, 0x76, 0x18, 0xFD])
    data[0x40] = 0xD9
    data = bytes(data)
    recipe = tmp_path / "recipe.json"
    play = ReferencePlay(data, recipe, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        start = tmp_path / "start.safetensors"
        play.export_start(start)
    finally:
        play.close()
    source = checkpoint.load_snapshot(start)
    assert source["state"]["memory"][0xC000] == 99
    c = core.compile_core(
        pages=tuple((a, "ram") for a in (0x8000, 0xC000, 0xFE00, 0xFE80, 0xFF00, 0xFF80))
        + tuple((0xA000, f"eram{i}") for i in range(4)),
        rom_size=len(data),
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    m, ref = create(c, emit(c), data, source)
    checked_path = tmp_path / "checked.safetensors"
    result = validate(
        m, data, 40000, reference=ref, save_path=checked_path, idle_cache=True, stop_at_frame=3
    )
    assert result["stop_reason"] == "completed_frame_target"
    assert result["memoized_instructions"] > 0
    assert m.host.frame_cycles[1] - m.host.frame_cycles[0] == 70224
    checked = checkpoint.load_snapshot(checked_path)
    saved_recipe = recipe.read_bytes()
    play = ReferencePlay(data, recipe, None)
    try:
        forged_guard = dict(source, ei_settled=not source["ei_settled"])
        with pytest.raises(ValueError, match="provenance"):
            compare_frame(data, forged_guard, checked, play)
        partial = copy.deepcopy(checked)
        partial["machine"]["host"]["state"]["completed_frames"] = 1
        with pytest.raises(ValueError, match="complete new"):
            compare_frame(data, source, partial, play)
        partial = copy.deepcopy(checked)
        partial["machine"]["host"]["state"]["frame_cycles"][-1] += 4
        with pytest.raises(ValueError, match="complete new"):
            compare_frame(data, source, partial, play)
        changed = copy.deepcopy(source)
        changed["state"]["memory"] = bytearray(changed["state"]["memory"])
        changed["state"]["memory"][0xC000] = 98
        with pytest.raises(ValueError, match="provenance"):
            compare_frame(data, changed, checked, play)
        comparison = compare_frame(data, source, checked, play, (0xC000,), ((0xC000, 99, 100),))
        assert comparison["pixel_match"] and comparison["markers_match"]
        assert comparison["complete_new_frame_intervals"] == 2
        assert comparison["reference_frames_after_source"] == 2
        assert comparison["full_new_t_cycles"] == 2 * 70224
        # A waiting guest agrees across all three views but did not make the
        # requested transition. Pixel/marker agreement alone must not pass it.
        assert not comparison["transitions_match"]
        assert comparison["transitions"]["c000"]["before"] == 99
        assert comparison["markers"]["c000"] == {
            "emitted": 99,
            "independent_cpu": 99,
            "reference_c": 99,
        }
        assert recipe.read_bytes() == saved_recipe
        assert not list(tmp_path.glob("*.png"))
    finally:
        play.close()
    report_path, comparison_path = tmp_path / "report.json", tmp_path / "comparison.json"
    report_path.write_text(json.dumps(dict(result, succeeded=True)))
    comparison_path.write_text(json.dumps(comparison))
    image_path = tmp_path / "compiled.png"
    args = (start, checked_path, report_path, comparison_path, image_path)
    with pytest.raises(ValueError, match="provenance"):
        export_frame(*args, commit="test-export")
    assert not image_path.exists()
    replay = ReferencePlay.replay(data, source["recipe"])
    try:
        valid = compare_frame(data, source, checked, replay, (0xC000,))
    finally:
        replay.close()
    comparison_path.write_text(json.dumps(valid))
    document = export_frame(*args, commit="test-export", require_nonuniform=True)
    assert image_path.read_bytes() == png(m.host.last_frame)
    assert json.loads(image_path.with_suffix(".json").read_text()) == document
    assert document["proof_status"]["new_frame_pixels_matched"] == 23040
    assert document["proof_status"]["complete_new_frame_intervals"] == 2
    assert document["visual_status"] == "nonuniform"
    expected_image = image_path.read_bytes()
    report_path.write_text(json.dumps(dict(result, succeeded=True, trace_sha256="invalid")))
    with pytest.raises(ValueError, match="provenance"):
        export_frame(*args, commit="test-export")
    assert image_path.read_bytes() == expected_image
    print({"execution": result, "comparison": comparison})


def test_transition_arguments_reject_before_replaying_a_reference():
    for transitions in (
        ((0xBFFF, 0, 1),),
        ((0xE000, 0, 1),),
        ((0xC000, 0, 256),),
        ((0xC000, -1, 1),),
        ((0xC000, 1, 1),),
        ((0xC000, False, 1),),
        ((0xC000, 0),),
        ((0xC000, 0, 1), (0xC000, 1, 2)),
    ):
        with pytest.raises(ValueError, match="transitions require"):
            compare_frame(b"", {}, {}, None, transitions=transitions)
    assert parse_transition("c000:00:ff") == (0xC000, 0, 255)
    with pytest.raises(ValueError, match="transitions require"):
        compare_frame(b"", {}, {}, None, transitions=((0xC000, 1, 1),))
