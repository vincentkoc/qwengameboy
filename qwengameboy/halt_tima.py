"""Opt-in TIMA increment delivery coalescing during emitted HALT.

Only ordinary timer increments may wait. Reloads and IF remain immediate;
the existing HALT contract flushes the current host value before any wake.
No timer clocks, generated CPU records or peripheral cycles are skipped.
"""

from .halt_io import DEFERRED, HaltIO


class HaltTIMA(HaltIO):
    def filter(self, events):
        for event in events:
            if self.active and event.address == 0xFF05 and event.source == "timer":
                self.pending[event.address] = None
                self.deferred_events += 1
            else:
                yield from super().filter((event,))

    def snapshot(self):
        result = super().snapshot()
        result["version"] = 2
        return result

    @classmethod
    def from_snapshot(cls, machine, saved, commits):
        pending = saved.get("pending") if isinstance(saved, dict) else None
        if (
            not isinstance(saved, dict)
            or type(saved.get("version")) is not int
            or saved["version"] != 2
            or not isinstance(pending, list)
            or any(type(a) is not int or a not in DEFERRED and a != 0xFF05 for a in pending)
            or len(set(pending)) != len(pending)
            or pending
            and saved.get("active") is not True
        ):
            raise ValueError("invalid TIMA HALT IO snapshot")
        legacy = dict(saved, version=1, pending=[a for a in pending if a != 0xFF05])
        result = super().from_snapshot(machine, legacy, commits)
        result.pending = dict.fromkeys(pending)
        return result


def enable(machine):
    """Admit explicitly at a complete CPU boundary; retain prior HALT state."""
    if (
        machine.decoder
        or machine.pending_events is not None
        or machine.read_elapsed
        or isinstance(machine.halt_io, HaltTIMA)
    ):
        raise ValueError("TIMA HALT IO admission requires a fresh complete CPU boundary")
    if machine.halt_io is None:
        machine.enable_halt_io()
    if type(machine.halt_io) is not HaltIO:
        raise ValueError("TIMA HALT IO requires the ordinary HALT delivery contract")
    saved = dict(machine.halt_io.snapshot(), version=2)
    machine.halt_io = HaltTIMA.from_snapshot(machine, saved, machine.commits)
    return machine.halt_io
