"""Original full-frame homebrew proof; validation oracle never supplies CPU results."""

import argparse
import hashlib
import json
import time

from . import core
from .core_validate import compare, oracle
from .machine import Machine
from .native_backend import NativeExecutor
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


def run(timed_bus=False):
    start = time.perf_counter()
    c = core.compile_core(
        core.DEFAULT_PAGES + ((0xFE80, "ram"),),
        bus_control=True,
        timed_reads=timed_bus,
        timed_fetches=timed_bus,
        timed_writes=timed_bus,
    )
    weights = emit(c)
    m = Machine(
        c, weights, program(), backend=NativeExecutor, timing="reads" if timed_bus else "mcycle"
    )
    setup = time.perf_counter() - start
    reference = oracle(program())
    start = time.perf_counter()
    enable_cycle = None
    enable_counts = None
    for _ in range(4000):
        offset = len(m.input_trace)
        reference.bus.control = m.host.bus_flags()
        m.instruction()
        if timed_bus:
            # This fixed fixture disables IRQ and reads only immutable ROM.
            # Deliver phase-time peripheral state before checking its CPU
            # record, then deliver any internal-cycle tail events below.
            assert not reference.ime and reference.bus.ram[0xFFFF] == 0
            when = max(
                e.cycle
                for e, _ in m.input_trace[offset:]
                if e.source in ("compiled-read-phase", "compiled-write-phase")
            )
            for event, _ in m.input_trace[offset:]:
                if event.address >= 0 and event.cycle <= when:
                    reference.bus.ram[event.address] = event.value
        accesses = len(reference.bus.accesses)
        compare(list(m.commits[-1]), reference)
        assert all(
            kind != "read" or addr < len(program())
            for kind, addr, _ in reference.bus.accesses[accesses:]
        )
        for event, _ in m.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        if enable_cycle is None and m.host.mirror[0xFF40] & 128:
            enable_cycle = m.host.cycle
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
        "instructions": len(m.commits),
        "generated_tokens": len(trace) // 2 + len(m.phase_tokens),
        "cpu_record_tokens": len(trace) // 2,
        "generated_bus_phase_tokens": len(m.phase_tokens),
        "frame_interval_instructions": frame_instructions,
        "generated_tokens_per_frame_excluding_initialization": frame_instructions
        * (len(core.FIELDS) + 2)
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
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timed-bus", action="store_true")
    _, report = run(parser.parse_args().timed_bus)
    print(json.dumps(report, indent=2))
