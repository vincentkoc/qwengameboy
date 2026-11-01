"""Pinned learned-action/frame/continuation proof with checks outside timing.

All ROM bytes are original homebrew. Work files are explicit requested proof
artifacts; no commercial inputs, paid APIs or downloads occur in this program.
"""

import argparse
import copy
import ctypes
import hashlib
import json
import os
import platform
import resource
import subprocess
import time
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForImageTextToText, AutoTokenizer

from . import checkpoint, core
from .core_validate import compare, oracle
from .idle_cache import same_state
from .merged import MergedQwenSM83
from .native_backend import library
from .phase_reference import PhaseBus
from .player import observe
from .playerframeproof import expected_frame, program
from .playerproof import MODEL, REVISION, WEIGHTS_SHA256, verify_model
from .reference_play import png


def measured(call):
    wall, cpu = time.perf_counter(), time.process_time()
    value = call()
    return value, {
        "wall_seconds": time.perf_counter() - wall,
        "cpu_seconds": time.process_time() - cpu,
    }


def replay_cpu(machine, image, spans, initial_inputs, edges):
    reference = oracle(image, mapper="mbc3", dmg_io=True)
    reference.bus = PhaseBus(
        reference.bus.rom,
        "mbc3",
        dmg_io=True,
        bus_start=machine.compiled.tables.get("bus_start", False),
    )
    for event, _ in initial_inputs:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for index, (start, end, cycle) in enumerate(spans):
        for event, _ in edges.get(index, []):
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
            reference.stopped = False  # Explicit external button edge, no CPU result.
        reference.bus.begin(machine.input_trace[start:end], cycle)
        compare(list(machine.commits[index]), reference)
        reference.bus.finish(machine.commits[index][core.FIELDS.index(core.CYCLES)] % 256)
    return len(spans)


def c_frame(image, work, *, max_steps=10000):
    library = work / "original-frame.so"
    source = Path(__file__).resolve().parents[1] / "tests/oracles/peanut_frame.c"
    subprocess.run(
        [
            "cc",
            "-O2",
            "-shared",
            "-fPIC",
            f"-DQGB_FRAME_STEPS={max_steps}",
            str(source),
            "-o",
            str(library),
        ],
        check=True,
        capture_output=True,
    )
    render = ctypes.CDLL(str(library)).render_original_buttons
    render.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint8]
    pixels = (ctypes.c_uint8 * 23040)()
    if render(image[:32768], pixels, 0xEF) != 0:
        raise AssertionError("independent C homebrew renderer failed")
    return bytes(pixels)


def run(
    language_path,
    cpu_path,
    work,
    threads=4,
    *,
    language_int8=False,
    language_int8_scope="all",
    numeric_replay=False,
    closed_loop=False,
):
    if language_int8_scope not in ("all", "mlp") or (
        not language_int8 and language_int8_scope != "all"
    ):
        raise ValueError("int8 scope requires --language-int8 and must be all or mlp")
    if numeric_replay and not closed_loop:
        raise ValueError("numeric replay proof requires the explicit closed-loop guest")
    setup_start, setup_cpu_start = time.perf_counter(), time.process_time()
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(threads)
    _, verify_time = measured(lambda: verify_model(language_path))
    _, native_setup = measured(library)
    with open(cpu_path, "rb") as source:
        cpu_sha256 = hashlib.file_digest(source, "sha256").hexdigest()
    weights, circuit_load = measured(lambda: checkpoint.load(cpu_path))
    tables = weights.machine
    if (
        tuple(map(tuple, tables.get("pages", ()))) != core.dmg_pages()
        or tables.get("rom_size") != 1 << 20
        or tables.get("mapper") != "mbc3"
        or not all(
            tables.get(k)
            for k in ("bus_control", "timed_reads", "timed_fetches", "timed_writes", "dmg_io")
        )
    ):
        raise ValueError("the proof requires full DMG memory, 1 MiB MBC3 and phased DMG I/O")
    config = weights.config
    if closed_loop and tables.get("feedback_command") is None:
        raise ValueError("closed-loop proof requires the explicit vector circuit")
    model, source_load = measured(lambda: MergedQwenSM83.from_sources(language_path, weights))
    quantization_time = None
    if language_int8:
        _, quantization_time = measured(
            lambda: model.quantize_language_int8(scope=language_int8_scope)
        )
    model.provenance = {
        "model": MODEL,
        "revision": REVISION,
        "language_sha256": WEIGHTS_SHA256,
        "language_license": "Apache-2.0",
    }
    bundle = work / "merged.safetensors"
    _, bundle_save = measured(lambda: model.save(bundle))
    del model
    import gc

    gc.collect()
    model, bundle_load = measured(lambda: MergedQwenSM83.load(str(bundle)))
    tokenizer, tokenizer_setup = measured(
        lambda: AutoTokenizer.from_pretrained(
            language_path, local_files_only=True, trust_remote_code=False
        )
    )
    image = program(closed_loop=closed_loop).ljust(1 << 20, b"\0")
    machine, machine_setup = measured(lambda: model.attach(image, timing="reads"))
    tape, tape_setup = None, None
    if numeric_replay:
        from .merged_feedback_tape import MergedFeedbackTape

        tape, tape_setup = measured(lambda: MergedFeedbackTape(model))
    load_average_before = list(os.getloadavg())
    initial_inputs = machine.input_trace.copy()
    spans, edges = [], {}

    def instruction():
        start, cycle = len(machine.input_trace), machine.host.cycle
        machine.instruction()
        spans.append((start, len(machine.input_trace), cycle))

    _, preparation = measured(lambda: [instruction() for _ in range(3)])
    setup_total = {
        "wall_seconds": time.perf_counter() - setup_start,
        "cpu_seconds": time.process_time() - setup_cpu_start,
        "scope": "run function through prepared input boundary, including bundle construction; excludes Python imports",
    }
    assert machine.commits[-1][core.FIELDS.index(core.STATUS)] % 256 & 8
    messages = [
        {
            "role": "system",
            "content": "Control the Game Boy using only the text screen observation. Return one JSON "
            'object and nothing else. Example format: {"buttons":["A"],"frames":1}. '
            "buttons is an array of names from RIGHT LEFT UP DOWN A B SELECT START. "
            "frames is a single integer from 1 through 60, never an array or string. "
            "The observation is text, not vision. Task: Controller smoke test: press only "
            "RIGHT for one frame.",
        }
    ]
    observations, decisions, executions = [], [], []
    language_tokens = []
    model.audit_calls = []
    for turn in range(2):
        observation = observe(machine)
        observations.append(observation)
        messages.append({"role": "user", "content": json.dumps(observation)})
        offset = len(machine.input_trace)
        cpu_position = model.executor.position
        previous_language = len(model.language_ids)
        action, decision = measured(lambda: model.decide(tokenizer, messages))
        assert action.buttons == ("RIGHT",) and action.frames == 1
        # Action injection can add disclosed input tokens; CPU instructions cannot run here.
        assert len(machine.commits) == len(spans)
        edges[len(spans)] = machine.input_trace[offset:].copy()
        messages.append({"role": "assistant", "content": model.last_response})
        decision.update(model.last_generation)
        decision.update(
            {
                "action": {"buttons": list(action.buttons), "frames": action.frames},
                "response": model.last_response,
                "cpu_position_before": cpu_position,
                "cpu_position_after_bridge": model.executor.position,
            }
        )
        decisions.append(decision)
        language_tokens.append(model.language_ids[previous_language:].copy())
        # Exact cache preservation check is outside measured CPU/frame execution.
        language_cache = copy.deepcopy(model.language_cache)
        start_records, start_position = len(machine.commits), model.executor.position
        start_reused = tape.reused_forwards if tape else 0
        start_wall, start_cpu = time.perf_counter(), time.process_time()
        for _ in range(12000 if closed_loop else 4000):
            start, cycle = len(machine.input_trace), machine.host.cycle
            result = model.advance(1)
            spans.append((start, len(machine.input_trace), cycle))
            if result is not None:
                break
        else:
            raise AssertionError("original homebrew full-frame instruction budget exceeded")
        wall, cpu = time.perf_counter() - start_wall, time.process_time() - start_cpu
        records = len(machine.commits) - start_records
        tokens = model.executor.position - start_position
        reused = tape.reused_forwards - start_reused if tape else 0
        executions.append(
            {
                "wall_seconds": wall,
                "cpu_seconds": cpu,
                "instructions": records,
                "cpu_forward_tokens": tokens,
                "physical_cpu_forwards": tokens - reused,
                "replayed_cpu_forwards": reused,
                "instructions_per_wall_second": records / wall,
                "cpu_tokens_per_wall_second": tokens / wall,
                "completed_frame_latency_seconds": wall,
            }
        )
        for old, new in zip(language_cache.layers, model.language_cache.layers):
            if hasattr(old, "keys"):
                assert torch.equal(old.keys, new.keys) and torch.equal(old.values, new.values)
            else:
                for key in old.conv_states:
                    assert torch.equal(old.conv_states[key], new.conv_states[key])
                    assert torch.equal(old.recurrent_states[key], new.recurrent_states[key])
        assert machine.host.last_frame == expected_frame()
        print(
            json.dumps({"turn": turn, "decision": decision, "execution": executions[-1]}),
            flush=True,
        )

    if tape and not tape.reused_forwards:
        raise AssertionError("the replay proof did not execute a physically qualified cycle")
    audit_calls, model.audit_calls = model.audit_calls, None
    peak_rss_after_timed_frames = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if platform.system() == "Darwin" else 1024
    )
    snapshot_path = work / "continuation.safetensors"
    _, snapshot_save = measured(lambda: checkpoint.save_snapshot(model.snapshot(), snapshot_path))
    saved = checkpoint.load_snapshot(snapshot_path)
    continuation_logits = model([tokenizer.eos_token_id]).clone()
    for _ in range(8):
        instruction()
    expected_cpu = model.executor.snapshot()
    expected_host = machine.host.snapshot()
    model.restore(saved)
    assert torch.equal(model([tokenizer.eos_token_id]), continuation_logits)
    for _ in range(8):
        machine.instruction()
    assert same_state(expected_cpu, model.executor)
    assert expected_cpu["position"] == model.executor.position
    assert machine.host.snapshot() == expected_host

    # A fresh loader, not just an in-memory rewind, must continue both banks.
    fresh, fresh_load = measured(lambda: MergedQwenSM83.load(str(bundle)))
    fresh.attach(image, timing="reads")
    fresh_tape = MergedFeedbackTape(fresh) if numeric_replay else None
    fresh.restore(saved)
    assert torch.equal(fresh([tokenizer.eos_token_id]), continuation_logits)
    for _ in range(8):
        fresh.machine.instruction()
    assert same_state(expected_cpu, fresh.executor)
    assert expected_cpu["position"] == fresh.executor.position
    assert fresh.machine.host.snapshot() == expected_host
    if fresh_tape:
        fresh_tape.detach()

    checked, check_time = measured(lambda: replay_cpu(machine, image, spans, initial_inputs, edges))
    assert (
        machine.host.last_frame
        == c_frame(image, work, max_steps=30000 if closed_loop else 10000)
        == expected_frame()
    )
    # The independent stock model and its memory costs stay outside frame timing.
    del fresh
    gc.collect()
    stock = AutoModelForImageTextToText.from_pretrained(
        language_path, local_files_only=True, trust_remote_code=False, dtype=torch.bfloat16
    ).eval()
    stock_cache = None
    language_max_error, greedy_matches = 0.0, 0
    with torch.inference_mode():
        for ids, logits in audit_calls:
            output = stock(ids, past_key_values=stock_cache, use_cache=True, logits_to_keep=1)
            stock_cache = output.past_key_values
            baseline = output.logits[0, -1]
            language_max_error = max(
                language_max_error, (logits.float() - baseline.float()).abs().max().item()
            )
            greedy_matches += int(logits.argmax() == baseline.argmax())
            if not language_int8:
                assert torch.equal(
                    logits.contiguous().view(torch.uint8), baseline.contiguous().view(torch.uint8)
                ), "pretrained stock logit bytes differ"
    trace = b"".join(t.to_bytes(2, "little") for record in machine.commits for t in record)
    report = {
        "format": "qwengameboy.merged-proof.v3"
        if closed_loop
        else (
            "qwengameboy.merged-proof.v2" if model.cpu_feedback else "qwengameboy.merged-proof.v1"
        ),
        "homebrew_idle_loop": "closed_nop_jr" if closed_loop else "recursive_call",
        "cpu_forward_token_counting": "logical reserved-stream calls; physical/replayed counts separate",
        "numeric_replay": None
        if tape is None
        else {
            "boundary": "literal numeric writes and generated buffers inside the owning merged CPU port; every logical forward enters its owner; no atomic record skipping",
            "counters_scope": "in-process including validation rewind; per-frame deltas are separate",
            **{
                name: getattr(tape, name)
                for name in ("closed_periods", "reused_forwards", "input_misses", "atomic_records")
            },
        },
        "cpu_feedback": model.cpu_feedback,
        "cpu_phase_feedback": bool(tables.get("phase_feedback")),
        "phase_feedback_boundary": (
            "emitted timing/ACK packet and exact generated ACK embedding; host consumes schedule"
            if tables.get("phase_feedback")
            else "serialized emitted timing/ACK tokens"
        ),
        "cpu_feedback_boundary": "model-generated inputs_embeds and canonical trace readout; emitted GDN register commit"
        if model.cpu_feedback
        else "serialized generated field tokens update emitted register heads",
        "bundle_sha256": model.bundle_hash,
        "provenance": model.provenance,
        "cpu_checkpoint_sha256": cpu_sha256,
        "source_hashes": {
            name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
            for name in (
                "merged.py",
                "mergedproof.py",
                "checkpoint.py",
                "safe_file.py",
                "language_int8.py",
                "tensor_kernel.c",
                "machine.py",
                "peripherals.py",
                "native_backend.py",
                "numpy_backend.py",
            )
            + (("feedback.py", "feedback_weights.py") if model.cpu_feedback else ())
            + (
                (
                    "playerframeproof.py",
                    "feedback_tape.py",
                    "forward_tape.py",
                    "merged_feedback_tape.py",
                )
                if closed_loop
                else ()
            )
        },
        "homebrew_sha256": hashlib.sha256(image).hexdigest(),
        "language_device": str(model.language.device),
        "language_dtype": str(model.language.dtype),
        "language_projection_precision": "symmetric per-row W8 / per-token A8 / int32 products"
        if language_int8
        else "unchanged bf16 learned projections",
        "language_int8_modules": model.language_quantization,
        "language_int8_scope": language_int8_scope if language_int8 else None,
        "storage": {
            "combined_file_bytes": bundle.stat().st_size,
            "learned_parameter_bytes": sum(
                p.numel() * p.element_size() for p in model.language.parameters()
            ),
            "learned_buffer_bytes": sum(
                p.numel() * p.element_size() for p in model.language.buffers()
            ),
            "exact_cpu_coefficient_bytes": sum(
                p.numel() * p.element_size() for p in model.circuit_blocks.buffers()
            ),
            "scope": "registered tensor payloads; native execution copies/cache also contribute to measured RSS",
        },
        "cpu_representation": "exact emitted bf16 boundaries and fp32 recurrent state",
        "cpu_hidden": config["hidden_size"],
        "cpu_layers": weights.chip_layers,
        "cpu_vocab": config["vocab_size"],
        "cpu_conv_kernel_dim": config["linear_conv_kernel_dim"],
        "cpu_memory_pages": len(tables["pages"]),
        "peripherals": {
            "bus_sampling": "start-of-M" if tables.get("bus_start", False) else "end-of-M",
            "lcd_timing": machine.host.lcd_timing,
            "dma_timing": machine.host.dma_timing,
            "stat_timing": machine.host.stat_timing,
        },
        "language_hidden": model.language.config.hidden_size,
        "language_vocab": model.cpu_offset,
        "torch_threads": threads,
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "platform": platform.platform(),
        "load_average_after": list(os.getloadavg()),
        "load_average_before": load_average_before,
        "logical_cpu_count": os.cpu_count(),
        "cpu_affinity_count": len(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else None,
        "cpu_capability": torch.backends.cpu.get_cpu_capability(),
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == "Darwin" else 1024),
        "peak_rss_after_timed_frames_bytes": peak_rss_after_timed_frames,
        "peak_rss_scope": "process high-water; includes setup and retained output logits; final peak also includes fresh loader and independent models",
        "setup": {
            "total": setup_total,
            "circuit_checkpoint_load": circuit_load,
            "native_kernel_compile_and_load": native_setup,
            "pinned_language_file_verify": verify_time,
            "language_source_load": source_load,
            "language_quantization": quantization_time,
            "bundle_save_and_hash": bundle_save,
            "bundle_load_and_hash": bundle_load,
            "machine_initialize": machine_setup,
            "cpu_replay_attach": tape_setup,
            "tokenizer_load": tokenizer_setup,
            "guest_preinput": preparation,
            "runtime_snapshot_save": snapshot_save,
            "fresh_bundle_load": fresh_load,
            "compile": "cached exact emitted checkpoint; no compilation in timed workload",
        },
        "decisions": decisions,
        "executions": executions,
        "independent_check": {
            "instructions": checked,
            "timing": check_time,
            "cpu": "every retirement and read/write phase independently replayed",
            "frame": "23040 pixels match independent pinned C and coordinate formula",
            "language": {
                "stock_call_count": len(audit_calls),
                "max_absolute_logit_error": language_max_error,
                "greedy_matches": greedy_matches,
                "comparison": "lossy int8 against pinned unquantized stock on the same token prefix"
                if language_int8
                else "all logits bit-identical to unchanged official stock pretrained Qwen",
            },
        },
        "continuation": "safe disk snapshot and fresh combined loader: exact language logits, all CPU numeric bits and host state",
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "frame_sha256": hashlib.sha256(machine.host.last_frame).hexdigest(),
        "observations": observations,
        "language_token_segments": language_tokens,
        "runtime_boundary": "custom stream-gated model; stock HF text layers, native exact tensor CPU, disclosed host peripherals",
        "scope": "two guided RIGHT decisions and original homebrew frames; no autonomous strategy, vision, cartridge boot or trading claim",
    }
    image_bytes = png(machine.host.last_frame)
    (work / "compiled-homebrew.png").write_bytes(image_bytes)
    report["image_sha256"] = hashlib.sha256(image_bytes).hexdigest()
    (work / "proof.json").write_text(json.dumps(report, indent=2) + "\n")
    if tape:
        tape.detach()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", required=True)
    parser.add_argument("--cpu", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--language-int8", action="store_true")
    parser.add_argument("--language-int8-scope", choices=("all", "mlp"), default="all")
    parser.add_argument("--closed-loop", action="store_true")
    parser.add_argument("--numeric-replay", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            run(
                args.language,
                args.cpu,
                args.work,
                args.threads,
                language_int8=args.language_int8,
                language_int8_scope=args.language_int8_scope,
                numeric_replay=args.numeric_replay,
                closed_loop=args.closed_loop,
            ),
            indent=2,
        )
    )
