"""Window-enable history checked against a CPU-disabled independent DMG PPU."""

import pytest
from test_palette_priority import cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_ppu import SameBoyPPUTrace


@pytest.mark.parametrize("enabled_before", [False, True], ids=("never-enabled", "then-disabled"))
@pytest.mark.parametrize("wx,scx", [(7, 0), (10, 5), (15, 0), (7, 5)])
@pytest.mark.parametrize("wy", [0, 1])
def test_disabled_window_insertion_requires_an_enabled_wy_match(
    sources, enabled_before, wx, scx, wy  # noqa: F811
):
    checker = SameBoyPPUTrace(cartridge(0), sources, capacity=8)
    p = Peripherals(lcd_timing="dmg", lcd_startup="dmg")
    p.mirror[0xFF41], p.lyc_line = 0x84, True

    def write(address, value):
        p.write(address, value)
        assert checker._probe.lib.qgb_sameboy_ppu_write(checker._probe.context, address, value) == 0

    def tick(cycles):
        p.tick(cycles)
        checker._advance(p.cycle)

    try:
        for address, value in (
            (0xFF40, 0x11),
            (0xFF47, 0xE4),
            (0xFF4A, wy),
            (0xFF4B, wx),
            (0xFF43, scx),
        ):
            write(address, value)
        for row in range(8):
            write(0x8000 + 2 * row, 255)
            write(0x8001 + 2 * row, 255)  # Original solid shade-3 background/window.
        tick(75000)
        write(0xFF40, 0xB1 if enabled_before else 0x91)
        assert not p.window_y_triggered
        tick(4)
        assert p.window_y_triggered is (enabled_before and wy == 0)
        # Startup's blank callback is excluded. Disable during line 2 HBlank
        # of the next frame, after an enabled WY comparison when requested.
        hblank = 2 * 456 + 350
        tick(70222 + hblank - 4)
        assert p.ly == 2 and p.mirror[0xFF41] & 3 == 0
        write(0xFF0F, 0)
        write(0xFF40, 0x91)
        assert p.window_y_triggered is enabled_before
        saved = p.snapshot()
        tick(65665 - hblank)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(65665 - hblank)
        assert p.snapshot() == expected
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert len(frames) == 2
        captures = [e.cycle for e in p.events if e.source == "ppu-vblank"]
        assert captures[-1] == frames[-1]["cycle"]
        assert p.last_frame == frames[-1]["pixels"]
        if not enabled_before:
            assert p.last_frame == bytes([3]) * 23040
    finally:
        checker.close()


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("scheduled", [False, True], ids=("never-enabled", "delayed-wy"))
def test_actual_window_enable_history_full_frame(sources, bus_start, scheduled):  # noqa: F811
    from qwengameboy import core
    from qwengameboy.bootproof import post_firmware, validate
    from qwengameboy.native_runtime import native_machine, native_tape
    from qwengameboy.sparse_weights import emit

    data = bytearray(cartridge(0))
    # Original program: LCD off, a long guest delay, solid tile, LCD on, HALT.
    body = bytearray.fromhex("f3 af e0 40 01 00 10 0b 78 b1 20 fb 21 00 80 06 10 3e ff 22 05 20 fc")
    if scheduled:
        body += bytes.fromhex("06 08 af 22 3e ff 22 05 20 f8")  # Window shade 2.
        body += bytes.fromhex("21 00 9c 0e 04 06 00 3e 01 22 05 20 fc 0d 20 f5")
        body += bytes.fromhex("3e 01 ea ff ff af e0 0f fb")  # Ordinary VBlank IRQ + EI.
        data[0x40] = 0xD9  # RETI; no host callback changes guest control flow.
    for register, value in (
        (0x47, 0xE4), (0x4A, 200 if scheduled else 0), (0x4B, 95 if scheduled else 7),
        (0x43, 0), (0x40, 0xF1 if scheduled else 0x91),
    ):
        body += bytes([0x3E, value, 0xE0, register])
    body += b"\x76"
    if scheduled:
        # The first startup frame is blank. After its IRQ, wait for visible
        # line 2 of the second frame and change WY before the window's x=88.
        body += bytes.fromhex("f0 44 fe 00 20 fa f0 44 fe 02 20 fa 3e 02 e0 4a 76 18 fd")
    data[0x150:] = bytes(len(data) - 0x150)
    data[0x150 : 0x150 + len(body)] = body
    data = bytes(data)
    pages = core.DEFAULT_PAGES + (
        tuple((a, "ram") for a in range(0x9C00, 0xA000, 128)) if scheduled else ()
    )
    compiled = core.compile_core(
        pages,
        rom_size=len(data),
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
        feedback=True,
        phase_feedback=True,
    )
    initial, memory = post_firmware()
    machine = native_machine(
        compiled, emit(compiled), data, initial, memory, lcd_timing="dmg", lcd_startup="dmg"
    )
    machine.enable_halt_io()
    tape = native_tape(machine, atomic=True)
    try:
        result = validate(machine, data, 60000, stop_at_frame=2, forward_tape=tape)
    finally:
        tape.detach()
    assert result["stop_reason"] == "completed_frame_target"
    expected = bytes(
        2 if scheduled and y >= 2 and x >= 88 else 3 for y in range(144) for x in range(160)
    )
    assert machine.host.last_frame == expected
    checker = SameBoyPPUTrace(data, sources, capacity=12)
    try:
        checked = checker.replay(machine.phase_tokens, machine.host.cycle)
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert len(frames) == 2 and frames[-1]["pixels"] == machine.host.last_frame
        assert frames[0]["pixels"] == bytes(23040)
        assert checked["cpu_executed"] is False
        print({
            "bus_start": bus_start, "scheduled_wy": scheduled,
            "checked_records": result["instructions"], **checked,
        })
    finally:
        checker.close()
