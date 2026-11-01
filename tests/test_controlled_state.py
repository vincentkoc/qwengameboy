import copy
import hashlib

import pytest
from test_packet_state import compile_cpu

from qwengameboy import checkpoint
from qwengameboy.action_script import ActionScript, completed_snapshot_actions
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.controlled_state import checked_lineage, project_document
from qwengameboy.core_validate import oracle
from qwengameboy.native_runtime import native_machine, native_tape
from qwengameboy.packet_state import heads, recurrent_hash
from qwengameboy.packet_state_proof import layout
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True], ids=["end-M", "start-M"])
def prepared(request, tmp_path_factory):
    weights = emit(compile_cpu(request.param))
    initial, memory = post_firmware()
    memory[0xFF00] = 0x20
    image = bytearray(32768)
    code = bytes.fromhex("00 00 f000 ea00c0 76")
    image[0x100 : 0x100 + len(code)] = code
    image[0x147], image[0x149] = 0x13, 3
    image = bytes(image)
    source = native_machine(checkpoint.descriptor(weights), weights, image, initial, memory)
    # Declared synthetic peripheral start: a four-T partial first frame.
    source.host.ly, source.host.lcd_dot = 153, 452
    offset = len(source.host.events)
    source.host.update_stat()
    source.inject(source.host.events[offset:])
    source.enable_halt_io()
    reference = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
    reference.bus = PhaseBus(image, "mbc3", dmg_io=True, bus_start=request.param)
    reference.bus.ram[:] = source.host.mirror
    controller = ActionScript(
        source,
        [
            {"buttons": ["RIGHT"], "frames": 1},
            {"buttons": [], "frames": 1},
            {"buttons": ["A"], "frames": 1},
        ],
    )
    directory = tmp_path_factory.mktemp("controlled-projection")
    path = directory / "source.safetensors"
    validate(source, image, 2, reference=reference, controller=controller, save_path=path)
    document = checkpoint.load_snapshot(path)
    assert controller.index == 1 and controller.run is not None
    packet, converted = project_document(weights, document)
    return weights, document, packet, converted, image, initial, memory, path


def make(prepared, packet=True):
    weights, _, destination, _, image, initial, memory, _ = prepared
    bank = destination if packet else weights
    return native_machine(checkpoint.descriptor(bank), bank, image, initial, memory)


def test_scripted_packet_future_keeps_old_bindings_and_completes_deadlines(prepared, tmp_path):
    weights, original, _, converted, image, _, _, source_path = prepared
    path = tmp_path / "packet.safetensors"
    checkpoint.save_snapshot(converted, path)
    source, target = make(prepared, False), make(prepared)
    left_ref, left_saved = restore_validated(source, image, source_path, include_controller=True)
    right_ref, right_saved = restore_validated(target, image, path, include_controller=True)
    left, right = (
        ActionScript.restore(source, left_saved),
        ActionScript.restore(target, right_saved),
    )
    assert right.completed == original["controller"]["completed"]
    assert right.completed[0]["binding"][0] == source.backend.model_hash
    assert right.run.binding[0] == right.binding[0] == target.backend.model_hash
    before_inputs = len(target.input_trace)
    assert right.before_instruction()
    assert len(target.input_trace) == before_inputs
    for machine, reference, controller in ((source, left_ref, left), (target, right_ref, right)):
        tape = native_tape(machine, atomic=True)
        validate(machine, image, 10, reference=reference, controller=controller, forward_tape=tape)
        tape.detach()
    assert source.commits == target.commits and source.input_trace == target.input_trace
    assert (
        source.phase_tokens == target.phase_tokens
        and source.host.snapshot() == target.host.snapshot()
    )
    save_validated(target, right_ref, image, path, right)
    target = make(prepared)
    right_ref, right_saved = restore_validated(target, image, path, include_controller=True)
    right = ActionScript.restore(target, right_saved)
    for machine, reference, controller in ((source, left_ref, left), (target, right_ref, right)):
        tape = native_tape(machine, atomic=True)
        report = validate(
            machine, image, 40000, reference=reference, controller=controller, forward_tape=tape
        )
        assert report["stop_reason"] == "action_script_complete"
        tape.detach()
    assert left.done and right.done
    assert source.commits == target.commits and source.phase_tokens == target.phase_tokens
    assert (
        source.input_trace == target.input_trace
        and source.host.snapshot() == target.host.snapshot()
    )
    assert recurrent_hash(
        source.backend, heads(compile_cpu(weights.machine.get("bus_start", False)))
    ) == recurrent_hash(target.backend, layout(prepared[2]))
    assert right.completed[:1] == original["controller"]["completed"]
    assert all(record["binding"][0] == target.backend.model_hash for record in right.completed[1:])
    save_validated(target, right_ref, image, path, right)
    final = checkpoint.load_snapshot(path)
    assert checked_lineage(final) == converted["controller_lineage"]
    assert (
        completed_snapshot_actions(
            final["machine"],
            final["controller"],
            controller_history=original["controller"]["completed"],
        )
        == right.actions
    )
    extended = right.append_actions([{"buttons": [], "frames": 1}])
    validate(target, image, 1, reference=right_ref, controller=extended, save_path=path)
    assert checked_lineage(checkpoint.load_snapshot(path)) == converted["controller_lineage"]


def test_script_projection_executes_no_cpu_and_keeps_source_immutable(prepared, monkeypatch):
    from qwengameboy.feedback import NativeFeedbackExecutor
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.reference import CPU

    weights, original, _, _, _, _, _, path = prepared
    before = hashlib.sha256(path.read_bytes()).hexdigest()

    def forbidden(*_args, **_kwargs):
        pytest.fail("script state projection must run neither CPU")

    for cls in (CPU, NativeExecutor, NativeFeedbackExecutor):
        monkeypatch.setattr(cls, "step" if cls is CPU else "forward", forbidden)
    _, converted = project_document(weights, original)
    ledger = converted["controller_lineage"]
    assert ledger["source_controller"] == original["controller"]
    assert converted["controller"]["completed"] == original["controller"]["completed"]
    assert before == hashlib.sha256(path.read_bytes()).hexdigest()
    assert ledger["cpu_execution_during_projection"] is False
    assert ledger["intermediate_cpu_execution"] is False


def test_tampered_script_lineage_rejects_before_machine_restore(prepared, tmp_path, monkeypatch):
    _, _, _, converted, image, _, _, _ = prepared
    target = make(prepared)

    def forbidden(*_args, **_kwargs):
        pytest.fail("script lineage must reject before machine restore")

    monkeypatch.setattr(target, "restore", forbidden)
    for damage in (
        "source",
        "intermediate",
        "target",
        "cpu-prefix",
        "phase-prefix",
        "count",
        "old-history",
        "new-history",
        "pending-deadline",
        "old-pending-deadline",
        "coefficient",
        "protocol",
        "kernel-bool",
        "pending-bool",
        "partial",
        "duplicate",
        "accounting",
    ):
        document = copy.deepcopy(converted)
        ledger = document["controller_lineage"]
        if damage in ("source", "intermediate", "target"):
            ledger[
                {
                    "source": "prefix_model_hash",
                    "intermediate": "intermediate_model_hash",
                    "target": "active_model_hash",
                }[damage]
            ] = "0" * 64
        elif damage == "cpu-prefix":
            ledger["boundary"]["cpu_trace_sha256"] = "0" * 64
        elif damage == "phase-prefix":
            ledger["boundary"]["phase_sha256"] = "0" * 64
        elif damage == "count":
            ledger["boundary"]["checked_commits"] = True
        elif damage == "old-history":
            ledger["source_controller"]["completed"][0]["instructions"] += 1
        elif damage == "new-history":
            document["controller"]["completed"][0]["binding"] = (
                "0" * 64,
                *document["controller"]["completed"][0]["binding"][1:],
            )
        elif damage == "pending-deadline":
            document["controller"]["pending"]["target_frames"] += 1
        elif damage == "old-pending-deadline":
            ledger["source_controller"]["pending"]["target_frames"] += 1
        elif damage == "coefficient":
            ledger["coefficient_projection"]["source_kernel"] = 1
        elif damage == "protocol":
            ledger["protocol_projection"]["cpu_execution"] = True
        elif damage == "kernel-bool":
            ledger["coefficient_projection"]["target_kernel"] = True
        elif damage == "pending-bool":
            document["controller"]["pending"]["instructions"] = True
        elif damage == "partial":
            document["machine"]["pending_events"] = []
        elif damage == "duplicate":
            document["protocol_lineage"] = {}
        else:
            document["controller"]["pending"]["instructions"] += 1
        path = tmp_path / "bad.safetensors"
        checkpoint.save_snapshot(document, path)
        with pytest.raises(ValueError):
            restore_validated(target, image, path, include_controller=True)


def test_existing_bare_script_restore_still_rejects_historical_model_mismatch(prepared):
    from qwengameboy.action_script import snapshot_boundary

    _, _, _, converted, _, _, _, _ = prepared
    with pytest.raises(ValueError, match="completed action"):
        ActionScript.restore(snapshot_boundary(converted["machine"]), converted["controller"])
    for damage in (
        "controller_lineage",
        "coefficient_lineage",
        "protocol_lineage",
        "controller",
        "pending",
        "elapsed",
    ):
        document = copy.deepcopy(prepared[1])
        if damage in ("controller_lineage", "coefficient_lineage", "protocol_lineage"):
            document[damage] = {}
        elif damage == "controller":
            document.pop("controller")
        else:
            document["machine"]["pending_events" if damage == "pending" else "read_elapsed"] = (
                [] if damage == "pending" else 4
            )
        with pytest.raises(ValueError):
            project_document(prepared[0], document)


def test_private_script_projection_cli_retains_source_and_existing_packet_bank(
    prepared, tmp_path, monkeypatch, capsys
):
    import json

    from qwengameboy.controlled_state import main

    source_weights, _, packet, _, _, _, _, source_state = prepared
    paths = [
        tmp_path / "source-weights.safetensors",
        source_state,
        tmp_path / "packet-weights.safetensors",
        tmp_path / "output.safetensors",
        tmp_path / "proof.json",
    ]
    checkpoint.save(source_weights, paths[0])
    checkpoint.save(packet, paths[2])
    before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths[:3]]
    argv = ["controlled_state"]
    for flag, path in zip(
        ("source-weights", "source-state", "packet-weights", "output-state", "private-report"),
        paths,
        strict=True,
    ):
        argv.extend(("--" + flag, str(path)))
    monkeypatch.setattr("sys.argv", argv)
    main()
    assert [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths[:3]] == before
    report = json.loads(paths[4].read_text())
    document = checkpoint.load_snapshot(paths[3])
    assert json.loads(json.dumps(checked_lineage(document))) == report["controller_lineage"]
    assert report["cpu_execution_during_projection"] is False
    assert report["intermediate_cpu_execution"] is False
    assert report["historical_bindings_unchanged"] is True
    assert report["output_state_sha256"] == hashlib.sha256(paths[3].read_bytes()).hexdigest()
    assert json.loads(capsys.readouterr().out)["cpu_execution_during_projection"] is False
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in paths[3:])
    with pytest.raises(SystemExit):
        main()
