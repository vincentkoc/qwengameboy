"""Compile standalone sparse weights or execute an owner-provided cartridge."""

import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

from . import checkpoint, core
from .circuit import CYCLES
from .machine import Machine
from .sparse_weights import emit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    compile_parser = commands.add_parser("compile", help="emit full DMG sparse coefficients")
    compile_parser.add_argument("--output", type=Path, required=True)
    compile_parser.add_argument("--rom-size", type=lambda n: int(n, 0), default=0x100000)
    compile_parser.add_argument("--mapper", choices=["none", "mbc3"], default="mbc3")
    compile_parser.add_argument(
        "--legacy-bus",
        action="store_true",
        help="omit compiled peripheral bus gates for v1 comparison",
    )
    compile_parser.add_argument(
        "--timed-reads", action="store_true", help="emit scheduled data-read phases"
    )
    compile_parser.add_argument(
        "--timed-fetches", action="store_true", help="also emit opcode/operand fetch phases"
    )
    compile_parser.add_argument(
        "--timed-writes", action="store_true", help="emit all read/fetch/write bus phases"
    )
    compile_parser.add_argument(
        "--dmg-io", action="store_true", help="emit DMG unused I/O read masks and open bus"
    )
    compile_parser.add_argument(
        "--bus-start",
        action="store_true",
        help="sample at M-cycle beginnings; implies all compiled bus phases",
    )
    compile_parser.add_argument(
        "--split-bus", action="store_true", help="compile distinct PPU read/write access gates"
    )
    run_parser = commands.add_parser("run", help="bounded execution; no ROM downloads")
    run_parser.add_argument("--checkpoint", type=Path, required=True)
    run_parser.add_argument("--rom", type=Path, required=True)
    run_parser.add_argument("--instructions", type=int, default=100)
    run_parser.add_argument("--backend", choices=["native", "numpy"], default="native")
    run_parser.add_argument("--timing", choices=["mcycle", "boundary", "reads"], default="mcycle")
    args = parser.parse_args()
    start = time.perf_counter()
    if args.command == "compile":
        if (
            args.timed_reads
            or args.timed_fetches
            or args.timed_writes
            or args.bus_start
            or args.split_bus
        ) and args.legacy_bus:
            parser.error("timed reads and split access require compiled bus gates")
        if args.output.exists():
            parser.error("output already exists; choose another path")
        compiled = core.compile_core(
            core.dmg_pages(),
            args.rom_size,
            args.mapper,
            compact_address_gates=True,
            bus_control=not args.legacy_bus,
            timed_reads=args.timed_reads
            or args.timed_fetches
            or args.timed_writes
            or args.bus_start,
            timed_fetches=args.timed_fetches or args.timed_writes or args.bus_start,
            timed_writes=args.timed_writes or args.bus_start,
            dmg_io=args.dmg_io,
            bus_start=args.bus_start,
            split_bus=args.split_bus,
        )
        weights = emit(compiled)
        checkpoint.save(weights, args.output)
        report = {
            "backend": "sparse emitted tensors",
            "bus_sampling": "start-of-M" if args.bus_start else "end-of-M",
            "bus_permissions": "split read/write" if args.split_bus else "coupled read/write",
            "graph": compiled.graph.stats(),
            **weights.capacity(),
            "checkpoint_bytes": args.output.stat().st_size,
            "seconds": time.perf_counter() - start,
        }
    else:
        if args.instructions <= 0:
            parser.error("instructions must be positive")
        weights = checkpoint.load(args.checkpoint)
        data = args.rom.read_bytes()
        from .native_backend import NativeExecutor
        from .numpy_backend import Executor

        machine = Machine(
            checkpoint.descriptor(weights),
            weights,
            data,
            backend=NativeExecutor if args.backend == "native" else Executor,
            timing=args.timing,
        )
        boot_seconds = time.perf_counter() - start
        start = time.perf_counter()
        stopped = False
        for _ in range(args.instructions):
            fields, _ = machine.instruction()
            if fields[core.STATUS] & 8:
                stopped = True
                break
        report = {
            "backend": args.backend + " sparse emitted tensors; host PPU/timer/DMA",
            "rom_sha256": hashlib.sha256(data).hexdigest(),
            "boot_seconds": boot_seconds,
            "execution_seconds": time.perf_counter() - start,
            "instructions": len(machine.commits),
            "generated_tokens": sum(len(r) for r in machine.commits) + len(machine.phase_tokens),
            "cpu_record_tokens": sum(len(r) for r in machine.commits),
            "generated_bus_phase_tokens": len(machine.phase_tokens),
            "input_tokens": sum(len(tokens) for _, tokens in machine.input_trace),
            "t_cycles": sum(r[core.FIELDS.index(CYCLES)] % 256 for r in machine.commits),
            "completed_frame_hashes": machine.host.frame_hashes,
            "tokens_per_frame": None,
            "stopped": stopped,
        }
    report["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
