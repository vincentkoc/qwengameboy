import copy

import numpy as np
import pytest
import torch
from test_native_journal import rewind_arrays

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor, StockExecutor, words
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit as sparse
from qwengameboy.weights import emit

PROGRAM = bytes(
    [0x31, 0x40, 0xC0, 0x3E, 0x81, 0xCB, 7, 0xF5, 0xAF, 0xF1, 0xEA, 0, 0xC0, 0xFA, 0, 0xC0, 0x76]
)


def compile_core(feedback, phase_feedback=False):
    return core.compile_core(
        ((0, "rom"), (0xC000, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        feedback=feedback,
        phase_feedback=phase_feedback,
    )


@pytest.fixture(scope="module", params=[False, True], ids=["field-phases", "vector-phases"])
def emitted(request):
    torch.set_num_threads(1)
    compiled = compile_core(True, phase_feedback=request.param)
    return compiled, emit(compiled)[0]


def test_actual_stock_hf_vector_feedback_matches_independent_cpu_and_token_baseline(emitted):
    compiled, model = emitted

    class Pair:
        def __init__(self, _):
            self.stock = StockExecutor(model)
            self.numeric = Executor(model)
            self.recorded = NativeFeedbackExecutor(model)

        @property
        def next_token(self):
            return self.stock.next_token

        @property
        def feedback_trace(self):
            return self.stock.feedback_trace

        def forward(self, token):
            actual = self.stock.forward(token)
            assert self.numeric.forward(token) == actual
            before = self.recorded.snapshot()
            result, writes = self.recorded.capture_forward(token)
            assert result == actual and writes is not None
            after = self.recorded.capture_numeric_state()
            rewind_arrays(self.recorded, before)
            for name in ("feedback_pending", "feedback_trace"):
                setattr(self.recorded, name, copy.deepcopy(before[name]))
            self.recorded.replay_numeric_writes(writes)
            self.recorded.position, self.recorded.next_token = self.stock.position, actual
            assert self.recorded.matches_numeric_state(after)
            assert same_state(self.numeric.snapshot(), self.recorded)
            assert self.stock.position == self.numeric.position
            if actual == core.FEEDBACK:
                for name in ("feedback_pending", "feedback_trace"):
                    wanted = getattr(self.stock, name).float().numpy().reshape(-1)
                    assert np.array_equal(
                        wanted.view(np.uint32), getattr(self.numeric, name).view(np.uint32)
                    )
            return actual

    machine = FeedbackMachine(compiled, model, PROGRAM, backend=Pair, timing="reads")
    machine.run()
    assert compare([t for r in machine.commits for t in r], oracle(PROGRAM)) == 9
    baseline_compiled = compile_core(False)
    baseline = Machine(baseline_compiled, sparse(baseline_compiled), PROGRAM, timing="reads")
    baseline.run()
    assert machine.commits == baseline.commits
    assert machine.phase_tokens == baseline.phase_tokens
    assert machine.input_trace == baseline.input_trace
    assert machine.host.snapshot() == baseline.host.snapshot()
    # One generated vector commit replaces 27 serialized register/trace forwards.
    saved_per_record = 31 if compiled.tables.get("phase_feedback") else 27
    assert baseline.backend.position - machine.backend.stock.position == saved_per_record * 9


@pytest.mark.parametrize("backend", [Executor, NativeFeedbackExecutor])
def test_pending_generated_embedding_safe_disk_continuation(emitted, tmp_path, backend):
    compiled, _ = emitted
    weights = sparse(compiled)
    machine = FeedbackMachine(compiled, weights, PROGRAM, backend=backend, timing="reads")
    machine.prepare_reads()
    assert machine.backend.forward(core.STEP) == core.FEEDBACK
    saved = machine.snapshot()
    checkpoint.save_snapshot(saved, tmp_path / "pending.safetensors")
    checkpoint.save(weights, tmp_path / "weights.safetensors")
    machine.run()
    wanted = machine.snapshot()
    loaded = checkpoint.load(tmp_path / "weights.safetensors")
    fresh = FeedbackMachine(
        checkpoint.descriptor(loaded), loaded, PROGRAM, backend=backend, timing="reads"
    )
    fresh.restore(checkpoint.load_snapshot(tmp_path / "pending.safetensors"))
    with pytest.raises(ValueError, match="consumed generated feedback"):
        fresh.enable_halt_io()
    fresh.run()
    assert fresh.commits == wanted["commits"]
    assert fresh.host.snapshot() == wanted["host"]
    assert fresh.phase_tokens == wanted["phase_tokens"]
    assert fresh.input_trace == wanted["inputs"]
    assert fresh.backend.position == machine.backend.position
    for a, b in zip(machine.backend.state, fresh.backend.state):
        assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
        for head in a["recurrent"]:
            assert np.array_equal(
                a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
            )
    corrupt = copy.deepcopy(saved["cpu"])
    corrupt["feedback_pending"] = None
    with pytest.raises(ValueError, match="missing generated feedback"):
        fresh.backend.restore(corrupt)
    assert fresh.backend.next_token == machine.backend.next_token
    if backend is NativeFeedbackExecutor:
        from qwengameboy.forward_tape import ForwardTape
        from qwengameboy.idle_cache import IdleCache
        from qwengameboy.periodic_cache import PeriodicCache

        for wrapper in (ForwardTape, IdleCache, PeriodicCache):
            with pytest.raises(ValueError):
                wrapper(fresh)
        fresh.enable_halt_io()
        assert fresh.halt_io is not None
        assert fresh.backend.matches_numeric_state(fresh.backend.capture_numeric_state())


def test_native_feedback_every_numeric_bit_matches_sparse_numpy(emitted):
    compiled, _ = emitted
    weights = sparse(compiled)
    left = FeedbackMachine(compiled, weights, PROGRAM, backend=Executor, timing="reads")
    right = FeedbackMachine(
        compiled, weights, PROGRAM, backend=NativeFeedbackExecutor, timing="reads"
    )
    for _ in range(9):
        assert left.instruction() == right.instruction()
        assert left.backend.position == right.backend.position
        for a, b in zip(left.backend.state, right.backend.state):
            assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
            for head in a["recurrent"]:
                assert np.array_equal(
                    a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
                )
    assert left.host.snapshot() == right.host.snapshot()


def test_experimental_admission_and_no_literal_packet(emitted):
    compiled, model = emitted
    with pytest.raises(ValueError, match="vector feedback requires"):
        core.compile_core(feedback=True)
    with pytest.raises(ValueError, match="experimental machine"):
        Machine(compiled, model, PROGRAM, backend=Executor, timing="reads")
    with pytest.raises(ValueError, match="not supported"):
        NativeExecutor(model)
    for executor in (Executor(model), StockExecutor(model)):
        with pytest.raises(ValueError, match="generated pending embedding"):
            executor.forward(core.FEEDBACK)
    with pytest.raises(RuntimeError, match="trace bits"):
        words([0.5] * 14, 6)
