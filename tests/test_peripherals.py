import hashlib

from qwengameboy.peripherals import Link, Peripherals


def test_timer_edges_delayed_reload_cancel_and_div_glitch():
    p = Peripherals()
    p.write(0xFF07, 5)
    p.write(0xFF05, 255)
    p.write(0xFF06, 42)
    p.tick(16)
    assert (p.mirror[0xFF05], p.reload_delay, p.mirror[0xFF0F]) == (0, 4, 0)
    p.tick(3)
    assert p.mirror[0xFF05] == 0
    p.tick(1)
    assert (p.mirror[0xFF05], p.mirror[0xFF0F]) == (42, 4)
    p = Peripherals()
    p.write(0xFF07, 5)
    p.write(0xFF05, 255)
    p.tick(16)
    p.write(0xFF05, 9)
    p.tick(4)
    assert (p.mirror[0xFF05], p.mirror[0xFF0F]) == (9, 0)
    p = Peripherals()
    p.write(0xFF07, 5)
    p.tick(8)
    p.write(0xFF04, 99)
    assert (p.divider, p.mirror[0xFF05]) == (0, 1)


def test_dma_order_and_snapshot_resume():
    p = Peripherals()
    p.mirror[0xC000:0xC0A0] = bytes(range(160))
    p.write(0xFF46, 0xC0)
    p.tick(319)
    snapshot = p.snapshot()
    p.tick(329)
    expected = p.snapshot()
    assert p.mirror[0xFE00:0xFEA0] == bytes(range(160))
    p.restore(snapshot)
    p.tick(329)
    assert p.snapshot() == expected
    events = [e for e in p.events if e.source == "dma"]
    assert [(e.cycle, e.address, e.value) for e in events[:2]] == [(16, 0xFE01, 1), (20, 0xFE02, 2)]


def test_background_expected_formula_and_frame_boundary():
    p = Peripherals()
    p.write(0xFF40, 0x91)
    p.write(0xFF47, 0xE4)
    # Original tile: alternating shade-1 and shade-2 vertical stripes.
    for y in range(8):
        p.write(0x8000 + y * 2, 0xAA)
        p.write(0x8001 + y * 2, 0x55)
    expected = bytes(1 if x % 2 == 0 else 2 for y in range(144) for x in range(160))
    assert p.render() == expected
    p.tick(144 * 456)
    assert p.frame_hashes == [hashlib.sha256(expected).hexdigest()]
    assert (p.ly, p.lcd_dot, p.mirror[0xFF0F] & 1) == (144, 0, 1)


def test_serial_transport_two_isolated_states():
    a, b = Peripherals(), Peripherals()
    a.write(0xFF01, 0x96)
    b.write(0xFF01, 0x69)
    a.write(0xFF02, 0x81)
    b.write(0xFF02, 0x80)
    link = Link(a, b)
    link.tick(4095)
    assert a.mirror[0xFF02] & 128 and link.edges == 7
    link.tick(1)
    assert (a.mirror[0xFF01], b.mirror[0xFF01], link.edges) == (0x69, 0x96, 8)
    assert a.mirror[0xFF0F] & 8 and b.mirror[0xFF0F] & 8
    assert not a.mirror[0xFF02] & 128 and not b.mirror[0xFF02] & 128


def test_joypad_selection_and_falling_edge_interrupt():
    p = Peripherals()
    p.mirror[0xFF00] = 0xFF
    p.write(0xFF00, 0x20)
    p.joypad(1)
    assert p.mirror[0xFF00] & 15 == 14 and p.mirror[0xFF0F] & 16
