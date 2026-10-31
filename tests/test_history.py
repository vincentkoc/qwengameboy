"""Retained snapshots must remain isolated under mutation and subsequent execution."""

import copy

from qwengameboy.history import copy_history
from qwengameboy.peripherals import Event


def test_history_copy_preserves_mutable_aliases_cycles_and_exceptional_scalars():
    mutable = [1]
    event = Event(0, 1, 2, mutable)  # Nonstandard mutable data must use deep copy.
    original = [((1, 2), Event(3, 4, 5, "source")), [mutable, mutable], event]
    original.append(original)
    actual = copy_history(original)
    assert actual is not original and actual[-1] is actual
    assert actual[0] == original[0]
    assert actual[1][0] is actual[1][1] and actual[1][0] is actual[2].source
    mutable.append(2)
    assert actual[1][0] == actual[2].source == [1]
    actual[1][0].append(3)
    assert mutable == [1, 2]
    for value in (tuple(original[:1]), None, [True, 2**90, b"x", -0.0, float("inf")]):
        assert copy_history(value) == copy.deepcopy(value)


def test_real_machine_snapshot_and_restored_histories_do_not_follow_later_mutation():
    from qwengameboy import core as k
    from qwengameboy.idle_cache import same_state
    from qwengameboy.machine import Machine
    from qwengameboy.sparse_weights import emit

    c = k.compile_core()
    m = Machine(c, emit(c), b"\x04\x04\x04\x76")
    m.instruction()
    saved = m.snapshot()
    expected = copy.deepcopy(saved)
    m.set_buttons(1)
    m.instruction()
    assert saved["inputs"] == expected["inputs"] and saved["commits"] == expected["commits"]
    assert saved["host"] == expected["host"]
    m.restore(saved)
    assert same_state(expected["cpu"], m.backend)
    saved["inputs"].clear()
    saved["commits"].clear()
    assert m.input_trace == expected["inputs"] and m.commits == expected["commits"]
    before = m.commits.copy()
    m.instruction()
    assert m.commits[: len(before)] == before and len(m.commits) == len(before) + 1
