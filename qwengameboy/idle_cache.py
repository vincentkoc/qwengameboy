"""Opt-in memoization of a proved numeric fixed point, never opcode execution.

Every convolution and recurrent bit must repeat across an actual emitted idle
record. Reuse stops before any peripheral input or bus-control change. No CPU
field is computed here: outputs and phase inputs are the proved weight result.
"""

import numpy as np

from . import core
from .numpy_backend import Executor
from .peripherals import Event


def same_state(before, backend):
    if before["model_hash"] != backend.model_hash or before["next_token"] != backend.next_token:
        return False
    for old, new in zip(before["state"], backend.state, strict=True):
        if not np.array_equal(old["history"].view(np.uint32), new["history"].view(np.uint32)):
            return False
        for head, value in old["recurrent"].items():
            if not np.array_equal(value.view(np.uint32), new["recurrent"][head].view(np.uint32)):
                return False
    return True


class IdleCache:
    def __init__(self, machine):
        if not isinstance(machine.backend, Executor) or machine.timing != "reads":
            raise ValueError("fixed-point cache requires the standalone linear emitted executor")
        self.machine = machine
        self.binding = None
        self.template = None

    def current_binding(self):
        m = self.machine
        return (
            m.backend.position,
            m.host.cycle,
            len(m.host.events),
            m.host.buttons,
            m.host.bus_flags(),
            m.bus_control,
            m.inference_epoch,
        )

    def step(self):
        m = self.machine
        if m.decoder or m.pending_events is not None:
            raise ValueError("idle memoization requires an instruction boundary")
        if self.binding == self.current_binding() and self.template is not None:
            saved_host = m.host.snapshot()
            flags = m.host.bus_flags()
            events = m.host.tick(4)
            if not events and flags == m.host.bus_flags() == m.bus_control:
                start = saved_host["state"]["cycle"]
                t = self.template
                m.commits.append(t["record"])
                m.phase_tokens.extend((start + dt, token) for dt, token in t["phases"])
                m.input_trace.extend(
                    (Event(start + dt, address, value, source), tokens)
                    for dt, address, value, source, tokens in t["inputs"]
                )
                # Position is bookkeeping for this standalone linear circuit;
                # its only full-attention layer has strictly zero coefficients.
                m.backend.position += t["forwards"]
                m.memoized_instructions += 1
                m.memoized_forwards += t["forwards"]
                self.binding = self.current_binding()
                return t["fields"].copy(), t["continuation"]
            m.host.restore(saved_host)
        self.binding = self.template = None
        # A CPU-emitted HALT permits trying a numeric fixed point. It does not
        # establish one: every model-state bit still has to compare exactly.
        previous = dict(zip(core.FIELDS, (t % 256 for t in m.commits[-1]))) if m.commits else {}
        if not previous.get(core.STATUS, 0) & 4:
            return m.instruction()
        before = m.backend.snapshot()
        start, phases, inputs = m.host.cycle, len(m.phase_tokens), len(m.input_trace)
        fields, continuation = m.instruction()
        new_inputs = m.input_trace[inputs:]
        if (
            fields[core.STATUS] & 4
            and fields[core.CYCLES] == 4
            and not m.phase_writes
            and not m.phase_attempts
            and m.host.bus_flags() == m.bus_control
            and not m.host.mirror[0xFF0F] & m.host.mirror[0xFFFF] & 31
            and all(e.address == -3 and e.source == "compiled-read-phase" for e, _ in new_inputs)
            and same_state(before, m.backend)
        ):
            self.template = {
                "record": tuple(m.commits[-1]),
                "fields": fields.copy(),
                "continuation": continuation,
                "forwards": m.backend.position - before["position"],
                "phases": [(cycle - start, token) for cycle, token in m.phase_tokens[phases:]],
                "inputs": [
                    (e.cycle - start, e.address, e.value, e.source, tokens)
                    for e, tokens in new_inputs
                ],
            }
            self.binding = self.current_binding()
        return fields, continuation
