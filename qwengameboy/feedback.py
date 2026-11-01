"""Opt-in emitted vector-feedback spike; ordinary token runtimes stay separate.

Qwen's unchanged HF forward consumes a generated embedding at a declared command
boundary. Two additional frozen projections read its pre-final-norm residual.
The host decodes trace bits but never assembles register-update embeddings.
"""

from dataclasses import dataclass

import numpy as np
import torch
from torch.nn import functional

from . import core
from .circuit import COMMIT, HALT, STEP, TRAP
from .machine import Machine
from .native_backend import NativeExecutor, NumericWrites, c, fp
from .peripherals import Event


@dataclass(frozen=True)
class FeedbackWrites:
    numeric: NumericWrites
    pending: np.ndarray | None
    trace: np.ndarray | None


class StockExecutor:
    """Actual stock HF layers with explicit, custom vector feedback scheduling."""

    def __init__(self, model):
        self.model = model
        self.feedback_command = model.config.qgb_feedback_command
        self.cache = None
        self.position = 0
        self.next_token = None
        self.feedback_pending = self.feedback_trace = None
        self.residual = None

    @torch.inference_mode()
    def forward(self, token):
        if self.next_token == self.feedback_command:
            if token != self.feedback_command or self.feedback_pending is None:
                raise ValueError("pending feedback must be consumed before another token")
            inputs = {"inputs_embeds": self.feedback_pending}
        else:
            if token == self.feedback_command:
                raise ValueError("feedback command requires its generated pending embedding")
            inputs = {"input_ids": torch.tensor([[token]])}

        def retain(_module, args):
            self.residual = args[0].detach().clone()

        hook = self.model.model.norm.register_forward_pre_hook(retain)
        try:
            output = self.model(**inputs, past_key_values=self.cache, use_cache=True)
        finally:
            hook.remove()
        self.cache = output.past_key_values
        top = torch.topk(output.logits[0, -1].float(), 2)
        if not torch.isfinite(top.values).all() or top.values[0] <= top.values[1]:
            raise ArithmeticError("emitted model has no unique finite greedy token")
        self.next_token = int(top.indices[0])
        self.position += 1
        if self.next_token == self.feedback_command:
            self.feedback_pending = functional.linear(self.residual, self.model.feedback_input)
            self.feedback_trace = functional.linear(self.residual, self.model.feedback_trace)
        else:
            self.feedback_pending = self.feedback_trace = None
        self.residual = None
        return self.next_token


class NativeFeedbackExecutor(NativeExecutor):
    """Generic inputs_embeds arithmetic with explicit generated-buffer state."""

    vector_feedback = True

    def __init__(self, model):
        super().__init__(model)
        if self.feedback_command is None:
            raise ValueError("vector feedback requires emitted projections")
        self.residual = np.empty(self.embedding.shape[1], dtype=np.float32)

    def forward(self, token):
        if not 0 <= token < len(self.embedding):
            raise ValueError("invalid model token")
        if self.next_token == self.feedback_command:
            if token != self.feedback_command or self.feedback_pending is None:
                raise ValueError("pending feedback must be consumed before another token")
            inputs = fp(self.feedback_pending)
        else:
            if token == self.feedback_command:
                raise ValueError("feedback command requires its generated pending embedding")
            inputs = None
        if self.state_dirty:
            self.invalidate_state_caches()
        result = self.lib.qgb_forward_input(c.byref(self.model), token, inputs, fp(self.residual))
        if result == -2:
            raise MemoryError("native tensor workspace allocation failed")
        if result < 0:
            raise ArithmeticError("no unique finite greedy token")
        self.position += 1
        self.next_token = result
        if result == self.feedback_command:
            self.feedback_pending, self.feedback_trace = [
                m(self.residual) for m in self.feedback_maps
            ]
        else:
            self.feedback_pending = self.feedback_trace = None
        return result

    def capture_forward(self, token, *, capacity=65536):
        result, numeric = self._capture_forward(token, capacity, NativeFeedbackExecutor.forward)
        if numeric is None:
            return result, None
        buffers = []
        for value in (self.feedback_pending, self.feedback_trace):
            if value is not None:
                value = value.copy()
                value.flags.writeable = False
            buffers.append(value)
        return result, FeedbackWrites(numeric, *buffers)

    def replay_numeric_writes(self, writes):
        if not isinstance(writes, FeedbackWrites):
            raise TypeError("vector feedback requires its generated-buffer journal")
        super().replay_numeric_writes(writes.numeric)
        self.feedback_pending, self.feedback_trace = [
            None if value is None else value.copy() for value in (writes.pending, writes.trace)
        ]

    def apply_writes(self, *_args, **_kwargs):
        raise RuntimeError("vector feedback numeric journals are not qualified")

    def capture_numeric_state(self):
        saved = super().capture_numeric_state()
        for name in ("feedback_pending", "feedback_trace"):
            value = getattr(self, name)
            saved[name] = None if value is None else value.copy()
        return saved

    def matches_numeric_state(self, saved):
        for name in ("feedback_pending", "feedback_trace"):
            if name not in saved:
                return False
            before, after = saved[name], getattr(self, name)
            if before is None or after is None:
                if before is not after:
                    return False
            elif (
                not isinstance(before, np.ndarray)
                or before.dtype != np.float32
                or before.shape != after.shape
                or not np.array_equal(before.view(np.uint32), after.view(np.uint32))
            ):
                return False
        return super().matches_numeric_state(saved)


def words(bits, family_bits):
    """Decode emitted 0/1 family/payload columns; no CPU results are calculated."""
    if isinstance(bits, torch.Tensor):
        bits = bits.detach().float().numpy()
    bits = np.asarray(bits).reshape(-1)
    width = family_bits + 8
    if len(bits) % width or not np.isin(bits, (0, 1)).all():
        raise RuntimeError("invalid emitted feedback trace bits")
    result = []
    for row in bits.reshape(-1, width):
        family = sum(int(b) << i for i, b in enumerate(row[:family_bits]))
        value = sum(int(b) << i for i, b in enumerate(row[family_bits:]))
        result.append(family * 256 + value)
    return result


class FeedbackMachine(Machine):
    vector_feedback = True

    def enable_halt_io(self):
        if getattr(self.backend, "owner", None) is not None:
            raise ValueError("merged-bank HALT IO requires separate qualification")
        if self.backend.next_token == core.FEEDBACK or any(
            getattr(self.backend, name, None) is not None
            for name in ("feedback_pending", "feedback_trace")
        ):
            raise ValueError("HALT IO requires consumed generated feedback")
        return super().enable_halt_io()

    def instruction(self, advance=True):
        if self.backend.next_token == core.FEEDBACK:
            return self._commit_instruction(advance)
        return super().instruction(advance)

    def phase_schedule(self):
        if not self.compiled.tables.get("phase_feedback"):
            return super().phase_schedule()
        if self.backend.next_token != core.FEEDBACK:
            self.inject([Event(self.host.cycle, -3, core.PREPARE, "compiled-read-phase")])
        if self.backend.next_token != core.FEEDBACK:
            raise RuntimeError("missing emitted phase feedback packet")
        record = words(self.backend.feedback_trace, 6)
        if len(record) != len(core.FIELDS) + 6 or record[-1] != core.CONTROL * 256 + 1:
            raise RuntimeError("invalid emitted phase feedback mode")
        phase = record[len(core.FIELDS) : -1]
        for token, family, allowed in zip(
            phase[:4],
            (core.READ_TIME, core.READ2_TIME, core.WRITE_TIME, core.WRITE2_TIME),
            (self.read_offsets, self.read_offsets, self.write_offsets, self.write_offsets),
        ):
            if token // 256 != family or token % 256 not in allowed:
                raise RuntimeError("invalid emitted phase feedback schedule")
        reads, writes = [t % 256 for t in phase[:2]], [t % 256 for t in phase[2:4]]
        if reads[1] and (not reads[0] or reads[1] != reads[0] + 4):
            raise RuntimeError("invalid emitted phase feedback second read")
        ack = phase[4]
        if ack // 256 not in (core.PHASE_ACK, core.NO_ACK):
            raise RuntimeError("invalid emitted phase feedback IRQ acknowledge")
        self.phase_tokens.extend((self.host.cycle, token) for token in phase)
        if self.backend.forward(core.FEEDBACK) != STEP:
            raise RuntimeError("invalid emitted phase feedback continuation")
        return reads, writes, ack

    def _read_record(self):
        if self.decoder:
            raise RuntimeError("serialized partial records cannot enter vector feedback")
        if self.backend.next_token != core.FEEDBACK:
            self.backend.forward(STEP)
        if self.backend.next_token == TRAP:
            raise RuntimeError("compiled CPU capacity/undefined-opcode trap")
        if self.backend.next_token != core.FEEDBACK:
            raise RuntimeError("missing emitted vector feedback command")
        record = words(self.backend.feedback_trace, 6)
        if self.compiled.tables.get("phase_feedback"):
            if len(record) != len(core.FIELDS) + 6 or record[-1] != core.CONTROL * 256:
                raise RuntimeError("invalid emitted CPU feedback mode")
            record = record[: len(core.FIELDS)]
        if len(record) != len(core.FIELDS):
            raise RuntimeError("invalid emitted feedback trace width")
        for expected, value in zip(core.FIELDS, record):
            allowed = (
                (core.MVAL, core.NOVAL)
                if expected == core.MVAL
                else (core.M2VAL, core.NO2)
                if expected == core.M2VAL
                else (expected,)
            )
            if value // 256 not in allowed:
                raise RuntimeError("invalid emitted feedback field order")
        continuation = self.backend.forward(core.FEEDBACK)
        if continuation not in (STEP, HALT):
            raise RuntimeError("invalid emitted vector feedback continuation")
        return record + [COMMIT, continuation]
