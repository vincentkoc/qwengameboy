import copy

import pytest
from test_async_link import compiled  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.current_sample_state import numeric_hash
from qwengameboy.halt_tima import HaltTIMA, enable
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.native_runtime import native_tape
from qwengameboy.peripherals import Event
from qwengameboy.phase_reference import PhaseBus


def reference(machine, data, initial, memory):
    result = oracle(data, initial, memory, dmg_io=True)
    old = result.bus
    bus = PhaseBus(old.rom, dmg_io=True, bus_start=machine.compiled.tables["bus_start"])
    bus.__dict__.update(old.__dict__)
    result.bus = bus
    for e, _ in machine.input_trace:
        if e.address >= 0:
            bus.ram[e.address] = e.value
    return result


@pytest.mark.parametrize("repeat", [True, 1, 5])
def test_benchmark_admission_precedes_any_asset_read(repeat):
    from qwengameboy.halt_tima_benchmark import one, run

    with pytest.raises(ValueError, match="repeat"):
        run(None, repeat=repeat, contention="declared")
    with pytest.raises(ValueError, match="contention"):
        run(None, repeat=2, contention=" ")
    with pytest.raises(ValueError, match="Boolean"):
        one(None, None, defer_tima=1)


@pytest.mark.parametrize("wake", ["timer", "button"])
def test_tima_increment_deferral_keeps_every_cpu_access_wake_and_fresh_disk(
    compiled,  # noqa: F811
    tmp_path,
    wake,
):
    c, weights = compiled
    code = b"\xf0\x05\xe0\xb0\xf0\x04\xe0\xb1\xf0\x41\xe0\xb2\xf0\x44\xe0\xb3\x10\0"
    data = bytearray(128)
    data[0] = 0x76
    at = 0x50 if wake == "timer" else 1
    data[at : at + len(code)] = code
    data = bytes(data)
    initial = {
        k.STATUS: int(wake == "timer"),
        k.IF: 0,
        k.IE: 4 if wake == "timer" else 16,
        k.SPLO: 0xFE,
        k.SPHI: 0xFF,
    }
    memory = {0xFF00: 0x20, 0xFF40: 0x91, 0xFF41: 0x78, 0xFF05: 224, 0xFF06: 42, 0xFF07: 5}
    machines = [
        Machine(c, weights, data, initial, memory, backend=NativeExecutor, timing="reads")
        for _ in range(2)
    ]
    machines[0].enable_halt_io()
    enable(machines[1])
    refs = [reference(m, data, initial, memory) for m in machines]
    cursors = [len(m.input_trace) for m in machines]
    tapes = [native_tape(m, atomic=True) for m in machines]
    saved = None
    for replay in range(2):
        pressed = False
        for _ in range(250):
            if wake == "button" and machines[0].host.cycle >= 600 and not pressed:
                for m in machines:
                    m.set_buttons(1)
                pressed = True
            results = []
            for i, (m, tape, ref) in enumerate(zip(machines, tapes, refs, strict=True)):
                before = m.host.cycle
                fields, control = tape.step()
                ref.bus.begin(m.input_trace[cursors[i] :], before)
                compare(m.commits[-1], ref)
                ref.bus.finish(fields[k.CYCLES])
                cursors[i] = len(m.input_trace)
                assert ref.cycles == m.host.cycle
                results.append((fields, control))
            assert results[0] == results[1]
            assert machines[0].commits == machines[1].commits
            assert machines[0].phase_tokens == machines[1].phase_tokens
            assert machines[0].host.snapshot() == machines[1].host.snapshot()
            if not replay and saved is None and 0xFF05 in machines[1].halt_io.pending:
                path = tmp_path / "pending-tima.safetensors"
                checkpoint.save_snapshot([m.snapshot() for m in machines], path)
                saved = path, copy.deepcopy(refs), cursors.copy()
            if results[0][0][k.STATUS] & 8:
                break
        else:
            pytest.fail("bounded timer/button wake did not reach STOP")
        assert not machines[1].halt_io.active and not machines[1].halt_io.pending
        assert numeric_hash(machines[0].backend, newest=True) == numeric_hash(
            machines[1].backend, newest=True
        )
        assert [m.host.mirror[0xFFB0] for m in machines] == [refs[0].bus.ram[0xFFB0]] * 2
        assert tapes[1].atomic_records > 0 and machines[1].halt_io.deferred_events > 0
        if not replay:
            assert saved is not None
            path, saved_refs, saved_cursors = saved
            refs, cursors = copy.deepcopy(saved_refs), saved_cursors.copy()
            for m, tape, state in zip(machines, tapes, checkpoint.load_snapshot(path), strict=True):
                tape.detach()
                m.restore(state)
            assert type(machines[1].halt_io) is HaltTIMA
            assert machines[1].halt_io.snapshot()["version"] == 2
            assert 0xFF05 in machines[1].halt_io.pending
            tapes = [native_tape(m, atomic=True) for m in machines]
    assert any(
        e.source == "timer-reload" and e.address == 0xFF05 for e, _ in machines[1].input_trace
    )
    assert any(
        e.source == "halt-io-sync" and e.address == 0xFF05 for e, _ in machines[1].input_trace
    )


def test_only_timer_increments_defer_reload_interrupt_dma_and_serial_stay_immediate(compiled):  # noqa: F811
    c, weights = compiled
    m = Machine(c, weights, b"\x76", timing="reads")
    enable(m)
    m.halt_io.active = True
    events = [
        Event(0, 0xFF05, 1, "timer"),
        Event(0, 0xFF05, 42, "timer-reload"),
        Event(0, 0xFF0F, 4, "timer-reload"),
        Event(0, 0xFE00, 7, "dma"),
        Event(0, 0xFF01, 3, "serial"),
        Event(0, 0xFF05, 8, "timer-reload-write"),
    ]
    assert list(m.halt_io.filter(events)) == events[1:]
    assert list(m.halt_io.pending) == [0xFF05]
    assert m.halt_io.deferred_events == 1


def test_tima_snapshot_rejections_precede_numeric_mutation_and_old_contract_stays_v1(compiled):  # noqa: F811
    c, weights = compiled
    m = Machine(c, weights, b"\x76", timing="reads")
    m.enable_halt_io()
    assert m.halt_io.snapshot()["version"] == 1
    enable(m)
    m.instruction()
    saved = m.snapshot()
    assert saved["halt_io"]["version"] == 2
    for edit in (
        {"version": True},
        {"version": 2.0},
        {"pending": [0xFF06]},
        {"pending": [0xFF05, 0xFF05]},
        {"pending": [False]},
        {"active": False, "pending": [0xFF05]},
        {"syncs": True},
    ):
        bad = copy.deepcopy(saved)
        bad["halt_io"].update(edit)
        before = numeric_hash(m.backend)
        with pytest.raises(ValueError, match="HALT IO"):
            m.restore(bad)
        assert numeric_hash(m.backend) == before
    with pytest.raises(ValueError, match="boundary"):
        enable(m)


def test_tima_wake_literal_replay_agrees_with_actual_stock_hf():
    import torch

    from qwengameboy.forward_tape import ForwardTape
    from qwengameboy.idle_cache import same_state
    from qwengameboy.weights import emit

    torch.set_num_threads(1)
    c = k.compile_core(
        ((0, "rom"), (0xFF00, "ram"), (0xFF80, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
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

    data = b"\x76\xf0\x05\xe0\xb0\x10\0"
    initial = {k.IF: 0, k.IE: 4}
    memory = {0xFF05: 252, 0xFF06: 42, 0xFF07: 5}
    slow = Machine(c, model, data, initial, memory, backend=Recorded, timing="reads")
    fast = Machine(c, model, data, initial, memory, timing="reads")
    prefill = len(slow.backend.calls)
    for m in (slow, fast):
        m.host.divider = 0
        enable(m)
    tape = ForwardTape(fast, atomic=True)
    ref = reference(slow, data, initial, memory)
    cursor = len(slow.input_trace)
    for _ in range(40):
        before = slow.host.cycle
        slow.instruction()
        fields, _ = tape.step()
        ref.bus.begin(slow.input_trace[cursor:], before)
        compare(slow.commits[-1], ref)
        ref.bus.finish(fields[k.CYCLES])
        cursor = len(slow.input_trace)
        assert same_state(slow.backend.capture_numeric_state(), fast.backend)
        assert slow.backend.position == fast.backend.position
        assert slow.commits == fast.commits and slow.input_trace == fast.input_trace
        assert slow.phase_tokens == fast.phase_tokens
        if fields[k.STATUS] & 8:
            break
    else:
        pytest.fail("stock TIMA fixture did not reach STOP")
    assert slow.host.mirror[0xFFB0] == ref.bus.ram[0xFFB0]
    assert any(e.source == "halt-io-sync" and e.address == 0xFF05 for e, _ in slow.input_trace)
    assert tape.atomic_records > 0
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
