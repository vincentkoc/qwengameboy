"""Actual emitted HALT/IRQ boundaries, without fitting a clock to the oracle."""

import pytest
from test_off_start import prepare
from test_sameboy_reference import sources  # noqa: F401
from test_sameboy_timer import cartridge as timer_cartridge

from qwengameboy import core as k
from qwengameboy.core_validate import compare
from qwengameboy.current_sample_weights import compact
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import create, new_reference
from qwengameboy.sameboy_compare import SameBoyCompare
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(timer):
    if timer:
        data = bytearray(timer_cartridge()[0])
    else:
        data = bytearray(32768)
        data[0x100:0x103] = b"\xc3\x50\x01"
        code = b"\xf3\xaf\xe0\x40\xaf\xe0\x0f\x31\x80\xc0\x3e\x01\xe0\xff"
        code += b"\x3e\x80\xe0\x40\xfb\x00\x76\x18\xfd"
        data[0x150 : 0x150 + len(code)] = code
        data[0x40:0x46] = b"\x3e\x2a\xea\x00\xc0\xd9"
    data[0x147], data[0x149] = 0x13, 3
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.mark.parametrize("timer", [False, True], ids=("VBlank-group", "timer-gap-rejected"))
@pytest.mark.parametrize("coalesced", [False, True], ids=("eager", "coalesced"))
def test_actual_fixed_halt_irq_group_and_unadjusted_timer_gap(sources, timer, coalesced):  # noqa: F811
    data = cartridge(timer)
    probe = SameBoyReference(data, sources)
    tape = None
    try:
        source = prepare(probe, data, 0x154)
        compiled = k.compile_core(
            k.DEFAULT_PAGES + ((0xC000, "ram"), (0xC080, "ram")),
            len(data),
            "mbc3",
            True,
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            bus_start=True,
            split_bus=True,
            feedback=True,
            phase_feedback=True,
            lcd_power_edges=True,
        )
        machine = create(compiled, compact(emit(compiled)), data, source)
        reference = new_reference(machine, data, source)
        if coalesced:
            machine.enable_halt_io()
            tape = native_tape(machine, atomic=True)
        start_position = machine.backend.position
        checker = SameBoyCompare(probe, source["reference_clock"]["clock_8mhz"])
        for n in range(18000):
            offset, cycle = len(machine.input_trace), machine.host.cycle
            fields, _ = tape.step() if tape is not None else machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], cycle)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])
            if checker.pending is not None:
                before = probe.stats(), probe.run_calls
                with pytest.raises(AssertionError, match="exactly one 20 T IRQ"):
                    checker.check(machine, fields | {k.CONTROL: 0})
                assert (probe.stats(), probe.run_calls) == before
            try:
                complete = checker.check(machine, fields)
            except AssertionError as error:
                assert timer and "CPU/clock mismatch" in str(error)
                assert fields[k.CYCLES] == 20 and fields[k.CONTROL] & 16
                assert checker.clock() == machine.host.cycle * 2 + 8
                assert checker.pending is None and checker.halt_irq_groups == 0
                print({"timer_sampling_gap_t": 4, "actual_records": n + 1})
                break
            if not complete:
                with pytest.raises(ValueError, match="group is incomplete"):
                    checker.require_boundary()
            else:
                checker.require_boundary()
                assert checker.checked_records == len(machine.commits)
            if not timer and machine.host.mirror[0xC000] == 42:
                assert checker.halt_irq_groups == 1
                assert checker.run_calls + 1 == checker.checked_records
                if coalesced:
                    assert machine.halt_io.deferred_events > 0 and machine.halt_io.syncs > 0
                    assert not machine.halt_io.pending
                    assert machine.memoized_forwards > 0 and tape.atomic_records > 0
                print(
                    {
                        "vblank_groups": 1,
                        "actual_records": n + 1,
                        "t_cycles": machine.host.cycle,
                        "coalesced": coalesced,
                        "exact_numeric_replayed_forwards": machine.memoized_forwards,
                        "physical_forwards": machine.backend.position
                        - start_position
                        - machine.memoized_forwards,
                        "deferred_events": machine.halt_io.deferred_events if coalesced else 0,
                        "synchronizations": machine.halt_io.syncs if coalesced else 0,
                    }
                )
                break
        else:
            pytest.fail("original interrupt guest budget exhausted")
    finally:
        if tape is not None:
            tape.detach()
        probe.close()
