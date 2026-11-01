"""Original full-frame homebrew proof; validation oracle never supplies CPU results."""

import argparse
import hashlib
import json
import time

from . import core
from .core_validate import compare, oracle
from .machine import Machine
from .native_backend import NativeExecutor
from .phase_reference import PhaseBus
from .sparse_weights import emit


def program():
    # Draw one original 8x8 striped sprite with the LCD off, then enable it.
    p = bytearray(
        [
            0x31,
            0,
            0x80,
            0x21,
            0,
            0x80,
            0x06,
            8,
            0x3E,
            0xAA,
            0x22,
            0x3E,
            0x55,
            0x22,
            0x05,
            0x20,
            0xF7,
            0x3E,
            16,
            0xEA,
            0,
            0xFE,
            0x3E,
            8,
            0xEA,
            1,
            0xFE,
            0x3E,
            0xE4,
            0xE0,
            0x48,
            0x3E,
            0x92,
            0xE0,
            0x40,
        ]
    )
    # Recursive CALL intentionally writes its unused return addresses to ROM,
    # legal ignored writes on this mapper-less original synthetic cartridge.
    loop = len(p)
    p += bytes([0xCD, loop, 0])
    return bytes(p)


def expected_frame():
    return bytes(
        (1 if x % 2 == 0 else 2) if x < 8 and y < 8 else 0 for y in range(144) for x in range(160)
    )


def run(timed_bus=False, bus_start=False, *, vector_feedback=False, full_memory=False):
    timed_bus = timed_bus or bus_start or vector_feedback
    start = time.perf_counter()
    c = core.compile_core(
        core.dmg_pages() if full_memory else core.DEFAULT_PAGES + ((0xFE80, "ram"),),
        rom_size=1 << 20 if full_memory else None,
        mapper="mbc3" if full_memory else "none",
        compact_address_gates=full_memory,
        bus_control=True,
        timed_reads=timed_bus,
        timed_fetches=timed_bus,
        timed_writes=timed_bus,
        bus_start=bus_start,
        feedback=vector_feedback,
    )
    weights = emit(c)
    if vector_feedback:
        from .feedback import FeedbackMachine, NativeFeedbackExecutor

        machine_type, backend = FeedbackMachine, NativeFeedbackExecutor
    else:
        machine_type, backend = Machine, NativeExecutor
    image = program().ljust(1 << 20, b"\0") if full_memory else program()
    m = machine_type(c, weights, image, backend=backend, timing="reads" if timed_bus else "mcycle")
    setup = time.perf_counter() - start
    reference = oracle(image, mapper="mbc3" if full_memory else "none")
    if timed_bus:
        original = reference.bus
        bus = PhaseBus(original.rom, bus_start=bus_start)
        bus.__dict__.update(original.__dict__)
        reference.bus = bus
    start = time.perf_counter()
    enable_cycle = None
    enable_counts = None
    for _ in range(4000):
        offset, cycle = len(m.input_trace), m.host.cycle
        reference.bus.control = m.host.bus_flags()
        fields, _ = m.instruction()
        if timed_bus:
            reference.bus.begin(m.input_trace[offset:], cycle)
        accesses = len(reference.bus.accesses)
        compare(list(m.commits[-1]), reference)
        assert all(
            kind != "read" or addr < len(program())
            for kind, addr, _ in reference.bus.accesses[accesses:]
        )
        if timed_bus:
            reference.bus.finish(fields[core.CYCLES])
        else:
            for event, _ in m.input_trace[offset:]:
                if event.address >= 0:
                    reference.bus.ram[event.address] = event.value
        if enable_cycle is None and m.host.mirror[0xFF40] & 128:
            enable_cycle = next(
                event.cycle
                for event, _ in m.input_trace[offset:]
                if event.address == 0xFF40 and event.value & 128
            )
            enable_counts = len(m.commits), len(m.phase_tokens)
        if m.host.completed_frames:
            break
    else:
        raise AssertionError("full-frame instruction budget exceeded")
    seconds = time.perf_counter() - start
    assert m.host.frame_cycles[0] - enable_cycle == 70224
    assert m.host.last_frame == expected_frame()
    trace = b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
    frame_instructions = len(m.commits) - enable_counts[0]
    frame_phase_tokens = len(m.phase_tokens) - enable_counts[1]
    phase_trace = b"".join(
        c.to_bytes(8, "little") + t.to_bytes(2, "little") for c, t in m.phase_tokens
    )
    return m, {
        "setup_seconds": setup,
        "execution_seconds": seconds,
        "execution_timing_includes_independent_checker": True,
        "vector_feedback": vector_feedback,
        "full_memory_1m_mbc3": full_memory,
        "physical_forwards": m.backend.position,
        "instructions": len(m.commits),
        "generated_tokens": len(m.commits) * (2 if vector_feedback else len(core.FIELDS) + 2)
        + len(m.phase_tokens),
        "cpu_record_tokens": len(trace) // 2,
        "cpu_record_tokens_are_canonical_trace": True,
        "generated_bus_phase_tokens": len(m.phase_tokens),
        "frame_interval_instructions": frame_instructions,
        "generated_tokens_per_frame_excluding_initialization": frame_instructions
        * (2 if vector_feedback else len(core.FIELDS) + 2)
        + frame_phase_tokens,
        "input_tokens": sum(len(t) for _, t in m.input_trace),
        "total_t_cycles": m.host.cycle,
        "lcd_enable_cycle": enable_cycle,
        "first_complete_frame_cycle": m.host.frame_cycles[0],
        "frame_interval_t_cycles": 70224,
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "phase_trace_sha256": hashlib.sha256(phase_trace).hexdigest(),
        "frame_sha256": hashlib.sha256(m.host.last_frame).hexdigest(),
        "ppu": "host progressive pixel output with scanline stalls; not a complete fetch FIFO",
        "idle_skipping": False,
        "bus_profile": "emitted fetch/read/write phases"
        if timed_bus
        else "final-M-cycle host writes",
        "bus_sampling": "start-of-M" if bus_start else "end-of-M",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timed-bus", action="store_true")
    parser.add_argument("--bus-start", action="store_true")
    parser.add_argument("--vector-feedback", action="store_true")
    parser.add_argument("--full-memory", action="store_true")
    args = parser.parse_args()
    _, report = run(
        args.timed_bus,
        args.bus_start,
        vector_feedback=args.vector_feedback,
        full_memory=args.full_memory,
    )
    print(json.dumps(report, indent=2))
