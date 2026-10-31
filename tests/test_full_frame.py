import ctypes
import subprocess
from pathlib import Path

from qwengameboy.frameproof import expected_frame, program, run


def test_actual_full_frame_matches_independent_c_renderer(tmp_path):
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
    machine, report = run()
    assert machine.host.last_frame == bytes(pixels)
    print(report)
