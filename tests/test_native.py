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
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for i in range(len(prompt) + 251):
        token = prompt[i] if i < len(prompt) else numpy.next_token
        assert native.forward(token) == numpy.forward(token)
    for a, b in zip(numpy.state, native.state):
        assert np.array_equal(a["history"], b["history"])
        for head in a["recurrent"]:
            assert np.array_equal(a["recurrent"][head], b["recurrent"][head])
    snapshot = native.snapshot()
    wanted = [native.forward(native.next_token) for _ in range(31)]
    native.restore(snapshot)
    assert [native.forward(native.next_token) for _ in range(31)] == wanted
