"""Same full-memory workloads, isolated setup/seed/inference, exact trace hashes."""

import argparse
import hashlib
import json
import time

from . import core, rom
from .capacity import boundary_rom
from .core_validate import compare, oracle
from .numpy_backend import Executor
from .sparse_weights import emit


def workloads():
    return {
        "boundary17": boundary_rom(),
        "store5": bytes([0x3E, 42, 0xEA, 0, 0xC0, 0xAF, 0xFA, 0, 0xC0, 0x10, 0]).ljust(
            0x100000, b"\0"
        ),
    }


def measure(executor, compiled, data, *, profile=False):
    start = time.perf_counter()
    cpu_start = time.process_time()
    executor.reset()
    rom.initialize(executor, compiled, data)
    reset_rom = time.perf_counter() - start
    reset_cpu = time.process_time() - cpu_start
    start = time.perf_counter()
    cpu_start = time.process_time()
    for t in core.seed(b""):
        executor.forward(t)
    seed_seconds = time.perf_counter() - start
    seed_cpu = time.process_time() - cpu_start
    if profile:
        executor.profile_start()
    start = time.perf_counter()
    cpu_start = time.process_time()
    tokens = []
    for _ in range(2000):
        t = executor.next_token
        tokens.append(t)
        if t in (1, 2):
            break
        executor.forward(t)
    else:
        raise AssertionError("benchmark budget exceeded")
    seconds = time.perf_counter() - start
    cpu_seconds = time.process_time() - cpu_start
    profile_result = executor.profile_stop() if profile else None
    reference = oracle(data, mapper="mbc3")
    count = compare(tokens, reference)
    report = {
        "reset_rom_seconds": reset_rom,
        "reset_rom_cpu_seconds": reset_cpu,
        "seed_seconds": seed_seconds,
        "seed_cpu_seconds": seed_cpu,
        "steady_seconds": seconds,
        "steady_cpu_seconds": cpu_seconds,
        "instructions": count,
        "tokens": len(tokens),
        "t_cycles": reference.cycles,
        "tokens_per_second": len(tokens) / seconds,
        "trace_sha256": hashlib.sha256(
            b"".join(t.to_bytes(2, "little") for t in tokens)
        ).hexdigest(),
    }
    if profile:
        report["profile"] = profile_result
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", choices=["numpy", "native"], default="numpy")
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--profile", action="store_true", help="profile native steady-state forwards")
    args = p.parse_args()
    if args.profile and args.backend != "native":
        p.error("profiling requires the native backend")
    start = time.perf_counter()
    compiled = core.compile_core(core.dmg_pages(), 0x100000, "mbc3", True)
    compile_seconds = time.perf_counter() - start
    start = time.perf_counter()
    weights = emit(compiled)
    emit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    if args.backend == "native":
        from .native_backend import NativeExecutor

        executor = NativeExecutor(weights)
    else:
        executor = Executor(weights)
    setup = time.perf_counter() - start
    result = {
        "backend": args.backend,
        "compile_seconds": compile_seconds,
        "emit_seconds": emit_seconds,
        "executor_setup_seconds": setup,
        "runs": {},
    }
    for name, data in workloads().items():
        result["runs"][name] = [
            measure(executor, compiled, data, profile=args.profile) for _ in range(args.repeat)
        ]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
