"""Compare checked token/vector homebrew reports from the same runtime and host.

This derives a comparison from retained evidence; it runs no inference and does
not establish machine isolation. The caller must disclose observed contention.
"""

import argparse
import hashlib
import json
import math

from .bootstate import private_path


def compare(token, vector, contention):
    if not isinstance(contention, str) or not contention.strip():
        raise ValueError("declare observed contention explicitly")
    for report, feedback, version in ((token, False, 1), (vector, True, 2)):
        if (
            report["format"] != f"qwengameboy.merged-proof.v{version}"
            or report["cpu_feedback"] is not feedback
        ):
            raise ValueError("require checked token v1 and vector v2 reports")
        checks = report["independent_check"]
        language = checks["language"]
        if (
            checks["instructions"] != 5928
            or language["stock_call_count"] != 28
            or language["greedy_matches"] != 28
            or language["max_absolute_logit_error"] != 0
        ):
            raise ValueError("complete original homebrew and exact stock-language checks required")
        if len(report["executions"]) != 2 or len(report["decisions"]) != 2:
            raise ValueError("require both action/frame intervals")
    for key in (
        "provenance",
        "homebrew_sha256",
        "trace_sha256",
        "frame_sha256",
        "image_sha256",
        "observations",
        "language_token_segments",
        "language_device",
        "language_dtype",
        "language_projection_precision",
        "language_int8_modules",
        "torch_threads",
        "torch_version",
        "transformers_version",
        "platform",
        "logical_cpu_count",
        "cpu_affinity_count",
        "cpu_capability",
        "peripherals",
        "continuation",
    ):
        if token[key] != vector[key]:
            raise ValueError(f"unmatched workload/runtime field: {key}")
    if (
        token["language_device"] != "cpu"
        or token["language_dtype"] != "torch.bfloat16"
        or token["language_int8_modules"]
    ):
        raise ValueError("require the qualified unquantized CPU bf16 baseline")
    common = token["source_hashes"]
    if not common or any(vector["source_hashes"].get(k) != v for k, v in common.items()):
        raise ValueError("runtime source hashes differ")
    if not {"feedback.py", "feedback_weights.py"} <= vector["source_hashes"].keys():
        raise ValueError("vector projection source hashes missing")

    def ratio(left, right, key):
        a, b = left[key], right[key]
        if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in (a, b)):
            raise ValueError(f"invalid measured cost: {key}")
        return a / b

    frames = []
    for i, (old, new) in enumerate(zip(token["executions"], vector["executions"], strict=True)):
        n = old["instructions"]
        if (
            type(n) is not int
            or n <= 0
            or new["instructions"] != n
            or old["cpu_forward_tokens"] - new["cpu_forward_tokens"] != 27 * n
        ):
            raise ValueError("physical forward reduction differs from the qualified protocol")
        a, b = token["decisions"][i], vector["decisions"][i]
        for key in ("action", "response", "input_tokens", "new_tokens"):
            if a[key] != b[key]:
                raise ValueError(f"language decision workload differs: {key}")
        if a["action"] != {"buttons": ["RIGHT"], "frames": 1}:
            raise ValueError("original guided action differs")
        frames.append(
            {
                "instructions": n,
                "token_forwards": old["cpu_forward_tokens"],
                "vector_forwards": new["cpu_forward_tokens"],
                "saved_forwards": 27 * n,
                "token_frame": old,
                "vector_frame": new,
                "frame_wall_ratio_token_over_vector": ratio(old, new, "wall_seconds"),
                "frame_cpu_ratio_token_over_vector": ratio(old, new, "cpu_seconds"),
                "token_decision": a,
                "vector_decision": b,
            }
        )
    return {
        "format": "qwengameboy.merged-comparison.v1",
        "scope": "one sequential token/vector pair, two guided original homebrew frames each; no cartridge/game-FPS inference",
        "contention": contention,
        "frames": frames,
        "setup": {"token": token["setup"], "vector": vector["setup"]},
        "peak_rss_bytes": {"token": token["peak_rss_bytes"], "vector": vector["peak_rss_bytes"]},
        "trace_sha256": token["trace_sha256"],
        "frame_sha256": token["frame_sha256"],
        "independent_check": {
            "token": token["independent_check"],
            "vector": vector["independent_check"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token", required=True)
    parser.add_argument("--vector", required=True)
    parser.add_argument("--contention", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    raw = [private_path(p).read_bytes() for p in (args.token, args.vector)]
    result = compare(*(json.loads(value) for value in raw), args.contention)
    result["proof_sha256"] = dict(
        zip(("token", "vector"), (hashlib.sha256(value).hexdigest() for value in raw), strict=True)
    )
    target = private_path(args.report)
    target.write_text(json.dumps(result, indent=2) + "\n")
    target.chmod(0o600)
    print(json.dumps({"format": result["format"], "frames": len(result["frames"])}))


if __name__ == "__main__":
    main()
