"""Export a privately checked prepared frame with adjacent, hash-bound provenance."""

import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

from . import checkpoint
from .action_script import completed_snapshot_actions
from .bootstate import FORMAT, private_path
from .frame_timing import power_epoch_frames
from .reference_play import png, write_private
from .trace_hash import cpu_trace, phase_trace


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def prepare_frame(
    source_path,
    checked_path,
    report_path,
    comparison_path,
    image_path,
    *,
    commit,
    execution_commit=None,
    require_nonuniform=False,
    description=None,
):
    """Validate and encode a final frame without writing either output file."""
    source_path, checked_path, report_path, comparison_path, image_path = (
        private_path(p)
        for p in (source_path, checked_path, report_path, comparison_path, image_path)
    )
    if image_path.suffix != ".png":
        raise ValueError("frame export requires a private PNG path")
    source, checked = (checkpoint.load_snapshot(p) for p in (source_path, checked_path))
    report, comparison = (json.loads(p.read_text()) for p in (report_path, comparison_path))
    host = checked["machine"]["host"]["state"]
    from .controlled_state import checked_lineage as checked_controller_lineage

    lineage = checked_controller_lineage(checked)
    if lineage is not None and any(
        json.dumps(value.get("controller_lineage"), sort_keys=True)
        != json.dumps(lineage, sort_keys=True)
        for value in (report, comparison)
    ):
        raise ValueError("compiled-frame scripted model lineage provenance mismatch")
    script_replay = None
    if "controller" in checked:
        actions = completed_snapshot_actions(
            checked["machine"],
            checked["controller"],
            controller_history=lineage["source_controller"]["completed"]
            if lineage is not None
            else None,
        )
        script_replay = {
            "mode": "completed_action_script",
            "actions": [{"buttons": list(a.buttons), "frames": a.frames} for a in actions],
            "reference_frames": sum(a.frames for a in actions),
        }
        if (
            json.dumps(report.get("action_script"), sort_keys=True)
            != json.dumps(checked["controller"], sort_keys=True)
            or any(comparison.get("input_replay", {}).get(k) != v for k, v in script_replay.items())
            or comparison.get("reference_frames_after_source") != script_replay["reference_frames"]
        ):
            raise ValueError("compiled-frame action-script provenance mismatch")
    frame = bytes(host["last_frame"])
    frame_hash = hashlib.sha256(frame).hexdigest()
    trace, _ = cpu_trace(checked["machine"]["commits"])
    phases = phase_trace(checked["machine"]["phase_tokens"])
    intervals = host["completed_frames"] - 1
    power_alignment = None
    if comparison.get("input_replay", {}).get("mode") == "released_buttons_visible_vblanks":
        replay = comparison["input_replay"]
        power_alignment = power_epoch_frames(source, checked)
        events = replay.get("reference_events", {})
        observer = replay.get("observer", {})
        if (
            script_replay
            or host["buttons"]
            or any(e.source == "joypad-wake" for e, _ in checked["machine"]["inputs"])
            or replay.get("host_alignment") != power_alignment
            or replay.get("reference_frames") != power_alignment["captured_vblanks"]
            or comparison.get("reference_frames_after_source")
            != power_alignment["captured_vblanks"]
            or replay.get("reference_off_tick_boundaries")
            != [power_alignment["reference_off_tick_boundary"]]
            or events.get("on_vblanks") != power_alignment["captured_vblanks"]
            or type(events.get("off_ticks")) is not int
            or events["off_ticks"] < 1
            or type(events.get("raw_callbacks")) is not int
            or not events["on_vblanks"]
            <= events["raw_callbacks"]
            <= events["on_vblanks"] + events["off_ticks"]
            or observer.get("hook_sites") != 2
            or observer.get("original_header_sha256") != source["recipe"]["oracle_sha256"]
            or any(
                not isinstance(observer.get(k), str)
                or len(observer[k]) != 64
                or any(c not in "0123456789abcdef" for c in observer[k])
                for k in ("instrumented_header_sha256", "observer_sha256")
            )
        ):
            raise ValueError("compiled-frame LCD power/event provenance mismatch")
    if (
        checked["format"] != FORMAT
        or source.get("format") != "qwengameboy.reference-start.v1"
        or source.get("reference_only") is not True
        or checked["rom_sha256"] != source["recipe"]["rom_sha256"]
        or hashlib.sha256(checked["machine"]["program"]).hexdigest() != checked["rom_sha256"]
        or report.get("succeeded") is not True
        or checked["checked_commits"] != len(checked["machine"]["commits"])
        or report["instructions"] != checked["checked_commits"]
        or comparison["checked_instructions"] != checked["checked_commits"]
        or report["trace_sha256"] != trace
        or report["phase_trace_sha256"] != phases
        or report["memoized_instructions"] != checked["machine"]["memoized_instructions"]
        or report["memoized_forward_tokens"] != checked["machine"]["memoized_forwards"]
        or report["actual_forward_tokens"]
        != checked["machine"]["cpu"]["position"] - checked["machine"]["memoized_forwards"]
        or not host["cycle"] == report["t_cycles"] == comparison["emitted_t_cycles"]
        or checked["cpu"]["cycles"] != host["cycle"]
        or checked["bus"]["clock"] != host["cycle"]
        or intervals < 1
        or len(host["frame_cycles"]) != host["completed_frames"]
        or (power_alignment is None and len(host["frame_hashes"]) != intervals)
        or (
            power_alignment is None
            and any(b - a != 70224 for a, b in zip(host["frame_cycles"], host["frame_cycles"][1:]))
        )
        or comparison["complete_new_frame_intervals"] != intervals
        or comparison["full_new_t_cycles"] != intervals * 70224
        or not all(
            comparison.get(k) is True for k in ("pixel_match", "markers_match", "transitions_match")
        )
        or comparison["different_pixels"] != 0
        or comparison["emitted_frame_sha256"] != frame_hash
        or comparison["reference_frame_sha256"] != frame_hash
        or host["frame_hashes"][-1] != frame_hash
        or comparison["source_frame_sha256"] != hashlib.sha256(source["pixels"]).hexdigest()
        or comparison["reference_source_summary"] != source["summary"]
    ):
        raise ValueError("compiled-frame proof provenance mismatch or incomplete comparison")
    for address, values in comparison["markers"].items():
        a = int(address, 16)
        if (
            not values["emitted"]
            == host["mirror"][a]
            == values["independent_cpu"]
            == checked["bus"]["ram"][a]
            == values["reference_c"]
        ):
            raise ValueError("compiled-frame marker provenance mismatch")
    for address, change in comparison["transitions"].items():
        if (
            change["before"] != source["state"]["memory"][int(address, 16)]
            or change["before"] != change["expected_before"]
            or change["after"] != comparison["markers"][address]
            or any(v != change["expected_after"] for v in change["after"].values())
        ):
            raise ValueError("compiled-frame transition provenance mismatch")
    if require_nonuniform and len(set(frame)) < 2:
        raise ValueError("compiled frame is uniform; a visible nonuniform frame was requested")
    encoded = png(frame)  # Checks dimensions and DMG shade range before writing.
    document = {
        "format": "qwengameboy.compiled-frame-export.v1",
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "description": description,
        "image": image_path.name,
        "width": 160,
        "height": 144,
        "png_sha256": hashlib.sha256(encoded).hexdigest(),
        "pixel_sha256": frame_hash,
        "commit": commit,
        "commit_role": "export checkpoint; execution commit is recorded separately when known",
        "execution_commit": execution_commit,
        "source_checkpoint": str(checked_path),
        "source_checkpoint_sha256": digest(checked_path),
        "render_origin": "disclosed host PPU driven by actual emitted CPU execution; newly completed frame",
        "reference_preparation": {
            "source": str(source_path),
            "sha256": digest(source_path),
            "reference_only": True,
            "frames": source["summary"]["frames"],
            "recipe_rom_sha256": source["recipe"]["rom_sha256"],
            "scope": "declared reference-prepared initial condition; source image excluded from new-frame proof",
        },
        "capture_comparison": comparison.get("captured_frames"),
        "proof_status": {
            "status": "verified compiled prepared frame",
            "report": str(report_path),
            "report_sha256": digest(report_path),
            "comparison": str(comparison_path),
            "comparison_sha256": digest(comparison_path),
            "independent_cpu": "every instruction and bus phase",
            "checked_instructions": checked["checked_commits"],
            "complete_new_frame_intervals": intervals,
            "new_frame_pixels_matched": len(frame),
            "state_bytes_matched": len(comparison["markers"]),
            "transitions": comparison["transitions"],
            "memoized_instructions": report["memoized_instructions"],
            "memoized_forward_tokens": report["memoized_forward_tokens"],
            "physical_forward_tokens": report["actual_forward_tokens"],
            "input_replay": comparison.get("input_replay", {"mode": "released_buttons"}),
        },
        "visual_status": "nonuniform"
        if len(set(frame)) > 1
        else "uniform transition or blank frame",
        "limits": [
            "reference-prepared start, not emitted boot",
            "host PPU",
            "no public publication authorized",
        ]
        + (["C VBlank versus compiled-host LY=0 input deadlines"] if script_replay else [])
        + (
            [
                "C LCD-off ticks separately observed; first-on startup and early-I/O equivalence excluded"
            ]
            if power_alignment
            else []
        )
        + (
            [
                "some intermediate captured frames differ from C; this export qualifies the final frame only"
            ]
            if comparison.get("captured_frames", {}).get("pixel_match") is False
            else []
        ),
    }
    if lineage is not None:
        document["controller_lineage"] = lineage
    return document, encoded


def export_frame(
    source_path,
    checked_path,
    report_path,
    comparison_path,
    image_path,
    *,
    commit,
    execution_commit=None,
    require_nonuniform=False,
    description=None,
):
    document, encoded = prepare_frame(
        source_path,
        checked_path,
        report_path,
        comparison_path,
        image_path,
        commit=commit,
        execution_commit=execution_commit,
        require_nonuniform=require_nonuniform,
        description=description,
    )
    image_path = private_path(image_path)
    write_private(image_path, encoded)
    write_private(image_path.with_suffix(".json"), (json.dumps(document, indent=2) + "\n").encode())
    return document


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "checked", "report", "comparison", "image"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--execution-commit")
    p.add_argument("--require-nonuniform", action="store_true")
    p.add_argument(
        "--description", help="honest caller-supplied caption, separate from proof checks"
    )
    args = p.parse_args()
    commit = subprocess.check_output(
        ["git", "-C", str(Path(__file__).resolve().parents[1]), "rev-parse", "HEAD"], text=True
    ).strip()
    document = export_frame(
        args.source,
        args.checked,
        args.report,
        args.comparison,
        args.image,
        commit=commit,
        execution_commit=args.execution_commit,
        require_nonuniform=args.require_nonuniform,
        description=args.description,
    )
    print(
        json.dumps(
            {
                "exported": document["image"],
                "proof_status": document["proof_status"]["status"],
                "visual_status": document["visual_status"],
            }
        )
    )


if __name__ == "__main__":
    main()
