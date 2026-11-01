"""Independent final-pixel check of a retained CPU-checked machine boundary."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from . import checkpoint
from .bootstate import FORMAT, private_path
from .frame_capture import file_digest
from .reference_play import png, write_private
from .sameboy_ppu import SameBoyPPUTrace
from .sameboy_reference import REVISION, verify_sources
from .trace_hash import cpu_trace, phase_trace


def validate_snapshot(saved, report):
    machine = saved["machine"]
    host = machine["host"]["state"]
    digest, count = cpu_trace(machine["commits"])
    if (
        saved.get("format") != FORMAT
        or report.get("succeeded") is not True
        or saved["rom_sha256"] != hashlib.sha256(machine["program"]).hexdigest()
        or saved["rom_sha256"] != report["rom_sha256"]
        or saved["checked_commits"] != len(machine["commits"])
        or saved["checked_commits"] != report["instructions"]
        or saved["cpu"]["cycles"] != host["cycle"]
        or saved["bus"]["clock"] != host["cycle"]
        or host["cycle"] != report["t_cycles"]
        or digest != report["trace_sha256"]
        or count != report["cpu_record_tokens"]
        or phase_trace(machine["phase_tokens"]) != report["phase_trace_sha256"]
        or host["completed_frames"] != report["completed_frames"]
        or host["frame_hashes"] != report["frame_hashes"]
        or not host["frame_hashes"]
        or len(host["last_frame"]) != 23040
        or hashlib.sha256(host["last_frame"]).hexdigest() != host["frame_hashes"][-1]
    ):
        raise ValueError("retained PPU checked CPU/phase/frame provenance differs")
    from .controlled_state import checked_lineage as checked_controller_lineage
    from .current_sample_boot import checked_lineage
    from .packet_state_boot import checked_protocol_lineage

    for name, admit in (
        ("coefficient_lineage", checked_lineage),
        ("protocol_lineage", checked_protocol_lineage),
        ("controller_lineage", checked_controller_lineage),
    ):
        lineage = admit(saved)
        if json.dumps(lineage, sort_keys=True) != json.dumps(report.get(name), sort_keys=True):
            raise ValueError("retained PPU model lineage differs from the CPU report")
    return machine


def validate_implementation(report):
    """Verify recorded runtime bytes against their declared local Git commit."""
    hashes = report.get("runtime_source_sha256")
    if hashes is None:
        return {"status": "runtime source hashes absent from historical CPU report"}
    commit = report.get("execution_commit")
    if (
        not isinstance(commit, str)
        or not re.fullmatch(r"[0-9a-f]{40}", commit)
        or not isinstance(hashes, dict)
        or not hashes
    ):
        raise ValueError("retained PPU execution implementation identity is invalid")
    repo = Path(__file__).resolve().parents[1]
    for name, digest in hashes.items():
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[A-Za-z0-9_]+\.(py|c)", name)
            or not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise ValueError("retained PPU execution source identity is invalid")
        try:
            data = subprocess.check_output(
                ["git", "show", f"{commit}:qwengameboy/{name}"],
                cwd=repo,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError as error:
            raise ValueError(
                "retained PPU execution source is unavailable at its commit"
            ) from error
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("retained PPU execution source differs from its declared commit")
    return {
        "status": "all recorded runtime source hashes verified against execution commit",
        "execution_commit": commit,
        "verified_files": len(hashes),
        "source_sha256": hashes,
    }


def compare_final_frame(host, callbacks):
    frames = [
        f for f in callbacks if f["type"] == 0 and f["lcd_enabled"] and f["cycle"] <= host["cycle"]
    ]
    captures = [e.cycle for e in host["events"] if e.source == "ppu-vblank"]
    if not frames or not captures:
        raise ValueError("retained PPU has no completed enabled capture")
    # Select the last completed frame at the fixed saved clock, never by pixels.
    final = frames[-1]
    differences = sum(a != b for a, b in zip(host["last_frame"], final["pixels"]))
    if len(final["pixels"]) != 23040 or differences:
        raise ValueError("retained PPU final pixel bytes differ")
    return {
        "pixel_match": True,
        "different_pixels": differences,
        "pixel_sha256": hashlib.sha256(final["pixels"]).hexdigest(),
        "host_last_capture_cycle": captures[-1],
        "c_last_capture_cycle": final["cycle"],
        "final_capture_clocks_equal": captures[-1] == final["cycle"],
        "host_completed_frames": host["completed_frames"],
        "c_normal_callbacks": len(frames),
        "timing_equivalence": False,
        "selection": "last enabled normal callback at the fixed checked end clock; no image search",
    }


def compare(snapshot_path, report_path, sources):
    snapshot_path, report_path = (private_path(p) for p in (snapshot_path, report_path))
    hashes = [file_digest(p) for p in (snapshot_path, report_path)]
    saved = checkpoint.load_snapshot(snapshot_path)
    report = json.loads(report_path.read_text())
    machine = validate_snapshot(saved, report)
    implementation = validate_implementation(report)
    host = machine["host"]["state"]
    checker = SameBoyPPUTrace(
        machine["program"],
        sources,
        capacity=host["cycle"] // 70224 + 8,
        stat_writes="dmg" if host.get("stat_timing") == "dmg" else "raw",
    )
    try:
        trace = checker.replay(machine["phase_tokens"], host["cycle"])
        result = compare_final_frame(host, checker.frames())
    finally:
        checker.close()
    if hashes != [file_digest(p) for p in (snapshot_path, report_path)]:
        raise ValueError("retained PPU input changed during comparison")
    image = png(host["last_frame"])
    return {
        "format": "qwengameboy.retained-final-pixel-proof.v1",
        "succeeded": True,
        "source_checkpoint_sha256": hashes[0],
        "cpu_report_sha256": hashes[1],
        "execution_commit": report["execution_commit"],
        "source_checkpoint_commit": report["execution_commit"],
        "execution_implementation": implementation,
        "model_lineage": {
            key: saved[key]
            for key in ("coefficient_lineage", "protocol_lineage", "controller_lineage")
            if key in saved
        },
        "sameboy_revision": REVISION,
        "checked_records": saved["checked_commits"],
        "end_cycle": host["cycle"],
        "png_sha256": hashlib.sha256(image).hexdigest(),
        "ppu_replay": trace,
        **result,
        "verification_source_sha256": {
            name: file_digest(Path(__file__).with_name(name))
            for name in (
                "retained_ppu_check.py",
                "sameboy_ppu.py",
                "sameboy_reference.py",
                "trace_hash.py",
                "controlled_state.py",
                "current_sample_boot.py",
                "packet_state_boot.py",
            )
        },
        "scope": "independent CPU-disabled PPU, driven only by actual emitted bus writes; "
        "final retained pixel equality only, not full timing/startup/ordinal equivalence; "
        "export uses the compiled machine's pixels; CPU initial-condition lineage remains separate",
    }, image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkpoint", "cpu-report", "sameboy-sources", "report", "image"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument(
        "--lineage", required=True, help="explicit execution/preparation declaration"
    )
    args = parser.parse_args()
    output, image_path = private_path(args.report), private_path(args.image)
    if image_path.suffix != ".png" or not args.lineage.strip():
        parser.error("supply a private PNG and nonempty lineage declaration")
    result, image = compare(args.checkpoint, args.cpu_report, verify_sources(args.sameboy_sources))
    result["lineage_declaration"] = args.lineage
    write_private(output, (json.dumps(result, indent=2) + "\n").encode())
    receipt = result | {
        "image": image_path.name,
        "source_checkpoint": str(private_path(args.checkpoint)),
        "independent_ppu_report": str(output),
        "independent_ppu_report_sha256": file_digest(output),
    }
    write_private(image_path, image)
    write_private(image_path.with_suffix(".json"), (json.dumps(receipt, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "succeeded",
                    "pixel_match",
                    "pixel_sha256",
                    "host_last_capture_cycle",
                    "c_last_capture_cycle",
                    "timing_equivalence",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
