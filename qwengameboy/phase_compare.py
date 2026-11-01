"""Compare checked merged field/packet proofs, including their actual PNGs."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from .bootstate import private_path
from .merged_demo import evidence


def compare(field, packet, field_image, packet_image, contention):
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("declare observed contention explicitly")
    for report, image, phase in ((field, field_image, False), (packet, packet_image, True)):
        checked = evidence(report, image)
        if (report["format"] != "qwengameboy.merged-proof.v3"
                or report.get("cpu_phase_feedback") is not phase
                or not checked["replay"] or checked["checked"] != 17632
                or checked["stock_calls"] != 28):
            raise ValueError("require complete field/packet closed-guest owned-replay proofs")
    for key in (
        "provenance", "homebrew_sha256", "homebrew_idle_loop", "trace_sha256",
        "frame_sha256", "image_sha256", "observations", "language_token_segments",
        "language_device", "language_dtype", "language_projection_precision",
        "language_int8_modules", "torch_threads", "torch_version", "transformers_version",
        "platform", "logical_cpu_count", "cpu_affinity_count", "cpu_capability",
        "cpu_representation", "cpu_memory_pages", "cpu_vocab", "peripherals", "continuation",
    ):
        if field[key] != packet[key]:
            raise ValueError(f"unmatched workload/runtime field: {key}")
    if (not field["source_hashes"] or field["source_hashes"] != packet["source_hashes"]
            or field["language_device"] != "cpu"):
        raise ValueError("require identical runtime sources and CPU execution")
    frames = []
    for index, (old, new) in enumerate(zip(field["executions"], packet["executions"], strict=True)):
        n = (8843, 8778)[index]
        if (old["instructions"] != n or new["instructions"] != n
                or old["cpu_forward_tokens"] - new["cpu_forward_tokens"] != 4 * n):
            raise ValueError("logical phase-forward reduction or fixed guest differs")
        a, b = field["decisions"][index], packet["decisions"][index]
        if any(a[k] != b[k] for k in ("action", "response", "input_tokens", "new_tokens")):
            raise ValueError("language decision workload differs")
        for run in (old, new):
            if any(type(run[k]) not in (int, float) or not math.isfinite(run[k]) or run[k] <= 0
                   for k in ("wall_seconds", "cpu_seconds")):
                raise ValueError("positive finite measured costs required")
        frames.append({"instructions": n, "field": old, "packet": new,
                       "field_decision": a, "packet_decision": b})
    means = {
        mode: {cost: sum(frame[mode][cost] for frame in frames) / 2
               for cost in ("wall_seconds", "cpu_seconds")}
        for mode in ("field", "packet")
    }
    return {
        "format": "qwengameboy.merged-phase-comparison.v1",
        "scope": "one sequential matched pair; two guided original homebrew frames per variant; no variance, cartridge or game-FPS inference",
        "contention": contention, "frames": frames, "means": means,
        "mean_frame_cpu_reduction_percent": 100 * (
            1 - means["packet"]["cpu_seconds"] / means["field"]["cpu_seconds"]
        ),
        "setup": {"field": field["setup"], "packet": packet["setup"]},
        "peak_rss_bytes": {"field": field["peak_rss_bytes"], "packet": packet["peak_rss_bytes"]},
        "rss_scope": "process high-water including checks; no model-memory savings claim",
        "trace_sha256": field["trace_sha256"], "frame_sha256": field["frame_sha256"],
        "source_hashes": field["source_hashes"],
        "independent_check": {"field": field["independent_check"],
                              "packet": packet["independent_check"]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for mode in ("field", "packet"):
        parser.add_argument("--" + mode, type=Path, required=True)
        parser.add_argument("--" + mode + "-image", type=Path, required=True)
    parser.add_argument("--contention", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    raw = [private_path(p).read_bytes() for p in (args.field, args.packet)]
    images = [private_path(p).read_bytes() for p in (args.field_image, args.packet_image)]
    result = compare(*(json.loads(value) for value in raw), *images, args.contention)
    result["proof_sha256"] = dict(zip(
        ("field", "packet"), (hashlib.sha256(value).hexdigest() for value in raw), strict=True
    ))
    target = private_path(args.report)
    target.write_text(json.dumps(result, indent=2) + "\n")
    target.chmod(0o600)
    print(json.dumps({"format": result["format"],
                      "cpu_reduction_percent": result["mean_frame_cpu_reduction_percent"]}))


if __name__ == "__main__":
    main()
