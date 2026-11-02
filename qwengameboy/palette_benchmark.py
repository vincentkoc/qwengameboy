"""Full-memory original raster workloads; all reference checking outside timing."""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
import time
from pathlib import Path
from types import SimpleNamespace

import torch

from . import checkpoint
from . import core as k
from .bootstate import private_path
from .core_validate import compare
from .current_sample_state import numeric_hash
from .feedback_benchmark import measured
from .native_runtime import native_tape
from .off_start import capture, create, new_reference
from .reference_play import write_private
from .sameboy_compare import SameBoyCompare
from .sameboy_ppu import generated_writes
from .sameboy_reference import REVISION, SameBoyReference
from .trace_hash import cpu_trace, phase_trace

OBSERVED = (0xFF05, 0xFF06, 0xFF07, 0xFF0F, 0xFFFF)


def cartridge(delay, rom_size=1 << 20):
    """Original blank-background raster; no external cartridge or artwork."""
    if delay not in (16, 18) or rom_size not in (32768, 1 << 20):
        raise ValueError("fixed raster delays and 32 KiB/1 MiB capacities required")
    data = bytearray(rom_size)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x147:0x14A] = bytes((0x13, 5 if rom_size == 1 << 20 else 0, 3))
    data[0x40] = 0xD9
    code = b"\xf3\x3e\x11\xe0\x40"
    code += b"\xaf\xe0\x0f\xe0\xff\x3e\xff\xe0\x47\x31\x80\xc0"
    code += b"\x3e\x01\xe0\xff\x3e\x91\xe0\x40\xfb\x00\x76"
    code += b"\xf3\xaf\xe0\xff"
    code += b"\xf0\x44\xfe\x00\x20\xfa\xf0\x44\xfe\x03\x20\xfa"
    code += bytes(delay) + b"\x3e\xe4\xe0\x47\xf0\x47\xea\x00\xc0\x76\x18\xfd"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def one(weights, sources, delay, replay):
    data = cartridge(delay)
    probe = None
    tape = None
    try:

        def prepare():
            nonlocal probe
            probe = SameBoyReference(data, sources)
            for _ in range(4):
                probe.step()
            if probe.cpu_state()["pc"] != 0x155:
                raise AssertionError("original raster preparation changed")
            return capture(probe, data, {"original_homebrew_instructions": 4})

        source, preparation = measured(prepare)

        def construct():
            nonlocal tape
            machine = create(checkpoint.descriptor(weights), weights, data, source)
            if replay:
                machine.enable_halt_io()
                tape = native_tape(machine, atomic=True)
            return machine, new_reference(machine, data, source)

        (machine, ref), setup = measured(construct)
        cursor = len(machine.input_trace)
        start_position = machine.backend.position
        observations, frames, latencies = [], {}, []

        def execute():
            wall, cpu = time.perf_counter(), time.process_time()
            for _ in range(40000):
                if tape is None:
                    machine.instruction()
                else:
                    tape.step()
                h = machine.host
                observations.append(
                    (len(machine.input_trace), h.cycle, h.divider, *(h.mirror[a] for a in OBSERVED))
                )
                if h.completed_frames > len(frames):
                    frames[len(machine.commits) - 1] = h.last_frame
                    latencies.append(
                        {
                            "wall_seconds": time.perf_counter() - wall,
                            "cpu_seconds": time.process_time() - cpu,
                        }
                    )
                    if h.completed_frames == 2:
                        return
            raise AssertionError("fixed raster workload exceeded its record budget")

        _, steady = measured(execute)
        if tape is not None:
            tape.detach()
        physical = machine.backend.position - start_position - machine.memoized_forwards

        def checking():
            nonlocal cursor
            checker = SameBoyCompare(probe, source["reference_clock"]["clock_8mhz"])
            host = SimpleNamespace(cycle=0, divider=0, mirror={})
            view = SimpleNamespace(host=host)
            for row, observation in enumerate(observations):
                end, host.cycle, host.divider, *values = observation
                host.mirror = dict(zip(OBSERVED, values, strict=True))
                record = machine.commits[row]
                fields = {f: t % 256 for f, t in zip(k.FIELDS, record)}
                ref.bus.begin(machine.input_trace[cursor:end], ref.cycles)
                compare(record, ref)
                ref.bus.finish(fields[k.CYCLES])
                cursor = end
                checker.check(view, fields)
                if row in frames and frames[row] != probe.pixels():
                    raise AssertionError("full compiled raster frame differs from SameBoy")
            checker.require_boundary()
            if checker.checked_records != len(machine.commits) or checker.halt_irq_groups != 1:
                raise AssertionError("independent CPU/group count differs")
            writes = generated_writes(machine.phase_tokens, machine.host.cycle)
            enable = next(c for c, a, v in writes if a == 0xFF40 and v == 0x91)
            edge = next(c for c, a, v in writes if a == 0xFF47 and v == 0xE4)
            split = edge + 1 - (enable + 70222 + 455 + 2 * 456) - 93
            if not 0 < split < 160:
                raise AssertionError("original raster split left its expected visible line")
            expected = bytes(
                3 if y < 3 or y == 3 and x < split else 0 for y in range(144) for x in range(160)
            )
            if list(frames.values()) != [bytes(23040), expected]:
                raise AssertionError("full compiled raster frame differs from coordinate formula")
            if machine.host.mirror[0xC000] != 0xE4:
                raise AssertionError("guest palette readback marker differs")
            return checker.checked_records

        checked, validation = measured(checking)
        cpu_hash = cpu_trace(machine.commits)[0]
        phase_hash = phase_trace(machine.phase_tokens)
        state_hash = numeric_hash(machine.backend)
        identity = (cpu_hash, phase_hash, machine.host.snapshot())
        report = {
            "delay_nops": delay,
            "replay": replay,
            "rom_sha256": hashlib.sha256(data).hexdigest(),
            "reference_preparation": preparation,
            "model_and_seed_setup": setup,
            "steady": steady,
            "independent_check_outside_timing": validation,
            "instructions": checked,
            "t_cycles": machine.host.cycle,
            "instruction_rate_wall": checked / steady["wall_seconds"],
            "instruction_rate_cpu": checked / steady["cpu_seconds"],
            "physical_forward_rate_wall": physical / steady["wall_seconds"],
            "physical_forwards": physical,
            "exact_numeric_replayed_forwards": machine.memoized_forwards,
            "logical_forwards": machine.backend.position - start_position,
            "completed_frames": 2,
            "entry_to_completed_frame": latencies,
            "frame_sha256": [hashlib.sha256(frame).hexdigest() for frame in frames.values()],
            "cpu_trace_sha256": cpu_hash,
            "phase_trace_sha256": phase_hash,
            "numeric_state_sha256": state_hash,
            "halt_io_pending": bool(machine.halt_io and machine.halt_io.pending),
            "numeric_comparison_scope": "repeat equality within each delivery profile; HALT may retain deferred IO across profiles",
        }
        return report, identity
    finally:
        if tape is not None:
            tape.detach()
        if probe is not None:
            probe.close()


def run(cpu, sources, *, repeat, contention):
    if type(repeat) is not int or not 1 <= repeat <= 2 or not contention.strip():
        raise ValueError("repeat 1..2 and an explicit observed contention description required")
    torch.set_num_threads(1)
    with Path(cpu).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    weights, loading = measured(lambda: checkpoint.load(cpu))
    if (
        weights.machine.get("rom_size") != 1 << 20
        or tuple(map(tuple, weights.machine["pages"])) != k.dmg_pages()
        or weights.machine.get("mapper") != "mbc3"
        or not all(
            weights.machine.get(flag)
            for flag in ("bus_start", "dmg_io", "split_bus", "lcd_power_edges", "dmg_palette_edges")
        )
    ):
        raise ValueError("benchmark requires full-memory precise power/palette 1 MiB MBC3 weights")
    identities, numeric, results = {}, {}, []
    for trial in range(repeat):
        for replay in (False, True) if trial % 2 == 0 else (True, False):
            for delay in (16, 18):
                result, identity = one(weights, sources, delay, replay)
                if delay in identities and identity != identities[delay]:
                    raise AssertionError("matched CPU/phase/full host state differs")
                identities.setdefault(delay, identity)
                key = delay, replay
                if key in numeric and numeric[key] != result["numeric_state_sha256"]:
                    raise AssertionError("same-profile repeated numeric state differs")
                numeric[key] = result["numeric_state_sha256"]
                results.append(dict(trial=trial, **result))
                print(json.dumps(results[-1]), flush=True)
                gc.collect()
    names = (
        "palette_benchmark.py",
        "core.py",
        "machine.py",
        "peripherals.py",
        "native_backend.py",
        "tensor_kernel.c",
        "feedback.py",
        "feedback_tape.py",
        "forward_tape.py",
        "halt_io.py",
        "off_start.py",
        "phase_reference.py",
        "sameboy_compare.py",
        "sameboy_reference.py",
        "checkpoint.py",
    )
    return {
        "format": "qwengameboy.precise-palette-benchmark.v1",
        "cpu_bank_sha256": digest,
        "model_loading": loading,
        "reference_revision": REVISION,
        "source_sha256": {
            name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in names
        },
        "runs": results,
        "platform": platform.system(),
        "architecture": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "device": "CPU",
        "runtime_dtype": "float32 exact circuit arithmetic",
        "torch_threads": torch.get_num_threads(),
        "contention": contention,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == "Darwin" else 1024),
        "scope": "fixed original full-memory raster/IRQ programs; disclosed host PPU; references outside timing; no learned-model latency or game FPS claim",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=Path, required=True)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--contention", required=True)
    args = parser.parse_args()
    output = private_path(args.private_report)
    result = run(args.cpu, args.sources, repeat=args.repeat, contention=args.contention)
    write_private(output, (json.dumps(result, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
