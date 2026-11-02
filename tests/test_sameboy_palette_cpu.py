"""Actual DMG palette strobes, raster pixels and continuation, with original guests."""

import pytest
from test_off_start import prepare
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.core_validate import compare
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import create, new_reference
from qwengameboy.sameboy_compare import SameBoyCompare
from qwengameboy.sameboy_ppu import generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(delay):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x147], data[0x149] = 0x13, 3
    data[0x40] = 0xD9
    code = b"\xf3\x3e\x11\xe0\x40"
    code += b"\xaf\xe0\x0f\xe0\xff\x3e\xff\xe0\x47\x31\x80\xc0"
    code += b"\x3e\x01\xe0\xff\x3e\x91\xe0\x40\xfb\x00\x76"
    code += b"\xf3\xaf\xe0\xff"
    code += b"\xf0\x44\xfe\x00\x20\xfa\xf0\x44\xfe\x03\x20\xfa"
    code += bytes(delay) + b"\x3e\xe4\xe0\x47\xf0\x47\xea\x00\xc0\x76\x18\xfd"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.fixture(scope="module")
def bank():
    compiled = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"),),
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
        dmg_palette_edges=True,
    )
    return compiled, compact(emit(compiled))


@pytest.mark.parametrize("delay", [16, 18])
def test_actual_palette_raster_clock_pixels_and_disk(sources, bank, delay, tmp_path):  # noqa: F811
    data = cartridge(delay)
    probe = SameBoyReference(data, sources)
    tape = other_tape = None
    try:
        probe.begin_write_trace(capacity=1024)
        source = prepare(probe, data, 0x155)
        machine = create(*bank, data, source)
        machine.enable_halt_io()
        ref = new_reference(machine, data, source)
        tape = native_tape(machine, atomic=True)
        checker = SameBoyCompare(probe, source["reference_clock"]["clock_8mhz"])
        saved = tmp_path / "after-palette.safetensors"
        frames = []
        for _ in range(40000):
            offset, cycle = len(machine.input_trace), machine.host.cycle
            fields, _ = tape.step()
            ref.bus.begin(machine.input_trace[offset:], cycle)
            compare(machine.commits[-1], ref)
            ref.bus.finish(fields[k.CYCLES])
            checker.check(machine, fields)
            if (
                fields[k.CONTROL] & 1
                and fields[k.MLO] == 0x47
                and fields[k.MHI] == 0xFF
                and fields[k.MVAL] == 0xE4
            ):
                save_validated(machine, ref, data, saved)
            if machine.host.completed_frames > len(frames):
                assert machine.host.last_frame == probe.pixels()
                frames.append(machine.host.last_frame)
                if len(frames) == 2:
                    break
        else:
            pytest.fail("original palette guest exceeded its frame budget")
        assert machine.host.mirror[0xC000] == 0xE4
        assert machine.memoized_forwards > 0 and checker.halt_irq_groups == 1
        writes = generated_writes(machine.phase_tokens, machine.host.cycle)
        enable = next(c for c, a, v in writes if a == 0xFF40 and v == 0x91)
        edge = next(c for c, a, v in writes if a == 0xFF47 and v == 0xE4)
        origin = enable + 70222 + 455 + 2 * 456
        split = edge + 1 - origin - 93
        assert 0 < split < 160
        expected = bytes(
            3 if y < 3 or y == 3 and x < split else 0 for y in range(144) for x in range(160)
        )
        assert frames == [bytes(23040), expected]
        c_edges = [e for e in probe.write_trace() if e["address"] == 0xFF47][-2:]
        assert [
            (e["clock_8mhz"] - source["reference_clock"]["clock_8mhz"], e["value"]) for e in c_edges
        ] == [(edge * 2, 255), ((edge + 1) * 2, 0xE4)]
        other = create(*bank, data, source)
        other_ref = restore_validated(other, data, saved)
        assert other_ref.bus.dmg_palette_edges
        other_tape = native_tape(other, atomic=True)
        while len(other.commits) < len(machine.commits):
            offset, cycle = len(other.input_trace), other.host.cycle
            fields, _ = other_tape.step()
            other_ref.bus.begin(other.input_trace[offset:], cycle)
            compare(other.commits[-1], other_ref)
            other_ref.bus.finish(fields[k.CYCLES])
        assert same_state(machine.backend.snapshot(), other.backend)
        assert machine.host.snapshot() == other.host.snapshot()
        assert machine.input_trace == other.input_trace
        assert machine.phase_tokens == other.phase_tokens
        assert machine.commits == other.commits
        print(
            {
                "records": len(machine.commits),
                "frames": len(frames),
                "split_x": split,
                "replayed_forwards": machine.memoized_forwards,
            }
        )
    finally:
        if tape:
            tape.detach()
        if other_tape:
            other_tape.detach()
        probe.close()


def test_palette_profile_guards():
    for options in ({"dmg_palette_edges": 1}, {"dmg_palette_edges": True}):
        with pytest.raises(ValueError, match="DMG palette edges"):
            k.compile_core(**options)


def test_linked_palette_profile_rejects_before_clock_or_model_use():
    from types import SimpleNamespace

    from qwengameboy.async_link import PhasedLinkedMachines
    from qwengameboy.phased_link import PhasedPair

    for cls in (PhasedLinkedMachines, PhasedPair):
        peers = [
            SimpleNamespace(
                host=SimpleNamespace(cycle=0),
                compiled=SimpleNamespace(tables={"dmg_palette_edges": True}),
            )
            for _ in range(2)
        ]
        with pytest.raises(ValueError, match="not qualified for linked scheduling"):
            cls(*peers)
        assert all(peer.host.cycle == 0 for peer in peers)


def test_stock_hf_palette_schedules_and_both_store_slots():
    import torch
    from test_timed_reads import static_record

    from qwengameboy.core_validate import oracle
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
        dmg_palette_edges=True,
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
                    self.schedules.append(token % 256)
                self.native.forward(token)
            top = torch.topk(out.logits[0, -1].float(), 2)
            assert torch.isfinite(top.values).all() and top.values[0] > top.values[1]
            assert int(top.indices[0]) == self.next_token

        def forward(self, token):
            self.feed([token])

    program = bytes.fromhex("e047 0848ff")
    initial, memory = {k.A: 2, k.SPLO: 1, k.SPHI: 2}, {0xFF47: 1}
    pair = Pair()
    pair.feed(k.seed(program, initial, memory)[:-1])
    ref = oracle(program, initial, memory, dmg_io=True)
    for _ in range(2):
        assert compare(static_record(pair, fetches=True, writes=True), ref) == 1
    assert pair.schedules == [6, 0, 10, 14]
