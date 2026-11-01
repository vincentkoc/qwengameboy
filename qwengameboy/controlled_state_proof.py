"""Physical differential qualification of a privately projected checked script.

Both emitted CPU streams are checked against independent SM83/access references.
The disclosed host PPU and ordinary controller remain outside CPU weights.
"""

import copy
import hashlib
import json
import subprocess
import time
from dataclasses import fields
from pathlib import Path

import numpy as np

from . import checkpoint
from .action_script import ActionScript
from .bootproof import post_firmware, validate
from .bootstate import BUS_FIELDS, private_path, restore_validated, save_validated
from .idle_cache import same_state
from .native_runtime import native_machine
from .packet_state import recurrent_hash
from .packet_state_proof import layout
from .reference import CPU
from .reference_play import write_private


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def restored(weights, path):
    data = checkpoint.load_snapshot(path)["machine"]["program"]
    initial, memory = post_firmware()
    machine = native_machine(checkpoint.descriptor(weights), weights, data, initial, memory)
    reference, saved = restore_validated(machine, data, path, include_controller=True)
    if saved is None:
        raise ValueError("script qualification requires a retained controller")
    machine.enable_packed_histories()
    return machine, reference, ActionScript.restore(machine, saved)


def history_equal(left, right):
    if len(left) != len(right) or left.width != right.width:
        return False
    return all(np.array_equal(a, b) for a, b in zip(left.arrays(), right.arrays(), strict=True))


def controller_equal(left, right):
    a, b = copy.deepcopy(left.snapshot()), copy.deepcopy(right.snapshot())
    # Protocols advance different physical positions. Preserve the real records
    # in snapshots; normalize only these local comparison views.
    for saved in (a, b):
        for record in [
            saved,
            *saved["completed"],
            *([saved["pending"]] if saved["pending"] else []),
        ]:
            record["binding"] = tuple(record["binding"])[2:]
    if a != b:
        raise AssertionError("scripted CPU action/deadline/count history differs")


def gate_equal(left, right, left_heads, right_heads):
    """Compare complete non-CPU machine/reference state and every active RNN bit."""
    source, source_ref, source_script = left
    target, target_ref, target_script = right
    for machine in (source, target):
        if machine.decoder or machine.pending_events is not None or machine.read_elapsed:
            raise ValueError("script proof requires complete checked CPU boundaries")
    a, b = source.snapshot(), target.snapshot()
    for key in ("cpu", "commits", "phase_tokens"):
        a.pop(key)
        b.pop(key)
    if a != b or any(
        not history_equal(getattr(source, name), getattr(target, name))
        for name in ("commits", "phase_tokens")
    ):
        raise AssertionError("scripted CPU full host/input/phase/machine state differs")
    if any(
        getattr(source_ref, f.name) != getattr(target_ref, f.name)
        for f in fields(CPU)
        if f.name != "bus"
    ) or any(getattr(source_ref.bus, name) != getattr(target_ref.bus, name) for name in BUS_FIELDS):
        raise AssertionError("scripted independent CPU/access reference states differ")
    controller_equal(source_script, target_script)
    before = recurrent_hash(source.backend, left_heads)
    if before != recurrent_hash(target.backend, right_heads):
        raise AssertionError("scripted complete-boundary recurrent bits differ")
    return before


def advance(triple, records):
    machine, reference, controller = triple
    position, count = machine.backend.position, len(machine.commits)
    start, cpu_start = time.perf_counter(), time.process_time()
    report = validate(machine, machine.program, records, reference=reference, controller=controller)
    return {
        "new_checked_records": len(machine.commits) - count,
        "physical_forwards": machine.backend.position - position,
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds": time.process_time() - cpu_start,
        "stop_reason": report["stop_reason"],
    }


def qualify(source_weights, source_path, packet_path, projected_path, work, *, records=4096):
    work = private_path(work)
    if type(records) is not int or records < 1 or work.exists():
        raise ValueError("positive record budget and fresh private proof directory required")
    start, cpu_start = time.perf_counter(), time.process_time()
    packet = checkpoint.load(packet_path)
    source, target = restored(source_weights, source_path), restored(packet, projected_path)
    ledger = getattr(target[0], "controller_lineage", None)
    if ledger is None or ledger["source_controller"] != source[2].snapshot():
        raise ValueError("projected script does not retain this exact original controller")
    heads = layout(source_weights), layout(packet)
    initial = gate_equal(source, target, *heads)
    setup = {
        "wall_seconds": time.perf_counter() - start,
        "cpu_seconds": time.process_time() - cpu_start,
    }
    execution = [advance(triple, records) for triple in (source, target)]
    if any(stage["new_checked_records"] != records for stage in execution):
        raise ValueError("script ended before the requested physical qualification budget")
    future = gate_equal(source, target, *heads)
    work.mkdir(mode=0o700, parents=True)
    path = work / "continuation.safetensors"
    save_validated(target[0], target[1], target[0].program, path, target[2])
    fresh = restored(checkpoint.load(packet_path), path)
    if (
        fresh[0].controller_lineage != target[0].controller_lineage
        or fresh[0].backend.position != target[0].backend.position
        or fresh[0].backend.next_token != target[0].backend.next_token
        or not same_state(target[0].backend.snapshot(), fresh[0].backend)
        or any(
            getattr(machine.backend, name) is not None
            for machine in (target[0], fresh[0])
            for name in ("feedback_pending", "feedback_trace")
        )
    ):
        raise AssertionError("fresh packet loader changed exact CPU state or script lineage")
    controller_equal(target[2], fresh[2])
    tail = [advance(triple, 8) for triple in (source, fresh)]
    if any(stage["new_checked_records"] != 8 for stage in tail):
        raise ValueError("script ended before the fresh-loader tail")
    final = gate_equal(source, fresh, *heads)
    return {
        "format": "qwengameboy.checked-script-packet-proof.v1",
        "succeeded": True,
        "new_checked_records_per_variant": records,
        "fresh_tail_checked_records_per_variant": 8,
        "final_checked_records": len(fresh[0].commits),
        "final_t_cycles": fresh[0].host.cycle,
        "final_frames": fresh[0].host.completed_frames,
        "final_script_index": fresh[2].index,
        "controller_lineage": copy.deepcopy(fresh[0].controller_lineage),
        "recurrent_sha256": {"projection": initial, "continuation": future, "fresh_tail": final},
        "continuation_snapshot_sha256": digest(path),
        "cached_loading_restore_and_initial_comparison": setup,
        "physical_differential_execution": dict(
            zip(("four_tap_token", "packet"), execution, strict=True)
        ),
        "fresh_tail_execution": dict(zip(("four_tap_token", "packet"), tail, strict=True)),
        "numeric_forward_replay": False,
        "historical_bindings_unchanged": True,
        "all_future_cpu_access_phase_input_and_full_host_reference_state_equal": True,
        "all_active_recurrent_bits_equal_at_three_gates": True,
        "timing_scope": "contended functional proof; independent per-record checks and full-history report hashing included; no isolated speedup or FPS",
        "proof_status": "actual emitted CPU continuation and fresh safe reload; disclosed host PPU/controller; no new commercial pixel, complete battle, boot or trade claim",
    }


def main():
    import argparse

    import torch

    from .bootproof import verified_input

    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "source-weights",
        "source-state",
        "packet-weights",
        "projected-state",
        "work",
        "manifest",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--records", type=int, default=4096)
    args = parser.parse_args()
    for path in (args.source_state, args.projected_state, args.work):
        private_path(path)
    paths = [args.source_weights, args.source_state, args.packet_weights, args.projected_state]
    before = [digest(path) for path in paths]
    names = (
        "controlled_state_proof.py",
        "checked_copy.py",
        "controlled_state.py",
        "action_script.py",
        "player.py",
        "bootproof.py",
        "bootstate.py",
        "current_sample_boot.py",
        "current_sample_state.py",
        "current_sample_weights.py",
        "packet_state.py",
        "packet_state_boot.py",
        "packet_state_proof.py",
        "native_runtime.py",
        "native_backend.py",
        "tensor_kernel.c",
        "feedback.py",
        "machine.py",
        "peripherals.py",
        "halt_io.py",
        "halt_tima.py",
        "checkpoint.py",
        "safe_file.py",
        "trace_hash.py",
        "packed_history.py",
        "packed_events.py",
        "history.py",
        "core.py",
        "sparse_weights.py",
        "reference.py",
        "phase_reference.py",
        "core_validate.py",
        "idle_cache.py",
    )
    sources = {name: digest(Path(__file__).with_name(name)) for name in names}
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    data = verified_input(args.manifest, args.name)
    if any(
        checkpoint.load_snapshot(path)["machine"]["program"] != data
        for path in (args.source_state, args.projected_state)
    ):
        raise ValueError("script proof snapshots differ from the verified private cartridge")
    torch.set_num_threads(1)
    report = qualify(
        checkpoint.load(args.source_weights),
        args.source_state,
        args.packet_weights,
        args.projected_state,
        args.work,
        records=args.records,
    )
    if [digest(path) for path in paths] != before or sources != {
        name: digest(Path(__file__).with_name(name)) for name in names
    }:
        raise ValueError("script proof inputs or implementation changed during qualification")
    report.update(
        execution_commit=commit,
        source_sha256=sources,
        input_sha256=dict(
            zip(
                ("source_weights", "source_state", "packet_weights", "projected_state"),
                before,
                strict=True,
            )
        ),
        verified_manifest_sha256=digest(args.manifest),
        rom_sha256=hashlib.sha256(data).hexdigest(),
    )
    write_private(args.work / "proof.json", (json.dumps(report, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "succeeded",
                    "new_checked_records_per_variant",
                    "final_checked_records",
                    "final_t_cycles",
                    "final_frames",
                    "final_script_index",
                )
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
