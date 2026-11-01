"""Matched full-memory timer-HALT workloads; independent checks outside timing."""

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
from .bootproof import post_firmware
from .bootstate import private_path
from .core_validate import compare, oracle
from .current_sample_state import numeric_hash
from .feedback_benchmark import measured
from .feedback_tape_benchmark import independent_pixels
from .frameproof import program
from .halt_tima import enable
from .native_backend import library
from .native_runtime import native_machine, native_tape
from .phase_reference import PhaseBus
from .reference_play import write_private
from .trace_hash import cpu_trace, phase_trace


def workloads():
    code = bytes.fromhex(
        "f3 af e0 0f e0 05 3e 40 e0 06 3e 04 ea ff ff 3e 05 e0 07 76 f0 05 ea 00 c0 10 00"
    )
    image = bytearray(1 << 20)
    image[0x100 : 0x100 + len(code)] = code
    initial, memory = post_firmware()
    memory[0xFF40] = 0
    draw = program()
    if draw[-3] != 0xCD:
        raise ValueError("original striped draw guest's final CALL changed")
    # The CPU enables VBlank/joypad, a fast timer, then clears IF and HALTs.
    # Timer IRQ remains masked; a real button releases the final HALT after
    # the complete frame so both variants end with synchronized IO state.
    tail = bytes.fromhex("f3 af e0 0f e0 05 e0 06 3e 11 ea ff ff 3e 05 e0 07 af e0 0f 76 18 fa")
    return {
        "timer-wake": (bytes(image), initial, memory, False),
        "timer-frame": ((draw[:-3] + tail).ljust(1 << 20, b"\0"), None, {0xFF00: 0x20}, True),
    }


def one(weights, case, *, defer_tima):
    if type(defer_tima) is not bool:
        raise ValueError("explicit Boolean TIMA delivery choice required")
    image, initial, memory, frame = case

    def construct():
        m = native_machine(checkpoint.descriptor(weights), weights, image, initial, memory)
        m.host.divider = 0
        if defer_tima:
            enable(m)
        else:
            m.enable_halt_io()
        return m, native_tape(m, atomic=True)

    (m, tape), setup = measured(construct)
    initial_inputs = m.input_trace.copy()
    start_position, start_replayed = m.backend.position, m.memoized_forwards
    spans = []

    def execute():
        pressed = False
        for _ in range(40000):
            fields, _ = tape.step()
            spans.append((len(m.commits) - 1, len(m.input_trace), fields[core.CYCLES]))
            if frame:
                if m.host.completed_frames and not pressed:
                    m.set_buttons(1)
                    pressed = True
                elif pressed and not fields[core.STATUS] & 4:
                    return
            elif fields[core.STATUS] & 8:
                return
        raise AssertionError("original timer workload exceeded record bound")

    _, steady = measured(execute)

    def checking():
        ref = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
        old = ref.bus
        bus = PhaseBus(image, "mbc3", dmg_io=True, bus_start=bool(weights.machine.get("bus_start")))
        bus.__dict__.update(old.__dict__)
        ref.bus = bus
        for event, _ in initial_inputs:
            if event.address >= 0:
                bus.ram[event.address] = event.value
        cursor = len(initial_inputs)
        for row, end, duration in spans:
            bus.begin(m.input_trace[cursor:end], ref.cycles)
            compare(m.commits[row], ref)
            bus.finish(duration)
            cursor = end
        if ref.cycles != m.host.cycle:
            raise AssertionError("independent timer completion clock differs")

    _, independent = measured(checking)
    if m.halt_io.pending:
        raise AssertionError("comparison must finish after ordinary wake synchronization")
    common = numeric_hash(m.backend, newest=True)
    report = {
        "defer_tima": defer_tima,
        "setup": setup,
        "steady": steady,
        "independent_check": independent,
        "records": len(m.commits),
        "t_cycles": m.host.cycle,
        "model_hash": m.backend.model_hash,
        "setup_forward_tokens": start_position,
        "physical_forwards": m.backend.position
        - start_position
        - m.memoized_forwards
        + start_replayed,
        "replayed_forwards": m.memoized_forwards - start_replayed,
        "logical_forwards": m.backend.position - start_position,
        "forward_counter_scope": "steady deltas after constructor/ROM/initial-IO seeding",
        "atomic_records": tape.atomic_records,
        "halt_io": m.halt_io.snapshot(),
        "checked_trace_sha256": cpu_trace(m.commits)[0],
        "phase_sha256": phase_trace(m.phase_tokens),
        "shared_numeric_sha256": common,
        "completed_frames": m.host.completed_frames,
        "frame_sha256": hashlib.sha256(m.host.last_frame).hexdigest() if frame else None,
        "stored_tima": m.host.mirror[0xC000] if not frame else None,
    }
    identity = (m.commits, m.phase_tokens, m.host.snapshot(), common)
    return report, identity, m.host.last_frame if frame else None


def run(cpu, *, repeat, contention):
    if type(repeat) is not int or not 2 <= repeat <= 4:
        raise ValueError("repeat must be 2..4")
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("describe actual contention explicitly")
    cpu = Path(cpu)

    def digest():
        with cpu.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    coefficient_sha256 = digest()
    weights, loading = measured(lambda: checkpoint.load(cpu))
    tables = weights.machine
    if (
        tables.get("rom_size") != 1 << 20
        or tables.get("mapper") != "mbc3"
        or tuple(map(tuple, tables.get("pages", ()))) != core.dmg_pages()
        or not all(
            tables.get(k)
            for k in ("bus_control", "timed_reads", "timed_fetches", "timed_writes", "dmg_io")
        )
    ):
        raise ValueError("comparison requires full phased DMG/1 MiB MBC3 weights")
    cases = workloads()
    pixels, pixel_setup = measured(lambda: independent_pixels(cases["timer-frame"][0]))
    _, native_setup = measured(library)
    names = (
        "halt_tima_benchmark.py",
        "halt_tima.py",
        "halt_io.py",
        "machine.py",
        "peripherals.py",
        "native_backend.py",
        "numpy_backend.py",
        "tensor_kernel.c",
        "native_runtime.py",
        "forward_tape.py",
        "feedback_tape.py",
        "feedback.py",
        "core_validate.py",
        "phase_reference.py",
        "current_sample_state.py",
        "current_sample_weights.py",
        "frameproof.py",
        "feedback_tape_benchmark.py",
        "feedback_benchmark.py",
        "checkpoint.py",
        "trace_hash.py",
        "reference.py",
        "history.py",
        "packed_history.py",
    )
    hashes = {
        n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in names
    }
    identities, runs = {}, []
    for trial in range(repeat):
        for defer_tima in (False, True) if trial % 2 == 0 else (True, False):
            for name, case in cases.items():
                report, identity, actual = one(weights, case, defer_tima=defer_tima)
                if name in identities and identity != identities[name]:
                    raise AssertionError(f"{name}: CPU/phase/host/shared numeric mismatch")
                identities.setdefault(name, identity)
                if name == "timer-frame" and actual != pixels:
                    raise AssertionError("compiled timer frame differs from independent C/formula")
                runs.append({"trial": trial, "workload": name, **report})
                print(
                    json.dumps(
                        {
                            "trial": trial,
                            "workload": name,
                            "defer_tima": defer_tima,
                            "steady": report["steady"],
                            "physical_forwards": report["physical_forwards"],
                        }
                    ),
                    flush=True,
                )
                del identity
                gc.collect()
    if coefficient_sha256 != digest() or hashes != {
        n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in names
    }:
        raise ValueError("benchmark coefficients/source changed during measurement")
    return {
        "format": "qwengameboy.halt-tima-benchmark.v1",
        "source_sha256": hashes,
        "coefficient_sha256": coefficient_sha256,
        "weights_loading": loading,
        "native_compile_load": native_setup,
        "independent_pixel_setup": pixel_setup,
        "runs": runs,
        "workloads": {
            n: {"rom_sha256": hashlib.sha256(v[0]).hexdigest()} for n, v in cases.items()
        },
        "cpu_device": "exact generated CPU on native CPU tensor executor",
        "platform": platform.system() + " " + platform.machine(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "torch_threads": torch.get_num_threads(),
        "logical_cpus": os.cpu_count(),
        "contention": contention,
        "peak_rss_platform_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "peak_rss_scope": "cumulative process high-water, including bank/histories; no variant residency comparison",
        "frame_pixels": len(pixels),
        "frame_sha256": hashlib.sha256(pixels).hexdigest(),
        "checks": "every CPU record/access independently checked outside timing; all canonical CPU/phase traces, host state and newest histories/all recurrent bits exact; full frame C/formula equality",
        "scope": "same original full-memory ROMs before/after; opt-in timer increment delivery only; host PPU/timer/DMA disclosed; no guest opcode interpreter, learned bank, commercial game FPS or compounded speedup",
        "input_difference": "explicit HALT TIMA delivery deferral; reload/IF/DMA/serial immediate; all pending values flushed before wake",
        "timing": "ABBA order; setup, independent CPU/access/pixels, numeric comparisons, hashes and GC outside steady execution",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cpu", type=Path, required=True)
    p.add_argument("--repeat", type=int, default=2)
    p.add_argument("--contention", required=True)
    p.add_argument("--private-report", type=Path, required=True)
    args = p.parse_args()
    private_path(args.private_report)
    result = run(args.cpu, repeat=args.repeat, contention=args.contention)
    write_private(args.private_report, (json.dumps(result, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
