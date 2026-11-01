import copy

import numpy as np
import pytest
from test_feedback import PROGRAM, compile_core

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.current_sample_benchmark import projected_numeric_hash
from qwengameboy.current_sample_state import numeric_hash, project
from qwengameboy.current_sample_weights import compact
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.peripherals import Event
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True, "phase"], ids=["token", "field", "packet"])
def circuit(request):
    compiled = compile_core(bool(request.param), phase_feedback=request.param == "phase")
    return compiled, emit(compiled)


def machine(compiled, weights):
    vector = weights.machine.get("feedback_command") is not None
    cls, backend = (FeedbackMachine, NativeFeedbackExecutor) if vector else (Machine, NativeExecutor)
    return cls(compiled, weights, PROGRAM, backend=backend, timing="reads")


def equal(left, right):
    assert left.commits == right.commits
    assert left.input_trace == right.input_trace
    assert left.phase_tokens == right.phase_tokens
    assert left.host.snapshot() == right.host.snapshot()
    assert left.backend.position == right.backend.position
    assert left.backend.next_token == right.backend.next_token
    assert projected_numeric_hash(left.backend) == projected_numeric_hash(right.backend)


def test_explicit_projection_continues_existing_compiled_trace_and_safe_disk(circuit, tmp_path):
    compiled, weights = circuit
    old = machine(compiled, weights)
    for _ in range(4):
        old.instruction()
    saved = old.backend.snapshot()
    # Finite discarded history can be nonzero, including signed zeros. It
    # remains irrelevant behind the admitted zero-prefix coefficients.
    for state in saved["state"]:
        state["history"][:, :3] = [1.25, -0.0, -3.5]
    old.backend.restore(saved)
    before = numeric_hash(old.backend)
    projected, receipt = project(weights, saved)
    assert numeric_hash(old.backend) == before
    assert receipt["source_numeric_sha256"] == before
    assert receipt["target_numeric_sha256"] == numeric_hash(projected)
    assert receipt["shared_projected_numeric_sha256"] == projected_numeric_hash(old.backend)
    assert not receipt["execution_during_projection"]
    assert not receipt["historical_trace_attribution_changed"]
    assert not receipt["controller_migration"]
    for actual, expected in zip(saved["state"], old.backend.state, strict=True):
        assert np.array_equal(actual["history"].view(np.uint32), expected["history"].view(np.uint32))

    state, bundle = tmp_path / "projected.safetensors", tmp_path / "one-tap.safetensors"
    snapshot = old.snapshot()
    snapshot["cpu"] = projected.snapshot()
    checkpoint.save_snapshot(snapshot, state)
    checkpoint.save(compact(weights), bundle)
    loaded = checkpoint.load(bundle)
    fresh = machine(checkpoint.descriptor(loaded), loaded)
    fresh.restore(checkpoint.load_snapshot(state))
    equal(old, fresh)
    for _ in range(5):
        assert old.instruction() == fresh.instruction()
        equal(old, fresh)
    assert compare([t for r in fresh.commits for t in r], oracle(PROGRAM)) == 9
    # No default compatibility broadening: a raw old snapshot still rejects.
    with pytest.raises(ValueError, match="incompatible"):
        fresh.backend.restore(saved)


def test_pending_generated_packet_is_retained_without_consuming_a_forward(circuit):
    compiled, weights = circuit
    if weights.machine.get("feedback_command") is None:
        pytest.skip("generated embedding is specific to vector protocols")
    old = machine(compiled, weights)
    if weights.machine.get("phase_feedback"):
        old.prepare_fetches()
        old.inject([Event(old.host.cycle, -3, core.PREPARE, "compiled-read-phase")])
        continue_packet = lambda m: m.phase_schedule()
    else:
        old.prepare_reads()
        assert old.backend.forward(core.STEP) == core.FEEDBACK
        continue_packet = lambda m: m.instruction()
    assert old.backend.next_token == core.FEEDBACK
    saved = old.snapshot()
    projected, _ = project(weights, saved["cpu"])
    fresh = machine(compiled, compact(weights))
    saved["cpu"] = projected.snapshot()
    fresh.restore(saved)
    equal(old, fresh)
    assert continue_packet(old) == continue_packet(fresh)
    equal(old, fresh)


def test_projection_runs_no_tensor_forward(circuit, monkeypatch):
    compiled, weights = circuit
    old = machine(compiled, weights)
    saved = old.backend.snapshot()

    def forbidden(*_args, **_kwargs):
        pytest.fail("state projection must not execute a tensor forward")

    monkeypatch.setattr(NativeExecutor, "forward", forbidden)
    monkeypatch.setattr(NativeFeedbackExecutor, "forward", forbidden)
    target, receipt = project(weights, saved)
    assert target.position == old.backend.position == receipt["position"]
    assert target.next_token == old.backend.next_token == receipt["next_token"]


@pytest.mark.parametrize(
    "damage", ["hash", "shape", "dtype", "nan", "fortran", "counter", "heads", "recurrent-inf"]
)
def test_invalid_projection_source_rejects_without_mutating_inputs(circuit, damage):
    compiled, weights = circuit
    old = machine(compiled, weights)
    original = old.backend.snapshot()
    saved = copy.deepcopy(original)
    state = saved["state"][0]
    if damage == "hash":
        saved["model_hash"] = "0" * 64
    elif damage == "shape":
        state["history"] = state["history"][:, :3].copy()
    elif damage == "dtype":
        state["history"] = state["history"].astype(np.float64)
    elif damage == "nan":
        state["history"][0, 0] = np.nan
    elif damage == "fortran":
        state["history"] = np.asfortranarray(state["history"])
    elif damage == "counter":
        saved["position"] = True
    elif damage == "heads":
        state["recurrent"].pop(next(iter(state["recurrent"])))
    else:
        next(iter(state["recurrent"].values()))[0, 0] = np.inf
    before = old.backend.capture_numeric_state()
    with pytest.raises(ValueError, match="source|structure|finite"):
        project(weights, saved)
    assert old.backend.matches_numeric_state(before)
    assert old.backend.position == original["position"]
