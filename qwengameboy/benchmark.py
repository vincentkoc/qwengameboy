"""Same full-memory workloads, isolated setup/seed/inference, exact trace hashes."""

import argparse
import hashlib
import json
import time
from pathlib import Path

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


def compare_backends(compiled, weights, repeat):
    if type(repeat) is not int or repeat < 1:
        raise ValueError("repeat must be a positive integer")
    from .idle_cache import same_state
    from .native_backend import NativeExecutor

    executors, setup = {}, {}
    for name, backend in (("numpy", Executor), ("native", NativeExecutor)):
        start = time.perf_counter()
        executors[name] = backend(weights)
        setup[name] = time.perf_counter() - start
    expected, runs = {}, []
    programs = workloads()
    for trial in range(repeat):
        order = ("numpy", "native") if trial % 2 == 0 else ("native", "numpy")
        for name in order:
            executor = executors[name]
            for workload, data in programs.items():
                report = measure(executor, compiled, data)
                if workload not in expected:
                    expected[workload] = executor.snapshot(), report
                else:
                    state, first = expected[workload]
                    if not same_state(state, executor) or executor.position != state["position"]:
                        raise AssertionError("backend comparison differs in numeric state")
                    for key in ("trace_sha256", "instructions", "tokens", "t_cycles"):
                        if first[key] != report[key]:
                            raise AssertionError(f"backend comparison differs in {key}")
                runs.append({"trial": trial, "backend": name, "workload": workload, **report})
    return {
        "executor_setup_seconds": setup,
        "model_hash": executors["numpy"].model_hash,
        "kernel_sha256": hashlib.sha256(
            Path(__file__).with_name("tensor_kernel.c").read_bytes()
        ).hexdigest(),
        "benchmark_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "state_comparison": "all recurrent/convolution bits, next token, position and CPU trace",
        "all_states_and_traces_equal": True,
        "runs": runs,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", choices=["numpy", "native", "compare"], default="numpy")
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--profile", action="store_true", help="profile native steady-state forwards")
    args = p.parse_args()
    if args.repeat < 1:
        p.error("repeat must be positive")
    if args.profile and args.backend != "native":
        p.error("profiling requires the native backend")
    start = time.perf_counter()
    compiled = core.compile_core(core.dmg_pages(), 0x100000, "mbc3", True)
    compile_seconds = time.perf_counter() - start
    start = time.perf_counter()
    weights = emit(compiled)
    emit_seconds = time.perf_counter() - start
    result = {
        "backend": args.backend,
        "compile_seconds": compile_seconds,
        "emit_seconds": emit_seconds,
    }
    if args.backend == "compare":
        result.update(compare_backends(compiled, weights, args.repeat))
    else:
        start = time.perf_counter()
        if args.backend == "native":
            from .native_backend import NativeExecutor

            executor = NativeExecutor(weights)
        else:
            executor = Executor(weights)
        result["executor_setup_seconds"] = time.perf_counter() - start
        result["runs"] = {
            name: [
                measure(executor, compiled, data, profile=args.profile) for _ in range(args.repeat)
            ]
            for name, data in workloads().items()
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
