"""Opt-in literal numeric replay for the standalone vector-feedback circuit.

Both generated buffers and the complete convolution/recurrent bits must close.
Every replayed input also matches its captured embedding and readout bits.
The phased link may attach one tape per isolated explicit vector executor.
HALT IO coalescing uses the same disclosed delivery filter as token execution.
Merged-bank replay requires its separate owning-port adapter.
"""

from .feedback import NativeFeedbackExecutor
from .forward_tape import ForwardTape


class FeedbackTape(ForwardTape):
    physical_forward = staticmethod(NativeFeedbackExecutor.forward)

    def input_key(self, token):
        b = self.backend
        if token == b.feedback_command and b.next_token == b.feedback_command:
            return (
                token,
                None if b.feedback_pending is None else b.feedback_pending.tobytes(),
                None if b.feedback_trace is None else b.feedback_trace.tobytes(),
            )
        return token, None, None

    def write_count(self, writes, key):
        return (
            len(writes.numeric.values)
            + sum(value.size for value in (writes.pending, writes.trace) if value is not None)
            + sum(len(value) // 4 for value in key[1:] if value is not None)
        )

    def atomic_ready(self):
        if self.backend.feedback_pending is not None or self.backend.feedback_trace is not None:
            return False
        return super().atomic_ready()
