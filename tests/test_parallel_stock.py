import pytest
import torch
from test_async_link import checked_driver

from qwengameboy import core
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.current_sample_weights import compact
from qwengameboy.feedback import FeedbackMachine, StockExecutor
from qwengameboy.native_runtime import native_machine
from qwengameboy.parallel_link import ParallelCommitMachines, ParallelPhaseMachines
from qwengameboy.sparse_weights import emit
from qwengameboy.stock_loader import from_circuit


@pytest.mark.parametrize("scheduler_class", [ParallelCommitMachines, ParallelPhaseMachines])
@pytest.mark.parametrize("bus_start", [False, True], ids=["end-of-M", "start-of-M"])
def test_parallel_one_tap_retirements_and_phases_match_actual_stock_hf(bus_start, scheduler_class):
    torch.set_num_threads(1)
    compiled = core.compile_core(
        ((0, "rom"), (0xC000, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        feedback=True,
        phase_feedback=True,
        bus_start=bus_start,
    )
    weights = compact(emit(compiled))
    model = from_circuit(weights)
    programs = [
        b"\x00\x3e\x81\x07\xea\x00\xc0\xfa\x00\xc0\x10\x00",
        b"\x00\x01\x34\x12\x04\x78\xea\x00\xc0\x10\x00",
    ]
    stock = PhasedLinkedMachines(
        *[
            FeedbackMachine(compiled, model, image, backend=StockExecutor, timing="reads")
            for image in programs
        ]
    )
    with scheduler_class(
        *[native_machine(compiled, weights, image) for image in programs]
    ) as parallel:
        stock_step, *_ = checked_driver(stock, programs)
        parallel_step, *_ = checked_driver(parallel, programs)
        for _ in range(32):
            expected = stock_step()
            assert parallel_step() == expected
            assert stock.states == parallel.states
            for actual, reference in zip(parallel.machines, stock.machines, strict=True):
                assert actual.commits == reference.commits
                assert actual.phase_tokens == reference.phase_tokens
                assert actual.input_trace == reference.input_trace
                assert actual.host.snapshot() == reference.host.snapshot()
                assert actual.backend.position == reference.backend.position
                assert actual.backend.next_token == reference.backend.next_token
            if not expected:
                break
        else:
            pytest.fail("finite stock/parallel programs did not terminate")
        assert parallel.parallel_commits > 0
