import copy

import pytest
from test_async_link import compiled  # noqa: F401
from test_forward_tape import equal, pair

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.halt_io import DEFERRED
from qwengameboy.machine import Machine


@pytest.mark.parametrize("source", ["timer", "joypad", "serial", "ppu"])
@pytest.mark.parametrize("atomic", [False, True], ids=("token-tape", "atomic-record"))
def test_coalesced_halt_matches_eager_cpu_and_host_and_exact_physical_tape(
    compiled,  # noqa: F811
    tmp_path,
    source,
    atomic,
):
    c, weights = compiled
    irq, vector = {"timer": (4, 0x50), "joypad": (16, 0x60), "serial": (8, 0x58), "ppu": (1, 0x40)}[
        source
    ]
    programs = []
    for prefix in (b"\x76", b"\0\x76"):
        p = bytearray(prefix.ljust(128, b"\0"))
        p[vector : vector + 14] = b"\xf0\x04\xe0\xb0\xf0\x41\xe0\xb1\xf0\x44\xe0\xb2\x10\0"
        programs.append(bytes(p))
    initials = [{k.STATUS: 1, k.IF: 0, k.IE: irq, k.SPLO: 0xFE, k.SPHI: 0xFF}] * 2
    common = {0xFF40: 0x91, 0xFF41: 0x78, 0xFF00: 0x20}
    memories = [dict(common), dict(common)]
    if source == "timer":
        for m in memories:
            m.update({0xFF05: 224, 0xFF06: 42, 0xFF07: 5})
    elif source == "serial":
        memories[0].update({0xFF01: 0x96, 0xFF02: 0x81})
        memories[1].update({0xFF01: 0x69, 0xFF02: 0x80})
    elif source == "ppu":
        for m in memories:
            m[0xFF44] = 143
    eager, deferred, fast = [
        pair(c, weights, programs, initials, memories, False) for _ in range(3)
    ]
    fast.scheduler.enable_forward_tapes(atomic=atomic)
    drivers = eager, deferred, fast
    for driver in drivers:
        for m in driver.scheduler.machines:
            if source == "ppu":
                m.host.ly, m.host.lcd_dot = 143, 400
    for driver in (deferred, fast):
        for m in driver.scheduler.machines:
            m.enable_halt_io()
    saved, seen = None, set()
    for replay in range(2 if source == "timer" else 1):
        pressed = False
        for _ in range(2000):
            now = fast.scheduler.machines[0].host.cycle
            if source == "joypad" and now >= 600 and not pressed:
                for driver in drivers:
                    for peer in (0, 1):
                        driver.set_buttons(peer, 1)
                pressed = True
            results = [d.step() for d in drivers]
            assert results[0] == results[1] == results[2]
            equal(deferred, fast)
            for a, b, f in zip(*(d.scheduler.machines for d in drivers)):
                assert a.commits == b.commits and a.phase_tokens == b.phase_tokens
                assert a.host.snapshot() == b.host.snapshot()
                assert b.halt_io.snapshot() == f.halt_io.snapshot()
                seen.update(b.halt_io.pending)
            if source == "timer" and not replay and saved is None and now >= 300:
                assert any(m.halt_io.pending for m in fast.scheduler.machines)
                paths = []
                for i, d in enumerate(drivers):
                    path = tmp_path / f"halt-io-{i}.safetensors"
                    checkpoint.save_snapshot(d.snapshot(), path)
                    paths.append(path)
                saved = paths
            if not results[0]:
                break
        else:
            raise AssertionError("bounded HALT IO wake fixture did not finish")
        for m in deferred.scheduler.machines:
            assert not m.halt_io.active and not m.halt_io.pending
            assert m.halt_io.deferred_events > 0 and m.halt_io.syncs > 0
            assert any(e.source == "halt-io-sync" for e, _ in m.input_trace)
        assert sum(t.reused_forwards for t in fast.scheduler.forward_tapes) > 0
        if atomic:
            assert sum(t.atomic_records for t in fast.scheduler.forward_tapes) > 0
        if source == "timer" and not replay:
            for driver, path in zip(drivers, saved):
                driver.restore(checkpoint.load_snapshot(path))
    assert seen & set(DEFERRED)
    if source == "serial":
        assert fast.scheduler.link.edges == 8
        assert [m.host.mirror[0xFF01] for m in fast.scheduler.machines] == [0x69, 0x96]


def test_halt_io_checkpoint_admission_and_legacy_restore(compiled):  # noqa: F811
    c, weights = compiled
    m = Machine(c, weights, b"\x76", timing="reads")
    legacy = m.snapshot()
    assert legacy["version"] == 4 and "halt_io" not in legacy
    m.enable_halt_io()
    with pytest.raises(ValueError, match="boundary"):
        m.enable_halt_io()
    m.instruction()
    saved = m.snapshot()
    assert saved["version"] == 5 and saved["halt_io"]["active"]
    for edit in (
        {"pending": [0xC000]},
        {"pending": [True]},
        {"active": False, "pending": [0xFF04]},
        {"syncs": True},
        {"version": True},
    ):
        bad = copy.deepcopy(saved)
        bad["halt_io"].update(edit)
        position = m.backend.position
        with pytest.raises(ValueError, match="HALT IO"):
            m.restore(bad)
        assert m.backend.position == position
    bad = copy.deepcopy(saved)
    bad["version"] = 4
    with pytest.raises(ValueError, match="version"):
        m.restore(bad)
    m.restore(legacy)
    assert m.halt_io is None and m.snapshot()["version"] == 4


@pytest.mark.parametrize("atomic", [False, True], ids=("token-tape", "atomic-record"))
def test_coalesced_halt_wake_and_tape_match_unmodified_stock_hf(atomic):
    import torch

    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.forward_tape import ForwardTape
    from qwengameboy.idle_cache import same_state
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.phase_reference import PhaseBus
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

    data, initial, memory = b"\x76\xf0\x04\xe0\xb0\x10\0", {k.IF: 0, k.IE: 16}, {0xFF00: 0x20}
    slow = Machine(c, model, data, initial, memory, backend=Recorded, timing="reads")
    fast = Machine(c, model, data, initial, memory, timing="reads")
    prefill = len(slow.backend.calls)
    for m in (slow, fast):
        m.host.divider = 250  # A visible DIV change at T=6, while HALT is generated.
        m.enable_halt_io()
    tape = ForwardTape(fast, atomic=atomic)
    ref = oracle(data, initial, memory, dmg_io=True)
    bus = PhaseBus(ref.bus.rom, dmg_io=True)
    bus.__dict__.update(ref.bus.__dict__)
    ref.bus = bus
    for i in range(16):
        cycle, offset = slow.host.cycle, len(slow.input_trace)
        if i == 6:
            for m in (slow, fast):
                m.set_buttons(1)
        slow.instruction()
        fields, _ = tape.step()
        bus.begin(slow.input_trace[offset:], cycle)
        compare(slow.commits[-1], ref)
        bus.finish(fields[k.CYCLES])
        assert same_state(slow.backend.capture_numeric_state(), fast.backend)
        assert slow.backend.position == fast.backend.position
        assert slow.commits == fast.commits and slow.input_trace == fast.input_trace
        assert slow.phase_tokens == fast.phase_tokens
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("coalesced wake did not reach guest STOP")
    assert slow.host.mirror[0xFFB0] == bus.ram[0xFFB0] == 1
    assert slow.halt_io.sync_events > 0 and tape.reused_forwards > 0
    if atomic:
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
