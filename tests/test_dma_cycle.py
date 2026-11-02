"""Separate per-T DMA pipeline, checked against the independent peripheral."""

import copy
from types import SimpleNamespace

import pytest
from test_lcd_timing import powered
from test_sameboy_dma import source_bytes
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals


def prepare(oracle_sources, *, enables=0):
    p, checker = powered(oracle_sources, lyc=1, enables=enables)
    p.dma_timing, p.split_bus = "dmg-cycle", True
    write = checker._probe.lib.qgb_sameboy_ppu_write
    for page in (0xC0, 0xD0):
        for i, value in enumerate(source_bytes(page)):
            p.write(page * 256 + i, value)
            assert write(checker._probe.context, page * 256 + i, value) == 0
    return p, checker


def check_sample(p, checker, elapsed):
    state = checker._probe.dma_state()
    assert bytes(p.mirror[0xFE00:0xFEA0]) == state["oam"], elapsed
    assert p.dma_ppu_active() == state["active"], elapsed
    observed = checker.signals()
    actual = dict(ly=p.mirror[0xFF44], stat=p.mirror[0xFF41],
                  **{"if": p.mirror[0xFF0F]}, lyc_line=int(p.lyc_line),
                  stat_line=int(p.stat_line))
    assert actual == {name: observed[name] for name in actual}, (elapsed, actual, observed)


def write_dma(p, checker, page):
    p.write(0xFF46, page)
    assert checker._probe.lib.qgb_sameboy_ppu_write(checker._probe.context, 0xFF46, page) == 0


@pytest.mark.parametrize("enables", [0, 8, 16, 32, 64, 0x78])
@pytest.mark.parametrize("dot", [0, 20, 76, 80, 200, 300, 450])
def test_each_t_dma_oam_and_stat_irq_signals_match_independent_peripheral(sources, enables, dot):  # noqa: F811
    p, checker = prepare(sources, enables=enables)
    try:
        p.tick(453 + dot)
        checker._advance(p.cycle)
        write_dma(p, checker, 0xC0)
        saved = p.snapshot()
        for elapsed in range(651):
            check_sample(p, checker, elapsed)
            if elapsed in (5, 6, 641, 642, 645, 646):
                expected_count = 0 if elapsed < 6 else min(160, (elapsed - 6) // 4 + 1)
                assert p.mirror[0xFE00:0xFEA0] == (
                    source_bytes(0xC0)[:expected_count] + bytes(160 - expected_count)
                )
                assert bool(p.bus_flags() & 1) == (6 <= elapsed < 646)
            p.tick(1)
            checker._advance(p.cycle)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(651)
        assert p.snapshot() == expected
    finally:
        checker.close()


@pytest.mark.parametrize("restart", [0, 1, 2, 5, 6, 8, 40, 641, 642, 643, 645, 646])
def test_each_t_restart_copy_and_mode_signals_match_independent_peripheral(sources, restart):  # noqa: F811
    p, checker = prepare(sources, enables=0x78)
    try:
        p.tick(453 + 20)
        checker._advance(p.cycle)
        write_dma(p, checker, 0xC0)
        p.tick(restart)
        checker._advance(p.cycle)
        write_dma(p, checker, 0xD0)
        saved = p.snapshot()
        for elapsed in range(651):
            check_sample(p, checker, (restart, elapsed))
            p.tick(1)
            checker._advance(p.cycle)
        assert p.mirror[0xFE00:0xFEA0] == source_bytes(0xD0)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(651)
        assert p.snapshot() == expected
    finally:
        checker.close()


def test_per_t_dma_admission_rejects_incompatible_profiles_and_pending_latches():
    for options in ({}, {"lcd_timing": "dmg"}, {"split_bus": True}):
        with pytest.raises(ValueError, match="DMA timing"):
            Peripherals(dma_timing="dmg-cycle", **options)
    tables = {"timed_reads": True, "timed_writes": True, "split_bus": True, "bus_start": True}
    for changes, options in (
        ({"split_bus": False}, {"lcd_timing": "dmg"}),
        ({"bus_start": False}, {"lcd_timing": "dmg"}),
        ({}, {}),
        ({}, {"lcd_timing": "dmg", "host_start": {}}),
    ):
        with pytest.raises(ValueError, match="DMA timing"):
            Machine(SimpleNamespace(tables=tables | changes), None, b"", timing="reads",
                    dma_timing="dmg-cycle", **options)
    p = Peripherals(dma_timing="dmg-cycle", lcd_timing="dmg", split_bus=True)
    p.write(0xFF46, 0xC0)
    p.tick(1)
    saved = p.snapshot()
    assert saved["version"] >= 20
    for changes in (
        {"dma_start_cycle": p.cycle}, {"dma_start_cycle": p.cycle + 7},
        {"dma_index": 0}, {"dma_dot": 1}, {"dma_dot": True},
        {"dma_pending_source": 0xC001}, {"dma_pending_source": True},
        {"lcd_timing": "legacy"}, {"split_bus": False},
    ):
        invalid = copy.deepcopy(saved)
        invalid["state"].update(changes)
        with pytest.raises(ValueError, match="DMA"):
            p.restore(invalid)
        assert p.snapshot() == saved
    invalid = copy.deepcopy(saved)
    invalid["version"] = 16
    # A real v16 document predates this field. Leave DMA as the rejection
    # under test instead of accidentally testing a later window-phase guard.
    invalid["state"].pop("window_off_phase")
    with pytest.raises(ValueError, match="DMA"):
        p.restore(invalid)
    legacy = Peripherals(dma_timing="dmg").snapshot()
    legacy["version"] = 16
    p.restore(legacy)
    assert p.dma_timing == "dmg" and p.dma_start_cycle == 0
