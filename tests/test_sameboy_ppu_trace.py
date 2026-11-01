"""One-way PPU checking from emitted writes, independently of a C CPU."""

import ctypes as c
import hashlib
import json

import pytest
from test_palette_priority import cartridge, expected_frame
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.capture_check import decode_capture_png
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.machine import Machine
from qwengameboy.sameboy_ppu import SameBoyPPUTrace, generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def triple(cycle, address, value, second=False):
    families = (core.W2LO, core.W2HI, core.W2VAL) if second else (core.W1LO, core.W1HI, core.W1VAL)
    return [(cycle, f * 256 + v) for f, v in zip(families, (address & 255, address >> 8, value))]


def test_generated_write_parser_retains_attempts_order_and_generated_ack():
    phases = [(0, core.READ_TIME * 256 + 4)]
    phases += triple(8, 0xFE00, 128) + triple(8, 0x8000, 42, True)
    phases += [(12, core.PHASE_ACK * 256 + 4)]
    assert generated_writes(phases, 16) == [(8, 0xFE00, 128), (8, 0x8000, 42), (12, 0xFF0F, 4)]
    assert generated_writes([], 0) == []


@pytest.mark.parametrize(
    "phases,end",
    [
        ([], True),
        ([], -1),
        ([(False, 0)], 0),
        ([(1, True)], 1),
        ([(1, -1)], 1),
        ([(1, 48 * 256)], 1),
        ([(2, 0)], 1),
        ([(2, 0), (1, 0)], 2),
        (triple(1, 0x8000, 1)[:1], 2),
        (triple(1, 0x8000, 1)[1:], 2),
        (triple(1, 0x8000, 1)[:1] + [(1, 0)], 2),
        (triple(1, 0x8000, 1)[:1] + triple(2, 0x8000, 1)[1:], 2),
    ],
)
def test_invalid_phase_stream_fails(phases, end):
    with pytest.raises(ValueError, match="PPU trace"):
        generated_writes(phases, end)


def test_ppu_mode_capacity_lifetime_and_cpu_admission(sources):  # noqa: F811
    data = cartridge(0)
    for capacity in (True, 0, 4097, 1.5):
        with pytest.raises(ValueError, match="capacity"):
            SameBoyPPUTrace(data, sources, capacity=capacity)
    regular = SameBoyReference(data, sources)
    try:
        assert regular.step()
        before = regular.stats()
        assert regular.lib.qgb_sameboy_ppu_begin(regular.context, 2) == -1
        assert regular.stats() == before and regular.step()
    finally:
        regular.close()
    checker = SameBoyPPUTrace(data, sources, capacity=1)
    try:
        assert checker._probe.lib.qgb_sameboy_ppu_begin(checker._probe.context, 1) == -1
        assert checker.frames() == []
        with pytest.raises(RuntimeError, match="did not advance"):
            checker._probe.step()
        with pytest.raises(RuntimeError, match="capacity"):
            checker.replay([], 150000)
        with pytest.raises(RuntimeError, match="capacity"):
            checker.frames()
    finally:
        checker.close()
    with pytest.raises(RuntimeError, match="closed"):
        checker.frames()


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_two_frames_match_cpu_disabled_sameboy_ppu(sources, tmp_path, bus_start):  # noqa: F811
    data, expected = cartridge(0), expected_frame(0)
    compiled = core.compile_core(
        core.DEFAULT_PAGES + ((0xFE80, "ram"),),
        rom_size=len(data),
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    machine = Machine(
        compiled, emit(compiled), data, initial, memory, timing="reads", lcd_startup="dmg"
    )
    machine.enable_halt_io()
    tape = ForwardTape(machine, atomic=True)
    capture = FrameCapture(tmp_path / "frames", limit=2)
    try:
        result = validate(
            machine,
            data,
            40000,
            stop_at_frame=2,
            forward_tape=tape,
            save_path=tmp_path / "checked.safetensors",
            frame_capture=capture,
        )
    finally:
        tape.detach()
    assert result["stop_reason"] == "completed_frame_target"
    captured = [
        decode_capture_png((capture.directory / frame["image"]).read_bytes())
        for frame in capture.frames
    ]
    assert captured == [bytes(23040), expected]
    checker = SameBoyPPUTrace(data, sources, capacity=8)
    try:
        # CPU stepping is rejected even through the underlying test adapter.
        registers = (c.c_uint16 * 17)()
        checker._probe.lib.qgb_sameboy_cpu(checker._probe.context, registers)
        before = list(registers)[:9]
        assert checker._probe.lib.qgb_sameboy_step(checker._probe.context) == 0
        with pytest.raises(ValueError, match="PPU trace"):
            checker.replay(triple(1, 0x8000, 1)[:1], 4)
        assert checker.cycle == 0 and not checker.replayed
        proof = checker.replay(machine.phase_tokens, machine.host.cycle)
        callbacks = checker.frames()
        normal = [f for f in callbacks if f["type"] == 0 and f["lcd_enabled"]]
        assert [frame["pixels"] for frame in normal] == captured
        checker._probe.lib.qgb_sameboy_cpu(checker._probe.context, registers)
        assert list(registers)[:9] == before
        with pytest.raises(ValueError, match="already replayed"):
            checker.replay([], machine.host.cycle)
        print(
            json.dumps(
                {
                    "bus_start": bus_start,
                    **proof,
                    "instructions": result["instructions"],
                    "callbacks": [{k: v for k, v in f.items() if k != "pixels"} for f in callbacks],
                    "frame_hashes": [hashlib.sha256(p).hexdigest() for p in captured],
                }
            )
        )
    finally:
        checker.close()
