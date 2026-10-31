"""Speculation must undo current state and appended history at hardware edges."""

import pytest

from qwengameboy.peripherals import Peripherals


@pytest.mark.parametrize(
    "edge", ["quiet", "dma_start", "dma_end", "serial", "timer", "stat", "mode3", "vblank", "frame"]
)
def test_tick_rewind_and_replay_match_complete_snapshot(edge):
    p = Peripherals()
    p.mirror[0x8000:0x8010] = bytes([0xAA, 0x55] * 8)
    p.write(0xFF47, 0xE4)
    p.write(0xFF40, 0x91)
    p.tick(2 * 70224)  # Real immutable event/frame history, not fabricated entries.
    if edge in ("dma_start", "dma_end"):
        p.mirror[0xC000:0xC0A0] = bytes(range(160))
        p.write(0xFF46, 0xC0)
        if edge == "dma_end":
            p.tick(644)
    elif edge == "serial":
        p.write(0xFF01, 0x96)
        p.write(0xFF02, 0x81)
        p.tick(511)
    elif edge == "timer":
        p.write(0xFF04, 0)
        p.write(0xFF05, 255)
        p.write(0xFF06, 42)
        p.write(0xFF07, 5)
        p.tick(16)
    elif edge == "stat":
        p.write(0xFF41, 0)
    elif edge == "mode3":
        p.tick(76)
    elif edge == "vblank":
        p.tick(144 * 456 - 4)
    elif edge == "frame":
        p.tick(70224 - 4)
    before = p.snapshot()
    saved = p.speculative_snapshot()
    events = p.tick(8)
    expected = p.snapshot()
    p.rewind_speculation(saved)
    assert p.snapshot() == before
    assert p.tick(8) == events
    assert p.snapshot() == expected
