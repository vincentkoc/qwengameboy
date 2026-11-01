"""Actual emitted power-cycle redraw; C event identity, never pixel-offset search."""

import copy
import json

import pytest
from test_reference_play import original_cartridge

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import validate
from qwengameboy.frame_compare import compare_frame
from qwengameboy.frame_export import export_frame
from qwengameboy.frame_timing import power_epoch_frames
from qwengameboy.peripherals import Event
from qwengameboy.player import Action
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay, png
from qwengameboy.sparse_weights import emit


def redraw_cartridge():
    data = bytearray(original_cartridge())
    data[36:39] = bytes([0xC3, 0x80, 0])
    # Guest VBlank counter, preserving the interrupted AF.
    data[0x40:0x4B] = bytes([0xF5, 0xFA, 0, 0xC0, 0x3C, 0xEA, 0, 0xC0, 0xF1, 0xD9, 0])
    code = bytearray(
        [
            0x3E,
            99,
            0xEA,
            1,
            0xC0,  # Initial marker.
            0x3E,
            1,
            0xEA,
            0xFF,
            0xFF,
            0xFB,
            0,  # VBlank IE, EI/NOP.
            0x76,
            0xFA,
            0,
            0xC0,
            0xFE,
            5,
            0x38,
            0xF8,  # Wait until VBlank 5.
            0x3E,
            0,
            0xE0,
            0x40,  # Disable inside VBlank, aborting its LY=0 tail.
            0x01,
            0,
            0x0C,
            0x0B,
            0x78,
            0xB1,
            0x20,
            0xFB,  # >70,224 T off.
            0x3E,
            42,
            0xEA,
            1,
            0xC0,  # Guest-written transition.
            0x3E,
            0x1B,
            0xE0,
            0x47,
            0x3E,
            0x91,
            0xE0,
            0x40,  # Reverse palette, on.
            0x76,
            0x18,
            0xFD,
        ]
    )
    data[0x80 : 0x80 + len(code)] = code
    return bytes(data)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_emitted_power_cycle_matches_all_c_pixels_and_explicit_guest_transition(
    tmp_path, bus_start
):
    data = redraw_cartridge()
    play = ReferencePlay(data, None, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        source_path = tmp_path / "source.safetensors"
        play.export_start(source_path)
    finally:
        play.close()
    source = checkpoint.load_snapshot(source_path)
    assert source["state"]["memory"][0xC001] == 99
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
        bus_start=bus_start,
    )
    m, ref = create(c, emit(c), data, source)
    checked_path = tmp_path / "checked.safetensors"
    result = validate(
        m, data, 180000, reference=ref, save_path=checked_path, idle_cache=True, stop_at_frame=8
    )
    assert result["stop_reason"] == "completed_frame_target"
    checked = checkpoint.load_snapshot(checked_path)
    alignment = power_epoch_frames(source, checked)
    assert alignment["captured_without_ly0_tail"] == 1
    assert alignment["captured_vblanks"] == 8 and alignment["complete_new_frame_intervals"] == 7
    play = ReferencePlay.replay(data, source["recipe"], observe_frames=True)
    try:
        with pytest.raises(ValueError, match="complete new"):
            compare_frame(data, source, checked, play)
        comparison = compare_frame(
            data, source, checked, play, transitions=((0xC001, 99, 42),), visible_vblanks=True
        )
    finally:
        play.close()
    assert (
        comparison["pixel_match"]
        and comparison["markers_match"]
        and comparison["transitions_match"]
    )
    assert comparison["reference_frames_after_source"] == 8
    expected = bytes(2 if x % 2 == 0 else 1 for y in range(144) for x in range(160))
    assert m.host.last_frame == expected  # Independent coordinate/palette formula.
    # Pixel equality cannot waive a missing/shifted reference LCD-off boundary.
    play = ReferencePlay.replay(data, source["recipe"], observe_frames=True)
    execute = play.execute_visible

    def hide_off_ticks(action):
        stats = execute(action)
        stats["off_ticks"] = 0
        return stats

    play.execute_visible = hide_off_ticks
    try:
        with pytest.raises(ValueError, match="C LCD-off ticks"):
            compare_frame(data, source, checked, play, visible_vblanks=True)
        assert play.pixels == expected
    finally:
        play.close()
    for mutate in (
        lambda h: h["frame_cycles"].__setitem__(-1, h["frame_cycles"][-1] + 4),
        lambda h: h["frame_hashes"].pop(),
        lambda h: h["mirror"].__setitem__(0xFF40, 0),
    ):
        changed = copy.deepcopy(checked)
        mutate(changed["machine"]["host"]["state"])
        with pytest.raises(ValueError, match="LCD power"):
            power_epoch_frames(source, changed)
    changed = copy.deepcopy(checked)
    changed["machine"]["inputs"] = [
        (Event(e.cycle, e.address, e.value, "forged") if e.address == 0xFF40 else e, t)
        for e, t in changed["machine"]["inputs"]
    ]
    with pytest.raises(ValueError, match="write phase"):
        power_epoch_frames(source, changed)
    report, compared, image = (
        tmp_path / n for n in ("report.json", "comparison.json", "frame.png")
    )
    report.write_text(json.dumps(dict(result, succeeded=True)))
    compared.write_text(json.dumps(comparison))
    exported = export_frame(
        source_path,
        checked_path,
        report,
        compared,
        image,
        commit="test-power-epoch",
        require_nonuniform=True,
    )
    assert image.read_bytes() == png(expected)
    assert exported["proof_status"]["input_replay"]["host_alignment"] == alignment
    forged = copy.deepcopy(comparison)
    forged["input_replay"]["reference_events"]["off_ticks"] = 0
    compared.write_text(json.dumps(forged))
    with pytest.raises(ValueError, match="LCD power/event provenance"):
        export_frame(source_path, checked_path, report, compared, image, commit="test-power-epoch")
    assert image.read_bytes() == png(expected)
    print({"execution": result, "comparison": comparison})
