"""Line-153 relative IO edges against pinned independent DMG-B peripherals."""

import copy

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_reference import SameBoyReference


def cartridge(lyc):
    data = bytearray(32768)
    code = bytes([0xF3, 0x3E, lyc, 0xE0, 0x45, 0x3E, 0x40, 0xE0, 0x41, 0, 0xAF, 0xE0, 0x0F, 0x76])
    data[0x100 : 0x100 + len(code)] = code
    return bytes(data)


def host(lyc):
    p = Peripherals(dmg_io=True)
    p.write(0xFF45, lyc)
    p.write(0xFF40, 0x80)
    p.write(0xFF41, 0x40)
    p.write(0xFF0F, 0)
    p.tick(153 * 456)
    return p


@pytest.mark.parametrize("lyc", [0, 153, 152])
def test_line153_visible_edges_match_independent_single_t_reference(sources, lyc):  # noqa: F811
    independent = SameBoyReference(cartridge(lyc), sources)
    try:
        with pytest.raises(ValueError, match="genuine guest HALT"):
            independent.halted_ppu_trace(1)
        for value in (True, 0, 4097):
            with pytest.raises(ValueError, match="T-cycles"):
                independent.halted_ppu_trace(value)
        for n in range(40000):
            independent.step()
            if n % 64 == 0 and independent.memory()[0xFF44] == 152:
                break
        else:
            raise AssertionError("independent line-152 guest budget exceeded")
        calls = independent.run_calls
        start = independent.stats()["clock_8mhz"]
        samples = independent.halted_ppu_trace(1024)
        assert independent.run_calls == calls
        assert independent.stats()["clock_8mhz"] == start + 2048
        origin = next(i for i, row in enumerate(samples) if row[0] == 153)
        expected = [
            (ly, stat, irq & 3, bool(latch))
            for ly, stat, irq, latch in samples[origin : origin + 25]
        ]
    finally:
        independent.close()
    p = host(lyc)
    actual = []
    for _ in range(25):
        actual.append((p.mirror[0xFF44], p.mirror[0xFF41], p.mirror[0xFF0F] & 3, p.lyc_line))
        p.tick(1)
    assert actual == expected


def test_line153_snapshot_retains_irq_latch_when_coincidence_bit_is_clear():
    p = host(153)
    p.tick(7)
    assert not p.mirror[0xFF41] & 4 and p.lyc_line and p.stat_line
    p.write(0xFF0F, 0)
    saved = p.snapshot()
    p.update_stat()
    assert not p.mirror[0xFF0F] & 2  # Held IRQ line cannot request again.
    p.tick(3)
    assert not p.lyc_line and not p.stat_line
    p.write(0xFF45, 0)
    assert p.mirror[0xFF0F] & 2 and p.lyc_line and p.stat_line
    expected = p.snapshot()
    p.restore(saved)
    p.update_stat()
    p.tick(3)
    p.write(0xFF45, 0)
    assert p.snapshot() == expected
    ambiguous = copy.deepcopy(saved)
    ambiguous["version"] = 8
    del ambiguous["state"]["lyc_line"]
    before = p.snapshot()
    with pytest.raises(ValueError, match="LYC latch"):
        p.restore(ambiguous)
    assert p.snapshot() == before
    stable = copy.deepcopy(expected)
    stable["version"] = 8
    del stable["state"]["lyc_line"]
    p.restore(stable)
    assert p.snapshot() == expected
    for value in (0, 1, None):
        invalid = copy.deepcopy(expected)
        invalid["state"]["lyc_line"] = value
        with pytest.raises(ValueError, match="invalid LYC latch"):
            p.restore(invalid)
        assert p.snapshot() == expected
    missing = copy.deepcopy(expected)
    del missing["state"]["lyc_line"]
    with pytest.raises(ValueError, match="missing the active LYC latch"):
        p.restore(missing)
    assert p.snapshot() == expected


def test_reference_single_t_clock_matches_ordinary_halted_steps(sources):  # noqa: F811
    peers = [SameBoyReference(cartridge(0), sources) for _ in range(2)]
    try:
        for peer in peers:
            for _ in range(9):
                peer.step()
        # Both guests really executed HALT; neither adapter injects CPU state.
        peers[0].halted_ppu_trace(1024)
        for _ in range(256):
            assert peers[1].step() == 8  # The adapter counts 8 MHz clocks.
        assert peers[0].memory() == peers[1].memory()
        assert peers[0].pixels() == peers[1].pixels()
        assert peers[0].stats() == peers[1].stats()
    finally:
        for peer in peers:
            peer.close()
    with pytest.raises(RuntimeError, match="closed"):
        peers[0].halted_ppu_trace(1)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_emitted_line153_read_irq_and_disk_replay(bus_start, tmp_path):
    from qwengameboy import checkpoint
    from qwengameboy import core as k
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.idle_cache import same_state
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    compiled = k.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    data = bytearray(128)
    data[:4] = bytes([0x7E, 0xEA, 0, 0xC0])  # Read STAT, then preserve it in WRAM.
    data[0x48:0x4F] = bytes([0x3E, 0x42, 0xEA, 1, 0xC0, 0x10, 0])
    data = bytes(data)
    initial = {k.H: 0xFF, k.L: 0x41, k.STATUS: 1, k.IE: 2, k.SPLO: 0xFE, k.SPHI: 0xFF}
    memory = {0xFF40: 0x80, 0xFF41: 0x40, 0xFF44: 153, 0xFF45: 0}
    m = Machine(compiled, emit(compiled), data, initial, memory, timing="reads")
    # Declared synthetic entry, anchored to the independently observed LY edge.
    # This is not a prepared commercial-ROM or continuous-boot proof.
    m.host.ly, m.host.lcd_dot = 153, 0
    m.host.lyc_line = False
    before = len(m.host.events)
    m.host.update_stat()
    m.inject(m.host.events[before:])
    reference = oracle(data, initial, memory, dmg_io=True)
    reference.bus = PhaseBus(reference.bus.rom, dmg_io=True, bus_start=bus_start)
    reference.bus.ram[:] = m.host.mirror

    def checked():
        offset, start = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        reference.bus.begin(m.input_trace[offset:], start)
        compare(list(m.commits[-1]), reference)
        reference.bus.finish(fields[k.CYCLES])
        return fields

    first = checked()
    assert first[k.A] == 0xC1 and m.host.lcd_dot == 8
    assert not m.host.lyc_line
    path = tmp_path / "lyc153-gap.safetensors"
    checkpoint.save_snapshot(m.snapshot(), path)
    irq = False
    for _ in range(8):
        fields = checked()
        if fields[k.CONTROL] & 16:
            assert fields[k.PCLO] == 0x48 and fields[k.PCHI] == fields[k.ACK] == 0
            irq = True
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("emitted line-153 interrupt fixture budget exceeded")
    assert irq and reference.stopped
    assert m.host.mirror[0xC000:0xC002] == bytes([0xC1, 0x42])
    assert any(e.cycle == 10 and e.address == 0xFF0F and e.value & 2 for e in m.host.events)
    expected = m.snapshot()
    m.restore(checkpoint.load_snapshot(path))
    for _ in range(len(expected["commits"]) - 1):
        m.instruction()
    assert same_state(expected["cpu"], m.backend)
    assert m.commits == expected["commits"] and m.phase_tokens == expected["phase_tokens"]
    assert m.input_trace == expected["inputs"] and m.host.snapshot() == expected["host"]
