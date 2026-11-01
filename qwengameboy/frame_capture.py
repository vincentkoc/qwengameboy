"""Private host-frame capture after independently checked CPU retirement.

This is validation output only. It supplies no pixels, state or tokens to a
machine, and does not claim an independent renderer or boot/animation proof.
"""

import copy
import hashlib
import json
from pathlib import Path

from .bootstate import private_path
from .reference_play import png, write_private


def file_digest(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class FrameCapture:
    def __init__(self, directory, *, limit=600, provenance=None):
        if type(limit) is not int or not 1 <= limit <= 4096:
            raise ValueError("capture limit must be an integer in 1..4096")
        self.directory = private_path(directory)
        if self.directory.exists():
            raise ValueError("frame capture requires a new private directory")
        self.limit = limit
        self.provenance = copy.deepcopy(provenance or {})
        self.owner = None
        self.closed = False
        self.frames = []
        self.limit_reached = False

    def begin(self, machine):
        if self.owner is not None or self.closed:
            raise ValueError("frame capture already belongs to a validation run")
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.owner = machine
        self.first_hash = self.cursor = len(machine.host.frame_hashes)
        self.previous_cycle = self.start_cycle = machine.host.cycle
        self.start_records = len(machine.commits)
        self.rom_sha256 = hashlib.sha256(machine.program).hexdigest()
        self._write("unfinalized_capture")

    def _write(self, status, **extra):
        document = {
            "format": "qwengameboy.checked-frame-capture.v1",
            "status": status,
            "render_origin": "disclosed host PPU driven by actual emitted CPU execution",
            "independent_pixel_proof": "not performed by this capture",
            "provenance": self.provenance,
            "rom_sha256": self.rom_sha256,
            "start_records": self.start_records,
            "start_cycle": self.start_cycle,
            "first_capture_index": self.first_hash,
            "frames": self.frames,
            "limit": self.limit,
            "limit_reached": self.limit_reached,
            "scope": "new VBlank captures after checked retirement; excludes source image; no firmware, full-animation or C pixel equivalence claim",
            **extra,
        }
        write_private(
            self.directory / "capture.json", (json.dumps(document, indent=2) + "\n").encode()
        )
        return document

    def checked(self, machine, reference):
        if machine is not self.owner or self.closed:
            raise ValueError("frame capture owner/lifetime mismatch")
        if reference.cycles != machine.host.cycle or reference.bus.clock != machine.host.cycle:
            raise ValueError("frame capture requires checked CPU/access retirement")
        count = len(machine.host.frame_hashes)
        if count not in (self.cursor, self.cursor + 1):
            raise ValueError("frame capture missed a VBlank; no inferred intermediate pixels")
        if count > self.cursor:
            if len(self.frames) >= self.limit:
                self.limit_reached = True
            else:
                pixels = bytes(machine.host.last_frame)
                digest = hashlib.sha256(pixels).hexdigest()
                if digest != machine.host.frame_hashes[-1]:
                    raise ValueError("frame capture pixel/hash mismatch")
                encoded = png(pixels)
                name = f"{len(self.frames):06d}.png"
                write_private(self.directory / name, encoded)
                self.frames.append(
                    {
                        "image": name,
                        "capture_index": self.cursor,
                        "pixel_sha256": digest,
                        "png_sha256": hashlib.sha256(encoded).hexdigest(),
                        "checked_records": len(machine.commits),
                        "model_position": machine.backend.position,
                        "capture_cycle_bounds": [self.previous_cycle, machine.host.cycle],
                        "checked_retirement_cycle": machine.host.cycle,
                        "completed_ly0_frames": machine.host.completed_frames,
                    }
                )
                self._write("unfinalized_capture")
            self.cursor = count
        self.previous_cycle = machine.host.cycle

    def finish(self, report, snapshot_path):
        machine = self.owner
        if machine is None or self.closed:
            raise ValueError("frame capture owner/lifetime mismatch")
        snapshot_path = private_path(snapshot_path)
        if (
            report["instructions"] != len(machine.commits)
            or report["t_cycles"] != machine.host.cycle
            or report["frame_hashes"] != machine.host.frame_hashes
            or self.cursor != len(machine.host.frame_hashes)
            or any(
                entry["pixel_sha256"] != machine.host.frame_hashes[entry["capture_index"]]
                for entry in self.frames
            )
        ):
            raise ValueError("frame capture final report/history mismatch")
        binding = {
            key: report[key]
            for key in (
                "instructions",
                "t_cycles",
                "trace_sha256",
                "phase_trace_sha256",
                "actual_forward_tokens",
                "memoized_forward_tokens",
            )
        }
        self._write(
            "cpu_and_access_checked_frames",
            report_binding=binding,
            source_checkpoint=str(snapshot_path),
            source_checkpoint_sha256=file_digest(snapshot_path),
        )
        self.closed = True
        return {
            "manifest": str(self.directory / "capture.json"),
            "manifest_sha256": file_digest(self.directory / "capture.json"),
            "frames": len(self.frames),
            "limit_reached": self.limit_reached,
            "independent_pixel_proof": "not performed by this capture",
        }
