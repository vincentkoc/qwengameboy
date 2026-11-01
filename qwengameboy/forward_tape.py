"""Replay literal tensor writes after a physically proved numeric cycle.

The ordinary scheduler still executes every phase and peripheral T-cycle. Each
forward must receive the captured input token; a changed input falls back to
physical inference at the already exact intermediate numeric state. Neither
CPU operations nor CPU results are calculated here.
"""

from collections import deque

from . import core
from .native_backend import NativeExecutor
from .peripherals import Event


class ForwardTape:
    physical_forward = staticmethod(NativeExecutor.forward)

    def __init__(
        self,
        machine,
        *,
        max_period=16,
        max_tokens=8192,
        max_writes=1000000,
        capacity=65536,
        atomic=False,
    ):
        backend = self.executor_for(machine)
        if not isinstance(backend, NativeExecutor) or machine.timing != "reads":
            raise ValueError("forward tape requires the standalone native phased executor")
        if getattr(backend.forward, "__func__", None) is not self.physical_forward:
            raise ValueError("executor already has a forward wrapper")
        for value, low, high in (
            (max_period, 1, 16),
            (max_tokens, 1, 65536),
            (max_writes, 1, 4000000),
            (capacity, 1, 1000000),
        ):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("invalid forward tape bound")
        if type(atomic) is not bool:
            raise ValueError("atomic replay flag must be Boolean")
        self.machine, self.backend = machine, backend
        self.atomic = atomic
        self.atomic_records = 0
        self.max_period, self.max_tokens, self.capacity = max_period, max_tokens, capacity
        self.max_writes = max_writes
        self.history = deque(maxlen=2 * max_period)
        self.candidate = self.tape = None
        self.atomic_template = None
        self.index = self.cooldown = 0
        self.attempts = self.closed_periods = self.reused_forwards = self.input_misses = 0
        self.binding = self.current_binding()
        backend.forward = self.forward

    def executor_for(self, machine):
        return machine.backend

    def current_binding(self):
        b = self.backend
        return b.binding_generation, b.position, b.next_token, b.numeric_epoch

    def discard(self):
        self.history.clear()
        self.candidate = self.tape = None
        self.atomic_template = None
        self.index = self.cooldown = 0

    def check_binding(self):
        if self.binding != self.current_binding():
            self.discard()
            self.binding = self.current_binding()

    def input_key(self, token):
        return token

    def write_count(self, writes, _key):
        return len(writes.values)

    def forward(self, token):
        self.check_binding()
        b = self.backend
        key = self.input_key(token)
        if self.tape is not None:
            expected, result, writes = self.tape[self.index]
            if key == expected:
                b.replay_numeric_writes(writes)
                b.position += 1
                b.next_token = result
                self.machine.memoized_forwards += 1
                self.reused_forwards += 1
                self.index = (self.index + 1) % len(self.tape)
                self.binding = self.current_binding()
                return result
            self.input_misses += 1
            self.discard()
        q = self.candidate
        if q is None:
            result = self.physical_forward(b, token)
        else:
            result, writes = b.capture_forward(token, capacity=self.capacity)
            count = self.write_count(writes, key) if writes is not None else 0
            if (
                writes is None
                or len(q["tokens"]) >= self.max_tokens
                or q["writes"] + count > self.max_writes
            ):
                self.candidate = None
                self.cooldown = 16
            else:
                q["tokens"].append((key, result, writes))
                q["writes"] += count
        self.binding = self.current_binding()
        return result

    def begin_record(self):
        self.check_binding()
        if self.tape is not None or self.candidate is not None:
            return
        if self.cooldown:
            self.cooldown -= 1
            return
        records = list(self.history)
        for period in range(1, self.max_period + 1):
            if len(records) >= 2 * period and records[-period:] == records[-2 * period : -period]:
                self.attempts += 1
                self.candidate = {
                    "before": self.backend.capture_numeric_state(),
                    "period": period,
                    "records": 0,
                    "tokens": [],
                    "writes": 0,
                    "cycle": self.machine.host.cycle,
                    "phases": len(self.machine.phase_tokens),
                    "inputs": len(self.machine.input_trace),
                    "commits": len(self.machine.commits),
                }
                return

    def end_record(self):
        self.check_binding()
        self.history.append(tuple(self.machine.commits[-1]))
        q = self.candidate
        if q is None:
            return
        q["records"] += 1
        if q["records"] == q["period"]:
            if q["tokens"] and self.backend.matches_numeric_state(q["before"]):
                self.tape, self.index = q["tokens"], 0
                self.closed_periods += 1
                if self.atomic:
                    self.qualify_atomic_record(q)
            else:
                self.cooldown = 16
            self.candidate = None

    def qualify_atomic_record(self, q):
        """Admit only a physically closed record with no timed CPU bus action."""
        m = self.machine
        if q["period"] != 1 or len(m.commits) != q["commits"] + 1:
            return
        record = tuple(m.commits[-1])
        fields = dict(zip(core.FIELDS, (t % 256 for t in record)))
        inputs = m.input_trace[q["inputs"] :]
        phases = m.phase_tokens[q["phases"] :]
        expected = [
            family * 256
            for family in (
                core.FETCH_STATE,
                core.READ_TIME,
                core.READ2_TIME,
                core.WRITE_TIME,
                core.WRITE2_TIME,
                core.NO_ACK,
            )
        ]
        if (
            not fields[core.STATUS] & 4
            or fields[core.STATUS] & 8
            or fields[core.CONTROL] & 19
            or not 0 < fields[core.CYCLES] <= 24
            or fields[core.CYCLES] % 4
            or record[-1] not in (core.STEP, core.HALT)
            or [(e.address, e.value, e.source) for e, _ in inputs]
            != [(-3, command, "compiled-read-phase") for command in (core.BOUNDARY, core.PREPARE)]
            or any(e.cycle != q["cycle"] for e, _ in inputs)
            or phases != [(q["cycle"], token) for token in expected]
            or len(q["tokens"]) != self.backend.position - q["before"]["position"]
        ):
            return
        self.atomic_template = {
            "record": record,
            "fields": fields,
            "control": record[-1],
            "phases": expected,
            "inputs": [(e.address, e.value, e.source, tokens) for e, tokens in inputs],
            "forwards": len(q["tokens"]),
        }

    def atomic_ready(self):
        self.check_binding()
        m = self.machine
        return (
            self.atomic_template is not None
            and self.tape is not None
            and self.index == 0
            and not m.decoder
            and m.pending_events is None
            and not m.read_elapsed
            and not m.host.mirror[0xFF0F] & m.host.mirror[0xFFFF] & 31
        )

    def replay_atomic_record(self):
        """Literal proved record only. Caller owns ordinary input drain and clock tail."""
        if not self.atomic_ready():
            return None
        m, b, t = self.machine, self.backend, self.atomic_template
        now = m.host.cycle
        m.phase_tokens.extend((now, token) for token in t["phases"])
        m.input_trace.extend(
            (Event(now, address, value, source), tokens)
            for address, value, source, tokens in t["inputs"]
        )
        m.commits.append(t["record"])
        # Numeric closure proves the whole record has zero net state change.
        # Position is bookkeeping in this standalone, position-inert executor.
        b.position += t["forwards"]
        m.memoized_forwards += t["forwards"]
        m.memoized_instructions += 1
        self.reused_forwards += t["forwards"]
        self.atomic_records += 1
        m.sync_mapper(t["fields"], [])
        if m.halt_io is not None:
            m.halt_io.committed(t["fields"])
        m.pending_events = len(m.host.events)
        m.phase_writes, m.phase_attempts = [], []
        self.binding = self.current_binding()
        return t["fields"].copy(), t["control"]

    def step(self):
        """Single-machine driver with the same optional atomic record admission."""
        m = self.machine
        if m.decoder or m.pending_events is not None or m.read_elapsed:
            raise ValueError("forward tape step requires a complete record boundary")
        self.begin_record()
        result = None
        if self.atomic_ready():
            flags = m.host.bus_flags()
            if flags == m.bus_control:
                result = self.replay_atomic_record()
            elif m.halt_io is not None and m.halt_io.active:
                # This input is queued by the admitted HALT delivery contract.
                m.inject([Event(m.host.cycle, -1, flags, "bus-control")])
                result = self.replay_atomic_record()
        if result is None:
            result = m.instruction()
        else:
            m.host.tick(result[0][core.CYCLES])
            m.flush_events()
        self.end_record()
        return result

    def detach(self):
        if getattr(self.backend.forward, "__self__", None) is self:
            self.backend.forward = self.physical_forward.__get__(self.backend)
        self.discard()
