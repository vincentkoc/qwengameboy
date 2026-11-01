"""Check retained merged cartridge pixels without running a CPU or language model."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

from . import checkpoint
from .bootstate import FORMAT as BOOT_FORMAT
from .bootstate import private_path
from .frame_capture import file_digest
from .reference_play import write_private
from .sameboy_ppu import SameBoyPPUTrace
from .sameboy_reference import REVISION, verify_sources


def validate_documents(source, prefix, saved, report):
    machine = saved["machine"]
    original = prefix["machine"]
    host = machine["host"]["state"]
    initial = report["initial"]
    if (
        source.get("format") != "qwengameboy.reference-start.v1"
        or source.get("reference_only") is not True
        or prefix.get("format") != BOOT_FORMAT
        or saved.get("format") != "qwengameboy.merged-routed.v1"
        or report.get("format")
        not in ("qwengameboy.merged-cartridge-proof.v1", "qwengameboy.merged-cartridge-proof.v2")
        or report.get("succeeded") is not True
        or source["recipe"]["rom_sha256"] != report["rom_sha256"]
        or hashlib.sha256(machine["program"]).hexdigest() != report["rom_sha256"]
        or original["program"] != machine["program"]
        or original["cpu"]["model_hash"] != machine["cpu"]["model_hash"]
        or initial["instructions"] != prefix["checked_commits"]
        or initial["instructions"] != len(original["commits"])
        or initial["t_cycles"] != original["host"]["state"]["cycle"]
        or initial["frames"] != original["host"]["state"]["completed_frames"]
        or host.get("lcd_timing") != "dmg"
        or host.get("lcd_startup") != "dmg"
    ):
        raise ValueError("merged PPU prepared source/prefix/proof binding differs")
    if report["format"] == "qwengameboy.merged-cartridge-proof.v2":
        from .current_sample_boot import checked_lineage

        if not (
            checked_lineage(prefix) == checked_lineage(saved) == report.get("coefficient_lineage")
        ):
            raise ValueError("merged PPU coefficient lineage differs")
        from .packet_state_boot import checked_protocol_lineage

        if not (
            checked_protocol_lineage(prefix)
            == checked_protocol_lineage(saved)
            == report.get("protocol_lineage")
        ):
            raise ValueError("merged PPU protocol lineage differs")
    for key in ("commits", "phase_tokens", "inputs"):
        before, after = original[key], machine[key]
        if len(after) < len(before) or any(
            a != b for a, b in zip(before, itertools.islice(after, len(before)))
        ):
            raise ValueError("merged PPU inherited checked history differs")
    executions = report["executions"]
    if (
        len(executions) != 2
        or sum(e["instructions"] for e in executions) + initial["instructions"]
        != len(machine["commits"])
        or sum(e["t_cycles"] for e in executions) + initial["t_cycles"] != host["cycle"]
        or [e["completed_frames"] for e in executions]
        != [initial["frames"] + 1, initial["frames"] + 2]
        or host["completed_frames"] != initial["frames"] + 2
        or report["final_frame_sha256"] != hashlib.sha256(host["last_frame"]).hexdigest()
    ):
        raise ValueError("merged PPU new frame/record/clock accounting differs")
    return machine


def compare_frames(machine, report, trace, callbacks):
    host = machine["host"]["state"]
    enable = trace["power_epoch"]["enable_cycle"]
    frames = [f for f in callbacks if f["type"] == 0 and f["lcd_enabled"] and f["cycle"] > enable]
    # These are logged capture edges, not the later LY=0 frame-completion clock.
    captures = [e.cycle for e in host["events"] if e.source == "ppu-vblank"]
    indices = [i for i, cycle in enumerate(captures) if cycle > enable]
    if (
        len(captures) != len(host["frame_hashes"])
        or len(indices) != len(frames)
        or not frames
        or [f["cycle"] for f in frames] != list(range(enable + 65663, host["cycle"] + 1, 70224))
        or [f["startup_pending"] for f in frames] != [1] + [0] * (len(frames) - 1)
        or [captures[i] for i in indices] != [f["cycle"] for f in frames]
    ):
        raise ValueError("merged PPU raw VBlank clocks/startup counts differ")
    checked = []
    for index, frame in zip(indices, frames):
        digest = hashlib.sha256(frame["pixels"]).hexdigest()
        if digest != host["frame_hashes"][index]:
            raise ValueError("merged PPU independent frame pixels differ")
        checked.append({"host_capture_index": index, "cycle": frame["cycle"], "sha256": digest})
    new = [f for f in checked if f["host_capture_index"] >= report["initial"]["frames"]]
    if (
        len(new) != 2
        or [f["sha256"] for f in new] != [e["frame_sha256"] for e in report["executions"]]
        or host["last_frame"] != frames[-1]["pixels"]
    ):
        raise ValueError("merged PPU guided frames/final pixel bytes differ")
    return {"post_reset_frames": checked, "new_guided_frames": new, "final_pixel_bytes_equal": True}


def validate_file_hashes(report, hashes):
    if len(hashes) not in (4, 5) or report["source_checkpoint_sha256"] != hashes[1]:
        raise ValueError("merged PPU frozen file hashes differ")
    if "metric_correction" in report:
        correction = report["metric_correction"]
        if not isinstance(correction, dict):
            raise ValueError("merged PPU metric-correction hashes differ")
        valid = (
            len(hashes) == 5
            and correction.get("snapshot_sha256") == hashes[2]
            and correction.get("original_report_sha256") == hashes[4]
            and correction.get("execution_changed") is False
            and report.get("continuation_snapshot_sha256", hashes[2]) == hashes[2]
        )
    else:
        valid = len(hashes) == 4 and report.get("continuation_snapshot_sha256") == hashes[2]
    if not valid:
        raise ValueError("merged PPU frozen file/metric-correction hashes differ")


def compare(source_path, prefix_path, snapshot_path, report_path, original_report_path, sources):
    paths = [
        private_path(p)
        for p in (source_path, prefix_path, snapshot_path, report_path, original_report_path)
        if p is not None
    ]
    hashes = [file_digest(p) for p in paths]
    source, prefix, saved = (checkpoint.load_snapshot(p) for p in paths[:3])
    report = json.loads(paths[3].read_text())
    validate_file_hashes(report, hashes)
    machine = validate_documents(source, prefix, saved, report)
    host = machine["host"]["state"]
    checker = SameBoyPPUTrace(
        machine["program"],
        sources,
        capacity=host["cycle"] // 70224 + 8,
        prepared_memory=source["state"]["memory"],
        stat_writes="dmg" if host.get("stat_timing") == "dmg" else "raw",
    )
    try:
        trace = checker.replay(machine["phase_tokens"], host["cycle"])
        result = compare_frames(machine, report, trace, checker.frames())
    finally:
        checker.close()
    if hashes != [file_digest(p) for p in paths]:
        raise ValueError("merged PPU frozen input changed during checking")
    return {
        "format": "qwengameboy.merged-cartridge-ppu.v1",
        "succeeded": True,
        "source_sha256": dict(
            zip(
                (
                    "reference_start",
                    "compiled_prefix",
                    "merged_snapshot",
                    "execution_report",
                    "original_report",
                ),
                hashes,
            )
        ),
        "sameboy_revision": REVISION,
        "execution_commit": report["execution_commit"],
        "verification_source_sha256": {
            name: file_digest(Path(__file__).with_name(name))
            for name in (
                "merged_ppu_check.py",
                "sameboy_ppu.py",
                "sameboy_reference.py",
                "checkpoint.py",
            )
        },
        "checked_records": len(machine["commits"]),
        "end_cycle": host["cycle"],
        "reference_preparation_frames": source["summary"]["frames"],
        "ppu_replay": trace,
        **result,
        "scope": "independent CPU-disabled PPU; emitted bus writes and declared initial memory; "
        "raw logged VBlank edges and ordinal frame hashes; final pixel bytes compared directly; "
        "no model rerun, inferred clock shift, reference pixels or CPU results supplied to execution; "
        "inherits prepared normal-evolution lineage, not uninterrupted boot or autonomous gameplay",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "prefix", "snapshot", "execution-report", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--original-report", type=Path)
    parser.add_argument("--sameboy-sources", type=Path, required=True)
    args = parser.parse_args()
    result = compare(
        args.source,
        args.prefix,
        args.snapshot,
        args.execution_report,
        args.original_report,
        verify_sources(args.sameboy_sources),
    )
    write_private(private_path(args.report), (json.dumps(result, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                "succeeded": result["succeeded"],
                "post_reset_frames": len(result["post_reset_frames"]),
                "new_guided_frames": result["new_guided_frames"],
            }
        )
    )


if __name__ == "__main__":
    main()
