"""Actual CPU-drawn DMA frame while emitted HALT coalesces host-only IO."""

import ctypes
import hashlib
import subprocess
import time
from pathlib import Path

import pytest
from test_dma_frame import expected_frame, program

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.native_runtime import native_machine, native_tape
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("atomic", [False, True], ids=("token-tape", "atomic-record"))
def test_actual_halted_dma_frame_matches_independent_c_and_coordinate_pixels(
    tmp_path, bus_start, atomic, *, feedback=False, phase_feedback=False
):
    data = program()[:-3] + b"\x76"  # Guest HALT after its DMA and recurrent OAM readback.
    source = Path(__file__).parent / "oracles/peanut_frame.c"
    target = tmp_path / "halt-frame.dylib"
    subprocess.run(
        [
            "cc",
            "-O2",
            "-DQGB_FRAME_STEPS=50000",
            "-shared",
            "-fPIC",
            str(source),
            "-o",
            str(target),
        ],
        check=True,
        capture_output=True,
    )
    render = ctypes.CDLL(str(target)).render_original
    render.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    pixels = (ctypes.c_uint8 * (160 * 144))()
    assert render(data.ljust(32768, b"\0"), pixels) == 0
    assert bytes(pixels) == expected_frame()
    start = time.perf_counter()
    c = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
        feedback=feedback,
        phase_feedback=phase_feedback,
    )
    m = native_machine(c, emit(c), data, timing="reads")
    m.enable_halt_io()
    tape = native_tape(m, atomic=atomic)
    ref = oracle(data, dmg_io=True)
    bus = PhaseBus(ref.bus.rom, dmg_io=True, bus_start=bus_start)
    bus.__dict__.update(ref.bus.__dict__)
    ref.bus = bus
    for e, _ in m.input_trace:
        if e.address >= 0:
            bus.ram[e.address] = e.value
    setup = time.perf_counter() - start
    start, enable = time.perf_counter(), None
    for _ in range(20000):
        offset, cycle = len(m.input_trace), m.host.cycle
        fields, _ = tape.step()
        bus.begin(m.input_trace[offset:], cycle)
        compare(m.commits[-1], ref)
        bus.finish(fields[k.CYCLES])
        if enable is None:
            enable = next(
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
        raise AssertionError("HALT frame record budget exceeded")
    elapsed = time.perf_counter() - start
    assert m.host.frame_cycles[0] - enable == 70224
    assert m.host.last_frame == bytes(pixels)
    assert bytes(m.host.mirror[0xFE00:0xFEA0]) == bytes(m.host.mirror[0xC000:0xC0A0])
    assert m.host.mirror[0xC0A0] == bus.ram[0xC0A0] == 16
    assert m.halt_io.active and m.halt_io.pending and m.halt_io.deferred_events > 100
    assert tape.reused_forwards > 100000
    if atomic:
        assert tape.atomic_records > 10000
    print(
        {
            "atomic_records": tape.atomic_records,
            "sampling": "start-of-M" if bus_start else "end-of-M",
            "setup_seconds": setup,
            "execution_seconds": elapsed,
            "checked_records": len(m.commits),
            "t_cycles": m.host.cycle,
            "lcd_enable": enable,
            "full_frame": m.host.frame_cycles[0],
            "reused_forwards": tape.reused_forwards,
            "actual_forwards": m.backend.position - m.memoized_forwards,
            "cpu_sha256": hashlib.sha256(
                b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
            ).hexdigest(),
            "frame_sha256": hashlib.sha256(m.host.last_frame).hexdigest(),
        }
    )
