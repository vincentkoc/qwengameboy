"""A second independent oracle, explicitly isolated from production CPU execution."""

import ctypes
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from qwengameboy.reference import CPU, ILLEGAL, Bus


@pytest.fixture(scope="module")
def peanut(tmp_path_factory):
    cc = shutil.which("cc")
    if not cc:
        pytest.skip("C compiler unavailable for optional second oracle")
    path = tmp_path_factory.mktemp("peanut-oracle") / "probe.dylib"
    source = Path(__file__).parent / "oracles" / "peanut_probe.c"
    subprocess.run(
        [cc, "-O2", "-shared", "-fPIC", str(source), "-o", str(path)],
        check=True,
        capture_output=True,
    )
    library = ctypes.CDLL(str(path))
    library.probe.argtypes = [ctypes.c_void_p] * 4
    return library.probe


def check(probe, program, a=0x81, flags=0x10, b=0xC0):
    rom = bytes(program).ljust(32768, b"\0")
    m = CPU(Bus(rom), a=a, f=flags, b=b, c=1, d=0xC0, e=2, h=0xC0, l=3, sp=0xC040)
    m.bus.ram[0xC001:0xC004] = bytes([0x42, 0x24, 0x81])
    m.bus.ram[0xC040:0xC042] = bytes([0x10, 0])
    initial = bytes([m.a, m.f, m.b, m.c, m.d, m.e, m.h, m.l, m.sp & 255, m.sp >> 8, 0, 0])
    memory = (ctypes.c_uint8 * 65536).from_buffer_copy(m.bus.ram)
    result = (ctypes.c_uint16 * 11)()
    probe(rom, initial, memory, result)
    event = m.step()
    expected = [m.a, m.f, m.b, m.c, m.d, m.e, m.h, m.l, m.sp, m.pc, event.cycles]
    assert list(result) == expected, (
        f"opcode={program!r} a={a} flags={flags}: {list(result)} != {expected}"
    )
    assert bytes(memory[0xC000:0xE000]) == m.bus.ram[0xC000:0xE000]


def test_reference_against_pinned_c_oracle(peanut):
    # Peanut fast-forwards HALT and has distinct IME/timer/IO fidelity. Those
    # surfaces use explicit fixtures, not this instruction-only comparison.
    excluded = ILLEGAL | {0x10, 0x76, 0xE0, 0xE2, 0xF0, 0xF2}
    for opcode in sorted(set(range(256)) - excluded):
        check(peanut, [opcode, 0x10, 0])
    for opcode in range(256):
        check(peanut, [0xCB, opcode])
    rng = random.Random(83)
    for _ in range(2000):
        opcode = rng.choice([0x80, 0x88, 0x90, 0x98, 0xA0, 0xA8, 0xB0, 0xB8, 0x27])
        check(
            peanut,
            [opcode],
            a=rng.randrange(256),
            b=rng.randrange(256),
            flags=rng.randrange(16) << 4,
        )
