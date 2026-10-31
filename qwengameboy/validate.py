"""Differential harness; reference use is confined to this validation boundary."""

import argparse
import gc
import hashlib
import json
import platform
import resource
import tempfile
import time
from pathlib import Path

import torch

from .circuit import (
    COMMIT,
    CONTROL,
    CYCLES,
    FIELDS,
    HALT,
    MHI,
    MLO,
    MVAL,
    NOVAL,
    PCHI,
    PCLO,
    STEP,
    A,
    B,
    F,
    compile_spike,
    seed_tokens,
)
from .reference import CPU, Bus
from .weights import emit, free_run

HOME_BREW = bytes(
    [0x3E, 0, 0x06, 5, 0x80, 0x05, 0x20, 0xFC, 0xEA, 0, 0xC0, 0xAF, 0xFA, 0, 0xC0, 0x76]
)


def compare(tokens, program):
    oracle = CPU(Bus(program.ljust(0x8000, b"\0")))
    commits, pos = 0, 0
    while pos < len(tokens):
        if pos + 12 > len(tokens):
            raise AssertionError("incomplete instruction record")
        record = tokens[pos : pos + 10]
        for fam, t in zip(FIELDS, record):
            allowed = (MVAL, NOVAL) if fam == MVAL else (fam,)
            if t // 256 not in allowed:
                raise AssertionError("invalid field order")
        fields = {fam: t % 256 for fam, t in zip(FIELDS, record)}
        if tokens[pos + 10] != COMMIT:
            raise AssertionError("missing commit token")
        enabled = record[7] // 256 == MVAL
        if fields[CONTROL] not in (int(enabled), int(enabled) | 2):
            raise AssertionError("invalid control flags")
        event = oracle.step()
        actual = (
            fields[A],
            fields[B],
            fields[F],
            fields[PCLO] + 256 * fields[PCHI],
            bool(fields[CONTROL] & 2),
            fields[CYCLES],
        )
        expected = (oracle.a, oracle.b, oracle.f, oracle.pc, oracle.halted, event.cycles)
        if actual != expected:
            raise AssertionError(f"commit {commits}: {actual} != {expected}")
        writes = [(fields[MLO] + 256 * fields[MHI], fields[MVAL])] if enabled else []
        expected_writes = [(a, v) for kind, a, v in event.accesses if kind == "write"]
        if writes != expected_writes:
            raise AssertionError(f"write mismatch at commit {commits}")
        commits += 1
        expected_control = HALT if oracle.halted else STEP
        if tokens[pos + 11] != expected_control:
            raise AssertionError("invalid instruction continuation")
        pos += 12
        if oracle.halted:
            if pos != len(tokens):
                raise AssertionError("tokens after guest HALT")
            break
    if not tokens or tokens[-1] != HALT or not oracle.halted:
        raise AssertionError("run did not finish at guest HALT")
    return commits, oracle.cycles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reload", action="store_true", help="verify stock save/load fidelity")
    parser.add_argument(
        "--sparse", action="store_true", help="also compare the exact-zero sparse backend"
    )
    args = parser.parse_args()
    torch.set_num_threads(1)
    compiled = compile_spike()
    model, layout = emit(compiled)
    prompt = seed_tokens(HOME_BREW) + [STEP]
    start = time.perf_counter()
    tokens, cache = free_run(model, prompt, limit=1024)
    seconds = time.perf_counter() - start
    commits, cycles = compare(tokens, HOME_BREW)
    report = {
        "backend": "stock Qwen3_5ForCausalLM, CPU bf16, PyTorch fallback, 1 thread",
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "python": platform.python_version(),
        "torch": torch.__version__,
        "graph": compiled.graph.stats(),
        "hidden": layout.hidden,
        "parameters": sum(p.numel() for p in model.parameters()),
        "seconds": seconds,
        "tokens": len(tokens),
        "instructions": commits,
        "t_cycles": cycles,
        "tokens_per_instruction": len(tokens) / commits,
        "tokens_per_frame": None,
        "frames": None,
        "trace_sha256": hashlib.sha256(
            b"".join(t.to_bytes(2, "little") for t in tokens)
        ).hexdigest(),
        "max_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "reload_verified": False,
    }
    if args.reload:
        from transformers import Qwen3_5ForCausalLM

        # Disposable checkpoint is a required proof payload, never a repository deliverable.
        with tempfile.TemporaryDirectory(prefix="qwengameboy-fidelity-") as tmp:
            model.save_pretrained(tmp)
            report["checkpoint_bytes"] = sum(p.stat().st_size for p in Path(tmp).iterdir())
            del model, cache
            gc.collect()
            loaded = Qwen3_5ForCausalLM.from_pretrained(
                tmp, local_files_only=True, dtype=torch.bfloat16
            )
            replay, _ = free_run(loaded, prompt, limit=1024)
            if replay != tokens:
                raise AssertionError("stock checkpoint reload changed generated trace")
            report["reload_verified"] = True
    if args.sparse:
        from .sparse import compact

        active_model = loaded if args.reload else model
        report["sparse"] = compact(active_model)
        start = time.perf_counter()
        replay, _ = free_run(active_model, prompt, limit=1024)
        report["sparse"]["seconds"] = time.perf_counter() - start
        if replay != tokens:
            raise AssertionError("sparse backend changed emitted trace")
        report["sparse"]["trace_identical"] = True
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
