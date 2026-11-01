import copy

import numpy as np
import pytest

from qwengameboy.checked_copy import replace_cpu
from qwengameboy.packed_events import PackedEvents
from qwengameboy.packed_history import PackedHistory
from qwengameboy.peripherals import Event


def machine():
    event = Event(4, 0xFF04, 3, "timer")
    return {
        "cpu": {"state": [np.arange(8, dtype=np.float32)]},
        "commits": PackedHistory(2, [(1, 2)] * 4097),
        "inputs": [(event, (1, 2))],
        "phase_tokens": [(3, 4)],
        "host": {"state": {"events": [event], "mirror": bytearray(8)}},
    }


@pytest.mark.parametrize("linked", [False, True])
def test_replacement_copies_every_mutable_container_and_preserves_history_bits(linked):
    left, right = machine(), machine()
    doc = {"linked": {"machines": [left, right]}} if linked else {"machine": left}
    replacements = {
        id(m["cpu"]): {"state": [np.full(4, i, np.float32)]} for i, m in enumerate((left, right))
    }
    actual = replace_cpu(doc, replacements)
    expected = copy.deepcopy(doc)
    sources = doc["linked"]["machines"] if linked else [doc["machine"]]
    copies = actual["linked"]["machines"] if linked else [actual["machine"]]
    counterfactual = expected["linked"]["machines"] if linked else [expected["machine"]]
    for original, result, prior in zip(sources, copies, counterfactual, strict=True):
        assert result["cpu"] is replacements[id(original["cpu"])]
        assert np.array_equal(original["cpu"]["state"][0], np.arange(8, dtype=np.float32))
        for key in ("commits", "inputs", "phase_tokens", "host"):
            assert result[key] == prior[key] and result[key] is not original[key]
        assert result["inputs"][0] is original["inputs"][0]
        assert result["host"]["state"]["events"][0] is original["host"]["state"]["events"][0]
        result["inputs"].clear()
        result["phase_tokens"].append((5, 6))
        result["commits"].append((7, 8))
        result["host"]["state"]["mirror"][0] = 1
        assert len(original["inputs"]) == len(original["phase_tokens"]) == 1
        assert len(original["commits"]) == 4097 and original["host"]["state"]["mirror"][0] == 0


def test_copy_keeps_mutable_cross_history_aliases_and_cycles_isolated():
    m = machine()
    mutable = [1]
    m["inputs"] = [(Event(0, 1, 2, mutable), [mutable])]
    m["host"]["state"]["events"] = [m["inputs"], mutable]
    m["phase_tokens"] = m["host"]["state"]["events"]
    mutable.append(m["host"]["state"]["events"])
    actual = replace_cpu({"machine": m}, {id(m["cpu"]): {}})["machine"]
    events = actual["host"]["state"]["events"]
    assert events is actual["phase_tokens"]
    assert events[0] is actual["inputs"]
    cloned = actual["inputs"][0][0].source
    assert cloned is events[1] is actual["inputs"][0][1][0]
    assert cloned[1] is events
    cloned[0] = 8
    assert mutable[0] == 1


def test_replacement_does_not_visit_discarded_cpu_arrays():
    class Forbidden:
        def __deepcopy__(self, memo):
            pytest.fail("discarded CPU must not be copied")

    m = machine()
    m["cpu"]["unused"] = Forbidden()
    target = {"replacement": np.array([1], np.float32)}
    actual = replace_cpu({"machine": m}, {id(m["cpu"]): target})
    assert actual["machine"]["cpu"] is target


def test_packed_event_copy_keeps_aliases_and_independent_append_only_containers():
    m = machine()
    inputs = PackedEvents(m["inputs"])
    events = PackedEvents(m["host"]["state"]["events"], paired=False)
    m["inputs"], m["host"]["state"]["events"] = inputs, events
    document = {"machine": m, "same_inputs": inputs, "same_events": events}
    result = replace_cpu(document, {id(m["cpu"]): {}})
    clone = result["machine"]
    assert result["same_inputs"] is clone["inputs"]
    assert result["same_events"] is clone["host"]["state"]["events"]
    assert clone["inputs"] == inputs and clone["inputs"] is not inputs
    assert clone["host"]["state"]["events"] == events
    clone["inputs"].append((Event(8, 1, 2, "new"), (7, 8)))
    del clone["host"]["state"]["events"][:]
    assert len(inputs) == len(events) == 1
