"""Bounded compiler/capacity/execution report using only original synthetic data."""

import argparse
import json
import resource
import time

from . import core, rom
from .core_validate import compare, oracle
from .numpy_backend import Executor
from .sparse_weights import emit


def boundary_rom():
    program = bytes(
        [
            0x3E,
            10,
            0xEA,
            0,
            0,
            0x3E,
            3,
            0xEA,
            0,
            0x40,
            0x3E,
            0x99,
            0xEA,
            0xFF,
            0xBF,
            0xAF,
            0xFA,
            0xFF,
            0xBF,
            0xEA,
            0xFF,
            0x9F,
            0xEA,
            0xFF,
            0xDD,
            0xAF,
            0xFA,
            0xFF,
            0xFD,
            0x3E,
            2,
            0xEA,
            0,
            0x20,
            0xFA,
            0,
            0x40,
            0xEA,
            0xFF,
            0xFF,
            0x76,
        ]
    )
    data = bytearray(0x100000)
    data[: len(program)] = program
    data[0x8000] = 0x42
    return bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-memory", action="store_true")
    args = parser.parse_args()
    data = boundary_rom()
    pages = (
        core.dmg_pages()
        if args.full_memory
        else core.DEFAULT_PAGES + ((0xBF80, "eram3"), (0x9F80, "ram"), (0xDD80, "ram"))
    )
    start = time.perf_counter()
    c = core.compile_core(pages, rom_size=len(data), mapper="mbc3", compact_address_gates=True)
    compile_seconds = time.perf_counter() - start
    start = time.perf_counter()
    weights = emit(c)
    emit_seconds = time.perf_counter() - start
    report = {
        "graph": c.graph.stats(),
        "hidden": weights.layout.hidden,
        "compile_seconds": compile_seconds,
        "emit_seconds": emit_seconds,
        **weights.capacity(),
    }
    executor = Executor(weights)
    rom.initialize(executor, c, bytes(data))
    start = time.perf_counter()
    tokens = executor.run(core.seed(b""), limit=1000)
    report["execution_seconds"] = time.perf_counter() - start
    reference = oracle(bytes(data), mapper="mbc3")
    report["instructions"] = compare(tokens, reference)
    report["tokens"], report["t_cycles"] = len(tokens), reference.cycles
    report["rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report["tokens_per_frame"] = None
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
