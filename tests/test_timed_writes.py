import pytest

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.circuit import STEP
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
        timed_writes=True,
    )
    return c, emit(c)


@pytest.mark.parametrize("dot,expected", [(72, 1), (244, 42)])
def test_write_permission_at_actual_write_not_opcode_fetch(compiled, dot, expected):
    c, w = compiled
    m = Machine(
        c,
        w,
        bytes([0x77, 0x7E, 0x10, 0]),
        initial={k.H: 0x80, k.A: 42},
        memory={0x8000: 1},
        timing="reads",
    )
    m.host.write(0xFF40, 0x80)
    m.inject(m.host.tick(dot))
    fields, _ = m.instruction()
    assert fields[k.CYCLES] == 8 and m.host.mirror[0x8000] == expected
    offset = len(m.host.events)
    m.host.write(0xFF40, 0)
    m.inject(m.host.events[offset:])
    m.run()
    assert m.host.cycle == dot + 20
    assert m.commits[-2][k.FIELDS.index(k.A)] % 256 == expected


def test_early_irq_ack_preserves_reassertion_during_service(compiled):
    c, w = compiled
    m = Machine(
        c,
        w,
        bytes(128),
        initial={k.STATUS: 1, k.IF: 4, k.IE: 4, k.SPLO: 0x40, k.SPHI: 0xC0},
        timing="reads",
    )
    m.host.reload_delay = 4
    fields, _ = m.instruction()
    assert fields[k.PCLO] == 0x50 and fields[k.CYCLES] == 20
    assert fields[k.ACK] == 0 and fields[k.IF] == 4 and m.host.mirror[0xFF0F] == 4
    assert [(e.cycle, e.value) for e, _ in m.input_trace if e.source == "compiled-write-phase"] == [
        (12, k.WRITE_PHASE),
        (16, k.WRITE2_PHASE),
    ]
    assert (0, k.token(k.PHASE_ACK, 0)) in m.phase_tokens


def test_if_write_does_not_erase_irq_between_two_writes(compiled):
    c, w = compiled
    m = Machine(c, w, bytes([0x08, 0x0F, 0xFF]), initial={k.IF: 4}, timing="reads")
    m.host.reload_delay = 18
    fields, _ = m.instruction()
    assert fields[k.CYCLES] == 20 and fields[k.IF] == m.host.mirror[0xFF0F] == 4


def test_dma_blocks_ie_phase_write_but_not_preceding_hram_write(compiled):
    c, w = compiled
    code = bytes([0x08, 0xFE, 0xFF, 0x10, 0])
    m = Machine(
        c,
        w,
        b"",
        initial={k.IE: 4, k.PCLO: 0x80, k.PCHI: 0xFF, k.SPLO: 0x34, k.SPHI: 0x12},
        memory=dict(enumerate(code, 0xFF80)),
        timing="reads",
    )
    m.host.dma_source, m.host.dma_index = 0xC000, 0
    fields, _ = m.instruction()
    assert fields[k.IE] == m.host.mirror[0xFFFF] == 4
    assert m.host.mirror[0xFFFE] == 0x34


def test_write_phases_match_reference_and_disk_replay_mid_record(compiled, tmp_path):
    c, w = compiled
    program = bytes([0x31, 0x40, 0xC0, 0x3E, 42, 0xF5, 0xAF, 0xF1, 0x76])
    m = Machine(c, w, program, timing="reads")
    m.instruction()
    m.instruction()
    # PUSH is already performed by phase tokens before the final CPU fields.
    m.prepare_reads()
    assert len(m.phase_attempts) == len(m.phase_writes) == 2
    m.backend.forward(STEP)
    for _ in range(2):
        t = m.backend.next_token
        m.decoder.append(t)
        m.backend.forward(t)
    p = tmp_path / "write-phase.safetensors"
    checkpoint.save_snapshot(m.snapshot(), p)
    m.run()
    wanted = m.snapshot()
    assert compare([t for r in m.commits for t in r], oracle(program)) == 6
    m.restore(checkpoint.load_snapshot(p))
    m.run()
    assert m.commits == wanted["commits"] and m.host.snapshot() == wanted["host"]


def test_dma_start_delay_allows_second_write_and_snapshot_does_not_restart(compiled):
    c, w = compiled
    code = bytes([0x08, 0x46, 0xFF, 0x06, 40, 0x05, 0x20, 0xFD, 0xF0, 0x47, 0x10, 0])
    memory = (
        dict(enumerate(code, 0xFF80))
        | {0xC000 + i: (i * 37) & 255 for i in range(160)}
        | {0xFF47: 0xE4}
    )
    m = Machine(
        c,
        w,
        b"",
        initial={k.PCLO: 0x80, k.PCHI: 0xFF, k.SPLO: 0xC0, k.SPHI: 0x80},
        memory=memory,
        timing="reads",
    )
    m.prepare_reads()
    m.backend.forward(STEP)
    for _ in range(2):
        t = m.backend.next_token
        m.decoder.append(t)
        m.backend.forward(t)
    saved = m.snapshot()
    fields, _ = m.instruction()
    assert fields[k.CYCLES] == 20 and m.host.mirror[0xFF47] == 0x80
    assert m.host.dma_index == 160 and m.host.dma_start_cycle == 24
    m.restore(saved)
    m.instruction()
    assert m.host.dma_index == 160 and m.host.dma_start_cycle == 24
    fields = m.run()
    assert fields[k.A] == 0x80 and m.host.dma_index == 160
    assert m.host.mirror[0xFE00:0xFEA0] == bytes((i * 37) & 255 for i in range(160))


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_stock_hf_actual_write_load_and_early_irq_ack(bus_start):
    import torch
    from test_timed_reads import static_record

    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.weights import emit as dense

    torch.set_num_threads(1)
    c = k.compile_core(
        ((0, "rom"), (0xC000, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    model, _ = dense(c)

    class Pair:
        def __init__(self):
            self.native = NativeExecutor(model)
            self.cache = None

        @property
        def next_token(self):
            return self.native.next_token

        @torch.inference_mode()
        def feed(self, tokens):
            output = model(torch.tensor([tokens]), past_key_values=self.cache, use_cache=True)
            self.cache = output.past_key_values
            top = torch.topk(output.logits[0, -1].float(), 2)
            assert torch.isfinite(top.values).all() and top.values[0] > top.values[1]
            for t in tokens:
                self.native.forward(t)
            assert int(top.indices[0]) == self.next_token

        def forward(self, token):
            self.feed([token])

    program = bytes([0x77, 0x7E, 0x76])
    initial, memory = {k.A: 42, k.H: 0xC0}, {0xC000: 1}
    pair = Pair()
    pair.feed(k.seed(program, initial, memory)[:-1])
    reference = oracle(program, initial, memory)
    for _ in range(2):
        record = static_record(pair, fetches=True, writes=True)
        assert compare(record, reference) == 1
    assert reference.a == reference.bus.ram[0xC000] == 42
    pair = Pair()
    initial = {k.STATUS: 1, k.IF: 4, k.IE: 4, k.SPLO: 0x40, k.SPHI: 0xC0}
    pair.feed(k.seed(b"\0", initial)[:-1])
    record = static_record(pair, fetches=True, writes=True)
    assert compare(record, oracle(b"\0", initial)) == 1
    pair = Pair()
    program, initial = bytes([0xF0, 0x0F]), {k.IF: 3}
    pair.feed(k.seed(program, initial)[:-1])
    record = static_record(pair, fetches=True, writes=True)
    reference = oracle(program, initial, dmg_io=True)
    assert compare(record, reference) == 1 and reference.a == 0xE3


def test_phase_mapper_writes_and_initial_dma_mirror():
    pages = k.DEFAULT_PAGES + ((0xFE80, "ram"),) + tuple((0xA000, f"eram{i}") for i in range(4))
    c = k.compile_core(
        pages,
        rom_size=65536,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
    )
    w = emit(c)
    rom = bytearray(b"".join(bytes([0x20 + i]) * 16384 for i in range(4)))
    code = bytes(
        [
            0x3E,
            2,
            0xEA,
            0,
            0x20,
            0xFA,
            0,
            0x40,
            0xEA,
            0,
            0xC0,
            0x3E,
            10,
            0xEA,
            0,
            0,
            0x3E,
            1,
            0xEA,
            0,
            0x40,
            0x3E,
            42,
            0xEA,
            0,
            0xA0,
            0xFA,
            0,
            0xA0,
            0x10,
            0,
        ]
    )
    rom[: len(code)] = code
    m = Machine(c, w, rom, timing="reads")
    reference = oracle(bytes(rom), mapper="mbc3")
    for _ in range(30):
        fields, _ = m.instruction()
        compare(list(m.commits[-1]), reference)
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("mapper fixture instruction budget exhausted")
    assert fields[k.A] == 42 and m.host.mirror[0xC000] == 0x22
    assert m.eram[8192] == 42
    # Initial bank selection must qualify the render/DMA mirror before the
    # first instruction, not after a later generated mapper record.
    code = bytes([0xFA, 0, 0xA0, 0xFA, 0, 0x40, 0x3E, 0x40, 0xE0, 0x46, 0])
    initial = {k.PCLO: 0x80, k.PCHI: 0xFF, k.ROMBANK: 3, k.RAMBANK: 2, k.RAMENABLE: 1}
    m = Machine(
        c,
        w,
        rom,
        initial=initial,
        memory=dict(enumerate(code, 0xFF80)) | {0xA000: 7},
        timing="reads",
    )
    assert m.host.mirror[0x4000] == 0x23 and m.host.mirror[0xA000] == 7
    assert m.instruction()[0][k.A] == 7
    assert m.instruction()[0][k.A] == 0x23
    for _ in range(5):
        m.instruction()
    assert m.host.mirror[0xFE00] == 0x23 and m.host.dma_index == 1
