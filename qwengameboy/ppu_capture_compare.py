"""Private per-frame PPU comparison from checked generated writes, without a C CPU."""

import argparse
import hashlib
import json
from pathlib import Path

from . import checkpoint
from .bootproof import verified_input
from .bootstate import private_path
from .capture_check import CaptureCheck
from .frame_capture import file_digest
from .frame_timing import power_epoch_frames
from .reference_play import write_private
from .sameboy_ppu import SameBoyPPUTrace, generated_writes
from .sameboy_reference import REVISION

FORMAT = "qwengameboy.sameboy-ppu-captures.v1"


def comparison_binding(source_path, checked_path, source, checked, capture):
    data = checked["machine"]["program"]
    if (
        source.get("format") != "qwengameboy.reference-start.v1"
        or source.get("reference_only") is not True
        or source["recipe"]["rom_sha256"] != hashlib.sha256(data).hexdigest()
        or type(source["state"]["memory"]) is not bytes
        or len(source["state"]["memory"]) != 65536
        or checked["machine"]["host"]["state"].get("lcd_timing") != "dmg"
        or checked["machine"]["host"]["state"].get("lcd_startup") != "dmg"
    ):
        raise ValueError("PPU capture comparison requires matching prepared memory and DMG profiles")
    return {
        "source_checkpoint_sha256": file_digest(private_path(source_path)),
        "checked_checkpoint_sha256": file_digest(private_path(checked_path)),
        "rom_sha256": checked["rom_sha256"],
        "report_binding": capture.document["report_binding"],
        "capture_manifest_sha256": capture.sha256,
    }


def compare_captures(source_path, checked_path, capture_manifest, sources):
    source, checked = (
        checkpoint.load_snapshot(private_path(path)) for path in (source_path, checked_path)
    )
    capture = CaptureCheck(capture_manifest, checked_path, checked)
    binding = comparison_binding(source_path, checked_path, source, checked, capture)
    alignment = power_epoch_frames(source, checked)
    end = checked["machine"]["host"]["state"]["cycle"]
    enable = alignment["power_changes"][1]["cycle"]
    first_index = alignment["reference_off_tick_boundary"] - 1
    if min(capture.expected) < first_index:
        raise ValueError("PPU capture comparison excludes images before the generated power reset")
    # Capacity covers the complete elapsed interval, including off callbacks.
    capacity = end // 70224 + 8
    checker = SameBoyPPUTrace(
        checked["machine"]["program"],
        sources,
        capacity=capacity,
        prepared_memory=source["state"]["memory"],
        stat_writes="dmg"
        if checked["machine"]["host"]["state"].get("stat_timing") == "dmg" else "raw",
    )
    try:
        trace = checker.replay(checked["machine"]["phase_tokens"], end)
        callbacks = checker.frames()
    finally:
        checker.close()
    if trace["power_epoch"] != {
        "off_cycle": alignment["power_changes"][0]["cycle"], "enable_cycle": enable
    }:
        raise ValueError("generated PPU power writes differ from checked LCD event history")
    frames = [
        frame for frame in callbacks
        if frame["type"] == 0 and frame["lcd_enabled"] and frame["cycle"] > enable
    ]
    expected_cycles = list(range(enable + 65663, end + 1, 70224))
    if (
        [frame["cycle"] for frame in frames] != expected_cycles
        or [frame["startup_pending"] for frame in frames] != [1] + [0] * (len(frames) - 1)
        or first_index + len(frames) != alignment["captured_vblanks"]
    ):
        raise ValueError("independent PPU callback clocks/startup flags differ from declared epoch")
    for i, frame in enumerate(frames):
        index = first_index + i
        if index in capture.expected:
            entry = capture.document["frames"][index - capture.document["first_capture_index"]]
            low, high = entry["capture_cycle_bounds"]
            if not low < frame["cycle"] <= high:
                raise ValueError("independent PPU callback lies outside checked capture interval")
        capture.observe(index, frame["pixels"])
    return {
        "format": FORMAT,
        "binding": binding,
        "sameboy_revision": REVISION,
        "host_alignment": alignment,
        "ppu_replay": trace,
        "callbacks": [{k: v for k, v in frame.items() if k != "pixels"} for frame in callbacks],
        "first_post_reset_capture_index": first_index,
        "reference_pixel_sha256_by_capture": {str(i): h for i, h in capture.observed.items()},
        "captured_frames": capture.result(),
        "scope": "per-frame independent PPU proof only; generated writes and declared video/WRAM memory; no CPU execution, inferred phase, reference pixels or guest input supplied to compiled execution; preparation and final CPU/state proof remain separate",
    }


def admit_comparison(document, source_path, checked_path, source, checked, capture):
    """Bind a completed PPU receipt before exporting the original capture pixels."""
    binding = comparison_binding(source_path, checked_path, source, checked, capture)
    alignment = power_epoch_frames(source, checked)
    expected = dict(
        capture.result(), frames_compared=len(capture.pixels), pixel_match=True,
        missing_capture_indices=[], different_capture_indices=[],
    )
    end = checked["machine"]["host"]["state"]["cycle"]
    writes = generated_writes(checked["machine"]["phase_tokens"], end)
    digest = hashlib.sha256()
    for cycle, address, value in writes:
        digest.update(cycle.to_bytes(8, "little") + address.to_bytes(2, "little") + bytes([value]))
    trace = document.get("ppu_replay", {})
    if (
        document.get("format") != FORMAT
        or document.get("sameboy_revision") != REVISION
        or document.get("binding") != binding
        or document.get("host_alignment") != alignment
        or document.get("first_post_reset_capture_index")
        != alignment["reference_off_tick_boundary"] - 1
        or min(capture.expected) < alignment["reference_off_tick_boundary"] - 1
        or document.get("reference_pixel_sha256_by_capture")
        != {str(i): h for i, h in capture.expected.items()}
        or document.get("captured_frames") != expected
        or document["captured_frames"].get("pixel_match") is not True
        or any(type(document["captured_frames"].get(k)) is not int for k in ("frames", "frames_compared"))
        or trace.get("cpu_executed") is not False
        or trace.get("stat_writes", "raw") != (
            "dmg" if checked["machine"]["host"]["state"].get("stat_timing") == "dmg" else "raw"
        )
        or trace.get("t_cycles") != end
        or trace.get("generated_writes") != len(writes)
        or trace.get("generated_write_sha256") != digest.hexdigest()
        or trace.get("prepared_memory_sha256") != hashlib.sha256(source["state"]["memory"]).hexdigest()
        or trace.get("power_epoch") != {
            "off_cycle": alignment["power_changes"][0]["cycle"],
            "enable_cycle": alignment["power_changes"][1]["cycle"],
        }
    ):
        raise ValueError("review clip PPU comparison provenance/pixel agreement mismatch")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "checked", "capture-manifest", "private-report", "sameboy-sources"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    private_path(args.private_report)
    data = verified_input(args.manifest, args.name)
    checked = checkpoint.load_snapshot(private_path(args.checked))
    if checked["machine"]["program"] != data:
        parser.error("verified cartridge differs from checked program")
    del checked
    result = compare_captures(
        args.source, args.checked, args.capture_manifest, args.sameboy_sources
    )
    write_private(args.private_report, (json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result["captured_frames"]))
    if not result["captured_frames"]["pixel_match"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
