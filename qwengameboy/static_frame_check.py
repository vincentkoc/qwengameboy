"""Static video-memory pixel consistency; never temporal PPU or game proof."""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path

from . import checkpoint
from .bootstate import private_path
from .frame_capture import file_digest
from .reference_play import png, write_private
from .retained_ppu_check import validate_implementation, validate_snapshot
from .sameboy_reference import REVISION, SameBoyReference, verify_sources

REGISTERS = (0xFF40, 0xFF42, 0xFF43, 0xFF47, 0xFF48, 0xFF49, 0xFF4A, 0xFF4B)
SCOPE = (
    "pixel consistency with independent static VRAM/OAM/register rendering; "
    "synthetic oracle LCD reset and clocks, no CPU or generated bus replay; "
    "does not establish video stability, temporal PPU, DMA, startup, animation "
    "or whole-game/reference equivalence"
)


def video_bytes(memory):
    if type(memory) is not bytes or len(memory) != 65536 or not memory[0xFF40] & 128:
        raise ValueError("static video requires 65536 memory bytes and an enabled LCD")
    return memory[0x8000:0xA000] + memory[0xFE00:0xFEA0] + bytes(memory[a] for a in REGISTERS)


def render(memory, program, sources):
    """A fresh CPU-disabled oracle gets only declared video bytes, never pixels."""
    video = video_bytes(memory)
    probe = SameBoyReference(program, sources)
    try:
        pixels, metadata = (c.c_uint8 * 23040)(), (c.c_uint64 * 4)()
        if probe.lib.qgb_sameboy_static_video(probe.context, memory, pixels, metadata):
            raise RuntimeError("independent static video rendering failed")
        if (
            probe.run_calls
            or probe.stats()["clock_8mhz"] != 2 * metadata[0]
            or metadata[0] != 4 * 70224
            or metadata[2] < 2
        ):
            raise RuntimeError("static oracle CPU/clock contract differs")
        return bytes(pixels), {
            "cpu_executed": False,
            "video_bytes_sha256": hashlib.sha256(video).hexdigest(),
            "synthetic_oracle_end_cycle": metadata[0],
            "synthetic_oracle_capture_cycle": metadata[1],
            "enabled_normal_callbacks": metadata[2],
            "all_callbacks": metadata[3],
            "comparison_source_sha256": {
                name: file_digest(Path(__file__).resolve().parents[1] / name)
                for name in (
                    "qwengameboy/static_frame_check.py",
                    "qwengameboy/sameboy_reference.py",
                    "qwengameboy/retained_ppu_check.py",
                    "tests/oracles/sameboy_probe.c",
                )
            },
            "selection": "last enabled normal callback at the fixed synthetic end clock; no image search",
            "scope": SCOPE,
        }
    finally:
        probe.close()


def compare_pixels(memory, program, actual, sources):
    if type(actual) is not bytes or len(actual) != 23040 or max(actual) > 3:
        raise ValueError("static comparison requires the actual 160x144 shade image")
    expected, result = render(memory, program, sources)
    differences = sum(a != b for a, b in zip(actual, expected, strict=True))
    if differences:
        raise ValueError(f"independent static image differs at {differences} pixels")
    return result | {
        "pixel_match": True,
        "different_pixels": 0,
        "pixel_sha256": hashlib.sha256(actual).hexdigest(),
        "temporal_ppu_proof": False,
        "whole_game_reference_proof": False,
    }


def compare(snapshot_path, report_path, sources):
    snapshot_path, report_path = (private_path(p) for p in (snapshot_path, report_path))
    hashes = [file_digest(p) for p in (snapshot_path, report_path)]
    saved = checkpoint.load_snapshot(snapshot_path)
    report = json.loads(report_path.read_text())
    machine = validate_snapshot(saved, report)
    implementation = validate_implementation(report)
    host = machine["host"]["state"]
    memory = bytes(host["mirror"])
    if video_bytes(memory) != video_bytes(bytes(saved["bus"]["ram"])):
        raise ValueError("compiled host and checked scalar video memory disagree")
    result = compare_pixels(memory, machine["program"], host["last_frame"], sources)
    if hashes != [file_digest(p) for p in (snapshot_path, report_path)]:
        raise ValueError("retained static comparison input changed")
    image = png(host["last_frame"])  # Export only the checked machine's own pixels.
    return result | {
        "format": "qwengameboy.retained-static-video-comparison.v1",
        "succeeded": True,
        "source_checkpoint_sha256": hashes[0],
        "cpu_report_sha256": hashes[1],
        "execution_commit": report["execution_commit"],
        "execution_implementation": implementation,
        "source_checked_records": report["instructions"],
        "source_t_cycles": host["cycle"],
        "source_completed_frames": host["completed_frames"],
        "sameboy_revision": REVISION,
        "render_origin": "retained compiled-CPU continuation with disclosed host PPU",
        "png_sha256": hashlib.sha256(image).hexdigest(),
    }, image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--cpu-report", type=Path, required=True)
    parser.add_argument("--sameboy-sources", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--lineage", required=True)
    args = parser.parse_args()
    output, image_path = private_path(args.report), private_path(args.image)
    if image_path.suffix != ".png" or not args.lineage.strip():
        parser.error("supply a private PNG and a nonempty preparation/lineage declaration")
    result, image = compare(args.checkpoint, args.cpu_report, verify_sources(args.sameboy_sources))
    result["lineage_declaration"] = args.lineage
    write_private(output, (json.dumps(result, indent=2) + "\n").encode())
    receipt = result | {
        "image": image_path.name,
        "source_checkpoint": str(private_path(args.checkpoint)),
        "static_comparison_report": str(output),
        "static_comparison_report_sha256": file_digest(output),
    }
    write_private(image_path, image)
    write_private(image_path.with_suffix(".json"), (json.dumps(receipt, indent=2) + "\n").encode())
    print(
        json.dumps(
            {
                k: result[k]
                for k in ("succeeded", "pixel_match", "pixel_sha256", "temporal_ppu_proof", "scope")
            }
        )
    )


if __name__ == "__main__":
    main()
