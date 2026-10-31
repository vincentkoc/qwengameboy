import pytest

from qwengameboy import core as k
from qwengameboy.circuit import token
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def compiled():
    c = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
    )
    return c, emit(c)


@pytest.mark.parametrize(
    "pc,memory,divider,field,value,cycles",
    [
        (0xFF04, {0xFF04: 0x3B}, 0x3BFE, k.A, 1, 4),
        (0xFF03, {0xFF03: 0x3E, 0xFF04: 0}, 250, k.A, 1, 8),
        (0xFF02, {0xFF02: 0x21, 0xFF03: 0x34, 0xFF04: 0x12}, 0x12FA, k.H, 0x13, 12),
    ],
)
def test_fetch_opcode_and_each_operand_at_its_own_cycle(
    compiled, pc, memory, divider, field, value, cycles
):
    c, w = compiled
    initial = {k.PCLO: pc & 255, k.PCHI: pc >> 8}
    m = Machine(c, w, b"", initial=initial, memory=memory, timing="reads")
    m.host.divider = divider
    fields, _ = m.instruction()
    assert fields[field] == value and m.host.cycle == cycles
    assert [
        e.cycle
        for e, _ in m.input_trace
        if e.value in (k.FETCH_OPCODE, k.FETCH_OPERAND, k.FETCH_HIGH) and e.address == -3
    ] == list(range(4, cycles + 1, 4))


def test_dma_finishes_before_opcode_fetch(compiled):
    c, w = compiled
    m = Machine(c, w, b"\x3c\x76", memory={0xC09F: 42}, timing="reads")
    m.host.dma_source, m.host.dma_index = 0xC000, 159
    fields, _ = m.instruction()
    assert fields[k.A] == 1 and fields[k.PCLO] == 1
    assert m.host.dma_index == 160 and m.host.mirror[0xFE9F] == 42
    assert (4, token(k.FETCH_LENGTH, 1)) in m.phase_tokens


def test_vram_opcode_fetch_is_blocked_after_mode_transition(compiled):
    c, w = compiled
    initial = {k.PCHI: 0x80, k.SPLO: 0xFE, k.SPHI: 0xFF}
    memory = {0x8000: 0x3C}
    m = Machine(c, w, b"", initial=initial, memory=memory, timing="reads")
    m.host.write(0xFF40, 0x80)
    m.inject(m.host.tick(76))
    fields, _ = m.instruction()
    assert fields[k.PCLO] == 0x38 and fields[k.A] == 0 and fields[k.CYCLES] == 16
    assert compare(list(m.commits[-1]), oracle(b"", initial | {k.BUS: 6}, memory)) == 1


def test_irq_arriving_during_fetch_does_not_replace_instruction(compiled):
    c, w = compiled
    m = Machine(
        c,
        w,
        bytes([0x21, 0x34, 0x12, 0x76]),
        initial={k.STATUS: 1, k.IE: 4, k.SPLO: 0xFE, k.SPHI: 0xFF},
        timing="reads",
    )
    m.host.reload_delay = 4
    fields, _ = m.instruction()
    assert fields[k.PCLO] == 3 and fields[k.H] == 0x12 and fields[k.L] == 0x34 and fields[k.IF] == 4
    fields, _ = m.instruction()
    assert fields[k.PCLO] == 0x50 and fields[k.CYCLES] == 20 and m.host.cycle == 32
    states = [t % 256 for _, t in m.phase_tokens if t // 256 == k.FETCH_STATE]
    assert states == [1, 0]


def test_fetch_and_data_latches_resume_mid_record_without_double_clock(compiled):
    c, w = compiled
    m = Machine(c, w, bytes([0xFA, 4, 0xFF, 0x76]), timing="reads")
    m.host.divider = 250
    m.prepare_reads()
    assert m.host.cycle == m.read_elapsed == 16
    m.backend.forward(k.STEP)
    for _ in range(2):
        t = m.backend.next_token
        m.decoder.append(t)
        m.backend.forward(t)
    saved = m.snapshot()
    fields, _ = m.instruction()
    expected = m.snapshot()
    assert fields[k.A] == 1 and m.host.cycle == 16
    m.restore(saved)
    m.instruction()
    assert m.commits == expected["commits"] and m.host.snapshot() == expected["host"]
    assert m.phase_tokens == expected["phase_tokens"]
