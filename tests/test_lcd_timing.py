"""Opt-in LCD clocks checked against a CPU-disabled independent DMG PPU."""

import copy
from types import SimpleNamespace

import pytest
from test_palette_priority import cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_ppu import SameBoyPPUTrace


def powered(oracle_sources, lyc=0, enables=0):
    checker = SameBoyPPUTrace(cartridge(0), oracle_sources, capacity=8)
    p = Peripherals(lcd_timing="dmg", lcd_startup="dmg")
    # Shared known post-firmware STAT coincidence, before LCD-off writes.
    p.mirror[0xFF41], p.lyc_line = 0x84, True
    write = checker._probe.lib.qgb_sameboy_ppu_write
    for address, value in (
        (0xFF40, 0x11),
        (0xFF41, enables),
        (0xFF45, lyc),
        (0xFF0F, 0),
        (0xFF47, 0xE4),
    ):
        p.write(address, value)
        assert write(checker._probe.context, address, value) == 0
    p.tick(75000)
    checker._advance(75000)
    p.write(0xFF40, 0x91)
    assert write(checker._probe.context, 0xFF40, 0x91) == 0
    return p, checker


@pytest.mark.parametrize(
    "lyc,enables", [(0, 0), (0, 8), (0, 16), (0, 32), (0, 64), (1, 64), (144, 64), (153, 64)]
)
def test_each_t_cycle_ly_stat_and_irq_matches_cpu_disabled_oracle(sources, lyc, enables):  # noqa: F811
    p, checker = powered(sources, lyc, enables)
    try:
        for elapsed in range(140449):
            observed = checker.signals()
            actual = dict(
                ly=p.mirror[0xFF44],
                stat=p.mirror[0xFF41],
                **{"if": p.mirror[0xFF0F]},
                lyc_line=int(p.lyc_line),
                stat_line=int(p.stat_line),
            )
            assert actual == {name: observed[name] for name in actual}, (elapsed, actual, observed)
            p.tick(1)
            checker._advance(p.cycle)
        assert p.frame_cycles == [75000 + 70222, 75000 + 140446]
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert [f["cycle"] for f in normal] == [75000 + 65663, 75000 + 135887]
        assert all(f["pixels"] == bytes(23040) for f in normal)
        assert p.last_frame == bytes(23040)
    finally:
        checker.close()


def test_timing_latches_replay_and_legacy_admission():
    p = Peripherals(lcd_timing="dmg")
    p.write(0xFF40, 0x91)
    p.tick(100)
    pending = p.snapshot()
    p.tick(75000)
    expected = p.snapshot()
    p.restore(pending)
    p.tick(75000)
    assert p.snapshot() == expected
    for changes in (
        {"lcd_timing": "unknown"},
        {"lcd_first_line": 1},
        {"ppu_hblank_at": True},
        {"ppu_hblank_at": -1},
        {"ppu_hblank_at": p.cycle + 2},
        {"lcd_first_line": True, "ly": 1},
    ):
        bad = copy.deepcopy(expected)
        bad["state"].update(changes)
        with pytest.raises(ValueError, match="LCD timing"):
            p.restore(bad)
        assert p.snapshot() == expected
    for name in ("lcd_timing", "lcd_first_line", "ppu_hblank_at"):
        bad = copy.deepcopy(expected)
        del bad["state"][name]
        with pytest.raises(ValueError, match="LCD timing"):
            p.restore(bad)
    legacy = Peripherals().snapshot()
    legacy["version"] = 13
    for name in ("lcd_timing", "lcd_first_line", "ppu_hblank_at"):
        del legacy["state"][name]
    p.restore(legacy)
    assert p.lcd_timing == "legacy" and not p.lcd_first_line and p.ppu_hblank_at == 0
    pending["version"] = 13
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(pending)


@pytest.mark.parametrize("elapsed", [0, 1, 252, 253, 453, 65660, 65662, 69770, 70221])
def test_transition_latches_replay_before_and_after_edges(elapsed):
    p = Peripherals(lcd_timing="dmg", lcd_startup="dmg")
    p.write(0xFF40, 0x91)
    p.tick(elapsed)
    saved = p.snapshot()
    p.tick(12)
    expected = p.snapshot()
    p.restore(saved)
    p.tick(12)
    assert p.snapshot() == expected


def test_separate_read_write_gate_gap_is_explicit(sources):  # noqa: F811
    p, checker = powered(sources)
    try:
        p.tick(70222 + 455 + 4 * 456 + 77)
        checker._advance(p.cycle)
        signals = checker.signals()
        assert p.ly == signals["ly"] == 5 and p.mirror[0xFF41] & 3 == 2
        assert signals["vram_read_blocked"] and not signals["vram_write_blocked"]
        # Existing compiled BUS ABI couples reads/writes to public mode bits.
        # This profile qualifies clocks; it does not claim these split gates.
        assert not p.bus_flags() & 2
    finally:
        checker.close()


def test_timing_requires_reset_entry_with_generated_write_phases():
    compiled = SimpleNamespace(tables={"timed_reads": True, "timed_writes": True})
    for options in (
        {"lcd_timing": "unknown"},
        {"lcd_timing": "dmg", "host_start": {}},
        {"lcd_timing": "dmg", "ram_image": bytes(65536)},
    ):
        with pytest.raises(ValueError, match="LCD timing"):
            Machine(compiled, None, b"", timing="reads", **options)
    compiled.tables["timed_writes"] = False
    with pytest.raises(ValueError, match="LCD timing"):
        Machine(compiled, None, b"", timing="reads", lcd_timing="dmg")


@pytest.mark.parametrize("dot", [123, 175, 235, 251])
def test_generated_clock_palette_edge_matches_all_independent_pixels(sources, dot):  # noqa: F811
    p, checker = powered(sources)
    write = checker._probe.lib.qgb_sameboy_ppu_write
    try:
        # Original color-1 tile, initialized during a second long LCD-off period.
        p.write(0xFF40, 0x11)
        assert write(checker._probe.context, 0xFF40, 0x11) == 0
        for row in range(8):
            p.write(0x8000 + 2 * row, 255)
            assert write(checker._probe.context, 0x8000 + 2 * row, 255) == 0
        p.tick(75000)
        checker._advance(p.cycle)
        p.write(0xFF40, 0x91)
        assert write(checker._probe.context, 0xFF40, 0x91) == 0
        enable = p.cycle
        edge = enable + 70222 + 455 + 4 * 456 + dot
        p.tick(edge - p.cycle)
        checker._advance(edge)
        p.write(0xFF47, 0xE8)
        assert write(checker._probe.context, 0xFF47, 0xE8) == 0
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        expected = bytes(
            2 if y > 5 or y == 5 and x >= dot - 93 else 1 for y in range(144) for x in range(160)
        )
        assert p.last_frame == normal[-1]["pixels"] == expected
    finally:
        checker.close()
