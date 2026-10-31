import pytest
from test_async_link import checked_driver, compiled  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.idle_cache import same_state
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.machine import Machine


def pair(c, weights, programs, initials, memories, replay):
    machines = [
        Machine(c, weights, p, initial=i, memory=m, timing="reads")
        for p, i, m in zip(programs, initials, memories)
    ]
    scheduler = PhasedLinkedMachines(*machines)
    _, refs, _, _ = checked_driver(scheduler, programs, initials, memories)
    if replay:
        scheduler.enable_forward_tapes()
    return LinkedValidation(scheduler, refs)


def equal(left, right):
    assert left.checked == right.checked and left.cursors == right.cursors
    assert left.scheduler.states == right.scheduler.states
    assert left.scheduler.link.edges == right.scheduler.link.edges
    for a, b in zip(left.scheduler.machines, right.scheduler.machines):
        assert same_state(a.backend.capture_numeric_state(), b.backend)
        assert a.backend.position == b.backend.position
        assert a.commits == b.commits and a.input_trace == b.input_trace
        assert a.phase_tokens == b.phase_tokens and a.host.snapshot() == b.host.snapshot()
        assert a.decoder == b.decoder and a.pending_events == b.pending_events
        assert a.read_elapsed == b.read_elapsed and a.eram == b.eram


def test_async_tape_every_boundary_input_exit_and_partial_disk_restore(compiled, tmp_path):  # noqa: F811
    c, weights = compiled
    programs = [b"\x76\x04\x10\0", b"\0\x18\xfd"]
    initials, memories = [{k.IF: 0, k.IE: 16}, {}], [{0xFF00: 0x20}, {}]
    slow, fast = [pair(c, weights, programs, initials, memories, x) for x in (False, True)]
    saved = None
    for replay in range(2):
        while fast.scheduler.machines[0].host.cycle < 384:
            now = fast.scheduler.machines[0].host.cycle
            if now == 140:
                for driver in (slow, fast):
                    driver.set_buttons(0, 1)
            assert slow.step() == fast.step()
            equal(slow, fast)
            if not replay and fast.scheduler.machines[0].host.cycle == 76:
                assert any(s["stage"] != "boundary" for s in fast.scheduler.states)
                assert sum(t.reused_forwards for t in fast.scheduler.forward_tapes) > 0
                path = tmp_path / "in-flight-numeric-tape.safetensors"
                checkpoint.save_snapshot(fast.snapshot(), path)
                saved = slow.snapshot(), path
        assert fast.scheduler.machines[0].commits[-1][k.FIELDS.index(k.B)] % 256 == 1
        assert sum(t.input_misses for t in fast.scheduler.forward_tapes) > 0
        if not replay:
            assert saved is not None
            wanted = [m.backend.capture_numeric_state() for m in fast.scheduler.machines]
            slow.restore(saved[0])
            fast.restore(checkpoint.load_snapshot(saved[1]))
    for old, m in zip(wanted, fast.scheduler.machines):
        assert same_state(old, m.backend)
    assert sum(t.closed_periods for t in fast.scheduler.forward_tapes) > 2


@pytest.mark.parametrize("source", ["timer", "serial"])
def test_async_tape_timer_and_actual_cable_exit_match_physical(compiled, source):  # noqa: F811
    c, weights = compiled
    isr = 0x50 if source == "timer" else 0x58
    programs = []
    for prefix in (b"\x76", b"\0\x76"):
        program = bytearray(prefix.ljust(128, b"\0"))
        program[isr : isr + 2] = b"\x10\0"
        programs.append(bytes(program))
    irq = 4 if source == "timer" else 8
    initials = [{k.STATUS: 1, k.IF: 0, k.IE: irq, k.SPLO: 0xFE, k.SPHI: 0xFF}] * 2
    memories = (
        [{0xFF05: 252, 0xFF06: 42, 0xFF07: 5}] * 2
        if source == "timer"
        else [{0xFF01: 0x96, 0xFF02: 0x81}, {0xFF01: 0x69, 0xFF02: 0x80}]
    )
    slow, fast = [pair(c, weights, programs, initials, memories, x) for x in (False, True)]
    for _ in range(1100):
        completed = slow.step()
        assert completed == fast.step()
        equal(slow, fast)
        if not completed:
            break
    else:
        raise AssertionError("bounded tape IRQ fixture did not finish")
    assert sum(t.reused_forwards for t in fast.scheduler.forward_tapes) > 0
    assert sum(t.input_misses for t in fast.scheduler.forward_tapes) > 0
    if source == "serial":
        assert fast.scheduler.link.edges == 8
        assert [m.host.mirror[0xFF01] for m in fast.scheduler.machines] == [0x69, 0x96]
    else:
        assert all(
            any(e.source == "timer-reload" for e, _ in m.input_trace)
            for m in fast.scheduler.machines
        )


def test_tape_bounds_and_changing_generated_records_never_establish_closure(compiled):  # noqa: F811
    c, weights = compiled
    machine = Machine(c, weights, b"\x04\x18\xfd", timing="reads")
    for bounds in ({"max_period": True}, {"max_period": 17}, {"max_writes": 0}):
        with pytest.raises(ValueError, match="bound"):
            ForwardTape(machine, **bounds)
    tape = ForwardTape(machine)
    with pytest.raises(ValueError, match="wrapper"):
        ForwardTape(machine)
    for _ in range(20):
        tape.begin_record()
        machine.instruction()
        tape.end_record()
    assert tape.attempts == tape.closed_periods == tape.reused_forwards == 0
    tape.detach()
    assert machine.backend.forward.__func__.__name__ == "forward"


@pytest.mark.parametrize("bound", [{"capacity": 1}, {"max_writes": 1}, {"max_tokens": 1}])
def test_incomplete_journals_only_run_physical_inference(compiled, bound):  # noqa: F811
    c, weights = compiled
    slow, fast = [Machine(c, weights, b"\x76", timing="reads") for _ in range(2)]
    tape = ForwardTape(fast, **bound)
    for _ in range(24):
        slow.instruction()
        tape.begin_record()
        fast.instruction()
        tape.end_record()
        assert same_state(slow.backend.capture_numeric_state(), fast.backend)
        assert slow.commits == fast.commits and slow.input_trace == fast.input_trace
    assert tape.attempts > 0 and tape.closed_periods == tape.reused_forwards == 0


def test_literal_token_tape_matches_stock_hf_physical_forwards():
    import torch

    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.weights import emit

    torch.set_num_threads(1)
    c = k.compile_core(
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

    data = b"\0\x18\xfd"
    slow = Machine(c, model, data, backend=Recorded, timing="reads")
    prefill = len(slow.backend.calls)
    fast = Machine(c, model, data, timing="reads")
    tape = ForwardTape(fast)
    for _ in range(12):
        slow.instruction()
        tape.begin_record()
        fast.instruction()
        tape.end_record()
        assert same_state(slow.backend.capture_numeric_state(), fast.backend)
        assert slow.backend.position == fast.backend.position
        assert slow.commits == fast.commits and slow.input_trace == fast.input_trace
    assert tape.closed_periods == 1 and tape.reused_forwards > 0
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


def test_every_replayed_token_retains_exact_intermediate_numeric_state():
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.sparse_weights import emit

    c = k.compile_core(
        ((0, "rom"),), bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True
    )
    weights = emit(c)
    machine = Machine(c, weights, b"\0\x18\xfd", timing="reads")
    physical = NativeExecutor(weights)
    physical.restore(machine.backend.snapshot())
    tape = ForwardTape(machine)
    taped = machine.backend.forward
    calls = 0

    def checked(token):
        nonlocal calls
        result = taped(token)
        assert result == physical.forward(token)
        assert machine.backend.position == physical.position
        assert same_state(physical.capture_numeric_state(), machine.backend)
        calls += 1
        return result

    machine.backend.forward = checked
    for i in range(18):
        if i == 12:
            # External in-place numeric invalidation must expire the old tape.
            # Numeric values themselves remain unchanged for this probe.
            machine.backend.numeric_state_changed()
        tape.begin_record()
        machine.instruction()
        tape.end_record()
    assert calls > 500 and tape.closed_periods == 2 and tape.reused_forwards > 100


def test_tape_late_attachment_inside_a_peer_record_remains_physical_until_capture(compiled):  # noqa: F811
    c, weights = compiled
    programs = [b"\x3e\x01\x76", b"\0\x76"]
    slow, fast = [pair(c, weights, programs, [{}, {}], [{}, {}], False) for _ in range(2)]
    assert slow.step() == fast.step()
    equal(slow, fast)
    assert any(s["stage"] != "boundary" for s in fast.scheduler.states)
    fast.scheduler.enable_forward_tapes()
    for _ in range(80):
        assert slow.step() == fast.step()
        equal(slow, fast)
    assert all(t.closed_periods > 0 and t.reused_forwards > 0 for t in fast.scheduler.forward_tapes)
