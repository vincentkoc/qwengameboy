import copy

import pytest
from test_async_link import compiled  # noqa: F401
from test_forward_tape import equal, pair

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine


@pytest.mark.parametrize("coalesce", [False, True])
def test_atomic_peer_records_match_every_physical_state_and_wake(compiled, tmp_path, coalesce):  # noqa: F811
    c, weights = compiled
    programs = [b"\x76\x04\x10\0", b"\0\x76\x04\x10\0"]
    initials = [{k.IF: 0, k.IE: 16}] * 2
    memories = [{0xFF00: 0x20, 0xFF40: 0x91, 0xFF41: 0x78}] * 2
    slow, fast = [pair(c, weights, programs, initials, memories, False) for _ in range(2)]
    if coalesce:
        for driver in (slow, fast):
            for m in driver.scheduler.machines:
                m.enable_halt_io()
    fast.scheduler.enable_forward_tapes(atomic=True)
    saved = None
    for replay in range(2):
        pressed = False
        while fast.scheduler.machines[0].host.cycle < 650:
            now = fast.scheduler.machines[0].host.cycle
            if now >= 600 and not pressed:
                for d in (slow, fast):
                    for peer in (0, 1):
                        d.set_buttons(peer, 1)
                pressed = True
            completed = slow.step()
            assert completed == fast.step()
            equal(slow, fast)
            if coalesce:
                for a, b in zip(slow.scheduler.machines, fast.scheduler.machines):
                    assert a.halt_io.snapshot() == b.halt_io.snapshot()
            if not replay and saved is None and now >= 300:
                path = tmp_path / "atomic-pair.safetensors"
                checkpoint.save_snapshot(fast.snapshot(), path)
                saved = slow.snapshot(), path
            if not completed:
                break
        else:
            raise AssertionError("atomic wake fixture did not finish")
        assert all(m.commits[-1][k.FIELDS.index(k.B)] % 256 == 1 for m in fast.scheduler.machines)
        assert all(
            t.atomic_records > 0 and t.input_misses > 0 for t in fast.scheduler.forward_tapes
        )
        if not replay:
            assert saved is not None
            slow.restore(saved[0])
            fast.restore(checkpoint.load_snapshot(saved[1]))


def test_single_machine_atomic_step_matches_physical_and_pending_restore(compiled, tmp_path):  # noqa: F811
    c, weights = compiled
    slow, fast = [
        Machine(
            c,
            weights,
            b"\x76\x04\x10\0",
            {k.IE: 16},
            {0xFF00: 0x20, 0xFF40: 0x91, 0xFF41: 0x78},
            timing="reads",
        )
        for _ in range(2)
    ]
    for m in (slow, fast):
        m.enable_halt_io()
    tape = ForwardTape(fast, atomic=True)
    for i in range(160):
        if i == 150:
            for m in (slow, fast):
                m.set_buttons(1)
        assert slow.instruction() == tape.step()
        assert same_state(slow.backend.capture_numeric_state(), fast.backend)
        assert slow.backend.position == fast.backend.position
        assert slow.commits == fast.commits and slow.phase_tokens == fast.phase_tokens
        assert slow.input_trace == fast.input_trace and slow.host.snapshot() == fast.host.snapshot()
        assert slow.halt_io.snapshot() == fast.halt_io.snapshot()
        if i == 100:
            path = tmp_path / "atomic-single.safetensors"
            checkpoint.save_snapshot(fast.snapshot(), path)
            fast.restore(checkpoint.load_snapshot(path))
        if slow.commits[-1][k.FIELDS.index(k.STATUS)] % 256 & 8:
            break
    assert tape.atomic_records > 100


def test_atomic_rejects_non_boolean_flag_and_non_atomic_phase_record(compiled):  # noqa: F811
    c, weights = compiled
    m = Machine(c, weights, b"\x18\xfe", timing="reads")
    with pytest.raises(ValueError, match="Boolean"):
        ForwardTape(m, atomic=1)
    tape = ForwardTape(m, atomic=True)
    for _ in range(12):
        tape.step()
    assert tape.closed_periods > 0 and tape.atomic_template is None and tape.atomic_records == 0
    assert tape.reused_forwards > 0
    saved = copy.deepcopy(m.commits)
    with pytest.raises(ValueError, match="boundary"):
        m.pending_events = len(m.host.events)
        tape.step()
    assert m.commits == saved
