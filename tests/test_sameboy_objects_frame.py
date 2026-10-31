"""Original 8x16 object priority/flip/selection cartridge; no external assets."""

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
from qwengameboy.trace_hash import cpu_trace, phase_trace


def assets():
    tiles = bytes([255, 0] * 8 + [0, 0] * 8 + [0xF0, 0x0F] * 8)
    tiles += bytes(v for y in range(8) for v in ((1 << y) - 1, 255))
    tiles += bytes([0xAA, 0xAA] * 8 + [255, 0] * 8)
    objects = [(36, 24, 3, 0), (36, 20, 5, 16), (36, 48, 3, 128), (36, 48, 5, 0), (36, 68, 3, 96)]
    # X=0 still occupies a selection slot. The eleventh object must disappear.
    objects += [(36, 0, 5, 0)] * 5 + [(36, 96, 5, 0)] + [(0, 0, 0, 0)] * 29
    return tiles, bytes(v for obj in objects for v in obj)


def cartridge():
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBOBJPROOF"
    body = bytearray([0xF3, 0xAF, 0xE0, 0x40, 0xE0, 0x0F])
    for address, values in zip((0x8000, 0xFE00), assets()):
        body += bytes([0x21, address & 255, address >> 8])
        for value in values:
            body += bytes([0x3E, value, 0x22])
    for register, value in ((0x47, 0xE4), (0x48, 0xE4), (0x49, 0x1B)):
        body += bytes([0x3E, value, 0xE0, register])
    for marker, address in enumerate((0xFE2A, 0xFE13, 0xFF49)):
        body += bytes([0xFA, address & 255, address >> 8, 0xEA, marker, 0xC0])
    body += bytes([0x3E, 0x97, 0xE0, 0x40, 0x76])
    data[0x150 : 0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def expected_frame():
    result = bytearray([1]) * (160 * 144)
    for y in range(16):
        for x in range(8):
            # The odd tile number selects even/odd pairs in 8x16 mode.
            a = (1 if x < 4 else 2) if y < 8 else (3 if x >= 16 - y else 2)
            result[(y + 20) * 160 + x + 16] = a
            # The lower-X object wins even though its OAM index is larger.
            # Transparent alternating pixels let the underlying object through.
            if y >= 8 or x % 2 == 0:
                result[(y + 20) * 160 + x + 12] = 2 if y >= 8 else 0
            # Both flips apply to the entire 16-pixel pair, not each tile alone.
            e = (3 if x <= 6 - y else 2) if y < 8 else (1 if x >= 4 else 2)
            result[(y + 20) * 160 + x + 60] = e
    # At x=40, the first opaque object is behind BG. It still masks the next
    # object at the same X. At x=88, the eleventh selected object is absent.
    return bytes(result)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_8x16_object_frame_matches_independent_sameboy(sources, bus_start):  # noqa: F811
    data, expected = cartridge(), expected_frame()
    tiles, objects = assets()
    independent = SameBoyReference(data, sources)
    try:
        for _ in range(6):
            assert independent.frame()["frame_callback_complete"]
        assert independent.pixels() == expected
        observed = independent.memory()
        assert observed[0xFE00:0xFEA0] == objects
        assert observed[0xC000:0xC003] == bytes([5, 96, 27])
        stats = independent.stats()
    finally:
        independent.close()

    start = time.perf_counter()
    pages = tuple(
        dict.fromkeys(
            (*k.DEFAULT_PAGES, (0xFE80, "ram"), *((a, "ram") for a in range(0x8000, 0xA000, 128)))
        )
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
    machine = Machine(compiled, emit(compiled), data, initial, memory, timing="reads")
    machine.enable_halt_io()
    machine.enable_packed_histories()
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
    for _ in range(20000):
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
        raise AssertionError("actual object cartridge full-frame budget exceeded")
    execution = time.perf_counter() - start
    assert machine.host.frame_cycles[0] - enable == 70224
    assert machine.host.last_frame == expected
    assert machine.host.mirror[0x8000 : 0x8000 + len(tiles)] == tiles
    assert machine.host.mirror[0xFE00:0xFEA0] == objects
    assert (
        machine.host.mirror[0xC000:0xC003] == reference.bus.ram[0xC000:0xC003] == bytes([5, 96, 27])
    )
    assert tape.atomic_records > 17000
    print(
        {
            "bus_start": bus_start,
            "setup_seconds": setup,
            "execution_seconds": execution,
            "checked_records": len(machine.commits),
            "t_cycles": machine.host.cycle,
            "lcd_enable": enable,
            "full_frame_cycle": machine.host.frame_cycles[0],
            "atomic_records": tape.atomic_records,
            "actual_forwards": machine.backend.position - machine.memoized_forwards,
            "reused_forwards": machine.memoized_forwards,
            "cpu_sha256": cpu_trace(machine.commits)[0],
            "phase_sha256": phase_trace(machine.phase_tokens),
            "frame_sha256": hashlib.sha256(expected).hexdigest(),
            "sameboy_reference_only": stats,
            "scope": "stable complete 8x16 object selection/priority/transparency/palette/flip pixels and guest markers; not OAM corruption or dynamic FIFO timing",
        }
    )
