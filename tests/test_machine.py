import hashlib

import pytest

from qwengameboy import core
from qwengameboy.circuit import A
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def compiled():
    c = core.compile_core()
    return c, emit(c)


def test_compiled_homebrew_draws_expected_host_frame_and_snapshot(compiled):
    c, w = compiled
    program = bytes(
        [
            0x21,
            0,
            0x80,
            0x06,
            8,
            0x3E,
            0xAA,
            0x22,
            0x3E,
            0x55,
            0x22,
            0x05,
            0x20,
            0xF7,
            0x3E,
            0xE4,
            0xEA,
            0x47,
            0xFF,
            0x3E,
            0x91,
            0xEA,
            0x40,
            0xFF,
            0x76,
        ]
    )
    m = Machine(c, w, program)
    for _ in range(3):
        m.instruction()
    snapshot = m.snapshot()
    m.run()
    expected_commits = m.commits.copy()
    frame = m.host.render()
    m.restore(snapshot)
    m.run()
    assert m.commits == expected_commits and m.host.render() == frame
    expected = bytes(1 if x % 2 == 0 else 2 for y in range(144) for x in range(160))
    assert frame == expected
    assert hashlib.sha256(frame).hexdigest() == hashlib.sha256(expected).hexdigest()
    # The CPU is checked against its independent oracle. Pixel formula above is
    # independent of both the CPU and renderer implementations.
    assert compare([t for record in m.commits for t in record], oracle(program)) == 55
    assert m.host.cycle == 452


def test_read_only_reset_io_feedback_reaches_compiled_memory(compiled):
    c, w = compiled
    program = bytes(
        [
            0x3E,
            99,
            0xEA,
            4,
            0xFF,
            0xFA,
            4,
            0xFF,
            0xEA,
            0,
            0xC0,
            0xEA,
            0x44,
            0xFF,
            0xFA,
            0x44,
            0xFF,
            0x76,
        ]
    )
    m = Machine(c, w, program)
    fields = m.run()
    assert fields[A] == 0 and m.host.mirror[0xC000] == 0
    assert any(e.address == 0xFF04 and e.value == 0 for e, _ in m.input_trace)
    assert any(e.address == 0xFF44 and e.value == 0 for e, _ in m.input_trace)


def test_lcd_enable_updates_mode2_and_stat_irq_immediately():
    p = Peripherals()
    p.write(0xFF41, 0x20)
    p.write(0xFF40, 0x80)
    assert p.mirror[0xFF41] & 3 == 2
    assert p.mirror[0xFF0F] & 2


def test_machine_snapshot_restores_program_for_host_dma(compiled):
    c, w = compiled
    left = Machine(c, w, bytes([0x3E, 42, 0x76]))
    left.instruction()
    snapshot = left.snapshot()
    right = Machine(c, w, bytes([0x3E, 99, 0x76]))
    right.restore(snapshot)
    assert right.program == left.program
    assert right.run()[A] == 42


def test_dma_source_must_exist_in_reduced_compiled_memory(compiled):
    c, w = compiled
    m = Machine(c, w, bytes([0x3E, 0xC0, 0xE0, 0x46, 0x76]))
    with pytest.raises(RuntimeError, match="compiled OAM memory pages"):
        m.run()


def test_compiled_hram_dma_and_mid_record_snapshot():
    from qwengameboy.circuit import STEP

    pages = core.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram"))
    c = core.compile_core(pages=pages)
    w = emit(c)
    # Guest starts DMA from HRAM, then spends enough cycles in HRAM to finish.
    code = bytes([0x3E, 0xC0, 0xE0, 0x46, 0x06, 50, 0x05, 0x20, 0xFD, 0x76])
    memory = dict(enumerate(code, 0xFF80)) | {0xC000 + i: (i * 37) & 255 for i in range(160)}
    m = Machine(c, w, b"", initial={core.PCHI: 0xFF, core.PCLO: 0x80}, memory=memory)
    # Snapshot after two emitted fields, before an instruction commit.
    m.backend.forward(STEP)
    for _ in range(2):
        m.decoder.append(m.backend.next_token)
        m.backend.forward(m.backend.next_token)
    snapshot = m.snapshot()
    m.run()
    commits = m.commits.copy()
    expected = bytes((i * 37) & 255 for i in range(160))
    assert m.host.mirror[0xFE00:0xFEA0] == expected
    assert m.host.dma_index == 160
    m.restore(snapshot)
    m.run()
    assert m.commits == commits and m.host.mirror[0xFE00:0xFEA0] == expected
    assert len([e for e, _ in m.input_trace if e.source == "dma"]) == 159


def test_dma_source_guard_with_complete_oam():
    c = core.compile_core(pages=core.DEFAULT_PAGES + ((0xFE80, "ram"),))
    m = Machine(c, emit(c), bytes([0x3E, 0xC0, 0xE0, 0x46, 0x76]))
    with pytest.raises(RuntimeError, match="DMA source requires"):
        m.run()


def test_compiled_timer_interrupt_wakes_halt_and_runs_guest_isr(compiled):
    c, w = compiled
    program = bytearray(128)
    boot = [
        0x31,
        0x40,
        0xC0,
        0x3E,
        0x42,
        0xE0,
        6,
        0x3E,
        255,
        0xE0,
        5,
        0x3E,
        4,
        0xE0,
        255,
        0x3E,
        6,
        0xE0,
        7,
        0xFB,
        0,
        0x76,
        0x10,
        0,
    ]
    program[: len(boot)] = bytes(boot)
    program[0x50:0x59] = bytes([0xF0, 5, 0xEA, 0, 0xC0, 0xAF, 0xE0, 7, 0xD9])
    m = Machine(c, w, program)
    reference = oracle(bytes(program))
    for _ in range(100):
        offset = len(m.input_trace)
        fields, _ = m.instruction()
        compare(list(m.commits[-1]), reference)
        for event, _ in m.input_trace[offset:]:
            reference.bus.ram[event.address] = event.value
        if fields[core.STATUS] & 8:
            break
    else:
        raise AssertionError("timer homebrew did not stop")
    assert m.host.mirror[0xC000] == 0x42
    interrupts = [e for e, _ in m.input_trace if e.source == "timer-reload" and e.address == 0xFF0F]
    assert len(interrupts) == 1 and interrupts[0].cycle == 132
    assert any(r[core.FIELDS.index(core.CONTROL)] % 256 & 16 for r in m.commits)
