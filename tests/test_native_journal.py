import ctypes as c

import numpy as np
import pytest

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.idle_cache import same_state
from qwengameboy.native_backend import Journal, NativeExecutor, NumericWrites
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


def rewind_arrays(executor, saved):
    for target, source in zip(executor.state, saved["state"], strict=True):
        np.copyto(target["history"], source["history"])
        for head in target["recurrent"]:
            np.copyto(target["recurrent"][head], source["recurrent"][head])
    executor.position, executor.next_token = saved["position"], saved["next_token"]
    executor.numeric_state_changed()


def test_physical_journal_and_literal_replay_preserve_every_numeric_bit():
    weights = emit(compile_spike())
    plain, recorded = NativeExecutor(weights), NativeExecutor(weights)
    for executor in (plain, recorded):
        layer, state = executor.layers[0], executor.state[0]
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        state["history"][absent[0]].view(np.uint32)[:] = [0x80000000, 0, 0x80000000, 0]
        executor.restore(executor.snapshot())
    prompt = seed_tokens(HOME_BREW) + [STEP]
    wrote_negative_zero = False
    for i in range(len(prompt) + 31):
        token = prompt[i] if i < len(prompt) else plain.next_token
        before = recorded.snapshot()
        expected = plain.forward(token)
        actual, writes = recorded.capture_forward(token)
        assert actual == expected and writes is not None
        assert same_state(plain.snapshot(), recorded)
        wrote_negative_zero |= bool(np.any(writes.values == 0x80000000))
        after = recorded.snapshot()
        rewind_arrays(recorded, before)
        recorded.replay_numeric_writes(writes)
        recorded.position, recorded.next_token = after["position"], after["next_token"]
        assert same_state(after, recorded)
        with pytest.raises(ValueError, match="owner/generation"):
            plain.replay_numeric_writes(writes)
    assert wrote_negative_zero
    recorded.restore(after)
    with pytest.raises(ValueError, match="owner/generation"):
        recorded.replay_numeric_writes(writes)
    assert same_state(after, recorded)


def test_journal_capacity_overflow_preserves_physical_execution():
    weights = emit(compile_spike())
    plain, recorded = NativeExecutor(weights), NativeExecutor(weights)
    for capacity in (True, 0, 1000001):
        with pytest.raises(ValueError, match="capacity"):
            recorded.capture_forward(0, capacity=capacity)
    overflows = 0
    for token in seed_tokens(HOME_BREW)[:8]:
        expected = plain.forward(token)
        actual, writes = recorded.capture_forward(token, capacity=1)
        assert actual == expected and same_state(plain.snapshot(), recorded)
        overflows += writes is None
        assert not recorded.model.journal
    assert overflows > 0


def test_journal_covers_dense_delta_update_and_decay_without_cpu_assumptions():
    weights = emit(compile_spike())
    pair = [NativeExecutor(weights), NativeExecutor(weights)]
    for executor in pair:
        layer, state = executor.layers[0], executor.state[0]
        head = layer["active"][0]
        key = head // (executor.nv // executor.nk)
        for row in (executor.nk * 128 + key * 128, executor.nk * 128 + key * 128 + 1):
            state["history"][row] = [1, 2, 3, 4]
            layer["conv"][row] = [1, 0, 0, 0]
        layer["dt"][head] = 0.25
        layer["a_log"][head] = 0.125
        layer["maps"]["in_proj_b"].values.fill(0)  # sigmoid(0)=0.5
        state["recurrent"][head][:] = np.arange(16384, dtype=np.float32).reshape(128, 128) / 32
        executor.restore(executor.snapshot())
    plain, recorded = pair
    before = recorded.snapshot()
    addresses, values = np.empty(1000000, np.uintp), np.empty(1000000, np.uint32)
    journal = Journal(
        addresses.ctypes.data_as(c.POINTER(c.c_size_t)),
        values.ctypes.data_as(c.POINTER(c.c_uint32)),
        len(values),
        0,
        0,
    )
    recorded.model.journal = c.pointer(journal)
    try:
        # Deliberately perturbed generic tensors need not emit a valid CPU token.
        # Raw kernel return values and every numeric state bit must still agree.
        assert plain.lib.qgb_forward(c.byref(plain.model), 0) == recorded.lib.qgb_forward(
            c.byref(recorded.model), 0
        )
    finally:
        recorded.model.journal = None
    assert not journal.overflow and journal.count > 16384
    assert same_state(plain.snapshot(), recorded)
    after = recorded.snapshot()
    writes = NumericWrites(
        recorded,
        recorded.binding_generation,
        addresses[: journal.count].copy(),
        values[: journal.count].copy(),
    )
    rewind_arrays(recorded, before)
    recorded.replay_numeric_writes(writes)
    assert same_state(after, recorded)


def test_journal_retains_admitted_history_rows_after_their_values_shift_out():
    weights = emit(compile_spike())
    native = NativeExecutor(weights)
    layer, state = native.layers[0], native.state[0]
    absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
    row = int(absent[0])
    state["history"][row] = [1, -0.0, 2, 3]
    native.restore(native.snapshot())
    token = seed_tokens(HOME_BREW)[0]
    _, writes = native.capture_forward(token)
    assert writes is not None
    for _ in range(5):
        native.forward(token)
    assert not np.any(native.state[0]["history"][row].view(np.uint32))
    native.numeric_state_changed()
    native.forward(token)  # Full invalidation must retain previously admitted rows.
    assert row in native.convolutions[0]["active"]
    native.replay_numeric_writes(writes)
    assert np.any(native.state[0]["history"][row].view(np.uint32))
    assert not native.support_dirty
    rebuilt = NativeExecutor(weights)
    rebuilt.restore(native.snapshot())
    assert native.forward(token) == rebuilt.forward(token)
    assert same_state(rebuilt.snapshot(), native)

    # A pending arbitrary mutation must still scan, even if a journal follows.
    new_row = int(absent[1])
    native.state[0]["history"][new_row] = [3, 2, 1, -0.0]
    native.numeric_state_changed()
    native.replay_numeric_writes(writes)
    assert native.support_dirty
    rebuilt.restore(native.snapshot())
    assert native.forward(token) == rebuilt.forward(token)
    assert same_state(rebuilt.snapshot(), native)
    assert new_row in native.convolutions[0]["active"]
