"""Qualified, disclosed reference-prepared initial conditions, never runtime CPU results."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from . import checkpoint, core
from .bootproof import validate, verified_input
from .bootstate import private_path
from .core_validate import oracle
from .native_runtime import native_machine
from .phase_reference import PhaseBus


def create(compiled, weights, data, source):
    if (
        source.get("format") != "qwengameboy.reference-start.v1"
        or source.get("reference_only") is not True
        or source["recipe"]["rom_sha256"] != hashlib.sha256(data).hexdigest()
    ):
        raise ValueError("private prepared-start provenance mismatch")
    state = source["state"]
    initial = state["registers"]
    timing = state["source_timing"]
    serial_wait = state["memory"][0xFF02] & 0x81 == 0x80
    if serial_wait and source.get("serial_never_connected") is not True:
        raise ValueError("external serial wait requires disconnected reference provenance")
    # A completed HALT, or the reference export's conservative ROM-predecessor
    # check, rules out an unobserved pending EI delay. No opcode is fetched by
    # this loader or the production host while the compiled CPU executes.
    if initial[core.STATUS] not in (1, 5) or (
        initial[core.STATUS] == 1 and source.get("ei_settled") is not True
    ):
        raise ValueError("prepared start requires HALT or a settled EI guard, with IME enabled")
    if (
        not source["recipe"]["actions"]
        or source["recipe"]["actions"][-1]["buttons"]
        or len(source["pixels"]) != 160 * 144
        or any(shade > 3 for shade in source["pixels"])
    ):
        raise ValueError(
            "prepared start requires released buttons and a complete shade input image"
        )
    machine = native_machine(
        compiled,
        weights,
        data,
        initial,
        ram_image=state["memory"],
        eram_image=state["eram"],
        host_start={
            "ly": timing["ly"],
            "lcd_dot": timing["dot"],
            "divider": timing["divider"],
            **({"serial_wait": True} if serial_wait else {}),
        },
        timing="reads",
    )
    # This image is disclosed reference input. It is not a generated frame;
    # the first partial VBlank tail must never count as a complete-frame proof.
    machine.host.last_frame = source["pixels"]
    reference = oracle(data, initial, mapper="mbc3", dmg_io=True)
    old = reference.bus
    bus = PhaseBus(
        data, "mbc3", dmg_io=True, bus_start=machine.compiled.tables.get("bus_start", False)
    )
    bus.ram[:] = machine.host.mirror
    bus.eram[:] = state["eram"]
    bus.bank, bus.ram_bank, bus.ram_enabled = old.bank, old.ram_bank, old.ram_enabled
    reference.bus = bus
    return machine, reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--private-start", type=Path, required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    parser.add_argument("--save-state", type=Path)
    parser.add_argument("--instructions", type=int, default=64)
    parser.add_argument("--idle-cache", action="store_true")
    parser.add_argument("--loop-cache", action="store_true")
    parser.add_argument("--stop-at-frame", type=int)
    parser.add_argument("--save-every", type=int, default=0)
    parser.add_argument(
        "--actions",
        type=Path,
        help="private JSON button script; resume with bootproof --continue-actions",
    )
    args = parser.parse_args()
    if args.instructions <= 0:
        parser.error("positive instruction budget required")
    if args.stop_at_frame is not None and args.stop_at_frame < 1:
        parser.error("positive completed-frame target required")
    if args.save_every < 0 or args.save_every and not args.save_state:
        parser.error("--save-every requires --save-state and a positive interval")
    actions = None
    if args.actions:
        from .action_script import parse_actions

        if args.stop_at_frame is not None:
            parser.error("--actions supplies its own frame deadlines")
        try:
            private_path(args.actions)
            actions = json.loads(args.actions.read_text())
            parse_actions(actions)
        except (OSError, ValueError, TypeError) as error:
            parser.error(str(error))
    for path in (args.private_start, args.private_report, args.save_state):
        if path:
            private_path(path)
    data = verified_input(args.manifest, args.name)
    source = checkpoint.load_snapshot(args.private_start)
    start = time.perf_counter()
    weights = checkpoint.load(args.checkpoint)
    compiled = checkpoint.descriptor(weights)
    machine, reference = create(compiled, weights, data, source)
    controller = None
    if actions is not None:
        from .action_script import ActionScript

        controller = ActionScript(machine, actions)
    setup = time.perf_counter() - start
    report = validate(
        machine,
        data,
        args.instructions,
        reference=reference,
        save_path=args.save_state,
        save_every=args.save_every,
        idle_cache=args.idle_cache,
        loop_cache=args.loop_cache,
        stop_at_frame=args.stop_at_frame,
        controller=controller,
        progress=lambda n, s: print(
            f"checked {n} prepared instructions in {s:.3f}s; T={machine.host.cycle}, "
            f"frames={machine.host.completed_frames}, memoized={machine.memoized_instructions}",
            flush=True,
        ),
    )
    report.update(
        setup_seconds=setup,
        initial_condition="reference-prepared EI-settled VBlank; not emitted boot or hardware-state restore",
        reference_recipe_summary=source["summary"],
        initial_cpu_status=source["state"]["registers"][core.STATUS],
        reference_ei_settled=source.get("ei_settled"),
        initial_ppu={
            "ly": source["state"]["source_timing"]["ly"],
            "source_timing": source["state"]["source_timing"],
        },
        initial_frame="reference input; first VBlank tail is partial",
        initial_serial={
            "mode": "unclocked external wait"
            if source["state"]["memory"][0xFF02] & 128
            else "idle",
            "received_bits": 0,
            "reference_never_connected": source.get("serial_never_connected"),
        },
        complete_new_frame_intervals=max(0, machine.host.completed_frames - 1),
        succeeded=True,
    )
    from .reference_play import write_private

    write_private(args.private_report, (json.dumps(report, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "setup_seconds",
                    "execution_seconds",
                    "instructions",
                    "generated_tokens",
                    "t_cycles",
                    "complete_new_frame_intervals",
                    "initial_condition",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
