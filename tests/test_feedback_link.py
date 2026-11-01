"""Reuse the established phased-link oracles with actual vector CPU weights."""

import pytest
import test_async_link as phased
import test_atomic_tape as atomic
import test_forward_tape as replay
import test_linked_validation as checked
from test_feedback_control import CASES
from test_feedback_control import variants as full_variants  # noqa: F401

from qwengameboy import core
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.core_validate import oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.fixture(
    scope="module",
    params=[(False, False), (True, False), (False, True), (True, True)],
    ids=["end-field", "start-field", "end-packet", "start-packet"],
)
def vector(request):
    compiled = core.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        feedback=True,
        bus_start=request.param[0],
        phase_feedback=request.param[1],
    )
    return compiled, emit(compiled)


@pytest.fixture(autouse=True)
def vector_constructor(monkeypatch):
    def machine(*args, **kwargs):
        return FeedbackMachine(*args, backend=NativeFeedbackExecutor, **kwargs)

    for module in (phased, replay, checked):
        monkeypatch.setattr(module, "Machine", machine)


@pytest.mark.parametrize(
    "name,disk",
    [
        ("different_fetch_lengths_and_mid_instruction_snapshot", True),
        ("asymmetric_actual_serial_and_mid_instruction_cable_disk_replay", True),
        ("independent_irq_ack_stack_and_data_read_schedules", False),
        ("halted_peer_timer_irq_wakes_on_shared_clock", False),
        ("snapshot_retains_generated_commit_waiting_for_clock_tail", True),
        ("undefined_opcode_stops_link_and_healthy_snapshot_restores", False),
        ("ordinary_controller_input_during_asymmetric_record_replays_once", True),
    ],
)
def test_vector_phases_against_existing_independent_oracles(vector, tmp_path, name, disk):
    test = getattr(phased, "test_" + name)
    test(vector, tmp_path) if disk else test(vector)


def test_vector_checked_pair_safe_disk_and_pending_reference_state(vector, tmp_path):
    checked.test_checked_pair_persists_pending_record_and_independent_references(vector, tmp_path)


def test_vector_reference_mismatch_cannot_supply_cpu_results(vector):
    checked.test_reference_mismatch_stops_without_supplying_cpu_results(vector)


def test_vector_numeric_replay_rebinds_at_partial_disk_boundary(vector, tmp_path):
    replay.test_async_tape_every_boundary_input_exit_and_partial_disk_restore(vector, tmp_path)


@pytest.mark.parametrize("source", ["timer", "serial"])
def test_vector_numeric_replay_wakes_from_actual_peripherals(vector, source):
    replay.test_async_tape_timer_and_actual_cable_exit_match_physical(vector, source)


def test_vector_atomic_records_match_every_physical_bit_and_wake(vector, tmp_path):
    # HALT IO coalescing remains unqualified for this protocol.
    atomic.test_atomic_peer_records_match_every_physical_state_and_wake(vector, tmp_path, False)


def test_full_memory_paired_banks_match_token_vector_and_literal_replay(full_variants):  # noqa: F811
    images = []
    for name in ("rom-bank", "eram-banks"):
        case = next(case for case in CASES if case[0] == name)
        image = bytearray(case[1].ljust(1 << 20, b"\0"))
        if name == "rom-bank":
            image[0x8000:0x8003] = b"\x3e\xa5\x76"
        images.append(bytes(image))
    histories, numeric = [], None
    for vector, (compiled, weights), tape in (
        (False, full_variants[0], False),
        (True, full_variants[1], False),
        (True, full_variants[1], True),
    ):
        cls = FeedbackMachine if vector else Machine
        options = {"backend": NativeFeedbackExecutor} if vector else {}
        machines = [cls(compiled, weights, image, timing="reads", **options) for image in images]
        references = []
        for m, image in zip(machines, images, strict=True):
            ref = oracle(image, mapper="mbc3", dmg_io=True)
            previous = ref.bus
            ref.bus = PhaseBus(image, "mbc3", dmg_io=True)
            ref.bus.__dict__.update(previous.__dict__)
            for event, _ in m.input_trace:
                if event.address >= 0:
                    ref.bus.ram[event.address] = event.value
            references.append(ref)
        scheduler = PhasedLinkedMachines(*machines)
        driver = LinkedValidation(scheduler, references)
        if tape:
            scheduler.enable_forward_tapes(atomic=True)
        for _ in range(128):
            driver.step()
        assert all(ref.a == 0xA5 for ref in references)
        assert machines[1].eram[2 * 0x2000] == 0xA5
        histories.append(
            [(m.commits, m.phase_tokens, m.input_trace, m.host.snapshot()) for m in machines]
        )
        if vector:
            if tape:
                for saved, m in zip(numeric, machines, strict=True):
                    assert m.backend.matches_numeric_state(saved)
                    assert m.backend.position == saved["position"]
                assert all(
                    t.reused_forwards > 0 and t.atomic_records > 0 for t in scheduler.forward_tapes
                )
            else:
                numeric = [m.backend.capture_numeric_state() for m in machines]
    assert histories[0] == histories[1] == histories[2]
