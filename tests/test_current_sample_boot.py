import copy
import hashlib
import json
import subprocess
import sys

import pytest
from test_bootproof import cartridge

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.current_sample_boot import checked_lineage, project_document
from qwengameboy.current_sample_state import numeric_hash
from qwengameboy.native_runtime import native_machine
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True], ids=["token", "packet"])
def circuit(request):
    compiled = core.compile_core(
        rom_size=32768,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        feedback=request.param,
        phase_feedback=request.param,
    )
    return emit(compiled)


def machine(weights):
    initial, memory = post_firmware()
    result = native_machine(checkpoint.descriptor(weights), weights, cartridge(), initial, memory)
    result.host.divider = 0xAB00
    return result


@pytest.fixture
def saved(circuit, tmp_path):
    source = machine(circuit)
    path = tmp_path / "source.safetensors"
    validate(source, cartridge(), 3, save_path=path)
    return source, checkpoint.load_snapshot(path), path


def test_checked_projection_retains_prefix_and_safe_disk_future_attribution(
    circuit, saved, tmp_path
):
    source, document, path = saved
    before = path.read_bytes()
    reduced, converted = project_document(circuit, document)
    assert path.read_bytes() == before
    assert (
        numeric_hash(source.backend)
        == converted["coefficient_lineage"]["projection"]["source_numeric_sha256"]
    )
    assert converted["machine"]["host"] == document["machine"]["host"]
    assert converted["machine"]["commits"] == document["machine"]["commits"]
    assert converted["cpu"] == document["cpu"] and converted["bus"] == document["bus"]
    target_path = tmp_path / "projected.safetensors"
    checkpoint.save_snapshot(converted, target_path)
    target = machine(reduced)
    reference = restore_validated(target, cartridge(), target_path)
    original_ref = restore_validated(source, cartridge(), path)
    validate(source, cartridge(), 5, reference=original_ref)
    report = validate(target, cartridge(), 5, reference=reference, save_path=target_path)
    lineage = report["coefficient_lineage"]
    assert lineage["boundary"]["checked_commits"] == 3
    assert lineage["prefix_model_hash"] == source.backend.model_hash
    assert lineage["active_model_hash"] == target.backend.model_hash
    assert target.commits == source.commits
    assert target.input_trace == source.input_trace
    assert target.phase_tokens == source.phase_tokens
    assert target.host.snapshot() == source.host.snapshot()
    assert numeric_hash(target.backend, newest=True) == numeric_hash(source.backend, newest=True)
    fresh = machine(reduced)
    ref = restore_validated(fresh, cartridge(), target_path)
    assert fresh.coefficient_lineage == lineage
    continued = validate(fresh, cartridge(), 2, reference=ref, save_path=target_path)
    assert continued["coefficient_lineage"] == lineage
    assert checked_lineage(checkpoint.load_snapshot(target_path)) == lineage
    assert target_path.stat().st_mode & 0o777 == 0o600
    # Ordinary restoration still refuses the original model's numeric state.
    with pytest.raises(ValueError, match="incompatible"):
        target.backend.restore(document["machine"]["cpu"])


def test_projection_executes_neither_scalar_nor_tensor_cpu(circuit, saved, monkeypatch):
    from qwengameboy.feedback import NativeFeedbackExecutor
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.reference import CPU

    def forbidden(*_args, **_kwargs):
        pytest.fail("projection must not execute either CPU")

    for cls, name in [
        (CPU, "step"),
        (NativeExecutor, "forward"),
        (NativeFeedbackExecutor, "forward"),
    ]:
        monkeypatch.setattr(cls, name, forbidden)
    _, converted = project_document(circuit, saved[1])
    assert converted["coefficient_lineage"]["boundary"]["checked_commits"] == 3


@pytest.mark.parametrize(
    "damage", ["controller", "lineage", "pending", "decoder", "clock", "count"]
)
def test_ineligible_checked_source_rejects(circuit, saved, damage):
    document = copy.deepcopy(saved[1])
    if damage in ("controller", "lineage"):
        document["controller" if damage == "controller" else "coefficient_lineage"] = {}
    elif damage == "pending":
        document["machine"]["pending_events"] = 0
    elif damage == "decoder":
        document["machine"]["decoder"] = [1]
    elif damage == "clock":
        document["cpu"]["cycles"] += 4
    else:
        document["checked_commits"] += 1
    with pytest.raises(ValueError, match="controller|boundary|provenance"):
        project_document(circuit, document)


@pytest.mark.parametrize(
    "damage", ["hash", "prefix", "counter", "projection", "boundary", "controller"]
)
def test_lineage_tamper_rejects_before_machine_mutation(circuit, saved, tmp_path, damage):
    reduced, document = project_document(circuit, saved[1])
    lineage = document["coefficient_lineage"]
    if damage == "hash":
        lineage["active_model_hash"] = "0" * 64
    elif damage == "prefix":
        record = list(document["machine"]["commits"][0])
        record[0] ^= 1
        document["machine"]["commits"][0] = tuple(record)
    elif damage == "counter":
        lineage["boundary"]["checked_commits"] = True
    elif damage == "projection":
        lineage["projection"]["execution_during_projection"] = True
    elif damage == "boundary":
        lineage["boundary"] = None
    else:
        document["controller"] = {}
    path = tmp_path / "tampered.safetensors"
    checkpoint.save_snapshot(document, path)
    target = machine(reduced)
    before, position = numeric_hash(target.backend), target.backend.position
    with pytest.raises(ValueError, match="lineage|controller"):
        restore_validated(target, cartridge(), path, include_controller=True)
    assert numeric_hash(target.backend) == before and target.backend.position == position


def test_new_target_bound_controller_can_continue_without_rewriting_old_prefix(
    circuit, saved, tmp_path
):
    from qwengameboy.action_script import ActionScript

    reduced, document = project_document(circuit, saved[1])
    path = tmp_path / "new-script.safetensors"
    checkpoint.save_snapshot(document, path)
    target = machine(reduced)
    reference = restore_validated(target, cartridge(), path)
    script = ActionScript(target, [{"buttons": ["A"], "frames": 1}])
    validate(target, cartridge(), 2, reference=reference, controller=script, save_path=path)
    fresh = machine(reduced)
    ref, controller = restore_validated(fresh, cartridge(), path, include_controller=True)
    resumed = ActionScript.restore(fresh, controller)
    assert resumed.snapshot() == script.snapshot()
    report = validate(fresh, cartridge(), 2, reference=ref, controller=resumed)
    assert report["coefficient_lineage"] == document["coefficient_lineage"]
    assert resumed.run.instructions == 4


def test_cli_retains_sources_and_binds_output_hashes(circuit, saved, tmp_path):
    if circuit.machine.get("feedback_command") is not None:
        pytest.skip("one real CLI process is sufficient; both protocols exercise the API")
    original = tmp_path / "four.safetensors"
    checkpoint.save(circuit, original)
    weights, state, report = [
        tmp_path / name for name in ("one.safetensors", "state.safetensors", "receipt.json")
    ]
    command = [
        sys.executable,
        "-m",
        "qwengameboy.current_sample_boot",
        "--source-weights",
        str(original),
        "--source-state",
        str(saved[2]),
        "--output-weights",
        str(weights),
        "--output-state",
        str(state),
        "--private-report",
        str(report),
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)
    receipt = json.loads(report.read_text())
    for key, file in [
        ("source_weights", original),
        ("source_state", saved[2]),
        ("output_weights", weights),
        ("output_state", state),
    ]:
        assert receipt[key + "_sha256"] == hashlib.sha256(file.read_bytes()).hexdigest()
    assert not receipt["cpu_execution"] and not receipt["host_schema_conversion"]
    assert receipt["host_snapshot_unchanged"]
    target = machine(checkpoint.load(weights))
    reference = restore_validated(target, cartridge(), state)
    assert (
        validate(target, cartridge(), 2, reference=reference)["coefficient_lineage"]
        == receipt["coefficient_lineage"]
    )
    rejected = subprocess.run(command, capture_output=True, text=True, check=False)
    assert rejected.returncode and "fresh output" in rejected.stderr
