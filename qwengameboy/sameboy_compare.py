"""Strict independent GB_run boundaries; never an execution backend.

Pinned SameBoy may combine the last four-T halted sample with IRQ dispatch.
Only that fixed two-record group is admitted, with exact clocks at its end.
No compiled state is written and neither timeline is adjusted.
"""

from . import core as k


def cpu_state(machine, fields):
    result = {
        name: fields[hi] * 256 + fields[lo]
        for name, hi, lo in (
            ("af", k.A, k.F),
            ("bc", k.B, k.C),
            ("de", k.D, k.E),
            ("hl", k.H, k.L),
            ("sp", k.SPHI, k.SPLO),
            ("pc", k.PCHI, k.PCLO),
        )
    }
    result.update(
        ime=int(bool(fields[k.STATUS] & 1)),
        halted=int(bool(fields[k.STATUS] & 4)),
        stopped=int(bool(fields[k.STATUS] & 8)),
        divider=machine.host.divider,
        tima=machine.host.mirror[0xFF05],
        tma=machine.host.mirror[0xFF06],
        tac=machine.host.mirror[0xFF07] & 7,
        **{"if": machine.host.mirror[0xFF0F] & 31, "ie": machine.host.mirror[0xFFFF] & 31},
    )
    return result


class SameBoyCompare:
    def __init__(self, probe, clock_origin, start_cycle=0):
        if any(type(value) is not int or value < 0 for value in (clock_origin, start_cycle)):
            raise ValueError("independent checker requires integer clock boundaries")
        self.probe, self.clock_origin = probe, clock_origin
        self.cycle = start_cycle
        self.pending = None
        self.checked_records = self.run_calls = self.halt_irq_groups = 0
        if self.clock() != start_cycle * 2:
            raise ValueError("independent checker is not at its declared clock boundary")

    def clock(self):
        return self.probe.stats()["clock_8mhz"] - self.clock_origin

    def require_boundary(self):
        if self.pending is not None:
            raise ValueError("independent HALT/IRQ comparison group is incomplete")

    def check(self, machine, fields):
        """Return 0 for the sole pending sample, otherwise 1 or 2 checked records.

        Every generated record still needs its separate scalar/access check.
        This comparator never executes an additional compiled record itself.
        """
        actual = cpu_state(machine, fields)
        when = machine.host.cycle
        if self.pending is not None:
            state, sample_cycle = self.pending
            if fields[k.CYCLES] != 20 or not fields[k.CONTROL] & 16 or when != sample_cycle + 20:
                raise AssertionError("HALT sample requires exactly one 20 T IRQ record")
            if self.clock() != when * 2 or self.probe.cpu_state() != state:
                raise AssertionError("independent state changed within the fixed HALT/IRQ group")
            count = 2
        else:
            if self.clock() != self.cycle * 2 or when != self.cycle + fields[k.CYCLES]:
                raise AssertionError("independent checker skipped a CPU or clock boundary")
            before = self.probe.cpu_state()
            self.probe.step()
            self.run_calls += 1
            state = self.probe.cpu_state()
            if (
                before["halted"]
                and before["ime"]
                and fields[k.CYCLES] == 4
                and fields[k.CONTROL] & 4
                and fields[k.STATUS] == 5
                and actual["if"] & actual["ie"]
                and self.clock() == (when + 20) * 2
                and state["pc"] in (0x40, 0x48, 0x50, 0x58, 0x60)
                and not state["ime"]
                and not state["halted"]
                and not state["stopped"]
            ):
                self.pending = state, when
                return 0
            count = 1
        differences = {
            name: (value, state[name]) for name, value in actual.items() if value != state[name]
        }
        if differences or self.clock() != when * 2:
            raise AssertionError(
                f"independent CPU/clock mismatch: {differences}; "
                f"clock8={self.clock()}, compiled_clock8={when * 2}"
            )
        if count == 2:
            self.halt_irq_groups += 1
        self.pending = None
        self.checked_records += count
        self.cycle = when
        return count
