"""Matched full-memory token/vector runs with independent replay after timing."""

import argparse
import hashlib
import json
import os
import platform
import time
from pathlib import Path

from . import core
from .benchmark import workloads
from .core_validate import compare, oracle
from .feedback import FeedbackMachine, NativeFeedbackExecutor
from .machine import Machine
from .native_backend import NativeExecutor, library
from .phase_reference import PhaseBus
from .sparse_weights import emit
from .trace_hash import cpu_trace, phase_trace


def measured(call):
    wall, cpu = time.perf_counter(), time.process_time()
    value = call()
    return value, {
        "wall_seconds": time.perf_counter() - wall,
        "cpu_seconds": time.process_time() - cpu,
    }


def numeric_hash(executor):
    digest = hashlib.sha256()
    for state in executor.state:
        digest.update(state["history"].tobytes())
        for index in sorted(state["recurrent"]):
            digest.update(state["recurrent"][index].tobytes())
    for name in ("feedback_pending", "feedback_trace"):
        value = getattr(executor, name, None)
        if value is not None:
            digest.update(value.tobytes())
    return digest.hexdigest()


def one(compiled, weights, image, vector, *, replay=False, records=None, frames=None):
    if replay and not vector:
        raise ValueError("numeric replay requires the explicit vector circuit")
    if records is not None and frames is not None:
        raise ValueError("choose a fixed record count or completed-frame target")
    for bound in (records, frames):
        if bound is not None and (type(bound) is not int or bound <= 0):
            raise ValueError("benchmark targets must be positive integers")
    cls, backend = (
        (FeedbackMachine, NativeFeedbackExecutor) if vector else (Machine, NativeExecutor)
    )
    machine, setup = measured(
        lambda: cls(compiled, weights, image, backend=backend, timing="reads")
    )
    initial_inputs = machine.input_trace.copy()
    start_position = machine.backend.position
    tape = None
    if replay:
        from .feedback_tape import FeedbackTape

        tape = FeedbackTape(machine, atomic=True)
    spans = []

    def execute():
        for _ in range(records or (16384 if frames else 64)):
            start, cycle = len(machine.input_trace), machine.host.cycle
            _, continuation = tape.step() if tape else machine.instruction()
            spans.append((start, len(machine.input_trace), cycle))
            if (
                frames and machine.host.completed_frames >= frames
                or not frames and not records and continuation == core.HALT
            ):
                return
        if records:
            return
        raise AssertionError("bounded benchmark instruction budget exceeded")

    try:
        _, steady = measured(execute)
    finally:
        if tape:
            tape.detach()
    forwards = machine.backend.position - start_position
    # No checker runs within the measured CPU/peripheral execution above.
    reference = oracle(image, mapper="mbc3", dmg_io=True)
    reference.bus = PhaseBus(image, "mbc3", dmg_io=True)
    for event, _ in initial_inputs:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for record, (start, end, cycle) in zip(machine.commits, spans, strict=True):
        reference.bus.begin(machine.input_trace[start:end], cycle)
        assert compare(record, reference) == 1
        reference.bus.finish(record[core.FIELDS.index(core.CYCLES)] % 256)
    report = {
        "setup_including_construct_rom_seed": setup,
        "steady": steady,
        "instructions": len(machine.commits),
        "physical_forwards": forwards - (tape.reused_forwards if tape else 0),
        "total_position": machine.backend.position,
        "canonical_trace_tokens": len(machine.commits) * (len(core.FIELDS) + 2),
        "t_cycles": machine.host.cycle,
        "cpu_trace_sha256": cpu_trace(machine.commits)[0],
        "phase_trace_sha256": phase_trace(machine.phase_tokens),
        "numeric_state_sha256": numeric_hash(machine.backend),
        "independent_retirements_and_bus_clocks_checked": len(spans),
    }
    if replay or records is not None or frames is not None:
        report["logical_forwards"] = forwards
        report["numeric_replay"] = None if tape is None else {
            name: getattr(tape, name)
            for name in ("closed_periods", "reused_forwards", "input_misses", "atomic_records")
        }
    return report, machine


def run(repeat=4):
    if type(repeat) is not int or not 2 <= repeat <= 20:
        raise ValueError("repeat must be between 2 and 20")
    _, native_setup = measured(library)
    variants, setup = {}, {}
    for name, vector in (("token", False), ("vector", True)):
        compiled, compilation = measured(
            lambda vector=vector: core.compile_core(
                core.dmg_pages(),
                1 << 20,
                "mbc3",
                True,
                bus_control=True,
                timed_reads=True,
                timed_fetches=True,
                timed_writes=True,
                dmg_io=True,
                feedback=vector,
            )
        )
        weights, emission = measured(lambda compiled=compiled: emit(compiled))
        variants[name] = compiled, weights
        setup[name] = {"compile": compilation, "emit": emission, "capacity": weights.capacity()}
    expected, repeats, runs = {}, {}, []
    for trial in range(repeat):
        for name in ("token", "vector") if trial % 2 == 0 else ("vector", "token"):
            for workload, image in workloads().items():
                report, machine = one(*variants[name], image, name == "vector")
                if workload not in expected:
                    expected[workload] = (
                        machine.commits,
                        machine.phase_tokens,
                        machine.input_trace,
                        machine.host.snapshot(),
                    )
                else:
                    wanted = expected[workload]
                    assert (
                        machine.commits,
                        machine.phase_tokens,
                        machine.input_trace,
                        machine.host.snapshot(),
                    ) == wanted
                key = name, workload
                identity = {
                    k: v
                    for k, v in report.items()
                    if k not in ("setup_including_construct_rom_seed", "steady")
                }
                if key in repeats:
                    assert identity == repeats[key], (
                        "same-variant numeric state or counters changed"
                    )
                else:
                    repeats[key] = identity
                runs.append({"trial": trial, "variant": name, "workload": workload, **report})
                print(
                    json.dumps(
                        {
                            "trial": trial,
                            "variant": name,
                            "workload": workload,
                            "steady": report["steady"],
                            "physical_forwards": report["physical_forwards"],
                        }
                    ),
                    flush=True,
                )
    return {
        "format": "qwengameboy.vector-feedback-benchmark.v1",
        "status": "checked_opt_in_experiment",
        "device": "cpu",
        "activation_dtype": "exact_bf16_boundaries_fp32_state",
        "platform": platform.system() + " " + platform.machine(),
        "logical_cpus": os.cpu_count(),
        "native_compile_load": native_setup,
        "setup": setup,
        "runs": runs,
        "kernel_sha256": hashlib.sha256(
            Path(__file__).with_name("tensor_kernel.c").read_bytes()
        ).hexdigest(),
        "canonical_traces_inputs_host_equal": True,
        "same_variant_all_numeric_bits_equal": True,
        "cross_variant_numeric_state_equal_claimed": False,
        "boundaries": "custom generated inputs_embeds; emitted feedback/readout projections; host PPU/peripherals; no tape/idle/period reuse; checker after timing",
        "contention": "caller must disclose other workloads; no isolation or game-FPS claim inferred",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=4)
    parser.add_argument("--private-report", type=Path, required=True)
    args = parser.parse_args()
    if not 2 <= args.repeat <= 20:
        parser.error("repeat must be between 2 and 20")
    report = run(args.repeat)
    with open(
        args.private_report, "w", opener=lambda path, flags: os.open(path, flags, 0o600)
    ) as output:
        json.dump(report, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
