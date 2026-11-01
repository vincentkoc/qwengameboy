"""Matched full-memory serialized/packet phase runs; checks outside timing."""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
from pathlib import Path

from . import checkpoint, core
from .bootstate import private_path
from .feedback_benchmark import measured, one
from .feedback_tape_benchmark import independent_pixels, workloads
from .native_backend import library
from .sparse_weights import emit


def run(repeat, contention, checkpoint_directory=None):
    if type(repeat) is not int or not 2 <= repeat <= 8:
        raise ValueError("repeat must be in 2..8")
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("explicit contention declaration required")
    if checkpoint_directory is not None:
        checkpoint_directory = private_path(checkpoint_directory)
        checkpoint_directory.mkdir(parents=True, exist_ok=True)
        if any((checkpoint_directory / f"cpu-{name}.safetensors").exists()
               for name in ("field", "packet")):
            raise ValueError("choose a fresh checkpoint directory")
    root = Path(__file__).resolve().parents[1]
    sources = [
        Path(__file__),
        *[Path(__file__).with_name(name) for name in (
            "feedback_benchmark.py", "feedback_tape_benchmark.py", "feedback.py",
            "native_backend.py", "tensor_kernel.c", "core.py", "machine.py",
            "peripherals.py", "sparse_weights.py", "phase_reference.py",
            "core_validate.py", "frameproof.py", "benchmark.py", "checkpoint.py", "safe_file.py",
        )],
        *[root / "tests/oracles" / name for name in ("peanut_frame.c", "peanut_gb.h")],
    ]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    cases = workloads()
    pixels = independent_pixels(cases["striped-frame"][0])
    _, native = measured(library)
    variants, setup = {}, {}
    for name, packet in (("field", False), ("packet", True)):
        compiled, compilation = measured(lambda packet=packet: core.compile_core(
            core.dmg_pages(), 1 << 20, "mbc3", True, bus_control=True,
            timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True,
            feedback=True, phase_feedback=packet,
        ))
        weights, emission = measured(lambda compiled=compiled: emit(compiled))
        variants[name] = compiled, weights
        setup[name] = {"compile": compilation, "emit": emission, "capacity": weights.capacity()}
        if checkpoint_directory is not None:
            path = checkpoint_directory / f"cpu-{name}.safetensors"
            _, saving = measured(lambda weights=weights, path=path: checkpoint.save(weights, path))
            with path.open("rb") as source:
                saved_hash = hashlib.file_digest(source, "sha256").hexdigest()
            setup[name].update(checkpoint_save=saving, checkpoint_sha256=saved_hash,
                               checkpoint_bytes=path.stat().st_size)
    expected, repeated, runs, model_hashes = {}, {}, [], {}
    for trial in range(repeat):
        for variant in ("field", "packet") if trial % 2 == 0 else ("packet", "field"):
            for name, (image, options) in cases.items():
                report, machine = one(*variants[variant], image, True, **options)
                model_hash = machine.backend.model_hash
                if model_hashes.setdefault(variant, model_hash) != model_hash:
                    raise AssertionError("emitted model changed within a variant")
                canonical = (
                    machine.commits, machine.phase_tokens, machine.input_trace,
                    machine.host.snapshot(),
                )
                if expected.setdefault(name, canonical) != canonical:
                    raise AssertionError(f"{name}: canonical CPU/phase/input/host mismatch")
                # Different emitted circuits have different recurrent layouts and
                # positions. Numeric equality is required only within a variant.
                identity = {k: v for k, v in report.items() if k not in (
                    "setup_including_construct_rom_seed", "steady",
                )}
                if repeated.setdefault((variant, name), identity) != identity:
                    raise AssertionError(f"{variant}/{name}: repeated numeric state mismatch")
                if name == "striped-frame" and machine.host.last_frame != pixels:
                    raise AssertionError("actual emitted frame disagrees with independent pixels")
                runs.append({"trial": trial, "variant": variant, "workload": name, **report})
                print(json.dumps({"trial": trial, "variant": variant, "workload": name,
                                  "steady": report["steady"],
                                  "physical_forwards": report["physical_forwards"]}), flush=True)
                del machine
                gc.collect()
    for trial in range(repeat):
        for name in cases:
            pair = {r["variant"]: r for r in runs
                    if r["trial"] == trial and r["workload"] == name}
            if (pair["field"]["physical_forwards"] - pair["packet"]["physical_forwards"]
                    != 4 * pair["field"]["instructions"]):
                raise AssertionError("phase-packet forward reduction disagrees with retirement count")
    if hashes != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise ValueError("benchmark implementation changed during measurement")
    return {
        "format": "qwengameboy.phase-feedback-benchmark.v1",
        "source_sha256": hashes, "exact_model_hashes": model_hashes,
        "workloads": {name: {"rom_sha256": hashlib.sha256(image).hexdigest(), **options}
                      for name, (image, options) in cases.items()},
        "platform": platform.system() + " " + platform.machine(),
        "logical_cpus": os.cpu_count(), "contention": contention,
        "device_dtype": "CPU; exact bf16 boundaries and fp32 recurrence/history",
        "native_compile_load": native, "setup": setup, "runs": runs,
        "canonical_cpu_phase_inputs_host_equal": True,
        "same_variant_numeric_state_and_positions_equal": True,
        "cross_variant_numeric_comparison": "not applicable: distinct circuit layouts",
        "full_frame_pixels": len(pixels),
        "full_frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "peak_rss_platform_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "rss_scope": "cumulative process high-water mark; no variant residency comparison",
        "timing": "CPU/access and C pixel checks outside timing; setup separate; alternating pairs; no replay, language bank or game-FPS claim",
        "frame_lineage": "original striped draw guest with final recursive CALL replaced by NOP/JR; identical ROM in both variants; disclosed legacy host PPU",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--contention", required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    parser.add_argument("--private-checkpoints", type=Path)
    args = parser.parse_args()
    private_path(args.private_report)
    report = run(args.repeat, args.contention, args.private_checkpoints)
    with open(args.private_report, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as output:
        json.dump(report, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
