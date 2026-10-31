import json
from pathlib import Path

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit


def test_actual_weights_against_pinned_hardware_io_vectors():
    fixture = json.loads((Path(__file__).parent / "oracles/dmg_io_vectors.json").read_text())
    assert len(fixture["vectors"]) == 142
    c = k.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    w = emit(c)
    executor = NativeExecutor(w)

    def backend(weights):
        assert weights is w
        executor.reset()
        return executor

    for address, mask, written, expected in fixture["vectors"]:
        program = bytes(
            [0x3E, written, 0xE0, address & 255, 0xF0, address & 255, 0xE6, mask, 0x10, 0]
        )
        m = Machine(c, w, program, backend=backend, timing="reads")
        reference = oracle(program, dmg_io=True)
        for event, _ in m.input_trace:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        for _ in range(5):
            offset = len(m.input_trace)
            m.instruction()
            compare(list(m.commits[-1]), reference)
            for event, _ in m.input_trace[offset:]:
                if event.address >= 0:
                    reference.bus.ram[event.address] = event.value
        fields = dict(zip(k.FIELDS, (t % 256 for t in m.commits[-1])))
        assert fields[k.A] == expected & mask, f"address={address:04x} write={written:02x}"


def test_unused_io_has_no_backing_page_and_matches_stock_hf():
    import torch

    from qwengameboy.weights import emit as dense
    from qwengameboy.weights import free_run

    torch.set_num_threads(1)
    c = k.compile_core(((0, "rom"),), dmg_io=True)
    model, _ = dense(c)
    program = bytes([0x3E, 0, 0xE0, 0x4F, 0xF0, 0x4F, 0x76])
    records, _ = free_run(model, k.seed(program), limit=150)
    reference = oracle(program, dmg_io=True)
    assert compare(records, reference) == 4 and reference.a == 255
    assert NativeExecutor(model).run(k.seed(program)) == records
