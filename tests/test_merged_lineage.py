import copy

import pytest
import torch
from test_bootproof import cartridge
from test_current_sample_boot import circuit, saved  # noqa: F401
from test_merged import assert_numeric_equal
from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

from qwengameboy import checkpoint
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.current_sample_boot import project_document
from qwengameboy.merged import MergedQwenSM83
from qwengameboy.merged_cartridgeproof import exact_tree, replay_tail
from qwengameboy.player import Action, ActionRun


@pytest.fixture
def projected(circuit, saved, tmp_path):  # noqa: F811
    torch.set_num_threads(1)
    reduced, document = project_document(circuit, saved[1])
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
    model = MergedQwenSM83(Qwen3_5ForCausalLM(config).to(torch.bfloat16), reduced)
    bundle = tmp_path / "combined.safetensors"
    model.save(bundle)
    initial, memory = post_firmware()
    model.attach(cartridge(), initial=initial, memory=memory, timing="reads")
    path = tmp_path / "projected.safetensors"
    checkpoint.save_snapshot(document, path)
    reference = restore_validated(model.machine, cartridge(), path)
    return model, reference, document["coefficient_lineage"], bundle


def test_lineage_survives_real_combined_disk_rewind_and_fresh_continuation(projected, tmp_path):
    model, reference, lineage, bundle = projected
    model([1, 2])
    validate(model.machine, cartridge(), 2, reference=reference)
    path = tmp_path / "continuation.safetensors"
    checkpoint.save_snapshot(model.snapshot(), path)
    snapshot = checkpoint.load_snapshot(path)
    assert snapshot["coefficient_lineage"] == lineage
    expected_logits = model([3]).clone()
    validate(model.machine, cartridge(), 2, reference=reference)
    expected = model.machine.snapshot()
    for current in (model, MergedQwenSM83.load(str(bundle))):
        if current.machine is None:
            initial, memory = post_firmware()
            current.attach(cartridge(), initial=initial, memory=memory, timing="reads")
        current.restore(snapshot)
        assert current.machine.coefficient_lineage == lineage
        assert torch.equal(current([3]).view(torch.uint8), expected_logits.view(torch.uint8))
        for _ in range(2):
            current.machine.instruction()
        actual = current.machine.snapshot()
        assert_numeric_equal(actual["cpu"], expected["cpu"])
        exact_tree(actual["host"], expected["host"])
        assert actual["commits"] == expected["commits"]
        assert current.snapshot()["coefficient_lineage"] == lineage
    snapshot["coefficient_lineage"]["boundary"]["position"] = -1
    assert model.machine.coefficient_lineage == lineage


def test_projected_prefix_retains_new_pending_action_and_language_cache(projected, tmp_path):
    model, reference, lineage, bundle = projected
    machine = model.machine
    prefix, offset = len(machine.commits), len(machine.input_trace)
    model.pending = ActionRun(machine, Action(("RIGHT",), 1))
    edges = {0: machine.input_trace[offset:].copy()}
    spans = []
    for _ in range(2):
        cursor, cycle = len(machine.input_trace), machine.host.cycle
        assert model.advance(1) is None
        spans.append((cursor, len(machine.input_trace), cycle))
    assert replay_tail(reference, machine, prefix, spans, edges) == 2
    model([1, 2])
    path = tmp_path / "pending-combined.safetensors"
    checkpoint.save_snapshot(model.snapshot(), path)
    snapshot = checkpoint.load_snapshot(path)
    assert model.advance(2) is None
    expected = machine.snapshot()
    pending = model.pending.snapshot()
    logits = model([3]).clone()
    fresh = MergedQwenSM83.load(str(bundle))
    initial, memory = post_firmware()
    fresh.attach(cartridge(), initial=initial, memory=memory, timing="reads")
    fresh.restore(snapshot)
    assert len(fresh.machine.input_trace) == len(snapshot["machine"]["inputs"])
    assert fresh.pending.instructions == 2
    assert fresh.advance(2) is None
    actual = fresh.machine.snapshot()
    assert_numeric_equal(actual["cpu"], expected["cpu"])
    assert actual["commits"] == expected["commits"]
    assert actual["inputs"] == expected["inputs"]
    exact_tree(actual["host"], expected["host"])
    assert fresh.pending.snapshot() == pending
    assert fresh.machine.coefficient_lineage == lineage
    assert torch.equal(fresh([3]).view(torch.uint8), logits.view(torch.uint8))


@pytest.mark.parametrize("damage", ["model", "prefix", "clock", "projection"])
def test_malformed_lineage_rejects_before_combined_machine_mutation(projected, monkeypatch, damage):
    model, _, _, _ = projected
    snapshot = copy.deepcopy(model.snapshot())
    if damage == "model":
        snapshot["coefficient_lineage"]["active_model_hash"] = "0" * 64
    elif damage == "prefix":
        row = list(snapshot["machine"]["commits"][0])
        row[0] ^= 1
        snapshot["machine"]["commits"][0] = tuple(row)
    elif damage == "clock":
        snapshot["coefficient_lineage"]["boundary"]["t_cycles"] = -1
    else:
        snapshot["coefficient_lineage"]["projection"]["execution_during_projection"] = True

    def forbidden(*_args):
        pytest.fail("malformed lineage reached machine mutation")

    monkeypatch.setattr(model.machine, "restore", forbidden)
    with pytest.raises(ValueError, match="lineage"):
        model.restore(snapshot)


def test_combined_snapshot_cannot_silently_discard_unsupported_script_history(
    projected, monkeypatch
):
    model, _, _, _ = projected
    model([1, 2])
    snapshot = model.snapshot()
    position, ids = model.machine.backend.position, model.language_ids.copy()
    model.machine.controller_lineage = {"format": "unsupported-script-history"}
    with pytest.raises(ValueError, match="scripted model transitions"):
        model.snapshot()
    snapshot["controller_lineage"] = model.machine.controller_lineage

    def forbidden(*_args, **_kwargs):
        pytest.fail("unsupported script history reached CPU mutation")

    monkeypatch.setattr(model.machine, "restore", forbidden)
    with pytest.raises(ValueError, match="scripted model transitions"):
        model.restore(snapshot)
    assert model.machine.backend.position == position and model.language_ids == ids
