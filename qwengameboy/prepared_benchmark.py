"""Paired actual full-memory execution from one private, declared initial condition."""

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

from . import checkpoint, core
from .bootproof import verified_input
from .bootstate import private_path
from .core_validate import compare
from .idle_cache import same_state
from .periodic_cache import PeriodicCache
from .prepared import create
from .reference_play import write_private


def run(weights, data, source, instructions=256, repeat=2, warmup=32):
    if (
        any(type(n) is not int or n < 1 for n in (instructions, repeat))
        or type(warmup) is not int
        or warmup < 0
    ):
        raise ValueError("positive measurement/repeat counts and nonnegative warmup required")
    compiled = checkpoint.descriptor(weights)
    rows, expected = [], None
    for trial in range(repeat):
        for mode in (False, True) if trial % 2 == 0 else (True, False):
            start = time.perf_counter()
            machine, reference = create(compiled, weights, data, source)
            setup = time.perf_counter() - start
            timings = []
            cache = None
            for count in (warmup, instructions):
                start = time.perf_counter()
                for _ in range(count):
                    offset, cycle = len(machine.input_trace), machine.host.cycle
                    fields, _ = cache.step() if cache is not None else machine.instruction()
                    reference.bus.begin(machine.input_trace[offset:], cycle)
                    compare(machine.commits[-1], reference)
                    reference.bus.finish(fields[core.CYCLES])
                    if fields[core.STATUS] & 8:
                        raise ValueError("guest stopped before completing paired measurement")
                timings.append(time.perf_counter() - start)
                # Both variants warm up physically. Proof qualification is part
                # of the measured execution, so its cost is never hidden.
                if mode and cache is None:
                    cache = PeriodicCache(machine)
            trace = hashlib.sha256()
            for record in machine.commits:
                trace.update(b"".join(t.to_bytes(2, "little") for t in record))
            phases = hashlib.sha256()
            for cycle, token in machine.phase_tokens:
                phases.update(cycle.to_bytes(8, "little") + token.to_bytes(2, "little"))
            row = {
                "trial": trial,
                "loop_cache": mode,
                "setup_seconds": setup,
                "physical_warmup_instructions": warmup,
                "physical_warmup_seconds": timings[0],
                "measured_instructions": instructions,
                "execution_seconds": timings[1],
                "qualification_in_measured_execution": True,
                "total_instructions": len(machine.commits),
                "memoized_instructions": machine.memoized_instructions,
                "periodic_instructions": getattr(cache, "periodic_instructions", 0),
                "memoized_forward_tokens": machine.memoized_forwards,
                "actual_forward_tokens": machine.backend.position - machine.memoized_forwards,
                "t_cycles": machine.host.cycle,
                "trace_sha256": trace.hexdigest(),
                "phase_sha256": phases.hexdigest(),
            }
            if expected is None:
                expected = (
                    machine.backend.snapshot(),
                    machine.host.snapshot(),
                    machine.input_trace,
                )
            else:
                assert machine.backend.position == expected[0]["position"]
                assert same_state(expected[0], machine.backend)
                assert machine.host.snapshot() == expected[1] and machine.input_trace == expected[2]
                assert all(row[k] == rows[0][k] for k in ("trace_sha256", "phase_sha256"))
            rows.append(row)
            print(json.dumps(row), flush=True)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--private-start", type=Path, required=True)
    p.add_argument("--private-report", type=Path, required=True)
    p.add_argument("--instructions", type=int, default=256)
    p.add_argument("--repeat", type=int, default=2)
    p.add_argument("--warmup", type=int, default=32)
    args = p.parse_args()
    if args.instructions < 1 or args.repeat < 1 or args.warmup < 0:
        p.error("positive measurement/repeat counts and nonnegative warmup required")
    source_path, report_path = private_path(args.private_start), private_path(args.private_report)
    data = verified_input(args.manifest, args.name)
    source = checkpoint.load_snapshot(source_path)
    start = time.perf_counter()
    weights = checkpoint.load(args.checkpoint)
    report = {
        "format": "qwengameboy.prepared-benchmark.v1",
        "checkpoint_load_seconds": time.perf_counter() - start,
        "rom_sha256": hashlib.sha256(data).hexdigest(),
        "source_checkpoint": str(source_path),
        "source_checkpoint_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "execution_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "benchmark_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_reference_only": True,
        "scope": "same prepared program, physical warmup; proof qualification included in execution",
        "runs": run(weights, data, source, args.instructions, args.repeat, args.warmup),
    }
    write_private(report_path, (json.dumps(report, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
