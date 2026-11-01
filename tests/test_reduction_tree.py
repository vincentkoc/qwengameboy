"""Exact RMS subtree reuse versus full recomputation across residual updates."""

import ctypes as c
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from qwengameboy.native_backend import Matrix, fp, matrix


class Reduction(c.Structure):
    _fields_ = [
        ("squares", c.POINTER(c.c_float)),
        ("values", c.POINTER(c.c_float)),
        ("leaves", c.POINTER(c.c_int)),
        ("dirty", c.POINTER(c.c_uint8)),
        ("ready", c.c_int),
        ("normalized_weights", c.POINTER(c.c_float)),
        ("normalized_full", c.c_int),
    ]


wrapper = """#include "tensor_kernel.c"
void start_reduction(Reduction *r,int n){reduction_build(r,1,0,n);}
int compare_norm_support(Reduction *r,Matrix *consumer,const float *x,float *weights,
                         float *y,float *expected,int n,int *valid,float *inverse) {
    float *scratch=calloc(n,sizeof(float));int raw_valid=0;float raw_inverse=0;
    norm(x,weights,expected,n,1e-6f,scratch,consumer,1,&raw_inverse,&raw_valid);
    norm_reduced(x,weights,y,n,1e-6f,scratch,consumer,1,inverse,valid,r);
    free(scratch);
    return memcmp(inverse,&raw_inverse,4) || memcmp(y,expected,n*4);
}
int compare_reduction(Reduction *r,Matrix *p,Matrix *consumer,const float *input,
                      float *x,float *original,float *weights,float *y,float *expected,
                      int n,int change,int *safe,int *valid,float *inverse) {
    if(change){
        mat(p,input,NULL,NULL);
        *valid&=residual_reduced(x,p,n,safe,r);
        int raw_safe=0;residual(original,p,n,&raw_safe);
    }
    float *scratch=calloc(n,sizeof(float));int raw_valid=0;float raw_inverse=0;
    norm(original,weights,expected,n,1e-6f,scratch,consumer,1,&raw_inverse,&raw_valid);
    norm_reduced(x,weights,y,n,1e-6f,scratch,consumer,1,inverse,valid,r);
    free(scratch);
    if(memcmp(x,original,n*4))return 1;
    if(memcmp(inverse,&raw_inverse,4))return 2;
    if(memcmp(y,expected,n*4))return 3;
    return 0;
}
"""


@pytest.mark.parametrize("n", [129, 3328, 7168])
def test_changed_residual_with_equal_inverse_and_equal_norm_reset_matches_raw(tmp_path, n):
    lib = reduction_library(tmp_path)
    run = lib.compare_reduction
    F, I = c.POINTER(c.c_float), c.POINTER(c.c_int)
    run.argtypes = (
        [c.POINTER(Reduction), c.POINTER(Matrix), c.POINTER(Matrix)]
        + [F] * 6
        + [c.c_int, c.c_int, I, I, F]
    )
    arrays = [
        np.zeros(n, np.float32),
        np.zeros(2 * n, np.float32),
        np.zeros(n, np.int32),
        np.zeros(2 * n, np.uint8),
    ]
    r = Reduction(
        fp(arrays[0]),
        fp(arrays[1]),
        arrays[2].ctypes.data_as(I),
        arrays[3].ctypes.data_as(c.POINTER(c.c_uint8)),
        0,
    )
    lib.start_reduction(c.byref(r), n)
    consumer_owner = SimpleNamespace(
        rows=np.arange(n, dtype=np.int32),
        cols=np.arange(n, dtype=np.int32),
        values=np.ones(n, np.float64),
        shape=(n, n),
    )
    projection_owner = SimpleNamespace(
        rows=np.array([0, n // 2], np.int32),
        cols=np.arange(2, dtype=np.int32),
        values=np.ones(2, np.float64),
        shape=(n, 2),
    )
    consumer, projection = matrix(consumer_owner), matrix(projection_owner, track_nonzero=True)
    x = np.ones(n, np.float32)
    x[-1] = 16384  # Small changed squares round to the same exact reduction.
    original = x.copy()
    weights = np.linspace(-0.5, 0.5, n, dtype=np.float32)
    y, expected = np.zeros(n, np.float32), np.zeros(n, np.float32)
    valid, safe, inverse = c.c_int(), c.c_int(), c.c_float()
    previous = None
    for step, values in enumerate(((0, 0), (-2, 0), (1, 0), (0, 1))):
        inputs = np.array(values, np.float32)
        assert (
            run(
                c.byref(r),
                c.byref(projection),
                c.byref(consumer),
                fp(inputs),
                fp(x),
                fp(original),
                fp(weights),
                fp(y),
                fp(expected),
                n,
                int(step != 0),
                c.byref(safe),
                c.byref(valid),
                c.byref(inverse),
            )
            == 0
        ), (n, step)
        bits = bytes(inverse)
        if 1 <= step <= 3:
            assert bits == previous
        previous = bits
    # Replace the entire input at a new physical forward with the same RMS.
    # Residual refresh did not observe these writes, so reuse must be invalid.
    x[0], x[1] = x[1], x[0]
    original[:] = x
    r.ready = valid.value = safe.value = 0
    lib.start_reduction(c.byref(r), n)
    inputs = np.zeros(2, np.float32)
    assert (
        run(
            c.byref(r),
            c.byref(projection),
            c.byref(consumer),
            fp(inputs),
            fp(x),
            fp(original),
            fp(weights),
            fp(y),
            fp(expected),
            n,
            0,
            c.byref(safe),
            c.byref(valid),
            c.byref(inverse),
        )
        == 0
    )
    assert bytes(inverse) == previous


def reduction_library(d):
    (d / "proof.c").write_text(wrapper)
    subprocess.run(
        [
            "cc",
            "-O3",
            "-ffp-contract=off",
            "-shared",
            "-fPIC",
            "-I",
            str(Path(__file__).parents[1] / "qwengameboy"),
            str(d / "proof.c"),
            "-lm",
            "-o",
            str(d / "proof.dylib"),
        ],
        check=True,
        capture_output=True,
    )
    lib = c.CDLL(str(d / "proof.dylib"))
    lib.start_reduction.argtypes = [c.POINTER(Reduction), c.c_int]
    return lib


def test_changed_residuals_retain_original_rms_tree_bits(tmp_path):
    lib = reduction_library(tmp_path)
    run = lib.compare_reduction
    F = c.POINTER(c.c_float)
    I = c.POINTER(c.c_int)
    run.argtypes = (
        [c.POINTER(Reduction), c.POINTER(Matrix), c.POINTER(Matrix)]
        + [F] * 6
        + [c.c_int, c.c_int, I, I, F]
    )
    rng = np.random.default_rng(32947)
    checked = 0
    for n in (1, 7, 8, 9, 15, 128, 129, 256, 3328, 3584, 7168):
        for rows in ([], sorted({i for i in (0, 7, 8, 127, 128, n - 1) if i < n})):
            a = [
                np.zeros(n, np.float32),
                np.zeros(n * 2, np.float32),
                np.zeros(n, np.int32),
                np.zeros(n * 2, np.uint8),
            ]
            r = Reduction(
                fp(a[0]),
                fp(a[1]),
                a[2].ctypes.data_as(I),
                a[3].ctypes.data_as(c.POINTER(c.c_uint8)),
                0,
            )
            lib.start_reduction(c.byref(r), n)
            projection_weights = SimpleNamespace(
                rows=np.array(rows, np.int32),
                cols=np.arange(len(rows), dtype=np.int32),
                values=np.ones(len(rows), np.float64),
                shape=(n, max(1, len(rows))),
            )
            p = matrix(projection_weights, track_nonzero=True)
            normalization_weights = SimpleNamespace(
                rows=np.arange(n, dtype=np.int32),
                cols=np.arange(n, dtype=np.int32),
                values=np.ones(n, np.float64),
                shape=(n, n),
            )
            consumer = matrix(normalization_weights)
            x = rng.normal(size=n).astype(np.float32)
            x[-1] = -0.0
            original = x.copy()
            weights = rng.normal(size=n).astype(np.float32)
            y = np.empty(n, np.float32)
            expected = np.empty(n, np.float32)
            inputs = np.zeros(max(1, len(rows)), np.float32)
            safe = c.c_int(0)
            valid = c.c_int(0)
            inverse = c.c_float()
            for step in range(33):
                if step and step % 8 == 0:
                    x[:] = rng.normal(size=n).astype(np.float32)
                    x[-1] = -0.0
                    original[:] = x
                    r.ready = 0
                    valid.value = safe.value = 0
                    lib.start_reduction(c.byref(r), n)
                inputs[:] = rng.normal(size=len(inputs)).astype(np.float32)
                if step % 8 == 1:
                    inputs[:] = 0
                elif step % 8 == 2:
                    inputs[:] = -0.0
                elif step % 8 == 4:
                    inputs.view(np.uint32)[-1] = 0x7FC01234
                elif step % 8 == 5:
                    inputs.view(np.uint32)[-1] = 0x7FC05678
                elif step % 8 == 6:
                    inputs[-1] = np.inf
                elif step % 8 == 7:
                    inputs[-1] = -np.inf
                if step in (13, 24):
                    p.valid = 0
                result = run(
                    c.byref(r),
                    c.byref(p),
                    c.byref(consumer),
                    fp(inputs),
                    fp(x),
                    fp(original),
                    fp(weights),
                    fp(y),
                    fp(expected),
                    n,
                    int(step != 0),
                    c.byref(safe),
                    c.byref(valid),
                    c.byref(inverse),
                )
                assert result == 0, (n, rows, step, result)
                checked += 1
    assert checked == 726


def test_full_normalized_reuse_preserves_partial_support_and_weight_changes(tmp_path):
    lib = reduction_library(tmp_path)
    run = lib.compare_norm_support
    F = c.POINTER(c.c_float)
    I = c.POINTER(c.c_int)
    run.argtypes = [c.POINTER(Reduction), c.POINTER(Matrix)] + [F] * 4 + [c.c_int, I, F]
    lib.qgb_profile.argtypes = [c.c_int]
    lib.qgb_profile(1)
    rng = np.random.default_rng(93814)
    checked = 0
    for n in (129, 3328, 7168):
        supports = ([], [0, n - 1], [0, 7, 8, 127, 128, n // 2, n - 1], list(range(n)))
        owners, consumers = [], []
        for cols in supports:
            owner = SimpleNamespace(
                rows=np.arange(len(cols), dtype=np.int32),
                cols=np.array(cols, np.int32),
                values=np.ones(len(cols), np.float64),
                shape=(n, n),
            )
            owners.append(owner)
            consumers.append(matrix(owner))
        for exceptional in (None, 0x80000000, 0x7F800000, 0x7FC01234):
            arrays = [
                np.zeros(n, np.float32),
                np.zeros(n * 2, np.float32),
                np.zeros(n, np.int32),
                np.zeros(n * 2, np.uint8),
            ]
            reduction = Reduction(
                fp(arrays[0]),
                fp(arrays[1]),
                arrays[2].ctypes.data_as(I),
                arrays[3].ctypes.data_as(c.POINTER(c.c_uint8)),
                0,
            )
            lib.start_reduction(c.byref(reduction), n)
            x = rng.normal(size=n).astype(np.float32)
            if exceptional is not None:
                x.view(np.uint32)[n // 2] = exceptional
            weights = [rng.normal(size=n).astype(np.float32) for _ in range(2)]
            weights.append(weights[0].copy())  # Equal bits, distinct pointers.
            y = rng.normal(size=n).astype(np.float32)
            expected = y.copy()
            valid, inverse = c.c_int(), c.c_float()
            for support, weight in (
                (3, 0),
                (3, 0),
                (1, 0),
                (0, 1),
                (1, 1),
                (2, 1),
                (3, 1),
                (3, 2),
                (2, 0),
                (3, 0),
            ):
                assert (
                    run(
                        c.byref(reduction),
                        c.byref(consumers[support]),
                        fp(x),
                        fp(weights[weight]),
                        fp(y),
                        fp(expected),
                        n,
                        c.byref(valid),
                        c.byref(inverse),
                    )
                    == 0
                )
                checked += 1
            # A fresh physical forward cannot reuse the preceding vector,
            # even when the coefficient pointer and output buffer are equal.
            reduction.ready = valid.value = 0
            lib.start_reduction(c.byref(reduction), n)
            x[:] = rng.normal(size=n).astype(np.float32)
            assert (
                run(
                    c.byref(reduction),
                    c.byref(consumers[3]),
                    fp(x),
                    fp(weights[0]),
                    fp(y),
                    fp(expected),
                    n,
                    c.byref(valid),
                    c.byref(inverse),
                )
                == 0
            )
            checked += 1
    assert checked == 132
    totals = (c.c_uint64 * 9)()
    lib.qgb_profile_totals.argtypes = [c.POINTER(c.c_uint64)]
    lib.qgb_profile_totals(totals)
    # Counterfactual and optimized paths each receive every request, including
    # complete-output hits. Keep profiling comparable with the original path.
    assert totals[7] + totals[8] == checked * 2
    lib.qgb_profile(0)
