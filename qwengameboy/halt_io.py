"""Opt-in delivery coalescing for unobservable host IO during emitted HALT.

The model still generates every CPU record. Peripherals and cable still tick.
Only DIV/STAT/LY and bus restrictions may wait while the last emitted status
says HALT; all pending values flush before a possible wake boundary. Interrupt,
DMA-memory and serial inputs retain their ordinary immediate delivery.
"""

from . import core as k
from .peripherals import Event

DEFERRED = {0xFF04: "timer", 0xFF41: "ppu", 0xFF44: "ppu", -1: "bus-control"}


class HaltIO:
    def __init__(self, machine):
        self.machine = machine
        self.active = False
        self.pending = {}
        self.deferred_events = self.sync_events = self.syncs = 0

    def committed(self, fields):
        active = bool(fields[k.STATUS] & 4)
        if not active and self.active and self.pending:
            raise RuntimeError("emitted HALT ended without host IO synchronization")
        self.active = active

    def flush(self):
        m = self.machine
        events = []
        for address in self.pending:
            value = m.host.bus_flags() if address == -1 else m.host.mirror[address]
            if address != -1 or value != m.bus_control:
                source = "bus-control" if address == -1 else "halt-io-sync"
                events.append(Event(m.host.cycle, address, value, source))
        self.pending.clear()
        self.active = False
        self.syncs += 1
        self.sync_events += len(events)
        return events

    def filter(self, events):
        m = self.machine
        for event in events:
            wake = event.address == -2 or (
                event.address == -3
                and event.value == k.BOUNDARY
                and m.host.mirror[0xFF0F] & m.host.mirror[0xFFFF] & 31
            )
            if self.active and wake:
                yield from self.flush()
            if self.active and DEFERRED.get(event.address) == event.source:
                self.pending[event.address] = None
                self.deferred_events += 1
            else:
                yield event

    def snapshot(self):
        return {
            "version": 1,
            "active": self.active,
            "pending": list(self.pending),
            "deferred_events": self.deferred_events,
            "sync_events": self.sync_events,
            "syncs": self.syncs,
        }

    @classmethod
    def from_snapshot(cls, machine, saved, commits):
        if isinstance(saved, dict) and saved.get("version") == 2:
            from .halt_tima import HaltTIMA

            return HaltTIMA.from_snapshot(machine, saved, commits)
        if (
            not isinstance(saved, dict)
            or set(saved)
            != {"version", "active", "pending", "deferred_events", "sync_events", "syncs"}
            or type(saved["version"]) is not int
            or saved["version"] != 1
            or type(saved["active"]) is not bool
            or not isinstance(saved["pending"], list)
            or any(type(a) is not int or a not in DEFERRED for a in saved["pending"])
            or len(set(saved["pending"])) != len(saved["pending"])
            or any(
                type(saved[n]) is not int or saved[n] < 0
                for n in ("deferred_events", "sync_events", "syncs")
            )
            or (saved["pending"] and not saved["active"])
            or (
                saved["active"]
                and (not commits or not commits[-1][k.FIELDS.index(k.STATUS)] % 256 & 4)
            )
        ):
            raise ValueError("invalid emitted-HALT IO checkpoint")
        result = cls(machine)
        result.active = saved["active"]
        result.pending = dict.fromkeys(saved["pending"])
        result.deferred_events, result.sync_events, result.syncs = (
            saved[n] for n in ("deferred_events", "sync_events", "syncs")
        )
        return result
