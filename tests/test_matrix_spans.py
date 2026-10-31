"""Exact projection-cache behavior across contiguous spans and sparse holes."""

import ctypes
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from qwengameboy.native_backend import Matrix, fp, matrix


@pytest.mark.parametrize("layout", ["one", "two", "fragmented", "tiny", "empty"])
def test_bulk_span_hits_preserve_original_column_scan_bits_and_invalidation(tmp_path, layout):
    source = tmp_path / "project.c"
    source.write_text("""#include "tensor_kernel.c"
void project(Matrix *m,const float *x,float *y){mat(m,x,y,NULL);}
""")
    library = tmp_path / "project.dylib"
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
    project = ctypes.CDLL(str(library)).project
    project.argtypes = [ctypes.POINTER(Matrix)] + [ctypes.POINTER(ctypes.c_float)] * 2
    columns = {
        "one": list(range(16, 80)),
        "two": list(range(16, 32)) + list(range(80, 112)),
        "fragmented": list(range(0, 128, 2)),
        "tiny": list(range(4, 12)),
        "empty": [],
    }[layout]
    originals, bound = [], []
    for _ in range(2):
        sparse = SimpleNamespace(
            rows=np.repeat(np.arange(3, dtype=np.int32), len(columns)),
            cols=np.tile(np.array(columns, np.int32), 3),
            values=np.repeat(np.array([0.5, -1.0, 2.0]), len(columns)),
            shape=(3, 128),
        )
        originals.append(sparse)
        bound.append(matrix(sparse))
    assert bool(bound[0].run_count) == (layout in ("one", "two"))
    bound[1].run_count = 0  # Same coefficients/cache; force original scalar scan.
    rng = np.random.default_rng(7020)
    x = np.full(128, np.nan, np.float32)  # Initial sentinels cannot hit an invalid cache.
    outputs = [np.zeros(3, np.float32) for _ in bound]
    for step in range(24):
        if step == 1:
            x[:] = rng.standard_normal(128)
        if step == 2:
            x[127] = -999  # A hole must not invalidate a cached projection.
        if columns:
            location = columns[0] if step < 10 else columns[-1]
            if step in (4, 10):
                x[location] = -0.0
            if step in (6, 12):
                x[location] = 0.0
            if step in (8, 14):
                x.view(np.uint32)[location] = 0x7FC01234
            if step == 16:
                x.view(np.uint32)[location] = 0x7FC05678
        if step == 20:
            for m in bound:
                m.valid = 0
        for m, y in zip(bound, outputs):
            y.fill(777)
            project(ctypes.byref(m), fp(x), fp(y))
        assert np.array_equal(outputs[0].view(np.uint32), outputs[1].view(np.uint32))
        assert bound[0].changed_rows == bound[1].changed_rows
        for slot in (1, 2, 8):  # Previous inputs, cached outputs and dirty flags.
            a, b = (m.native_cache[slot] for m in originals)
            assert a.dtype == b.dtype and a.tobytes() == b.tobytes()
