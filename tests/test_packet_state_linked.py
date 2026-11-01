"""Actual paired packet continuation with retained coefficient/controller lineage."""

import copy

import numpy as np
import pytest
from test_packet_state import compile_cpu

from qwengameboy import checkpoint
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.bootproof import post_firmware
from qwengameboy.core_validate import oracle
from qwengameboy.current_sample_linked import project_document as project_coefficients
from qwengameboy.current_sample_weights import compact
from qwengameboy.linked_actions import LinkedActionScript
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.native_runtime import native_machine
from qwengameboy.packet_state import heads, recurrent_hash
from qwengameboy.packet_state_linked import checked_protocol_lineage, project_document
from qwengameboy.parallel_link import ParallelCommitMachines
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("with_parent", [False, True], ids=["one-tap-source", "four-tap-parent"])
@pytest.mark.parametrize("bus_start", [False, True], ids=["end-M", "start-M"])
@pytest.mark.parametrize("parallel", [False, True], ids=["serial-dispatch", "parallel-dispatch"])
def test_quiescent_paired_packet_future_keeps_real_serial_and_pending_deadline(
    bus_start, parallel, with_parent, tmp_path
):
    compiled = compile_cpu(bus_start)
    weights = emit(compiled)
    if not with_parent:
        weights = compact(weights)
    old_heads, new_heads = heads(compiled), heads(compile_cpu(bus_start, True))
    programs = []
    for code in (
        "f3 3ea5 e001 3e81 e002 f002 e680 20fa f001 ea00c0 1000",
        "f3 00 00 3e3c e001 3e80 e002 f002 e680 20fa f001 ea00c0 1000",
    ):
        image, code = bytearray(32768), bytes.fromhex(code)
        image[0x100 : 0x100 + len(code)] = code
        programs.append(bytes(image))
    initial, memory = post_firmware()
    owned = []

    def construct(bank):
        machines, references, cursors = [], [], []
        for image in programs:
            machine = native_machine(checkpoint.descriptor(bank), bank, image, initial, memory)
            machine.host.divider = 0
            ref = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
            old = ref.bus
            ref.bus = PhaseBus(image, "mbc3", dmg_io=True, bus_start=bus_start)
            ref.bus.__dict__.update(old.__dict__)
            for event, _ in machine.input_trace:
                if event.address >= 0:
                    ref.bus.ram[event.address] = event.value
            machines.append(machine)
            references.append(ref)
            cursors.append(len(machine.input_trace))
        cls = ParallelCommitMachines if parallel else PhasedLinkedMachines
        scheduler = cls(*machines)
        owned.append(scheduler)
        return LinkedValidation(scheduler, references, cursors=cursors)

    try:
        source = construct(weights)
        script = LinkedActionScript(
            source,
            [
                {"masks": [0, 0], "t_cycles": 32},
                {"masks": [1, 2], "t_cycles": 5000},
            ],
        )
        for _ in range(200):
            assert script.before_step()
            assert source.step()
            script.checked_step()
            if source.scheduler.machines[0].host.cycle >= 64 and all(
                state["stage"] == "boundary" for state in source.scheduler.states
            ):
                break
        else:
            pytest.fail("bounded original peers never reached a quiescent common boundary")
        assert source.scheduler.machines[0].host.cycle < 512
        assert script.index == 1 and script.deadline is not None
        original = source.snapshot()
        original["controller"] = script.snapshot()
        if with_parent:
            token_weights, token_document = project_coefficients(weights, original)
        else:
            token_weights, token_document = weights, original
        packet_weights, converted = project_document(token_weights, token_document)
        receipts = [peer["projection"] for peer in converted["protocol_lineage"]["peers"]]
        assert converted["protocol_lineage"]["source_coefficient_lineage"] == token_document.get(
            "coefficient_lineage"
        )
        for name in ("states", "edges"):
            assert converted["linked"][name] == original["linked"][name]
        for name in ("references", "checked", "cursors"):
            assert converted[name] == original[name]
        assert checked_protocol_lineage(converted) == converted["protocol_lineage"]
        destination = construct(packet_weights)
        destination.restore(converted)
        other_script = LinkedActionScript.restore(destination, converted["controller"])
        assert (
            other_script.deadline == script.deadline and other_script.completed == script.completed
        )
        assert all(r["cpu_execution"] is False for r in receipts)
        reloaded = False
        for _ in range(2000):
            assert script.before_step() and other_script.before_step()
            assert source.step() == destination.step()
            script.checked_step()
            other_script.checked_step()
            assert source.checked == destination.checked and source.cursors == destination.cursors
            assert source.scheduler.states == destination.scheduler.states
            assert source.scheduler.link.edges == destination.scheduler.link.edges
            assert script.deadline == other_script.deadline
            assert script.completed == other_script.completed and script.index == other_script.index
            for i, (left, right) in enumerate(
                zip(source.scheduler.machines, destination.scheduler.machines)
            ):
                assert left.commits == right.commits and left.phase_tokens == right.phase_tokens
                assert left.input_trace == right.input_trace
                assert left.host.snapshot() == right.host.snapshot()
                if source.scheduler.states[i]["stage"] == "boundary":
                    assert recurrent_hash(left.backend, old_heads) == recurrent_hash(
                        right.backend, new_heads
                    )
            if (
                not reloaded
                and source.scheduler.machines[0].host.cycle >= 1024
                and any(s["stage"] != "boundary" for s in destination.scheduler.states)
            ):
                saved = destination.snapshot()
                saved["controller"] = other_script.snapshot()
                path = tmp_path / "packet-cable.safetensors"
                checkpoint.save_snapshot(saved, path)
                destination = construct(packet_weights)
                saved = checkpoint.load_snapshot(path)
                destination.restore(saved)
                other_script = LinkedActionScript.restore(destination, saved["controller"])
                reloaded = True
            if all(state["finished"] for state in source.scheduler.states):
                break
        else:
            pytest.fail("bounded original paired serial transfer did not finish")
        assert reloaded
        assert destination.protocol_lineage == converted["protocol_lineage"]
        assert source.scheduler.link.edges == 8
        assert [m.host.mirror[0xC000] for m in source.scheduler.machines] == [0x3C, 0xA5]
        assert [m.host.mirror[0xC000] for m in destination.scheduler.machines] == [0x3C, 0xA5]
        assert (
            original["controller"]["binding"][0] == source.scheduler.machines[0].backend.model_hash
        )
        assert (
            original["controller"]["binding"][6] == source.scheduler.machines[1].backend.model_hash
        )
    finally:
        for scheduler in owned:
            if isinstance(scheduler, ParallelCommitMachines):
                scheduler.close()


@pytest.fixture(scope="module", params=[False, True], ids=["end-M", "start-M"])
def paired_boundary(request):
    weights = emit(compile_cpu(request.param))
    machines, references, cursors = [], [], []
    initial, memory = post_firmware()
    for code in ("00 3e01 18fb", "3e02 00 18fb"):
        program = bytearray(32768)
        code = bytes.fromhex(code)
        program[0x100 : 0x100 + len(code)] = code
        program = bytes(program)
        machine = native_machine(checkpoint.descriptor(weights), weights, program, initial, memory)
        reference = oracle(program, initial, memory, mapper="mbc3", dmg_io=True)
        old = reference.bus
        reference.bus = PhaseBus(program, "mbc3", dmg_io=True, bus_start=request.param)
        reference.bus.__dict__.update(old.__dict__)
        for event, _ in machine.input_trace:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        machines.append(machine)
        references.append(reference)
        cursors.append(len(machine.input_trace))
    driver = LinkedValidation(PhasedLinkedMachines(*machines), references, cursors=cursors)
    script = LinkedActionScript(driver, [{"masks": [1, 2], "t_cycles": 256}])
    from qwengameboy.packet_state_linked import is_quiescent

    partial = None
    for _ in range(20):
        assert script.before_step()
        driver.step()
        script.checked_step()
        if not is_quiescent(driver):
            partial = driver.snapshot()
            partial["controller"] = script.snapshot()
        elif partial is not None:
            break
    else:
        pytest.fail("original paired fixture has no bounded quiescent boundary")
    saved = driver.snapshot()
    saved["controller"] = script.snapshot()
    token, converted = project_coefficients(weights, saved)
    return token, converted, partial


def test_paired_projection_runs_no_cpu_and_only_rebinds_two_controller_identities(
    paired_boundary, monkeypatch
):
    from qwengameboy.feedback import NativeFeedbackExecutor
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.reference import CPU

    weights, document, _ = paired_boundary
    original = copy.deepcopy(document)

    def forbidden(*_args, **_kwargs):
        pytest.fail("paired projection must execute neither emitted nor reference CPU")

    for cls in (NativeExecutor, NativeFeedbackExecutor, CPU):
        monkeypatch.setattr(cls, "step" if cls is CPU else "forward", forbidden)
    _, converted = project_document(weights, document)
    ledger = converted["protocol_lineage"]
    assert ledger["source_coefficient_lineage"] == original["coefficient_lineage"]
    assert ledger["source_controller"] == original["controller"]
    for k, value in original["controller"].items():
        if k != "binding":
            assert converted["controller"][k] == value
    for i, (before, after) in enumerate(
        zip(document["linked"]["machines"], original["linked"]["machines"])
    ):
        for name in before:
            if name != "cpu":
                assert before[name] == after[name]
        assert before["cpu"]["model_hash"] == after["cpu"]["model_hash"]
        for a, b in zip(before["cpu"]["state"], after["cpu"]["state"], strict=True):
            assert np.array_equal(a["history"], b["history"])
            for head, array in a["recurrent"].items():
                assert np.array_equal(array, b["recurrent"][head])
        old_binding, new_binding = (
            original["controller"]["binding"],
            converted["controller"]["binding"],
        )
        assert new_binding[i * 6] == ledger["peers"][i]["active_model_hash"]
        assert old_binding[i * 6] != new_binding[i * 6]
        assert old_binding[i * 6 + 1 : i * 6 + 6] == new_binding[i * 6 + 1 : i * 6 + 6]
    assert original["controller"]["binding"][12:] == converted["controller"]["binding"][12:]


def test_paired_lineage_tampering_rejects_before_either_machine_mutates(
    paired_boundary, monkeypatch
):
    weights, saved, _ = paired_boundary
    reduced, converted = project_document(weights, saved)
    machines = [
        native_machine(checkpoint.descriptor(reduced), reduced, state["program"], *post_firmware())
        for state in saved["linked"]["machines"]
    ]
    from qwengameboy.bootproof import new_reference

    fresh = LinkedValidation(
        PhasedLinkedMachines(*machines), [new_reference(m, m.program) for m in machines]
    )

    def forbidden(*_args, **_kwargs):
        pytest.fail("lineage must reject before either machine restore")

    for machine in machines:
        monkeypatch.setattr(machine, "restore", forbidden)
    for damage in (
        "model",
        "coherent-different-target",
        "prefix",
        "phase",
        "generated",
        "cursor",
        "buttons",
        "execution",
        "kernel",
        "parent-model",
        "parent-prefix",
        "parent-deadline",
        "deadline",
        "binding",
        "missing-controller",
        "duplicate-ledger",
        "peer-format",
    ):
        document = copy.deepcopy(converted)
        ledger = document["protocol_lineage"]
        peer = ledger["peers"][1]
        if damage == "model":
            peer["active_model_hash"] = "0" * 64
        elif damage == "coherent-different-target":
            for state, entry in zip(document["linked"]["machines"], ledger["peers"], strict=True):
                state["cpu"]["model_hash"] = "0" * 64
                entry["active_model_hash"] = "0" * 64
                entry["projection"]["target_model_hash"] = "0" * 64
            binding = list(document["controller"]["binding"])
            binding[0] = binding[6] = "0" * 64
            document["controller"]["binding"] = tuple(binding)
        elif damage == "prefix":
            peer["boundary"]["cpu_trace_sha256"] = "0" * 64
        elif damage == "phase":
            peer["boundary"]["phase_sha256"] = "0" * 64
        elif damage == "generated":
            peer["boundary"]["generated_commits"] = True
        elif damage == "cursor":
            peer["boundary"]["reference_cursor"] -= 1
        elif damage == "buttons":
            peer["boundary"]["buttons"] = True
        elif damage == "execution":
            ledger["cpu_execution"] = True
        elif damage == "kernel":
            peer["projection"]["source_kernel"] = 4
        elif damage == "parent-model":
            ledger["source_coefficient_lineage"]["peers"][1]["active_model_hash"] = "0" * 64
        elif damage == "parent-prefix":
            ledger["source_coefficient_lineage"]["peers"][1]["boundary"][
                "generated_trace_sha256"
            ] = "0" * 64
        elif damage == "parent-deadline":
            ledger["source_coefficient_lineage"]["source_controller"]["deadline"] += 4
        elif damage == "deadline":
            ledger["source_controller"]["deadline"] += 4
        elif damage == "binding":
            binding = list(ledger["source_controller"]["binding"])
            binding[5] += 1
            ledger["source_controller"]["binding"] = tuple(binding)
        elif damage == "missing-controller":
            document.pop("controller")
        elif damage == "duplicate-ledger":
            document["coefficient_lineage"] = saved["coefficient_lineage"]
        else:
            ledger["peers"][1] = None
        with pytest.raises(ValueError):
            fresh.restore(document)


def test_partial_and_repeated_paired_protocol_projection_reject(paired_boundary):
    weights, saved, partial = paired_boundary
    partial_weights, partial = project_coefficients(
        emit(compile_cpu(weights.machine.get("bus_start", False))), partial
    )
    with pytest.raises(ValueError, match="quiescent"):
        project_document(partial_weights, partial)
    _, converted = project_document(weights, saved)
    with pytest.raises(ValueError, match="original token lineage"):
        project_document(weights, converted)


def test_rebound_pending_controller_completes_and_both_lineages_still_admit(paired_boundary):
    from qwengameboy.bootproof import new_reference

    weights, saved, _ = paired_boundary
    packet, converted = project_document(weights, saved)
    machines = [
        native_machine(checkpoint.descriptor(packet), packet, state["program"], *post_firmware())
        for state in saved["linked"]["machines"]
    ]
    target = LinkedValidation(
        PhasedLinkedMachines(*machines), [new_reference(m, m.program) for m in machines]
    )
    target.restore(converted)
    controller = LinkedActionScript.restore(target, converted["controller"])
    for _ in range(100):
        if not controller.before_step():
            break
        target.step()
        controller.checked_step()
    else:
        pytest.fail("original paired pending interval failed to complete")
    assert controller.done
    assert controller.completed[0]["started_at"] == converted["controller"]["started_at"]
    assert controller.completed[0]["completed_at"] >= converted["controller"]["deadline"]
    final = target.snapshot()
    final["controller"] = controller.snapshot()
    assert checked_protocol_lineage(final) == converted["protocol_lineage"]
    target.restore(final)
    assert LinkedActionScript.restore(target, final["controller"]).done


def test_private_paired_cli_retains_sources_and_verifies_existing_packet_bank(
    paired_boundary, tmp_path, monkeypatch, capsys
):
    import hashlib
    import json

    from qwengameboy.packet_state_linked import main

    weights, document, _ = paired_boundary
    packet, _ = project_document(weights, document)
    paths = [
        tmp_path / name
        for name in (
            "token.safetensors",
            "source.safetensors",
            "packet.safetensors",
            "output.safetensors",
            "report.json",
        )
    ]
    checkpoint.save(weights, paths[0])
    checkpoint.save_snapshot(document, paths[1])
    checkpoint.save(packet, paths[2])
    before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths[:3]]
    argv = ["packet_state_linked"]
    for flag, path in zip(
        ("source-weights", "source-state", "packet-weights", "output-state", "private-report"),
        paths,
        strict=True,
    ):
        argv.extend(("--" + flag, str(path)))
    monkeypatch.setattr("sys.argv", argv)
    main()
    assert [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths[:3]] == before
    report = json.loads(paths[4].read_text())
    converted = checkpoint.load_snapshot(paths[3])
    assert json.loads(json.dumps(checked_protocol_lineage(converted))) == report["protocol_lineage"]
    assert report["source_weights_sha256"] == before[0]
    assert report["source_state_sha256"] == before[1]
    assert report["packet_weights_sha256"] == before[2]
    assert report["output_state_sha256"] == hashlib.sha256(paths[3].read_bytes()).hexdigest()
    assert report["cpu_execution"] is False and report["existing_packet_bank_verified"] is True
    assert report["controller_model_rebinding"] is True
    assert json.loads(capsys.readouterr().out)["cpu_execution"] is False
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in paths[3:])
    with pytest.raises(SystemExit):
        main()


def test_reproducible_paired_future_helper_checks_fresh_actual_cpu_tail(paired_boundary, tmp_path):
    from qwengameboy.packet_state_linked_proof import qualify

    weights, document, _ = paired_boundary
    packet = compact(emit(compile_cpu(weights.machine.get("bus_start", False), True)))
    path = tmp_path / "packet.safetensors"
    checkpoint.save(packet, path)
    work = tmp_path / "future"
    stages = []
    report = qualify(
        weights, document, path, work, records=12, seek_records=64, progress=stages.append
    )
    assert report["succeeded"]
    assert report["source_preparation_steps"] == 0
    assert report["new_checked_records_per_variant"] >= 12
    assert report["fresh_tail_checked_records_per_variant"] >= 8
    assert [s["stage"] for s in stages] == [
        "restore_checked_token_source",
        "quiescent_source",
        "projected_packet_cpu_pair",
        "differential_future_passed",
        "saved_packet_continuation",
    ]
    assert sum(report["differential_physical_forwards"]["token"]) > sum(
        report["differential_physical_forwards"]["packet"]
    )
    assert report["peak_process_rss_bytes"] > 0
    assert (
        report["protocol_lineage"]["source_coefficient_lineage"] == document["coefficient_lineage"]
    )
    assert (
        sum(report["final_checked"])
        == sum(document["checked"])
        + report["new_checked_records_per_variant"]
        + report["fresh_tail_checked_records_per_variant"]
    )
    saved = checkpoint.load_snapshot(work / "continuation.safetensors")
    assert checked_protocol_lineage(saved) == report["protocol_lineage"]
    assert (work / "continuation.safetensors").stat().st_mode & 0o777 == 0o600
    with pytest.raises(ValueError, match="fresh private"):
        qualify(weights, document, path, work)
