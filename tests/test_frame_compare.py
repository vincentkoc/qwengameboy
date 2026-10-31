import copy

import pytest
from test_reference_play import original_cartridge

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import validate
from qwengameboy.frame_compare import compare_frame
from qwengameboy.player import Action
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay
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
        m, data, 20000, reference=ref, save_path=checked_path, idle_cache=True, stop_at_frame=2
    )
    assert result["stop_reason"] == "completed_frame_target"
    assert result["memoized_instructions"] > 0
    assert m.host.frame_cycles[1] - m.host.frame_cycles[0] == 70224
    checked = checkpoint.load_snapshot(checked_path)
    saved_recipe = recipe.read_bytes()
    play = ReferencePlay(data, recipe, None)
    try:
        partial = copy.deepcopy(checked)
        partial["machine"]["host"]["state"]["completed_frames"] = 1
        with pytest.raises(ValueError, match="complete new"):
            compare_frame(data, source, partial, play)
        changed = copy.deepcopy(source)
        changed["state"]["memory"] = bytearray(changed["state"]["memory"])
        changed["state"]["memory"][0xC000] = 98
        with pytest.raises(ValueError, match="provenance"):
            compare_frame(data, changed, checked, play)
        comparison = compare_frame(data, source, checked, play, (0xC000,))
        assert comparison["pixel_match"] and comparison["markers_match"]
        assert comparison["markers"]["c000"] == {
            "emitted": 99,
            "independent_cpu": 99,
            "reference_c": 99,
        }
        assert recipe.read_bytes() == saved_recipe
        assert not list(tmp_path.glob("*.png"))
    finally:
        play.close()
    print({"execution": result, "comparison": comparison})
