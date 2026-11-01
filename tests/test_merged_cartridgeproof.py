import copy
from dataclasses import replace

import numpy as np
import pytest

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.merged_cartridgeproof import exact_tree, frame_clocks, replay_tail, run
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def test_new_retirement_replay_starts_from_checked_prefix_and_obeys_explicit_wake():
    image = bytes([0x3E, 0x20, 0xE0, 0, 0x10, 0, 0xF0, 0, 0xE6, 15, 0xEA, 0, 0xC0, 0x10, 0])
    compiled = core.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    machine = Machine(compiled, emit(compiled), image, timing="reads")
    reference = oracle(image, dmg_io=True)
    reference.bus = PhaseBus(reference.bus.rom, dmg_io=True)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(2):
        start, cycle = len(machine.input_trace), machine.host.cycle
        fields, _ = machine.instruction()
        reference.bus.begin(machine.input_trace[start:], cycle)
        compare(list(machine.commits[-1]), reference)
        reference.bus.finish(fields[core.CYCLES])
    assert reference.pc == 4 and reference.cycles > 0
    spans, edges = [], {}
    start_cycle = machine.host.cycle
    for i in range(5):
        if i == 1:
            start = len(machine.input_trace)
            machine.set_buttons(1)
            edges[i] = machine.input_trace[start:].copy()
        start, cycle = len(machine.input_trace), machine.host.cycle
        machine.instruction()
        spans.append((start, len(machine.input_trace), cycle))
    assert machine.host.mirror[0xC000] == 14
    assert frame_clocks(machine, 2, start_cycle) == machine.host.cycle - start_cycle
    with pytest.raises(ValueError, match="retired CPU clocks"):
        frame_clocks(machine, 2, start_cycle - 4)
    assert replay_tail(copy.deepcopy(reference), machine, 2, spans, edges) == 5
    with pytest.raises(ValueError, match="every new retirement"):
        replay_tail(copy.deepcopy(reference), machine, 2, spans[:-1], edges)
    wrong_edge = copy.deepcopy(edges)
    event, tokens = wrong_edge[1][0]
    wrong_edge[1][0] = replace(event, cycle=event.cycle + 1), tokens
    with pytest.raises(ValueError, match="instruction boundary"):
        replay_tail(copy.deepcopy(reference), machine, 2, spans, wrong_edge)
    altered = list(machine.commits[3])
    altered[core.FIELDS.index(core.A)] ^= 1
    machine.commits[3] = tuple(altered)
    with pytest.raises(AssertionError):
        replay_tail(copy.deepcopy(reference), machine, 2, spans, edges)


@pytest.mark.parametrize("corruption", ["signed-zero", "shape", "dtype", "missing-field"])
def test_cache_comparison_rejects_bit_and_structure_changes(corruption):
    left = {"cache": [np.array([0.0], dtype=np.float32)]}
    right = copy.deepcopy(left)
    exact_tree(left, right)
    if corruption == "signed-zero":
        right["cache"][0][0] = -0.0
    elif corruption == "shape":
        right["cache"][0] = right["cache"][0].reshape(1, 1)
    elif corruption == "dtype":
        right["cache"][0] = right["cache"][0].astype(np.float64)
    else:
        right.pop("cache")
    with pytest.raises(AssertionError):
        exact_tree(left, right)


@pytest.mark.parametrize("options", [{"turns": True}, {"turns": 0}, {"threads": 9}])
def test_unbounded_or_ambiguous_proof_rejects_before_model_or_asset_access(options):
    with pytest.raises(ValueError, match="bounded proof"):
        run(None, None, None, None, None, None, "declared test source", **options)


def test_preparation_is_required_before_model_or_asset_access():
    with pytest.raises(ValueError, match="preparation"):
        run(None, None, None, None, None, None, "")
