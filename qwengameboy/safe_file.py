"""Stable safetensors headers with unchanged, streamed numeric payloads."""

import json
import os
import shutil
import struct
import tempfile
from pathlib import Path

from safetensors.torch import save_file as _save_file


def save_file(tensors, filename, metadata=None):
    """Keep Rust's tensor validation/layout; canonicalize only its JSON header.

    Temporary files share the destination filesystem. Publication is atomic;
    a failed tensor serialization keeps the previous file. Extra disk I/O is
    confined to setup/checkpoint writing, with a 1 MiB payload copy buffer.
    """
    target = Path(filename)
    with tempfile.TemporaryDirectory(prefix=".qgb-save-", dir=target.parent) as temporary:
        raw, stable = (Path(temporary) / name for name in ("raw", "stable"))
        _save_file(tensors, raw, metadata=metadata)
        with raw.open("rb") as source:
            size = struct.unpack("<Q", source.read(8))[0]
            header = json.loads(source.read(size))
            encoded = json.dumps(
                header, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode("utf-8")
            encoded += b" " * (-len(encoded) % 8)
            descriptor = os.open(stable, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as output:
                output.write(struct.pack("<Q", len(encoded)))
                output.write(encoded)
                shutil.copyfileobj(source, output, length=1 << 20)
        os.replace(stable, target)
