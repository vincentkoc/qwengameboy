"""Read-only admission and C-pixel accounting for private checked captures."""

import hashlib
import json
import struct
import zlib

from .bootstate import FORMAT, private_path
from .frame_capture import file_digest
from .trace_hash import cpu_trace, phase_trace


def decode_capture_png(encoded):
    """Bounded decoder for the three-chunk grayscale PNGs this project writes."""
    if len(encoded) > 65536 or encoded[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("capture requires a bounded native grayscale PNG")
    chunks, offset = [], 8
    while offset < len(encoded):
        if len(encoded) - offset < 12:
            raise ValueError("truncated capture PNG chunk")
        length = int.from_bytes(encoded[offset : offset + 4], "big")
        end = offset + 12 + length
        if end > len(encoded):
            raise ValueError("truncated capture PNG data")
        kind = encoded[offset + 4 : offset + 8]
        data = encoded[offset + 8 : end - 4]
        crc = int.from_bytes(encoded[end - 4 : end], "big")
        if zlib.crc32(kind + data) != crc:
            raise ValueError("capture PNG CRC mismatch")
        chunks.append((kind, data))
        offset = end
    if (
        len(chunks) != 3
        or chunks[0] != (b"IHDR", struct.pack(">IIBBBBB", 160, 144, 8, 0, 0, 0, 0))
        or chunks[1][0] != b"IDAT"
        or chunks[2] != (b"IEND", b"")
    ):
        raise ValueError("capture requires canonical 160x144 grayscale PNG chunks")
    decoder = zlib.decompressobj()
    try:
        raw = decoder.decompress(chunks[1][1], 144 * 161 + 1)
    except zlib.error as error:
        raise ValueError("invalid capture PNG compression") from error
    if len(raw) != 144 * 161 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("capture PNG decompressed shape mismatch")
    pixels = bytearray()
    for y in range(144):
        row = raw[y * 161 : (y + 1) * 161]
        if row[0] or any(value not in (0, 85, 170, 255) for value in row[1:]):
            raise ValueError("capture PNG requires unfiltered DMG grayscale rows")
        pixels.extend((255 - value) // 85 for value in row[1:])
    return bytes(pixels)


class CaptureCheck:
    def __init__(self, manifest_path, checked_path, checked):
        self.path = private_path(manifest_path)
        with self.path.open("rb") as handle:
            encoded = handle.read(8 * 1024 * 1024 + 1)
        if len(encoded) > 8 * 1024 * 1024:
            raise ValueError("capture manifest exceeds bounded metadata size")
        self.sha256 = hashlib.sha256(encoded).hexdigest()
        self.document = d = json.loads(encoded)
        if not isinstance(d, dict):
            raise TypeError("capture manifest must be an object")
        host = checked["machine"]["host"]["state"]
        machine = checked["machine"]
        expected = {
            "instructions": len(machine["commits"]),
            "t_cycles": host["cycle"],
            "trace_sha256": cpu_trace(machine["commits"])[0],
            "phase_trace_sha256": phase_trace(machine["phase_tokens"]),
            "actual_forward_tokens": machine["cpu"]["position"] - machine["memoized_forwards"],
            "memoized_forward_tokens": machine["memoized_forwards"],
        }
        frames = d.get("frames")
        first, start = d.get("first_capture_index"), d.get("start_records")
        if (
            checked.get("format") != FORMAT
            or checked["checked_commits"] != expected["instructions"]
            or checked["cpu"]["cycles"] != host["cycle"]
            or checked["bus"]["clock"] != host["cycle"]
            or d.get("format") != "qwengameboy.checked-frame-capture.v1"
            or d.get("status") != "cpu_and_access_checked_frames"
            or d.get("source_checkpoint_sha256") != file_digest(private_path(checked_path))
            or d.get("report_binding") != expected
            or any(
                type(d["report_binding"][key]) is not int
                for key in (
                    "instructions",
                    "t_cycles",
                    "actual_forward_tokens",
                    "memoized_forward_tokens",
                )
            )
            or d.get("rom_sha256") != checked["rom_sha256"]
            or d["rom_sha256"] != hashlib.sha256(machine["program"]).hexdigest()
            or type(first) is not int
            or not 0 <= first < len(host["frame_hashes"])
            or type(start) is not int
            or not 0 <= start < expected["instructions"]
            or type(d.get("start_cycle")) is not int
            or not 0 <= d["start_cycle"] < host["cycle"]
            or not isinstance(frames, list)
            or not 1 <= len(frames) <= 4096
            or first + len(frames) > len(host["frame_hashes"])
        ):
            raise ValueError("checked capture manifest/snapshot/trace provenance mismatch")
        self.pixels, self.expected, self.observed, self.differences = [], {}, {}, {}
        previous_records, previous_position, previous_cycle = start, -1, d["start_cycle"]
        for i, entry in enumerate(frames):
            if not isinstance(entry, dict):
                raise TypeError("capture frame entry must be an object")
            name = f"{i:06d}.png"
            image = private_path(self.path.parent / name)
            bounds = entry.get("capture_cycle_bounds")
            records, position = entry.get("checked_records"), entry.get("model_position")
            if (
                entry.get("image") != name
                or image.parent != self.path.parent
                or entry.get("capture_index") != first + i
                or type(entry.get("capture_index")) is not int
                or entry.get("pixel_sha256") != host["frame_hashes"][first + i]
                or type(records) is not int
                or not previous_records < records <= expected["instructions"]
                or type(position) is not int
                or not previous_position < position <= machine["cpu"]["position"]
                or not isinstance(bounds, list)
                or len(bounds) != 2
                or any(type(v) is not int for v in bounds)
                or not previous_cycle <= bounds[0] < bounds[1] <= host["cycle"]
                or entry.get("checked_retirement_cycle") != bounds[1]
                or type(entry.get("checked_retirement_cycle")) is not int
            ):
                raise ValueError("checked capture frame history/index provenance mismatch")
            with image.open("rb") as handle:
                encoded = handle.read(65537)
            if hashlib.sha256(encoded).hexdigest() != entry.get("png_sha256"):
                raise ValueError("checked capture PNG file hash mismatch")
            pixels = decode_capture_png(encoded)
            if hashlib.sha256(pixels).hexdigest() != entry["pixel_sha256"]:
                raise ValueError("checked capture PNG pixel hash mismatch")
            self.pixels.append(pixels)
            self.expected[first + i] = entry["pixel_sha256"]
            previous_records, previous_position, previous_cycle = records, position, bounds[1]

    def observe(self, index, pixels):
        if index in self.expected:
            if index in self.observed:
                raise ValueError("capture C frame observed more than once")
            if len(pixels) != 23040:
                raise ValueError("capture C frame has unexpected pixel dimensions")
            self.observed[index] = hashlib.sha256(pixels).hexdigest()
            if self.observed[index] != self.expected[index]:
                emitted = self.pixels[index - self.document["first_capture_index"]]
                count, first = 0, []
                for at, (a, b) in enumerate(zip(emitted, pixels, strict=True)):
                    if a != b:
                        count += 1
                        if len(first) < 8:
                            first.append([at % 160, at // 160, a, b])
                self.differences[index] = {
                    "capture_index": index,
                    "different_pixels": count,
                    "first_differences_xy_emitted_reference": first,
                }

    def result(self):
        missing = sorted(self.expected.keys() - self.observed.keys())
        different = [i for i in self.observed if self.observed[i] != self.expected[i]]
        return {
            "manifest": str(self.path),
            "manifest_sha256": self.sha256,
            "frames": len(self.expected),
            "frames_compared": len(self.observed),
            "pixel_match": not missing and not different,
            "missing_capture_indices": missing,
            "different_capture_indices": different,
            "different_frames": [self.differences[i] for i in different],
            "scope": "each recorded new host VBlank image versus independently replayed C pixels; source image excluded",
        }
