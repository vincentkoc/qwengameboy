"""Numerical edge checks of the generic C arithmetic, without any CPU model."""

import ctypes
import subprocess
from pathlib import Path

import numpy as np
import pytest


def assert_arithmetic_result_bits(actual, expected):
    # Equivalent x86/GCC expression layouts can choose different NaN operands.
    # Every non-NaN bit, including infinity and signed zero, must still agree.
    assert np.array_equal(np.isnan(actual), np.isnan(expected))
    finite_or_infinite = ~np.isnan(expected)
    assert np.array_equal(
        actual.view(np.uint32)[finite_or_infinite],
        expected.view(np.uint32)[finite_or_infinite],
    )


def test_sparse_residual_preserves_rounding_and_exceptional_bits(tmp_path):
    from types import SimpleNamespace

    from qwengameboy.native_backend import Matrix, fp, matrix

    source = tmp_path / "residual.c"
    source.write_text("""#include "tensor_kernel.c"
int residuals(float *x,float *original,Matrix *m,int *safe,int *unchanged) {
    int equal=1;
    for(int i=0;i<m->height;i++) {
        uint32_t before,after;memcpy(&before,&original[i],4);
        original[i]=bf(original[i]+m->cached[i]);memcpy(&after,&original[i],4);
        equal&=before==after;
    }
    *unchanged=residual(x,m,m->height,safe);return equal;
}
""")
    library = tmp_path / "residual.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    function = ctypes.CDLL(str(library)).residuals
    integer = ctypes.POINTER(ctypes.c_int)
    function.argtypes = [ctypes.POINTER(ctypes.c_float)] * 2 + [
        ctypes.POINTER(Matrix),
        integer,
        integer,
    ]
    rng = np.random.default_rng(71286)
    for rows in ([], [7, 1, 7, 14], list(range(17))):
        sparse = SimpleNamespace(
            rows=np.array(rows, np.int32),
            cols=np.zeros(len(rows), np.int32),
            values=np.ones(len(rows), np.float64),
            shape=(17, 1),
        )
        bound = matrix(sparse)
        delta = sparse.native_cache[2]
        x = rng.standard_normal(17).astype(np.float32)  # Initially unrounded.
        x[0] = -0.0
        original, safe, unchanged = x.copy(), ctypes.c_int(0), ctypes.c_int()
        for step in range(32):
            delta.fill(0)
            if rows:
                delta[rows] = rng.standard_normal(len(rows))
                if step == 3:
                    delta[rows[0]] = np.inf
                if step == 7:
                    delta[rows[0]] = np.nan
            actual_equal = function(
                fp(x),
                fp(original),
                ctypes.byref(bound),
                ctypes.byref(safe),
                ctypes.byref(unchanged),
            )
            assert actual_equal == unchanged.value
            assert np.array_equal(x.view(np.uint32), original.view(np.uint32))
            bits = x.view(np.uint32)
            assert bool(safe.value) == bool(
                np.all((bits & 0x7F800000) != 0x7F800000) and np.all(bits != 0x80000000)
            )


def test_selected_normalization_preserves_full_reduction_and_output_bits(tmp_path):
    source = tmp_path / "normalization.c"
    source.write_text("""#include "tensor_kernel.c"
void norms(const float *x,const float *w,float *selected,float *original,
           int n,int32_t *used,int count) {
    float *scratch=calloc(n,sizeof(float));
    Matrix consumers[2]={{0},{0}};
    consumers[0].used=used;consumers[0].nused=count;
    consumers[1].used=used;consumers[1].nused=count;
    float inverse=0;int valid=0;
    norm(x,w,selected,n,1e-6f,scratch,consumers,2,&inverse,&valid);
    norm(x,w,selected,n,1e-6f,scratch,consumers,2,&inverse,&valid);
    for(int i=0;i<n;i++)scratch[i]=x[i]*x[i];
    float inv=1.0f/sqrtf(sum(scratch,n)/(float)n+1e-6f);
    for(int i=0;i<n;i++)original[i]=bf((x[i]*inv)*(1.0f+w[i]));
    free(scratch);
}
""")
    library = tmp_path / "normalization.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    fn = ctypes.CDLL(str(library)).norms
    pointer = ctypes.POINTER(ctypes.c_float)
    integer = ctypes.POINTER(ctypes.c_int32)
    fn.argtypes = [pointer, pointer, pointer, pointer, ctypes.c_int, integer, ctypes.c_int]
    rng = np.random.default_rng(743)
    for n in (7, 17, 128, 256, 1024):
        x = rng.standard_normal(n).astype(np.float32)
        w = rng.standard_normal(n).astype(np.float32)
        x[:2], w[:2] = [0.0, -0.0], [-1.0, 0.0]
        for indices in (np.array([0, 1, n - 1], np.int32), np.arange(n, dtype=np.int32)):
            for unused in (1.0, 1e30, np.inf, np.nan):
                # This input is omitted from the selected-output set, but must
                # still affect the global normalization reduction.
                x[n // 2] = unused
                actual, expected = np.zeros(n, np.float32), np.zeros(n, np.float32)
                fn(
                    *(a.ctypes.data_as(pointer) for a in (x, w, actual, expected)),
                    n,
                    indices.ctypes.data_as(integer),
                    len(indices),
                )
                assert np.array_equal(
                    actual.view(np.uint32)[indices], expected.view(np.uint32)[indices]
                )


def test_silu_fast_regions_are_bit_exact_to_original_float32_expression(tmp_path):
    source = tmp_path / "activation.c"
    source.write_text("""#include "tensor_kernel.c"
void activation(const float *x,float *fast,float *original,int n) {
    for(int i=0;i<n;i++) {
        fast[i]=silu(x[i]);original[i]=x[i]/(1.0f+expf(-x[i]));
    }
}
""")
    library = tmp_path / "activation.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    function = ctypes.CDLL(str(library)).activation
    pointer = ctypes.POINTER(ctypes.c_float)
    function.argtypes = [pointer, pointer, pointer, ctypes.c_int]
    values = np.array(
        [
            -np.inf,
            -np.finfo(np.float32).max,
            -105,
            -104,
            -103.99,
            -90,
            -88,
            -18,
            -0.0,
            0,
            17.99,
            18,
            18.01,
            104,
            np.finfo(np.float32).max,
            np.inf,
            np.nan,
        ],
        np.float32,
    )
    # Include every bf16 value in both saturation regions, including subnormals.
    all_bf16 = (np.arange(65536, dtype=np.uint32) << 16).view(np.float32)
    values = np.concatenate((values, all_bf16))
    fast, original = np.empty_like(values), np.empty_like(values)
    function(*(a.ctypes.data_as(pointer) for a in (values, fast, original)), len(values))
    assert np.array_equal(fast.view(np.uint32), original.view(np.uint32))


@pytest.mark.parametrize("ordered_rows", [False, True])
def test_affected_matrix_rows_preserve_original_coo_sum_bits(tmp_path, ordered_rows):
    from types import SimpleNamespace

    from qwengameboy.native_backend import Matrix, fp, matrix

    source = tmp_path / "matrix.c"
    source.write_text("""#include "tensor_kernel.c"
void products(Matrix *m,const float *x,float *incremental,float *original) {
    double *s=calloc(m->height,sizeof(double));
    mat(m,x,incremental,s);
    for(int i=0;i<m->n;i++)if(x[m->cols[i]]!=0.0f)
        s[m->rows[i]]+=m->values[i]*(double)x[m->cols[i]];
    for(int i=0;i<m->height;i++)original[i]=bf((float)s[i]);
    free(s);
}
""")
    library = tmp_path / "matrix.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    function = ctypes.CDLL(str(library)).products
    pointer = ctypes.POINTER(ctypes.c_float)
    function.argtypes = [ctypes.POINTER(Matrix), pointer, pointer, pointer]
    rng = np.random.default_rng(8462)
    # Unsorted/duplicate coordinates and cancellation-sensitive contributions
    # ensure sorting by row cannot reorder a row's floating-point additions.
    rows = np.r_[rng.integers(0, 17, 640), [2, 2, 2]].astype(np.int32)
    cols = np.r_[rng.integers(0, 23, 640), [1, 2, 3]].astype(np.int32)
    values = np.r_[rng.normal(size=640), [1e20, 1, -1e20]].astype(np.float64)
    sparse = SimpleNamespace(rows=rows, cols=cols, values=values, shape=(18, 24))
    bound = matrix(sparse, ordered_rows=ordered_rows)
    assert bool(bound.ordered_cols) == ordered_rows
    x = np.full(24, np.nan, np.float32)  # First-call NaNs must not hit an uninitialized cache.
    incremental, original = (np.empty(18, np.float32) for _ in range(2))
    edges = np.array([0, -0.0, np.inf, -np.inf, np.nan, 1, -2, 1e-30], np.float32)
    previous_input = previous_result = None
    for step in range(260):
        if step == 1:
            x[:] = 1
        elif step < 80 and step % 5:
            x[int(rng.integers(0, 24))] = rng.standard_normal()
        elif step >= 80 and step % 5:
            column = int(rng.integers(0, 24))
            x[column] = edges[int(rng.integers(0, len(edges)))]
        function(ctypes.byref(bound), fp(x), fp(incremental), fp(original))
        assert_arithmetic_result_bits(incremental, original)
        if previous_input is not None and np.array_equal(x.view(np.uint32), previous_input):
            assert np.array_equal(incremental.view(np.uint32), previous_result), step
        previous_input, previous_result = (
            x.view(np.uint32).copy(),
            incremental.view(np.uint32).copy(),
        )
    assert bound.valid and not np.any(np.ctypeslib.as_array(bound.dirty, shape=(bound.height,)))


def test_shared_prefix_projection_preserves_original_coo_sum_bits(tmp_path):
    from types import SimpleNamespace

    from qwengameboy.native_backend import Matrix, Prefix, fp, matrix, prefix_matrix

    source = tmp_path / "prefix.c"
    source.write_text("""#include "tensor_kernel.c"
void products(Matrix *m,Prefix *p,const float *x,float *actual,float *original) {
    double *s=calloc(m->height,sizeof(double));
    prefix_mat(m,p,x);memcpy(actual,m->cached,m->height*sizeof(float));
    for(int i=0;i<m->n;i++)if(x[m->cols[i]]!=0.0f)
        s[m->rows[i]]+=m->values[i]*(double)x[m->cols[i]];
    for(int i=0;i<m->height;i++)original[i]=bf((float)s[i]);
    free(s);
}
""")
    library = tmp_path / "prefix.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    function = ctypes.CDLL(str(library)).products
    pointer = ctypes.POINTER(ctypes.c_float)
    function.argtypes = [ctypes.POINTER(Matrix), ctypes.POINTER(Prefix), pointer, pointer, pointer]
    # Interleaved COO rows retain a cancellation-sensitive prefix, repeated
    # columns and distinct tails. The final row has no coefficients.
    terms = [(1, 1e20), (2, 1.0), (1, -1e20), (3, -0.0), (4, 0.5)]
    rows, cols, values = [], [], []
    for column, weight in terms:
        for row in range(16):
            rows.append(row)
            cols.append(column)
            values.append(weight)
    for row in range(16):
        rows.append(row)
        cols.append(5 + row % 3)
        values.append(row / 16 - 0.5)
    sparse = SimpleNamespace(
        rows=np.array(rows, np.int32),
        cols=np.array(cols, np.int32),
        values=np.array(values, np.float64),
        shape=(17, 9),
    )
    bound = matrix(sparse)
    prefix = prefix_matrix(sparse)
    assert prefix.count == 22 and prefix.count < bound.n
    x = np.full(9, np.nan, np.float32)
    actual, original = np.empty(17, np.float32), np.empty(17, np.float32)
    edges = np.array([0, -0.0, np.inf, -np.inf, np.nan, 1, -2, 1e-30], np.float32)
    rng = np.random.default_rng(831740)
    for step in range(180):
        if step % 17 == 1:
            x[:] = 1
        elif step % 5:
            x[int(rng.integers(0, 9))] = rng.choice(edges)
        if step == 79:
            bound.valid = 0  # Numeric replay/restore discards derived head sums.
            sparse.native_prefix[3][1:] = np.nan
        function(ctypes.byref(bound), ctypes.byref(prefix), fp(x), fp(actual), fp(original))
        assert np.array_equal(actual.view(np.uint32), original.view(np.uint32)), step


def test_delta_decay_cache_preserves_exceptional_bits_and_operand_changes(tmp_path):
    from qwengameboy.native_backend import Decay, fp

    source = tmp_path / "decay.c"
    source.write_text("""#include "tensor_kernel.c"
void decays(Decay *cache,float *a,float *logs,float *actual,float *expected,int n) {
    for(int i=0;i<n;i++) {
        actual[i]=delta_decay(cache,a[i],logs[i]);
        float soft=fmaxf(a[i],0.0f)+log1pf(expf(-fabsf(a[i])));
        expected[i]=expf(-expf(logs[i])*soft);
    }
}
""")
    library = tmp_path / "decay.dylib"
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
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    function = ctypes.CDLL(str(library)).decays
    function.argtypes = (
        [ctypes.POINTER(Decay)] + [ctypes.POINTER(ctypes.c_float)] * 4 + [ctypes.c_int]
    )
    edge = np.array(
        [0, 0x80000000, 0x7F800000, 0xFF800000, 0x7FC01234, 0x7FC05678], np.uint32
    ).view(np.float32)
    rng = np.random.default_rng(91471)
    for a in (*edge, *rng.standard_normal(40).astype(np.float32)):
        for log in (*edge, np.float32(-100), np.float32(1)):
            # Exercise hits, independent changes to either operand and returns.
            aa = np.array([a, a, a, 1, 1, a, a], np.float32)
            logs = np.array([log, log, 0, 0, log, log, log], np.float32)
            actual, expected = np.empty(7, np.float32), np.empty(7, np.float32)
            cache = Decay()
            function(ctypes.byref(cache), fp(aa), fp(logs), fp(actual), fp(expected), 7)
            assert_arithmetic_result_bits(actual, expected)
            # Repeated inputs must preserve even this executable's chosen NaN bits.
            assert actual.view(np.uint32)[0] == actual.view(np.uint32)[1]
            assert actual.view(np.uint32)[5] == actual.view(np.uint32)[6]
