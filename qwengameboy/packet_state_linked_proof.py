"""Bounded private differential proof of two emitted packet CPU continuations.

The independent references check both physical execution streams. They never
construct the projected CPU states. This proves a future continuation from a
retained checked prefix, not uninterrupted boot, completed trading or game FPS.
"""

import copy
import hashlib
import json
import resource
import sys
import time

from . import checkpoint
from .async_link import PhasedLinkedMachines
from .bootproof import new_reference, post_firmware
from .linked_actions import LinkedActionScript
from .linked_proof import save_private
from .linked_validation import LinkedValidation
from .native_runtime import native_machine
from .packet_state import check_artifact, recurrent_hash
from .packet_state_linked import is_quiescent, project_document
from .packet_state_proof import layout
from .trace_hash import cpu_trace, phase_trace


def restored(weights, saved):
    """Create isolated actual emitted machines, then admit the checked document."""
    initial, memory = post_firmware()
    machines = [
        native_machine(checkpoint.descriptor(weights), weights, state["program"], initial, memory)
        for state in saved["linked"]["machines"]
    ]
    driver = LinkedValidation(
        PhasedLinkedMachines(*machines), [new_reference(m, m.program) for m in machines]
    )
    driver.restore(saved)
    for machine in machines:
        machine.enable_packed_histories()
    script = (
        LinkedActionScript.restore(driver, saved["controller"]) if "controller" in saved else None
    )
    return driver, script


def advance(driver, script):
    if script is not None and not script.before_step():
        raise ValueError("paired proof cannot advance beyond its retained action script")
    completed = driver.step()
    if script is not None:
        script.checked_step()
    if not completed:
        raise ValueError("paired proof guests stopped before the requested checked boundary")
    return completed


def controller_equal(left, right):
    if (left is None) != (right is None):
        raise AssertionError("paired controller presence differs")
    if left is None:
        return
    a, b = left.snapshot(), right.snapshot()
    # Different protocols advance positions differently. Their historical model
    # identities/positions remain explicit; all clocks, inputs and counts agree.
    for index, (x, y) in enumerate(zip(a.pop("binding"), b.pop("binding"), strict=True)):
        if index not in (0, 1, 6, 7) and x != y:
            raise AssertionError("paired controller clock/input/count binding differs")
    if a != b:
        raise AssertionError("paired controller action/deadline history differs")


def gate_equal(left, right, left_heads, right_heads):
    """Compare all retained non-CPU state and every RNN bit at quiescent gates."""
    if not is_quiescent(left) or not is_quiescent(right):
        raise ValueError("full recurrent comparison requires two quiescent peer pairs")
    a, b = left.snapshot(), right.snapshot()
    for key in ("format", "rom_sha256", "checked", "cursors", "references"):
        if a[key] != b[key]:
            raise AssertionError(f"paired checked/reference state differs: {key}")
    for key in ("states", "edges", "version"):
        if a["linked"][key] != b["linked"][key]:
            raise AssertionError(f"paired scheduler/cable state differs: {key}")
    recurrent = []
    for i, (source, target) in enumerate(
        zip(left.scheduler.machines, right.scheduler.machines, strict=True)
    ):
        source_state, target_state = a["linked"]["machines"][i], b["linked"]["machines"][i]
        source_state.pop("cpu")
        target_state.pop("cpu")
        if source_state != target_state:
            raise AssertionError("paired complete host/input/trace/machine state differs")
        before, after = (
            recurrent_hash(source.backend, left_heads),
            recurrent_hash(target.backend, right_heads),
        )
        if before != after:
            raise AssertionError("paired recurrent bits differ at a complete checked boundary")
        recurrent.append(before)
    return recurrent


def checked_future(left, right, left_script, right_script, records, seek_records):
    """Check each new completion/input/phase, then stop at a genuine common gate."""
    prefix = sum(left.checked)
    while True:
        count = sum(left.checked) - prefix
        if count >= records and is_quiescent(left):
            if not is_quiescent(right):
                raise AssertionError("paired quiescent clocks differ")
            return count
        if count >= records + seek_records:
            raise ValueError("paired proof record budget has no final shared quiescent boundary")
        lengths = [
            (len(m.commits), len(m.phase_tokens), len(m.input_trace))
            for m in left.scheduler.machines
        ]
        a, b = advance(left, left_script), advance(right, right_script)
        if (
            a != b
            or left.checked != right.checked
            or left.cursors != right.cursors
            or left.scheduler.states != right.scheduler.states
            or left.scheduler.link.edges != right.scheduler.link.edges
        ):
            raise AssertionError("paired checked completion/scheduler/cable differs")
        controller_equal(left_script, right_script)
        for source, target, (commits, phases, inputs) in zip(
            left.scheduler.machines, right.scheduler.machines, lengths, strict=True
        ):
            if (
                source.commits[commits:] != target.commits[commits:]
                or source.phase_tokens[phases:] != target.phase_tokens[phases:]
                or source.input_trace[inputs:] != target.input_trace[inputs:]
                or source.host.cycle != target.host.cycle
            ):
                raise AssertionError("paired future CPU/access/input/phase/clock differs")


def qualify(weights, saved, packet_path, work, *, records=4096, seek_records=4096, progress=None):
    """Run physical forwards, save once, and compare a fresh-loader tail."""
    if type(records) is not int or records < 1 or type(seek_records) is not int or seek_records < 1:
        raise ValueError("positive checked proof/seek record budgets required")
    if work.exists():
        raise ValueError("paired proof requires a fresh private output directory")
    from .bootstate import private_path

    private_path(work)
    emit_progress = progress if progress is not None else lambda value: None
    emit_progress({"stage": "restore_checked_token_source"})
    start, cpu_start = time.perf_counter(), time.process_time()
    source, script = restored(weights, saved)
    initial_checked = source.checked.copy()
    preparation_steps = 0
    while not is_quiescent(source):
        if sum(source.checked) - sum(initial_checked) >= seek_records:
            raise ValueError("paired source budget has no shared quiescent checked boundary")
        advance(source, script)
        preparation_steps += 1
    boundary = source.snapshot()
    if script is not None:
        boundary["controller"] = script.snapshot()
    prepared_checked = source.checked.copy()
    preparation = {
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds": time.process_time() - cpu_start,
    }
    emit_progress(
        {
            "stage": "quiescent_source",
            "checked": prepared_checked,
            "preparation_steps": preparation_steps,
        }
    )
    start, cpu_start = time.perf_counter(), time.process_time()
    canonical, converted = project_document(weights, boundary)
    packet = checkpoint.load(packet_path)
    check_artifact(packet, canonical)
    target, target_script = restored(packet, converted)
    projection = {
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds": time.process_time() - cpu_start,
    }
    source_heads, target_heads = layout(weights), layout(packet)
    emit_progress({"stage": "projected_packet_cpu_pair", "cpu_execution_during_projection": False})
    controller_equal(script, target_script)
    initial_recurrent = gate_equal(source, target, source_heads, target_heads)
    positions = [
        [machine.backend.position for machine in driver.scheduler.machines]
        for driver in (source, target)
    ]
    start, cpu_start = time.perf_counter(), time.process_time()
    new_records = checked_future(source, target, script, target_script, records, seek_records)
    execution = {
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds": time.process_time() - cpu_start,
        "scope": "contended differential functional proof; both physical streams, independent references and comparisons included",
    }
    forwards = [
        [
            machine.backend.position - start
            for machine, start in zip(driver.scheduler.machines, starts, strict=True)
        ]
        for driver, starts in zip((source, target), positions, strict=True)
    ]
    emit_progress(
        {
            "stage": "differential_future_passed",
            "new_records_per_variant": new_records,
            "physical_forwards": forwards,
        }
    )
    recurrent = gate_equal(source, target, source_heads, target_heads)
    controller_equal(script, target_script)
    work.mkdir(parents=True, mode=0o700)
    path = work / "continuation.safetensors"
    save_private(target, path, target_script)
    snapshot_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    emit_progress({"stage": "saved_packet_continuation", "sha256": snapshot_sha256})
    fresh, fresh_script = restored(checkpoint.load(packet_path), checkpoint.load_snapshot(path))
    if fresh.protocol_lineage != target.protocol_lineage:
        raise AssertionError("fresh packet loader lost the protocol ledger")
    # An ordinary same-model restore must retain the exact CPU state, including
    # protocol histories and positions, before any new physical execution.
    for before, after in zip(target.scheduler.machines, fresh.scheduler.machines, strict=True):
        from .idle_cache import same_state

        if (
            before.backend.position != after.backend.position
            or before.backend.next_token != after.backend.next_token
            or not same_state(before.backend.snapshot(), after.backend)
            or any(
                getattr(cpu.backend, name) is not None
                for cpu in (before, after)
                for name in ("feedback_pending", "feedback_trace")
            )
        ):
            raise AssertionError("fresh packet loader changed exact CPU state")
    controller_equal(target_script, fresh_script)
    fresh_records = checked_future(source, fresh, script, fresh_script, 8, seek_records)
    fresh_recurrent = gate_equal(source, fresh, source_heads, target_heads)
    if sum(prepared_checked) + new_records + fresh_records != sum(fresh.checked):
        raise AssertionError("paired qualification checked-count accounting differs")
    return {
        "format": "qwengameboy.checked-linked-packet-continuation.v1",
        "succeeded": True,
        "initial_checked": initial_checked,
        "quiescent_checked": prepared_checked,
        "source_preparation_steps": preparation_steps,
        "source_preparation_checked_records": sum(prepared_checked) - sum(initial_checked),
        "new_checked_records_per_variant": new_records,
        "fresh_tail_checked_records_per_variant": fresh_records,
        "final_checked": fresh.checked,
        "final_t_cycles": fresh.scheduler.machines[0].host.cycle,
        "final_cable_edges": fresh.scheduler.link.edges,
        "protocol_lineage": copy.deepcopy(fresh.protocol_lineage),
        "continuation_snapshot_sha256": snapshot_sha256,
        "recurrent_hashes": {
            "projection": initial_recurrent,
            "continuation": recurrent,
            "fresh_tail": fresh_recurrent,
        },
        "recurrent_scope": "all active recurrent bits at three common quiescent gates; convolution scratch histories intentionally differ across protocols",
        "new_cpu_trace_sha256": [
            cpu_trace(m.commits[p:])[0]
            for m, p in zip(fresh.scheduler.machines, prepared_checked, strict=True)
        ],
        "final_cpu_trace_sha256": [cpu_trace(m.commits)[0] for m in fresh.scheduler.machines],
        "final_phase_trace_sha256": [phase_trace(m.phase_tokens) for m in fresh.scheduler.machines],
        "source_preparation": preparation,
        "projection_and_target_setup": projection,
        "differential_execution": execution,
        "differential_physical_forwards": {"token": forwards[0], "packet": forwards[1]},
        "source_preparation_scope": "cached source-bank loading, imports and snapshot decoding excluded; actual source restore and checked quiescent seeking included",
        "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
        "peak_rss_scope": "whole contended functional proof process including both physical CPU pairs, fresh loader, coefficient derivation and full historical snapshots; not steady-state residency",
        "controller": fresh_script.snapshot() if fresh_script is not None else None,
        "proof_status": "both actual emitted CPU/access streams independently checked; canonical phases/inputs/controller, full final host/cable/reference and quiescent RNN bits exact; fresh safe packet continuation",
        "runtime_boundary": "exact emitted CPU; disclosed host PPU/cable, unchanged script; no reference-supplied compiled CPU state, opcode emulator, numeric replay, game FPS or completed trade claim",
    }


def implementation_hashes():
    from pathlib import Path

    return {
        name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in (
            "packet_state_linked_proof.py",
            "checked_copy.py",
            "packet_state_proof.py",
            "packet_state_linked.py",
            "packet_state.py",
            "packet_state_boot.py",
            "linked_validation.py",
            "current_sample_linked.py",
            "current_sample_boot.py",
            "current_sample_state.py",
            "current_sample_weights.py",
            "linked_actions.py",
            "async_link.py",
            "linked_proof.py",
            "native_runtime.py",
            "native_backend.py",
            "numpy_backend.py",
            "feedback.py",
            "machine.py",
            "tensor_kernel.c",
            "peripherals.py",
            "bootproof.py",
            "bootstate.py",
            "phase_reference.py",
            "reference.py",
            "core_validate.py",
            "checkpoint.py",
            "safe_file.py",
            "trace_hash.py",
            "history.py",
            "packed_history.py",
            "packed_events.py",
            "halt_io.py",
            "halt_tima.py",
            "core.py",
            "sparse_weights.py",
            "idle_cache.py",
        )
    }


def main():
    import argparse
    import subprocess
    from pathlib import Path

    import torch

    from .bootproof import verified_input
    from .bootstate import private_path
    from .reference_play import write_private

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-weights", "source-state", "packet-weights", "work", "manifest"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--left-name", required=True)
    parser.add_argument("--right-name", required=True)
    parser.add_argument("--records", type=int, default=4096)
    parser.add_argument("--seek-records", type=int, default=4096)
    args = parser.parse_args()
    private_path(args.source_state)
    private_path(args.work)
    paths = [args.source_weights, args.source_state, args.packet_weights, args.manifest]

    def digest(path):
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    execution_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    implementation = implementation_hashes()
    torch.set_num_threads(1)
    before = [digest(path) for path in paths]
    saved = checkpoint.load_snapshot(args.source_state)
    data = [verified_input(args.manifest, name) for name in (args.left_name, args.right_name)]
    if data != [state["program"] for state in saved["linked"]["machines"]]:
        raise ValueError("paired proof source differs from the verified cartridge inputs")
    report = qualify(
        checkpoint.load(args.source_weights),
        saved,
        args.packet_weights,
        args.work,
        records=args.records,
        seek_records=args.seek_records,
        progress=lambda value: print(json.dumps(value), flush=True),
    )
    if [digest(path) for path in paths] != before:
        raise ValueError("paired proof source files changed during qualification")
    if implementation_hashes() != implementation:
        raise ValueError("paired proof implementation changed during qualification")
    report.update(
        execution_commit=execution_commit,
        source_weights_sha256=before[0],
        source_state_sha256=before[1],
        packet_weights_sha256=before[2],
        verified_manifest_sha256=before[3],
        rom_sha256=[hashlib.sha256(program).hexdigest() for program in data],
        source_sha256=implementation,
    )
    write_private(args.work / "proof.json", (json.dumps(report, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "succeeded",
                    "new_checked_records_per_variant",
                    "fresh_tail_checked_records_per_variant",
                    "final_checked",
                    "final_t_cycles",
                    "final_cable_edges",
                )
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
