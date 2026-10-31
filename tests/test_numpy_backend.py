import hashlib

import numpy as np
import pytest
import torch

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.numpy_backend import Executor, bf16
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW, compare


def test_sparse_emitted_tensors_match_stock_trace_and_full_resume():
    circuit = emit(compile_spike())
    backend = Executor(circuit)
    tokens = backend.run(seed_tokens(HOME_BREW) + [STEP])
    assert compare(tokens, HOME_BREW) == (21, 152)
    digest = hashlib.sha256(b"".join(t.to_bytes(2, "little") for t in tokens)).hexdigest()
    assert digest == "8edaf130b822f99def9a885a07b613dd87954c17cb3db2f6c53f353587c2e643"
    backend.reset()
    for token in seed_tokens(HOME_BREW) + [STEP]:
        backend.forward(token)
    # Checkpoint in the middle of a record, not merely at an instruction boundary.
    for _ in range(17):
        backend.forward(backend.next_token)
    snapshot = backend.snapshot()
    expected = [backend.forward(backend.next_token) for _ in range(80)]
    backend.restore(snapshot)
    assert [backend.forward(backend.next_token) for _ in range(80)] == expected
    snapshot["model_hash"] = "wrong model"
    with pytest.raises(ValueError):
        backend.restore(snapshot)
    assert circuit.capacity()["coordinate_payload_bytes"] < 30_000_000


def test_numpy_bf16_rounding_matches_torch_ties_and_small_values():
    values = np.array([0.0, 1.0, -1.0, 1.00390625, 1.01171875, 1e-35, -1e-35, 2**40], np.float32)
    expected = torch.from_numpy(values).to(torch.bfloat16).float().numpy()
    assert np.array_equal(bf16(values), expected)
