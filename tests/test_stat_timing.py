"""Opt-in one-T STAT conflicts against the pinned independent peripheral."""

import copy
import hashlib
import json

import pytest
from test_lcd_timing import powered
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_ppu import SameBoyPPUTrace


@pytest.mark.parametrize("enables", [0, 8, 32, 64, 0x48, 0x78])
@pytest.mark.parametrize("requested", [0, 8, 32, 64, 0x78])
@pytest.mark.parametrize("elapsed", [452, 453, 454, 704, 705, 706, 707, 908, 909, 69768, 70221, 70222])
def test_stat_conflict_edges_match_independent_one_t_peripheral(
    sources, enables, elapsed, requested  # noqa: F811
):
    p, checker = powered(sources, lyc=0, enables=enables)
    p.stat_timing = "dmg"  # Host-only peripheral fixture; no CPU execution claim.
    try:
        p.tick(elapsed)
        checker._advance(p.cycle)
        p.write(0xFF0F, 0)
        assert checker._probe.lib.qgb_sameboy_ppu_write(checker._probe.context, 0xFF0F, 0) == 0
        p.write(0xFF41, requested)
        assert checker._probe.lib.qgb_sameboy_ppu_stat_write(checker._probe.context, requested) == 0
        saved = p.snapshot()
        for after in range(8):
            reference = checker.signals()
            assert p.mirror[0xFF44] == reference["ly"], (elapsed, after)
            assert p.mirror[0xFF41] & 7 == reference["stat"] & 7, (elapsed, after)
            if after:
                assert p.mirror[0xFF41] == reference["stat"], (elapsed, after)
            else:
                assert p.stat_write_mask == reference["stat"] & 0x78, (elapsed, after)
            assert p.mirror[0xFF0F] == reference["if"], (elapsed, after)
            assert p.stat_line == bool(reference["stat_line"]), (elapsed, after)
            assert p.lyc_line == bool(reference["lyc_line"]), (elapsed, after)
            p.tick(1)
            checker._advance(p.cycle)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(8)
        assert p.snapshot() == expected
    finally:
        checker.close()


def test_transient_snapshot_admission_and_legacy_migration():
    p = Peripherals(lcd_timing="dmg", stat_timing="dmg")
    p.write(0xFF40, 0x91)
    p.tick(453 + 251)
    p.write(0xFF41, 0)
    saved = p.snapshot()
    assert saved["version"] == 16 and p.stat_write_until == p.cycle + 1
    for name, value in (
        ("stat_timing", "bad"), ("stat_write_mask", True), ("stat_write_mask", 1),
        ("stat_write_mask", 0), ("stat_write_until", p.cycle + 4), ("lcd_timing", "legacy"),
        ("stat_write_mask", 0x58),
    ):
        bad = copy.deepcopy(saved)
        bad["state"][name] = value
        with pytest.raises(ValueError, match="STAT timing"):
            p.restore(bad)
        assert p.snapshot() == saved
    for name in ("stat_timing", "stat_write_mask"):
        bad = copy.deepcopy(saved)
        del bad["state"][name]
        with pytest.raises(ValueError, match="STAT timing"):
            p.restore(bad)
    old = Peripherals(lcd_timing="dmg").snapshot()
    old["version"] = 15
    del old["state"]["stat_timing"], old["state"]["stat_write_mask"]
    p.restore(old)
    assert p.stat_timing == "legacy" and p.stat_write_mask == 0
    saved["version"] = 15
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(saved)
    with pytest.raises(ValueError, match="DMG LCD"):
        Peripherals(stat_timing="dmg")


@pytest.mark.parametrize("enables", [8, 64, 0x48, 0x78])
@pytest.mark.parametrize("elapsed", [453, 704, 706, 69767, 69768, 69770, 69774, 70222])
@pytest.mark.parametrize("lyc", [0, 1, 153, 255])
def test_active_lyc_write_recomputes_irq_without_inferred_phase(
    sources, enables, elapsed, lyc  # noqa: F811
):
    p, checker = powered(sources, lyc=0, enables=enables)
    p.stat_timing = "dmg"
    try:
        p.tick(elapsed)
        checker._advance(p.cycle)
        p.write(0xFF0F, 0)
        assert checker._probe.lib.qgb_sameboy_ppu_write(checker._probe.context, 0xFF0F, 0) == 0
        p.write(0xFF45, lyc)
        assert checker._probe.lib.qgb_sameboy_ppu_write(checker._probe.context, 0xFF45, lyc) == 0
        for after in range(8):
            reference = checker.signals()
            actual = {"ly": p.mirror[0xFF44], "stat": p.mirror[0xFF41],
                      "if": p.mirror[0xFF0F], "stat_line": int(p.stat_line),
                      "lyc_line": int(p.lyc_line)}
            assert actual == {k: reference[k] for k in actual}, (elapsed, after)
            p.tick(1)
            checker._advance(p.cycle)
    finally:
        checker.close()


def test_stat_replay_option_rejects_before_loading_sources():
    with pytest.raises(ValueError, match="STAT writes"):
        SameBoyPPUTrace(b"", None, stat_writes="bad")


def test_stat_constructor_and_cli_reject_before_model_or_asset_loading(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from qwengameboy.bootproof import main
    from qwengameboy.machine import Machine

    compiled = SimpleNamespace(tables={"timed_reads": True, "timed_writes": True})
    for options in (
        {"stat_timing": "bad"}, {"stat_timing": "dmg"},
        {"stat_timing": "dmg", "lcd_timing": "dmg", "host_start": {}},
        {"stat_timing": "dmg", "lcd_timing": "dmg", "ram_image": b""},
    ):
        with pytest.raises(ValueError, match="STAT timing"):
            Machine(compiled, None, b"", timing="reads", **options)
    monkeypatch.setattr("sys.argv", [
        "bootproof", "--manifest", str(tmp_path / "absent.json"), "--name", "original",
        "--checkpoint", str(tmp_path / "absent.safetensors"),
        "--private-report", str(tmp_path / "unused.json"), "--configure-stat-off", "dmg",
    ])
    with pytest.raises(SystemExit) as raised:
        main()
    assert raised.value.code == 2 and not (tmp_path / "unused.json").exists()


def stat_cartridge():
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13E] = b"QGBSTATIRQ"
    body = bytearray([0xF3, 0xAF, 0xE0, 0x40, 0xE0, 0x0F, 0xE0, 0x41])
    body += bytes([0x3E, 255, 0xE0, 0x45, 0x21, 0, 0x80])
    for value in bytes([0xAA, 0x55] * 8):
        body += bytes([0x3E, value, 0x22])
    body += bytes([0x3E, 0xE4, 0xE0, 0x47, 0x3E, 0x91, 0xE0, 0x40])
    # 8 + 171*4 + 12 = 704 T after enable: line 1, dot 251. The old
    # four-T transient falsely reaches the later HBlank IRQ at dot 254.
    body += bytes([0x3E, 0]) + bytes(171) + bytes([0xE0, 0x41])
    body += bytes([0xF0, 0x0F, 0xEA, 0, 0xC0, 0x3E, 42, 0xEA, 1, 0xC0, 0x76])
    data[0x150:0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_stat_write_pixels_marker_and_disk_replay(sources, tmp_path, bus_start):  # noqa: F811
    from qwengameboy import core
    from qwengameboy.bootproof import new_reference, post_firmware, validate
    from qwengameboy.bootstate import restore_validated
    from qwengameboy.forward_tape import ForwardTape
    from qwengameboy.idle_cache import same_state
    from qwengameboy.machine import Machine
    from qwengameboy.sameboy_reference import SameBoyReference
    from qwengameboy.sparse_weights import emit

    data = stat_cartridge()
    compiled = core.compile_core(
        core.DEFAULT_PAGES, rom_size=len(data), mapper="mbc3", compact_address_gates=True,
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True,
        dmg_io=True, bus_start=bus_start, split_bus=True,
    )
    weights = emit(compiled)
    initial, memory = post_firmware()
    machine = Machine(
        compiled, weights, data, initial, memory, timing="reads",
        lcd_timing="legacy" if bus_start else "dmg",
        lcd_startup="legacy" if bus_start else "dmg",
        stat_timing="legacy" if bus_start else "dmg",
    )
    machine.enable_halt_io()
    reference = new_reference(machine, data)
    declaration = None
    if bus_start:
        prefix = validate(machine, data, 4, reference=reference)
        assert prefix["instructions"] == 4 and not machine.host.mirror[0xFF40] & 128
        numeric, inputs, phases = (
            machine.backend.snapshot(), list(machine.input_trace), list(machine.phase_tokens)
        )
        declaration = machine.configure_lcd_while_off(
            timing="dmg", startup="dmg", stat_timing="dmg"
        )
        assert declaration["previous"]["stat_timing"] == "legacy"
        assert declaration["selected"]["stat_timing"] == "dmg"
        assert same_state(numeric, machine.backend) and numeric["position"] == machine.backend.position
        assert inputs == list(machine.input_trace) and phases == list(machine.phase_tokens)
    tape = ForwardTape(machine, atomic=True)
    try:
        result = validate(
            machine, data, 50000, reference=reference, forward_tape=tape,
            stop_at_frame=2, save_path=tmp_path / "checked.safetensors",
        )
    finally:
        tape.detach()
    assert result["stop_reason"] == "completed_frame_target"
    assert machine.host.mirror[0xC000:0xC002] == bytes([0xE0, 42])
    expected = bytes(1 if x % 2 == 0 else 2 for _ in range(144) for x in range(160))
    assert machine.host.last_frame == expected
    checker = SameBoyPPUTrace(data, sources, capacity=8, stat_writes="dmg")
    try:
        proof = checker.replay(machine.phase_tokens, machine.host.cycle)
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert [hashlib.sha256(f["pixels"]).hexdigest() for f in frames] == machine.host.frame_hashes
        assert [f["pixels"] for f in frames] == [bytes(23040), expected]
    finally:
        checker.close()
    independent = SameBoyReference(data, sources)
    try:
        for _ in range(6):
            assert independent.frame()["frame_callback_complete"]
        assert independent.memory()[0xC000:0xC002] == bytes([0xE0, 42])
        assert independent.pixels() == expected
    finally:
        independent.close()
    peer = Machine(compiled, weights, data, initial, memory, timing="reads")
    peer_reference = restore_validated(peer, data, tmp_path / "checked.safetensors")
    assert peer.host.stat_timing == "dmg" and peer.host.snapshot() == machine.host.snapshot()
    reports = [validate(m, data, 32, reference=r) for m, r in (
        (machine, reference), (peer, peer_reference)
    )]
    assert same_state(machine.backend.snapshot(), peer.backend)
    assert machine.host.snapshot() == peer.host.snapshot()
    assert list(machine.input_trace) == list(peer.input_trace)
    for key in ("trace_sha256", "phase_trace_sha256", "t_cycles"):
        assert reports[0][key] == reports[1][key]
    print(json.dumps({"bus_start": bus_start, "inactive_configuration": declaration,
                      "instructions": result["instructions"],
                      "t_cycles": result["t_cycles"], "ppu": proof,
                      "frame_hashes": result["frame_hashes"]}))
