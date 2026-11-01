"""Explicit numeric replay inside the owning merged model's vector CPU port."""

from .feedback import FeedbackMachine
from .feedback_tape import FeedbackTape
from .merged import CircuitPort, MergedQwenSM83


class MergedFeedbackTape(FeedbackTape):
    def __init__(self, owner, **bounds):
        if not isinstance(owner, MergedQwenSM83):
            raise TypeError("merged vector replay requires its owning combined model")
        if not owner.cpu_feedback or owner.machine is None:
            raise ValueError("attach an explicit vector-feedback machine before replay")
        if bounds.get("atomic", False):
            raise ValueError("merged replay must route every logical CPU forward through its owner")
        machine = owner.machine
        if getattr(machine.instruction, "__func__", None) is not FeedbackMachine.instruction:
            raise ValueError("merged machine already has an instruction wrapper")
        self.owner, self._instruction = owner, machine.instruction
        super().__init__(machine, **bounds)
        machine.instruction = self.instruction

    def executor_for(self, machine):
        if (
            machine is not self.owner.machine or not isinstance(machine.backend, CircuitPort)
            or machine.backend.owner is not self.owner
        ):
            raise ValueError("merged replay CPU port does not belong to its declared owner")
        return self.owner.executor

    def instruction(self, advance=True):
        if self.executor_for(self.machine) is not self.backend:
            raise ValueError("merged replay executor changed")
        if advance is not True:
            raise ValueError("merged vector replay requires single-machine execution")
        m = self.machine
        if (
            m.decoder or m.pending_events is not None or m.read_elapsed
            or self.backend.feedback_pending is not None
        ):
            self.discard()
            return self._instruction(advance)
        self.begin_record()
        try:
            result = self._instruction(advance)
        except Exception:
            self.discard()
            raise
        self.end_record()
        return result

    def step(self):
        return self.instruction()

    def detach(self):
        if getattr(self.machine.instruction, "__self__", None) is self:
            self.machine.instruction = self._instruction
        super().detach()
