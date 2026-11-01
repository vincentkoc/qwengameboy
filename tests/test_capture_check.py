"""Synthetic admission ledgers; actual execution is tested in test_frame_compare."""

import copy
import hashlib
import json
import struct
import zlib

import pytest

from qwengameboy import checkpoint
from qwengameboy.bootstate import FORMAT
from qwengameboy.capture_check import CaptureCheck, decode_capture_png
from qwengameboy.frame_capture import file_digest
from qwengameboy.frame_compare import compare_frame
from qwengameboy.reference_play import png
from qwengameboy.trace_hash import cpu_trace, phase_trace


@pytest.fixture
def ledger(tmp_path):
    pixels = [bytes([1]) * (160 * 144), bytes(i % 4 for i in range(160 * 144))]
    hashes = [hashlib.sha256(p).hexdigest() for p in pixels]
    machine = {
        "commits": [(1, 2, 3), (4, 5, 6)],
        "phase_tokens": [(4, 1), (8, 2)],
        "cpu": {"position": 12},
        "memoized_forwards": 1,
        "program": b"admission fixture",
        "host": {"state": {"cycle": 8, "frame_hashes": hashes}},
    }
    checked = {
        "format": FORMAT,
        "machine": machine,
        "checked_commits": 2,
        "cpu": {"cycles": 8},
        "bus": {"clock": 8},
        "rom_sha256": hashlib.sha256(machine["program"]).hexdigest(),
    }
    saved = tmp_path / "checked.safetensors"
    checkpoint.save_snapshot(checked, saved)
    binding = {
        "instructions": 2,
        "t_cycles": 8,
        "trace_sha256": cpu_trace(machine["commits"])[0],
        "phase_trace_sha256": phase_trace(machine["phase_tokens"]),
        "actual_forward_tokens": 11,
        "memoized_forward_tokens": 1,
    }
    frames = []
    for i, p in enumerate(pixels):
        encoded = png(p)
        name = f"{i:06d}.png"
        (tmp_path / name).write_bytes(encoded)
        frames.append(
            {
                "image": name,
                "capture_index": i,
                "pixel_sha256": hashes[i],
                "png_sha256": hashlib.sha256(encoded).hexdigest(),
                "checked_records": i + 1,
                "model_position": (i + 1) * 6,
                "capture_cycle_bounds": [i * 4, (i + 1) * 4],
                "checked_retirement_cycle": (i + 1) * 4,
            }
        )
    document = {
        "format": "qwengameboy.checked-frame-capture.v1",
        "status": "cpu_and_access_checked_frames",
        "source_checkpoint_sha256": file_digest(saved),
        "report_binding": binding,
        "rom_sha256": checked["rom_sha256"],
        "frames": frames,
        "first_capture_index": 0,
        "start_records": 0,
        "start_cycle": 0,
    }
    manifest = tmp_path / "capture.json"
    manifest.write_text(json.dumps(document))
    return manifest, saved, checked, document, pixels


def test_capture_requires_every_observed_c_frame_and_exact_pixels(ledger):
    manifest, saved, checked, _, pixels = ledger
    capture = CaptureCheck(manifest, saved, checked)
    assert capture.pixels == pixels
    assert capture.result()["missing_capture_indices"] == [0, 1]
    capture.observe(0, pixels[0])
    assert not capture.result()["pixel_match"]
    capture.observe(1, pixels[1])
    assert capture.result()["pixel_match"]
    assert capture.result()["frames_compared"] == 2
    with pytest.raises(ValueError, match="more than once"):
        capture.observe(1, pixels[1])
    different = CaptureCheck(manifest, saved, checked)
    different.observe(0, pixels[0])
    different.observe(1, pixels[0])
    assert different.result()["different_capture_indices"] == [1]
    assert not different.result()["pixel_match"]
    diagnostic = different.result()["different_frames"][0]
    assert diagnostic["capture_index"] == 1
    assert diagnostic["different_pixels"] == 23040 * 3 // 4
    assert diagnostic["first_differences_xy_emitted_reference"][0] == [0, 0, 0, 1]
    assert len(diagnostic["first_differences_xy_emitted_reference"]) == 8
    bad_shape = CaptureCheck(manifest, saved, checked)
    with pytest.raises(ValueError, match="dimensions"):
        bad_shape.observe(0, b"")


@pytest.mark.parametrize(
    "mutation",
    [
        "unfinalized",
        "snapshot",
        "trace",
        "position",
        "index",
        "path",
        "records",
        "bounds",
        "file-hash",
        "pixel-hash",
        "empty",
        "boolean-counter",
        "boolean-index",
    ],
)
def test_forged_capture_bindings_reject_before_reference_advancement(ledger, mutation):
    manifest, saved, checked, document, pixels = ledger
    d = copy.deepcopy(document)
    first = d["frames"][0]
    if mutation == "unfinalized":
        d["status"] = "unfinalized_capture"
    elif mutation == "snapshot":
        d["source_checkpoint_sha256"] = "0" * 64
    elif mutation == "trace":
        d["report_binding"]["trace_sha256"] = "0" * 64
    elif mutation == "position":
        first["model_position"] = 13
    elif mutation == "index":
        first["capture_index"] = 1
    elif mutation == "path":
        first["image"] = "../secret"
    elif mutation == "records":
        first["checked_records"] = 0
    elif mutation == "bounds":
        first["capture_cycle_bounds"] = [True, 4]
    elif mutation == "file-hash":
        first["png_sha256"] = "0" * 64
    elif mutation == "pixel-hash":
        encoded = png(pixels[1])
        (manifest.parent / "000000.png").write_bytes(encoded)
        first["png_sha256"] = hashlib.sha256(encoded).hexdigest()
    elif mutation == "empty":
        d["frames"] = []
    elif mutation == "boolean-counter":
        d["report_binding"]["memoized_forward_tokens"] = True
    elif mutation == "boolean-index":
        d["frames"][1]["capture_index"] = True
    manifest.write_text(json.dumps(d))
    with pytest.raises(ValueError, match="capture"):
        CaptureCheck(manifest, saved, checked)


def test_png_decoder_guards_crc_shape_filters_and_trailing_streams():
    pixels = bytes(i % 4 for i in range(160 * 144))
    encoded = png(pixels)
    assert decode_capture_png(encoded) == pixels
    for corrupt in (
        b"",
        encoded[:20],
        encoded[:-1],
        encoded + b"extra",
        encoded[:30] + bytes([encoded[30] ^ 1]) + encoded[31:],
        b"x" * 65537,
    ):
        with pytest.raises(ValueError, match="PNG"):
            decode_capture_png(corrupt)

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    prefix = encoded[:33]
    for raw in (
        bytes(144 * 161 + 1),
        b"\x01" + bytes(144 * 161 - 1),
        b"\0\x01" + bytes(144 * 161 - 2),
    ):
        bad = prefix + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
        with pytest.raises(ValueError, match="PNG"):
            decode_capture_png(bad)
    compressed = zlib.compress(bytes(144 * 161)) + zlib.compress(b"trailing")
    with pytest.raises(ValueError, match="PNG"):
        decode_capture_png(prefix + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def test_capture_script_and_missing_snapshot_reject_before_any_c_execution():
    with pytest.raises(ValueError, match="released buttons"):
        compare_frame(b"", {}, {"controller": {}}, None, capture_manifest="unused")
    with pytest.raises(ValueError, match="saved checked snapshot"):
        compare_frame(b"", {}, {}, None, capture_manifest="unused")
