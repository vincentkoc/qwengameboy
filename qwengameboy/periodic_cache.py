"""Replay literal numeric deltas only after a physical period closes bit-exactly.

Repeated generated PCs nominate bounded periods. They do not establish a proof:
the complete recurrence/history and next token must return to the starting bits.
No CPU operation, address or instruction result is calculated by this module.
"""

from collections import deque

import numpy as np

from . import core
from .idle_cache import IdleCache, same_state
from .peripherals import Event


def array_pairs(before, backend):
    for i, (old, new) in enumerate(zip(before["state"], backend.state, strict=True)):
        yield i, None, old["history"], new["history"]
        if old["recurrent"].keys() != new["recurrent"].keys():
            raise ValueError("numeric replay cannot change recurrent head allocation")
        for head in old["recurrent"]:
            yield i, head, old["recurrent"][head], new["recurrent"][head]


def delta(previous, backend):
    """Record changed uint32 bits, updating a private previous-state copy."""
    patches = []
    for layer, head, old, new in array_pairs(previous, backend):
        a, b = old.view(np.uint32).ravel(), new.view(np.uint32).ravel()
        if np.array_equal(a, b):
            continue
        indices = np.flatnonzero(a != b).astype(np.int32)
        values = b[indices].copy()
        patches.append((layer, head, indices, values))
        a[indices] = values
    return patches


class PeriodicCache:
    def __init__(self, machine, max_period=16):
        if type(max_period) is not int or not 2 <= max_period <= 16:
            raise ValueError("numeric replay period must be between two and sixteen records")
        self.machine = machine
        self.idle = IdleCache(machine)
        self.max_period = max_period
        self.history = deque(maxlen=max_period + 1)
        self.binding = None
        self.qualification = None
        self.templates = None
        self.index = 0
        self.periodic_instructions = 0
        self.qualification_attempts = 0
        self.peripheral_rejections = 0

    def quiet(self, fields, inputs):
        m = self.machine
        return (
            not fields[core.STATUS] & 12
            and 0 < fields[core.CYCLES] <= 24
            and fields[core.CYCLES] % 4 == 0
            and not m.host.mirror[0xFF0F] & m.host.mirror[0xFFFF] & 31
            and m.host.bus_flags() == m.bus_control
            and all(e.address == -3 and e.source == "compiled-read-phase" for e, _ in inputs)
        )

    def quiet_window(self, cycles):
        """Reject doomed nominations before copying full model state.

        This only filters candidates. Physical numeric closure and per-T replay
        checks remain mandatory, including if guest writes change the future.
        """
        m = self.machine
        saved, flags = m.host.speculative_snapshot(), m.host.bus_flags()
        try:
            for _ in range(cycles):
                if m.host.tick(1) or flags != m.host.bus_flags():
                    return False
            return True
        finally:
            m.host.rewind_speculation(saved)

    def nominate(self):
        recent = list(self.history)
        for p in range(2, self.max_period + 1):
            tail = recent[-p - 1 :]
            if (
                len(tail) == p + 1
                and None not in tail
                and len({pc for pc, _ in tail}) > 1
                and tail[0][0] == tail[-1][0]
            ):
                # One observed PC return is only a cheap nomination. The next
                # whole period must execute physically and close every model
                # bit; requiring two earlier PC cycles adds no numeric proof.
                if not self.quiet_window(sum(cycles for _, cycles in tail[1:])):
                    self.peripheral_rejections += 1
                    continue
                self.qualification_attempts += 1
                self.qualification = {
                    "period": p,
                    "before": self.machine.backend.snapshot(),
                    "previous": self.machine.backend.snapshot(),
                    "templates": [],
                }
                break

    def reuse(self):
        m, t = self.machine, self.templates[self.index]
        saved = m.host.speculative_snapshot()
        flags = m.host.bus_flags()
        for _ in range(t["fields"][core.CYCLES]):
            if m.host.tick(1) or flags != m.host.bus_flags():
                m.host.rewind_speculation(saved)
                return None
        if flags != m.bus_control:
            m.host.rewind_speculation(saved)
            return None
        start = saved[0]["cycle"]
        for layer, head, indices, values in t["patches"]:
            state = m.backend.state[layer]
            target = state["history"] if head is None else state["recurrent"][head]
            target.view(np.uint32).ravel()[indices] = values
        if hasattr(m.backend, "numeric_state_changed"):
            m.backend.numeric_state_changed()
        m.backend.next_token = t["next_token"]
        m.backend.position += t["forwards"]
        m.commits.append(t["record"])
        m.phase_tokens.extend((start + dt, token) for dt, token in t["phases"])
        m.input_trace.extend(
            (Event(start + dt, address, value, source), tokens)
            for dt, address, value, source, tokens in t["inputs"]
        )
        m.memoized_instructions += 1
        m.memoized_forwards += t["forwards"]
        self.periodic_instructions += 1
        self.index = (self.index + 1) % len(self.templates)
        return t["fields"].copy(), t["continuation"]

    def step(self):
        m = self.machine
        if m.decoder or m.pending_events is not None:
            raise ValueError("periodic memoization requires an instruction boundary")
        if self.binding != self.idle.current_binding():
            self.history.clear()
            self.qualification = self.templates = None
        if self.templates is not None:
            result = self.reuse()
            if result is not None:
                self.binding = self.idle.current_binding()
                return result
            self.history.clear()
            self.templates = None
        start, position = m.host.cycle, m.backend.position
        phases, inputs = len(m.phase_tokens), len(m.input_trace)
        q = self.qualification
        fields, continuation = m.instruction() if q is not None else self.idle.step()
        new_inputs = m.input_trace[inputs:]
        quiet = self.quiet(fields, new_inputs)
        self.history.append(
            (fields[core.PCLO] + 256 * fields[core.PCHI], fields[core.CYCLES]) if quiet else None
        )
        if q is not None:
            if not quiet:
                self.qualification = None
            else:
                q["templates"].append(
                    {
                        "record": tuple(m.commits[-1]),
                        "fields": fields.copy(),
                        "continuation": continuation,
                        "forwards": m.backend.position - position,
                        "next_token": m.backend.next_token,
                        "patches": delta(q["previous"], m.backend),
                        "phases": [(cycle - start, t) for cycle, t in m.phase_tokens[phases:]],
                        "inputs": [
                            (e.cycle - start, e.address, e.value, e.source, tokens)
                            for e, tokens in new_inputs
                        ],
                    }
                )
                if len(q["templates"]) == q["period"]:
                    if same_state(q["before"], m.backend):
                        self.templates, self.index = q["templates"], 0
                    self.qualification = None
        if self.qualification is None and self.templates is None and quiet:
            self.nominate()
        self.binding = self.idle.current_binding()
        return fields, continuation
