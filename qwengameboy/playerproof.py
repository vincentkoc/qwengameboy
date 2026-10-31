"""Bounded local pretrained controller smoke test, not a game-play claim."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from . import core
from .core_validate import compare, oracle
from .machine import Machine
from .player import LocalQwenPlayer, observe
from .sparse_weights import emit

MODEL = "Qwen/Qwen3.5-0.8B"
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
WEIGHTS_SHA256 = "04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696"


def verify_model(path):
    with (Path(path) / "model.safetensors-00001-of-00001.safetensors").open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise ValueError("smoke report requires the pinned public Qwen3.5-0.8B weights")


def choose_local_action(machine, path, task, threads=4):
    """Pinned, separate language context; the virtual machine stays frozen."""
    import torch

    if type(threads) is not int or threads < 1:
        raise ValueError("positive language thread count required")
    verify_model(path)
    torch.set_num_threads(threads)
    position = machine.backend.position, machine.host.cycle, len(machine.commits)
    observation = observe(machine)
    start = time.perf_counter()
    player = LocalQwenPlayer(path, task=task)
    load_seconds = time.perf_counter() - start
    start = time.perf_counter()
    action = player.choose(observation)
    choose_seconds = time.perf_counter() - start
    if position != (machine.backend.position, machine.host.cycle, len(machine.commits)):
        raise AssertionError("language selection changed the compiled machine")
    return action, {
        "model": MODEL,
        "revision": REVISION,
        "weights_sha256": WEIGHTS_SHA256,
        "license": "Apache-2.0",
        "model_load_seconds": load_seconds,
        "language_choose_seconds": choose_seconds,
        "task": task,
        "response": player.last_response,
        "observation": observation,
        "language_device": str(player.model.device),
        "language_dtype": str(player.model.dtype),
        "torch_threads": threads,
        "pretrained_fusion": False,
        "scope": "guided observable-text controller; no vision or autonomous strategy claim",
    }


def run(path, threads=4):
    import torch

    verify_model(path)
    torch.set_num_threads(threads)
    start = time.perf_counter()
    player = LocalQwenPlayer(path, task="Controller smoke test: press only RIGHT for one frame.")
    load_seconds = time.perf_counter() - start
    program = bytes([0x3E, 0x20, 0xE0, 0, 0x10, 0, 0xF0, 0, 0xE6, 15, 0xEA, 0, 0xC0, 0x10, 0])
    c = core.compile_core(bus_control=True)
    machine = Machine(c, emit(c), program, timing="mcycle")
    reference = oracle(program)

    def instruction():
        offset = len(machine.input_trace)
        reference.bus.control = machine.host.bus_flags()
        fields, control = machine.instruction()
        compare(list(machine.commits[-1]), reference)
        for event, _ in machine.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        return fields, control

    for _ in range(3):
        instruction()
    observation = observe(machine)
    start = time.perf_counter()
    action = player.choose(observation)
    choose_seconds = time.perf_counter() - start
    if action.buttons != ("RIGHT",) or action.frames != 1:
        raise AssertionError(f"pretrained controller did not follow the smoke task: {action}")
    start = time.perf_counter()
    machine.set_buttons(action.mask)
    reference.stopped = False  # The same external button edge wakes both CPUs.
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(4):
        fields, _ = instruction()
    execution_seconds = time.perf_counter() - start
    assert fields[core.A] == machine.host.mirror[0xC000] == 14
    trace = b"".join(t.to_bytes(2, "little") for r in machine.commits for t in r)
    return {
        "model": MODEL,
        "revision": REVISION,
        "weights_sha256": WEIGHTS_SHA256,
        "license": "Apache-2.0",
        "language_device": str(player.model.device),
        "language_dtype": str(player.model.dtype),
        "torch_threads": threads,
        "model_load_seconds": load_seconds,
        "language_choose_seconds": choose_seconds,
        "button_execution_seconds": execution_seconds,
        "action": {"buttons": list(action.buttons), "frames": action.frames},
        "instructions": len(machine.commits),
        "generated_tokens": len(trace) // 2,
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "guest_stored_joypad_low_nibble": machine.host.mirror[0xC000],
        "cpu_reference": "every commit compared exactly",
        "observation": "text only; no vision, hidden RAM or CPU trace",
        "scope": "controller ABI smoke; guest LCD remains off, no frame duration or gameplay claim",
        "pretrained_fusion": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="explicit local HF checkpoint directory")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    print(json.dumps(run(args.model, args.threads), indent=2))
