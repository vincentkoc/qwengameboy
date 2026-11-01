import hashlib
import json
import subprocess
import sys
from dataclasses import replace

import numpy as np
import pytest
import torch

from qwengameboy import checkpoint
from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.current_sample_weights import compact
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit
from qwengameboy.stock_loader import from_circuit
from qwengameboy.validate import HOME_BREW, compare
from qwengameboy.weights import free_run


@pytest.fixture(scope="module")
def weights():
    torch.set_num_threads(1)
    return emit(compile_spike())


def test_actual_one_tap_stock_hf_logits_and_free_running_cpu_match_four_taps(weights, tmp_path):
    reduced = compact(weights)
    assert reduced.config["linear_conv_kernel_dim"] == 1
    assert weights.config["linear_conv_kernel_dim"] == 4
    assert reduced.machine == weights.machine
    assert reduced.config.keys() == weights.config.keys()
    assert all(
        reduced.config[k] == v for k, v in weights.config.items() if k != "linear_conv_kernel_dim"
    )
    for name, value in weights.weights.items():
        if ".conv1d.weight" in name:
            assert torch.equal(reduced.weights[name], value[..., -1:])
        else:
            assert reduced.weights[name] is value

    logits, traces = [[], []], []
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for i, emitted in enumerate((weights, reduced)):
        model = from_circuit(emitted)

        def retain(_module, _args, output, i=i):
            logits[i].append(output.logits[0, -1].detach().contiguous().view(torch.uint8).clone())

        hook = model.register_forward_hook(retain)
        try:
            trace, _ = free_run(model, prompt, limit=512)
            traces.append(trace)
        finally:
            hook.remove()
    assert traces[0] == traces[1] and compare(traces[1], HOME_BREW) == (21, 152)
    assert len(logits[0]) == len(logits[1]) > 0
    assert all(torch.equal(a, b) for a, b in zip(*logits, strict=True))

    path = tmp_path / "one-tap.safetensors"
    source, report = tmp_path / "original.safetensors", tmp_path / "conversion.json"
    checkpoint.save(weights, source)
    command = [
        sys.executable,
        "-m",
        "qwengameboy.current_sample_weights",
        "--source",
        str(source),
        "--output",
        str(path),
        "--private-report",
        str(report),
    ]
    subprocess.run(command, check=True, capture_output=True, timeout=30)
    manifest = json.loads(report.read_text())
    assert manifest["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert manifest["output_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert manifest["source_unchanged"] and not manifest["snapshot_conversion"]
    assert manifest["output_bytes"] < manifest["source_bytes"]
    assert subprocess.run(command, check=False, capture_output=True, timeout=30).returncode == 2
    alias = command[:-1] + [str(source)]
    assert subprocess.run(alias, check=False, capture_output=True, timeout=30).returncode == 2
    assert manifest["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert manifest["output_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    fresh = checkpoint.load(path)
    for emitted in (weights, reduced, fresh):
        assert NativeExecutor(emitted).run(prompt, limit=512) == traces[0]
    old, new = Executor(weights), Executor(fresh)
    for token in prompt + traces[0][:-1]:
        assert old.forward(token) == new.forward(token)
        for a, b in zip(old.state, new.state, strict=True):
            assert np.array_equal(
                a["history"][:, -1:].view(np.uint32), b["history"].view(np.uint32)
            )
            for head in a["recurrent"]:
                assert np.array_equal(
                    a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
                )


@pytest.mark.parametrize("bad", [0.5, float("inf"), float("nan"), -1.0])
def test_compaction_rejects_unqualified_filter_without_changing_source(weights, bad):
    changed = dict(weights.weights)
    name = "model.layers.0.linear_attn.conv1d.weight"
    changed[name] = changed[name].clone()
    changed[name][0, 0, 0] = bad
    with pytest.raises(ValueError, match="zero prefix"):
        compact(replace(weights, weights=changed))
    assert torch.count_nonzero(weights.weights[name][..., :3]) == 0
    with pytest.raises(ValueError, match="four-tap"):
        compact(compact(weights))


def test_cross_kernel_snapshot_is_rejected_before_numeric_mutation(weights):
    old, new = NativeExecutor(weights), NativeExecutor(compact(weights))
    assert old.model_hash != new.model_hash
    before = new.capture_numeric_state()
    with pytest.raises(ValueError, match="incompatible"):
        new.restore(old.snapshot())
    assert new.matches_numeric_state(before) and new.position == 0


@pytest.mark.parametrize("bad", [0.5, 2.0, -1.0, float("inf"), float("nan")])
def test_compaction_rejects_nonunit_current_tap(weights, bad):
    name = "model.layers.0.linear_attn.conv1d.weight"
    changed = dict(weights.weights)
    changed[name] = changed[name].clone()
    changed[name][0, 0, -1] = bad
    with pytest.raises(ValueError, match="zero/unit"):
        compact(replace(weights, weights=changed))
