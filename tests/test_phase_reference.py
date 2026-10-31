import pytest

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.peripherals import Event
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def timed_oracle(program, initial=None, memory=None, bus_start=False):
    reference = oracle(program, initial, memory, dmg_io=True)
    original = reference.bus
    bus = PhaseBus(original.rom, original.mapper, dmg_io=True, bus_start=bus_start)
    bus.__dict__.update(original.__dict__)
    reference.bus = bus
    return reference


def check(machine, reference):
    offset, start = len(machine.input_trace), machine.host.cycle
    fields, _ = machine.instruction()
    reference.bus.begin(machine.input_trace[offset:], start)
    compare(list(machine.commits[-1]), reference)
    reference.bus.finish(fields[k.CYCLES])


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_independent_bus_clock_matches_all_documented_base_cb_paths(bus_start):
    c = k.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    w = emit(c)
    executor = NativeExecutor(w)

    def backend(_):
        executor.reset()
        return executor

    initial = {
        k.PCLO: 64,
        k.A: 0x81,
        k.F: 0x10,
        k.B: 0xC0,
        k.C: 1,
        k.D: 0xC0,
        k.E: 2,
        k.H: 0xC0,
        k.L: 3,
        k.SPHI: 0xC0,
        k.SPLO: 0x40,
    }
    memory = {0xC001: 0x42, 0xC002: 0x24, 0xC003: 0x81, 0xC040: 0x10, 0xC041: 0}
    for cb in (False, True):
        for opcode in range(256):
            if not cb and opcode in k.ILLEGAL:
                continue
            program = bytes(64) + bytes([0xCB, opcode] if cb else [opcode, 0x10, 0])
            m = Machine(c, w, program, initial, memory, backend=backend, timing="reads")
            reference = timed_oracle(program, initial, memory, bus_start)
            for event, _ in m.input_trace:
                if event.address >= 0:
                    reference.bus.ram[event.address] = event.value
            check(m, reference)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_phase_checker_rejects_missing_write_phase(bus_start):
    reference = timed_oracle(bytes([0x77]), {k.H: 0xC0}, bus_start=bus_start)
    edge = 0 if bus_start else 4
    reference.bus.begin([(Event(edge, -3, k.FETCH_OPCODE, "compiled-read-phase"), ())], 0)
    with pytest.raises(AssertionError, match="no matching generated phase"):
        reference.step()


def test_internal_irq_ack_ignores_external_dma_bus_denial():
    initial = {k.STATUS: 1, k.IF: 4, k.IE: 4, k.BUS: 1, k.SPHI: 0xFF, k.SPLO: 0xFE}
    reference = oracle(b"\0", initial)
    event = reference.step()
    assert event.kind == "interrupt" and reference.bus.ram[0xFF0F] == 0
    assert reference.pc == 0x50 and event.cycles == 20


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_phase_checker_rejects_read_time_even_when_value_is_unchanged(bus_start):
    reference = timed_oracle(bytes([0]), bus_start=bus_start)
    reference.bus.begin([(Event(8, -3, k.FETCH_OPCODE, "compiled-read-phase"), ())], 0)
    with pytest.raises(AssertionError, match="read phase differs"):
        reference.step()
