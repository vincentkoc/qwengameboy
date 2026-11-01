"""Select the native phased executor from explicit emitted protocol metadata."""

from .feedback import FeedbackMachine, NativeFeedbackExecutor
from .feedback_tape import FeedbackTape
from .forward_tape import ForwardTape
from .machine import Machine
from .native_backend import NativeExecutor


def native_machine(compiled, weights, program, initial=None, memory=None, **profile):
    if "backend" in profile:
        raise ValueError("native runtime selects its explicit backend from the compiled protocol")
    if profile.setdefault("timing", "reads") != "reads":
        raise ValueError("native runtime requires phased reads")
    vector = bool(compiled.tables.get("feedback_command"))
    cls = FeedbackMachine if vector else Machine
    backend = NativeFeedbackExecutor if vector else NativeExecutor
    return cls(compiled, weights, program, initial, memory, backend=backend, **profile)


def native_tape(machine, **bounds):
    cls = FeedbackTape if isinstance(machine.backend, NativeFeedbackExecutor) else ForwardTape
    return cls(machine, **bounds)
