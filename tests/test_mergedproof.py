import pytest

from qwengameboy import core
from qwengameboy.machine import Machine
from qwengameboy.mergedproof import c_frame, replay_cpu
from qwengameboy.playerframeproof import expected_frame, program
from qwengameboy.sparse_weights import emit


def test_offline_phase_replay_checks_retirements_after_explicit_button_edge():
    compiled = core.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    image = bytes([0x3E, 0x20, 0xE0, 0, 0x10, 0, 0xF0, 0, 0xE6, 15, 0xEA, 0, 0xC0, 0x10, 0])
    machine = Machine(compiled, emit(compiled), image, timing="reads")
    initial = machine.input_trace.copy()
    spans, edges = [], {}
    for i in range(7):
        if i == 3:
            start = len(machine.input_trace)
            machine.set_buttons(1)
            edges[i] = machine.input_trace[start:].copy()
        start, cycle = len(machine.input_trace), machine.host.cycle
        machine.instruction()
        spans.append((start, len(machine.input_trace), cycle))
    assert machine.host.mirror[0xC000] == 14
    assert replay_cpu(machine, image, spans, initial, edges) == 7
    # The checker must reject an altered CPU result rather than adopt that result.
    record = list(machine.commits[3])
    record[core.FIELDS.index(core.A)] ^= 1
    machine.commits[3] = tuple(record)
    with pytest.raises(AssertionError):
        replay_cpu(machine, image, spans, initial, edges)


def test_proof_uses_independent_original_homebrew_pixels(tmp_path):
    assert c_frame(program().ljust(1 << 20, b"\0"), tmp_path) == expected_frame()
