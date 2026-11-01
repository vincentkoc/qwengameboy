"""Reuse independent protocol contracts with actual one-tap coefficient banks."""

import ctypes as c

import numpy as np
import pytest
import test_feedback as vector_contract
import test_phase_feedback as phase_contract
from test_native_journal import rewind_arrays

from qwengameboy import core
from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit
from qwengameboy.stock_loader import from_circuit
from qwengameboy.validate import HOME_BREW


@pytest.fixture(scope="module", params=[False, True], ids=["end-of-M", "start-of-M"])
def circuits(request):
    variants = []
    for packet in (False, True):
        compiled = core.compile_core(
            ((0, "rom"), (0xC000, "ram"), (0xFF00, "ram"), (0xFF80, "ram")),
            bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True,
            dmg_io=True, feedback=True, phase_feedback=packet, bus_start=request.param,
        )
        variants.append((compiled, compact(emit(compiled))))
    return variants


def test_one_tap_all_base_and_cb_retirements_and_independent_access(circuits):
    phase_contract.test_all_base_and_cb_first_retirements_use_actual_phase_packets(circuits)


@pytest.mark.parametrize("case", phase_contract.CASES[:9], ids=lambda case: case[0])
def test_one_tap_field_packet_and_literal_replay_match_independent_control(circuits, case):
    phase_contract.test_phase_packet_preserves_each_record_and_independent_access(circuits, case)


def test_one_tap_pending_phase_safe_disk_fresh_weights(circuits, tmp_path):
    phase_contract.test_pending_phase_packet_safe_disk_and_fresh_weight_continuation(
        circuits, tmp_path
    )


@pytest.mark.parametrize("packet", [False, True], ids=["field-phases", "vector-phases"])
def test_one_tap_actual_stock_hf_vector_and_journals_match_independent_cpu(packet):
    compiled = vector_contract.compile_core(True, phase_feedback=packet)
    model = from_circuit(compact(emit(compiled)))
    vector_contract.test_actual_stock_hf_vector_feedback_matches_independent_cpu_and_token_baseline(
        (compiled, model)
    )


def test_one_tap_signed_zero_history_and_literal_journal_rewind():
    weights = compact(emit(compile_spike()))
    numpy, plain, recorded = Executor(weights), NativeExecutor(weights), NativeExecutor(weights)
    for executor in (numpy, plain, recorded):
        layer, state = executor.layers[0], executor.state[0]
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        state["history"][absent[0]].view(np.uint32)[:] = 0x80000000
        if isinstance(executor, NativeExecutor):
            executor.restore(executor.snapshot())
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for i in range(len(prompt) + 64):
        token = prompt[i] if i < len(prompt) else plain.next_token
        before = recorded.snapshot()
        expected = numpy.forward(token)
        assert plain.forward(token) == expected
        actual, writes = recorded.capture_forward(token)
        assert actual == expected and writes is not None
        assert same_state(numpy.snapshot(), recorded) and same_state(plain.snapshot(), recorded)
        after = recorded.snapshot()
        rewind_arrays(recorded, before)
        recorded.replay_numeric_writes(writes)
        recorded.position, recorded.next_token = after["position"], after["next_token"]
        assert same_state(after, recorded)


@pytest.mark.parametrize("tap", [0.5, -1.0, float("inf"), float("nan")])
def test_one_tap_generic_coefficients_restore_and_settle_like_forced_recomputation(tap):
    weights = compact(emit(compile_spike()))
    reused, forced = NativeExecutor(weights), NativeExecutor(weights)
    for executor in (reused, forced):
        layer, state = executor.layers[0], executor.state[0]
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        # This row is outside all downstream projections. Exceptional generic
        # coefficients must still propagate to its activation, never zero-skip.
        row = int(absent[-1])
        layer["conv"][row, 0] = tap
        state["history"][row, 0] = -0.0
        executor.restore(executor.snapshot())
    token = seed_tokens(HOME_BREW)[0]
    for _ in range(6):
        forced.numeric_state_changed()
        assert reused.lib.qgb_forward(c.byref(reused.model), token) == forced.lib.qgb_forward(
            c.byref(forced.model), token
        )
        assert np.array_equal(
            reused.capture_numeric_state()["numeric_bits"],
            forced.capture_numeric_state()["numeric_bits"],
        )
        for a, b in zip(reused.convolutions, forced.convolutions, strict=True):
            assert np.array_equal(a["cached"].view(np.uint32), b["cached"].view(np.uint32))
