from qwengameboy.peripherals import Peripherals


def screen(wy=0, wx=7):
    p = Peripherals()
    p.write(0xFF47, 0xE4)
    for row in range(8):
        p.write(0x8000 + row * 2, 255)  # Background: shade 1.
        p.write(0x8011 + row * 2, 255)  # Window tile: shade 2.
    p.mirror[0x9C00:0x9C80] = bytes([1]) * 128
    p.write(0xFF4A, wy)
    p.write(0xFF4B, wx)
    p.write(0xFF40, 0xF1)
    return p


def test_window_wy_is_latched_only_at_scanline_start():
    p = screen(wy=2)
    p.tick(100)
    p.write(0xFF4A, 0)  # Missed line 0's comparison; cannot enable mid-line.
    p.tick(812)
    assert not p.window_y_triggered and p.window_line == 0
    assert p.frame_pixels[:320] == bytes([1]) * 320


def test_window_y_match_persists_after_wy_changes_and_replays():
    p = screen()
    p.tick(456)
    p.write(0xFF4A, 100)
    snapshot = p.snapshot()
    p.tick(456)
    wanted = p.snapshot()
    assert p.frame_pixels[160:320] == bytes([2]) * 160
    assert p.window_y_triggered and p.window_line == 2
    p.restore(snapshot)
    p.tick(456)
    assert p.snapshot() == wanted


def test_window_hidden_lines_pause_row_counter_and_vblank_clears_match():
    p = screen(wx=167)
    p.write(0x8012, 255)  # Window row 1: shade 3.
    p.tick(456)
    assert p.window_y_triggered and p.window_line == 0
    p.write(0xFF4B, 7)
    p.tick(456)
    assert p.frame_pixels[160:320] == bytes([2]) * 160
    assert p.window_line == 1
    p.write(0xFF4B, 167)
    p.tick(456)
    assert p.window_line == 1
    p.write(0xFF4B, 7)
    p.tick(456)
    assert p.frame_pixels[480:640] == bytes([3]) * 160
    p.tick(140 * 456)
    assert p.ly == 144 and not p.window_y_triggered
    p.write(0xFF4A, 10)
    p.tick(10 * 456)
    assert p.ly == 0 and not p.window_y_triggered
    p.tick(10 * 456)
    assert p.ly == 10 and p.window_y_triggered


def test_window_disabled_lcdc_still_retains_dmg_y_match():
    p = screen(wy=1)
    p.write(0xFF40, 0xD1)
    p.tick(456)
    assert p.window_y_triggered and p.window_line == 0
    p.write(0xFF4A, 100)
    p.write(0xFF40, 0xF1)
    p.tick(456)
    assert p.frame_pixels[160:320] == bytes([2]) * 160


def test_actual_compiled_wy_write_cannot_create_a_missed_match():
    from qwengameboy import core as k
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.machine import Machine
    from qwengameboy.sparse_weights import emit

    code = bytes([0x3E, 0, 0xE0, 0x4A, 0x06, 55, 0x05, 0x20, 0xFD, 0x10, 0])
    memory = {0xFF47: 0xE4, 0xFF4A: 2, 0xFF4B: 7}
    memory |= {0x8000 + row * 2: 255 for row in range(8)}
    memory |= {0x8011 + row * 2: 255 for row in range(8)}
    memory |= {0x9C00 + i: 1 for i in range(128)}
    c = k.compile_core(
        k.DEFAULT_PAGES + ((0x9C00, "ram"),),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    m = Machine(c, emit(c), code, memory=memory, timing="reads")
    reference = oracle(code, memory=memory, dmg_io=True)
    offset = len(m.host.events)
    m.host.write(0xFF40, 0xF1)
    m.inject(m.host.events[offset:])
    m.inject(m.host.tick(100))
    for event, _ in m.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(120):
        offset = len(m.input_trace)
        fields, _ = m.instruction()
        reference.bus.control = m.bus_control
        for event, _ in m.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        compare(list(m.commits[-1]), reference)
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("compiled window fixture budget exceeded")
    assert m.host.cycle == 1008 and len(m.commits) == 114
    assert not m.host.window_y_triggered and m.host.window_line == 0
    assert m.host.frame_pixels[:320] == bytes([1]) * 320
    assert m.host.mirror[0xFF4A] == 0
