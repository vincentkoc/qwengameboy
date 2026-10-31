"""Original STAT experiments derived from pinned hardware documentation."""

import pytest

from qwengameboy.peripherals import Peripherals


@pytest.mark.parametrize(
    "dot,coincidence,expected",
    [
        (0, False, True),
        (100, False, False),
        (100, True, True),
        (252, False, True),
        (144 * 456, False, True),
    ],
)
def test_dmg_stat_write_zero_irq_conditions(dot, coincidence, expected):
    p = Peripherals(dmg_io=True)
    p.write(0xFF45, 0 if coincidence else 255)
    p.write(0xFF40, 0x80)
    p.tick(dot)
    p.write(0xFF0F, 0)
    p.write(0xFF41, 0)
    assert bool(p.mirror[0xFF0F] & 2) == expected
    assert bool(p.stat_line) == expected
    assert p.mirror[0xFF41] & 0x78 == 0  # The actual requested enable bits.
    p.tick(4)
    assert not p.stat_line


def test_stat_glitch_spans_mode_transition_and_private_snapshot():
    p = Peripherals(dmg_io=True)
    p.write(0xFF45, 255)
    p.write(0xFF40, 0x80)
    p.tick(250)
    p.write(0xFF41, 0)  # Mode 3, no LYC match: no immediate IRQ.
    assert p.mirror[0xFF0F] & 2 == 0
    p.tick(2)  # Mode 0 begins during the one-M-cycle transient.
    assert p.mirror[0xFF0F] & 2 and p.stat_line
    saved = p.snapshot()
    p.write(0xFF0F, 0)
    p.tick(2)
    assert not p.stat_line and p.mirror[0xFF0F] & 2 == 0
    expected = p.snapshot()
    p.restore(saved)
    p.write(0xFF0F, 0)
    p.tick(2)
    assert p.snapshot() == expected


def test_stat_write_is_blocked_while_line_high_and_inactive_with_lcd_off():
    p = Peripherals(dmg_io=True)
    p.write(0xFF45, 255)
    p.write(0xFF40, 0x80)
    p.write(0xFF41, 0x20)
    p.tick(4)
    p.write(0xFF0F, 0)
    p.write(0xFF41, 0)
    assert p.mirror[0xFF0F] & 2 == 0 and p.stat_line
    p.tick(4)
    assert not p.stat_line
    p.write(0xFF41, 0)
    assert p.mirror[0xFF0F] & 2
    p.write(0xFF40, 0)
    p.write(0xFF0F, 0)
    p.write(0xFF41, 0x78)
    p.tick(4)
    assert not p.stat_line and not p.mirror[0xFF0F] & 2


def test_combined_mode_and_coincidence_sources_block_repeated_irqs():
    # Original bounded version of Mooneye's independently measured blocking case.
    p = Peripherals(dmg_io=True)
    p.write(0xFF40, 0x80)
    p.write(0xFF41, 0x78)
    p.write(0xFF0F, 0)
    for line in range(8):
        p.write(0xFF45, line)
        p.tick(456)
        assert not p.mirror[0xFF0F] & 2


def test_emitted_stat_write_requests_next_irq_and_replays_transient(tmp_path):
    from qwengameboy import checkpoint
    from qwengameboy import core as k
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    c = k.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    weights = emit(c)
    program = bytes([0xE0, 0x41, 0x76])
    initial = {k.STATUS: 1, k.IE: 2, k.SPLO: 0xFE, k.SPHI: 0xFF}
    memory = {0xFF40: 0x80, 0xFF45: 255, 0xFF41: 0x82}
    m = Machine(c, weights, program, initial, memory, timing="reads")
    reference = oracle(program, initial, memory, dmg_io=True)
    bus = PhaseBus(reference.bus.rom, dmg_io=True)
    bus.ram, bus.eram = reference.bus.ram, reference.bus.eram
    reference.bus = bus
    for e, _ in m.input_trace:
        if e.address >= 0:
            bus.ram[e.address] = e.value

    def checked():
        offset, start = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        bus.begin(m.input_trace[offset:], start)
        compare(list(m.commits[-1]), reference)
        bus.finish(fields[k.CYCLES])
        return fields

    fields = checked()
    assert fields[k.IF] == 2 and fields[k.CYCLES] == 12
    assert m.host.stat_write_until == 16 and m.host.stat_line
    path = tmp_path / "stat-transient.safetensors"
    checkpoint.save_snapshot(m.snapshot(), path)
    fields = checked()
    assert fields[k.PCLO] == 0x48 and fields[k.CYCLES] == 20 and fields[k.IF] == 0
    expected = m.snapshot()
    m.restore(checkpoint.load_snapshot(path))
    replay, _ = m.instruction()
    assert replay == fields
    assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
    assert m.phase_tokens == expected["phase_tokens"] and m.host.snapshot() == expected["host"]
    with pytest.raises(ValueError, match="incompatible"):
        m.host.restore({"version": 5, "state": {}})
