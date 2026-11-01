"""Literal numeric journals include generated vector inputs and trace outputs."""

import copy

import numpy as np
import pytest
from test_feedback import PROGRAM, compile_core
from test_native_journal import rewind_arrays

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.idle_cache import same_state
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def vector_weights():
    compiled = compile_core(True)
    return compiled, emit(compiled)


def test_generated_buffers_and_every_numeric_bit_survive_each_literal_replay(vector_weights):
    compiled, weights = vector_weights
    plain, recorded = [
        FeedbackMachine(compiled, weights, PROGRAM, backend=NativeFeedbackExecutor, timing="reads")
        for _ in range(2)
    ]
    backend = recorded.backend
    calls = feedback_inputs = feedback_outputs = 0
    last_writes = None

    def replay(token):
        nonlocal calls, feedback_inputs, feedback_outputs, last_writes
        before = backend.snapshot()
        feedback_inputs += token == core.FEEDBACK
        result, writes = backend.capture_forward(token)
        assert writes is not None
        feedback_outputs += writes.pending is not None
        for value in (writes.pending, writes.trace):
            if value is not None:
                assert not value.flags.writeable
        after, numeric = backend.snapshot(), backend.capture_numeric_state()
        rewind_arrays(backend, before)
        for name in ("feedback_pending", "feedback_trace"):
            setattr(backend, name, copy.deepcopy(before[name]))
        backend.replay_numeric_writes(writes)
        backend.position, backend.next_token = after["position"], after["next_token"]
        assert backend.matches_numeric_state(numeric)
        assert same_state(after, backend)
        calls += 1
        last_writes = writes
        return result

    backend.forward = replay
    for _ in range(9):
        assert plain.instruction() == recorded.instruction()
        assert plain.backend.position == backend.position
        assert backend.matches_numeric_state(plain.backend.capture_numeric_state())
        assert plain.commits == recorded.commits
        assert plain.phase_tokens == recorded.phase_tokens
        assert plain.input_trace == recorded.input_trace
        assert plain.host.snapshot() == recorded.host.snapshot()
    assert compare([t for record in recorded.commits for t in record], oracle(PROGRAM)) == 9
    assert calls > 100 and feedback_inputs == feedback_outputs == 9
    with pytest.raises(ValueError, match="owner/generation"):
        plain.backend.replay_numeric_writes(last_writes)
    before = backend.snapshot()
    backend.restore(before)
    with pytest.raises(ValueError, match="owner/generation"):
        backend.replay_numeric_writes(last_writes)
    assert backend.matches_numeric_state(plain.backend.capture_numeric_state())


def test_fixed_point_proof_includes_pending_embedding_and_trace_bits(vector_weights):
    compiled, weights = vector_weights
    machine = FeedbackMachine(
        compiled, weights, PROGRAM, backend=NativeFeedbackExecutor, timing="reads"
    )
    machine.prepare_reads()
    backend = machine.backend
    assert backend.forward(core.STEP) == core.FEEDBACK
    saved = backend.capture_numeric_state()
    assert backend.matches_numeric_state(saved)
    for name in ("feedback_pending", "feedback_trace"):
        for replacement in (None, np.zeros(1, np.float32), getattr(backend, name).astype(np.float64)):
            changed = {**saved, name: replacement}
            assert not backend.matches_numeric_state(changed)
        changed = {**saved, name: saved[name].copy()}
        changed[name].view(np.uint32)[0] ^= 0x80000000
        assert not backend.matches_numeric_state(changed)
        assert not backend.matches_numeric_state({k: v for k, v in saved.items() if k != name})
    backend.feedback_pending.view(np.uint32)[0] ^= 0x80000000
    assert not backend.matches_numeric_state(saved)


def test_overflow_keeps_physical_feedback_and_stale_plain_journals_reject(vector_weights):
    compiled, weights = vector_weights
    plain, recorded = [
        FeedbackMachine(compiled, weights, PROGRAM, backend=NativeFeedbackExecutor, timing="reads")
        for _ in range(2)
    ]
    overflow = 0

    def capture(token):
        nonlocal overflow
        result, writes = recorded.backend.capture_forward(token, capacity=1)
        overflow += writes is None
        assert not recorded.backend.model.journal
        return result

    recorded.backend.forward = capture
    for _ in range(9):
        assert plain.instruction() == recorded.instruction()
        assert recorded.backend.matches_numeric_state(plain.backend.capture_numeric_state())
    assert overflow > 0
    with pytest.raises(TypeError, match="generated-buffer journal"):
        recorded.backend.replay_numeric_writes(object())
    for capacity in (True, 0, 1000001):
        with pytest.raises(ValueError, match="capacity"):
            recorded.backend.capture_forward(core.STEP, capacity=capacity)
