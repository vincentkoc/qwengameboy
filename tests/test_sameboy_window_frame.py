"""Original scrolled background/window cartridge, independently rendered in full."""

import hashlib
import time

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootproof import post_firmware
from qwengameboy.core_validate import compare, oracle
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(signed_tiles=False, pause_window=False):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBWINPROOF"
    base = 0x8FF0 if signed_tiles else 0x8000
    body = bytearray([0xF3, 0xAF, 0xE0, 0x40, 0xE0, 0x0F, 0x21, base & 255, base >> 8])
    for pattern in (0xF0, 0xAA) if signed_tiles else (0xAA, 0xF0):
        # Two original tiles alternate their bitplanes on each row.
        body += bytes([0x06, 8, 0x3E, pattern, 0x22, 0xEE, 0xFF, 0x22, 0x05, 0x20, 0xF9])
    bg_tile = 0xFF if signed_tiles else 1
    body += bytes([0x21, 0, 0x98, 0x01, 0, 4, 0x3E, bg_tile])
    body += bytes([0x22, 0x0D, 0x20, 0xFC, 0x05, 0x20, 0xF9])  # Fill all 1024 BG entries.
    for register, value in ((0x43, 5), (0x42, 3), (0x4B, 10), (0x4A, 37), (0x47, 0xE4)):
        body += bytes([0x3E, value, 0xE0, register])
    body += bytes([0xF0, 0x43, 0xEA, 0, 0xC0, 0xF0, 0x4B, 0xEA, 1, 0xC0])
    lcdc = 0xE1 if signed_tiles else 0xF1
    body += bytes([0x3E, lcdc, 0xE0, 0x40])
    if pause_window:
        loop = len(body)
        for line, value, marker in ((40, lcdc & ~32, 2), (79, lcdc, 3)):
            # Wait for this line, then HBlank. Both writes finish well before
            # its end, so no pixel depends on the two startup-phase adapters.
            body += bytes([0xF0, 0x44, 0xFE, line, 0x20, 0xFA])
            body += bytes([0xF0, 0x41, 0xE6, 3, 0x20, 0xFA])
            body += bytes([0x3E, value, 0xE0, 0x40, 0xEA, marker, 0xC0])
        for line in (144, 0):
            body += bytes([0xF0, 0x44, 0xFE, line, 0x20, 0xFA])
        body += bytes([0x18, (loop - len(body) - 2) & 255])
    else:
        body += bytes([0x76])
    data[0x150 : 0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def expected_frame(pause_window=False):
    def pixel(x, y):
        if x >= 3 and y >= 37 and not (pause_window and 41 <= y < 80):
            window_row = y - 37 - (39 if pause_window and y >= 80 else 0)
            return 1 if (x - 3 + window_row) % 2 == 0 else 2
        if pause_window and 41 <= y < 80:
            if x == 3:
                return 0  # Documented DMG disabled-window FIFO insertion.
            x -= int(x > 3)
        return 1 if (((x + 5) % 8 < 4) != bool((y + 3) % 2)) else 2

    return bytes(pixel(x, y) for y in range(144) for x in range(160))


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("signed_tiles", [False, True], ids=("unsigned-tiles", "signed-tiles"))
def test_actual_scrolled_window_frame_matches_independent_sameboy(sources, bus_start, signed_tiles):  # noqa: F811
    run_window_proof(sources, bus_start, signed_tiles)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_hblank_window_pause_retains_row_counter(sources, bus_start):  # noqa: F811
    run_window_proof(sources, bus_start, False, pause_window=True)


def run_window_proof(source_root, bus_start, signed_tiles, pause_window=False):
    data = cartridge(signed_tiles, pause_window)
    expected = expected_frame(pause_window)
    independent = SameBoyReference(data, source_root)
    try:
        for _ in range(6):
            assert independent.frame()["frame_callback_complete"]
        assert independent.pixels() == expected
        observed = independent.memory()
        assert observed[0x9800:0x9C00] == bytes([0xFF if signed_tiles else 1]) * 1024
        assert observed[0x9C00:0xA000] == bytes(1024)
        assert observed[0xC000:0xC002] == bytes([5, 10])
        if pause_window:
            assert observed[0xC002:0xC004] == bytes([0xD1, 0xF1])
        stats = independent.stats()
    finally:
        independent.close()

    start = time.perf_counter()
    pages = tuple(
        dict.fromkeys((*k.DEFAULT_PAGES, *((a, "ram") for a in range(0x8000, 0xA000, 128))))
    )
    compiled = k.compile_core(
        pages,
        rom_size=len(data),
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    weights = emit(compiled)
    machine = Machine(compiled, weights, data, initial, memory, timing="reads")
    machine.enable_halt_io()
    tape = ForwardTape(machine, atomic=True)
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    start = time.perf_counter()
    enable = None
    for _ in range(22000):
        offset, now = len(machine.input_trace), machine.host.cycle
        fields, _ = tape.step()
        inputs = machine.input_trace[offset:]
        reference.bus.begin(inputs, now)
        compare(list(machine.commits[-1]), reference)
        reference.bus.finish(fields[k.CYCLES])
        if enable is None:
            enable = next(
                (e.cycle for e, _ in inputs if e.address == 0xFF40 and e.value & 128), None
            )
        if machine.host.completed_frames:
            break
    else:
        raise AssertionError("actual window cartridge full-frame budget exceeded")
    execution = time.perf_counter() - start
    assert machine.host.frame_cycles[0] - enable == 70224
    assert machine.host.last_frame == expected
    base = 0x8FF0 if signed_tiles else 0x8000
    assert machine.host.mirror[base : base + 32] == observed[base : base + 32]
    assert machine.host.mirror[0x9800:0x9C00] == observed[0x9800:0x9C00]
    assert machine.host.mirror[0xC000:0xC002] == reference.bus.ram[0xC000:0xC002] == bytes([5, 10])
    if pause_window:
        assert (
            machine.host.mirror[0xC002:0xC004]
            == reference.bus.ram[0xC002:0xC004]
            == bytes([0xD1, 0xF1])
        )
        assert not tape.atomic_records
    else:
        assert tape.atomic_records > 17000
    print(
        {
            "bus_start": bus_start,
            "signed_tiles": signed_tiles,
            "hblank_window_pause": pause_window,
            "setup_seconds": setup,
            "execution_seconds": execution,
            "checked_records": len(machine.commits),
            "t_cycles": machine.host.cycle,
            "lcd_enable": enable,
            "full_frame_cycle": machine.host.frame_cycles[0],
            "atomic_records": tape.atomic_records,
            "actual_forwards": machine.backend.position - machine.memoized_forwards,
            "reused_forwards": machine.memoized_forwards,
            "compiled_shape": {
                name: weights.config[name]
                for name in (
                    "hidden_size",
                    "num_hidden_layers",
                    "intermediate_size",
                    "linear_num_key_heads",
                    "linear_num_value_heads",
                )
            },
            "cpu_sha256": hashlib.sha256(
                b"".join(t.to_bytes(2, "little") for r in machine.commits for t in r)
            ).hexdigest(),
            "phase_sha256": hashlib.sha256(
                b"".join(
                    c.to_bytes(8, "little") + t.to_bytes(2, "little")
                    for c, t in machine.phase_tokens
                )
            ).hexdigest(),
            "frame_sha256": hashlib.sha256(expected).hexdigest(),
            "sameboy_reference_only": stats,
            "scope": "complete scrolled/window pixels and guest HBlank pause markers; not dynamic FIFO or LCD startup edge equivalence",
        }
    )
