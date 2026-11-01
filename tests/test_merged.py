import copy

import numpy as np
import pytest
import torch
from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.merged import MergedQwenSM83
from qwengameboy.player import Action, ActionRun
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def combined(tmp_path_factory):
    torch.set_num_threads(1)
    torch.manual_seed(713)
    config = Qwen3_5TextConfig(
        hidden_size=128,
        intermediate_size=128,
        num_hidden_layers=2,
        layer_types=["linear_attention", "full_attention"],
        linear_num_key_heads=1,
        linear_num_value_heads=1,
        linear_key_head_dim=128,
        linear_value_head_dim=128,
        num_attention_heads=1,
        num_key_value_heads=1,
        head_dim=128,
        vocab_size=256,
        tie_word_embeddings=True,
    )
    language = Qwen3_5ForCausalLM(config).to(torch.bfloat16).eval()
    circuit = emit(core.compile_core())
    model = MergedQwenSM83(language, circuit)
    path = tmp_path_factory.mktemp("merged") / "combined.safetensors"
    model.save(path)
    return path, language


def assert_numeric_equal(left, right):
    assert left["position"] == right["position"]
    assert left["next_token"] == right["next_token"]
    for a, b in zip(left["state"], right["state"]):
        assert np.array_equal(a["history"], b["history"])
        assert a["recurrent"].keys() == b["recurrent"].keys()
        for key in a["recurrent"]:
            assert np.array_equal(a["recurrent"][key], b["recurrent"][key])


def test_loaded_combined_model_routes_actual_layers_and_preserves_both_banks(combined, tmp_path):
    path, baseline = combined
    model = MergedQwenSM83.load(str(path))
    program = bytes([0x3E, 0x2A, 0x06, 0x04, 0x80, 0xEA, 0, 0xC0, 0x18, 0xFD])
    machine = model.attach(program)
    reference = oracle(program)
    cpu_before = model.executor.snapshot()
    with torch.inference_mode():
        expected = baseline(torch.tensor([[7, 13, 29]]), use_cache=True, logits_to_keep=1)
    logits = model([7, 13, 29])
    assert torch.equal(logits, expected.logits[0, -1]), {
        "max_abs": (logits - expected.logits[0, -1]).abs().max().item(),
        "baseline_attention": baseline.config._attn_implementation,
        "loaded_attention": model.language.config._attn_implementation,
        "parameter_differences": [
            name
            for name, value in baseline.state_dict().items()
            if not torch.equal(value, model.language.state_dict()[name])
        ],
        "config_differences": [
            (key, baseline.config.to_dict().get(key), value)
            for key, value in model.language.config.to_dict().items()
            if value != baseline.config.to_dict().get(key)
        ],
    }
    assert_numeric_equal(cpu_before, model.executor.snapshot())
    language_before = copy.deepcopy(model.language_cache)
    for _ in range(4):
        machine.instruction()
        compare(list(machine.commits[-1]), reference)
    for a, b in zip(language_before.layers, model.language_cache.layers):
        if hasattr(a, "keys"):
            assert torch.equal(a.keys, b.keys)
            assert torch.equal(a.values, b.values)
        else:
            assert torch.equal(a.recurrent_states[0], b.recurrent_states[0])
            assert torch.equal(a.conv_states[0], b.conv_states[0])
    state_path = tmp_path / "state.safetensors"
    checkpoint.save_snapshot(model.snapshot(), state_path)
    saved = checkpoint.load_snapshot(state_path)
    cpu_before = model.executor.snapshot()
    logits = model([37])
    with torch.inference_mode():
        expected_next = baseline(
            torch.tensor([[37]]),
            past_key_values=expected.past_key_values,
            use_cache=True,
            logits_to_keep=1,
        )
    assert torch.equal(logits, expected_next.logits[0, -1])
    assert_numeric_equal(cpu_before, model.executor.snapshot())
    machine.instruction()
    continuation = machine.snapshot()
    model.restore(saved)
    assert torch.equal(model([37]), logits)
    machine.instruction()
    assert machine.commits == continuation["commits"]
    assert_numeric_equal(model.executor.snapshot(), continuation["cpu"])
    fresh = MergedQwenSM83.load(str(path))
    fresh.attach(program)
    fresh.restore(saved)
    assert torch.equal(fresh([37]), logits)
    fresh.machine.instruction()
    assert_numeric_equal(fresh.executor.snapshot(), continuation["cpu"])


def test_combined_model_refuses_cross_vocabulary_and_wrong_identity(combined):
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    model.attach(bytes([0]))
    with pytest.raises(ValueError, match="reserved CPU"):
        model([model.cpu_offset])
    with pytest.raises(ValueError, match="reserved CPU"):
        model(7, stream="cpu")
    with pytest.raises(ValueError, match="only the language bank"):
        model.to(torch.float16)
    saved = model.snapshot()
    saved["bundle_hash"] = "different"
    with pytest.raises(ValueError, match="identity"):
        model.restore(saved)


def test_pending_action_deadline_survives_disk_restore_without_repeated_button(combined, tmp_path):
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    model.attach(bytes([0x18, 0xFE]))
    model([11, 17])
    model.pending = ActionRun(model.machine, Action(("RIGHT",), 1))
    assert model.advance(2) is None
    deadline = model.pending.target_frames
    position = model.executor.position
    state = tmp_path / "pending.safetensors"
    checkpoint.save_snapshot(model.snapshot(), state)
    saved = checkpoint.load_snapshot(state)
    assert model.advance(3) is None
    expected = model.executor.snapshot()
    expected_inputs = copy.deepcopy(model.machine.input_trace)
    model.restore(saved)
    assert model.executor.position == position
    assert model.pending.target_frames == deadline
    assert model.pending.instructions == 2
    assert model.machine.host.buttons == 1
    assert model.advance(3) is None
    assert_numeric_equal(model.executor.snapshot(), expected)
    assert model.machine.input_trace == expected_inputs
    saved["cache_api"] = "incompatible"
    with pytest.raises(ValueError, match="identity"):
        model.restore(saved)
