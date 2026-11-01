"""Emitted timing packets retain canonical phase and independent CPU traces."""

import copy

import pytest
from test_feedback_control import CASES

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor, words
from qwengameboy.feedback_tape import FeedbackTape
from qwengameboy.peripherals import Event
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True], ids=["end-of-M", "start-of-M"])
def circuits(request):
    variants = []
    for packet in (False, True):
        compiled = core.compile_core(
            ((0, "rom"), (0xC000, "ram"), (0xFF00, "ram"), (0xFF80, "ram")),
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            feedback=True,
            phase_feedback=packet,
            bus_start=request.param,
        )
        variants.append((compiled, emit(compiled)))
    return variants


@pytest.mark.parametrize(
    "case",
    [
        *CASES[:9],
        ("unserviced-if", b"\0\x76", {core.IF: 1}, {}, 2, None),
        (
            "other-pending-if",
            b"\0",
            {core.STATUS: 1, core.IF: 5, core.IE: 4, core.SPLO: 0x40, core.SPHI: 0xC0},
            {},
            1,
            None,
        ),
    ],
    ids=lambda case: case[0],
)
def test_phase_packet_preserves_each_record_and_independent_access(circuits, case):
    name, image, initial, memory, steps, wake = case
    image = image.ljust(128, b"\0")
    results, numeric = [], None
    for packet, (compiled, weights), replay in (
        (False, circuits[0], False),
        (True, circuits[1], False),
        (True, circuits[1], True),
    ):
        machine = FeedbackMachine(
            compiled,
            weights,
            image,
            initial,
            memory,
            backend=NativeFeedbackExecutor,
            timing="reads",
        )
        ref = oracle(image, initial, memory, dmg_io=True)
        previous = ref.bus
        ref.bus = PhaseBus(previous.rom, dmg_io=True, bus_start=compiled.tables["bus_start"])
        ref.bus.__dict__.update(previous.__dict__)
        for event, _ in machine.input_trace:
            if event.address >= 0:
                ref.bus.ram[event.address] = event.value
        if name == "irq-reassert":
            machine.host.reload_delay = 4
        tape = FeedbackTape(machine, atomic=True) if replay else None
        for index in range(steps):
            if index == wake:
                before = len(machine.input_trace)
                machine.set_buttons(1)
                ref.stopped = False
                for event, _ in machine.input_trace[before:]:
                    if event.address >= 0:
                        ref.bus.ram[event.address] = event.value
            start, cycle = len(machine.input_trace), machine.host.cycle
            tape.step() if tape else machine.instruction()
            ref.bus.begin(machine.input_trace[start:], cycle)
            try:
                compare(machine.commits[-1], ref)
            except AssertionError as error:
                raise AssertionError(
                    f"{name}: packet={packet}, replay={replay}, record={index}"
                ) from error
            ref.bus.finish(machine.commits[-1][core.FIELDS.index(core.CYCLES)] % 256)
        results.append((machine.commits, machine.phase_tokens, machine.host.snapshot()))
        if packet:
            if replay:
                assert machine.backend.matches_numeric_state(numeric)
                assert machine.backend.position == numeric["position"]
                if name.startswith("closed-"):
                    assert tape.reused_forwards > 0
                tape.detach()
            else:
                numeric = machine.backend.capture_numeric_state()
    assert results[0] == results[1] == results[2]


def test_phase_packet_rejects_cpu_packet_in_schedule(circuits):
    c, weights = circuits[1]
    machine = FeedbackMachine(c, weights, b"\0", backend=NativeFeedbackExecutor, timing="reads")
    machine.prepare_reads()
    machine.backend.forward(core.STEP)
    saved = copy.deepcopy(machine.backend.feedback_trace)
    with pytest.raises(RuntimeError, match="phase feedback mode"):
        machine.phase_schedule()
    assert (saved == machine.backend.feedback_trace).all()


@pytest.mark.parametrize(
    "initial",
    [
        {core.IF: 1},
        {core.STATUS: 1, core.IF: 4, core.IE: 4},
        {core.STATUS: 1, core.IF: 5, core.IE: 4},
    ],
)
def test_phase_input_is_the_exact_emitted_ack_embedding(circuits, initial):
    c, weights = circuits[1]
    machine = FeedbackMachine(
        c, weights, b"\0", initial=initial, backend=NativeFeedbackExecutor, timing="reads"
    )
    machine.prepare_fetches()
    machine.inject([Event(machine.host.cycle, -3, core.PREPARE, "compiled-read-phase")])
    assert machine.backend.next_token == core.FEEDBACK
    ack = words(machine.backend.feedback_trace, 6)[-2]
    assert machine.backend.feedback_pending.tobytes() == machine.backend.embedding[ack].tobytes()
    before = machine.backend.position
    _, _, actual_ack = machine.phase_schedule()
    assert actual_ack == ack and machine.backend.position == before + 1


def test_pending_phase_packet_safe_disk_and_fresh_weight_continuation(circuits, tmp_path):
    c, weights = circuits[1]
    image = b"\0".ljust(128, b"\0")
    initial = {core.STATUS: 1, core.IF: 5, core.IE: 4}
    machine = FeedbackMachine(
        c, weights, image, initial, backend=NativeFeedbackExecutor, timing="reads"
    )
    machine.prepare_fetches()
    machine.inject([Event(machine.host.cycle, -3, core.PREPARE, "compiled-read-phase")])
    saved, bundle = tmp_path / "phase.safetensors", tmp_path / "cpu.safetensors"
    checkpoint.save_snapshot(machine.snapshot(), saved)
    checkpoint.save(weights, bundle)
    wanted = machine.phase_schedule()
    numeric = machine.backend.capture_numeric_state()
    loaded = checkpoint.load(bundle)
    fresh = FeedbackMachine(
        checkpoint.descriptor(loaded),
        loaded,
        image,
        backend=NativeFeedbackExecutor,
        timing="reads",
    )
    fresh.restore(checkpoint.load_snapshot(saved))
    assert fresh.phase_schedule() == wanted
    assert fresh.backend.matches_numeric_state(numeric)
    assert fresh.backend.position == numeric["position"]
    assert fresh.phase_tokens == machine.phase_tokens and fresh.input_trace == machine.input_trace
    assert fresh.host.snapshot() == machine.host.snapshot()


@pytest.mark.parametrize("kwargs", [{"phase_feedback": 1}, {"phase_feedback": True}])
def test_phase_feedback_requires_explicit_parent_protocol(kwargs):
    with pytest.raises(ValueError, match="phase feedback requires"):
        core.compile_core(**kwargs)


def test_all_base_and_cb_first_retirements_use_actual_phase_packets(circuits):
    compiled, weights = circuits[1]
    initial = {
        core.PCLO: 64, core.A: 0x81, core.B: 0xC0, core.F: 0x10,
        core.C: 1, core.D: 0xC0, core.E: 2, core.H: 0xC0, core.L: 3,
        core.SPLO: 0x40, core.SPHI: 0xC0,
    }
    memory = {0xC001: 0x42, 0xC002: 0x24, 0xC003: 0x81, 0xC040: 0x10, 0xC041: 0}
    for prefix in (False, True):
        for opcode in range(256):
            image = bytearray(128)
            image[64:67] = bytes([0xCB, opcode, 0]) if prefix else bytes([opcode, 0x10, 0])
            image = bytes(image)
            machine = FeedbackMachine(
                compiled, weights, image, initial, memory,
                backend=NativeFeedbackExecutor, timing="reads",
            )
            if not prefix and opcode in core.ILLEGAL:
                with pytest.raises(RuntimeError, match="undefined-opcode trap"):
                    machine.instruction()
                assert not machine.commits and machine.backend.next_token == core.TRAP
                continue
            reference = oracle(image, initial, memory, dmg_io=True)
            previous = reference.bus
            reference.bus = PhaseBus(
                previous.rom, dmg_io=True, bus_start=compiled.tables["bus_start"]
            )
            reference.bus.__dict__.update(previous.__dict__)
            for event, _ in machine.input_trace:
                if event.address >= 0:
                    reference.bus.ram[event.address] = event.value
            start, cycle = len(machine.input_trace), machine.host.cycle
            machine.instruction()
            reference.bus.begin(machine.input_trace[start:], cycle)
            try:
                assert compare(machine.commits[-1], reference) == 1
                reference.bus.finish(machine.commits[-1][core.FIELDS.index(core.CYCLES)] % 256)
            except AssertionError as error:
                raise AssertionError(
                    f"{'CB' if prefix else 'base'} {opcode:02x}, "
                    f"bus_start={compiled.tables['bus_start']}"
                ) from error
