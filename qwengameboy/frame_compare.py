"""Independent private reference replay for a newly executed prepared frame.

This checker never supplies data to the production tensor machine. C frame
boundaries have known timing differences; pixel/marker agreement is a separate
gate from the instruction/phase comparisons stored in the checked snapshot.
"""

import argparse
import hashlib
import json
from pathlib import Path

from . import checkpoint
from .action_script import completed_snapshot_actions
from .bootproof import verified_input
from .bootstate import FORMAT, private_path
from .capture_check import CaptureCheck
from .frame_timing import power_epoch_frames
from .player import Action
from .reference_play import ReferencePlay, write_private
from .reference_sources import reference_sources


def check_transitions(transitions):
    addresses = set()
    for entry in transitions:
        if (
            not isinstance(entry, (tuple, list))
            or len(entry) != 3
            or any(type(v) is not int for v in entry)
            or not 0xC000 <= entry[0] <= 0xDFFF
            or not 0 <= entry[1] <= 255
            or not 0 <= entry[2] <= 255
            or entry[1] == entry[2]
            or entry[0] in addresses
        ):
            raise ValueError(
                "transitions require unique WRAM address and distinct before/after bytes"
            )
        addresses.add(entry[0])


def parse_transition(value):
    try:
        entry = tuple(int(part, 16) for part in value.split(":"))
        check_transitions((entry,))
        return entry
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected hexadecimal WRAM:BEFORE:AFTER") from error


def compare_frame(
    data,
    source,
    checked,
    play,
    addresses=(),
    transitions=(),
    *,
    completed_script=False,
    completed_prefix=False,
    visible_vblanks=False,
    capture_manifest=None,
    checked_path=None,
):
    addresses, transitions = tuple(addresses), tuple(transitions)
    check_transitions(transitions)
    if completed_script and completed_prefix:
        raise ValueError("choose a completed script or an executed prefix, not both")
    if capture_manifest is not None and (
        completed_script or completed_prefix or "controller" in checked
    ):
        raise ValueError("captured-frame C comparison requires released buttons, not a script")
    if capture_manifest is not None and checked_path is None:
        raise ValueError("captured-frame comparison requires its saved checked snapshot")
    if visible_vblanks and (completed_script or completed_prefix or "controller" in checked):
        raise ValueError("visible VBlank comparison requires released buttons, not a script")
    actions = None
    from .controlled_state import checked_lineage as checked_controller_lineage

    lineage = checked_controller_lineage(checked)
    if "controller" in checked:
        if not (completed_script or completed_prefix):
            raise ValueError(
                "scripted snapshots require explicit --completed-script or --completed-prefix comparison"
            )
        actions = completed_snapshot_actions(
            checked["machine"],
            checked["controller"],
            controller_history=lineage["source_controller"]["completed"]
            if lineage is not None
            else None,
            allow_unstarted=completed_prefix,
        )
    elif completed_script or completed_prefix:
        raise ValueError("completed-script comparison requires a checked action script")
    elif checked.get("machine") and (
        checked["machine"]["host"]["state"]["buttons"]
        or any(event.source == "joypad-wake" for event, _ in checked["machine"]["inputs"])
    ):
        raise ValueError("button-driven comparisons require a completed checked script")
    digest = hashlib.sha256(data).hexdigest()
    if (
        source.get("format") != "qwengameboy.reference-start.v1"
        or source.get("reference_only") is not True
        or source["recipe"]["rom_sha256"] != digest
        or checked.get("format") != FORMAT
        or checked["rom_sha256"] != digest
        or checked["machine"]["program"] != data
        or checked["checked_commits"] != len(checked["machine"]["commits"])
        or play.record != source["recipe"]
        or play.summary() != source["summary"]
        or play.pixels != source["pixels"]
        or play.probe.initial_state() != source["state"]
        or ("ei_settled" in source and play.probe.ei_settled() != source["ei_settled"])
        or (
            "serial_never_connected" in source
            and play.probe.serial_never_connected() != source["serial_never_connected"]
        )
    ):
        raise ValueError("prepared frame comparison provenance mismatch")
    alignment = power_epoch_frames(source, checked) if visible_vblanks else None
    host = checked["machine"]["host"]["state"]
    if (
        host["completed_frames"] < 2
        or len(host["frame_cycles"]) != host["completed_frames"]
        or (not visible_vblanks and len(host["frame_hashes"]) != host["completed_frames"] - 1)
        or (
            not visible_vblanks
            and any(b - a != 70224 for a, b in zip(host["frame_cycles"], host["frame_cycles"][1:]))
        )
        or checked["bus"]["clock"] != host["cycle"]
        or checked["cpu"]["cycles"] != host["cycle"]
    ):
        raise ValueError("requires complete new prepared LY=0-to-LY=0 frame intervals")
    if any(type(a) is not int or not 0xC000 <= a <= 0xDFFF for a in addresses):
        raise ValueError("comparison markers must be ordinary WRAM bytes")
    addresses = tuple(dict.fromkeys((*addresses, *(a for a, _, _ in transitions))))
    # Reference VBlank-to-VBlank intervals enclose the same visible lines as
    # the emitted full LY=0-to-LY=0 intervals. Exclude the initial partial tail.
    intervals = host["completed_frames"] - 1
    capture = CaptureCheck(capture_manifest, checked_path, checked) if capture_manifest else None
    if capture and alignment and alignment["reference_off_tick_boundary"] - 1 in capture.expected:
        raise ValueError("first-on C draw suppression is outside captured-frame pixel proof")
    if visible_vblanks:
        if play.probe.frame_observation is None:
            raise ValueError("visible VBlank comparison requires the disclosed C event observer")
        stats = dict.fromkeys(("raw_callbacks", "on_vblanks", "off_ticks"), 0)
        off_boundaries = []
        for i in range(alignment["captured_vblanks"]):
            counted = play.execute_visible(Action.parse('{"buttons":[],"frames":1}'))
            if capture:
                capture.observe(i, play.pixels)
            for key in stats:
                stats[key] += counted[key]
            if counted["off_ticks"]:
                off_boundaries.append(i + 1)
        if off_boundaries != [alignment["reference_off_tick_boundary"]]:
            raise ValueError("C LCD-off ticks and generated LCD power epochs differ")
        input_replay = {
            "mode": "released_buttons_visible_vblanks",
            "reference_frames": alignment["captured_vblanks"],
            "reference_events": stats,
            "reference_off_tick_boundaries": off_boundaries,
            "host_alignment": alignment,
            "observer": play.probe.frame_observation,
        }
    elif actions is None:
        remaining = intervals
        while remaining:
            frames = 1 if capture else min(remaining, 60)
            play.execute(Action.parse(json.dumps({"buttons": [], "frames": frames})))
            remaining -= frames
            if capture:
                capture.observe(intervals - remaining - 1, play.pixels)
        input_replay = {"mode": "released_buttons", "reference_frames": intervals}
    else:
        for action in actions:
            play.execute(action)
        input_replay = {
            "mode": "completed_action_prefix" if completed_prefix else "completed_action_script",
            "actions": [{"buttons": list(a.buttons), "frames": a.frames} for a in actions],
            "reference_frames": sum(a.frames for a in actions),
            "clock_scope": "same declared buttons/frame counts; C VBlank versus compiled-host LY=0 deadlines, not equal input T-cycles",
        }
        if completed_prefix:
            input_replay["planned_actions"] = len(checked["controller"]["actions"])
            input_replay["executed_actions"] = len(actions)
            input_replay["unstarted_actions"] = len(checked["controller"]["actions"]) - len(actions)
    reference = play.probe.initial_state()
    actual = bytes(host["last_frame"])
    expected = play.pixels
    differences = [
        (i, a, b) for i, (a, b) in enumerate(zip(actual, expected, strict=True)) if a != b
    ]
    markers = {
        f"{a:04x}": {
            "emitted": host["mirror"][a],
            "independent_cpu": checked["bus"]["ram"][a],
            "reference_c": reference["memory"][a],
        }
        for a in addresses
    }
    changes = {
        f"{a:04x}": {
            "expected_before": before,
            "expected_after": after,
            "before": source["state"]["memory"][a],
            "after": markers[f"{a:04x}"],
        }
        for a, before, after in transitions
    }
    result = {
        "pixel_match": not differences,
        "different_pixels": len(differences),
        "first_differences_xy_emitted_reference": [
            [i % 160, i // 160, a, b] for i, a, b in differences[:16]
        ],
        "markers": markers,
        "markers_match": all(len(set(values.values())) == 1 for values in markers.values()),
        "transitions": changes,
        "transitions_match": all(
            change["before"] == change["expected_before"]
            and all(v == change["expected_after"] for v in change["after"].values())
            for change in changes.values()
        ),
        "emitted_frame_sha256": hashlib.sha256(actual).hexdigest(),
        "reference_frame_sha256": hashlib.sha256(expected).hexdigest(),
        "source_frame_sha256": hashlib.sha256(source["pixels"]).hexdigest(),
        "full_new_interval_t_cycles": 70224,
        "complete_new_frame_intervals": intervals,
        "full_new_t_cycles": intervals * 70224,
        "checked_instructions": checked["checked_commits"],
        "memoized_instructions": checked["machine"].get("memoized_instructions", 0),
        "emitted_t_cycles": host["cycle"],
        "reference_frames_after_source": input_replay["reference_frames"],
        "input_replay": input_replay,
        "reference_source_summary": source["summary"],
        "reference_result_summary": play.summary(),
        "reference_source_timing": source["state"]["source_timing"],
        "reference_result_timing": reference["source_timing"],
        "limits": "C early-I/O/line-overshoot timing and combined interrupt/handler step "
        "without interrupt-entry cycle charge; markers are stable boundary checks, "
        "not cycle-aligned C traces",
    }
    if capture:
        result["captured_frames"] = capture.result()
    if lineage is not None:
        result["controller_lineage"] = lineage
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--checked", type=Path, required=True)
    p.add_argument(
        "--reference-revision",
        help="full local Git commit containing the source's exact C oracle/adapter/exporter hashes",
    )
    p.add_argument(
        "--recipe",
        type=Path,
        help="optional external recipe; default uses source's embedded recipe",
    )
    p.add_argument("--private-report", type=Path, required=True)
    p.add_argument(
        "--capture-manifest",
        type=Path,
        help="optional finalized capture; check each recorded new C frame",
    )
    p.add_argument(
        "--visible-vblanks",
        action="store_true",
        help="observe C LCD-on VBlanks across one long checked LCD power cycle; released buttons only",
    )
    p.add_argument("--marker", type=lambda v: int(v, 16), action="append", default=[])
    p.add_argument("--transition", type=parse_transition, action="append", default=[])
    p.add_argument(
        "--completed-script",
        action="store_true",
        help="replay a complete checked script; C and compiled PPU frame clocks differ",
    )
    p.add_argument(
        "--completed-prefix",
        action="store_true",
        help="replay only completed checked actions; reject pending actions, retain the original plan",
    )
    args = p.parse_args()
    for path in (
        args.source,
        args.checked,
        args.recipe,
        args.private_report,
        args.capture_manifest,
    ):
        if path is not None:
            private_path(path)
    data = verified_input(args.manifest, args.name)
    source, checked = (checkpoint.load_snapshot(path) for path in (args.source, args.checked))
    with reference_sources(args.reference_revision, source) as sources:
        play = (
            ReferencePlay(
                data, args.recipe, None, oracle_sources=sources, observe_frames=args.visible_vblanks
            )
            if args.recipe
            else ReferencePlay.replay(
                data, source["recipe"], oracle_sources=sources, observe_frames=args.visible_vblanks
            )
        )
        try:
            result = compare_frame(
                data,
                source,
                checked,
                play,
                args.marker,
                args.transition,
                completed_script=args.completed_script,
                completed_prefix=args.completed_prefix,
                visible_vblanks=args.visible_vblanks,
                capture_manifest=args.capture_manifest,
                checked_path=args.checked,
            )
        finally:
            play.close()
    result["reference_source_revision"] = args.reference_revision
    write_private(args.private_report, (json.dumps(result, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                key: result[key]
                for key in ("pixel_match", "different_pixels", "markers_match", "transitions_match")
            }
        )
    )
    if (
        not result["pixel_match"]
        or not result["markers_match"]
        or not result["transitions_match"]
        or not result.get("captured_frames", {}).get("pixel_match", True)
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
