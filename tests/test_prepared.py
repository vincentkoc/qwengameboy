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


@pytest.mark.parametrize("feedback", [False, True, "phase"], ids=["token", "vector", "phase"])
def test_declared_prepared_halt_runs_actual_phases_and_independent_disk_replay(tmp_path, feedback):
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
        feedback=bool(feedback),
        phase_feedback=feedback == "phase",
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
        (
            lambda d: (
                d["state"]["registers"].update({core.STATUS: 1}),
                d.pop("ei_settled", None),
            ),
            "settled EI",
        ),
        (lambda d: d["state"]["registers"].update({core.STATUS: 4}), "IME"),
        (lambda d: d["state"]["memory"].__setitem__(0xFF07, 5), "VBlank"),
    ):
        changed = copy.deepcopy(source)
        changed["state"]["memory"] = bytearray(changed["state"]["memory"])
        mutate(changed)
        with pytest.raises(ValueError, match=match):
            create(c, w, data, changed)


def test_actual_active_prepared_start_requires_reference_ei_guard(tmp_path):
    data = bytearray(original_cartridge())
    # After EI/NOP the original guest runs an active ROM loop, not HALT.
    data[36:47] = bytes([0x3E, 1, 0xEA, 255, 255, 0xFB, 0, 0, 0xC3, 43, 0])
    data[0x40] = 0xD9
    data = bytes(data)
    play = ReferencePlay(data, None, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        source = play.start_document()
        assert source["state"]["registers"][core.STATUS] == 1 and source["ei_settled"]
    finally:
        play.close()
    c = core.compile_core(
        core.dmg_pages(),
        len(data),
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
    result = validate(m, data, 16, reference=ref)
    assert result["instructions"] == 16 and result["t_cycles"] > 0
    for guard in (False, 1, None):
        source["ei_settled"] = guard
        with pytest.raises(ValueError, match="settled EI"):
            create(c, w, data, source)


def test_disconnected_external_wait_is_explicit_zero_bit_initial_condition():
    data = bytearray(original_cartridge())
    # Ordinary guest initializes an external serial wait, then VBlank HALT.
    code = bytes([0x3E, 0x80, 0xE0, 2, 0x3E, 1, 0xEA, 255, 255, 0xFB, 0x76, 0x18, 0xFD])
    data[36 : 36 + len(code)] = code
    data[0x40] = 0xD9
    data = bytes(data)
    play = ReferencePlay(data, None, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        source = play.start_document()
        assert source["serial_never_connected"] is True
        assert source["state"]["memory"][0xFF02] == 0x80
    finally:
        play.close()
    c = core.compile_core(
        core.dmg_pages(),
        len(data),
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    weights = emit(c)
    for value in (False, None, 1):
        changed = copy.deepcopy(source)
        changed["serial_never_connected"] = value
        with pytest.raises(ValueError, match="disconnected reference provenance"):
            create(c, weights, data, changed)
    changed = copy.deepcopy(source)
    changed["state"]["memory"] = bytearray(changed["state"]["memory"])
    changed["state"]["memory"][0xFF02] = 0x81
    with pytest.raises(ValueError, match="declared unclocked"):
        create(c, weights, data, changed)
    m, ref = create(c, weights, data, source)
    assert m.host.serial_bits == m.host.serial_dot == 0
    report = validate(m, data, 16, reference=ref)
    assert report["instructions"] == 16 and report["t_cycles"] > 0
    assert m.host.serial_bits == m.host.serial_dot == 0
    assert m.host.mirror[0xFF02] == ref.bus.ram[0xFF02] == 0x80
    assert not any(e.source == "serial" for e in m.host.events)
