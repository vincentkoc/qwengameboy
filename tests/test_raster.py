from qwengameboy.peripherals import Peripherals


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
