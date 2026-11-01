"""One-way PPU checking from emitted writes, independently of a C CPU."""

import ctypes as c
import hashlib
import json

import pytest
from test_palette_priority import cartridge, expected_frame
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core
from qwengameboy.bootproof import new_reference, post_firmware, validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.capture_check import decode_capture_png
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.sameboy_ppu import SameBoyPPUTrace, generated_writes, prepared_power_epoch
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
        assert regular.lib.qgb_sameboy_ppu_object(regular.context, (c.c_uint16 * 12)()) == -1
        assert regular.lib.qgb_sameboy_ppu_window(regular.context, (c.c_uint16 * 5)()) == -1
        assert regular.lib.qgb_sameboy_ppu_stat_write(regular.context, 0) == -1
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
    with pytest.raises(RuntimeError, match="closed"):
        checker.window_pipeline()


def test_declared_memory_requires_long_power_reset_and_wram_dma():
    writes = [(10, 0xFF40, 0x11), (70234, 0xFF40, 0x91)]
    assert prepared_power_epoch(writes, 210682) == {"off_cycle": 10, "enable_cycle": 70234}
    for invalid, end in (
        ([], 210682),
        (writes[:1], 210682),
        ([(10, 0xFF40, 0x11), (70233, 0xFF40, 0x91)], 210682),
        (writes, 210681),
        (writes + [(210682, 0xFF40, 0x11)], 210682),
        ([(0, 0xFF46, 0x80)] + writes, 210682),
        ([(0, 0xFF46, 0xFF)] + writes, 210682),
    ):
        with pytest.raises(ValueError, match="prepared PPU trace"):
            prepared_power_epoch(invalid, end)


def test_declared_memory_seed_drives_independent_dma_and_ppu_without_cpu(sources):  # noqa: F811
    memory = bytearray(65536)
    memory[0xFF40], memory[0xFF48], memory[0xFF49] = 0x93, 0xE4, 0xE4
    memory[0x8000:0x8020] = bytes([0xAA, 0] * 8 + [0, 255] * 8)
    objects = bytes([36, 48, 1, 128]) + bytes(156)
    memory[0xC000:0xC0A0] = objects
    for bad in (bytes(65535), bytes(65536), bytearray(memory)):
        with pytest.raises(ValueError, match="prepared PPU memory"):
            SameBoyPPUTrace(cartridge(0), sources, prepared_memory=bad)
    checker = SameBoyPPUTrace(cartridge(0), sources, capacity=8, prepared_memory=bytes(memory))
    try:
        assert checker._probe.lib.qgb_sameboy_ppu_seed(checker._probe.context, bytes(memory)) == -1
        with pytest.raises(ValueError, match="long LCD-off/on"):
            checker.replay(triple(0, 0xFF40, 0x13), 1)
        assert checker.cycle == 0 and not checker.replayed
        phases = triple(0, 0xFF40, 0x13) + triple(8000, 0xFF46, 0xC0) + triple(75000, 0xFF40, 0x93)
        proof = checker.replay(phases, 215448)
        assert proof["cpu_executed"] is False and proof["generated_writes"] == 3
        assert proof["prepared_memory_sha256"] == hashlib.sha256(memory).hexdigest()
        assert checker._probe.dma_state()["oam"] == objects
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert [f["pixels"] for f in normal] == [bytes(23040), expected_frame(0)]
        before = checker._probe.stats()
        position = checker.position()
        assert position == checker.position()
        assert checker._probe.stats() == before
        assert position["ly"] in range(154) and position["mode"] in range(4)
    finally:
        checker.close()


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("lcd_timing", ["legacy", "dmg"])
def test_actual_two_frames_match_cpu_disabled_sameboy_ppu(
    sources,  # noqa: F811
    tmp_path,
    bus_start,
    lcd_timing,
    split_bus=False,
    configure_off=False,
):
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
        split_bus=split_bus,
    )
    initial, memory = post_firmware()
    weights = emit(compiled)
    machine = Machine(
        compiled,
        weights,
        data,
        initial,
        memory,
        timing="reads",
        lcd_startup="legacy" if configure_off else "dmg",
        lcd_timing="legacy" if configure_off else lcd_timing,
    )
    machine.enable_halt_io()
    reference = new_reference(machine, data)
    declaration = None
    if configure_off:
        prefix = validate(machine, data, 4, reference=reference)
        assert prefix["instructions"] == 4 and not machine.host.mirror[0xFF40] & 128
        numeric, host = machine.backend.snapshot(), machine.host.snapshot()
        inputs, phases = list(machine.input_trace), list(machine.phase_tokens)
        declaration = machine.configure_lcd_while_off(timing=lcd_timing, startup="dmg")
        assert (
            same_state(numeric, machine.backend) and machine.backend.position == numeric["position"]
        )
        assert list(machine.input_trace) == inputs and list(machine.phase_tokens) == phases
        expected_host = host["state"]
        expected_host.update(lcd_timing=lcd_timing, lcd_startup="dmg")
        assert machine.host.snapshot() == host
    tape = ForwardTape(machine, atomic=True)
    capture = FrameCapture(tmp_path / "frames", limit=2)
    if declaration is not None:
        capture.provenance["inactive_lcd_configuration"] = declaration
    try:
        result = validate(
            machine,
            data,
            40000,
            reference=reference,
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
                    "lcd_timing": lcd_timing,
                    "split_bus": split_bus,
                    "inactive_lcd_configuration": declaration,
                    **proof,
                    "instructions": result["instructions"],
                    "callbacks": [{k: v for k, v in f.items() if k != "pixels"} for f in callbacks],
                    "frame_hashes": [hashlib.sha256(p).hexdigest() for p in captured],
                }
            )
        )
    finally:
        checker.close()
    if lcd_timing == "dmg":
        restored = Machine(compiled, weights, data, initial, memory, timing="reads")
        restored_reference = restore_validated(restored, data, tmp_path / "checked.safetensors")
        assert restored.host.lcd_timing == "dmg"
        assert same_state(machine.backend.snapshot(), restored.backend)
        assert restored.host.snapshot() == machine.host.snapshot()
        reports = []
        for owner, ref in ((machine, reference), (restored, restored_reference)):
            tape = ForwardTape(owner, atomic=True)
            try:
                reports.append(validate(owner, data, 64, reference=ref, forward_tape=tape))
            finally:
                tape.detach()
        assert same_state(machine.backend.snapshot(), restored.backend)
        assert restored.host.snapshot() == machine.host.snapshot()
        assert list(restored.input_trace) == list(machine.input_trace)
        for name in ("trace_sha256", "phase_trace_sha256", "instructions", "t_cycles"):
            assert reports[0][name] == reports[1][name]
