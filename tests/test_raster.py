import copy

import pytest

from qwengameboy.peripherals import Peripherals


def fine_scroll_screen():
    p = Peripherals()
    p.write(0xFF47, 0xE4)
    for y in range(8):
        p.write(0x8000 + 2 * y, 0x55)
        p.write(0x8001 + 2 * y, 0x33)
    p.write(0xFF43, 3)
    p.write(0xFF40, 0x91)
    return p


def test_fine_scroll_write_keeps_current_line_alignment_and_latches_next_line():
    p = fine_scroll_screen()
    p.tick(175)
    assert p.ppu_x == 80
    p.write(0xFF43, 6)
    saved = p.snapshot()
    p.tick(737)
    wanted = p.snapshot()
    assert p.frame_pixels[:320] == bytes(
        [(x + 3) % 4 for x in range(160)] + [(x + 6) % 4 for x in range(160)]
    )
    assert p.render()[:160] == bytes((x + 6) % 4 for x in range(160))
    p.restore(saved)
    assert p.line_scx_fine == 3 and p.mirror[0xFF43] == 6
    p.tick(737)
    assert p.snapshot() == wanted


def test_legacy_scroll_snapshot_requires_no_active_missing_latch():
    p = fine_scroll_screen()
    p.tick(100)
    before = p.snapshot()
    old = copy.deepcopy(before)
    old["version"] = 7
    del old["state"]["line_scx_fine"]
    with pytest.raises(ValueError, match="missing the active fine-scroll latch"):
        p.restore(old)
    assert p.snapshot() == before
    for ly, dot, x, on in (
        (0, 79, 0, True),
        (0, 255, 160, True),
        (144, 0, 0, True),
        (0, 0, 0, False),
    ):
        admitted = copy.deepcopy(old)
        admitted["state"].update(ly=ly, lcd_dot=dot, ppu_x=x)
        if not on:
            admitted["state"]["mirror"][0xFF40] &= 127
        p.restore(admitted)
        assert p.snapshot()["version"] == 14 and p.line_scx_fine == 0
    bad = p.snapshot()
    for value in (True, -1, 8):
        bad["state"]["line_scx_fine"] = value
        with pytest.raises(ValueError, match="invalid fine-scroll latch"):
            p.restore(bad)


@pytest.mark.parametrize("bus_start", [False, True])
def test_actual_compiled_scx_write_preserves_latched_pixels_and_all_bus_phases(bus_start):
    from qwengameboy import core as k
    from qwengameboy.bootproof import validate
    from qwengameboy.core_validate import oracle
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    code = bytes([0x3E, 6, 0xE0, 0x43, 0x06, 55, 0x05, 0x20, 0xFD, 0x10, 0])
    p = fine_scroll_screen()
    memory = {i: v for i, v in enumerate(p.mirror) if v and i != 0xFF40}
    c = k.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    m = Machine(c, emit(c), code, memory=memory, timing="reads")
    offset = len(m.host.events)
    m.host.write(0xFF40, 0x91)
    m.inject(m.host.events[offset:])
    m.inject(m.host.tick(100))
    saved = m.snapshot()
    old = copy.deepcopy(saved)
    old["host"]["version"] = 7
    del old["host"]["state"]["line_scx_fine"]
    old["cpu"]["position"] += 1
    position, epoch = m.backend.position, m.inference_epoch
    with pytest.raises(ValueError, match="missing the active fine-scroll latch"):
        m.restore(old)
    assert (m.backend.position, m.inference_epoch, m.host.snapshot()) == (
        position,
        epoch,
        saved["host"],
    )
    reference = oracle(code, memory=memory, dmg_io=True)
    bus = PhaseBus(code.ljust(32768, b"\0"), dmg_io=True, bus_start=bus_start)
    bus.ram[:] = m.host.mirror
    bus.clock = reference.cycles = 100
    reference.bus = bus
    result = validate(m, code, 120, reference=reference)
    assert result["stop_reason"] == "guest_stop" and result["instructions"] == 114
    assert m.host.cycle == 1008 and m.host.mirror[0xFF43] == 6
    assert m.host.frame_pixels[:320] == bytes(
        [(x + 3) % 4 for x in range(160)] + [(x + 6) % 4 for x in range(160)]
    )
    assert result["bus_phase_tokens"] > 0


def test_progressive_palette_raster_and_full_frame_clock():
    p = Peripherals()
    p.write(0xFF47, 0xE4)
    for y in range(8):
        p.write(0x8000 + 2 * y, 255)
    p.write(0xFF40, 0x91)
    p.tick(80 + 12 + 80)
    p.write(0xFF47, 0xE8)  # shade 1 becomes shade 2 after exactly 80 emitted pixels.
    p.tick(70224 - p.cycle)
    expected = bytes([1] * 80 + [2] * 80 + [2] * (160 * 143))
    assert p.last_frame == expected
    assert p.completed_frames == 1 and p.frame_cycles == [70224]
    assert p.ly == 0 and p.lcd_dot == 0


def test_scroll_window_and_object_mode3_penalties():
    cases = [
        (0, False, False, 252),
        (5, False, False, 257),
        (0, True, False, 258),
        (0, False, True, 263),
    ]
    for scx, window, sprite, end in cases:
        p = Peripherals()
        p.write(0xFF43, scx)
        p.write(0xFF4B, 7)
        p.write(0xFF4A, 0)
        p.mirror[0xFE00:0xFE04] = bytes([16, 8, 0, 0])
        p.write(0xFF40, 0x91 | (32 if window else 0) | (2 if sprite else 0))
        p.tick(end - 1)
        assert p.mirror[0xFF41] & 3 == 3
        p.tick(1)
        assert p.mirror[0xFF41] & 3 == 0 and p.ppu_x == 160


def test_line153_ly_zero_and_timer_reload_write_window():
    p = Peripherals()
    p.write(0xFF40, 0x80)
    p.tick(153 * 456 + 3)
    assert p.mirror[0xFF44] == 153
    p.tick(1)
    assert p.mirror[0xFF44] == 0 and p.mirror[0xFF41] & 3 == 1
    p = Peripherals()
    p.write(0xFF07, 5)
    p.write(0xFF05, 255)
    p.write(0xFF06, 42)
    p.tick(20)
    p.write(0xFF05, 99)
    assert p.mirror[0xFF05] == 42
    p.write(0xFF06, 43)
    assert p.mirror[0xFF05] == 43
    p.tick(3)
    p.write(0xFF05, 100)
    assert p.mirror[0xFF05] == 43
    p.tick(1)
    p.write(0xFF05, 101)
    assert p.mirror[0xFF05] == 101
