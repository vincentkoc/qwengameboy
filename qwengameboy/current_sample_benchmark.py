"""Matched full-memory four/one-tap weights; independent checks outside timing."""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
from pathlib import Path

import numpy as np
import torch

from . import checkpoint, core
from .bootstate import private_path
from .current_sample_weights import compact
from .feedback_benchmark import measured, one
from .feedback_tape_benchmark import independent_pixels, workloads
from .native_backend import library
from .reference_play import write_private


def projected_numeric_hash(executor):
    """Compare the newest sample, all recurrence and generated buffers exactly."""
    digest = hashlib.sha256()
    for state in executor.state:
        digest.update(state["history"][:, -1:].tobytes())
        for index in sorted(state["recurrent"]):
            digest.update(state["recurrent"][index].tobytes())
    for name in ("feedback_pending", "feedback_trace"):
        value = getattr(executor, name, None)
        if value is not None:
            digest.update(value.tobytes())
    return digest.hexdigest()


def run(cpu_path, repeat, contention):
    if type(repeat) is not int or not 2 <= repeat <= 8:
        raise ValueError("repeat must be in 2..8")
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("explicit contention declaration required")
    cpu_path = Path(cpu_path)
    with cpu_path.open("rb") as source:
        coefficient_hash = hashlib.file_digest(source, "sha256").hexdigest()
    original, loading = measured(lambda: checkpoint.load(cpu_path))
    compiled = checkpoint.descriptor(original)
    tables = original.machine
    if (
        tuple(map(tuple, tables.get("pages", ()))) != core.dmg_pages()
        or tables.get("rom_size") != 1 << 20
        or tables.get("mapper") != "mbc3"
        or not all(tables.get(k) for k in (
            "bus_control", "timed_reads", "timed_fetches", "timed_writes", "dmg_io"
        ))
    ):
        raise ValueError("comparison requires full DMG memory, 1 MiB MBC3 and phased I/O")
    reduced, transformation = measured(lambda: compact(original))
    vector = tables.get("feedback_command") is not None
    sources = [Path(__file__), *[
        Path(__file__).with_name(name) for name in (
            "current_sample_weights.py", "feedback_benchmark.py", "feedback_tape_benchmark.py",
            "benchmark.py", "feedback.py", "native_backend.py", "tensor_kernel.c", "core.py",
            "machine.py", "peripherals.py", "sparse_weights.py", "numpy_backend.py",
            "phase_reference.py", "core_validate.py", "frameproof.py", "checkpoint.py",
            "trace_hash.py",
        )
    ], *[
        Path(__file__).resolve().parents[1] / "tests/oracles" / name
        for name in ("peanut_frame.c", "peanut_gb.h")
    ]]
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    cases = workloads()
    pixels = independent_pixels(cases["striped-frame"][0])
    _, native_setup = measured(library)
    expected, runs, model_hashes = {}, [], {}
    load_before = list(os.getloadavg())
    variants = {"four-tap": original, "one-tap": reduced}
    for trial in range(repeat):
        order = ("four-tap", "one-tap") if trial % 2 == 0 else ("one-tap", "four-tap")
        for variant in order:
            for name, (image, options) in cases.items():
                report, machine = one(compiled, variants[variant], image, vector, **options)
                projected = projected_numeric_hash(machine.backend)
                identity = (
                    machine.commits, machine.phase_tokens, machine.input_trace,
                    machine.host.snapshot(), projected, report["total_position"],
                )
                if name not in expected:
                    expected[name] = identity
                elif identity != expected[name]:
                    raise AssertionError(f"{name}: trace/input/host/projected-state mismatch")
                if name == "striped-frame" and machine.host.last_frame != pixels:
                    raise AssertionError("actual emitted frame differs from C/formula pixels")
                model_hash = machine.backend.model_hash
                if model_hashes.setdefault(variant, model_hash) != model_hash:
                    raise AssertionError("coefficient identity changed between workloads")
                runs.append({
                    "trial": trial, "variant": variant, "workload": name,
                    "projected_numeric_state_sha256": projected, **report,
                })
                print(json.dumps({
                    "trial": trial, "variant": variant, "workload": name,
                    "steady": report["steady"], "instructions": report["instructions"],
                }), flush=True)
                del machine
                gc.collect()
    if source_hashes != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise ValueError("benchmark implementation changed during measurement")
    with cpu_path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != coefficient_hash:
            raise ValueError("source coefficient checkpoint changed during measurement")
    means = {
        name: {variant: {metric: sum(
            r["steady"][metric] for r in runs
            if r["workload"] == name and r["variant"] == variant
        ) / repeat for metric in ("wall_seconds", "cpu_seconds")} for variant in variants}
        for name in cases
    }
    return {
        "format": "qwengameboy.current-sample-weight-comparison.v1",
        "succeeded": True, "source_sha256": source_hashes,
        "source_coefficient_sha256": coefficient_hash, "model_hashes": model_hashes,
        "protocol": "phase-vector" if tables.get("phase_feedback") else (
            "field-vector" if vector else "field-token"
        ),
        "workloads": {name: {
            "rom_sha256": hashlib.sha256(image).hexdigest(), **options
        } for name, (image, options) in cases.items()},
        "setup": {"weights_load": loading, "transform_weights": transformation,
                  "native_compile_load": native_setup},
        "runs": runs, "means": means,
        "checks": {
            "all_cpu_retirements_and_access_clocks_independently_checked": True,
            "all_canonical_traces_inputs_host_positions_equal": True,
            "all_newest_history_recurrent_and_generated_buffer_bits_equal": True,
            "all_23040_pixels_equal_independent_c_and_coordinate_formula": True,
            "all_other_coefficients_retained": True,
        },
        "full_frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "contention": contention,
        "host": {"system": platform.system(), "machine": platform.machine(),
                 "logical_cpus": os.cpu_count(), "python": platform.python_version(),
                 "numpy": np.__version__, "torch": torch.__version__,
                 "torch_cpu_capability": torch.backends.cpu.get_cpu_capability(),
                 "gpu_count": torch.cuda.device_count(),
                 "load_average_before": load_before, "load_average_after": list(os.getloadavg())},
        "peak_rss_platform_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "rss_scope": "cumulative high-water mark, both coefficient variants; not a residency comparison",
        "boundary": "same full-memory original homebrew and native arithmetic, width four vs one; "
                    "no opcode interpreter or numeric instruction replay; disclosed host peripherals; "
                    "load/transform/library and per-machine ROM/seed setup separate; scalar CPU/access "
                    "and independent C/formula pixels outside execution timing; no language or game-FPS claim",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=Path, required=True)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--contention", required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    args = parser.parse_args()
    report_path = private_path(args.private_report)
    if report_path.resolve() == args.cpu.resolve():
        parser.error("report must not replace coefficient checkpoint")
    report = run(args.cpu, args.repeat, args.contention)
    write_private(report_path, (json.dumps(report, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
