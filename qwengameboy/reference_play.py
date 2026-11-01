"""Private reference-only gameplay preparation. Never an emitted CPU backend."""

import argparse
import copy
import hashlib
import json
import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path

from . import checkpoint
from .bootproof import post_firmware, verified_input
from .bootstate import private_path
from .cartridge_oracle import CartridgeOracle
from .player import Action


def write_private(path, data):
    path = private_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".qgb-reference-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def png(frame):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    if len(frame) != 160 * 144 or any(shade > 3 for shade in frame):
        raise ValueError("reference renderer must supply a 160x144 shade frame")
    scanlines = b"".join(
        b"\0" + bytes(255 - 85 * shade for shade in frame[y * 160 : (y + 1) * 160])
        for y in range(144)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 160, 144, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


class ReferencePlay:
    def __init__(
        self,
        data,
        record_path,
        image_path,
        *,
        saved_record=None,
        oracle_sources=None,
        observe_frames=False,
    ):
        if saved_record is not None and record_path is not None:
            raise ValueError("choose an embedded recipe or a private recipe path")
        self.record_path = private_path(record_path) if record_path is not None else None
        self.image_path = private_path(image_path) if image_path is not None else None
        self.data = data
        source = (
            Path(oracle_sources)
            if oracle_sources
            else Path(__file__).resolve().parents[1] / "tests/oracles"
        )
        self.oracle_sources = source
        identity = {
            "format": "qwengameboy.reference-play.v1",
            "rom_sha256": hashlib.sha256(data).hexdigest(),
            "oracle_sha256": hashlib.sha256((source / "peanut_gb.h").read_bytes()).hexdigest(),
            "adapter_sha256": hashlib.sha256(
                (source / "peanut_cartridge.c").read_bytes()
            ).hexdigest(),
            "profile_sha256": hashlib.sha256(
                json.dumps(post_firmware(), sort_keys=True).encode()
            ).hexdigest(),
        }
        self.record = dict(identity, actions=[])
        self.probe = CartridgeOracle(
            data, post_firmware()[1], source_dir=source, observe_frames=observe_frames
        )
        self.frames = self.instructions = self.cycles = 0
        self.pixels = bytes(160 * 144)
        try:
            saved = copy.deepcopy(saved_record)
            if self.record_path is not None and self.record_path.exists():
                saved = json.loads(self.record_path.read_text())
            if saved is not None:
                if any(saved.get(key) != value for key, value in identity.items()):
                    raise ValueError("reference replay provenance changed")
                for action in saved["actions"]:
                    self.execute(Action.parse(json.dumps(action)))
                if saved["summary"] != self.summary():
                    raise ValueError("reference replay result differs")
                self.record = saved
            if self.image_path is not None:
                write_private(self.image_path, png(self.pixels))
        except BaseException:
            self.probe.close()
            raise

    @classmethod
    def replay(cls, data, record, *, oracle_sources=None, observe_frames=False):
        """Replay an embedded recipe without writing a recipe or image file."""
        return cls(
            data,
            None,
            None,
            saved_record=record,
            oracle_sources=oracle_sources,
            observe_frames=observe_frames,
        )

    def execute(self, action):
        for _ in range(action.frames):
            self.pixels, stats = self.probe.frame(action.mask)
            self.frames += 1
            self.instructions += stats["instructions"]
            self.cycles += stats["t_cycles"]

    def execute_visible(self, action):
        """Separate reference continuation; recipe frame counts remain raw callbacks."""
        if not isinstance(action, Action):
            raise TypeError("validated Action required")
        totals = dict.fromkeys(
            ("instructions", "t_cycles", "raw_callbacks", "on_vblanks", "off_ticks"), 0
        )
        for _ in range(action.frames):
            self.pixels, stats = self.probe.visible_vblank(action.mask)
            self.frames += stats["raw_callbacks"]
            self.instructions += stats["instructions"]
            self.cycles += stats["t_cycles"]
            for key in totals:
                totals[key] += stats[key]
        return totals

    def summary(self):
        return {
            "backend": "independent C reference ONLY; not emitted execution",
            "frames": self.frames,
            "instructions": self.instructions,
            "t_cycles": self.cycles,
            "frame_sha256": hashlib.sha256(self.pixels).hexdigest(),
        }

    def apply(self, action):
        if not isinstance(action, Action):
            raise TypeError("validated Action required")
        self.execute(action)
        self.record["actions"].append({"buttons": list(action.buttons), "frames": action.frames})
        self.record["summary"] = self.summary()
        if self.record_path is not None:
            write_private(self.record_path, (json.dumps(self.record, indent=2) + "\n").encode())
        if self.image_path is not None:
            write_private(self.image_path, png(self.pixels))
        return self.summary()

    def export_ram(self, path):
        # Only bytes written by the reference guest. This does not assert the
        # game has completed an in-game save or import anything into a model.
        data = self.probe.ram_bytes()
        write_private(path, data)
        return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    def start_document(self):
        """Read-only in-memory initial condition, independent of later actions."""
        return {
            "format": "qwengameboy.reference-start.v1",
            "reference_only": True,
            "ei_settled": self.probe.ei_settled(),
            "serial_never_connected": self.probe.serial_never_connected(),
            "recipe": copy.deepcopy(self.record),
            "summary": self.summary(),
            "exporter_sha256": hashlib.sha256(
                (self.oracle_sources / "peanut_prepare.c").read_bytes()
            ).hexdigest(),
            "state": self.probe.initial_state(),
            "pixels": self.pixels,
            "limitations": "reference early I/O/overshoot/HALT; no EI-delay or full peripheral-state equivalence",
        }

    def export_start(self, path):
        """Private reference-derived initial condition; not a model checkpoint."""
        path = private_path(path)
        document = self.start_document()
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".qgb-reference-", dir=path.parent)
        os.close(fd)
        try:
            checkpoint.save_snapshot(document, name)
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
        return {"reference_start_export": True, "frames": self.frames}

    def close(self):
        self.probe.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--private-record", type=Path, required=True)
    parser.add_argument("--private-image", type=Path, required=True)
    parser.add_argument("--save-ram", type=Path)
    parser.add_argument("--export-start", type=Path)
    args = parser.parse_args()
    if args.save_ram:
        private_path(args.save_ram)
    if args.export_start:
        private_path(args.export_start)
    session = ReferencePlay(
        verified_input(args.manifest, args.name), args.private_record, args.private_image
    )
    print(json.dumps(dict(ready=True, **session.summary())), flush=True)
    try:
        for line in sys.stdin:
            try:
                command = json.loads(line)
                if command == {"quit": True}:
                    break
                if command == {"save_ram": True}:
                    if not args.save_ram:
                        raise ValueError("explicit --save-ram destination required")
                    result = {"reference_sram_export": session.export_ram(args.save_ram)}
                elif command == {"export_start": True}:
                    if not args.export_start:
                        raise ValueError("explicit --export-start destination required")
                    result = session.export_start(args.export_start)
                else:
                    result = session.apply(Action.parse(line))
                print(json.dumps(result), flush=True)
            except (ValueError, TypeError) as error:
                print(json.dumps({"error": str(error)}), flush=True)
            except RuntimeError as error:
                print(
                    json.dumps({"error": str(error), "restart_from_saved_replay": True}), flush=True
                )
                break
    finally:
        session.close()


if __name__ == "__main__":
    main()
