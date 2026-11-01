import copy

import pytest

from qwengameboy.merged_compare import compare


def reports():
    """Small synthetic report fields, not measured benchmark evidence."""
    token = {
        "format": "qwengameboy.merged-proof.v1",
        "cpu_feedback": False,
        "independent_check": {
            "instructions": 5928,
            "language": {
                "stock_call_count": 28,
                "greedy_matches": 28,
                "max_absolute_logit_error": 0,
            },
        },
        "source_hashes": {"merged.py": "same-source"},
        "executions": [
            {
                "instructions": n,
                "cpu_forward_tokens": 50 * n,
                "wall_seconds": 2.0,
                "cpu_seconds": 1.8,
            }
            for n in (2991, 2926)
        ],
        "decisions": [
            {
                "action": {"buttons": ["RIGHT"], "frames": 1},
                "response": "same JSON",
                "input_tokens": 582,
                "new_tokens": 13,
            }
            for _ in range(2)
        ],
        "language_device": "cpu",
        "language_dtype": "torch.bfloat16",
        "language_int8_modules": 0,
        "setup": {"total": {"wall_seconds": 1.0}},
        "peak_rss_bytes": 10,
    }
    for name in (
        "provenance",
        "homebrew_sha256",
        "trace_sha256",
        "frame_sha256",
        "image_sha256",
        "observations",
        "language_token_segments",
        "language_projection_precision",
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
        token[name] = "same-" + name
    vector = copy.deepcopy(token)
    vector.update(format="qwengameboy.merged-proof.v2", cpu_feedback=True)
    vector["source_hashes"].update(
        {"feedback.py": "projection", "feedback_weights.py": "projection"}
    )
    for frame in vector["executions"]:
        frame["cpu_forward_tokens"] -= 27 * frame["instructions"]
        frame["wall_seconds"] = 1.0
        frame["cpu_seconds"] = 0.9
    return token, vector


def test_matched_comparison_keeps_setup_and_decisions_separate_from_frames():
    token, vector = reports()
    result = compare(token, vector, "synthetic test fixture")
    assert [frame["saved_forwards"] for frame in result["frames"]] == [80757, 79002]
    assert result["frames"][0]["frame_wall_ratio_token_over_vector"] == 2.0
    assert result["setup"]["token"] == token["setup"]
    assert "no cartridge/game-FPS inference" in result["scope"]


@pytest.mark.parametrize(
    "mutation",
    [
        "runtime",
        "language-prefix",
        "source",
        "forward-count",
        "frame",
        "stock",
        "action",
        "incomplete",
        "timing",
    ],
)
def test_unmatched_or_unchecked_evidence_cannot_form_a_comparison(mutation):
    token, vector = reports()
    if mutation == "runtime":
        vector["torch_threads"] = "different"
    elif mutation == "language-prefix":
        vector["language_token_segments"] = "different"
    elif mutation == "source":
        vector["source_hashes"]["merged.py"] = "different"
    elif mutation == "forward-count":
        vector["executions"][0]["cpu_forward_tokens"] += 1
    elif mutation == "frame":
        vector["frame_sha256"] = "different"
    elif mutation == "stock":
        vector["independent_check"]["language"]["max_absolute_logit_error"] = 0.1
    elif mutation == "action":
        vector["decisions"][0]["action"]["buttons"] = ["LEFT"]
    elif mutation == "incomplete":
        vector["executions"].pop()
    else:
        vector["executions"][0]["wall_seconds"] = float("nan")
    with pytest.raises(ValueError):
        compare(token, vector, "synthetic test fixture")


def test_comparison_requires_contention_disclosure():
    with pytest.raises(ValueError, match="contention"):
        compare(*reports(), "")
