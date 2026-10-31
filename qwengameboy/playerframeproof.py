"""Pinned local pretrained button choice to an actual emitted-CPU full frame."""

import argparse
import hashlib
import json
import time

from . import core
from .core_validate import compare, oracle
from .frameproof import program as sprite_program
from .machine import Machine
from .player import LocalQwenPlayer, observe
from .playerproof import MODEL, REVISION, WEIGHTS_SHA256, verify_model
from .sparse_weights import emit


def program():
    # Select directions and STOP. After wake, RIGHT moves the sprite one tile.
    p = bytearray(
        [0x3E, 0x20, 0xE0, 0, 0x10, 0, 0xF0, 0, 0xE6, 1, 0x3E, 8, 0x20, 2, 0x3E, 16, 0xEA, 0, 0xC0]
    )
    drawing = sprite_program()
    assert drawing[22:27] == bytes([0x3E, 8, 0xEA, 1, 0xFE])
    # Use the guest's computed X coordinate, then relocate the recursive CALL.
    p += drawing[:22] + bytes([0xFA, 0, 0xC0]) + drawing[24:-3]
    loop = len(p)
    p += bytes([0xCD, loop, 0])
    return bytes(p)


def expected_frame(right=True):
    left = 8 if right else 0
    return bytes(
        (1 if (x - left) % 2 == 0 else 2) if left <= x < left + 8 and y < 8 else 0
        for y in range(144)
        for x in range(160)
    )


def run(path, threads=4):
    import torch

    verify_model(path)
    torch.set_num_threads(threads)
    start = time.perf_counter()
    player = LocalQwenPlayer(path, task="Controller smoke test: press only RIGHT for one frame.")
    load_seconds = time.perf_counter() - start
    start = time.perf_counter()
    c = core.compile_core(
        core.DEFAULT_PAGES + ((0xFE80, "ram"),),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    image = program()
    machine = Machine(c, emit(c), image, timing="reads")
    reference = oracle(image, dmg_io=True)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    setup_seconds = time.perf_counter() - start

    def instruction():
        offset = len(machine.input_trace)
        reference.bus.control = machine.host.bus_flags()
        machine.instruction()
        # This fixture has no enabled IRQ or time-varying CPU read. Apply the
        # visible peripheral state at its last bus phase before CPU comparison.
        assert not reference.ime and reference.bus.ram[0xFFFF] == 0
        when = max(
            e.cycle
            for e, _ in machine.input_trace[offset:]
            if e.source in ("compiled-read-phase", "compiled-write-phase")
        )
        for event, _ in machine.input_trace[offset:]:
            if event.address >= 0 and event.cycle <= when:
                reference.bus.ram[event.address] = event.value
        before = len(reference.bus.accesses)
        compare(list(machine.commits[-1]), reference)
        assert all(
            kind != "read" or addr < len(image) or addr in (0xFF00, 0xC000)
            for kind, addr, _ in reference.bus.accesses[before:]
        )
        for event, _ in machine.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value

    start = time.perf_counter()
    for _ in range(3):
        instruction()
    assert reference.stopped and machine.host.completed_frames == 0
    preinput_seconds = time.perf_counter() - start
    observation = observe(machine)
    start = time.perf_counter()
    action = player.choose(observation)
    choose_seconds = time.perf_counter() - start
    if action.buttons != ("RIGHT",) or action.frames != 1:
        raise AssertionError(f"pretrained controller did not follow the fixture task: {action}")
    start = time.perf_counter()
    offset = len(machine.input_trace)
    machine.set_buttons(action.mask)
    reference.stopped = False  # The identical explicit button edge wakes both.
    for event, _ in machine.input_trace[offset:]:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    goal = machine.host.completed_frames + action.frames
    enable_cycle = None
    enable_counts = None
    for _ in range(4000):
        instruction()
        if enable_cycle is None and machine.host.mirror[0xFF40] & 128:
            enable_cycle = machine.host.cycle
            enable_counts = len(machine.commits), len(machine.phase_tokens)
        if machine.host.completed_frames >= goal:
            break
    else:
        raise AssertionError("pretrained action full-frame instruction budget exceeded")
    execution_seconds = time.perf_counter() - start
    assert machine.host.mirror[0xC000] == machine.host.mirror[0xFE01] == 16
    assert machine.host.frame_cycles[0] - enable_cycle == 70224
    assert machine.host.last_frame == expected_frame()
    final_observation = observe(machine)
    assert final_observation["grid"].splitlines()[0] == "01" + "0" * 18
    trace = b"".join(t.to_bytes(2, "little") for r in machine.commits for t in r)
    phases = b"".join(
        cycle.to_bytes(8, "little") + t.to_bytes(2, "little") for cycle, t in machine.phase_tokens
    )
    frame_instructions = len(machine.commits) - enable_counts[0]
    return machine, {
        "model": MODEL,
        "revision": REVISION,
        "weights_sha256": WEIGHTS_SHA256,
        "license": "Apache-2.0",
        "language_device": str(player.model.device),
        "language_dtype": str(player.model.dtype),
        "torch_threads": threads,
        "model_load_seconds": load_seconds,
        "language_choose_seconds": choose_seconds,
        "compiled_setup_seconds": setup_seconds,
        "preinput_execution_seconds": preinput_seconds,
        "button_to_full_frame_seconds": execution_seconds,
        "action": {"buttons": list(action.buttons), "frames": action.frames},
        "instructions": len(machine.commits),
        "cpu_record_tokens": len(trace) // 2,
        "generated_bus_phase_tokens": len(machine.phase_tokens),
        "generated_tokens": len(trace) // 2 + len(machine.phase_tokens),
        "input_tokens": sum(len(t) for _, t in machine.input_trace),
        "total_t_cycles": machine.host.cycle,
        "lcd_enable_cycle": enable_cycle,
        "first_complete_frame_cycle": machine.host.frame_cycles[0],
        "frame_interval_t_cycles": 70224,
        "generated_tokens_per_frame_excluding_initialization": frame_instructions
        * (len(core.FIELDS) + 2)
        + len(machine.phase_tokens)
        - enable_counts[1],
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "phase_trace_sha256": hashlib.sha256(phases).hexdigest(),
        "frame_sha256": final_observation["screen_sha256"],
        "cpu_reference": "every commit compared exactly",
        "observation": "text shade grid, no vision or hidden CPU/RAM state",
        "ppu": "disclosed host progressive renderer, not complete fetch FIFO",
        "scope": "explicit controller task, original homebrew button-to-frame proof",
        "idle_skipping": False,
        "pretrained_fusion": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="explicit local pinned HF checkpoint directory")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    _, report = run(args.model, args.threads)
    print(json.dumps(report, indent=2))
