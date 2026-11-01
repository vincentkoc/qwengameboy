import copy

import pytest
import torch

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.feedback import FeedbackMachine, StockExecutor
from qwengameboy.sparse_weights import emit as sparse
from qwengameboy.stock_loader import from_circuit, load
from qwengameboy.weights import emit


def identical_bits(left, right):
    return (
        left.dtype == right.dtype
        and left.shape == right.shape
        and torch.equal(
            left.reshape(-1).contiguous().view(torch.uint8),
            right.reshape(-1).contiguous().view(torch.uint8),
        )
    )


@pytest.fixture(scope="module")
def emitted():
    torch.set_num_threads(1)
    compiled = core.compile_core(
        ((0, "rom"), (0xC000, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        feedback=True,
    )
    return compiled, sparse(compiled), emit(compiled)[0]


def test_fresh_safe_file_stock_hf_layers_vectors_and_every_logit_exact(
    emitted, tmp_path, monkeypatch
):
    compiled, sparse_weights, original = emitted
    path = tmp_path / "emitted.safetensors"
    checkpoint.save(sparse_weights, path)
    monkeypatch.setattr(
        core, "compile_core", lambda *_a, **_k: pytest.fail("loader recompiled graph")
    )
    fresh = load(path)
    old_weights, new_weights = original.state_dict(), fresh.state_dict()
    assert old_weights.keys() == new_weights.keys()
    for name in old_weights:
        assert old_weights[name].dtype == new_weights[name].dtype
        assert identical_bits(old_weights[name], new_weights[name]), name
    old_buffers, new_buffers = dict(original.named_buffers()), dict(fresh.named_buffers())
    assert old_buffers.keys() == new_buffers.keys()
    for name, buffer in old_buffers.items():
        assert buffer.dtype == new_buffers[name].dtype
        assert identical_bits(buffer, new_buffers[name]), name
    program = bytes([0x3E, 42, 0x3C, 0x76])
    machines, logits = [], [[], []]
    for index, model in enumerate((original, fresh)):

        def retain(_m, _a, output, index=index):
            logits[index].append(output.logits[0, -1].detach().clone())

        hook = model.register_forward_hook(retain)
        try:
            machine = FeedbackMachine(
                compiled, model, program, backend=StockExecutor, timing="reads"
            )
            machine.run()
            machines.append(machine)
        finally:
            hook.remove()
    assert len(logits[0]) == len(logits[1]) > 0
    assert all(identical_bits(a, b) for a, b in zip(*logits, strict=True))
    assert machines[0].commits == machines[1].commits
    assert compare([t for row in machines[1].commits for t in row], oracle(program)) == 3
    assert machines[0].phase_tokens == machines[1].phase_tokens
    assert machines[0].input_trace == machines[1].input_trace
    assert machines[0].host.snapshot() == machines[1].host.snapshot()
    assert machines[0].backend.position == machines[1].backend.position
    print({"physical_forward_logit_vectors_bit_exact": len(logits[0]), "instructions": 3})


def test_dense_capacity_and_auxiliary_admission_before_allocation(emitted):
    _, weights, _ = emitted
    with pytest.raises(ValueError, match="dense circuit requires"):
        from_circuit(weights, max_dense_bytes=1)
    corrupt = copy.copy(weights)
    corrupt.machine = dict(weights.machine)
    corrupt.machine.pop("feedback_command")
    with pytest.raises(ValueError, match="declared command"):
        from_circuit(corrupt)
    with pytest.raises(ValueError, match="positive integer"):
        from_circuit(weights, max_dense_bytes=True)


def test_nonzero_inert_layer_rejected_before_materialization(emitted):
    compiled, weights, original = emitted
    corrupt = copy.copy(weights)
    corrupt.weights = dict(weights.weights)
    name = f"model.layers.{compiled.graph.n_layers()}.input_layernorm.weight"
    corrupt.weights[name] = torch.ones_like(original.state_dict()[name])
    with pytest.raises(ValueError, match="inert final attention"):
        from_circuit(corrupt, max_dense_bytes=1)
