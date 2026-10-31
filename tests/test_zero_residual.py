"""Generic projection/residual transitions against the original dense operation."""

import ctypes
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from qwengameboy.native_backend import Matrix, fp, matrix


def test_projection_residual_zero_transitions_exceptional_bits_and_invalidation(tmp_path):
    source = tmp_path / "project_residual.c"
    source.write_text("""#include "tensor_kernel.c"
int project_residual(Matrix *m,const float *input,float *x,float *original,
                     int *safe,int *unchanged) {
    mat(m,input,NULL,NULL);
    int equal=1;
    for(int i=0;i<m->height;i++) {
        uint32_t before,after;memcpy(&before,&original[i],4);
        original[i]=bf(original[i]+m->cached[i]);memcpy(&after,&original[i],4);
        equal&=before==after;
    }
    *unchanged=residual(x,m,m->height,safe);return equal;
}
""")
    target = tmp_path / "project_residual.dylib"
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
    run = ctypes.CDLL(str(target)).project_residual
    integer = ctypes.POINTER(ctypes.c_int)
    run.argtypes = [ctypes.POINTER(Matrix)] + [ctypes.POINTER(ctypes.c_float)] * 3 + [integer] * 2
    for rows in ([], [1, 7, 14], list(range(17))):
        weights = SimpleNamespace(
            rows=np.array(rows, np.int32),
            cols=np.arange(len(rows), dtype=np.int32),
            values=np.ones(len(rows), np.float64),
            shape=(17, max(1, len(rows))),
        )
        bound = matrix(weights, track_nonzero=True)
        inputs = np.zeros(weights.shape[1], np.float32)
        safe, unchanged = ctypes.c_int(0), ctypes.c_int()
        x = original = None
        for step in range(28):
            if step % 7 == 0:
                x = np.nextafter(np.arange(17, dtype=np.float32), np.float32(np.inf))
                x[0] = -0.0
                original = x.copy()
                safe.value = 0
            inputs.fill(0)
            if step % 7 == 1:
                inputs[:] = -0.0
            elif step % 7 == 2:
                inputs[-1] = 2
            elif step % 7 == 4:
                inputs.view(np.uint32)[-1] = 0x7FC01234
            elif step % 7 == 5:
                inputs.view(np.uint32)[-1] = 0x7FC05678
            elif step % 7 == 6:
                inputs[-1] = -np.inf if step < 14 else np.inf
            if step in (7, 20):
                bound.valid = 0
            exact_equal = run(
                ctypes.byref(bound),
                fp(inputs),
                fp(x),
                fp(original),
                ctypes.byref(safe),
                ctypes.byref(unchanged),
            )
            assert exact_equal == unchanged.value
            assert np.array_equal(x.view(np.uint32), original.view(np.uint32))
            bits = x.view(np.uint32)
            assert bool(safe.value) == bool(
                np.all((bits & 0x7F800000) != 0x7F800000) and np.all(bits != 0x80000000)
            )
