import ctypes
import subprocess
from pathlib import Path

import pytest

from qwengameboy.frameproof import expected_frame, program, run


@pytest.mark.parametrize(
    "timed_bus,bus_start",
    [(False, False), (True, False), (True, True)],
    ids=("legacy", "end-of-M", "start-of-M"),
)
def test_actual_full_frame_matches_independent_c_renderer(tmp_path, timed_bus, bus_start):
    library = tmp_path / "frame.dylib"
    source = Path(__file__).parent / "oracles/peanut_frame.c"
    subprocess.run(
        ["cc", "-O2", "-shared", "-fPIC", str(source), "-o", str(library)],
        check=True,
        capture_output=True,
    )
    probe = ctypes.CDLL(str(library)).render_original
    probe.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    pixels = (ctypes.c_uint8 * (160 * 144))()
    assert probe(program().ljust(32768, b"\0"), pixels) == 0
    assert bytes(pixels) == expected_frame()
    machine, report = run(timed_bus=timed_bus, bus_start=bus_start)
    assert machine.host.last_frame == bytes(pixels)
    print(report)
