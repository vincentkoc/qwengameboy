"""Generated vector buffers stay exact at every reused physical-forward boundary."""

import pytest
from test_feedback_journal import vector_weights  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.feedback_tape import FeedbackTape
from qwengameboy.forward_tape import ForwardTape


def equal(left, right):
    assert right.backend.matches_numeric_state(left.backend.capture_numeric_state())
    assert left.backend.position == right.backend.position
    assert left.commits == right.commits and left.phase_tokens == right.phase_tokens
    assert left.input_trace == right.input_trace and left.host.snapshot() == right.host.snapshot()


def test_every_vector_tape_forward_matches_physical_bits_and_generated_buffers(vector_weights):  # noqa: F811
    compiled, weights = vector_weights
    machine = FeedbackMachine(
        compiled, weights, b"\0\x18\xfd", backend=NativeFeedbackExecutor, timing="reads"
    )
    physical = NativeFeedbackExecutor(weights)
    physical.restore(machine.backend.snapshot())
    tape = FeedbackTape(machine)
    taped = machine.backend.forward
    calls = 0

    def checked(token):
        nonlocal calls
        result = taped(token)
        assert result == physical.forward(token)
        assert machine.backend.matches_numeric_state(physical.capture_numeric_state())
        assert machine.backend.position == physical.position
        calls += 1
        return result

    machine.backend.forward = checked
    for i in range(24):
        if i == 16:
            machine.backend.numeric_state_changed()
        tape.begin_record()
        machine.instruction()
        tape.end_record()
    assert calls > 100 and tape.closed_periods >= 2 and tape.reused_forwards > 50


def test_changed_generated_trace_declines_tape_before_feedback_consumption(vector_weights):  # noqa: F811
    compiled, weights = vector_weights
    machine = FeedbackMachine(
        compiled, weights, b"\0\x18\xfd", backend=NativeFeedbackExecutor, timing="reads"
    )
    tape = FeedbackTape(machine)
    for _ in range(12):
        tape.step()
    assert tape.tape is not None and tape.reused_forwards > 0
    tape.begin_record()
    machine.prepare_reads()
    assert machine.backend.forward(core.STEP) == core.FEEDBACK
    before = tape.input_misses
    machine.backend.feedback_trace.view("uint32")[0] ^= 0x80000000
    machine.backend.forward(core.FEEDBACK)
    assert tape.input_misses == before + 1 and tape.tape is None
    tape.detach()
    assert machine.backend.forward.__func__ is NativeFeedbackExecutor.forward
    with pytest.raises(ValueError, match="wrapper"):
        ForwardTape(machine)


def test_atomic_vector_halt_wake_and_disk_rebind_match_physical(vector_weights, tmp_path):  # noqa: F811
    compiled, weights = vector_weights
    slow, fast = [
        FeedbackMachine(
            compiled, weights, b"\x76\x04\x10\0", initial={core.IF: 0, core.IE: 16},
            memory={0xFF00: 0x2F}, backend=NativeFeedbackExecutor, timing="reads",
        )
        for _ in range(2)
    ]
    tape = FeedbackTape(fast, atomic=True)
    path = tmp_path / "vector-tape-halt.safetensors"
    saved = None
    for repeat in range(2):
        while fast.host.cycle < 256:
            if fast.host.cycle == 76 and not repeat:
                assert tape.atomic_records > 0
                checkpoint.save_snapshot(fast.snapshot(), path)
                saved = slow.snapshot()
            if fast.host.cycle == 140:
                slow.set_buttons(1)
                fast.set_buttons(1)
            assert slow.instruction() == tape.step()
            equal(slow, fast)
            if fast.commits[-1][core.FIELDS.index(core.STATUS)] % 256 & 8:
                break
        else:
            raise AssertionError("vector HALT wake budget exceeded")
        assert fast.commits[-1][core.FIELDS.index(core.B)] % 256 == 1
        assert tape.input_misses > 0
        if not repeat:
            assert saved is not None
            slow.restore(saved)
            fast.restore(checkpoint.load_snapshot(path))
    tape.detach()


@pytest.mark.parametrize("bound", [{"capacity": 1}, {"max_writes": 1}, {"max_tokens": 1}])
def test_incomplete_vector_tape_remains_physical(vector_weights, bound):  # noqa: F811
    compiled, weights = vector_weights
    slow, fast = [
        FeedbackMachine(compiled, weights, b"\x76", backend=NativeFeedbackExecutor, timing="reads")
        for _ in range(2)
    ]
    tape = FeedbackTape(fast, **bound)
    for _ in range(24):
        assert slow.instruction() == tape.step()
        equal(slow, fast)
    assert tape.attempts > 0 and tape.closed_periods == tape.reused_forwards == 0
