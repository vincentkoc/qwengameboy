"""Reusable reduction scratch must never retain a numeric execution result."""

import ctypes as c

import numpy as np

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.idle_cache import same_state
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


def test_owned_workspace_discards_poisoned_results_and_survives_journal_and_rebind(monkeypatch):
    weights = emit(compile_spike())
    monkeypatch.setattr(NativeExecutor, "use_reduction_workspace", False)
    original = NativeExecutor(weights)
    original.use_reduction_workspace = False
    monkeypatch.setattr(NativeExecutor, "use_reduction_workspace", True)
    retained = NativeExecutor(weights)
    assert not original.model.reduction_workspace
    assert retained.model.reduction_workspace
    hidden = retained.model.hidden
    np.ctypeslib.as_array(retained.reduction_workspace.leaves, shape=(hidden,)).fill(-1)
    prompt = seed_tokens(HOME_BREW) + [STEP]

    def advance(token):
        workspace = retained.reduction_workspace
        spans = []
        for pointer, size in ((workspace.squares, hidden), (workspace.values, hidden * 2)):
            array = np.ctypeslib.as_array(pointer, shape=(size,))
            array.view(np.uint32).fill(0x7FC12345)
            spans.append((array.ctypes.data, array.ctypes.data + array.nbytes))
        dirty = np.ctypeslib.as_array(workspace.dirty, shape=(hidden * 2,))
        dirty.fill(0)  # Every used node must be dirtied before its value is read.
        assert retained.capture_forward(token)[0] == original.forward(token)
        assert retained.reduction_workspace.initialized == 1
        assert same_state(original.snapshot(), retained)
        writes = retained.journal_buffer[0][: retained.journal_buffer[2].count]
        assert not any(np.any((writes >= low) & (writes < high)) for low, high in spans)

    for i in range(len(prompt) + 32):
        advance(prompt[i] if i < len(prompt) else original.next_token)
        if i == len(prompt) + 8:
            saved = retained.snapshot()
            old_address = c.addressof(retained.reduction_workspace)
    for executor in (original, retained):
        executor.restore(saved)
    assert c.addressof(retained.reduction_workspace) != old_address
    assert retained.reduction_workspace.initialized == 0
    for _ in range(16):
        advance(original.next_token)
