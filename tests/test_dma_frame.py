"""Original WRAM -> DMA -> OAM -> full-frame emitted-CPU integration proof."""

import ctypes
import hashlib
import subprocess
import time
from pathlib import Path

import pytest

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def program():
    # Draw an original striped tile; initialize all 160 source bytes in guest code.
    p = bytearray([0x21, 0, 0x80, 0x06, 8])
    p += bytes([0x3E, 0xAA, 0x22, 0x3E, 0x55, 0x22, 0x05, 0x20, 0xF7])
    p += bytes([0x21, 0, 0xC0, 0x06, 160, 0xAF, 0x22, 0x05, 0x20, 0xFC])
    for address, value in ((0xC000, 16), (0xC001, 8), (0xC004, 16), (0xC005, 16)):
        p += bytes([0x3E, value, 0xEA, address & 255, address >> 8])
    # The CPU copies the routine too. No host-seeded HRAM or OAM is required.
    routine = bytes([0x3E, 0xC0, 0xE0, 0x46, 0x06, 42, 0x05, 0x20, 0xFD, 0xC9])
    for i, value in enumerate(routine):
        p += bytes([0x3E, value, 0xE0, 0x80 + i])
    p += bytes([0x31, 0xFE, 0xFF, 0xCD, 0x80, 0xFF])
    # Read transferred recurrent OAM back through the CPU before drawing.
    p += bytes([0xFA, 5, 0xFE, 0xEA, 0xA0, 0xC0])
    p += bytes([0x31, 0, 0x80, 0x3E, 0xE4, 0xE0, 0x48, 0x3E, 0x92, 0xE0, 0x40])
    # Recursive CALL's ignored ROM writes keep this original frame loop compact.
    loop = len(p)
    p += bytes([0xCD, loop, 0])
    assert len(p) <= 128
    return bytes(p)


def expected_frame():
    return bytes(
        (1 if x % 2 == 0 else 2) if x < 16 and y < 8 else 0 for y in range(144) for x in range(160)
    )


def c_frame(tmp_path):
    library = tmp_path / "dma-frame.dylib"
    source = Path(__file__).parent / "oracles/peanut_frame.c"
    subprocess.run(
        ["cc", "-O2", "-shared", "-fPIC", str(source), "-o", str(library)],
        check=True,
        capture_output=True,
    )
    render = ctypes.CDLL(str(library)).render_original
    render.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    pixels = (ctypes.c_uint8 * (160 * 144))()
    assert render(program().ljust(32768, b"\0"), pixels) == 0
    return bytes(pixels)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_dma_to_full_frame_matches_c_and_coordinate_formula(tmp_path, bus_start):
    pixels = c_frame(tmp_path)
    assert pixels == expected_frame()
    start = time.perf_counter()
    compiled = core.compile_core(
        core.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    weights = emit(compiled)
    m = Machine(compiled, weights, program(), timing="reads")
    reference = oracle(program(), dmg_io=True)
    old = reference.bus
    bus = PhaseBus(old.rom, dmg_io=True, bus_start=bus_start)
    bus.__dict__.update(old.__dict__)
    reference.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    start = time.perf_counter()
    enable_cycle = None
    for _ in range(4500):
        offset, cycle = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        bus.begin(m.input_trace[offset:], cycle)
        compare(list(m.commits[-1]), reference)
        bus.finish(fields[core.CYCLES])
        if enable_cycle is None:
            enable_cycle = next(
                (
                    e.cycle
                    for e, _ in m.input_trace[offset:]
                    if e.address == 0xFF40 and e.value & 128
                ),
                None,
            )
        if m.host.completed_frames:
            break
    else:
        raise AssertionError("DMA full-frame instruction budget exhausted")
    seconds = time.perf_counter() - start
    assert m.host.last_frame == pixels
    assert m.host.frame_cycles[0] - enable_cycle == 70224
    source = bytes([16, 8, 0, 0, 16, 16]) + bytes(154)
    assert bytes(m.host.mirror[0xC000:0xC0A0]) == source
    assert bytes(m.host.mirror[0xFE00:0xFEA0]) == source
    assert m.host.mirror[0xC0A0] == bus.ram[0xC0A0] == 16
    dma = [e for e in m.host.events if e.source == "dma"]
    # emit() logs changed values; zero source bytes still consume DMA cycles.
    assert [(e.address, e.value) for e in dma] == [
        (0xFE00, 16),
        (0xFE01, 8),
        (0xFE04, 16),
        (0xFE05, 16),
    ]
    assert all(e.cycle < enable_cycle for e in dma) and m.host.dma_index == 160
    assert m.memoized_instructions == 0
    cpu_trace = b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
    phase_trace = b"".join(
        c.to_bytes(8, "little") + t.to_bytes(2, "little") for c, t in m.phase_tokens
    )
    print(
        {
            "bus_start": bus_start,
            "setup_seconds": setup,
            "execution_seconds": seconds,
            "instructions": len(m.commits),
            "generated_tokens": len(cpu_trace) // 2 + len(m.phase_tokens),
            "input_tokens": sum(len(t) for _, t in m.input_trace),
            "T": m.host.cycle,
            "lcd_enable_cycle": enable_cycle,
            "frame_cycle": m.host.frame_cycles[0],
            "frame_T": 70224,
            "cpu_sha256": hashlib.sha256(cpu_trace).hexdigest(),
            "phase_sha256": hashlib.sha256(phase_trace).hexdigest(),
            "pixels_sha256": hashlib.sha256(pixels).hexdigest(),
            "ppu": "disclosed host; stable C pixels are not DMA edge timing or collision proof",
        }
    )
