"""Independent selected-object fetches during WRAM DMA; no CPU input oracle."""

import copy

import pytest
from test_lcd_timing import powered
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.peripherals import Peripherals


def scene(oracle_sources, x, replacement, objects=None):
    p, checker = powered(oracle_sources)
    p.dma_timing, p.split_bus = "dmg-cycle", True
    write = checker._probe.lib.qgb_sameboy_ppu_write

    def store(address, value):
        p.write(address, value)
        assert write(checker._probe.context, address, value) == 0

    store(0xFF40, 0x11)
    for address, values in (
        (0x8000, bytes([255, 0] * 8 + [0, 255] * 8 + [255, 255] * 16)),
        (0xFE00, objects if objects is not None else bytes([16, x + 8, 1, 0]) + bytes(156)),
        (0xC000, replacement),
    ):
        for i, value in enumerate(values):
            store(address + i, value)
    store(0xFF48, 0xE4)
    store(0xFF49, 0xE4)
    p.tick(75000)
    checker._advance(p.cycle)
    store(0xFF40, 0x93)
    return p, checker, store


@pytest.mark.parametrize("dot", [0, 20, 76, 101, 102, 107, 108, 109, 110, 115, 116, 300])
@pytest.mark.parametrize("x", [8, 15, 24])
@pytest.mark.parametrize("replacement", [bytes([16, 32, 1, 0]) + bytes(156), bytes([3, 32] * 80)])
def test_full_visible_overlap_frame_matches_independent_fetch_pixels(sources, dot, x, replacement):  # noqa: F811
    p, checker, store = scene(sources, x, replacement)
    try:
        enable = p.cycle
        p.tick(70222 + 455 + dot)
        checker._advance(p.cycle)
        store(0xFF46, 0xC0)
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert p.last_frame == normal[-1]["pixels"]
        assert p.mirror[0xFE00:0xFEA0] == replacement
    finally:
        checker.close()


@pytest.mark.parametrize("x,read_dot", [(8, 108), (9, 108), (15, 110), (16, 116), (24, 124)])
def test_delayed_tile_latch_clock_and_pending_snapshot_match_independent_fetch(sources, x, read_dot):  # noqa: F811
    p, checker, store = scene(sources, x, bytes([3, 32] * 80))
    try:
        p.tick(70222 + 455 + 20)
        checker._advance(p.cycle)
        store(0xFF46, 0xC0)
        pending, changed = None, []
        previous_tile = 0
        for dot in range(20, 141):
            before = checker._probe.stats()
            reference = checker.object_pipeline()
            assert checker._probe.stats() == before
            if reference["oam_y_or_tile"] != previous_tile and dot > 80:
                changed.append(dot)
            previous_tile = reference["oam_y_or_tile"]
            selected = next((obj for i, obj in p.line_sprites if i == 0), None)
            if dot >= read_dot and selected is not None:
                assert selected[2:] == (reference["oam_y_or_tile"], reference["flags"])
            if p.object_fetches and pending is None:
                pending = p.snapshot()
            p.tick(1)
            checker._advance(p.cycle)
        assert changed == [read_dot] and pending is not None
        expected = p.snapshot()
        remaining = p.cycle - pending["state"]["cycle"]
        p.restore(pending)
        p.tick(remaining)
        assert p.snapshot() == expected
    finally:
        checker.close()
    with pytest.raises(RuntimeError, match="closed"):
        checker.object_pipeline()


def test_pending_fetch_snapshot_rejects_corruption_and_legacy_active_profile():
    p = Peripherals(dma_timing="dmg-cycle", lcd_timing="dmg", split_bus=True)
    p.write(0xFF40, 0x93)
    p.line_sprites, p.sprite_done = [(0, (16, 16, 1, 0))], {0}
    p.ppu_x, p.ppu_stall = 8, 10
    p.object_fetches = [(p.cycle + 6, 0)]
    saved = p.snapshot()
    for changes in (
        {"object_fetches": [(p.cycle, 0)]}, {"object_fetches": [(p.cycle + 121, 0)]},
        {"object_fetches": [(True, 0)]}, {"object_fetches": [(p.cycle + 1, 40)]},
        {"object_fetches": [(p.cycle + 1, 1)]}, {"object_fetches": [[p.cycle + 1, 0]]},
        {"object_fetches": [(p.cycle + 1, 0), (p.cycle + 2, 0)]},
        {"ppu_stall": 0}, {"sprite_done": set()}, {"dma_timing": "dmg"},
    ):
        bad = copy.deepcopy(saved)
        bad["state"].update(changes)
        with pytest.raises(ValueError, match="object fetch"):
            p.restore(bad)
        assert p.snapshot() == saved
    bad = copy.deepcopy(saved)
    del bad["state"]["object_fetches"]
    with pytest.raises(ValueError, match="object fetch"):
        p.restore(bad)
    # A schema-17 state predates the delayed WY comparison this LCDC write
    # schedules; without it the object-fetch guard is the one that must fire.
    del bad["state"]["window_check_at"]
    bad["version"] = 17
    with pytest.raises(ValueError, match="legacy active object fetch"):
        p.restore(bad)
    old = Peripherals(dma_timing="dmg-cycle", lcd_timing="dmg", split_bus=True).snapshot()
    old["version"] = 17
    del old["state"]["object_fetches"]
    p.restore(old)
    assert p.object_fetches == [] and p.dma_timing == "dmg-cycle"


@pytest.mark.parametrize("dot", [20, 101, 115, 116])
@pytest.mark.parametrize("objects", [
    bytes([16, 16, 1, 0, 16, 16, 3, 0]) + bytes(152),
    bytes([16, 16, 1, 0, 16, 24, 3, 0, 16, 32, 1, 0]) + bytes(148),
])
def test_multiple_fetch_deadlines_and_priority_match_independent_pixels(sources, dot, objects):  # noqa: F811
    p, checker, store = scene(sources, 8, bytes([3, 32] * 80), objects)
    try:
        enable = p.cycle
        p.tick(70222 + 455 + dot)
        checker._advance(p.cycle)
        store(0xFF46, 0xC0)
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert p.last_frame == normal[-1]["pixels"]
    finally:
        checker.close()
