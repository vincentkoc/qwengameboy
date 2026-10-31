import numpy as np

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


def test_native_actual_tensors_match_numpy_tokens_and_cache():
    weights = emit(compile_spike())
    numpy = Executor(weights)
    native = NativeExecutor(weights)
    native.profile_start()
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for i in range(len(prompt) + 251):
        token = prompt[i] if i < len(prompt) else numpy.next_token
        assert native.forward(token) == numpy.forward(token)
    profile = native.profile_stop()
    assert profile["forward_calls"] == len(prompt) + 251
    assert 0 < profile["convolution_seconds"] < profile["forward_seconds"]
    assert sum(m["calls"] for m in profile["matrices"]) > 0
    assert 0 < profile["convolution_cache_hits"] < profile["convolution_windows"]
    for a, b in zip(numpy.state, native.state):
        assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
        for head in a["recurrent"]:
            assert np.array_equal(
                a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
            )
    snapshot = native.snapshot()
    wanted = [native.forward(native.next_token) for _ in range(31)]
    native.restore(snapshot)
    assert [native.forward(native.next_token) for _ in range(31)] == wanted


def test_pruned_convolution_restores_unprojected_history_including_signed_zero():
    weights = emit(compile_spike())
    numpy, native = Executor(weights), NativeExecutor(weights)
    for executor in (numpy, native):
        for layer, state in zip(executor.layers, executor.state):
            absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
            row = int(absent[0])
            state["history"][row] = [1, -0.0, -2, 3]
            state["history"][int(absent[1])] = -0.0
            layer["conv"][row] = [0.5, -0.25, 0.75, 1]
    native.restore(native.snapshot())  # Rebuild support from restored history.
    for token in seed_tokens(HOME_BREW)[:8]:
        assert native.forward(token) == numpy.forward(token)
        for a, b in zip(numpy.state, native.state):
            assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
