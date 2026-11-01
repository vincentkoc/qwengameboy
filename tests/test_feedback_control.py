"""Actual full-memory protocol checks; the scalar CPU only replays afterward."""

import pytest

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.feedback_tape import FeedbackTape
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def variants():
    result = []
    for vector in (False, True):
        compiled = core.compile_core(
            core.dmg_pages(),
            1 << 20,
            "mbc3",
            True,
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            feedback=vector,
        )
        result.append((compiled, emit(compiled)))
    return result


CASES = [
    ("closed-halt", b"\x76", {}, {}, 64, None),
    ("closed-branch", b"\0\x18\xfd", {}, {}, 64, None),
    (
        "irq-reassert",
        b"\0",
        {core.STATUS: 1, core.IF: 4, core.IE: 4, core.SPLO: 0x40, core.SPHI: 0xC0},
        {},
        2,
        None,
    ),
    ("halt-bug", bytes([0x76, 0x3E, 0x42, 0x76]), {core.IF: 1, core.IE: 1}, {}, 3, None),
    ("stop-wake", bytes([0x10, 0, 0x3C, 0x76]), {}, {}, 3, 1),
    (
        "ei-delay",
        bytes([0xFB, 0, 0x76]),
        {core.IF: 1, core.IE: 1, core.SPLO: 0x40, core.SPHI: 0xC0},
        {},
        3,
        None,
    ),
    (
        "reti",
        bytes([0xD9, 0x76]),
        {core.SPLO: 0x20, core.SPHI: 0xC0},
        {0xC020: 1, 0xC021: 0},
        2,
        None,
    ),
    (
        "ie-if-store",
        bytes([0x3E, 4, 0xEA, 0xFF, 0xFF, 0xE0, 0x0F, 0xF0, 0x0F, 0x76]),
        {},
        {},
        5,
        None,
    ),
    ("ram-fetch", bytes([0xC3, 0, 0xC0]), {}, {0xC000: 0x3E, 0xC001: 0xA5, 0xC002: 0x76}, 3, None),
    ("rom-bank", bytes([0x3E, 2, 0xEA, 0, 0x20, 0xC3, 0, 0x40]), {}, {}, 5, None),
    (
        "eram-banks",
        bytes(
            [
                0x3E,
                0x0A,
                0xEA,
                0,
                0,
                0x3E,
                2,
                0xEA,
                0,
                0x40,
                0x3E,
                0xA5,
                0xEA,
                0,
                0xA0,
                0x3E,
                0,
                0xEA,
                0,
                0x40,
                0xFA,
                0,
                0xA0,
                0x3E,
                2,
                0xEA,
                0,
                0x40,
                0xFA,
                0,
                0xA0,
                0x76,
            ]
        ),
        {},
        {},
        13,
        None,
    ),
]


@pytest.mark.parametrize(
    "name,program,initial,memory,steps,wake", CASES, ids=[case[0] for case in CASES]
)
def test_full_memory_control_matches_token_path_and_independent_bus(
    variants, name, program, initial, memory, steps, wake
):
    image = bytearray(program.ljust(1 << 20, b"\0"))
    if name == "rom-bank":
        image[0x8000:0x8003] = bytes([0x3E, 0xA5, 0x76])
    image = bytes(image)
    results = []
    vector_state = None
    for vector, (compiled, weights), replay in (
        (False, variants[0], False), (True, variants[1], False), (True, variants[1], True)
    ):
        cls = FeedbackMachine if vector else Machine
        kwargs = {"backend": NativeFeedbackExecutor} if vector else {}
        machine = cls(
            compiled, weights, image, initial=initial, memory=memory, timing="reads", **kwargs
        )
        tape = FeedbackTape(machine, atomic=True) if replay else None
        initial_inputs = machine.input_trace.copy()
        spans, edges = [], {}
        if name == "irq-reassert":
            machine.host.reload_delay = 4
        for index in range(steps):
            if index == wake:
                start = len(machine.input_trace)
                machine.set_buttons(1)
                edges[index] = machine.input_trace[start:].copy()
            start, cycle = len(machine.input_trace), machine.host.cycle
            tape.step() if tape else machine.instruction()
            spans.append((start, len(machine.input_trace), cycle))
        if vector:
            if replay:
                assert machine.backend.matches_numeric_state(vector_state)
                assert machine.backend.position == vector_state["position"]
                if name in ("closed-halt", "closed-branch"):
                    assert tape.reused_forwards > 0
                tape.detach()
            else:
                vector_state = machine.backend.capture_numeric_state()
        reference = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
        original = reference.bus
        reference.bus = PhaseBus(image, "mbc3", dmg_io=True)
        reference.bus.__dict__.update(original.__dict__)
        for event, _ in initial_inputs:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        for index, (start, end, cycle) in enumerate(spans):
            if index in edges:
                reference.stopped = False  # Same disclosed external button edge.
                for event, _ in edges[index]:
                    if event.address >= 0:
                        reference.bus.ram[event.address] = event.value
            reference.bus.begin(machine.input_trace[start:end], cycle)
            assert compare(machine.commits[index], reference) == 1
            reference.bus.finish(machine.commits[index][core.FIELDS.index(core.CYCLES)] % 256)
        results.append(
            (machine.commits, machine.phase_tokens, machine.input_trace, machine.host.snapshot())
        )
        if name in ("rom-bank", "eram-banks", "ram-fetch"):
            assert reference.a == 0xA5
        if name == "irq-reassert":
            assert machine.commits[0][core.FIELDS.index(core.IF)] % 256 == 4
    assert results[0] == results[1] == results[2]
