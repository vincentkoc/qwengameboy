"""Expanded direct SM83 circuit through unmodified stock model forward passes."""

import time

import torch

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.weights import emit, free_run


def test_expanded_core_stock_hf_matches_emitted_executor():
    torch.set_num_threads(1)
    compiled = core.compile_core(pages=((0, "rom"), (0xC000, "ram")))
    program = bytes([0x31, 0x40, 0xC0, 0x3E, 0x81, 0xCB, 0x07, 0xF5, 0xAF, 0xF1, 0x76])
    model, _ = emit(compiled)
    start = time.perf_counter()
    actual, _ = free_run(model, core.seed(program), limit=300)
    seconds = time.perf_counter() - start
    assert compare(actual, oracle(program)) == 7
    executor = Executor(model)
    assert executor.run(core.seed(program), limit=300) == actual
    native = NativeExecutor(model)
    assert native.run(core.seed(program), limit=300) == actual
    journaled = NativeExecutor(model)
    for token in core.seed(program):
        nxt, writes = journaled.capture_forward(token)
        assert writes is not None
    for token in actual:
        assert nxt == token
        if token not in (1, 2):
            nxt, writes = journaled.capture_forward(token)
            assert writes is not None
    from qwengameboy.idle_cache import same_state

    assert same_state(native.snapshot(), journaled)
    assert native.position == journaled.position
    print({"stock_seconds": seconds, "instructions": 7, "tokens": len(actual)})
