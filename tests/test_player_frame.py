import ctypes
import os
import subprocess
from pathlib import Path

import pytest

from qwengameboy.playerframeproof import expected_frame, program, run


def independent_frame(tmp_path, right):
    library = tmp_path / "player_frame.dylib"
    source = Path(__file__).parent / "oracles/peanut_frame.c"
    subprocess.run(
        ["cc", "-O2", "-shared", "-fPIC", str(source), "-o", str(library)],
        check=True,
        capture_output=True,
    )
    probe = ctypes.CDLL(str(library)).render_original_buttons
    probe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint8]
    pixels = (ctypes.c_uint8 * (160 * 144))()
    # Peanut's active-low bit assignment differs from the host button ABI.
    assert probe(program().ljust(32768, b"\0"), pixels, 0xEF if right else 0xFF) == 0
    return bytes(pixels)


@pytest.mark.parametrize("right", [False, True])
def test_independent_homebrew_button_branch_changes_pixels(tmp_path, right):
    assert independent_frame(tmp_path, right) == expected_frame(right)


@pytest.mark.skipif(
    not os.environ.get("QWENGAMEBOY_PLAYER_MODEL"), reason="explicit local model only"
)
def test_pretrained_button_to_actual_compiled_full_frame(tmp_path):
    machine, report = run(os.environ["QWENGAMEBOY_PLAYER_MODEL"])
    assert machine.host.last_frame == independent_frame(tmp_path, True)
    print(report)
