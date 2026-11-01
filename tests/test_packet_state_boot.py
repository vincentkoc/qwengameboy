import copy

import pytest
from test_packet_state import circuit as circuit  # noqa: PLC0414 -- shared fixture
from test_packet_state import prepared

from qwengameboy import checkpoint
from qwengameboy.bootproof import validate
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.current_sample_state import numeric_hash
from qwengameboy.native_runtime import native_machine
from qwengameboy.packet_state import recurrent_hash
from qwengameboy.packet_state_boot import checked_protocol_lineage, project_document


@pytest.fixture(scope="module")
def projected(circuit, tmp_path_factory):
    source, reference, image, initial, memory = prepared(circuit, "arithmetic")
    path = tmp_path_factory.mktemp("protocol-lineage") / "source.safetensors"
    save_validated(source, reference, image, path)
    original = checkpoint.load_snapshot(path)
    weights, document = project_document(circuit[1], original)
    return source, original, weights, document, image, initial, memory


def make(projected):
    _, _, weights, _, image, initial, memory = projected
    return native_machine(checkpoint.descriptor(weights), weights, image, initial, memory)


def test_checked_protocol_safe_disk_and_reference_continuation(projected, circuit, tmp_path):
    source, original, _, document, image, _, _ = projected
    path = tmp_path / "packet.safetensors"
    checkpoint.save_snapshot(document, path)
    target = make(projected)
    reference = restore_validated(target, image, path)
    assert target.protocol_lineage == document["protocol_lineage"]
    assert target.coefficient_lineage is None
    validate(target, image, 5, reference=reference, save_path=path)
    fresh = make(projected)
    ref = restore_validated(fresh, image, path)
    report = validate(fresh, image, 3, reference=ref, save_path=path)
    assert report["protocol_lineage"] == document["protocol_lineage"]
    assert checked_protocol_lineage(checkpoint.load_snapshot(path)) == document["protocol_lineage"]
    assert original["machine"]["cpu"]["model_hash"] == source.backend.model_hash
    assert (
        recurrent_hash(source.backend, circuit[2])
        == document["protocol_lineage"]["projection"]["shared_recurrent_sha256"]
    )
    assert target.commits[: len(source.commits)] == source.commits
    with pytest.raises(ValueError, match="incompatible"):
        fresh.backend.restore(original["machine"]["cpu"])


@pytest.mark.parametrize(
    "damage",
    [
        "model",
        "prefix",
        "phase",
        "count",
        "position",
        "kernel",
        "execution",
        "parent",
        "controller",
    ],
)
def test_bad_protocol_ledger_rejects_before_destination_mutation(projected, tmp_path, damage):
    document = copy.deepcopy(projected[3])
    ledger = document["protocol_lineage"]
    if damage == "model":
        ledger["active_model_hash"] = "0" * 64
    elif damage == "prefix":
        row = list(document["machine"]["commits"][0])
        row[0] ^= 1
        document["machine"]["commits"][0] = tuple(row)
    elif damage == "phase":
        ledger["boundary"]["phase_sha256"] = "0" * 64
    elif damage in ("count", "position"):
        ledger["boundary"]["checked_commits" if damage == "count" else "position"] = True
    elif damage == "kernel":
        ledger["projection"]["target_kernel"] = True
    elif damage == "execution":
        ledger["projection"]["cpu_execution"] = True
    elif damage == "parent":
        ledger["source_coefficient_lineage"] = {}
    else:
        document["controller"] = {}
    path = tmp_path / "bad.safetensors"
    checkpoint.save_snapshot(document, path)
    target = make(projected)
    before, position = numeric_hash(target.backend), target.backend.position
    with pytest.raises(ValueError, match="lineage|controller"):
        restore_validated(target, projected[4], path, include_controller=True)
    assert numeric_hash(target.backend) == before and target.backend.position == position


@pytest.mark.parametrize(
    "damage", ["pending", "decoder", "elapsed", "controller", "lineage", "clock"]
)
def test_ineligible_source_protocol_projection_rejects(projected, circuit, damage):
    document = copy.deepcopy(projected[1])
    if damage in ("pending", "decoder", "elapsed"):
        field, value = {
            "pending": ("pending_events", []),
            "decoder": ("decoder", [1]),
            "elapsed": ("read_elapsed", 4),
        }[damage]
        document["machine"][field] = value
    elif damage in ("controller", "lineage"):
        document["controller" if damage == "controller" else "protocol_lineage"] = {}
    else:
        document["cpu"]["cycles"] += 4
    with pytest.raises(ValueError, match="projection|boundary|provenance"):
        project_document(circuit[1], document)


def test_source_coefficient_parent_retained_without_rebinding(projected, circuit, tmp_path):
    from qwengameboy.current_sample_boot import project_document as compact_document
    from qwengameboy.sparse_weights import emit

    four_weights = emit(circuit[0])
    four, reference, image, _, _ = prepared((circuit[0], four_weights, None, None), "arithmetic")
    path = tmp_path / "four.safetensors"
    save_validated(four, reference, image, path)
    original = checkpoint.load_snapshot(path)
    one_weights, compacted = compact_document(four_weights, original)
    _, packet = project_document(one_weights, compacted)
    parent = compacted["coefficient_lineage"]
    assert packet["protocol_lineage"]["source_coefficient_lineage"] == parent
    assert "coefficient_lineage" not in packet
    assert parent["prefix_model_hash"] == four.backend.model_hash
    assert checked_protocol_lineage(packet) == packet["protocol_lineage"]


@pytest.fixture(scope="module")
def merged_packet(projected, tmp_path_factory):
    import torch
    from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

    from qwengameboy.merged import MergedQwenSM83

    torch.set_num_threads(1)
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
    # Random tiny language layers qualify runtime/cache custody only. Actual
    # frozen pretrained and selective-int8 proofs remain separately labelled.
    model = MergedQwenSM83(Qwen3_5ForCausalLM(config).to(torch.bfloat16).eval(), projected[2])
    directory = tmp_path_factory.mktemp("merged-packet")
    bundle, path = directory / "combined.safetensors", directory / "source.safetensors"
    model.save(bundle)
    model.attach(projected[4], initial=projected[5], memory=projected[6], timing="reads")
    checkpoint.save_snapshot(projected[3], path)
    reference = restore_validated(model.machine, projected[4], path)
    return model, reference, bundle


def test_merged_packet_lineage_language_cache_rewind_and_fresh_disk(
    merged_packet, projected, tmp_path
):
    import torch
    from test_merged import assert_numeric_equal

    from qwengameboy.merged import MergedQwenSM83

    model, reference, bundle = merged_packet
    model([1, 2])
    path = tmp_path / "merged-packet.safetensors"
    checkpoint.save_snapshot(model.snapshot(), path)
    saved = checkpoint.load_snapshot(path)
    logits = model([3]).clone()
    validate(model.machine, projected[4], 2, reference=reference)
    wanted = model.machine.snapshot()
    for current in (model, MergedQwenSM83.load(str(bundle))):
        if current.machine is None:
            current.attach(projected[4], initial=projected[5], memory=projected[6], timing="reads")
        current.restore(saved)
        assert torch.equal(current([3]).view(torch.uint8), logits.view(torch.uint8))
        for _ in range(2):
            current.machine.instruction()
        actual = current.machine.snapshot()
        assert_numeric_equal(actual["cpu"], wanted["cpu"])
        for name in ("host", "commits", "inputs", "phase_tokens"):
            assert actual[name] == wanted[name]
        assert current.snapshot()["protocol_lineage"] == projected[3]["protocol_lineage"]


def test_merged_bad_protocol_ledger_rejects_before_machine_restore(merged_packet, monkeypatch):
    model, _, _ = merged_packet
    saved = model.snapshot()
    saved["protocol_lineage"]["boundary"]["position"] = -1

    def forbidden(*_args):
        pytest.fail("bad protocol lineage reached machine mutation")

    monkeypatch.setattr(model.machine, "restore", forbidden)
    with pytest.raises(ValueError, match="lineage"):
        model.restore(saved)


def test_new_target_bound_pending_controller_survives_protocol_restore(projected, tmp_path):
    from qwengameboy.action_script import ActionScript

    path = tmp_path / "target-controller.safetensors"
    checkpoint.save_snapshot(projected[3], path)
    target = make(projected)
    reference = restore_validated(target, projected[4], path)
    script = ActionScript(target, [{"buttons": ["RIGHT"], "frames": 1}])
    validate(target, projected[4], 2, reference=reference, controller=script)
    save_validated(target, reference, projected[4], path, controller=script)
    fresh = make(projected)
    ref, saved_script = restore_validated(fresh, projected[4], path, include_controller=True)
    restored = ActionScript.restore(fresh, saved_script)
    assert restored.run.instructions == 2 and restored.run.action.mask == 1
    before = len(fresh.input_trace)
    validate(fresh, projected[4], 1, reference=ref, controller=restored)
    assert restored.run.instructions == 3
    assert all(event.source != "joypad" for event, _ in fresh.input_trace[before:])
    assert fresh.protocol_lineage == projected[3]["protocol_lineage"]
