"""Matched full-memory physical/replayed vectors; independent checks after timing."""

import argparse
import ctypes
import gc
import hashlib
import json
import os
import platform
import resource
import subprocess
import tempfile
from pathlib import Path

from . import core
from .benchmark import workloads as controls
from .bootstate import private_path
from .feedback_benchmark import measured, one
from .frameproof import expected_frame, program
from .native_backend import library
from .sparse_weights import emit


def workloads():
    original = program()
    if original[-3] != 0xCD:
        raise ValueError("original draw guest's final CALL has changed")
    frame = (original[:-3] + b"\0\x18\xfd").ljust(1 << 20, b"\0")
    result = {name: (image, {}) for name, image in controls().items()}
    result.update({
        "branch512": (b"\0\x18\xfd".ljust(1 << 20, b"\0"), {"records": 512}),
        "halt512": (b"\x76".ljust(1 << 20, b"\0"), {"records": 512}),
        "striped-frame": (frame, {"frames": 1}),
    })
    return result


def independent_pixels(image):
    source = Path(__file__).resolve().parents[1] / "tests/oracles/peanut_frame.c"
    with tempfile.TemporaryDirectory(prefix="qgb-frame-check-") as scratch:
        target = Path(scratch) / "frame.so"
        subprocess.run(
            ["cc", "-O2", "-shared", "-fPIC", "-DQGB_FRAME_STEPS=30000",
             str(source), "-o", str(target)], check=True, capture_output=True,
        )
        render = ctypes.CDLL(str(target)).render_original
        render.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        pixels = (ctypes.c_uint8 * (160 * 144))()
        if render(image[:32768], pixels):
            raise AssertionError("independent original frame budget exceeded")
        pixels = bytes(pixels)
        if pixels != expected_frame():
            raise AssertionError("independent frame disagrees with the original coordinate formula")
        return pixels


def run(repeat, contention):
    if type(repeat) is not int or not 2 <= repeat <= 8:
        raise ValueError("repeat must be in 2..8")
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("explicit contention declaration required")
    sources = [
        Path(__file__), *[
            Path(__file__).with_name(name) for name in (
                "feedback_benchmark.py", "feedback.py", "feedback_tape.py", "forward_tape.py",
                "native_backend.py", "tensor_kernel.c", "core.py", "machine.py", "peripherals.py",
                "sparse_weights.py", "phase_reference.py", "core_validate.py", "frameproof.py",
            )
        ], *[
            Path(__file__).resolve().parents[1] / "tests/oracles" / name
            for name in ("peanut_frame.c", "peanut_gb.h")
        ],
    ]
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    cases = workloads()
    pixels = independent_pixels(cases["striped-frame"][0])
    _, native_setup = measured(library)
    compiled, compilation = measured(lambda: core.compile_core(
        core.dmg_pages(), 1 << 20, "mbc3", True, bus_control=True, timed_reads=True,
        timed_fetches=True, timed_writes=True, dmg_io=True, feedback=True,
    ))
    weights, emission = measured(lambda: emit(compiled))
    expected, runs, model_hash = {}, [], None
    for trial in range(repeat):
        for replay in (False, True) if trial % 2 == 0 else (True, False):
            for name, (image, options) in cases.items():
                report, machine = one(compiled, weights, image, True, replay=replay, **options)
                if model_hash is None:
                    model_hash = machine.backend.model_hash
                elif model_hash != machine.backend.model_hash:
                    raise AssertionError("exact emitted model changed across runs")
                identity = (
                    machine.commits, machine.phase_tokens, machine.input_trace,
                    machine.host.snapshot(), report["numeric_state_sha256"],
                    report["total_position"],
                )
                if name not in expected:
                    expected[name] = identity
                elif identity != expected[name]:
                    raise AssertionError(f"{name}: numeric/trace/input/host/position mismatch")
                if name == "striped-frame" and machine.host.last_frame != pixels:
                    raise AssertionError("actual emitted frame disagrees with independent pixels")
                runs.append({"trial": trial, "workload": name, "replay": replay, **report})
                print(json.dumps({"trial": trial, "workload": name, "replay": replay,
                                  "steady": report["steady"],
                                  "physical_forwards": report["physical_forwards"]}), flush=True)
                del machine
                gc.collect()
    if source_hashes != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise ValueError("benchmark implementation changed during measurement")
    return {
        "format": "qwengameboy.vector-literal-replay-benchmark.v1",
        "source_sha256": source_hashes,
        "exact_model_hash": model_hash,
        "workloads": {
            name: {"rom_sha256": hashlib.sha256(image).hexdigest(), **options}
            for name, (image, options) in cases.items()
        },
        "platform": platform.system() + " " + platform.machine(),
        "logical_cpus": os.cpu_count(), "contention": contention,
        "device_dtype": "CPU; exact bf16 boundaries and fp32 recurrence/history",
        "native_compile_load": native_setup, "compile": compilation, "emit": emission,
        "capacity": weights.capacity(), "runs": runs,
        "all_numeric_traces_inputs_host_and_positions_equal": True,
        "full_frame_pixels": len(pixels),
        "full_frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "peak_rss_platform_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "rss_scope": "cumulative process high-water mark; no variant residency comparison",
        "timing": "fresh execution includes drawing/qualification; CPU/access and C pixel checks outside timing; setup separate; ABBA order; no language bank or game-FPS claim",
        "frame_lineage": "original striped draw guest with final recursive CALL replaced by NOP/JR; identical ROM in both variants; disclosed legacy host PPU",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--contention", required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    args = parser.parse_args()
    private_path(args.private_report)
    report = run(args.repeat, args.contention)
    with open(args.private_report, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as output:
        json.dump(report, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
