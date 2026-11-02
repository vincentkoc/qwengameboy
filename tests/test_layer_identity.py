"""Derived identity reuse must preserve every recurrent bit across rewinds."""

import numpy as np

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


class Baseline(NativeExecutor):
    use_identity_layers = False


class Reused(NativeExecutor):
    use_identity_layers = True


def test_identity_reuse_matches_numpy_and_baseline_through_restore_and_numeric_rewind():
    weights = emit(compile_spike())
    numpy, plain, reused = Executor(weights), Baseline(weights), Reused(weights)
    prompt = seed_tokens(HOME_BREW) + [STEP]

    def advance(token):
        assert reused.forward(token) == plain.forward(token) == numpy.forward(token)
        assert reused.matches_numeric_state(plain.capture_numeric_state())
        assert reused.position == plain.position == numpy.position
        for a, b in zip(numpy.state, reused.state, strict=True):
            assert a["history"].tobytes() == b["history"].tobytes()
            for head in a["recurrent"]:
                assert a["recurrent"][head].tobytes() == b["recurrent"][head].tobytes()

    for i in range(len(prompt) + 128):
        advance(prompt[i] if i < len(prompt) else plain.next_token)
    assert sum(row.hits for row in reused.identities) > 0
    saved = plain.snapshot()
    for _ in range(16):
        advance(plain.next_token)
    for executor in (numpy, plain, reused):
        executor.restore(saved)
    assert not any(row.valid for row in reused.identities)
    for _ in range(32):
        advance(plain.next_token)

    # Mutate admitted generic numeric history, including the sign of zero.
    for executor in (numpy, plain, reused):
        layer, state = executor.layers[0], executor.state[0]
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        state["history"][absent[0]] = [1, -0.0, -2, 3]
        if executor is numpy:
            executor.restore(executor.snapshot())
        else:
            executor.numeric_state_changed()
    for _ in range(16):
        advance(plain.next_token)
