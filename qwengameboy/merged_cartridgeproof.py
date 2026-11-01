"""Private merged-model continuation from an already checked compiled boundary.

Commercial inputs and outputs remain outside Git. The independent scalar state
is restored only for checking after execution; it never supplies model state.
"""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
import transformers
from transformers import AutoModelForImageTextToText, AutoTokenizer

from . import checkpoint, core
from .bootproof import verified_input
from .bootstate import private_path, restore_validated
from .core_validate import compare
from .idle_cache import same_state
from .merged import MergedQwenSM83, _pack
from .mergedproof import measured
from .native_backend import library
from .player import observe
from .playerproof import MODEL, REVISION, WEIGHTS_SHA256, verify_model
from .reference_play import png
from .trace_hash import cpu_trace


def file_hash(path):
    with open(path, "rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def exact_tree(left, right):
    """Compare packed cache bits, including signed zero and array shape/dtype."""
    assert type(left) is type(right), "cache value type differs"
    if isinstance(left, np.ndarray):
        assert left.shape == right.shape and left.dtype == right.dtype
        assert left.tobytes() == right.tobytes(), "cache tensor bytes differ"
    elif isinstance(left, dict):
        assert left.keys() == right.keys()
        for key in left:
            exact_tree(left[key], right[key])
    elif isinstance(left, list):
        assert len(left) == len(right)
        for a, b in zip(left, right):
            exact_tree(a, b)
    else:
        assert left == right


def replay_tail(reference, machine, prefix, spans, edges):
    if prefix + len(spans) != len(machine.commits):
        raise ValueError("continuation spans do not cover every new retirement")
    for index, (start, end, cycle) in enumerate(spans):
        for event, _ in edges.get(index, []):
            if event.cycle != cycle:
                raise ValueError("action edge differs from its declared instruction boundary")
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
            elif event.address == -1:
                reference.bus.control = event.value
            elif event.address == -2 and event.value & 1:
                reference.stopped = False
        reference.bus.begin(machine.input_trace[start:end], cycle)
        record = list(machine.commits[prefix + index])
        compare(record, reference)
        reference.bus.finish(record[core.FIELDS.index(core.CYCLES)] % 256)
    return len(spans)


def frame_clocks(machine, records, cycle):
    """Audit reported elapsed host clocks against every physical retirement."""
    elapsed = machine.host.cycle - cycle
    retired = sum(
        record[core.FIELDS.index(core.CYCLES)] % 256 for record in machine.commits[records:]
    )
    if elapsed != retired:
        raise ValueError("frame clock interval differs from retired CPU clocks")
    return elapsed


def check_language_bank(model, provenance, language_int8):
    manifest = model.language_quantization
    if (
        model.provenance != provenance
        or model.language.device.type != "cpu"
        or model.language.dtype != torch.bfloat16
        or bool(manifest) != language_int8
    ):
        raise ValueError("cartridge proof requires the declared pinned CPU language bank")
    if language_int8:
        expected = {
            f"model.layers.{i}.mlp.{projection}"
            for i in range(model.language.config.num_hidden_layers)
            for projection in ("gate_proj", "up_proj", "down_proj")
        }
        if len(manifest) != len(expected) or set(manifest) != expected:
            raise ValueError("cartridge int8 proof admits only the complete learned MLP scope")


def compare_language_logits(actual, expected, *, lossy):
    if not torch.isfinite(actual).all() or not torch.isfinite(expected).all():
        raise AssertionError("nonfinite pretrained logit vector")
    identical = torch.equal(
        actual.contiguous().view(torch.uint8), expected.contiguous().view(torch.uint8)
    )
    if not lossy and not identical:
        raise AssertionError("stock pretrained logit bytes differ")
    if actual.argmax() != expected.argmax():
        raise AssertionError("quantized pretrained greedy choice differs from stock")
    return identical, (actual.float() - expected.float()).abs().max().item()


def run(
    bundle,
    language,
    manifest,
    name,
    source,
    work,
    source_preparation,
    *,
    turns=2,
    threads=4,
    language_int8=False,
    sameboy_sources=None,
):
    if (
        type(turns) is not int
        or not 1 <= turns <= 2
        or type(threads) is not int
        or not 1 <= threads <= 8
    ):
        raise ValueError("bounded proof requires 1..2 turns and 1..8 threads")
    if type(language_int8) is not bool:
        raise ValueError("language int8 selection must be an explicit boolean")
    if not isinstance(source_preparation, str) or not source_preparation.strip():
        raise ValueError("declare the inherited source preparation explicitly")
    if sameboy_sources is not None:
        from .sameboy_reference import verify_sources

        sameboy_sources = verify_sources(sameboy_sources)
    source, work = private_path(source), private_path(work)
    if source.is_relative_to(work) or work.exists() and any(work.iterdir()):
        raise ValueError("use an empty private work directory separate from the source checkpoint")
    work.mkdir(parents=True, mode=0o700, exist_ok=True)
    work.chmod(0o700)
    execution_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    torch.set_num_threads(threads)
    start = time.perf_counter(), time.process_time()
    source_sha = file_hash(source)
    data, cartridge_load = measured(lambda: verified_input(manifest, name))
    _, language_verify = measured(lambda: verify_model(language))
    _, native_setup = measured(library)
    model, bundle_load = measured(lambda: MergedQwenSM83.load(str(bundle)))
    provenance = {
        "model": MODEL,
        "revision": REVISION,
        "language_sha256": WEIGHTS_SHA256,
        "language_license": "Apache-2.0",
    }
    check_language_bank(model, provenance, language_int8)
    machine, attach = measured(lambda: model.attach(data, timing="reads"))
    reference, restore = measured(lambda: restore_validated(machine, data, source))
    coefficient_lineage = getattr(machine, "coefficient_lineage", None)
    protocol_lineage = getattr(machine, "protocol_lineage", None)
    if file_hash(source) != source_sha:
        raise ValueError("source checkpoint changed while restoring")
    prefix = len(machine.commits)
    phase_prefix, input_prefix = len(machine.phase_tokens), len(machine.input_trace)
    initial = {
        "instructions": prefix,
        "t_cycles": machine.host.cycle,
        "frames": machine.host.completed_frames,
        "frame_sha256": hashlib.sha256(machine.host.last_frame).hexdigest(),
    }
    tokenizer, tokenizer_load = measured(
        lambda: AutoTokenizer.from_pretrained(
            language, local_files_only=True, trust_remote_code=False
        )
    )
    setup = {
        "wall_seconds": time.perf_counter() - start[0],
        "cpu_seconds": time.process_time() - start[1],
        "scope": "imports and prior compilation excluded; cached combined file, restore and tokenizer included",
        "cartridge_load": cartridge_load,
        "language_verify": language_verify,
        "native_setup": native_setup,
        "bundle_load": bundle_load,
        "machine_attach": attach,
        "validated_restore": restore,
        "tokenizer_load": tokenizer_load,
    }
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
    spans, edges, decisions, executions, observations = [], {}, [], [], []
    load_average = list(os.getloadavg())
    model.audit_calls = []
    for turn in range(turns):
        observations.append(observe(machine))
        messages.append({"role": "user", "content": json.dumps(observations[-1])})
        offset, position = len(machine.input_trace), model.executor.position
        action, decision = measured(lambda: model.decide(tokenizer, messages))
        assert action.buttons == ("RIGHT",) and action.frames == 1
        assert len(machine.commits) == prefix + len(spans)
        edges[len(spans)] = machine.input_trace[offset:].copy()
        decision.update(model.last_generation)
        decision.update(
            action={"buttons": list(action.buttons), "frames": action.frames},
            response=model.last_response,
            cpu_position_before=position,
            cpu_position_after_bridge=model.executor.position,
        )
        messages.append({"role": "assistant", "content": model.last_response})
        decisions.append(decision)
        language_cache = [_pack(vars(layer)) for layer in model.language_cache.layers]
        records, position = len(machine.commits), model.executor.position
        frame_start_cycle, frames = machine.host.cycle, machine.host.completed_frames
        wall, cpu = time.perf_counter(), time.process_time()
        for _ in range(18000):
            offset, cycle = len(machine.input_trace), machine.host.cycle
            result = model.advance(1)
            spans.append((offset, len(machine.input_trace), cycle))
            if result is not None:
                break
        else:
            raise AssertionError("bounded cartridge-frame instruction budget exceeded")
        execution = {
            "wall_seconds": time.perf_counter() - wall,
            "cpu_seconds": time.process_time() - cpu,
            "instructions": len(machine.commits) - records,
            "physical_cpu_forwards": model.executor.position - position,
            "frame_sha256": hashlib.sha256(machine.host.last_frame).hexdigest(),
            "completed_frames": machine.host.completed_frames,
        }
        execution["t_cycles"] = frame_clocks(machine, records, frame_start_cycle)
        assert machine.host.completed_frames == frames + 1
        execution["instructions_per_wall_second"] = (
            execution["instructions"] / execution["wall_seconds"]
        )
        execution["forwards_per_wall_second"] = (
            execution["physical_cpu_forwards"] / execution["wall_seconds"]
        )
        exact_tree(language_cache, [_pack(vars(layer)) for layer in model.language_cache.layers])
        executions.append(execution)
        print(json.dumps({"turn": turn, "decision": decision, "execution": execution}), flush=True)

    audit, model.audit_calls = model.audit_calls, None
    peak_after_frames = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    snapshot_path = work / "continuation.safetensors"
    _, save_time = measured(lambda: checkpoint.save_snapshot(model.snapshot(), snapshot_path))
    saved = checkpoint.load_snapshot(snapshot_path)
    saved_frame_hash = hashlib.sha256(saved["machine"]["host"]["state"]["last_frame"]).hexdigest()
    logits = model([tokenizer.eos_token_id]).clone()
    for _ in range(8):
        offset, cycle = len(machine.input_trace), machine.host.cycle
        machine.instruction()
        spans.append((offset, len(machine.input_trace), cycle))
    wanted = machine.snapshot()

    def check_machine(m, expected):
        assert same_state(expected["cpu"], m.backend)
        assert m.backend.position == expected["cpu"]["position"]
        assert m.host.snapshot() == expected["host"]
        assert list(m.commits[prefix:]) == list(expected["commits"][prefix:])
        assert list(m.phase_tokens[phase_prefix:]) == list(expected["phase_tokens"][phase_prefix:])
        assert list(m.input_trace[input_prefix:]) == list(expected["inputs"][input_prefix:])
        assert getattr(m, "coefficient_lineage", None) == coefficient_lineage
        assert getattr(m, "protocol_lineage", None) == protocol_lineage

    model.restore(saved)
    assert torch.equal(model([tokenizer.eos_token_id]).view(torch.uint8), logits.view(torch.uint8))
    for _ in range(8):
        machine.instruction()
    check_machine(machine, wanted)
    fresh, fresh_load = measured(lambda: MergedQwenSM83.load(str(bundle)))
    fresh.attach(data, timing="reads")
    fresh.restore(saved)
    assert torch.equal(fresh([tokenizer.eos_token_id]).view(torch.uint8), logits.view(torch.uint8))
    for _ in range(8):
        fresh.machine.instruction()
    check_machine(fresh.machine, wanted)
    checked, replay_time = measured(lambda: replay_tail(reference, machine, prefix, spans, edges))
    del fresh, saved, wanted, language_cache
    gc.collect()
    stock = AutoModelForImageTextToText.from_pretrained(
        language, local_files_only=True, trust_remote_code=False, dtype=torch.bfloat16
    ).eval()
    stock_cache = None
    byte_exact, maximum_error = 0, 0.0
    with torch.inference_mode():
        for ids, actual in audit:
            output = stock(ids, past_key_values=stock_cache, use_cache=True, logits_to_keep=1)
            stock_cache = output.past_key_values
            expected = output.logits[0, -1]
            identical, error = compare_language_logits(actual, expected, lossy=language_int8)
            byte_exact += int(identical)
            maximum_error = max(maximum_error, error)
    ppu = None
    if sameboy_sources is not None:
        from .retained_ppu_check import compare_final_frame
        from .sameboy_ppu import SameBoyPPUTrace
        from .sameboy_reference import REVISION as PPU_REVISION

        host = machine.host.snapshot()["state"]
        checker = SameBoyPPUTrace(
            data,
            sameboy_sources,
            capacity=host["cycle"] // 70224 + 8,
            stat_writes="dmg" if host.get("stat_timing") == "dmg" else "raw",
        )
        try:
            trace = checker.replay(machine.phase_tokens, host["cycle"])
            ppu = {
                "revision": PPU_REVISION,
                "replay": trace,
                **compare_final_frame(host, checker.frames()),
            }
        finally:
            checker.close()
    if saved_frame_hash != hashlib.sha256(machine.host.last_frame).hexdigest():
        raise AssertionError("continuation checkpoint and exported final frame differ")
    image = png(machine.host.last_frame)
    (work / "compiled-cartridge.png").write_bytes(image)
    report = {
        "format": "qwengameboy.merged-cartridge-proof.v2",
        "succeeded": True,
        "source_checkpoint_sha256": source_sha,
        "continuation_snapshot_sha256": file_hash(snapshot_path),
        "source_checkpoint": str(source),
        "source_preparation": source_preparation,
        "initial_condition_lineage": "inherited validated compiled source; no new uninterrupted boot claim",
        "coefficient_lineage": coefficient_lineage,
        "protocol_lineage": protocol_lineage,
        "execution_commit": execution_commit,
        "source_hashes": {
            name: file_hash(Path(__file__).with_name(name))
            for name in (
                "merged_cartridgeproof.py",
                "mergedproof.py",
                "merged.py",
                "bootstate.py",
                "current_sample_boot.py",
                "packet_state_boot.py",
                "packet_state.py",
                "peripherals.py",
                "machine.py",
                "native_backend.py",
                "numpy_backend.py",
                "tensor_kernel.c",
                "halt_io.py",
                "halt_tima.py",
                "player.py",
                "playerproof.py",
                "phase_reference.py",
                "core_validate.py",
                "checkpoint.py",
                "safe_file.py",
                "retained_ppu_check.py",
                "sameboy_ppu.py",
                "sameboy_reference.py",
            )
        },
        "rom_sha256": hashlib.sha256(data).hexdigest(),
        "bundle_sha256": model.bundle_hash,
        "provenance": model.provenance,
        "initial": initial,
        "setup": setup,
        "decisions": decisions,
        "executions": executions,
        "checked_new_retirements_and_accesses": checked,
        "independent_cpu_replay": replay_time,
        "stock_logit_vectors_byte_exact": byte_exact,
        "stock_language_comparison": {
            "calls": len(audit),
            "greedy_matches": len(audit),
            "byte_exact_vectors": byte_exact,
            "max_absolute_logit_error": maximum_error,
            "comparison": "lossy learned MLP-int8 against pinned unquantized stock on the same prefix"
            if language_int8
            else "all pretrained logit bytes equal unchanged pinned stock",
        },
        "language_int8_modules": model.language_quantization,
        "language_cache_bytes_preserved_during_cpu": True,
        "continuation": "safe disk rewind and fresh combined loader: CPU bits/position, host and language logits exact",
        "continuation_save": save_time,
        "fresh_loader": fresh_load,
        "new_cpu_trace_sha256": cpu_trace(machine.commits[prefix:])[0],
        "final_frame_sha256": hashlib.sha256(machine.host.last_frame).hexdigest(),
        "image_sha256": hashlib.sha256(image).hexdigest(),
        "saved_checkpoint_frame_sha256": saved_frame_hash,
        "observations": observations,
        "independent_ppu": ppu,
        "ppu_check": "all final compiled pixel bytes equal pinned CPU-disabled PPU replay; no full timing equivalence"
        if ppu
        else "disclosed host PPU; no new independent commercial pixel/fidelity acceptance in this integration proof",
        "runtime_boundary": "one custom stream-gated combined model; actual emitted CPU forwards; no host opcode execution or numeric/token reuse; inherited HALT IO delivery preserved",
        "halt_io_delivery": None if machine.halt_io is None else machine.halt_io.snapshot(),
        "cpu_feedback": model.cpu_feedback,
        "language_device": str(model.language.device),
        "language_dtype": str(model.language.dtype),
        "cpu_representation": "exact emitted bf16 coefficients and fp32 recurrent state",
        "cpu_capability": torch.backends.cpu.get_cpu_capability(),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "peripherals": {
            "bus_start": machine.compiled.tables.get("bus_start", False),
            "lcd": machine.host.lcd_timing,
            "dma": machine.host.dma_timing,
            "stat": machine.host.stat_timing,
        },
        "threads": threads,
        "platform": platform.platform(),
        "logical_cpus": os.cpu_count(),
        "load_average_before": load_average,
        "load_average_after": list(os.getloadavg()),
        "measurement_scope": "contended functional acceptance; existing commercial jobs preserved; not an isolated latency benchmark",
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == "Darwin" else 1024),
        "peak_rss_after_timed_frames_bytes": peak_after_frames
        * (1 if platform.system() == "Darwin" else 1024),
        "peak_rss_scope": "includes setup, source histories, snapshots, fresh loader and independent stock model; not steady resident memory",
        "scope": "guided RIGHT/1 compiled cartridge continuation; no autonomous strategy, cold boot, completed battle or trade claim",
    }
    (work / "proof.json").write_text(json.dumps(report, indent=2) + "\n")
    for path in work.iterdir():
        path.chmod(0o600)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "language", "manifest", "name", "source", "work"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--source-preparation", required=True)
    parser.add_argument("--turns", type=int, default=2)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument(
        "--sameboy-sources",
        type=Path,
        help="cached pinned sources for independent final-pixel checking outside timing",
    )
    parser.add_argument(
        "--language-int8",
        action="store_true",
        help="admit only the qualified learned MLP-int8 scope; CPU stays exact",
    )
    args = parser.parse_args()
    report = run(**vars(args))
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "format",
                    "succeeded",
                    "checked_new_retirements_and_accesses",
                    "stock_logit_vectors_byte_exact",
                    "final_frame_sha256",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
