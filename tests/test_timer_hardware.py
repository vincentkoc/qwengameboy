"""Original emitted-CPU fixtures for pinned hardware timer observations."""

import pytest

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


class HardwareObservationMismatch(AssertionError):
    pass


def run_phased_timer(code, budget, initial=None, bus_start=False):
    c = k.compile_core(
        rom_size=32768,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    data = bytes(code).ljust(32768, b"\0")
    m = Machine(c, emit(c), data, initial, timing="reads")
    reference = oracle(data, initial, dmg_io=True)
    bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    bus.__dict__.update(reference.bus.__dict__)
    reference.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    for _ in range(budget):
        offset, cycle = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        bus.begin(m.input_trace[offset:], cycle)
        compare(list(m.commits[-1]), reference)
        bus.finish(fields[k.CYCLES])
        if fields[k.STATUS] & 8:
            return m, fields
    raise AssertionError("timer hardware-observation instruction budget exceeded")


def reload_write_body(register, nops):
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
    return code


@pytest.mark.parametrize(
    "register,nops,expected",
    [
        (5, (27, 28, 29, 30), (0xFE, 0x80, 0x7F, 0x7F)),
        (6, (28, 29, 30, 31), (0xFE, 0x7F, 0x7F, 0xFE)),
    ],
    ids=("TIMA", "TMA"),
)
@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_reload_writes_match_mooneye_hardware_observations(
    register, nops, expected, bus_start
):
    code = reload_write_body(register, nops) + bytes([0x10, 0])
    m, fields = run_phased_timer(code, 200, bus_start=bus_start)
    assert tuple(fields[r] for r in (k.C, k.D, k.E, k.L)) == expected
    print({"register": register, "observed": expected, "instructions": len(m.commits)})


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_div_write_falling_edges_match_hardware(bus_start):
    # tim01_div_trigger.s, same pinned revision and retained MIT notice.
    code = bytearray([0xF3, 0xAF, 0x06, 4])
    code += bytes([0xE0, 0xFF, 0xE0, 0x0F, 0xE0, 4, 0x78, 0xE0, 5, 0xE0, 6])
    code += bytes([0x3E, 5, 0xE0, 7, 0x78, 0xE0, 4, 0xE0, 5])
    code += bytes([0xE0, 4]) * 5 + bytes([0xF0, 5, 0x57])
    code += bytes([0x78, 0xE0, 5, 0xE0, 4, 0xE0, 5])
    code += bytes([0xE0, 4]) * 5 + bytes([0, 0xF0, 5, 0x5F, 0x10, 0])
    m, fields = run_phased_timer(code, 64, bus_start=bus_start)
    assert (fields[k.D], fields[k.E]) == (0x0A, 0x0B)
    assert m.memoized_instructions == 0
    print({"DIV-trigger D/E": (fields[k.D], fields[k.E]), "instructions": len(m.commits)})


@pytest.mark.parametrize(
    "bus_start",
    [
        pytest.param(
            False,
            marks=pytest.mark.xfail(
                strict=True,
                raises=HardwareObservationMismatch,
                reason="TAC-glitch overflow reaches IRQ one loop late under end-of-M sampling",
            ),
        ),
        True,
    ],
    ids=("end-of-M", "start-of-M"),
)
def test_actual_rapid_toggle_timer_irq_matches_hardware(bus_start):
    # rapid_toggle.s. ISR stops instead of running the upstream assertion
    # harness; BC is unchanged by interrupt dispatch. All timed body bytes
    # through the loop have the original instruction timing.
    code = bytearray(0x100)
    code[0x50:0x52] = bytes([0x10, 0])
    code += bytes([0x3E, 4, 0xE0, 0xFF, 0xAF, 0xE0, 0x0F, 0xE0, 4])
    code += bytes([0x3E, 0xF0, 0xE0, 5, 0x3E, 4, 0xE0, 7, 0x01, 0xFF, 0xFF, 0xFB])
    loop = len(code)
    code += bytes([0x3E, 4, 0xE0, 7, 0x3E, 0, 0xE0, 7, 0x0B, 0x79, 0xB0])
    code += bytes([0x20, (loop - len(code) - 2) & 255, 0x10, 0])
    initial = {k.PCHI: 1, k.SPLO: 0x80, k.SPHI: 0xC0}
    m, fields = run_phased_timer(code, 400, initial, bus_start)
    assert (fields[k.PCHI], fields[k.PCLO]) == (0, 0x52)
    assert any(record[k.FIELDS.index(k.CONTROL)] % 256 & 16 for record in m.commits)
    assert m.memoized_instructions == 0
    if (fields[k.B], fields[k.C]) != (0xFF, 0xD9):
        raise HardwareObservationMismatch(f"BC={(fields[k.B], fields[k.C])}, hardware=(255, 217)")
    print({"rapid-toggle BC": (fields[k.B], fields[k.C]), "instructions": len(m.commits)})
