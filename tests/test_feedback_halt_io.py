"""Independent wake, cable and stock-HF checks for coalesced vector input."""

import numpy as np
import pytest
import test_halt_io as halted
from test_feedback_link import vector, vector_constructor  # noqa: F401
from test_halt_frame import (
    test_actual_halted_dma_frame_matches_independent_c_and_coordinate_pixels as halted_frame,
)

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor, StockExecutor
from qwengameboy.feedback_tape import FeedbackTape
from qwengameboy.idle_cache import same_state
from qwengameboy.phase_reference import PhaseBus


@pytest.mark.parametrize("source", ["timer", "joypad", "serial", "ppu"])
@pytest.mark.parametrize("atomic", [False, True])
def test_vector_coalescing_matches_eager_wake_and_exact_disk_replay(
    vector, tmp_path, source, atomic  # noqa: F811
):
    halted.test_coalesced_halt_matches_eager_cpu_and_host_and_exact_physical_tape(
        vector, tmp_path, source, atomic
    )


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_phase_packet_coalesced_dma_frame_matches_independent_pixels(tmp_path, bus_start):
    halted_frame(tmp_path, bus_start, True, feedback=True, phase_feedback=True)


@pytest.mark.parametrize("packet", [False, True], ids=("fields", "packet"))
def test_coalesced_vector_wake_matches_each_stock_hf_and_numpy_forward(packet):
    import torch

    from qwengameboy.numpy_backend import Executor
    from qwengameboy.weights import emit

    torch.set_num_threads(1)
    c = core.compile_core(
        ((0, "rom"), (0xFF00, "ram"), (0xFF80, "ram")),
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True,
        dmg_io=True, feedback=True, phase_feedback=packet,
    )
    weights, _ = emit(c)

    class Checked(StockExecutor):
        def __init__(self, model):
            super().__init__(model)
            self.numeric = Executor(model)
            self.native = NativeFeedbackExecutor(model)

        def forward(self, token):
            result = super().forward(token)
            assert self.numeric.forward(token) == self.native.forward(token) == result
            assert same_state(self.numeric.snapshot(), self.native)
            if result == core.FEEDBACK:
                for name in ("feedback_pending", "feedback_trace"):
                    expected = getattr(self, name).float().numpy().reshape(-1)
                    for executor in (self.numeric, self.native):
                        assert np.array_equal(
                            expected.view(np.uint32), getattr(executor, name).view(np.uint32)
                        )
            return result

    image = b"\x76\xf0\x04\xe0\xb0\x10\0"
    initial, memory = {core.IF: 0, core.IE: 16}, {0xFF00: 0x20}
    slow, fast = [FeedbackMachine(
        c, weights, image, initial, memory, backend=backend, timing="reads"
    ) for backend in (Checked, NativeFeedbackExecutor)]
    for m in (slow, fast):
        m.host.divider = 250
        m.enable_halt_io()
    tape = FeedbackTape(fast, atomic=True)
    ref = oracle(image, initial, memory, dmg_io=True)
    bus = PhaseBus(ref.bus.rom, dmg_io=True)
    bus.__dict__.update(ref.bus.__dict__)
    ref.bus = bus
    for i in range(16):
        cycle, offset = slow.host.cycle, len(slow.input_trace)
        if i == 6:
            for m in (slow, fast):
                m.set_buttons(1)
        slow.instruction()
        fields, _ = tape.step()
        bus.begin(slow.input_trace[offset:], cycle)
        compare(slow.commits[-1], ref)
        bus.finish(fields[core.CYCLES])
        assert slow.commits == fast.commits and slow.phase_tokens == fast.phase_tokens
        assert slow.input_trace == fast.input_trace
        assert slow.host.snapshot() == fast.host.snapshot()
        assert same_state(slow.backend.numeric.snapshot(), fast.backend)
        if fields[core.STATUS] & 8:
            break
    else:
        raise AssertionError("bounded coalesced vector wake did not finish")
    assert slow.host.mirror[0xFFB0] == bus.ram[0xFFB0] == 1
    assert slow.halt_io.sync_events > 0
    assert tape.reused_forwards > 0 and tape.atomic_records > 0
