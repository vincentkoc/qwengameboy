import copy
import json
import shutil

import pytest
from test_reference_play import original_cartridge

from qwengameboy import checkpoint, core
from qwengameboy.action_script import ActionScript, completed_snapshot_actions
from qwengameboy.bootproof import validate
from qwengameboy.clip_export import export_clip
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.frame_compare import compare_frame, parse_transition
from qwengameboy.frame_export import export_frame
from qwengameboy.player import Action
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay, png
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("packed_events", [False, True])
def test_actual_new_frame_matches_separate_c_replay_and_guest_written_marker(
    tmp_path, packed_events
):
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
    if packed_events:
        m.enable_packed_events()
    checked_path = tmp_path / "checked.safetensors"
    capture = FrameCapture(tmp_path / "frames")
    result = validate(
        m,
        data,
        40000,
        reference=ref,
        save_path=checked_path,
        idle_cache=True,
        stop_at_frame=3,
        frame_capture=capture,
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
        forged_serial = dict(source, serial_never_connected=False)
        with pytest.raises(ValueError, match="provenance"):
            compare_frame(data, forged_serial, checked, play)
        partial = copy.deepcopy(checked)
        partial["machine"]["host"]["state"]["completed_frames"] = 1
        with pytest.raises(ValueError, match="complete new"):
            compare_frame(data, source, partial, play)
        partial = copy.deepcopy(checked)
        partial["machine"]["host"]["state"]["frame_hashes"].append("uncompleted visible interval")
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
        comparison = compare_frame(
            data,
            source,
            checked,
            play,
            (0xC000,),
            ((0xC000, 99, 100),),
            capture_manifest=capture.directory / "capture.json",
            checked_path=checked_path,
        )
        assert comparison["pixel_match"] and comparison["markers_match"]
        assert comparison["captured_frames"]["pixel_match"]
        assert comparison["captured_frames"]["frames_compared"] == 2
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
        valid = compare_frame(
            data,
            source,
            checked,
            replay,
            (0xC000,),
            capture_manifest=capture.directory / "capture.json",
            checked_path=checked_path,
        )
    finally:
        replay.close()
    comparison_path.write_text(json.dumps(valid))
    document = export_frame(*args, commit="test-export", require_nonuniform=True)
    assert image_path.read_bytes() == png(m.host.last_frame)
    assert json.loads(image_path.with_suffix(".json").read_text()) == document
    assert document["proof_status"]["new_frame_pixels_matched"] == 23040
    assert document["proof_status"]["complete_new_frame_intervals"] == 2
    assert document["visual_status"] == "nonuniform"
    assert document["capture_comparison"] == valid["captured_frames"]
    if shutil.which("ffmpeg"):
        clip_path = image_path.with_suffix(".gif")
        clip_args = (
            start,
            checked_path,
            report_path,
            comparison_path,
            capture.directory / "capture.json",
            clip_path,
        )
        existing_metadata = image_path.with_suffix(".json").read_bytes()
        clip = export_clip(*clip_args, commit="test-export")
        assert clip["codec"]["frames"] == 2
        assert clip["codec"]["decoded_pixels_matched"] == 2 * 23040
        assert clip["captured_frames"]["pixel_match"] is True
        assert json.loads(clip_path.with_suffix(".gif.json").read_text()) == clip
        assert image_path.with_suffix(".json").read_bytes() == existing_metadata
        clip_bytes = clip_path.read_bytes()
        forged = copy.deepcopy(valid)
        forged["captured_frames"]["different_capture_indices"] = [0]
        comparison_path.write_text(json.dumps(forged))
        with pytest.raises(ValueError, match="every captured frame"):
            export_clip(*clip_args, commit="test-export")
        assert clip_path.read_bytes() == clip_bytes
        forged["captured_frames"]["pixel_match"] = False
        comparison_path.write_text(json.dumps(forged))
        final_only = export_frame(*args, commit="test-final-only")
        assert final_only["capture_comparison"] == forged["captured_frames"]
        assert any("final frame only" in limit for limit in final_only["limits"])
        comparison_path.write_text(json.dumps(valid))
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


@pytest.mark.parametrize(
    "project_script", [False, True], ids=["original-model", "checked-packet-transition"]
)
def test_completed_script_replays_buttons_in_c_and_binds_export_provenance(
    tmp_path, project_script
):
    data = bytearray(original_cartridge())
    # Poll JOYP through guest writes: the pinned C oracle refreshes its
    # selected keys on writes, not reads, so a static selection cannot check
    # a host-only joypad IRQ edge. VBlank wakes this original polling loop.
    data[36:54] = bytes(
        [0x3E, 99, 0xEA, 0, 0xC0, 0x3E, 1, 0xEA, 255, 255, 0xFB, 0xC3, 0x80, 0, 0, 0, 0, 0]
    )
    data[0x40] = 0xD9
    data[0x80:0x92] = bytes(
        [0x3E, 32, 0xE0, 0, 0xF0, 0, 0xCB, 0x47, 0x20, 5, 0x3E, 42, 0xEA, 1, 0xC0, 0x76, 0x18, 0xEE]
    )
    data = bytes(data)
    play = ReferencePlay.replay(data, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        start = tmp_path / "start.safetensors"
        play.export_start(start)
    finally:
        play.close()
    source = checkpoint.load_snapshot(start)
    assert source["state"]["memory"][0xC001] == 0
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
    actions = [{"buttons": ["RIGHT"], "frames": 2}, {"buttons": [], "frames": 1}]
    script = ActionScript(m, actions[:1])
    path = tmp_path / "checked.safetensors"
    first = validate(m, data, 40000, reference=ref, idle_cache=True, controller=script)
    assert first["stop_reason"] == "action_script_complete" and m.host.completed_frames == 2
    prefix = tuple(m.commits)
    history = None
    runner = {"idle_cache": True}
    if project_script:
        from qwengameboy.bootstate import restore_validated, save_validated
        from qwengameboy.controlled_state import project_document
        from qwengameboy.native_runtime import native_machine, native_tape

        save_validated(m, ref, data, path, script)
        packet, projected = project_document(emit(c), checkpoint.load_snapshot(path))
        history = projected["controller_lineage"]["source_controller"]["completed"]
        checkpoint.save_snapshot(projected, path)
        m = native_machine(checkpoint.descriptor(packet), packet, data)
        ref, saved_script = restore_validated(m, data, path, include_controller=True)
        script = ActionScript.restore(m, saved_script)
        runner = {"forward_tape": native_tape(m, atomic=True)}
    script = script.append_actions(actions[1:])
    # An observed run can stop exactly between actions while retaining its
    # future plan. Replay only the actual completed prefix, without rewriting
    # the saved controller or pretending the future action ran.
    from qwengameboy.bootstate import save_validated

    save_validated(m, ref, data, path, script)
    observed = checkpoint.load_snapshot(path)
    original_controller = copy.deepcopy(observed["controller"])
    play = ReferencePlay.replay(data, source["recipe"])
    try:
        before = play.summary()
        with pytest.raises(ValueError, match="completed script"):
            compare_frame(data, source, observed, play, completed_script=True)
        with pytest.raises(ValueError, match="not both"):
            compare_frame(
                data, source, observed, play, completed_script=True, completed_prefix=True
            )
        bad = copy.deepcopy(observed)
        bad["controller"]["completed"][0]["instructions"] += 1
        with pytest.raises(ValueError):
            compare_frame(data, source, bad, play, completed_prefix=True)
        assert play.summary() == before
        if project_script:
            # The certified migration changes the numeric model/position.
            # Its old last action binding cannot certify a new boundary until
            # an action completes in the active representation.
            with pytest.raises(ValueError, match="checked instruction interval"):
                compare_frame(data, source, observed, play, completed_prefix=True)
            assert play.summary() == before
        else:
            comparison = compare_frame(
                data, source, observed, play, (0xC001,), completed_prefix=True
            )
            assert comparison["pixel_match"] and comparison["markers_match"], comparison
            assert comparison["input_replay"]["reference_frames"] == 2
            assert comparison["input_replay"]["executed_actions"] == 1
            assert comparison["input_replay"]["unstarted_actions"] == 1
        assert observed["controller"] == original_controller
    finally:
        play.close()
    result = validate(
        m,
        data,
        40000,
        reference=ref,
        save_path=path,
        controller=script,
        **runner,
    )
    assert result["stop_reason"] == "action_script_complete" and script.done
    assert tuple(m.commits[: len(prefix)]) == prefix
    assert m.host.mirror[0xC001] == ref.bus.ram[0xC001] == 42
    checked = checkpoint.load_snapshot(path)
    assert (
        completed_snapshot_actions(
            checked["machine"], checked["controller"], controller_history=history
        )
        == script.actions
    )
    play = ReferencePlay.replay(data, source["recipe"])
    try:
        before = play.summary()
        with pytest.raises(ValueError, match="explicit --completed-script"):
            compare_frame(data, source, checked, play)
        for kind in ("pending", "instructions", "last_position"):
            bad = copy.deepcopy(checked)
            controller = bad["controller"]
            if kind == "pending":
                controller["index"] = 1
                controller["completed"] = controller["completed"][:1]
            elif kind == "instructions":
                controller["completed"][0]["instructions"] += 1
            else:
                binding = list(controller["completed"][-1]["binding"])
                binding[1] -= 1
                controller["completed"][-1]["binding"] = binding
            with pytest.raises(ValueError):
                compare_frame(data, source, bad, play, completed_script=True)
            assert play.summary() == before
        comparison = compare_frame(
            data,
            source,
            checked,
            play,
            (0xC001,),
            ((0xC001, 0, 42),),
            completed_script=True,
        )
        assert comparison["pixel_match"] and comparison["transitions_match"], comparison
        assert comparison["markers_match"] and comparison["markers"]["c001"]["reference_c"] == 42
        assert comparison["complete_new_frame_intervals"] == 2
        assert comparison["reference_frames_after_source"] == 3
        assert comparison["input_replay"]["actions"] == actions
        assert "not equal input T-cycles" in comparison["input_replay"]["clock_scope"]
    finally:
        play.close()
    report_path, comparison_path = tmp_path / "report.json", tmp_path / "comparison.json"
    report_path.write_text(json.dumps(dict(result, succeeded=True)))
    comparison_path.write_text(json.dumps(comparison))
    image = tmp_path / "compiled.png"
    args = (start, path, report_path, comparison_path, image)
    document = export_frame(*args, commit="script-test", require_nonuniform=True)
    assert image.read_bytes() == png(m.host.last_frame)
    assert document["proof_status"]["input_replay"]["actions"] == actions
    if project_script:
        assert document["controller_lineage"] == checked["controller_lineage"]
    expected_image = image.read_bytes()
    comparison["input_replay"]["actions"][0]["buttons"] = []
    comparison_path.write_text(json.dumps(comparison))
    with pytest.raises(ValueError, match="action-script provenance"):
        export_frame(*args, commit="script-test")
    assert image.read_bytes() == expected_image


def test_unplanned_buttons_reject_before_reference_replay():
    from qwengameboy.peripherals import Event

    for buttons, inputs in ((1, []), (0, [(Event(0, -2, 0, "joypad-wake"), [])])):
        checked = {"machine": {"host": {"state": {"buttons": buttons}}, "inputs": inputs}}
        with pytest.raises(ValueError, match="button-driven comparisons"):
            compare_frame(b"", {}, checked, None)
