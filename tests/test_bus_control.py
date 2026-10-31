import pytest

from qwengameboy import core as k
from qwengameboy.circuit import STEP, token
from qwengameboy.core_validate import compare, oracle
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def executor():
    return NativeExecutor(
        emit(k.compile_core(k.DEFAULT_PAGES + ((0xFE80, "ram"),), bus_control=True))
    )


@pytest.mark.parametrize(
    "flags,address", [(1, 0xC000), (1, 0xFFFF), (2, 0x8000), (4, 0xFE00), (6, 0xFE90)]
)
def test_compiled_bus_blocks_reads_writes_and_recovers(executor, flags, address):
    program = bytes(
        [
            0x3E,
            42,
            0xEA,
            address & 255,
            address >> 8,
            0xFA,
            address & 255,
            address >> 8,
            0x10,
            0,
            0xFA,
            address & 255,
            address >> 8,
            0x76,
        ]
    )
    memory = {address: 1} | dict(enumerate(program, 0xFF80))
    initial = {k.BUS: flags, k.PCLO: 0x80, k.PCHI: 0xFF}
    reference = oracle(b"", initial, memory)
    executor.reset()
    tokens = executor.run(k.seed(b"", initial, memory))
    assert compare(tokens, reference) == 4 and reference.a == 255
    reference.bus.control = 0
    reference.stopped = False
    tokens = executor.run([token(k.BUS, 0), k.WAKE, STEP])
    assert compare(tokens, reference) == 2 and reference.a == 1


def test_dma_blocks_rom_instruction_fetch_in_compiled_weights(executor):
    initial = {k.BUS: 1, k.SPLO: 0xFE, k.SPHI: 0xFF}
    executor.reset()
    for t in k.seed(b"", initial):
        executor.forward(t)
    tokens = []
    for _ in range(len(k.FIELDS) + 2):
        tokens.append(executor.next_token)
        executor.forward(executor.next_token)
    reference = oracle(b"", initial)
    assert compare(tokens, reference) == 1
    assert reference.pc == 0x38 and reference.sp == 0xFFFC


def test_peripheral_bus_gates_stock_hf_fidelity():
    import torch

    from qwengameboy.weights import emit as dense
    from qwengameboy.weights import free_run

    torch.set_num_threads(1)
    c = k.compile_core(((0, "rom"), (0xFE00, "ram")), bus_control=True)
    program = bytes([0x3E, 42, 0xEA, 0, 0xFE, 0xFA, 0, 0xFE, 0x76])
    initial = {k.BUS: 4}
    memory = {0xFE00: 1}
    model, _ = dense(c)
    actual, _ = free_run(model, k.seed(program, initial, memory), limit=200)
    assert compare(actual, oracle(program, initial, memory)) == 4
    assert NativeExecutor(model).run(k.seed(program, initial, memory)) == actual
