"""Original fixtures for pinned Mooneye DMA observations; not upstream ROMs."""

import pytest

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def test_delayed_start_restart_and_pending_snapshot():
    p = Peripherals()
    p.mirror[0xC000:0xC0A0] = bytes([0x31]) * 160
    p.mirror[0xD000:0xD0A0] = bytes([0x72]) * 160
    p.write(0xFF46, 0xC0)
    p.tick(4)
    assert p.bus_flags() & 1 == 0 and p.dma_index == 160
    saved = p.snapshot()
    p.tick(4)
    assert p.bus_flags() & 1 and p.dma_index == 0
    p.tick(4)
    assert p.mirror[0xFE00] == 0x31 and p.dma_index == 1
    p.write(0xFF46, 0xD0)
    p.tick(4)
    assert p.mirror[0xFE01] == 0x31 and p.dma_source == 0xC000
    p.tick(4)
    assert p.mirror[0xFE02] == 0x31 and p.dma_source == 0xD000 and p.dma_index == 0
    p.tick(640)
    assert p.mirror[0xFE00:0xFEA0] == bytes([0x72]) * 160
    p.restore(saved)
    p.tick(644)
    assert p.dma_index == 160 and p.mirror[0xFE00:0xFEA0] == bytes([0x31]) * 160


@pytest.fixture(
    scope="module",
    params=[(False, "legacy"), (False, "dmg"), (True, "legacy"), (True, "dmg")],
    ids=("end-of-M-legacy", "end-of-M-dmg", "start-of-M-legacy", "start-of-M-dmg"),
)
def compiled(request):
    c = k.compile_core(
        k.DEFAULT_PAGES
        + tuple((a, "ram") for a in (0xC080, 0xFE80, 0xDE00, 0xDE80, 0xDF00, 0xDF80)),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=request.param[0],
    )
    return c, emit(c), request.param[1]


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("extra_nop,expected", [(False, 255), (True, 1)])
def test_actual_dma_end_boundary_matches_hardware_observations(
    compiled, restart, extra_nop, expected
):
    c, w, dma_timing = compiled
    code = b"\xe0\x46" + (bytes(7) + b"\xe0\x46" if restart else b"")
    code += b"\x05\x20\xfd" + (b"\0" if extra_nop else b"") + b"\x7e\x10\0"
    memory = dict(enumerate(code, 0xFF80)) | {0xC000 + i: 1 for i in range(160)}
    initial = {k.PCHI: 0xFF, k.PCLO: 0x80, k.H: 0xFE, k.B: 40, k.A: 0xC0}
    m = Machine(c, w, b"", initial=initial, memory=memory, timing="reads", dma_timing=dma_timing)
    reference = oracle(b"", initial, memory, dmg_io=True)
    bus = PhaseBus(reference.bus.rom, dmg_io=True, bus_start=c.tables["bus_start"])
    bus.__dict__.update(reference.bus.__dict__)
    reference.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(100):
        offset, cycle = len(m.input_trace), m.host.cycle
        fields, _ = m.instruction()
        bus.begin(m.input_trace[offset:], cycle)
        compare(list(m.commits[-1]), reference)
        bus.finish(fields[k.CYCLES])
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("DMA hardware-observation fixture budget exceeded")
    assert fields[k.A] == expected
    reads = [e.cycle for e, _ in m.input_trace if e.address == -3 and e.value == k.SAMPLE]
    edge = -4 if c.tables["bus_start"] else 0
    assert reads == [(12 + (40 if restart else 0)) + 644 + (4 if extra_nop else 0) + edge]


@pytest.mark.parametrize("page", [0xFE, 0xFF])
def test_actual_high_dma_sources_use_wram_and_require_compiled_storage(compiled, page):
    c, w, dma_timing = compiled
    code = bytes([0xE0, 0x46, 0x05, 0x20, 0xFD, 0, 0x7E, 0x10, 0])
    source = (page - 0x20) << 8
    memory = dict(enumerate(code, 0xFF80)) | {source + i: (i + 1) & 255 for i in range(160)}
    m = Machine(
        c,
        w,
        b"",
        initial={k.PCHI: 0xFF, k.PCLO: 0x80, k.H: 0xFE, k.B: 40, k.A: page},
        memory=memory,
        timing="reads",
        dma_timing=dma_timing,
    )
    fields = m.run(100)
    assert fields[k.A] == 1
    assert m.host.mirror[0xFE00:0xFEA0] == bytes((i + 1) & 255 for i in range(160))
    # Qualification must inspect the effective WRAM source, not OAM/IO pages.
    with pytest.raises(RuntimeError, match="DMA source requires"):
        m.validate_dma_source(0xFD, m.mapper_fields)


def test_actual_pending_dma_disk_snapshot(compiled, tmp_path):
    c, w, dma_timing = compiled
    code = bytes([0xE0, 0x46, 0, 0, 0x7E, 0x10, 0])
    m = Machine(
        c,
        w,
        b"",
        initial={k.PCHI: 0xFF, k.PCLO: 0x80, k.H: 0xFE, k.A: 0xC0},
        memory=dict(enumerate(code, 0xFF80)) | {0xC000: 42},
        timing="reads",
        dma_timing=dma_timing,
    )
    m.instruction()
    assert m.host.dma_pending_source == 0xC000
    assert m.host.dma_start_cycle == (16 if c.tables["bus_start"] else 20)
    path = tmp_path / "pending-dma.safetensors"
    checkpoint.save_snapshot(m.snapshot(), path)
    assert m.run()[k.A] == 255
    wanted = m.snapshot()
    m.restore(checkpoint.load_snapshot(path))
    assert m.host.cycle == 12 and m.host.dma_index == 160
    assert m.run()[k.A] == 255
    assert m.host.snapshot() == wanted["host"] and m.commits == wanted["commits"]
    assert m.input_trace == wanted["inputs"] and m.phase_tokens == wanted["phase_tokens"]
