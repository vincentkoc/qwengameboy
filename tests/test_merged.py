import copy
import hashlib

import numpy as np
import pytest
import torch
from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.merged import MergedQwenSM83
from qwengameboy.player import Action, ActionRun
from qwengameboy.sparse_weights import emit


@pytest.fixture(
    scope="module", params=[False, True, "phase"], ids=["token", "vector", "phase-vector"]
)
def combined(tmp_path_factory, request):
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
    circuit = emit(
        core.compile_core(
            **(
                {
                    "bus_control": True,
                    "timed_reads": True,
                    "timed_fetches": True,
                    "timed_writes": True,
                    "feedback": True,
                    "phase_feedback": request.param == "phase",
                }
                if request.param
                else {}
            )
        )
    )
    model = MergedQwenSM83(language, circuit)
    path = tmp_path_factory.mktemp("merged") / "combined.safetensors"
    model.save(path)
    again = path.with_name("again.safetensors")
    model.save(again)
    assert hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(again.read_bytes()).digest()
    again.unlink()
    return path, language


def assert_numeric_equal(left, right):
    assert left["position"] == right["position"]
    assert left["next_token"] == right["next_token"]
    for a, b in zip(left["state"], right["state"]):
        assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
        assert a["recurrent"].keys() == b["recurrent"].keys()
        for key in a["recurrent"]:
            assert np.array_equal(
                a["recurrent"][key].view(np.uint32), b["recurrent"][key].view(np.uint32)
            )
    for name in ("feedback_pending", "feedback_trace"):
        a, b = left.get(name), right.get(name)
        if a is None or b is None:
            assert a is b is None
        else:
            assert np.array_equal(a.view(np.uint32), b.view(np.uint32))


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


def test_pending_generated_vector_survives_language_and_fresh_bundle_restore(combined, tmp_path):
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    if not model.cpu_feedback:
        pytest.skip("pending embedding is specific to vector protocol")
    program = bytes([0x3E, 42, 0x76])
    machine = model.attach(program)
    model([7, 11])
    machine.prepare_reads()
    assert machine.backend.forward(core.STEP) == core.FEEDBACK
    before = model.executor.snapshot()
    checkpoint.save_snapshot(model.snapshot(), tmp_path / "pending-vector.safetensors")
    saved = checkpoint.load_snapshot(tmp_path / "pending-vector.safetensors")
    wanted_logits = model([37])
    assert_numeric_equal(before, model.executor.snapshot())
    machine.instruction()
    assert compare(machine.commits[0], oracle(program)) == 1
    wanted = machine.snapshot()
    fresh = MergedQwenSM83.load(str(path))
    fresh.attach(program)
    fresh.restore(saved)
    assert_numeric_equal(before, fresh.executor.snapshot())
    actual = fresh([37])
    assert torch.equal(actual.view(torch.uint8), wanted_logits.view(torch.uint8))
    assert_numeric_equal(before, fresh.executor.snapshot())
    fresh.machine.instruction()
    assert_numeric_equal(wanted["cpu"], fresh.executor.snapshot())
    assert fresh.machine.commits == wanted["commits"]
    assert fresh.machine.host.snapshot() == wanted["host"]
    assert fresh.machine.phase_tokens == wanted["phase_tokens"]
    assert fresh.machine.input_trace == wanted["inputs"]
    assert fresh.language_ids == [7, 11, 37]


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


@pytest.mark.parametrize("scope", ["all", "mlp"])
def test_int8_language_bundle_keeps_cpu_exact_and_resumes_both_banks(combined, tmp_path, scope):
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    model.attach(bytes([0x3E, 0x2A, 0x18, 0xFE]))
    baseline = copy.deepcopy(model.language)
    with torch.inference_mode():
        baseline_logits = baseline(
            torch.tensor([[7, 13, 29]]), use_cache=True, logits_to_keep=1
        ).logits[0, -1]
    cpu_before = model.executor.snapshot()
    weights_before = {k: v.clone() for k, v in model.circuit_blocks.state_dict().items()}
    model.quantize_language_int8(scope=scope)
    assert model.language_quantization
    if scope == "mlp":
        assert len(model.language_quantization) == 6
        assert all(".mlp." in name for name in model.language_quantization)
        protected = {k: v for k, v in baseline.state_dict().items() if ".mlp." not in k}
        assert all(torch.equal(v, model.language.state_dict()[k]) for k, v in protected.items())
    assert model.bundle_hash is None
    assert_numeric_equal(cpu_before, model.executor.snapshot())
    assert all(
        torch.equal(v, model.circuit_blocks.state_dict()[k]) for k, v in weights_before.items()
    )
    quantized_path = tmp_path / "int8.safetensors"
    model.save(quantized_path)
    quantized_logits = model([7, 13, 29])
    cosine = torch.nn.functional.cosine_similarity(
        baseline_logits.float(), quantized_logits.float(), dim=0
    ).item()
    print(
        {
            "tiny_int8_baseline_max_error": (baseline_logits.float() - quantized_logits.float())
            .abs()
            .max()
            .item(),
            "tiny_int8_baseline_cosine": cosine,
            "tiny_int8_baseline_greedy_match": int(baseline_logits.argmax())
            == int(quantized_logits.argmax()),
        }
    )
    assert cosine > 0.99
    saved = model.snapshot()
    logits = model([37])
    model.machine.instruction()
    expected_cpu = model.executor.snapshot()
    fresh = MergedQwenSM83.load(str(quantized_path))
    fresh.attach(bytes([0x3E, 0x2A, 0x18, 0xFE]))
    fresh.restore(saved)
    assert fresh.language_quantization == model.language_quantization
    assert torch.equal(fresh([37]), logits)
    fresh.machine.instruction()
    assert_numeric_equal(fresh.executor.snapshot(), expected_cpu)
    with pytest.raises(ValueError, match="fresh unquantized"):
        fresh.quantize_language_int8()


def test_bounded_learned_products_preserve_cached_logits_cpu_and_disk(tmp_path, monkeypatch):
    from qwengameboy import language_int8

    torch.set_num_threads(1)
    torch.manual_seed(713)
    config = Qwen3_5TextConfig(
        hidden_size=512,
        intermediate_size=1025,
        num_hidden_layers=2,
        layer_types=["linear_attention", "full_attention"],
        linear_num_key_heads=1,
        linear_num_value_heads=1,
        linear_key_head_dim=128,
        linear_value_head_dim=128,
        num_attention_heads=4,
        num_key_value_heads=1,
        head_dim=128,
        vocab_size=256,
        tie_word_embeddings=True,
    )
    model = MergedQwenSM83(
        Qwen3_5ForCausalLM(config).to(torch.bfloat16).eval(), emit(core.compile_core())
    )
    model.quantize_language_int8(scope="mlp")
    baseline = copy.deepcopy(model.language)

    def enable(language, value):
        for module in language.modules():
            if isinstance(module, language_int8.Int8Linear):
                module.use_bounded_fp32 = value

    enable(baseline, False)
    enable(model.language, True)
    calls = []
    original = language_int8.bounded_int8_product

    def observed(left, right):
        result = original(left, right)
        calls.append((left.shape, right.shape))
        return result

    monkeypatch.setattr(language_int8, "bounded_int8_product", observed)
    machine = model.attach(bytes([0x3E, 0x2A, 0x18, 0xFE]))
    cpu_before = model.executor.snapshot()
    with torch.inference_mode():
        expected = baseline(torch.tensor([[7, 13, 29]]), use_cache=True, logits_to_keep=1)
    assert torch.equal(
        model([7, 13, 29]).view(torch.uint8), expected.logits[0, -1].view(torch.uint8)
    )
    assert calls and any(right[0] == 1025 for _, right in calls)
    assert_numeric_equal(cpu_before, model.executor.snapshot())
    reference = oracle(machine.program)
    machine.instruction()
    compare(list(machine.commits[-1]), reference)
    path = tmp_path / "bounded.safetensors"
    model.save(path)
    saved = model.snapshot()
    with torch.inference_mode():
        expected = baseline(
            torch.tensor([[37]]),
            past_key_values=expected.past_key_values,
            use_cache=True,
            logits_to_keep=1,
        )
    actual = model([37])
    assert torch.equal(actual.view(torch.uint8), expected.logits[0, -1].view(torch.uint8))
    machine.instruction()
    expected_cpu = model.executor.snapshot()
    fresh = MergedQwenSM83.load(str(path))
    enable(fresh.language, True)
    fresh.attach(machine.program)
    fresh.restore(saved)
    assert torch.equal(fresh([37]).view(torch.uint8), actual.view(torch.uint8))
    fresh.machine.instruction()
    assert_numeric_equal(fresh.executor.snapshot(), expected_cpu)
