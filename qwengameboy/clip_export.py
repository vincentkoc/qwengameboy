"""Private lossless review playback of individually checked compiled-host frames."""

import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

from . import checkpoint
from .bootstate import private_path
from .capture_check import CaptureCheck
from .frame_capture import file_digest
from .frame_export import prepare_frame
from .reference_play import write_private


def encode_review_gif(frames, *, ffmpeg="ffmpeg"):
    """Use local FFmpeg, then require an exact decoded frame/pixel round trip."""
    frames = tuple(frames)
    if not 1 <= len(frames) <= 4096 or any(
        len(frame) != 23040 or any(value > 3 for value in frame) for frame in frames
    ):
        raise ValueError("review GIF requires 1..4096 native DMG shade frames")
    table = bytes.maketrans(bytes(range(4)), bytes((255, 170, 85, 0)))
    raw = b"".join(bytes(frame).translate(table) for frame in frames)
    prefix = [str(ffmpeg), "-hide_banner", "-loglevel", "error"]
    encoded = subprocess.run(
        prefix
        + [
            "-f",
            "rawvideo",
            "-pixel_format",
            "gray",
            "-video_size",
            "160x144",
            "-framerate",
            "10",
            "-i",
            "pipe:0",
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            (
                "split[a][b];[a]palettegen=max_colors=4:reserve_transparent=0[p];"
                "[b][p]paletteuse=dither=none"
            ),
            "-gifflags",
            "0",
            "-loop",
            "0",
            "-final_delay",
            "10",
            "-frames:v",
            str(len(frames)),
            "-f",
            "gif",
            "pipe:1",
        ],
        input=raw,
        capture_output=True,
        check=True,
        timeout=120,
    ).stdout
    if encoded[:6] not in (b"GIF87a", b"GIF89a") or encoded[6:10] != b"\xa0\0\x90\0":
        raise ValueError("review GIF has unexpected dimensions or encoding")
    decoded = subprocess.run(
        prefix
        + [
            "-ignore_loop",
            "1",
            "-i",
            "pipe:0",
            "-frames:v",
            str(len(frames) + 1),
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        input=encoded,
        capture_output=True,
        check=True,
        timeout=120,
    ).stdout
    if decoded != raw:
        raise ValueError("review GIF decoded frame count/order/pixels differ from checked captures")
    version = subprocess.run(
        [str(ffmpeg), "-version"], capture_output=True, text=True, check=True, timeout=10
    ).stdout.splitlines()[0]
    return encoded, {
        "encoder": version,
        "frames": len(frames),
        "decoded_pixels_matched": len(raw),
        "review_frames_per_second": 10,
        "timing_scope": "fixed review playback; neither measured execution speed nor guest cadence",
        "round_trip": "every decoded pixel, frame count and frame order exactly match captures",
    }


def export_clip(
    source_path,
    checked_path,
    report_path,
    comparison_path,
    capture_manifest,
    clip_path,
    *,
    commit,
    execution_commit=None,
    description=None,
    ffmpeg="ffmpeg",
    ppu_comparison_path=None,
):
    clip_path = private_path(clip_path)
    if clip_path.suffix != ".gif":
        raise ValueError("review clip requires a private GIF path")
    # Reuse all final CPU/access, preparation, marker and timing checks without
    # writing a PNG or replacing its adjacent provenance file.
    final, _ = prepare_frame(
        source_path,
        checked_path,
        report_path,
        comparison_path,
        clip_path.with_suffix(".png"),
        commit=commit,
        execution_commit=execution_commit,
    )
    checked = checkpoint.load_snapshot(private_path(checked_path))
    capture = CaptureCheck(capture_manifest, checked_path, checked)
    comparison_path = private_path(comparison_path)
    comparison = json.loads(comparison_path.read_text())
    expected = dict(
        capture.result(),
        frames_compared=len(capture.pixels),
        pixel_match=True,
        missing_capture_indices=[],
        different_capture_indices=[],
    )
    per_frame_reference = {"kind": "C CPU/peripheral frame replay"}
    if ppu_comparison_path is not None:
        from .ppu_capture_compare import admit_comparison

        ppu_comparison_path = private_path(ppu_comparison_path)
        ppu_comparison = json.loads(ppu_comparison_path.read_text())
        source = checkpoint.load_snapshot(private_path(source_path))
        expected = admit_comparison(
            ppu_comparison, source_path, checked_path, source, checked, capture
        )
        matched = ppu_comparison["captured_frames"]
        per_frame_reference = {
            "kind": "independent SameBoy PPU-only generated-write replay",
            "cpu_executed": False,
            "sameboy_revision": ppu_comparison["sameboy_revision"],
            "comparison_sha256": file_digest(ppu_comparison_path),
            "scope": "per-frame pixels; C preparation and final CPU/state comparison retained separately",
        }
    else:
        matched = comparison.get("captured_frames", {})
    if (
        matched != expected
        or matched.get("pixel_match") is not True
        or any(type(matched.get(k)) is not int for k in ("frames", "frames_compared"))
    ):
        raise ValueError("review clip requires independent C agreement for every captured frame")
    provenance = capture.document.get("provenance", {})
    recorded_commit = provenance.get("execution_commit")
    if execution_commit is not None and recorded_commit not in (None, execution_commit):
        raise ValueError("review clip execution commit differs from recorded capture provenance")
    execution_commit = recorded_commit if execution_commit is None else execution_commit
    encoded, codec = encode_review_gif(capture.pixels, ffmpeg=ffmpeg)
    document = {
        "format": "qwengameboy.compiled-review-clip.v1",
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "description": description,
        "image": clip_path.name,
        "width": 160,
        "height": 144,
        "gif_sha256": hashlib.sha256(encoded).hexdigest(),
        "commit": commit,
        "execution_commit": execution_commit,
        "source_checkpoint": final["source_checkpoint"],
        "source_checkpoint_sha256": final["source_checkpoint_sha256"],
        "render_origin": "disclosed host PPU driven by actual emitted CPU execution; recorded new VBlank images",
        "reference_preparation": final["reference_preparation"],
        "proof_status": dict(final["proof_status"], status="verified compiled prepared segment"),
        "captured_frames": expected,
        "per_frame_reference": per_frame_reference,
        "capture_provenance": provenance,
        "capture_indices": list(capture.expected),
        "pixel_sha256_by_frame": list(capture.expected.values()),
        "comparison_sha256": file_digest(comparison_path),
        "codec": codec,
        "limits": final["limits"]
        + [
            "only the recorded segment; no full-animation or uninterrupted-boot claim",
            "10 fps review playback is unrelated to inference throughput",
        ],
    }
    write_private(clip_path, encoded)
    write_private(
        clip_path.with_suffix(".gif.json"), (json.dumps(document, indent=2) + "\n").encode()
    )
    return document


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "checked", "report", "comparison", "capture-manifest", "clip"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--execution-commit")
    p.add_argument("--description")
    p.add_argument("--ppu-comparison", type=Path)
    p.add_argument("--ffmpeg", default="ffmpeg")
    args = p.parse_args()
    commit = subprocess.check_output(
        ["git", "-C", str(Path(__file__).resolve().parents[1]), "rev-parse", "HEAD"], text=True
    ).strip()
    result = export_clip(
        args.source,
        args.checked,
        args.report,
        args.comparison,
        args.capture_manifest,
        args.clip,
        commit=commit,
        execution_commit=args.execution_commit,
        description=args.description,
        ffmpeg=args.ffmpeg,
        ppu_comparison_path=args.ppu_comparison,
    )
    print(json.dumps({"exported": result["image"], "codec": result["codec"]}))


if __name__ == "__main__":
    main()
