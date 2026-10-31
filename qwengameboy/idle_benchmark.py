"""Paired full-memory fixed-point benchmark using original asset-free programs."""

import argparse
import hashlib
import json
import time

from . import checkpoint, core
from .core_validate import compare, oracle
from .idle_cache import IdleCache, same_state
from .machine import Machine
from .phase_reference import PhaseBus


def run(weights, instructions=128, repeat=2, wait="halt", periodic=False):
    if wait not in ("halt", "self_branch", "poll"):
        raise ValueError("unknown waiting program")
    if wait == "poll" and not periodic:
        raise ValueError("poll benchmark requires periodic-state reuse")
    c = checkpoint.descriptor(weights)
    if c.tables.get("rom_size") != 0x100000 or not c.tables.get("timed_writes"):
        raise ValueError("requires the 1 MiB full-phase checkpoint")
    reports = []
    for trial in range(repeat):
        for mode in (False, True) if trial % 2 == 0 else (True, False):
            code = {
                "halt": b"\x76\x18\xfd",
                "self_branch": b"\x18\xfe",
                "poll": b"\xf0\xb0\xa7\x28\xfb",
            }[wait]
            data = code.ljust(0x100000, b"\0")
            start = time.perf_counter()
            m = Machine(c, weights, data, {core.IF: 0}, timing="reads")
            setup = time.perf_counter() - start
            ref = oracle(data, {core.IF: 0}, mapper="mbc3", dmg_io=True)
            bus = PhaseBus(
                data, "mbc3", dmg_io=True, bus_start=m.compiled.tables.get("bus_start", False)
            )
            bus.__dict__.update(ref.bus.__dict__)
            ref.bus = bus
            for e, _ in m.input_trace:
                if e.address >= 0:
                    bus.ram[e.address] = e.value
            if mode and periodic:
                from .periodic_cache import PeriodicCache

                cache = PeriodicCache(m)
            else:
                cache = IdleCache(m) if mode else None
            runner = cache.step if cache is not None else m.instruction
            # Both variants first perform the same physical instructions.
            # Cache qualification is isolated from steady-state measurements.
            qualification = {"halt": 2, "self_branch": 3, "poll": 9}[wait]
            timings = []
            for count in (qualification, instructions):
                start = time.perf_counter()
                for _ in range(count):
                    offset, cycle = len(m.input_trace), m.host.cycle
                    fields, _ = runner()
                    bus.begin(m.input_trace[offset:], cycle)
                    compare(m.commits[-1], ref)
                    bus.finish(fields[core.CYCLES])
                timings.append(time.perf_counter() - start)
            encoded = b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
            phases = b"".join(
                cycle.to_bytes(8, "little") + t.to_bytes(2, "little") for cycle, t in m.phase_tokens
            )
            report = {
                "trial": trial,
                "wait": wait,
                "idle_cache": mode,
                "reuse_policy": "numeric_periods" if periodic else "fixed_point",
                "periodic_instructions": getattr(cache, "periodic_instructions", 0),
                "setup_seconds": setup,
                "qualification_instructions": qualification,
                "qualification_seconds": timings[0],
                "steady_seconds": timings[1],
                "steady_instructions": instructions,
                "total_instructions": len(m.commits),
                "memoized_instructions": m.memoized_instructions,
                "memoized_forward_tokens": m.memoized_forwards,
                "actual_forward_tokens": m.backend.position - m.memoized_forwards,
                "t_cycles": m.host.cycle,
                "trace_sha256": hashlib.sha256(encoded).hexdigest(),
                "phase_sha256": hashlib.sha256(phases).hexdigest(),
            }
            if not reports:
                expected = (m.backend.snapshot(), m.host.snapshot(), m.input_trace)
            else:
                assert m.backend.position == expected[0]["position"]
                assert same_state(expected[0], m.backend)
                assert m.host.snapshot() == expected[1] and m.input_trace == expected[2]
                assert all(
                    report[key] == reports[0][key] for key in ("trace_sha256", "phase_sha256")
                )
            reports.append(report)
            print(json.dumps(report), flush=True)
    return reports


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--instructions", type=int, default=128)
    p.add_argument("--repeat", type=int, default=2)
    p.add_argument("--wait", choices=("halt", "self_branch", "poll"), default="halt")
    p.add_argument("--periodic", action="store_true")
    args = p.parse_args()
    if args.instructions < 1 or args.repeat < 1:
        p.error("positive instruction/repeat counts required")
    start = time.perf_counter()
    weights = checkpoint.load(args.checkpoint)
    print(json.dumps({"checkpoint_load_seconds": time.perf_counter() - start}), flush=True)
    if args.wait == "poll" and not args.periodic:
        p.error("--wait poll requires --periodic")
    run(weights, args.instructions, args.repeat, args.wait, args.periodic)


if __name__ == "__main__":
    main()
