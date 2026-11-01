import hashlib
import json
import os
import stat
import struct
import subprocess
import sys

import pytest
import torch
from safetensors import safe_open
from safetensors.torch import load_file
from safetensors.torch import save_file as rust_save_file

from qwengameboy.safe_file import save_file


def payload(path):
    raw = path.read_bytes()
    size = struct.unpack("<Q", raw[:8])[0]
    return json.loads(raw[8 : 8 + size]), raw[8 + size :]


def test_stable_header_preserves_mixed_tensor_bits_and_metadata(tmp_path):
    tensors = {
        "nan-and-negative-zero": torch.tensor([0x7FC01234, -2147483648], dtype=torch.int32).view(
            torch.float32
        ),
        "bf16": torch.tensor([-32768, 32705], dtype=torch.int16).view(torch.bfloat16),
        "empty": torch.empty(0, dtype=torch.int64),
        "bytes": torch.arange(256, dtype=torch.uint8),
    }
    metadata = {"z": "é", "a": "a", "d": "d", "c": "c"}
    original = tmp_path / "rust.safetensors"
    rust_save_file(tensors, original, metadata=metadata)
    hashes = []
    for i in range(8):
        path = tmp_path / f"stable-{i}.safetensors"
        save_file(
            dict(reversed(list(tensors.items()))) if i % 2 else tensors,
            path,
            dict(reversed(list(metadata.items()))) if i % 2 else metadata,
        )
        hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
        assert payload(path) == payload(original)
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        loaded = load_file(path)
        for name, value in tensors.items():
            assert loaded[name].shape == value.shape and loaded[name].dtype == value.dtype
            assert torch.equal(loaded[name].view(torch.uint8), value.view(torch.uint8))
        with safe_open(path, framework="pt") as f:
            assert f.metadata() == metadata
    assert len(set(hashes)) == 1
    assert not list(tmp_path.glob(".qgb-save-*"))


def test_failed_serialization_preserves_existing_destination_and_removes_scratch(tmp_path):
    path = tmp_path / "keep.safetensors"
    path.write_bytes(b"keep existing checkpoint")
    value = torch.ones(8)
    with pytest.raises(RuntimeError, match="share memory"):
        save_file({"one": value, "alias": value}, path)
    assert path.read_bytes() == b"keep existing checkpoint"
    assert list(tmp_path.iterdir()) == [path]


def test_independent_emission_processes_produce_identical_small_cpu_files(tmp_path):
    script = """
import sys
from qwengameboy import core, checkpoint
from qwengameboy.sparse_weights import emit
c = core.compile_core(pages=((0, "rom"), (0xC000, "ram")), rom_size=32768)
checkpoint.save(emit(c), sys.argv[1])
"""
    hashes = []
    for seed in (1, 2):
        path = tmp_path / f"emitted-{seed}.safetensors"
        subprocess.run(
            [sys.executable, "-c", script, str(path)],
            env={**os.environ, "PYTHONHASHSEED": str(seed)},
            check=True,
            capture_output=True,
            text=True,
        )
        hashes.append(hashlib.sha256(path.read_bytes()).digest())
    assert hashes[0] == hashes[1]
