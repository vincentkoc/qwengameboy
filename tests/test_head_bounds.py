import ctypes as c
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from qwengameboy.native_backend import HeadBounds, Matrix, fp, head_bounds, matrix


@pytest.fixture(scope="module")
def choose(tmp_path_factory):
    work = tmp_path_factory.mktemp("head-bounds")
    source = work / "head.c"
    source.write_text("""#include "tensor_kernel.c"
int choose(Matrix *m,HeadBounds *b,const float *inputs,int count,int *actual,int *original) {
    int optimized=0;
    double *s=calloc(m->height,sizeof(double));
    for(int step=0;step<count;step++) {
        const float *x=inputs+step*m->width;
        int used=bounded_head(m,b,x,&actual[step]);optimized+=used;
        memset(s,0,m->height*sizeof(double));
        for(int i=0;i<m->n;i++)if(x[m->cols[i]]!=0.0f)
            s[m->rows[i]]+=m->values[i]*(double)x[m->cols[i]];
        int best=0;float maximum=bf((float)s[0]),runner=-INFINITY;
        for(int i=0;i<m->height;i++) {
            float value=bf((float)s[i]);
            if(!isfinite(value)){best=-1;break;}
            if(value>maximum){runner=fmaxf(runner,maximum);maximum=value;best=i;}
            else if(i!=best)runner=fmaxf(runner,value);
        }
        if(best>=0 && maximum<=runner)best=-1;
        original[step]=best;
        if(!used)actual[step]=best; /* Original fallback, not a bounded claim. */
    }
    free(s);return optimized;
}
""")
    target = work / "head.dylib"
    subprocess.run(
        [
            "cc",
            "-O3",
            "-ffp-contract=off",
            "-shared",
            "-fPIC",
            "-I",
            str(Path(__file__).parents[1] / "qwengameboy"),
            str(source),
            "-lm",
            "-o",
            str(target),
        ],
        check=True,
        capture_output=True,
    )
    function = c.CDLL(str(target)).choose
    function.argtypes = [
        c.POINTER(Matrix),
        c.POINTER(HeadBounds),
        c.POINTER(c.c_float),
        c.c_int,
        c.POINTER(c.c_int32),
        c.POINTER(c.c_int32),
    ]

    def run(sparse, inputs):
        bound = matrix(sparse)
        intervals = head_bounds(sparse)
        inputs = np.ascontiguousarray(inputs, dtype=np.float32)
        assert inputs.ndim == 2 and inputs.shape[1] == sparse.shape[1]
        actual = np.empty(len(inputs), np.int32)
        original = np.empty_like(actual)
        count = function(
            c.byref(bound),
            c.byref(intervals),
            fp(inputs),
            len(inputs),
            actual.ctypes.data_as(c.POINTER(c.c_int32)),
            original.ctypes.data_as(c.POINTER(c.c_int32)),
        )
        assert np.array_equal(actual, original)
        return actual, count, intervals

    return run


def sparse(dense, *, rng=None):
    rows, cols = np.nonzero(dense)
    if rng is not None:
        order = rng.permutation(len(rows))
        rows, cols = rows[order], cols[order]
    return SimpleNamespace(rows=rows, cols=cols, values=dense[rows, cols], shape=dense.shape)


@pytest.mark.parametrize("columns", [1, 3, 14, 32])
def test_bounds_match_all_ordered_coo_scores_with_cancellation_and_changing_inputs(choose, columns):
    rng = np.random.default_rng(1381 + columns)
    coefficients = rng.standard_normal((1097, columns))
    coefficients[rng.random(coefficients.shape) < 0.3] = 0
    # Very different term magnitudes, arbitrary COO order and near cancellation
    # exercise bounds without changing the original leaf accumulation order.
    coefficients *= 2.0 ** rng.integers(-50, 50, coefficients.shape)
    inputs = rng.standard_normal((256, columns)).astype(np.float32)
    inputs[0] = 0
    inputs[1] = -0.0
    inputs[2, 0] = np.nextafter(np.float32(0), np.float32(1))
    actual, optimized, plan = choose(sparse(coefficients, rng=rng), inputs)
    assert optimized == len(inputs) and plan.columns == columns
    assert actual[0] == actual[1] == -1  # A tie is never silently accepted.


def test_every_bf16_input_and_nonfinite_or_huge_fallback(choose):
    coefficients = np.linspace(-2, 2, 1025, dtype=np.float64)[:, None]
    inputs = (np.arange(65536, dtype=np.uint32) << 16).view(np.float32)[:, None]
    actual, optimized, _ = choose(sparse(coefficients), inputs)
    assert 0 < optimized < len(inputs)
    assert actual[0] == actual[32768] == -1
    assert actual[0x7F80] == actual[0xFF80] == -1


def test_late_winner_ties_and_empty_rows_are_preserved(choose):
    dense = np.zeros((1097, 3), np.float64)
    dense[:, 0] = -2
    dense[-1, 0] = 3
    dense[-2, 1] = 3
    dense[-3, 2] = 8
    actual, count, _ = choose(sparse(dense), [[1, 0, 0], [1, 1, 0], [0, 0, 0], [1, 0, 1]])
    assert count == 4
    assert actual.tolist() == [1096, 1096, -1, 1094]
    dense[-2, 0] = 3
    actual, _, _ = choose(sparse(dense), [[1, 0, 0]])
    assert actual.tolist() == [-1]


def test_cancellation_order_and_bf16_rounding_boundary_ties(choose):
    rng = np.random.default_rng(12488)
    dense = np.tile([1e16, -1e16, 1.00390625], (1097, 1))
    dense[1::3, 2] = np.nextafter(dense[1::3, 2], np.inf)
    dense[2::3, 2] = np.nextafter(dense[2::3, 2], -np.inf)
    # The COO permutation gives rows different cancellation orders. Bounds
    # cover those errors; the selected leaf still sums in its exact old order.
    inputs = np.array([[1, 1, 1], [0, 0, 1], [0, 0, -1], [1, 1, 0]], np.float32)
    _, count, _ = choose(sparse(dense, rng=rng), inputs)
    assert count == len(inputs)


def test_admission_declines_nonfinite_duplicate_and_wide_coefficients(choose):
    for value in (np.nan, np.inf, -np.inf):
        dense = np.ones((1024, 1), np.float64)
        dense[-1] = value
        actual, count, plan = choose(sparse(dense), [[1], [0]])
        assert not plan.columns and count == 0
        assert actual.tolist() == [-1, -1]
    repeated = SimpleNamespace(
        rows=np.array([0, 0]), cols=np.array([0, 0]), values=np.array([2.0, -1.0]), shape=(1024, 1)
    )
    _, count, plan = choose(repeated, [[1], [-1]])
    assert not plan.columns and count == 0
    _, count, plan = choose(sparse(np.ones((1024, 33))), np.ones((1, 33)))
    assert not plan.columns and count == 0


def test_full_forward_switches_between_bounded_selection_and_original_fallback():
    from qwengameboy.native_backend import Model, library

    # No CPU graph: literal numeric tensors isolate the actual forward gate,
    # its RMS normalization and the original finite/unique-winner rejection.
    vocab, hidden = 1097, 3
    embedding = np.zeros((vocab, hidden), np.float32)
    norm = np.zeros(hidden, np.float32)
    coefficients = np.zeros((vocab, hidden), np.float64)
    coefficients[:, 0] = 1
    coefficients[0, 0], coefficients[-1, 0] = -3, 3
    weights = sparse(coefficients)
    bound = matrix(weights)
    intervals = head_bounds(weights)
    model = Model(
        hidden=hidden,
        nk=1,
        nv=1,
        layers=0,
        vocab=vocab,
        eps=1e-6,
        embedding=fp(embedding),
        norm=fp(norm),
        head=bound,
        head_bounds=c.pointer(intervals),
    )
    kernel = library()
    for value, expected in (
        (1.0, vocab - 1),
        (-1.0, 0),
        (0.0, -1),
        (-0.0, -1),
        (np.inf, -1),
        (np.nan, -1),
        (np.finfo(np.float32).max, -1),
    ):
        embedding[0, 0] = value
        model.head_bounds = None
        model.head.valid = 0
        baseline = kernel.qgb_forward(c.byref(model), 0)
        model.head_bounds = c.pointer(intervals)
        assert kernel.qgb_forward(c.byref(model), 0) == baseline == expected
