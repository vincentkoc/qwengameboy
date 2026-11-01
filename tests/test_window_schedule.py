"""Delayed WY/LCDC writes checked at fixed clocks against the independent PPU."""

import copy

import pytest
from test_lcd_timing import powered
from test_palette_priority import cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_ppu import SameBoyPPUTrace


@pytest.mark.parametrize("kind", ["wy", "lcdc"])
@pytest.mark.parametrize("dot", [0, 1, 79, 100, 350, 455])
@pytest.mark.parametrize("enable_phase", range(4))
def test_delayed_window_comparison_and_complete_pixels(sources, kind, dot, enable_phase):  # noqa: F811
    p = Peripherals(lcd_timing="dmg", lcd_startup="dmg")
    p.mirror[0xFF41], p.lyc_line = 0x84, True
    c = SameBoyPPUTrace(cartridge(0), sources, capacity=8)

    def write(address, value):
        p.write(address, value)
        assert c._probe.lib.qgb_sameboy_ppu_write(c._probe.context, address, value) == 0

    def tick(count):
        p.tick(count)
        c._advance(p.cycle)

    try:
        write(0xFF40, 0x11)
        write(0xFF47, 0xE4)
        write(0xFF4A, 200 if kind == "wy" else 2)
        write(0xFF4B, 95)
        for row in range(8):
            write(0x8000 + 2 * row, 255)  # Original background shade 1.
            write(0x8011 + 2 * row, 255)  # Original window shade 2.
        for address in range(0x9C00, 0xA000):
            write(address, 1)
        tick(75000 + enable_phase)
        write(0xFF40, 0xF1 if kind == "wy" else 0xD1)
        elapsed = 70222 + 455 + 456 + dot
        tick(elapsed)
        assert p.ly == 2 and p.lcd_dot == dot
        assert not p.window_y_triggered and not c.window_pipeline()["triggered"]
        write(0xFF4A, 2) if kind == "wy" else write(0xFF40, 0xF1)
        saved = p.snapshot()
        for step in range(9):
            assert p.window_y_triggered == bool(c.window_pipeline()["triggered"]), step
            if step < 8:
                tick(1)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(8)
        assert p.snapshot() == expected
        tick(70222 + 65665 - elapsed - 8)
        frames = [f for f in c.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert len(frames) == 2
        assert frames[-1]["cycle"] == p.cycle
        assert p.last_frame == frames[-1]["pixels"]
    finally:
        c.close()


@pytest.mark.parametrize("kind", ["wy", "lcdc"])
@pytest.mark.parametrize("delay", [0, 1, 2, 3, 4])
def test_new_write_before_or_after_the_strobe_uses_current_registers(sources, kind, delay):  # noqa: F811
    p, c = powered(sources)

    def write(address, value):
        p.write(address, value)
        assert c._probe.lib.qgb_sameboy_ppu_write(c._probe.context, address, value) == 0

    def tick(count):
        for _ in range(count):
            p.tick(1)
            c._advance(p.cycle)
            assert p.window_y_triggered == bool(c.window_pipeline()["triggered"])

    try:
        write(0xFF4A, 200)
        write(0xFF40, 0xB1)
        p.tick(70222 + 455 + 456 + 100)
        c._advance(p.cycle)
        write(0xFF4A, 2)
        tick(delay)
        write(0xFF4A, 20) if kind == "wy" else write(0xFF40, 0x91)
        tick(8)
        assert p.window_y_triggered is (delay >= 2)
    finally:
        c.close()


def test_pending_window_snapshot_guards_and_legacy_admission(tmp_path):
    from qwengameboy import checkpoint

    p = Peripherals(lcd_timing="dmg")
    p.write(0xFF40, 0xB1)
    saved = p.snapshot()
    assert saved["version"] == 21 and p.window_check_at == 3 and p.window_off_phase == 0
    path = tmp_path / "pending-window.safetensors"
    checkpoint.save_snapshot(saved, path)
    p.tick(4)
    expected = p.snapshot()
    p.restore(checkpoint.load_snapshot(path))
    p.tick(4)
    assert p.snapshot() == expected
    p.restore(saved)
    for changes in (
        {"window_check_at": True}, {"window_check_at": -1}, {"window_check_at": 5},
        {"window_check_at": 1.0}, {"lcd_timing": "legacy"}, {"window_y_triggered": True},
        {"mirror": bytearray(65536)},
    ):
        bad = copy.deepcopy(saved)
        bad["state"].update(changes)
        with pytest.raises(ValueError, match="pending WY"):
            p.restore(bad)
        assert p.snapshot() == saved
    bad = copy.deepcopy(saved)
    del bad["state"]["window_check_at"]
    with pytest.raises(ValueError, match="pending WY"):
        p.restore(bad)
    bad = copy.deepcopy(saved)
    bad["version"] = 20
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(bad)
    # Older schemas had no delayed-write contract; no historic write is guessed.
    p.tick(8)
    old = p.snapshot()
    old["version"] = 20
    del old["state"]["window_check_at"]
    p.restore(old)
    assert p.window_check_at == 0
    for value in (True, -1, 4, 1.0, None):
        bad = copy.deepcopy(old)
        bad["version"] = 21
        bad["state"]["window_off_phase"] = value
        with pytest.raises(ValueError, match="off-clock phase"):
            p.restore(bad)
    bad = p.snapshot()
    del bad["state"]["window_off_phase"]
    with pytest.raises(ValueError, match="off-clock phase"):
        p.restore(bad)
    p.write(0xFF40, 0x11)
    p.tick(2)
    old = p.snapshot()
    assert p.window_off_phase == 2
    old["version"] = 20
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(old)


@pytest.mark.parametrize("phase", range(4))
def test_startup_strobe_and_vblank_latch_reset_match_independent_ppu(sources, phase):  # noqa: F811
    p, c = powered(sources)

    def write(address, value):
        p.write(address, value)
        assert c._probe.lib.qgb_sameboy_ppu_write(c._probe.context, address, value) == 0

    def tick(count):
        for _ in range(count):
            p.tick(1)
            c._advance(p.cycle)
            assert p.window_y_triggered == bool(c.window_pipeline()["triggered"])

    try:
        write(0xFF40, 0x11)
        p.tick(75000 + phase)
        c._advance(p.cycle)
        write(0xFF40, 0xB1)
        assert not p.window_y_triggered
        saved = p.snapshot()
        tick(8)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(8)
        assert p.snapshot() == expected
        assert p.window_y_triggered is (phase != 2)
        write(0xFF4A, 200)  # Retain the match until the next frame, not VBlank.
        p.tick(65660 - 8)
        c._advance(p.cycle)
        tick(8)
        assert p.ly == 144 and p.window_y_triggered is (phase != 2)
        p.tick(70218 - 65668)
        c._advance(p.cycle)
        tick(8)
        assert p.ly == 0 and not p.window_y_triggered
    finally:
        c.close()
