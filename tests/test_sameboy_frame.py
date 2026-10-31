"""Original cartridge DMA/frame proof against a second independent renderer."""

import hashlib
import time

import pytest
from test_dma_frame import expected_frame, program
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootproof import post_firmware
from qwengameboy.core_validate import compare, oracle
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge():
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBDMAPROOF"
    # The guest disables LCD before its original drawing/DMA routine. Absolute
    # HRAM calls survive relocation; the final recursive ROM call becomes HALT.
    body = b"\xf3\xaf\xe0\x40\xe0\x0f" + program()[:-3] + b"\x76"
    data[0x150 : 0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.mark.parametrize("dma_timing", ["legacy", "dmg"])
@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_cartridge_dma_frame_matches_sameboy_and_all_guest_markers(
    sources,  # noqa: F811
    bus_start,
    dma_timing,
):
    data, expected = cartridge(), expected_frame()
    source = bytes([16, 8, 0, 0, 16, 16]) + bytes(154)
    independent = SameBoyReference(data, sources)
    try:
        # SameBoy callbacks include LCD startup/artificial intervals. Require
        # several stable callbacks; do not equate those with host PPU edges.
        for _ in range(6):
            assert independent.frame()["frame_callback_complete"]
        assert independent.pixels() == expected
        observed = independent.memory()
        assert observed[0xC000:0xC0A0] == observed[0xFE00:0xFEA0] == source
        assert observed[0xC0A0] == 16
        independent_stats = independent.stats()
    finally:
        independent.close()

    start = time.perf_counter()
    c = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram")),
        rom_size=len(data),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    m = Machine(c, emit(c), data, initial, memory, timing="reads", dma_timing=dma_timing)
    m.enable_halt_io()
    tape = ForwardTape(m, atomic=True)
    ref = oracle(data, initial, memory, dmg_io=True)
    old = ref.bus
    ref.bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    ref.bus.__dict__.update(old.__dict__)
    for event, _ in m.input_trace:
        if event.address >= 0:
            ref.bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    start = time.perf_counter()
    enable = None
    for _ in range(20000):
        offset, now = len(m.input_trace), m.host.cycle
        fields, _ = tape.step()
        inputs = m.input_trace[offset:]
        ref.bus.begin(inputs, now)
        compare(list(m.commits[-1]), ref)
        ref.bus.finish(fields[k.CYCLES])
        if enable is None:
            enable = next(
                (e.cycle for e, _ in inputs if e.address == 0xFF40 and e.value & 128), None
            )
        if m.host.completed_frames:
            break
    else:
        raise AssertionError("actual cartridge DMA full-frame budget exceeded")
    execution = time.perf_counter() - start
    assert enable is not None and m.host.frame_cycles[0] - enable == 70224
    assert m.host.last_frame == expected
    assert m.host.mirror[0xC000:0xC0A0] == m.host.mirror[0xFE00:0xFEA0] == source
    assert m.host.mirror[0xC0A0] == ref.bus.ram[0xC0A0] == observed[0xC0A0]
    assert tape.atomic_records > 17000
    print(
        {
            "bus_start": bus_start,
            "dma_timing": dma_timing,
            "setup_seconds": setup,
            "execution_seconds": execution,
            "checked_records": len(m.commits),
            "t_cycles": m.host.cycle,
            "lcd_enable": enable,
            "full_frame_cycle": m.host.frame_cycles[0],
            "atomic_records": tape.atomic_records,
            "logical_forwards": m.backend.position,
            "reused_forwards": m.memoized_forwards,
            "actual_forwards": m.backend.position - m.memoized_forwards,
            "cpu_sha256": hashlib.sha256(
                b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
            ).hexdigest(),
            "phase_sha256": hashlib.sha256(
                b"".join(
                    c.to_bytes(8, "little") + t.to_bytes(2, "little") for c, t in m.phase_tokens
                )
            ).hexdigest(),
            "pixels_sha256": hashlib.sha256(expected).hexdigest(),
            "sameboy_reference_only": independent_stats,
            "scope": "stable full-frame pixels and guest DMA readback; not LCD startup or collision edge equivalence",
        }
    )
