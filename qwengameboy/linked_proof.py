"""Private bounded proof of two isolated full-memory emitted SM83 peers."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from . import checkpoint
from .async_link import PhasedLinkedMachines
from .bootproof import new_reference, post_firmware, verified_input
from .bootstate import private_path
from .history import event_token_count
from .linked_actions import LinkedActionScript, parse_actions
from .linked_validation import LinkedValidation
from .native_runtime import native_machine
from .prepared import create
from .reference_play import write_private
from .trace_hash import cpu_trace, phase_trace


def save_private(driver, path, controller=None):
    path = private_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, scratch = tempfile.mkstemp(prefix=".qgb-linked-", dir=path.parent)
    os.close(fd)
    try:
        document = driver.snapshot()
        if controller is not None:
            document["controller"] = controller.snapshot()
        checkpoint.save_snapshot(document, scratch)
        os.chmod(scratch, 0o600)
        os.replace(scratch, path)
    finally:
        Path(scratch).unlink(missing_ok=True)


def summary(driver):
    peers = []
    for index, (m, checked) in enumerate(zip(driver.scheduler.machines, driver.checked)):
        trace_digest, _ = cpu_trace(m.commits, checked)
        phase_digest = phase_trace(m.phase_tokens)
        peers.append(
            {
                "cpu_feedback": m.vector_feedback,
                "checked_records": checked,
                "generated_records": len(m.commits),
                "checked_trace_sha256": trace_digest,
                "phase_prefix_sha256": phase_digest,
                "phase_prefix_scope": "includes any retained unfinished record",
                "generated_tokens": sum(len(r) for r in m.commits) + len(m.phase_tokens),
                "input_tokens": event_token_count(m.input_trace),
                "actual_forward_tokens": m.backend.position - m.memoized_forwards,
                "memoized_records": m.memoized_instructions,
                "memoized_forward_tokens": m.memoized_forwards,
                "halt_io_delivery": m.halt_io.snapshot() if m.halt_io is not None else None,
                "session_forward_tape": {
                    name: getattr(driver.scheduler.forward_tapes[index], name)
                    for name in (
                        "attempts",
                        "closed_periods",
                        "reused_forwards",
                        "input_misses",
                        "atomic_records",
                    )
                }
                if driver.scheduler.forward_tapes is not None
                else None,
                "completed_host_frames": m.host.completed_frames,
            }
        )
    return {
        "peers": peers,
        "t_cycles": driver.scheduler.machines[0].host.cycle,
        "cable_edges": driver.scheduler.link.edges,
        "validation": "every completed CPU record and independent bus access; unfinished records retained",
        "execution": "actual emitted weights; host PPU and bit cable disclosed",
        "cpu_dispatch": "parallel isolated phase/commit arithmetic; owning-thread hardware"
        if hasattr(driver.scheduler, "parallel_phases")
        else "parallel isolated commit arithmetic; owning-thread clock/cable"
        if hasattr(driver.scheduler, "parallel_commits")
        else "serial",
        "session_parallel_commit_batches": getattr(driver.scheduler, "parallel_commits", 0),
        "session_parallel_phase_batches": getattr(driver.scheduler, "parallel_phases", 0),
        "coefficient_lineage": driver.coefficient_lineage,
        "protocol_lineage": driver.protocol_lineage,
        "commercial_frame_or_trade_gate": "not established by a bounded prefix",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--left-name", required=True)
    p.add_argument("--right-name", required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--left-start", type=Path)
    p.add_argument("--right-start", type=Path)
    p.add_argument("--resume", type=Path)
    p.add_argument("--actions", type=Path)
    p.add_argument("--continue-actions", action="store_true")
    dispatch = p.add_mutually_exclusive_group()
    dispatch.add_argument(
        "--parallel-phases",
        action="store_true",
        help="opt-in isolated tensor phase/commit dispatch; hardware inputs/writes stay owned",
    )
    dispatch.add_argument(
        "--parallel-cpu",
        action="store_true",
        help="opt-in two-worker isolated tensor commit dispatch; clock/cable remain serial",
    )
    p.add_argument(
        "--packed-histories", action="store_true", help="lossless chunked CPU/phase trace storage"
    )
    p.add_argument(
        "--packed-events", action="store_true", help="lossless chunked host/input event storage"
    )
    p.add_argument(
        "--forward-tape", action="store_true", help="opt-in proved per-token numeric replay"
    )
    p.add_argument(
        "--atomic-records",
        action="store_true",
        help="opt-in physically closed record replay; implies --forward-tape",
    )
    p.add_argument(
        "--coalesce-halt-io",
        action="store_true",
        help="opt-in host IO delivery during emitted HALT",
    )
    p.add_argument(
        "--coalesce-halt-tima",
        action="store_true",
        help="opt-in HALT IO plus ordinary TIMA increment delivery deferral",
    )
    p.add_argument("--private-report", type=Path, required=True)
    p.add_argument("--save-state", type=Path, required=True)
    p.add_argument("--records", type=int, default=512)
    p.add_argument("--save-every", type=int, default=0)
    p.add_argument(
        "--stop-at-quiescent",
        action="store_true",
        help="stop at the first actual shared checked instruction boundary within the record budget",
    )
    args = p.parse_args()
    if bool(args.resume) == bool(args.left_start or args.right_start):
        p.error("choose a checked resume or two private prepared starts")
    if not args.resume and not (args.left_start and args.right_start):
        p.error("both prepared starts are required")
    if args.actions and args.continue_actions or args.continue_actions and not args.resume:
        p.error("choose a new paired script or resume its existing controller")
    if args.records < 1 or args.save_every < 0:
        p.error("positive record budget and nonnegative save interval required")
    for path in (
        args.left_start,
        args.right_start,
        args.resume,
        args.private_report,
        args.actions,
        args.save_state,
    ):
        if path:
            private_path(path)
    actions = parse_actions(json.loads(args.actions.read_text())) if args.actions else None
    saved = checkpoint.load_snapshot(args.resume) if args.resume else None
    if saved is not None and ("controller" in saved) != args.continue_actions:
        p.error(
            "saved paired controller requires --continue-actions; absent controllers cannot resume"
        )
    data = [verified_input(args.manifest, n) for n in (args.left_name, args.right_name)]
    sources = [args.resume] if args.resume else [args.left_start, args.right_start]
    source_hashes = []
    for path in sources:
        with path.open("rb") as handle:
            source_hashes.append(hashlib.file_digest(handle, "sha256").hexdigest())
    start = time.perf_counter()
    provenance = {
        "execution_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "runtime_source_sha256": {
            name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in (
                "linked_proof.py",
                "linked_validation.py",
                "linked_actions.py",
                "current_sample_linked.py",
                "packet_state_linked.py",
                "packet_state_boot.py",
                "packet_state.py",
                "current_sample_boot.py",
                "current_sample_state.py",
                "current_sample_weights.py",
                "async_link.py",
                "parallel_link.py",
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
                "halt_io.py",
                "halt_tima.py",
                "forward_tape.py",
                "native_backend.py",
                "tensor_kernel.c",
            )
        },
    }
    weights = checkpoint.load(args.checkpoint)
    compiled = checkpoint.descriptor(weights)
    if args.resume:
        initial, memory = post_firmware()
        machines = [native_machine(compiled, weights, d, initial, memory) for d in data]
        references = [new_reference(m, d) for m, d in zip(machines, data)]
    else:
        pairs = [
            create(compiled, weights, d, checkpoint.load_snapshot(path))
            for d, path in zip(data, (args.left_start, args.right_start))
        ]
        machines, references = map(list, zip(*pairs))
    scheduler_class = PhasedLinkedMachines
    if args.parallel_cpu or args.parallel_phases:
        from .parallel_link import ParallelCommitMachines, ParallelPhaseMachines

        scheduler_class = ParallelPhaseMachines if args.parallel_phases else ParallelCommitMachines
    driver = LinkedValidation(scheduler_class(*machines), references)
    if args.resume:
        driver.restore(saved)
    if args.packed_histories:
        for m in machines:
            m.enable_packed_histories()
    if args.packed_events:
        for m in machines:
            m.enable_packed_events()
    controller = (
        LinkedActionScript.restore(driver, saved["controller"])
        if args.continue_actions
        else LinkedActionScript(driver, actions)
        if actions is not None
        else None
    )
    if args.coalesce_halt_io:
        for m, state in zip(machines, driver.scheduler.states):
            if m.halt_io is None:
                if state["stage"] != "boundary":
                    p.error("first HALT IO admission requires complete peer boundaries")
                m.enable_halt_io()
    if args.coalesce_halt_tima:
        from .halt_tima import HaltTIMA, enable

        for m, state in zip(machines, driver.scheduler.states):
            if not isinstance(m.halt_io, HaltTIMA):
                if state["stage"] != "boundary":
                    p.error("first TIMA HALT IO admission requires complete peer boundaries")
                try:
                    enable(m)
                except ValueError as error:
                    p.error(str(error))
    if args.forward_tape or args.atomic_records:
        driver.scheduler.enable_forward_tapes(atomic=args.atomic_records)
    setup = time.perf_counter() - start
    prefix, start_cycle = driver.checked.copy(), machines[0].host.cycle
    start, saves, last_saved = time.perf_counter(), 0.0, None
    stop_reason = "record_budget"
    try:
        while sum(driver.checked) - sum(prefix) < args.records:
            if args.stop_at_quiescent:
                from .packet_state_linked import is_quiescent

                if is_quiescent(driver):
                    stop_reason = "quiescent_checked_boundary"
                    break
            if controller is not None and not controller.before_step():
                stop_reason = "action_script_complete"
                break
            completed = driver.step()
            if controller is not None:
                controller.checked_step()
            if not completed:
                stop_reason = "both_guests_stopped"
                break
            count = sum(driver.checked) - sum(prefix)
            if args.save_every and count // args.save_every != (last_saved or 0) // args.save_every:
                saving = time.perf_counter()
                save_private(driver, args.save_state, controller)
                saves += time.perf_counter() - saving
                last_saved = count
            if count % 128 < 2:
                print(
                    json.dumps({"new_checked_records": count, "t_cycles": machines[0].host.cycle}),
                    flush=True,
                )
    finally:
        if args.parallel_cpu or args.parallel_phases:
            driver.scheduler.close()
    execution = time.perf_counter() - start - saves
    if last_saved != sum(driver.checked) - sum(prefix):
        saving = time.perf_counter()
        save_private(driver, args.save_state, controller)
        saves += time.perf_counter() - saving
    report = dict(
        summary(driver),
        **provenance,
        rom_sha256=[hashlib.sha256(d).hexdigest() for d in data],
        source_sha256=source_hashes,
        setup_seconds=setup,
        execution_seconds=execution,
        snapshot_seconds=saves,
        resumed_from_checked=prefix,
        start_t_cycles=start_cycle,
        stop_reason=stop_reason,
        controller=controller.snapshot() if controller is not None else None,
        succeeded=True,
    )
    write_private(args.private_report, (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
