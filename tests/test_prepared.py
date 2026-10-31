import copy

import pytest
from test_reference_play import original_cartridge

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.player import Action
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay
from qwengameboy.sparse_weights import emit


def test_declared_prepared_halt_runs_actual_phases_and_independent_disk_replay(tmp_path):
    data = bytearray(original_cartridge())
    # Original reference guest enables VBlank IRQs and waits with HALT; its
    # RETI handler and all RAM were executed normally before export.
    data[36:45] = bytes([0x3E, 1, 0xEA, 0xFF, 0xFF, 0xFB, 0x76, 0x18, 0xFD])
    data[0x40] = 0xD9
    data = bytes(data)
    play = ReferencePlay(data, tmp_path / "recipe.json", tmp_path / "frame.png")
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        path = tmp_path / "start.safetensors"
        play.export_start(path)
        source = checkpoint.load_snapshot(path)
    finally:
        play.close()
    assert source["state"]["registers"][core.STATUS] == 5
    assert source["state"]["source_timing"]["ly"] == 144
    c = core.compile_core(
        core.dmg_pages(),
        0x8000,
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    w = emit(c)
    m, ref = create(c, w, data, source)
    initial_frames = m.host.completed_frames
    assert initial_frames == 0 and not m.host.frame_hashes
    assert m.host.last_frame == source["pixels"]
    assert m.host.ly == 144 and m.host.divider == source["state"]["source_timing"]["divider"]
    saved = tmp_path / "checked.safetensors"
    first = validate(m, data, 8, reference=ref, save_path=saved)
    second = validate(m, data, 8, reference=ref)
    assert first["t_cycles"] >= 20 and second["instructions"] == 16
    assert m.commits[0][core.FIELDS.index(core.PCLO)] % 256 == 0x40
    assert m.host.completed_frames == 0  # Source pixels never count as a new frame.
    replay, _ = create(c, w, data, source)
    replay_ref = restore_validated(replay, data, saved)
    result = validate(replay, data, 8, reference=replay_ref)
    assert result["trace_sha256"] == second["trace_sha256"]
    assert result["phase_trace_sha256"] == second["phase_trace_sha256"]
    assert replay.host.snapshot() == m.host.snapshot()
    for mutate, match in (
        (lambda d: d["recipe"].update(rom_sha256="wrong"), "provenance"),
        (lambda d: d["state"]["registers"].update({core.STATUS: 1}), "HALT"),
        (lambda d: d["state"]["registers"].update({core.STATUS: 4}), "IME"),
        (lambda d: d["state"]["memory"].__setitem__(0xFF07, 5), "VBlank"),
    ):
        changed = copy.deepcopy(source)
        changed["state"]["memory"] = bytearray(changed["state"]["memory"])
        mutate(changed)
        with pytest.raises(ValueError, match=match):
            create(c, w, data, changed)
