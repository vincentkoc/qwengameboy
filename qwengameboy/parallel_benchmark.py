"""Matched paired homebrew: isolated CPU commits, checks outside execution timing."""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
from pathlib import Path

import torch

from . import checkpoint, core
from .async_link import PhasedLinkedMachines
from .bootstate import private_path
from .core_validate import compare, oracle
from .feedback_benchmark import measured, numeric_hash
from .feedback_tape_benchmark import independent_pixels, workloads
from .native_backend import library
from .native_runtime import native_machine
from .parallel_link import ParallelCommitMachines, ParallelPhaseMachines
from .phase_reference import PhaseBus
from .reference_play import write_private
from .trace_hash import cpu_trace, phase_trace


def one(weights, images, *, parallel, records=None, frames=None, phase_parallel=False):
    if len(images) != 2 or type(parallel) is not bool:
        raise ValueError("two original images and explicit boolean dispatch required")
    if (records is None) == (frames is None) or any(
        type(n) is not int or n <= 0 for n in (records, frames) if n is not None
    ):
        raise ValueError("choose a positive completed-record or frame target")
    if type(phase_parallel) is not bool or phase_parallel and not parallel:
        raise ValueError("phase parallelism requires parallel dispatch")
    compiled = checkpoint.descriptor(weights)

    def construct():
        machines = [native_machine(compiled, weights, image) for image in images]
        cls = (
            (ParallelPhaseMachines if phase_parallel else ParallelCommitMachines)
            if parallel
            else PhasedLinkedMachines
        )
        return machines, cls(*machines)

    (machines, scheduler), setup = measured(construct)
    initial_inputs = [m.input_trace.copy() for m in machines]
    positions = [m.backend.position for m in machines]
    spans, checked = [], [0, 0]

    def execute():
        for _ in range(records or 32768):
            completed = scheduler.step()
            if not completed:
                raise AssertionError("homebrew stopped before the requested target")
            for i, fields, _ in completed:
                m = machines[i]
                spans.append(
                    (i, len(m.commits) - 1, len(m.input_trace), m.host.cycle, fields[core.CYCLES])
                )
                checked[i] += 1
            if (
                records
                and sum(checked) >= records
                or frames
                and all(m.host.completed_frames >= frames for m in machines)
            ):
                return
        raise AssertionError("paired homebrew frame record budget exceeded")

    try:
        _, steady = measured(execute)
    finally:
        if parallel:
            scheduler.close()

    def independent_check():
        refs, cursors = [], [0, 0]
        for m, image, events in zip(machines, images, initial_inputs, strict=True):
            ref = oracle(image, mapper=compiled.tables.get("mapper", "none"), dmg_io=True)
            old = ref.bus
            ref.bus = PhaseBus(
                old.rom,
                compiled.tables.get("mapper", "none"),
                dmg_io=True,
                bus_start=bool(compiled.tables.get("bus_start")),
            )
            ref.bus.ram, ref.bus.eram = old.ram, old.eram
            for event, _ in events:
                if event.address >= 0:
                    ref.bus.ram[event.address] = event.value
            refs.append(ref)
        for i, row, cursor, cycle, duration in spans:
            m, ref = machines[i], refs[i]
            ref.bus.begin(m.input_trace[cursors[i] : cursor], ref.cycles)
            if compare(m.commits[row], ref) != 1:
                raise AssertionError("independent retirement mismatch")
            ref.bus.finish(duration)
            if ref.cycles != cycle:
                raise AssertionError("independent completion clock mismatch")
            cursors[i] = cursor

    _, checking = measured(independent_check)
    identity = (
        [
            (
                m.commits,
                m.phase_tokens,
                m.input_trace,
                m.host.snapshot(),
                numeric_hash(m.backend),
                m.backend.position,
                m.backend.next_token,
            )
            for m in machines
        ],
        scheduler.states,
        scheduler.link.edges,
    )
    report = {
        "parallel": parallel,
        "phase_parallel": phase_parallel,
        "model_hash": machines[0].backend.model_hash,
        "setup_construct_rom_seed": setup,
        "steady": steady,
        "independent_check": checking,
        "checked_records": checked,
        "generated_records": [len(m.commits) for m in machines],
        "physical_forwards": [m.backend.position - p for m, p in zip(machines, positions)],
        "t_cycles": machines[0].host.cycle,
        "completed_frames": [m.host.completed_frames for m in machines],
        "parallel_commit_batches": getattr(scheduler, "parallel_commits", 0),
        "parallel_phase_batches": getattr(scheduler, "parallel_phases", 0),
        "cpu_trace_sha256": [cpu_trace(m.commits, n)[0] for m, n in zip(machines, checked)],
        "phase_trace_sha256": [phase_trace(m.phase_tokens) for m in machines],
        "numeric_state_sha256": [numeric_hash(m.backend) for m in machines],
    }
    return report, identity, [m.host.last_frame for m in machines]


def run(cpu, repeat, contention, *, phase_parallel=False):
    if type(repeat) is not int or not 2 <= repeat <= 4:
        raise ValueError("repeat must be in 2..4")
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("explicit contention declaration required")
    cpu = Path(cpu)

    def coefficient_hash():
        with cpu.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    original_hash = coefficient_hash()
    weights, loading = measured(lambda: checkpoint.load(cpu))
    t = weights.machine
    if (
        tuple(map(tuple, t.get("pages", ()))) != core.dmg_pages()
        or t.get("rom_size") != 1 << 20
        or t.get("mapper") != "mbc3"
        or not all(
            t.get(k)
            for k in ("bus_control", "timed_reads", "timed_fetches", "timed_writes", "dmg_io")
        )
    ):
        raise ValueError("comparison requires full DMG memory, 1 MiB MBC3 and phased I/O")
    sources = [
        Path(__file__),
        *[
            Path(__file__).with_name(n)
            for n in (
                "async_link.py",
                "parallel_link.py",
                "native_runtime.py",
                "native_backend.py",
                "tensor_kernel.c",
                "feedback.py",
                "feedback_benchmark.py",
                "feedback_tape_benchmark.py",
                "core.py",
                "machine.py",
                "peripherals.py",
                "phase_reference.py",
                "core_validate.py",
                "frameproof.py",
                "checkpoint.py",
                "sparse_weights.py",
                "numpy_backend.py",
                "trace_hash.py",
            )
        ],
        *[
            Path(__file__).resolve().parents[1] / "tests/oracles" / n
            for n in ("peanut_frame.c", "peanut_gb.h")
        ],
    ]

    def source_hashes():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}

    hashes = source_hashes()
    _, native_setup = measured(library)
    cases = workloads()
    image = cases["striped-frame"][0]
    pixels = independent_pixels(image)
    cases = {
        "branch1024": (cases["branch512"][0], {"records": 1024}),
        "paired-striped-frame": (image, {"frames": 1}),
    }
    expected, runs = {}, []
    load_before = list(os.getloadavg())
    for trial in range(repeat):
        for parallel in (False, True) if trial % 2 == 0 else (True, False):
            for name, (image, bounds) in cases.items():
                report, identity, frames = one(
                    weights,
                    [image, image],
                    parallel=parallel,
                    phase_parallel=phase_parallel and parallel,
                    **bounds,
                )
                if name not in expected:
                    expected[name] = identity
                elif identity != expected[name]:
                    raise AssertionError("serial/parallel canonical or numeric state differs")
                if bounds.get("frames") and frames != [pixels, pixels]:
                    raise AssertionError("actual paired frames differ from independent C/formula")
                runs.append({"trial": trial, "workload": name, **report})
                print(
                    json.dumps(
                        {
                            "trial": trial,
                            "workload": name,
                            "parallel": parallel,
                            "steady": report["steady"],
                        }
                    ),
                    flush=True,
                )
                del identity
                gc.collect()
    if hashes != source_hashes() or original_hash != coefficient_hash():
        raise ValueError("benchmark sources or coefficients changed during comparison")
    means = {
        name: {
            str(parallel): {
                metric: sum(
                    r["steady"][metric]
                    for r in runs
                    if r["workload"] == name and r["parallel"] is parallel
                )
                / repeat
                for metric in ("wall_seconds", "cpu_seconds")
            }
            for parallel in (False, True)
        }
        for name in cases
    }
    return {
        "format": "qwengameboy.paired-parallel-comparison.v1",
        "phase_parallel": phase_parallel,
        "succeeded": True,
        "source_sha256": hashes,
        "coefficient_sha256": original_hash,
        "protocol": "phase-vector"
        if t.get("phase_feedback")
        else ("field-vector" if t.get("feedback_command") else "field-token"),
        "convolution_width": weights.config["linear_conv_kernel_dim"],
        "setup": {"weights_load": loading, "native_compile_load": native_setup},
        "workloads": {
            name: {"rom_sha256": hashlib.sha256(image).hexdigest(), **bounds}
            for name, (image, bounds) in cases.items()
        },
        "runs": runs,
        "means": means,
        "contention": contention,
        "checks": {
            "all_completed_cpu_and_access_records_independent": True,
            "canonical_inputs_host_positions_full_numeric_exact": True,
            "both_full_frames_equal_independent_c_and_formula": True,
        },
        "full_frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "host": {
            "system": platform.system(),
            "machine": platform.machine(),
            "logical_cpus": os.cpu_count(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cpu_capability": torch.backends.cpu.get_cpu_capability(),
            "gpu_count": torch.cuda.device_count(),
            "load_average_before": load_before,
            "load_average_after": list(os.getloadavg()),
        },
        "peak_rss_platform_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "boundary": "same full-memory original homebrew and exact native CPU arithmetic; "
        "serial vs two isolated arithmetic workers (phase commands if requested); "
        "no numeric replay, learned layers "
        "or host opcode interpreter; host PPU/timer/DMA/cable disclosed; setup "
        "and independent CPU/access/C/formula checks outside execution timing; "
        "worker shutdown outside timing; no commercial FPS or trade claim",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cpu", type=Path, required=True)
    p.add_argument("--repeat", type=int, default=2)
    p.add_argument("--parallel-phases", action="store_true")
    p.add_argument("--contention", required=True)
    p.add_argument("--private-report", type=Path, required=True)
    args = p.parse_args()
    target = private_path(args.private_report)
    if target.exists() or target.resolve() == args.cpu.resolve():
        p.error("choose a fresh private report distinct from the coefficient source")
    torch.set_num_threads(1)
    result = run(args.cpu, args.repeat, args.contention, phase_parallel=args.parallel_phases)
    write_private(target, (json.dumps(result, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
