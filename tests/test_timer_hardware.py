"""Original emitted-CPU fixtures for pinned hardware timer observations."""

import pytest

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize(
    "register,nops,expected",
    [
        (5, (27, 28, 29, 30), (0xFE, 0x80, 0x7F, 0x7F)),
        (6, (28, 29, 30, 31), (0xFE, 0x7F, 0x7F, 0xFE)),
    ],
    ids=("TIMA", "TMA"),
)
def test_actual_reload_writes_match_mooneye_hardware_observations(register, nops, expected):
    # Adapted tima_write_reloading.s / tma_write_reloading.s at the revision
    # in PROVENANCE.md; MIT notice: tests/oracles/mooneye.LICENSE.
    code = bytearray([0xF3, 0xAF, 0x06, 0xFE, 0x26, 0x7F])
    code += bytes([0xE0, 0xFF, 0xE0, 0x0F, 0xE0, 4, 0x78, 0xE0, 5, 0xE0, 6, 0x3E, 6, 0xE0, 7])
    for case, (delay, store) in enumerate(zip(nops, (0x57, 0x5F, 0x4F, 0x6F), strict=True)):
        code += bytes([0x78])
        if register == 6 and case:
            code += bytes([0xE0, 5, 0xE0, 6])  # Restore both counters after changing TMA.
        code += bytes([0xE0, 4, 0xE0, 5, 0xE0, 4, 0x7C])
        code += bytes(delay) + bytes([0xE0, register, 0xF0, 5, store])
    code += bytes([0x10, 0])
    c = k.compile_core(
        rom_size=32768,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    data = code.ljust(32768, b"\0")
    m = Machine(c, emit(c), data, timing="reads")
    reference = oracle(data, dmg_io=True)
    bus = PhaseBus(data, dmg_io=True)
    bus.__dict__.update(reference.bus.__dict__)
    reference.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(200):
        offset, cycle = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        bus.begin(m.input_trace[offset:], cycle)
        compare(list(m.commits[-1]), reference)
        bus.finish(fields[k.CYCLES])
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("timer hardware-observation instruction budget exceeded")
    assert tuple(fields[r] for r in (k.C, k.D, k.E, k.L)) == expected
    print({"register": register, "observed": expected, "instructions": len(m.commits)})
