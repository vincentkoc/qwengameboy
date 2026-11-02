"""Bounded private cartridge validation from a declared post-firmware state."""

import argparse
import hashlib
import json
import resource
import subprocess
import time
from pathlib import Path

from . import checkpoint
from . import core as k
from .bootstate import private_path, restore_validated, save_validated
from .core_validate import compare, oracle
from .history import event_token_count
from .native_runtime import native_machine, native_tape
from .phase_reference import PhaseBus
from .sparse_weights import emit
from .trace_hash import cpu_trace, phase_trace


def post_firmware():
    # Declared deterministic DMG entry. No boot firmware/logo/assets are seeded.
    initial = {
        k.PCLO: 0,
        k.PCHI: 1,
        k.A: 1,
        k.F: 0xB0,
        k.B: 0,
        k.C: 0x13,
        k.D: 0,
        k.E: 0xD8,
        k.H: 1,
        k.L: 0x4D,
        k.SPLO: 0xFE,
        k.SPHI: 0xFF,
        k.IF: 1,
        k.IE: 0,
    }
    memory = {
        0xFF00: 0xCF,
        0xFF02: 0x7E,
        0xFF04: 0xAB,
        0xFF07: 0xF8,
        0xFF10: 0x80,
        0xFF11: 0xBF,
        0xFF12: 0xF3,
        0xFF14: 0xBF,
        0xFF16: 0x3F,
        0xFF19: 0xBF,
        0xFF1A: 0x7F,
        0xFF1B: 0xFF,
        0xFF1C: 0x9F,
        0xFF1E: 0xBF,
        0xFF20: 0xFF,
        0xFF23: 0xBF,
        0xFF24: 0x77,
        0xFF25: 0xF3,
        0xFF26: 0xF1,
        0xFF40: 0x91,
        0xFF41: 0x86,
        0xFF47: 0xFC,
        0xFF48: 0xFF,
        0xFF49: 0xFF,
        0xFF50: 1,
    }
    return initial, memory


def verified_input(manifest, name):
    item = json.loads(Path(manifest).read_text())[name]
    data = Path(item["path"]).read_bytes()
    if len(data) != item["bytes"] or hashlib.sha1(data).hexdigest() != item["sha1"]:
        raise ValueError("private cartridge does not match supplied provenance")
    if data[0x147] != 0x13 or data[0x149] != 3 or len(data) != 32768 << data[0x148]:
        raise ValueError("proof requires MBC3 without RTC, 32 KiB RAM and matching ROM capacity")
    return data


def new_reference(machine, data):
    initial, memory = post_firmware()
    reference = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
    old = reference.bus
    bus = PhaseBus(
        data,
        "mbc3",
        dmg_io=True,
        bus_start=machine.compiled.tables.get("bus_start", False),
        lcd_power_edges=machine.compiled.tables.get("lcd_power_edges", False),
        dmg_palette_edges=machine.compiled.tables.get("dmg_palette_edges", False),
    )
    bus.ram, bus.eram = old.ram, old.eram
    reference.bus = bus
    for event, _ in machine.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    return reference


def validate(
    machine,
    data,
    instructions,
    progress=None,
    c_oracle=None,
    reference=None,
    save_path=None,
    save_every=0,
    stop_on_lcd_off=False,
    idle_cache=False,
    loop_cache=False,
    forward_tape=None,
    stop_at_frame=None,
    initial_input_offset=None,
    controller=None,
    frame_capture=None,
    memory_stop=None,
):
    if memory_stop is not None:
        from .memory_stop import MemoryStop

        if type(memory_stop) is not MemoryStop:
            raise ValueError("memory stop requires its explicit checked observation contract")
        memory_stop.bind(machine)
    if machine.vector_feedback and (idle_cache or loop_cache):
        raise ValueError(
            "vector feedback requires literal forward tape, not legacy idle/loop reuse"
        )
    if forward_tape is not None:
        from .forward_tape import ForwardTape

        if (
            not isinstance(forward_tape, ForwardTape)
            or forward_tape.machine is not machine
            or getattr(machine.backend.forward, "__self__", None) is not forward_tape
            or idle_cache
            or loop_cache
        ):
            raise ValueError("forward tape must own this machine with no other reuse policy")
    if controller is not None and (
        controller.machine is not machine
        or initial_input_offset is not None
        or c_oracle is not None
    ):
        raise ValueError("checked action script owns its machine, deadline and input offset")
    if reference is None:
        reference = new_reference(machine, data)
    bus = reference.bus
    if initial_input_offset is not None and not 0 <= initial_input_offset <= len(
        machine.input_trace
    ):
        raise ValueError("invalid initial input-trace offset")
    prefix, start_cycle = len(machine.commits), machine.host.cycle
    if frame_capture is not None:
        from .frame_capture import FrameCapture

        if not isinstance(frame_capture, FrameCapture) or save_path is None:
            raise ValueError("checked frame capture requires FrameCapture and a saved snapshot")
        frame_capture.begin(machine)
    start = time.perf_counter()
    save_seconds, last_saved = 0.0, None
    stop_reason = "instruction_budget"
    seen_lcd_on = bool(machine.host.mirror[0xFF40] & 128)
    if forward_tape is not None:
        runner = forward_tape.step
    elif loop_cache:
        from .periodic_cache import PeriodicCache

        runner = PeriodicCache(machine).step
    elif idle_cache:
        from .idle_cache import IdleCache

        runner = IdleCache(machine).step
    else:
        runner = machine.instruction
    for n in range(instructions):
        if stop_at_frame is not None and machine.host.completed_frames >= stop_at_frame:
            stop_reason = "completed_frame_target"
            break
        offset = (
            initial_input_offset
            if n == 0 and initial_input_offset is not None
            else len(machine.input_trace)
        )
        if controller is not None and not controller.before_instruction():
            stop_reason = "action_script_complete"
            break
        cycle = machine.host.cycle
        fields, _ = runner()
        bus.begin(machine.input_trace[offset:], cycle)
        for event, _ in machine.input_trace[offset:]:
            if event.address == -2:
                if event.cycle != cycle:
                    raise ValueError(
                        "controller wake must occur at the checked instruction boundary"
                    )
                reference.stopped = False
        compare(list(machine.commits[-1]), reference)
        bus.finish(fields[k.CYCLES])
        if controller is not None:
            controller.checked_instruction()
        if c_oracle:
            c_oracle.check(fields)
        if frame_capture is not None:
            frame_capture.checked(machine, reference)
        observation_matched = memory_stop is not None and memory_stop.checked(machine, reference)
        if save_path and save_every and (n + 1) % save_every == 0:
            io_start = time.perf_counter()
            save_validated(machine, reference, data, save_path, controller=controller)
            save_seconds += time.perf_counter() - io_start
            last_saved = len(machine.commits)
        if progress and (n + 1) % 64 == 0:
            progress(n + 1, time.perf_counter() - start)
        if observation_matched:
            stop_reason = "checked_memory_observation"
            break
        if fields[k.STATUS] & 8:
            stop_reason = "guest_stop"
            break
        if stop_on_lcd_off and seen_lcd_on and not machine.host.mirror[0xFF40] & 128:
            stop_reason = "guest_lcd_disabled"
            break
        if stop_at_frame is not None and machine.host.completed_frames >= stop_at_frame:
            stop_reason = "completed_frame_target"
            break
        seen_lcd_on |= bool(machine.host.mirror[0xFF40] & 128)
        if controller is not None and controller.done:
            stop_reason = "action_script_complete"
            break
    execution_seconds = time.perf_counter() - start - save_seconds
    trace_digest, cpu_tokens = cpu_trace(machine.commits)
    phase_digest = phase_trace(machine.phase_tokens)
    report = {
        "cpu_feedback": machine.vector_feedback,
        "execution_seconds": execution_seconds,
        "resumed_from_instructions": prefix,
        "new_instructions": len(machine.commits) - prefix,
        "stop_reason": stop_reason,
        "lcd_enabled": bool(machine.host.mirror[0xFF40] & 128),
        "start_t_cycles": start_cycle,
        "instructions": len(machine.commits),
        "cpu_record_tokens": cpu_tokens,
        "bus_phase_tokens": len(machine.phase_tokens),
        "generated_tokens": cpu_tokens + len(machine.phase_tokens),
        "input_tokens": event_token_count(machine.input_trace),
        "t_cycles": machine.host.cycle,
        "pc": reference.pc,
        "trace_sha256": trace_digest,
        "phase_trace_sha256": phase_digest,
        "completed_frames": machine.host.completed_frames,
        "completed_frame_cycles": machine.host.frame_cycles,
        "frame_hashes": machine.host.frame_hashes,
        "cpu_reference": "every commit; independent bus access timing, visible peripheral replay",
        "firmware": "not executed by this validator; consult initial-condition provenance",
        "initial_condition": "resumed checked snapshot" if prefix else "caller-declared state",
        "ppu": "disclosed host; image/commercial compatibility not established",
        "idle_skipping": bool(machine.memoized_instructions),
        "reuse_policy": ("atomic_record_and_token_tape" if forward_tape.atomic else "token_tape")
        if forward_tape is not None
        else "numeric_periods"
        if loop_cache
        else "fixed_point"
        if idle_cache
        else "none",
        "memoized_instructions": machine.memoized_instructions,
        "memoized_forward_tokens": machine.memoized_forwards,
        "actual_forward_tokens": machine.backend.position - machine.memoized_forwards,
        "token_accounting": "logical traces include memoized results; actual forwards include inputs/prefill",
        "independent_c_commits": c_oracle.checked if c_oracle else 0,
    }

    if getattr(machine, "coefficient_lineage", None) is not None:
        report["coefficient_lineage"] = machine.coefficient_lineage
    if getattr(machine, "protocol_lineage", None) is not None:
        report["protocol_lineage"] = machine.protocol_lineage
    if getattr(machine, "controller_lineage", None) is not None:
        report["controller_lineage"] = machine.controller_lineage
    if forward_tape is not None:
        report["session_forward_tape"] = {
            name: getattr(forward_tape, name)
            for name in (
                "attempts",
                "closed_periods",
                "reused_forwards",
                "input_misses",
                "atomic_records",
            )
        }
    report["halt_io_delivery"] = machine.halt_io.snapshot() if machine.halt_io is not None else None
    if save_path:
        if last_saved != len(machine.commits):
            start = time.perf_counter()
            save_validated(machine, reference, data, save_path, controller=controller)
            save_seconds += time.perf_counter() - start
        report["save_seconds"] = save_seconds
        report["last_saved_commits"] = len(machine.commits)
    if controller is not None:
        report["action_script"] = controller.snapshot()
    if memory_stop is not None:
        report["memory_stop"] = memory_stop.report()
    if frame_capture is not None:
        report["frame_capture"] = frame_capture.finish(report, save_path)
    return report


def validate_action(machine, data, action, instructions, **kwargs):
    """One ordinary button press and an absolute frame deadline, fully checked.

    If bounded execution stops early, continue the saved snapshot toward the
    reported deadline without repeating the action or its wake input.
    """
    from .player import Action

    if not isinstance(action, Action) or type(instructions) is not int or instructions < 1:
        raise ValueError("a validated action and positive instruction budget are required")
    if "stop_at_frame" in kwargs or "initial_input_offset" in kwargs:
        raise ValueError("a checked action owns its frame deadline and initial inputs")
    offset = len(machine.input_trace)
    target = machine.host.completed_frames + action.frames
    machine.set_buttons(action.mask)
    result = validate(
        machine, data, instructions, initial_input_offset=offset, stop_at_frame=target, **kwargs
    )
    result.update(
        action={"buttons": list(action.buttons), "frames": action.frames},
        action_target_frame=target,
        action_complete=machine.host.completed_frames >= target,
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    parser.add_argument("--instructions", type=int, default=64)
    parser.add_argument(
        "--c-oracle", action="store_true", help="also compare pinned independent C CPU/peripherals"
    )
    parser.add_argument(
        "--profile", action="store_true", help="instrument native tensor projections"
    )
    parser.add_argument("--save-state", type=Path, help="private checked-boundary snapshot")
    parser.add_argument(
        "--stop-memory",
        type=Path,
        help="private JSON WRAM expectations stable across complete frames; run bound only",
    )
    parser.add_argument("--resume", type=Path, help="resume model and independent reference")
    parser.add_argument(
        "--configure-lcd-off",
        choices=("legacy", "dmg"),
        help="select LCD clock/output profiles at an inactive checked resume boundary",
    )
    parser.add_argument(
        "--configure-stat-off",
        choices=("legacy", "dmg"),
        help="select STAT transient timing with --configure-lcd-off at the same checked boundary",
    )
    parser.add_argument(
        "--private-frames",
        type=Path,
        help="new private directory for checked VBlank PNGs; requires --save-state",
    )
    parser.add_argument(
        "--capture-limit",
        type=int,
        default=600,
        help="bounded capture prefix; execution continues after the limit",
    )
    parser.add_argument(
        "--packed-histories", action="store_true", help="lossless chunked CPU/phase trace storage"
    )
    parser.add_argument(
        "--packed-events", action="store_true", help="lossless chunked host/input event storage"
    )
    parser.add_argument(
        "--save-every", type=int, default=0, help="checked instructions per private snapshot"
    )
    parser.add_argument(
        "--stop-on-lcd-off", action="store_true", help="stop after a guest LCD-disable transition"
    )
    parser.add_argument(
        "--idle-cache", action="store_true", help="opt-in bit-proved fixed-point memoization"
    )
    parser.add_argument(
        "--forward-tape", action="store_true", help="opt-in physically proved token replay"
    )
    parser.add_argument(
        "--atomic-records",
        action="store_true",
        help="opt-in physically closed record replay; implies --forward-tape",
    )
    parser.add_argument(
        "--coalesce-halt-io",
        action="store_true",
        help="opt-in host IO delivery during emitted HALT",
    )
    parser.add_argument(
        "--coalesce-halt-tima",
        action="store_true",
        help="opt-in HALT IO plus ordinary TIMA increment delivery deferral",
    )
    parser.add_argument(
        "--loop-cache",
        action="store_true",
        help="opt-in bit-proved periods of up to sixteen records",
    )
    parser.add_argument(
        "--stop-at-frame",
        type=int,
        help="absolute host completed-frame target; prepared first tail is partial",
    )
    parser.add_argument(
        "--action", help="strict button/frame JSON; apply once, then check to its deadline"
    )
    parser.add_argument(
        "--actions", type=Path, help="private JSON array of ordinary button/frame actions"
    )
    parser.add_argument(
        "--continue-actions", action="store_true", help="resume the script embedded in --resume"
    )
    parser.add_argument(
        "--append-actions",
        action="store_true",
        help="append --actions to a completed --resume script, retaining its source/trace",
    )
    parser.add_argument(
        "--local-player", type=Path, help="explicit pinned local Qwen3.5-0.8B directory"
    )
    parser.add_argument(
        "--player-task",
        default="Controller bridge qualification: press only A for exactly one frame.",
    )
    parser.add_argument("--player-threads", type=int, default=4)
    args = parser.parse_args()
    if args.configure_stat_off is not None and (
        args.configure_lcd_off is None
        or args.configure_stat_off == "dmg"
        and args.configure_lcd_off != "dmg"
    ):
        parser.error("--configure-stat-off requires --configure-lcd-off; DMG STAT needs DMG LCD")
    if args.configure_lcd_off is not None and not args.resume:
        parser.error("--configure-lcd-off requires a checked --resume with LCD off")
    if (args.forward_tape or args.atomic_records) and (args.idle_cache or args.loop_cache):
        parser.error("forward tape cannot combine with another reuse policy")
    if args.save_every < 0 or args.save_every and not args.save_state:
        parser.error("--save-every requires --save-state and a positive interval")
    if args.private_frames and not args.save_state:
        parser.error("--private-frames requires --save-state")
    if not 1 <= args.capture_limit <= 4096:
        parser.error("--capture-limit must be in 1..4096")
    if args.instructions <= 0:
        parser.error("positive instruction budget required")
    if args.stop_at_frame is not None and args.stop_at_frame < 1:
        parser.error("positive completed-frame target required")
    memory_stop = None
    stop_bytes = None
    if args.stop_memory:
        from .memory_stop import MemoryStop

        try:
            stop_bytes = private_path(args.stop_memory).read_bytes()
            if len(stop_bytes) > 16384:
                raise ValueError("memory stop specification exceeds its byte bound")
            memory_stop = MemoryStop(json.loads(stop_bytes))
        except (OSError, ValueError, TypeError) as error:
            parser.error(str(error))
    action = None
    actions = None
    if args.append_actions and (not args.resume or not args.actions or args.continue_actions):
        parser.error("--append-actions requires --resume and --actions, not --continue-actions")
    if args.actions or args.continue_actions:
        if (
            args.action
            or args.local_player
            or args.c_oracle
            or args.actions
            and args.continue_actions
            or args.continue_actions
            and not args.resume
        ):
            parser.error("action script owns its inputs/deadlines; continuation requires --resume")
        if args.actions:
            from .action_script import parse_actions

            try:
                private_path(args.actions)
                actions = json.loads(args.actions.read_text())
                parse_actions(actions)
            except (OSError, ValueError, TypeError) as error:
                parser.error(str(error))
    if args.local_player and (args.action or args.stop_at_frame is not None or not args.resume):
        parser.error("--local-player requires --resume and supplies its own action/deadline")
    if args.action:
        from .player import Action

        if args.stop_at_frame is not None:
            parser.error("--action supplies its own frame deadline")
        try:
            action = Action.parse(args.action)
        except (ValueError, TypeError) as error:
            parser.error(str(error))
    try:
        for path in (args.private_report, args.save_state, args.resume, args.private_frames):
            if path is not None:
                private_path(path)
    except ValueError as error:
        parser.error(str(error))
    if args.resume and args.c_oracle:
        parser.error("the independent C checker does not support snapshot resume")
    data = verified_input(args.manifest, args.name)
    start = time.perf_counter()
    provenance = {
        "execution_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "runtime_source_sha256": {
            name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in (
                "bootproof.py",
                "machine.py",
                "peripherals.py",
                "native_runtime.py",
                "feedback.py",
                "feedback_tape.py",
                "history.py",
                "packed_history.py",
                "packed_events.py",
                "trace_hash.py",
                "checkpoint.py",
                "bootstate.py",
                "current_sample_boot.py",
                "packet_state_boot.py",
                "packet_state.py",
                "forward_tape.py",
                "halt_io.py",
                "halt_tima.py",
                "native_backend.py",
                "tensor_kernel.c",
                "frame_capture.py",
                "action_script.py",
                "controlled_state.py",
                "player.py",
                "memory_stop.py",
            )
        },
    }
    source_sha256 = hashlib.sha256(args.resume.read_bytes()).hexdigest() if args.resume else None
    frame_capture = None
    if args.private_frames:
        from .frame_capture import FrameCapture

        try:
            frame_capture = FrameCapture(
                args.private_frames,
                limit=args.capture_limit,
                provenance=dict(provenance, resume_source_sha256=source_sha256),
            )
        except ValueError as error:
            parser.error(str(error))
    if args.checkpoint.exists():
        weights = checkpoint.load(args.checkpoint)
        c = checkpoint.descriptor(weights)
    else:
        c = k.compile_core(k.dmg_pages(), len(data), "mbc3", True, True, True, True, True, True)
        weights = emit(c)
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        checkpoint.save(weights, args.checkpoint)
    if (
        not c.tables.get("timed_writes")
        or not c.tables.get("dmg_io")
        or c.tables.get("mapper") != "mbc3"
        or c.tables.get("rom_size") != len(data)
    ):
        raise ValueError(
            "proof requires matching MBC3 capacity, full emitted bus phases and DMG I/O"
        )
    initial, memory = post_firmware()
    machine = native_machine(c, weights, data, initial, memory)
    machine.host.divider = 0xAB00
    controller = None
    if args.resume and (args.actions or args.continue_actions):
        from .action_script import ActionScript

        reference, saved_controller = restore_validated(
            machine, data, args.resume, include_controller=True
        )
        if args.continue_actions:
            if saved_controller is None:
                parser.error("resume snapshot has no checked action script")
            controller = ActionScript.restore(machine, saved_controller)
        elif (
            saved_controller is not None
            and not ActionScript.restore(machine, saved_controller).done
        ):
            parser.error("resume the pending script before starting another")
        elif args.append_actions:
            if saved_controller is None:
                parser.error("appending requires a completed checked action script")
            controller = ActionScript.restore(machine, saved_controller)
    else:
        reference = restore_validated(machine, data, args.resume) if args.resume else None
    if args.configure_lcd_off is not None:
        try:
            declaration = machine.configure_lcd_while_off(
                timing=args.configure_lcd_off,
                startup=args.configure_lcd_off,
                stat_timing=args.configure_stat_off,
            )
        except ValueError as error:
            parser.error(str(error))
        provenance["inactive_lcd_configuration"] = declaration
        if frame_capture is not None:
            frame_capture.provenance["inactive_lcd_configuration"] = declaration
    if args.packed_histories:
        machine.enable_packed_histories()
    if args.packed_events:
        machine.enable_packed_events()
    if actions is not None:
        from .action_script import ActionScript

        controller = (
            controller.append_actions(actions)
            if args.append_actions
            else ActionScript(machine, actions)
        )
    if args.coalesce_halt_io and machine.halt_io is None:
        machine.enable_halt_io()
    if args.coalesce_halt_tima:
        from .halt_tima import HaltTIMA, enable

        if not isinstance(machine.halt_io, HaltTIMA):
            try:
                enable(machine)
            except ValueError as error:
                parser.error(str(error))
    tape = None
    if args.forward_tape or args.atomic_records:
        tape = native_tape(machine, atomic=args.atomic_records)
    setup = time.perf_counter() - start
    if frame_capture is not None:
        from .frame_capture import file_digest

        frame_capture.provenance["coefficient_checkpoint_sha256"] = file_digest(args.checkpoint)
        setup = time.perf_counter() - start
    player_report = None
    if args.local_player:
        from .playerproof import choose_local_action

        action, player_report = choose_local_action(
            machine, args.local_player, args.player_task, args.player_threads
        )
    probe = None
    c_setup = time.perf_counter()
    if args.c_oracle:
        from .cartridge_oracle import CartridgeOracle

        probe = CartridgeOracle(data, memory)
    c_setup = time.perf_counter() - c_setup
    if args.profile:
        machine.backend.profile_start()
    validation_start = time.perf_counter()
    try:
        runner = validate_action if action is not None else validate
        options = (
            {"action": action} if action is not None else {"stop_at_frame": args.stop_at_frame}
        )
        report = runner(
            machine,
            data,
            instructions=args.instructions,
            progress=lambda n, s: print(
                f"checked {n} instructions in {s:.3f}s; "
                f"T={machine.host.cycle}, frames={machine.host.completed_frames}, "
                f"memoized={machine.memoized_instructions}",
                flush=True,
            ),
            c_oracle=probe,
            reference=reference,
            save_path=args.save_state,
            save_every=args.save_every,
            stop_on_lcd_off=args.stop_on_lcd_off,
            idle_cache=args.idle_cache,
            loop_cache=args.loop_cache,
            forward_tape=tape,
            controller=controller,
            frame_capture=frame_capture,
            memory_stop=memory_stop,
            **options,
        )
    except (AssertionError, RuntimeError, ValueError) as error:
        failure = {
            "succeeded": False,
            "error": str(error),
            "error_type": type(error).__name__,
            "attempted_commits": len(machine.commits),
            "t_cycles": machine.host.cycle,
            "setup_seconds": setup,
            "c_reference_setup_seconds": c_setup,
            "execution_seconds": time.perf_counter() - validation_start,
            "independent_c_commits": probe.checked if probe else 0,
            "rom_sha1": hashlib.sha1(data).hexdigest(),
        }
        args.private_report.parent.mkdir(parents=True, exist_ok=True)
        args.private_report.write_text(json.dumps(failure, indent=2) + "\n")
        args.private_report.chmod(0o600)
        raise SystemExit("validation failed; exact comparison is in the private report") from None
    finally:
        if tape is not None:
            tape.detach()
        if probe:
            probe.close()
    if args.profile:
        report["tensor_profile"] = machine.backend.profile_stop()
    if player_report is not None:
        report["local_player"] = player_report
    if args.stop_memory:
        if args.stop_memory.read_bytes() != stop_bytes:
            raise ValueError("memory stop specification changed during execution")
        report["memory_stop"]["source_sha256"] = hashlib.sha256(stop_bytes).hexdigest()
    report.update(
        {
            "succeeded": True,
            **provenance,
            "source_sha256": source_sha256,
            "setup_seconds": setup,
            "c_reference_setup_seconds": c_setup,
            "rom_sha1": hashlib.sha1(data).hexdigest(),
            "rom_sha256": hashlib.sha256(data).hexdigest(),
            "checkpoint_bytes": args.checkpoint.stat().st_size,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }
    )
    args.private_report.parent.mkdir(parents=True, exist_ok=True)
    args.private_report.write_text(json.dumps(report, indent=2) + "\n")
    args.private_report.chmod(0o600)
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "setup_seconds",
                    "execution_seconds",
                    "instructions",
                    "new_instructions",
                    "stop_reason",
                    "generated_tokens",
                    "t_cycles",
                    "completed_frames",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
