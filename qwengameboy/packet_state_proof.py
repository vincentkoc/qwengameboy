"""Experimental CPU projection with a checked original full-memory frame.

This deliberately constructs a new test machine around the projected CPU. It
does not admit a production cartridge/controller checkpoint or change lineage.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path

import torch

from . import checkpoint, core
from .bootstate import private_path
from .core_validate import compare, oracle
from .feedback_benchmark import measured
from .feedback_tape_benchmark import independent_pixels
from .halt_tima import enable
from .halt_tima_benchmark import workloads
from .native_runtime import native_machine, native_tape
from .packet_state import FLAGS, heads, project, recurrent_hash
from .phase_reference import PhaseBus
from .reference_play import write_private
from .trace_hash import cpu_trace, phase_trace


def layout(weights):
    tables = weights.machine
    vector = tables.get("feedback_command") is not None
    return heads(
        core.compile_core(
            tuple(map(tuple, tables["pages"])),
            tables["rom_size"],
            tables["mapper"],
            True,
            **{k: tables.get(k, False) for k in FLAGS},
            feedback=vector,
            phase_feedback=vector,
        )
    )


def advance(machine, count=None):
    tape = getattr(machine, "projection_proof_tape", None)
    if tape is None:
        tape = native_tape(machine, atomic=True)
        machine.projection_proof_tape = tape
    spans, pressed = [], False
    start = len(machine.commits)
    for _ in range(40000 if count is None else count):
        fields, _ = tape.step()
        spans.append((len(machine.commits) - 1, len(machine.input_trace), fields[core.CYCLES]))
        if count is None:
            if machine.host.completed_frames and not pressed:
                machine.set_buttons(1)
                pressed = True
            elif pressed and not fields[core.STATUS] & 4:
                break
    else:
        if count is None:
            raise AssertionError("projected original frame exceeded its record bound")
    return start, spans


def check(machine, reference, cursor, spans):
    for row, end, duration in spans:
        reference.bus.begin(machine.input_trace[cursor:end], reference.cycles)
        compare(machine.commits[row], reference)
        reference.bus.finish(duration)
        cursor = end
    if reference.cycles != machine.host.cycle:
        raise AssertionError("projected CPU/reference completion clocks differ")
    return cursor


def same(left, right, left_heads, right_heads):
    for name in ("commits", "phase_tokens", "phase_writes", "phase_attempts", "mapper_fields"):
        if getattr(left, name) != getattr(right, name):
            raise AssertionError(f"projection changed canonical {name}")
    if left.host.snapshot() != right.host.snapshot():
        raise AssertionError("projected host state differs")
    if left.halt_io.snapshot() != right.halt_io.snapshot():
        raise AssertionError("projected HALT delivery state differs")
    a = recurrent_hash(left.backend, left_heads)
    if a != recurrent_hash(right.backend, right_heads):
        raise AssertionError("projected recurrent bits differ")
    return a


def run(source_path, packet_path, output):
    source_path, packet_path, output = map(Path, (source_path, packet_path, output))
    private_path(output / "proof.json")
    image, initial, memory, _ = workloads()["timer-frame"]
    source_weights, loading = measured(lambda: checkpoint.load(source_path))
    if (
        source_weights.machine.get("rom_size") != 1 << 20
        or source_weights.machine.get("mapper") != "mbc3"
        or tuple(map(tuple, source_weights.machine.get("pages", ()))) != core.dmg_pages()
    ):
        raise ValueError("projection proof requires the full 1 MiB MBC3 DMG bank")
    pixels, pixel_setup = measured(lambda: independent_pixels(image))

    def construct(weights):
        machine = native_machine(checkpoint.descriptor(weights), weights, image, initial, memory)
        machine.host.divider = 0
        enable(machine)
        return machine

    source, setup = measured(lambda: construct(source_weights))
    reference = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(
        image, "mbc3", dmg_io=True, bus_start=source_weights.machine.get("bus_start", False)
    )
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in source.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    cursor = len(source.input_trace)
    (_, spans), prefix_time = measured(lambda: advance(source, 500))
    cursor = check(source, reference, cursor, spans)
    saved = source.snapshot()
    if saved["decoder"] or saved["pending_events"] is not None or saved["read_elapsed"]:
        raise AssertionError("test projection requires a complete host instruction boundary")
    (target_weights, target, projection), projecting = measured(
        lambda: project(source_weights, saved["cpu"])
    )
    machine, target_setup = measured(lambda: construct(target_weights))
    saved["cpu"] = target.snapshot()
    machine.restore(saved)
    del target
    saved = None
    source_heads, target_heads = layout(source_weights), layout(target_weights)
    same(source, machine, source_heads, target_heads)
    other_reference = copy.deepcopy(reference)
    other_cursor = cursor
    starts = {"source": source.backend.position, "packet": machine.backend.position}
    (_, spans), source_time = measured(lambda: advance(source))
    cursor = check(source, reference, cursor, spans)
    (_, spans), target_time = measured(lambda: advance(machine))
    other_cursor = check(machine, other_reference, other_cursor, spans)
    shared = same(source, machine, source_heads, target_heads)
    if source.host.last_frame != pixels or machine.host.last_frame != pixels:
        raise AssertionError("projected full frame differs from independent C/formula")
    if source.halt_io.pending or machine.halt_io.pending:
        raise AssertionError("frame comparison did not reach synchronized wake delivery")
    at_frame = {
        "checked_records": len(machine.commits),
        "t_cycles": machine.host.cycle,
        "frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "shared_recurrent_sha256": shared,
        "source_logical_forwards": source.backend.position - starts["source"],
        "packet_logical_forwards": machine.backend.position - starts["packet"],
    }
    output.mkdir(parents=True, exist_ok=True)
    snapshot_path = output / "projected-frame.safetensors"
    checkpoint.save_snapshot(machine.snapshot(), snapshot_path)
    # Load an independently saved canonical packet bank, not the in-memory
    # coefficients returned by project(), for the fresh continuation.
    disk_weights = checkpoint.load(packet_path)
    fresh = construct(disk_weights)
    if fresh.backend.model_hash != projection["target_model_hash"]:
        raise AssertionError("fresh packet bank differs from the derived destination")
    fresh.restore(checkpoint.load_snapshot(snapshot_path))
    for current, ref, offset in (
        (source, reference, cursor),
        (fresh, other_reference, other_cursor),
    ):
        _, spans = advance(current, 8)
        check(current, ref, offset, spans)
    final_shared = same(source, fresh, source_heads, target_heads)
    names = (
        "packet_state.py",
        "packet_state_proof.py",
        "core.py",
        "sparse_weights.py",
        "current_sample_weights.py",
        "native_backend.py",
        "tensor_kernel.c",
        "feedback.py",
        "native_runtime.py",
        "forward_tape.py",
        "feedback_tape.py",
        "machine.py",
        "peripherals.py",
        "halt_io.py",
        "halt_tima.py",
        "checkpoint.py",
        "core_validate.py",
        "reference.py",
        "phase_reference.py",
        "frameproof.py",
        "halt_tima_benchmark.py",
        "feedback_tape_benchmark.py",
        "trace_hash.py",
    )
    report = {
        "format": "qwengameboy.packet-state-homebrew-proof.v1",
        "projection": projection,
        "prefix_records": 500,
        "fresh_disk_tail_records": 8,
        "rom_sha256": hashlib.sha256(image).hexdigest(),
        "source_sha256": {
            name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in names
        },
        "at_frame": at_frame,
        "final_checked_records": len(fresh.commits),
        "final_t_cycles": fresh.host.cycle,
        "final_recurrent_sha256": final_shared,
        "checked_trace_sha256": cpu_trace(fresh.commits)[0],
        "phase_sha256": phase_trace(fresh.phase_tokens),
        "all_cpu_access_phase_host_and_halt_delivery_equal": True,
        "all_recurrent_bits_equal_at_projection_frame_and_fresh_tail": True,
        "all_23040_pixels_equal_independent_c_and_formula": True,
        "weights_loading": loading,
        "source_setup": setup,
        "pixel_setup": pixel_setup,
        "prefix_execution": prefix_time,
        "projection_setup": projecting,
        "packet_setup": target_setup,
        "source_execution": source_time,
        "packet_execution": target_time,
        "timing_scope": "functional contended local proof; no isolated speedup or game-FPS claim; checks outside execution timing",
        "production_machine_or_controller_migration": False,
        "historical_trace_attribution_changed": False,
        "host_ppu": "disclosed external original-homebrew renderer",
    }
    write_private(output / "proof.json", (json.dumps(report, indent=2) + "\n").encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--private-output", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    report = run(args.source, args.packet, args.private_output)
    print(json.dumps({"at_frame": report["at_frame"], "fresh_tail": 8}), flush=True)


if __name__ == "__main__":
    main()
