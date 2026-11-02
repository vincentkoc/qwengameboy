"""Independent row lanes must preserve all tensor state, including rewinds."""

import ctypes as c
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from qwengameboy import native_backend
from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.native_backend import Matrix, NativeExecutor, fp, matrix
from qwengameboy.numpy_backend import Executor, bf16
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


class Batched(NativeExecutor):
    use_row_batches = True


@pytest.fixture(scope="module")
def projection_library(tmp_path_factory):
    directory = tmp_path_factory.mktemp("row-batch-kernel")
    wrapper = directory / "wrapper.c"
    wrapper.write_text(
        '#include "tensor_kernel.c"\n'
        "void project(Matrix *m,const float *x,float *out){mat(m,x,out,NULL);}\n"
    )
    target = directory / "projection.so"
    subprocess.run(
        [
            "cc",
            "-O3",
            "-ffp-contract=off",
            "-shared",
            "-fPIC",
            "-I",
            str(Path(native_backend.__file__).parent),
            str(wrapper),
            "-lm",
            "-o",
            str(target),
        ],
        check=True,
        capture_output=True,
    )
    library = c.CDLL(str(target))
    library.project.argtypes = [c.POINTER(Matrix), c.POINTER(c.c_float), c.POINTER(c.c_float)]
    library.project.restype = None
    return library


@pytest.mark.parametrize("ordered", [False, True])
def test_batched_duplicate_columns_cancellation_zero_and_partial_updates(
    projection_library, ordered
):
    rng = np.random.default_rng(7731)
    sequence = np.resize(np.array([0, 2, 0, 5, 1], np.int32), 33)
    rows = np.repeat(np.arange(19, dtype=np.int32), len(sequence))
    columns = np.tile(sequence, 19)
    columns[-33:] = np.resize(np.array([3, 1, 3], np.int32), 33)
    values = rng.choice(np.array([-(2.0**40), -(2.0**-20), -1, 1, 2.0**-20, 2.0**40]), len(rows))
    owners = [
        SimpleNamespace(rows=rows.copy(), cols=columns.copy(), values=values.copy(), shape=(67, 7))
        for _ in range(2)
    ]
    plain, batched = [
        matrix(owner, track_nonzero=True, ordered_rows=ordered, grouped_rows=bool(index))
        for index, owner in enumerate(owners)
    ]
    cases = [np.zeros(7, np.float32), np.array([-0.0, 1, -1, 2, 3, 4, 5], np.float32)]
    cases += [rng.integers(-32, 33, 7).astype(np.float32) / 1024 for _ in range(8)]
    cases += [
        np.full(7, np.finfo(np.float32).max),
        np.full(7, np.nextafter(np.float32(0), np.float32(1))),
        np.full(7, np.float32(np.inf)),
        np.full(7, np.float32(np.nan)),
    ]
    cases += [cases[0], cases[1], cases[1]]
    for inputs in cases:
        expected = np.zeros(67, np.float64)
        with np.errstate(over="ignore", invalid="ignore"):
            for row, column, coefficient in zip(rows, columns, values, strict=True):
                if inputs[column] != 0:
                    expected[row] += coefficient * float(inputs[column])
            expected = bf16(expected)
        outputs = [np.empty(67, np.float32) for _ in range(2)]
        for native, output in zip((plain, batched), outputs, strict=True):
            projection_library.project(c.byref(native), fp(inputs), fp(output))
            assert output.tobytes() == expected.tobytes()
            assert native.nonzero_rows == np.count_nonzero(expected)
        assert plain.changed_rows == batched.changed_rows
    assert batched.batches.contents.calls > 0


def test_row_batches_match_numpy_and_original_through_restore_and_numeric_rewind():
    weights = emit(compile_spike())
    numpy, plain, batched = Executor(weights), NativeExecutor(weights), Batched(weights)
    prompt = seed_tokens(HOME_BREW) + [STEP]

    def advance(token):
        assert batched.forward(token) == plain.forward(token) == numpy.forward(token)
        assert batched.matches_numeric_state(plain.capture_numeric_state())
        assert batched.position == plain.position == numpy.position
        for a, b in zip(numpy.state, batched.state, strict=True):
            assert a["history"].tobytes() == b["history"].tobytes()
            for head in a["recurrent"]:
                assert a["recurrent"][head].tobytes() == b["recurrent"][head].tobytes()

    for i in range(len(prompt) + 128):
        advance(prompt[i] if i < len(prompt) else plain.next_token)
    assert (
        sum(
            matrix.native_batches[0].calls
            for layer in batched.layers
            for matrix in layer["maps"].values()
            if matrix.native_batches is not None
        )
        > 0
    )
    saved = plain.snapshot()
    for _ in range(16):
        advance(plain.next_token)
    for executor in (numpy, plain, batched):
        executor.restore(saved)
    for _ in range(32):
        advance(plain.next_token)
    for executor in (numpy, plain, batched):
        layer, state = executor.layers[0], executor.state[0]
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        state["history"][absent[0]] = [1, -0.0, -2, 3]
        if executor is numpy:
            executor.restore(executor.snapshot())
        else:
            executor.numeric_state_changed()
    for _ in range(16):
        advance(plain.next_token)
