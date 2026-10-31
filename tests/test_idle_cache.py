import numpy as np
import pytest

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import oracle
from qwengameboy.idle_cache import IdleCache
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def circuit():
    c = core.compile_core(
        pages=tuple((a, "ram") for a in (0xC000, 0xFE00, 0xFE80, 0xFF00, 0xFF80)),
        rom_size=0x8000,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    return c, emit(c)


def reference(machine, data, initial, memory):
    cpu = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
    bus = PhaseBus(data, "mbc3", dmg_io=True)
    bus.__dict__.update(cpu.bus.__dict__)
    cpu.bus = bus
    for event, _ in machine.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    return cpu


def state_equal(a, b):
    assert a.backend.position == b.backend.position and a.backend.next_token == b.backend.next_token
    for old, new in zip(a.backend.state, b.backend.state):
        assert np.array_equal(old["history"].view(np.uint32), new["history"].view(np.uint32))
        for h in old["recurrent"]:
            assert np.array_equal(
                old["recurrent"][h].view(np.uint32), new["recurrent"][h].view(np.uint32)
            )
    assert a.commits == b.commits and a.input_trace == b.input_trace
    assert a.phase_tokens == b.phase_tokens and a.host.snapshot() == b.host.snapshot()


@pytest.mark.parametrize("case", ["plain", "timer", "fast_timer", "joypad", "dma", "ppu"])
@pytest.mark.parametrize("wait", ["halt", "self_branch"])
def test_fixed_point_reuse_is_exact_across_inputs_irq_dma_and_disk(circuit, tmp_path, case, wait):
    c, w = circuit
    data = bytearray(32768)
    data[:3] = b"\x76\x18\xfd" if wait == "halt" else b"\x18\xfe\0"
    data[0x50] = data[0x60] = 0xD9
    data = bytes(data)
    initial = {core.IF: 0}
    memory = {}
    if case in ("timer", "fast_timer"):
        initial.update({core.STATUS: 1, core.IE: 4})
        memory = {0xFF05: 255, 0xFF06: 128, 0xFF07: 5 if case == "fast_timer" else 6}
    if case == "joypad":
        initial.update({core.STATUS: 1, core.IE: 16})
        memory = {0xFF00: 0x20}
    if case == "ppu":
        memory = {0xFF40: 0x91, 0xFF41: 0x78}
    if case == "dma":
        initial.update({core.PCLO: 128, core.PCHI: 255})
        memory = {
            0xFF80 + i: b
            for i, b in enumerate(b"\x76\x18\xfd" if wait == "halt" else b"\x18\xfe\0")
        }
    slow = Machine(c, w, data, initial, memory, timing="reads")
    fast = Machine(c, w, data, initial, memory, timing="reads")
    for m in (slow, fast):
        if case == "dma":
            start = len(m.host.events)
            m.host.write(0xFF46, 0xC0)
            m.inject(m.host.events[start:])
    refs = [reference(m, data, initial, memory) for m in (slow, fast)]
    cache = IdleCache(fast)
    for i in range(180):
        offsets = [len(m.input_trace) for m in (slow, fast)]
        if case == "joypad" and i in (10, 12):
            for m in (slow, fast):
                m.set_buttons(1 if i == 10 else 0)
        for m, ref, step, offset in (
            (slow, refs[0], slow.instruction, offsets[0]),
            (fast, refs[1], cache.step, offsets[1]),
        ):
            start = m.host.cycle
            fields, _ = step()
            ref.bus.begin(m.input_trace[offset:], start)
            from qwengameboy.core_validate import compare

            compare(m.commits[-1], ref)
            ref.bus.finish(fields[core.CYCLES])
        if i == 40:
            path = tmp_path / "idle.safetensors"
            checkpoint.save_snapshot(fast.snapshot(), path)
            # Keep the cache object: restore at the same position/clock must
            # still invalidate its proof through the machine's local epoch.
            fast.restore(checkpoint.load_snapshot(path))
    state_equal(slow, fast)
    if wait == "self_branch" and case == "fast_timer":
        # The 16-T input cadence never leaves three quiet 12-T instructions.
        assert fast.memoized_instructions == fast.memoized_forwards == 0
    else:
        assert fast.memoized_instructions > 0 and fast.memoized_forwards > 0
    assert slow.memoized_instructions == 0
    assert fast.memoized_forwards < fast.backend.position
    print(
        {
            "case": case,
            "wait": wait,
            "logical_instructions": 180,
            "memoized_instructions": fast.memoized_instructions,
            "memoized_forward_tokens": fast.memoized_forwards,
        }
    )


@pytest.mark.parametrize("data", [b"\x76", b"\x18\xfe"])
def test_memoized_idle_records_match_stock_hf_without_skipping(data):
    import torch

    from qwengameboy.weights import emit as dense

    torch.set_num_threads(1)
    c = core.compile_core(
        ((0, "rom"),),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
    )
    model, _ = dense(c)

    class Recorded(NativeExecutor):
        def __init__(self, weights):
            self.calls = []
            super().__init__(weights)

        def forward(self, token):
            result = super().forward(token)
            self.calls.append((token, result))
            return result

    slow = Machine(c, model, data, backend=Recorded, timing="reads")
    prefill = len(slow.backend.calls)
    fast = Machine(c, model, data, timing="reads")
    cache = IdleCache(fast)
    for _ in range(5):
        slow.instruction()
        cache.step()
    state_equal(slow, fast)
    assert fast.memoized_instructions == (3 if data == b"\x76" else 2)
    calls = slow.backend.calls
    past = None
    with torch.inference_mode():
        for begin, end in [(0, prefill)] + [(i, i + 1) for i in range(prefill, len(calls))]:
            output = model(
                torch.tensor([[t for t, _ in calls[begin:end]]]),
                past_key_values=past,
                use_cache=True,
            )
            past = output.past_key_values
            top = torch.topk(output.logits[0, -1].float(), 2)
            assert torch.isfinite(top.values).all() and top.values[0] > top.values[1]
            assert int(top.indices[0]) == calls[end - 1][1]
