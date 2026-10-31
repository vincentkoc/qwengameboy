"""Numerical edge checks of the generic C arithmetic, without any CPU model."""

import ctypes
import subprocess
from pathlib import Path

import numpy as np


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
