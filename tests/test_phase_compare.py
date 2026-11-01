"""Synthetic admission tests; these numbers are not benchmark evidence."""

import copy

import pytest
from test_merged_demo import closed_report, retained  # noqa: F401

from qwengameboy.merged_demo import PHASE_BOUNDARY, SERIAL_PHASE_BOUNDARY
from qwengameboy.phase_compare import compare


def pair(report):
    closed_report(report)
    report.update(cpu_phase_feedback=False, phase_feedback_boundary=SERIAL_PHASE_BOUNDARY)
    report["independent_check"]["instructions"] = 17632
    report["independent_check"]["language"].update(stock_call_count=28, greedy_matches=28)
    report["source_hashes"] = {"merged.py": "same", "feedback.py": "same"}
    report["setup"] = {"total": {"wall_seconds": 1}}
    report["peak_rss_bytes"] = 1
    for decision, tokens in zip(report["decisions"], (582, 485), strict=True):
        decision.update(input_tokens=tokens, new_tokens=13)
    report["language_projection_precision"] = "unchanged bf16 learned projections"
    for key in ("language_token_segments", "torch_version",
                "transformers_version", "platform", "cpu_affinity_count", "cpu_capability",
                "cpu_representation", "cpu_memory_pages", "cpu_vocab", "peripherals"):
        report[key] = "same-" + key
    for frame, n in zip(report["executions"], (8843, 8778), strict=True):
        frame.update(instructions=n, cpu_forward_tokens=12*n,
                     physical_cpu_forwards=12*n-30, replayed_cpu_forwards=30)
    packet = copy.deepcopy(report)
    packet.update(cpu_phase_feedback=True, phase_feedback_boundary=PHASE_BOUNDARY)
    for frame in packet["executions"]:
        frame["cpu_forward_tokens"] -= 4 * frame["instructions"]
        frame["physical_cpu_forwards"] -= 4 * frame["instructions"]
        frame["cpu_seconds"] /= 2
        frame["wall_seconds"] /= 2
    return report, packet


def test_matched_pair_keeps_setup_and_decisions_separate(retained):  # noqa: F811
    report, image = retained
    result = compare(*pair(report), image, image, "synthetic fixture")
    assert result["mean_frame_cpu_reduction_percent"] == 50
    assert result["setup"]["field"]["total"]["wall_seconds"] == 1
    assert result["frames"][0]["packet_decision"]["action"]["frames"] == 1
    assert "no variance, cartridge or game-FPS inference" in result["scope"]


@pytest.mark.parametrize("corruption", [
    "source", "prefix", "protocol", "stock", "forwards", "pixels", "timing", "replay", "guest",
])
def test_unmatched_or_incomplete_phase_pair_rejects(retained, corruption):  # noqa: F811
    report, image = retained
    field, packet = pair(report)
    other_image = image
    if corruption == "source":
        packet["source_hashes"]["feedback.py"] = "different"
    elif corruption == "prefix":
        packet["language_token_segments"] = "different"
    elif corruption == "protocol":
        packet["cpu_phase_feedback"] = False
    elif corruption == "stock":
        packet["independent_check"]["language"]["greedy_matches"] = 27
    elif corruption == "forwards":
        packet["executions"][0]["cpu_forward_tokens"] += 1
        packet["executions"][0]["physical_cpu_forwards"] += 1
    elif corruption == "pixels":
        other_image = image[:-1]
    elif corruption == "timing":
        packet["executions"][0]["cpu_seconds"] = float("nan")
    elif corruption == "replay":
        packet["numeric_replay"]["atomic_records"] = 1
    else:
        packet["homebrew_idle_loop"] = "recursive_call"
    with pytest.raises(ValueError):
        compare(field, packet, image, other_image, "synthetic fixture")
