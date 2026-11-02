"""Original guest LY polling across physical LCD power and scanline edges."""

import pytest
from test_off_start import checked, prepare
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.off_start import create, new_reference
from qwengameboy.sameboy_compare import SameBoyCompare
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(delay, restart=False):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x147], data[0x149] = 0x13, 3
    code = b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff\x3e\x80\xe0\x40"
    code += bytes(delay)
    if restart:
        code += b"\xf0\x44" * 64 + b"\xaf\xe0\x40\x00\x00\x3e\x80\xe0\x40"
    code += b"\xf0\x44" * 32 + b"\x18\xbe"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.fixture(scope="module")
def bank():
    compiled = k.compile_core(
        rom_size=32768,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        split_bus=True,
        feedback=True,
        phase_feedback=True,
        lcd_power_edges=True,
    )
    return compiled, compact(emit(compiled))


@pytest.mark.parametrize("delay,restart", [(0, False), (1, False), (2, False), (2, True)])
def test_actual_ly_polling_matches_sameboy(sources, bank, delay, restart, tmp_path):  # noqa: F811
    data = cartridge(delay, restart)
    probe = SameBoyReference(data, sources)
    try:
        source = prepare(probe, data, 0x154)
        machine = create(*bank, data, source)
        reference = new_reference(machine, data, source)
        checker = SameBoyCompare(probe, source["reference_clock"]["clock_8mhz"])
        saved = tmp_path / "power-edge.safetensors"
        for n in range(500):
            fields = checked(machine, reference)
            checker.check(machine, fields)
            if n == 5 and delay == 2:
                save_validated(machine, reference, data, saved)
        assert machine.host.mirror[0xFF44] >= 10
        if delay == 2:
            other = create(*bank, data, source)
            other_ref = restore_validated(other, data, saved)
            assert other_ref.bus.lcd_power_edges
            while len(other.commits) < len(machine.commits):
                checked(other, other_ref)
            assert same_state(machine.backend.snapshot(), other.backend)
            assert machine.host.snapshot() == other.host.snapshot()
            assert machine.input_trace == other.input_trace
            assert machine.phase_tokens == other.phase_tokens
            assert machine.commits == other.commits
    finally:
        probe.close()


def test_power_edge_guards_before_compilation():
    for options in (
        {"lcd_power_edges": 1},
        {"lcd_power_edges": True},
        {"lcd_power_edges": True, "dmg_io": True},
    ):
        with pytest.raises(ValueError, match="LCD power edges"):
            k.compile_core(**options)


def test_stock_hf_power_only_gate_matches_native():
    import torch
    from test_timed_reads import static_record

    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.weights import emit as dense

    torch.set_num_threads(1)
    compiled = k.compile_core(
        ((0, "rom"), (0xFF00, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        lcd_power_edges=True,
    )
    model, _ = dense(compiled)

    class Pair:
        def __init__(self):
            self.native, self.cache, self.schedules = NativeExecutor(model), None, []

        @property
        def next_token(self):
            return self.native.next_token

        @torch.inference_mode()
        def feed(self, tokens):
            out = model(torch.tensor([tokens]), past_key_values=self.cache, use_cache=True)
            self.cache = out.past_key_values
            for token in tokens:
                if token // 256 in (k.WRITE_TIME, k.WRITE2_TIME):
                    self.schedules.append((token // 256, token % 256))
                self.native.forward(token)
            top = torch.topk(out.logits[0, -1].float(), 2)
            assert torch.isfinite(top.values).all() and top.values[0] > top.values[1]
            assert int(top.indices[0]) == self.next_token

        def forward(self, token):
            self.feed([token])

    # Pure off, unchanged, and pure on use 7/8/7. Changing other bits, writing
    # the adjacent register and the second write of LD (a16),SP remain distinct.
    program = bytes.fromhex("e040 e040 3e91 e040 3e10 e040 e041 0840ff 083fff")
    initial = {k.A: 0x11, k.SPLO: 0x90, k.SPHI: 0x10}
    memory = {0xFF40: 0x91}
    pair = Pair()
    pair.feed(k.seed(program, initial, memory)[:-1])
    reference = oracle(program, initial, memory, dmg_io=True)
    for _ in range(9):
        assert compare(static_record(pair, fetches=True, writes=True), reference) == 1
    assert pair.schedules == [
        (family, when)
        for first, second in (
            (7, 0),
            (8, 0),
            (0, 0),
            (7, 0),
            (0, 0),
            (8, 0),
            (8, 0),
            (11, 16),
            (12, 15),
        )
        for family, when in ((k.WRITE_TIME, first), (k.WRITE2_TIME, second))
    ]
