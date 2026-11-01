"""Actual emitted guest changes LCDC between sprite low/high fetches."""

import copy
import hashlib
import json
import time

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import new_reference, post_firmware, validate
from qwengameboy.core_validate import compare
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.sameboy_ppu import SameBoyPPUTrace, generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(clipped=False):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBFETCHROW"
    code = bytearray(b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff\xe0\x41")
    for address, values in (
        (0x8000, bytes([0xAA, 0x55] * 8 + [0x55, 0xAA] * 8)),
        (0xFE00, bytes([16, 6 if clipped else 16, 1, 0]) + bytes(156)),
    ):
        code += bytes([0x21, address & 255, address >> 8])
        for value in values:
            code += bytes([0x3E, value, 0x22])
    for register, value in ((0x47, 0xE4), (0x48, 0xE4), (0x06, 0), (0x05, 0xBC)):
        code += bytes([0x3E, value, 0xE0, register])
    code += b"\xaf\xe0\x04\x3e\x04\xe0\x07\x3e\x93\xe0\x40"
    # Timer polling exits through guest reads/branches. Literal tensor-write
    # replay can accelerate closed loop periods; clocks and events still run.
    code += b"\xf0\x0f\xe6\x04\x28\xfa\xaf\xe0\x07"
    code += bytes(277 if clipped else 281) + bytes([0x3E, 0x91 if clipped else 0x97])
    change_pc = 0x150 + len(code)
    code += b"\xe0\x40"
    if clipped:
        code += b"\x3e\x93\xe0\x40"
    code += b"\x3e\x2a\xea\x00\xc0\x76"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), change_pc


def expected_frame(clipped=False):
    if clipped:
        return bytes(
            (2 if x % 2 == 0 else 1)
            if x < 6 and y < 8 and y != 1
            else 1 if x % 2 == 0 else 2
            for y in range(144) for x in range(160)
        )
    return bytes(
        (2 if x % 2 == 0 else 1)
        if 8 <= x < 16 and (y == 0 or 8 <= y < 16)
        else (1 if x % 2 == 0 else 3)
        if 8 <= x < 16 and y == 1
        else 1
        if x % 2 == 0
        else 2
        for y in range(144)
        for x in range(160)
    )


@pytest.mark.parametrize("clipped", [False, True], ids=["data-size", "clipped-abort"])
def test_actual_full_memory_mid_fetch_write_frame_and_pending_disk(sources, tmp_path, clipped):  # noqa: F811
    data, change_pc = cartridge(clipped)
    expected_pixels = expected_frame(clipped)
    # Check the original guest's fixed write placement before costly emission.
    independent = SameBoyReference(data, sources)
    independent.begin_write_trace(capacity=512)
    try:
        for _ in range(8):
            assert independent.frame()["frame_callback_complete"]
            if independent.frame_events()["counts"]["normal"] == 2:
                break
        else:
            raise AssertionError("second independent normal frame not reached")
        assert independent.pixels() == expected_pixels
        assert independent.memory()[0xC000] == 42
        callbacks = [w for w in independent.write_trace() if w["address"] == 0xFF40]
        # The pinned DMG CPU applies an LCDC conflict in two callbacks at
        # nominal write-2 T and write-1 T. Keep that characterized boundary;
        # the host's generated write remains at its declared nominal M edge.
        assert [w["value"] for w in callbacks] == (
            [0x91, 0, 1, 0x93, 0x91, 0x91, 0x91, 0x93] if clipped
            else [0x91, 0, 1, 0x93, 0x93, 0x97]
        )
        assert all(
            callbacks[i + 1]["clock_8mhz"] == callbacks[i]["clock_8mhz"] + 2
            for i in range(0, len(callbacks), 2)
        )
        reference_writes = [(w["clock_8mhz"] // 2, w["value"]) for w in callbacks[1::2]]
        assert reference_writes[2][0] - reference_writes[1][0] == (70772 if clipped else 70788)
    finally:
        independent.close()

    start = time.perf_counter()
    compiled = core.compile_core(
        core.dmg_pages(),
        rom_size=len(data),
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        split_bus=True,
    )
    compile_seconds = time.perf_counter() - start
    start = time.perf_counter()
    weights = emit(compiled)
    emit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    initial, memory = post_firmware()
    machine = Machine(
        compiled,
        weights,
        data,
        initial,
        memory,
        timing="reads",
        dma_timing="dmg-cycle",
        lcd_timing="dmg",
        lcd_startup="dmg",
        stat_timing="dmg",
    )
    machine.enable_halt_io()
    reference = new_reference(machine, data)
    construct_seconds = time.perf_counter() - start
    start = time.perf_counter()
    tape = ForwardTape(machine, atomic=True)
    try:
        for _ in range(8000):
            if reference.pc == change_pc:
                break
            offset, cycle = len(machine.input_trace), machine.host.cycle
            fields, _ = tape.step()
            reference.bus.begin(machine.input_trace[offset:], cycle)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[core.CYCLES])
        else:
            raise AssertionError("original timer-poll guest budget exceeded")
    finally:
        tape.detach()
    prefix_seconds = time.perf_counter() - start

    # Stop after the emitted write phase, before retiring the instruction.
    offset, cycle = len(machine.input_trace), machine.host.cycle
    replay_reference = copy.deepcopy(reference)
    machine.prepare_reads()
    assert machine.host.ly == 1 and machine.host.lcd_dot == (95 if clipped else 111)
    assert machine.host.ppu_hidden == (2 if clipped else 0)
    if clipped:
        assert machine.host.mirror[0xFF40] == 0x91
        assert machine.host.object_rows == {} and machine.host.object_reads == []
    else:
        assert machine.host.object_rows == {0: (0x55, None)}
        assert machine.host.object_reads == [(machine.host.cycle + 1, 0, 1)]
    path = tmp_path / "pending-object-data.safetensors"
    checkpoint.save_snapshot(machine.snapshot(), path)
    saved_at_record = len(machine.commits)

    def finish(m, ref):
        fields, _ = m._commit_instruction(True)
        ref.bus.begin(m.input_trace[offset:], cycle)
        compare(list(m.commits[-1]), ref)
        ref.bus.finish(fields[core.CYCLES])
        tape = ForwardTape(m, atomic=True)
        try:
            return validate(m, data, 40000, reference=ref, forward_tape=tape, stop_at_frame=2)
        finally:
            tape.detach()

    start = time.perf_counter()
    result = finish(machine, reference)
    following_seconds = time.perf_counter() - start
    assert result["stop_reason"] == "completed_frame_target"
    assert machine.host.last_frame == expected_pixels
    assert machine.host.mirror[0xC000] == 42
    emitted_writes = [
        (t, value)
        for t, address, value in generated_writes(machine.phase_tokens, machine.host.cycle)
        if address == 0xFF40
    ]
    assert emitted_writes == [(t + 1, value) for t, value in reference_writes]
    checker = SameBoyPPUTrace(data, sources, capacity=8, stat_writes="dmg")
    try:
        proof = checker.replay(machine.phase_tokens, machine.host.cycle)
        frames = [f["pixels"] for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert frames == [bytes(23040), expected_pixels]
        assert [hashlib.sha256(frame).hexdigest() for frame in frames] == machine.host.frame_hashes
    finally:
        checker.close()
    peer = Machine(compiled, weights, data, initial, memory, timing="reads")
    peer.restore(checkpoint.load_snapshot(path))
    replay = finish(peer, replay_reference)
    assert same_state(machine.backend.snapshot(), peer.backend)
    assert machine.backend.position == peer.backend.position
    assert machine.host.snapshot() == peer.host.snapshot()
    assert machine.commits == peer.commits and machine.phase_tokens == peer.phase_tokens
    assert machine.input_trace == peer.input_trace
    for key in ("trace_sha256", "phase_trace_sha256", "t_cycles"):
        assert result[key] == replay[key]
    print(
        json.dumps(
            {
                "compile_seconds": compile_seconds,
                "emit_seconds": emit_seconds,
                "construct_seconds": construct_seconds,
                "prefix_seconds": prefix_seconds,
                "following_seconds": following_seconds,
                "saved_at_record": saved_at_record,
                "records": result["instructions"],
                "t_cycles": result["t_cycles"],
                "cpu_sha256": result["trace_sha256"],
                "phase_sha256": result["phase_trace_sha256"],
                "frame_sha256": machine.host.frame_hashes,
                "ppu": proof,
                "emitted_nominal_lcdc_writes": emitted_writes,
                "full_c_lcdc_final_callbacks": reference_writes,
                "lcdc_boundary": "pinned full-C requested-value conflict is one T before nominal host write",
                "scope": (
                    "actual full DMG memory; aborted clipped fetch with hidden-pixel disk continuation"
                    if clipped else
                    "actual full DMG memory; pending low/high sprite-data disk continuation"
                ),
            }
        ),
        flush=True,
    )
