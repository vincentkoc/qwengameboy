import pytest

from qwengameboy import core
from qwengameboy.bootproof import validate
from qwengameboy.core_validate import oracle
from qwengameboy.machine import Machine
from qwengameboy.peripherals import Link, Peripherals
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def started(sc=0x81):
    p = Peripherals()
    p.write(0xFF01, 0xA5)
    p.write(0xFF02, sc)
    return p


def test_disconnected_internal_clock_pullup_complete_and_snapshot():
    p = started()
    for expected in (0x4B, 0x97, 0x2F):
        p.tick(512)
        assert p.mirror[0xFF01] == expected
    saved = p.snapshot()
    for expected in (0x5F, 0xBF, 0x7F, 0xFF):
        p.tick(512)
        assert p.mirror[0xFF01] == expected and p.mirror[0xFF02] & 128
    p.tick(511)
    assert not p.mirror[0xFF0F] & 8
    p.tick(1)
    assert p.serial_bits == 8 and p.mirror[0xFF01] == 255
    assert not p.mirror[0xFF02] & 128 and p.mirror[0xFF0F] & 8
    wanted = p.snapshot()
    p.restore(saved)
    p.tick(5 * 512)
    assert p.snapshot() == wanted
    assert [e.cycle for e in p.events if e.source == "serial" and e.address == 0xFF0F] == [4096]


def test_unclocked_external_wait_and_open_peer_use_same_edge_order():
    external = started(0x80)
    external.tick(8192)
    assert external.serial_bits == 0 and external.mirror[0xFF01] == 0xA5
    assert external.mirror[0xFF02] & 128 and not external.mirror[0xFF0F] & 8
    alone, wired = started(), started()
    link = Link(wired, Peripherals())
    alone.tick(4096)
    link.tick(4096)
    assert link.edges == 8 and alone.snapshot() == wired.snapshot()


def test_legacy_inactive_admission_and_ambiguous_active_rejection():
    p = Peripherals()
    saved = p.snapshot()
    saved["version"] = 6
    p.restore(saved)
    assert p.snapshot()["version"] == 13
    p = started()
    before = p.snapshot()
    saved = p.snapshot()
    saved["version"] = 6
    with pytest.raises(ValueError, match="legacy active serial"):
        p.restore(saved)
    assert p.snapshot() == before


def test_actual_emitted_standalone_serial_halt_irq_and_received_byte():
    c = core.compile_core(
        rom_size=32768,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    data = bytearray(32768)
    data[:16] = bytes(
        [0x3E, 0xA5, 0xE0, 1, 0x3E, 0x81, 0xE0, 2, 0x76, 0xF0, 1, 0xEA, 0, 0xC0, 0x10, 0]
    )
    data[0x58] = 0xD9
    data = bytes(data)
    initial = {core.IF: 0, core.IE: 8, core.STATUS: 1, core.SPLO: 254, core.SPHI: 255}
    m = Machine(c, emit(c), data, initial, timing="reads")
    saved = m.snapshot()
    saved["host"]["version"] = 6
    saved["host"]["state"]["mirror"][0xFF02] = 0x81
    saved["cpu"]["position"] += 1
    position, epoch, host = m.backend.position, m.inference_epoch, m.host.snapshot()
    with pytest.raises(ValueError, match="legacy active serial"):
        m.restore(saved)
    assert (m.backend.position, m.inference_epoch, m.host.snapshot()) == (position, epoch, host)
    ref = oracle(data, initial, mapper="mbc3", dmg_io=True)
    bus = PhaseBus(data, "mbc3", dmg_io=True)
    bus.__dict__.update(ref.bus.__dict__)
    ref.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    report = validate(m, data, 1200, reference=ref, idle_cache=True)
    assert report["stop_reason"] == "guest_stop" and report["memoized_instructions"] > 0
    assert ref.a == ref.bus.ram[0xC000] == m.host.mirror[0xC000] == 255
    assert m.host.serial_bits == 8 and m.host.mirror[0xFF02] == 1
    assert [e.cycle for e in m.host.events if e.address == 0xFF02 and e.source == "serial"] == [
        4136
    ]
    assert not ref.bus.ram[0xFF0F] & 8  # Actual compiled IRQ ACK and RETI executed.
    print(
        {
            key: report[key]
            for key in ("instructions", "t_cycles", "memoized_instructions", "trace_sha256")
        }
    )
