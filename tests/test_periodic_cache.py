import pytest
from test_idle_cache import circuit, reference, state_equal  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare
from qwengameboy.machine import Machine
from qwengameboy.periodic_cache import PeriodicCache


@pytest.mark.parametrize(
    "case", ["plain", "near_divider", "timer", "fast_timer", "joypad", "dma", "ppu"]
)
def test_numeric_period_matches_every_physical_boundary_and_external_input(circuit, tmp_path, case):  # noqa: F811
    c, weights = circuit
    code = b"\xf0\xb0\xa7\x28\xfb\x10\0"  # Poll HRAM; an IRQ may release the loop.
    data = bytearray(32768)
    data[: len(code)] = code
    data[0x50:0x56] = data[0x60:0x66] = b"\x3e\x01\xe0\xb0\xd9\0"
    initial, memory = {core.IF: 0}, {}
    if case in ("timer", "fast_timer"):
        initial.update({core.STATUS: 1, core.IE: 4})
        memory = {0xFF05: 255, 0xFF06: 128, 0xFF07: 6 if case == "fast_timer" else 4}
    elif case == "joypad":
        initial.update({core.STATUS: 1, core.IE: 16})
        memory = {0xFF00: 0x20}
    elif case == "ppu":
        memory = {0xFF40: 0x91, 0xFF41: 0x78}
    elif case == "dma":
        initial.update({core.PCLO: 128, core.PCHI: 255})
        memory = {0xFF80 + i: b for i, b in enumerate(code)}
    data = bytes(data)
    slow, fast = (Machine(c, weights, data, initial, memory, timing="reads") for _ in range(2))
    if case == "dma":
        for m in (slow, fast):
            offset = len(m.host.events)
            m.host.write(0xFF46, 0xC0)
            m.inject(m.host.events[offset:])
    if case == "near_divider":
        # The first PC-return nomination precedes a known DIV change. Reject
        # its expensive numeric qualification, then qualify a later quiet one.
        for m in (slow, fast):
            m.host.divider = 192
    refs = [reference(m, data, initial, memory) for m in (slow, fast)]
    cache = PeriodicCache(fast)
    restored = False
    for i in range(210):
        offsets = [len(m.input_trace) for m in (slow, fast)]
        if case == "joypad" and i == 61:
            for m in (slow, fast):
                m.set_buttons(1)
        for m, ref, runner, offset in (
            (slow, refs[0], slow.instruction, offsets[0]),
            (fast, refs[1], cache.step, offsets[1]),
        ):
            start = m.host.cycle
            fields, _ = runner()
            ref.bus.begin(m.input_trace[offset:], start)
            for event, _ in m.input_trace[offset:]:
                if event.address == -2:
                    ref.stopped = False
            compare(m.commits[-1], ref)
            ref.bus.finish(fields[core.CYCLES])
        state_equal(slow, fast)
        if not restored and (
            i == 49 or case == "plain" and cache.templates is not None and cache.index != 0
        ):
            if case == "plain":
                assert cache.templates is not None and cache.index != 0
            path = tmp_path / "periodic.safetensors"
            checkpoint.save_snapshot(fast.snapshot(), path)
            fast.restore(checkpoint.load_snapshot(path))
            restored = True
        if fields[core.STATUS] & 8:
            break
    if case == "fast_timer":
        assert cache.periodic_instructions == 0
    else:
        assert cache.periodic_instructions > 0
    if case in ("timer", "fast_timer", "joypad"):
        assert fields[core.STATUS] & 8 and fast.host.mirror[0xFFB0] == 1
    if case == "near_divider":
        assert cache.peripheral_rejections > 0 and cache.qualification_attempts > 0
    assert slow.memoized_instructions == 0
    assert restored or case == "fast_timer"
    print(
        {"case": case, "instructions": len(fast.commits), "periodic": cache.periodic_instructions}
    )


def test_period_argument_rejects_before_allocating_model():
    for value in (1, 17, True, 2.5):
        with pytest.raises(ValueError, match="period"):
            PeriodicCache(None, value)


def test_nine_record_period_restores_inside_reuse_and_exits_on_irq(circuit, tmp_path):  # noqa: F811
    c, weights = circuit
    code = b"\xf0\xb0\xa7" + b"\0" * 6 + b"\x28\xf5\x10\0"
    data = bytearray(code.ljust(32768, b"\0"))
    data[0x60:0x66] = b"\x3e\x01\xe0\xb0\xd9\0"
    data = bytes(data)
    initial, memory = {core.IF: 0, core.STATUS: 1, core.IE: 16}, {0xFF00: 0x20}
    slow, fast = (Machine(c, weights, data, initial, memory, timing="reads") for _ in range(2))
    refs = [reference(m, data, initial, memory) for m in (slow, fast)]
    cache, restored = PeriodicCache(fast), False
    for i in range(160):
        offsets = [len(m.input_trace) for m in (slow, fast)]
        if i == 100:
            for m in (slow, fast):
                m.set_buttons(1)
        for m, ref, runner, offset in (
            (slow, refs[0], slow.instruction, offsets[0]),
            (fast, refs[1], cache.step, offsets[1]),
        ):
            start = m.host.cycle
            fields, _ = runner()
            ref.bus.begin(m.input_trace[offset:], start)
            compare(m.commits[-1], ref)
            ref.bus.finish(fields[core.CYCLES])
        state_equal(slow, fast)
        if not restored and cache.templates is not None and cache.index != 0:
            assert len(cache.templates) == 9
            path = tmp_path / "nine-record-period.safetensors"
            checkpoint.save_snapshot(fast.snapshot(), path)
            fast.restore(checkpoint.load_snapshot(path))
            restored = True
        if fields[core.STATUS] & 8:
            break
    assert restored and cache.periodic_instructions > 0
    assert fields[core.STATUS] & 8 and fast.host.mirror[0xFFB0] == 1


def test_repeated_pcs_cannot_reuse_a_changing_counter(circuit):  # noqa: F811
    c, weights = circuit
    data = b"\x04\x18\xfd".ljust(32768, b"\0")  # INC B; JR back, including byte wrap.
    initial = {core.IF: 0, core.B: 254}
    slow, fast = (Machine(c, weights, data, initial, timing="reads") for _ in range(2))
    cache = PeriodicCache(fast)
    ref = reference(fast, data, initial, {})
    for _ in range(16):
        offset, start = len(fast.input_trace), fast.host.cycle
        slow.instruction()
        fields, _ = cache.step()
        ref.bus.begin(fast.input_trace[offset:], start)
        compare(fast.commits[-1], ref)
        ref.bus.finish(fields[core.CYCLES])
        state_equal(slow, fast)
    assert fields[core.B] == 6
    assert cache.periodic_instructions == fast.memoized_instructions == 0


def test_literal_period_matches_stock_hf_physical_replay():
    import torch

    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.weights import emit

    torch.set_num_threads(1)
    c = core.compile_core(
        ((0, "rom"),), bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True
    )
    model, _ = emit(c)

    class Recorded(NativeExecutor):
        def __init__(self, weights):
            self.calls = []
            super().__init__(weights)

        def forward(self, token):
            result = super().forward(token)
            self.calls.append((token, result))
            return result

    data = b"\0\x18\xfd"  # Two distinct physical instruction states per period.
    slow = Machine(c, model, data, backend=Recorded, timing="reads")
    prefill = len(slow.backend.calls)
    fast = Machine(c, model, data, timing="reads")
    cache = PeriodicCache(fast)
    for _ in range(8):
        slow.instruction()
        cache.step()
        state_equal(slow, fast)
    assert cache.periodic_instructions == 3
    calls, past = slow.backend.calls, None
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
