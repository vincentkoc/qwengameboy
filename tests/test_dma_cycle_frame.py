"""Original full-memory guest: active-LCD DMA, recurrent readback and frames."""

import hashlib
import json
import time

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core
from qwengameboy.bootproof import new_reference, post_firmware, validate
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.core_validate import compare
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.sameboy_ppu import SameBoyPPUTrace, generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(late=False):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBDMACYCLE"
    body = bytearray(b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff\xe0\x41")
    objects = bytes([16, 8, 1, 0, 16, 16, 1, 0]) + bytes(152)
    # Every tile, source byte and HRAM instruction comes from ordinary stores.
    wait = b"\x16\x11\x06\x00\x05\x20\xfd\x15\x20\xf8\x06\x2b\x05\x20\xfd"
    # A genuine nested CPU loop places late DMA on line 1 of the first
    # visible frame, after both old objects were selected. No host jump/skip.
    routine = (wait if late else b"") + b"\x3e\xc0\xe0\x46\x06\x28\x05\x20\xfd\x00\xc3\x00\x20"
    stores = [
        (0x8000, bytes([0xAA, 0x55] * 8 + [255, 255] * 8)),
        (0xC000, objects), (0xFF80, routine),
    ]
    if late:
        stores.insert(2, (0xFE00, bytes([16, 16, 1, 0, 16, 24, 1, 0]) + bytes(152)))
    for address, values in stores:
        body += bytes([0x21, address & 255, address >> 8])
        for value in values:
            body += bytes([0x3E, value, 0x22])
    for register, value in ((0x45, 255), (0x47, 0xE4), (0x48, 0xE4), (0x40, 0x93)):
        body += bytes([0x3E, value, 0xE0, register])
    body += b"\xc3\x80\xff"
    data[0x150:0x150 + len(body)] = body
    data[0x2000:0x2013] = bytes([
        0xFA, 0, 0xFE, 0xEA, 0, 0xC1, 0xFA, 5, 0xFE, 0xEA, 1, 0xC1,
        0x3E, 42, 0xEA, 2, 0xC1, 0x76, 0,
    ])
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), objects


@pytest.mark.parametrize("late", [False, True], ids=("startup", "visible-overlap"))
def test_actual_full_memory_active_lcd_dma_frames_and_pending_disk_continuation(sources, tmp_path, late):  # noqa: F811
    run_actual_full_memory(sources, tmp_path, late)


def run_actual_full_memory(oracle_sources, tmp_path, late, *, pending_source=None):
    data, objects = cartridge(late)
    expected = bytes(
        3 if (
            (y == 0 and 8 <= x < 24 or 3 <= y < 8 and x < 16)
            if late else x < 16 and y < 8
        ) else 1 if x % 2 == 0 else 2
        for y in range(144) for x in range(160)
    )
    start = time.perf_counter()
    compiled = core.compile_core(
        core.dmg_pages(), rom_size=len(data), mapper="mbc3", compact_address_gates=True,
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True,
        dmg_io=True, bus_start=True, split_bus=True,
    )
    compile_seconds = time.perf_counter() - start
    start = time.perf_counter()
    weights = emit(compiled)
    emit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    initial, memory = post_firmware()
    machine = Machine(
        compiled, weights, data, initial, memory, timing="reads", dma_timing="dmg-cycle",
        lcd_timing="dmg", lcd_startup="dmg", stat_timing="dmg",
    )
    machine.enable_halt_io()
    reference = new_reference(machine, data)
    construct_seconds = time.perf_counter() - start
    restore_seconds = None
    if pending_source is not None:
        start = time.perf_counter()
        reference = restore_validated(machine, data, pending_source)
        restore_seconds = time.perf_counter() - start
    # Save the actual checked initial warmup, before the first data byte.
    start = time.perf_counter()
    if pending_source is None:
        for _ in range(11000):
            offset, cycle = len(machine.input_trace), machine.host.cycle
            fields, _ = machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], cycle)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[core.CYCLES])
            if machine.host.dma_pending_source is not None:
                break
        else:
            raise AssertionError("original DMA guest did not reach its write")
    prefix_seconds = time.perf_counter() - start if pending_source is None else None
    assert machine.host.dma_pending_source == 0xC000
    assert machine.host.mirror[0xFF40] & 128 and machine.host.dma_index == 160
    pending_path = pending_source or tmp_path / "pending.safetensors"
    if pending_source is None:
        save_validated(machine, reference, data, pending_path)
    saved_count = len(machine.commits)

    def finish(machine, reference):
        tape = ForwardTape(machine, atomic=True)
        try:
            return validate(machine, data, 40000, reference=reference,
                            forward_tape=tape, stop_at_frame=2)
        finally:
            tape.detach()

    start = time.perf_counter()
    result = finish(machine, reference)
    execution_seconds = time.perf_counter() - start
    assert result["stop_reason"] == "completed_frame_target"
    assert machine.host.mirror[0xFE00:0xFEA0] == objects
    markers = bytes([255 if late else 16, 16, 42])
    assert machine.host.mirror[0xC100:0xC103] == markers
    assert machine.host.last_frame == expected
    independent = SameBoyReference(data, oracle_sources)
    independent.begin_write_trace(capacity=512)
    try:
        # Late DMA changes a transient visible frame. Compare the declared
        # second normal callback, rather than a later settled image.
        for _ in range(8):
            assert independent.frame()["frame_callback_complete"]
            if independent.frame_events()["counts"]["normal"] == 2:
                break
        else:
            raise AssertionError("second independent normal frame not reached")
        independent_events = independent.frame_events()
        assert independent.pixels() == expected
        assert independent.memory()[0xC100:0xC103] == markers
        assert independent.dma_state()["oam"] == objects
        observed_dma = [(e["clock_8mhz"] // 2, e["value"])
                        for e in independent.write_trace() if e["address"] == 0xFF46]
    finally:
        independent.close()
    emitted_dma = [(cycle, value) for cycle, address, value
                   in generated_writes(machine.phase_tokens, machine.host.cycle)
                   if address == 0xFF46]
    assert emitted_dma == observed_dma
    checker = SameBoyPPUTrace(data, oracle_sources, capacity=8, stat_writes="dmg")
    try:
        proof = checker.replay(machine.phase_tokens, machine.host.cycle)
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert [f["pixels"] for f in frames] == [bytes(23040), expected]
        assert [hashlib.sha256(f["pixels"]).hexdigest() for f in frames] == machine.host.frame_hashes
    finally:
        checker.close()
    peer = Machine(compiled, weights, data, initial, memory, timing="reads")
    peer_reference = restore_validated(peer, data, pending_path)
    assert peer.host.dma_timing == "dmg-cycle" and peer.host.dma_pending_source == 0xC000
    replay = finish(peer, peer_reference)
    assert same_state(machine.backend.snapshot(), peer.backend)
    assert machine.backend.position == peer.backend.position
    assert machine.host.snapshot() == peer.host.snapshot()
    assert list(machine.commits) == list(peer.commits)
    assert list(machine.phase_tokens) == list(peer.phase_tokens)
    assert list(machine.input_trace) == list(peer.input_trace)
    for key in ("trace_sha256", "phase_trace_sha256", "t_cycles"):
        assert result[key] == replay[key]
    report = {
        "late": late,
        "compile_seconds": compile_seconds, "emit_seconds": emit_seconds,
        "construct_seconds": construct_seconds, "prefix_execution_seconds": prefix_seconds,
        "pending_restore_seconds": restore_seconds,
        "following_execution_seconds": execution_seconds, "saved_at_record": saved_count,
        "instructions": result["instructions"], "t_cycles": result["t_cycles"],
        "dma_write_t": emitted_dma, "ppu": proof,
        "full_c_callback": independent_events,
        "frame_hashes": machine.host.frame_hashes,
        "scope": "full memory and generated DMA; visible WRAM-DMA fetch collision" if late
        else "full memory, active first-frame DMA and stable visible frame",
    }
    print(json.dumps(report), flush=True)
    return report
