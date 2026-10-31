"""Replay literal tensor writes after a physically proved numeric cycle.

The ordinary scheduler still executes every phase and peripheral T-cycle. Each
forward must receive the captured input token; a changed input falls back to
physical inference at the already exact intermediate numeric state. Neither
CPU operations nor CPU results are calculated here.
"""

from collections import deque

from .native_backend import NativeExecutor


class ForwardTape:
    def __init__(
        self, machine, *, max_period=16, max_tokens=8192, max_writes=1000000, capacity=65536
    ):
        backend = machine.backend
        if not isinstance(backend, NativeExecutor) or machine.timing != "reads":
            raise ValueError("forward tape requires the standalone native phased executor")
        if getattr(backend.forward, "__func__", None) is not NativeExecutor.forward:
            raise ValueError("executor already has a forward wrapper")
        for value, low, high in (
            (max_period, 1, 16),
            (max_tokens, 1, 65536),
            (max_writes, 1, 4000000),
            (capacity, 1, 1000000),
        ):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("invalid forward tape bound")
        self.machine, self.backend = machine, backend
        self.max_period, self.max_tokens, self.capacity = max_period, max_tokens, capacity
        self.max_writes = max_writes
        self.history = deque(maxlen=2 * max_period)
        self.candidate = self.tape = None
        self.index = self.cooldown = 0
        self.attempts = self.closed_periods = self.reused_forwards = self.input_misses = 0
        self.binding = self.current_binding()
        backend.forward = self.forward

    def current_binding(self):
        b = self.backend
        return b.binding_generation, b.position, b.next_token, b.numeric_epoch

    def discard(self):
        self.history.clear()
        self.candidate = self.tape = None
        self.index = self.cooldown = 0

    def check_binding(self):
        if self.binding != self.current_binding():
            self.discard()
            self.binding = self.current_binding()

    def forward(self, token):
        self.check_binding()
        b = self.backend
        if self.tape is not None:
            expected, result, writes = self.tape[self.index]
            if token == expected:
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
            result = NativeExecutor.forward(b, token)
        else:
            result, writes = b.capture_forward(token, capacity=self.capacity)
            if (
                writes is None
                or len(q["tokens"]) >= self.max_tokens
                or q["writes"] + len(writes.values) > self.max_writes
            ):
                self.candidate = None
                self.cooldown = 16
            else:
                q["tokens"].append((token, result, writes))
                q["writes"] += len(writes.values)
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
            else:
                self.cooldown = 16
            self.candidate = None

    def detach(self):
        if getattr(self.backend.forward, "__self__", None) is self:
            self.backend.forward = NativeExecutor.forward.__get__(self.backend)
        self.discard()
