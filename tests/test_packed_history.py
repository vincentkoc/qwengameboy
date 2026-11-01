import hashlib
import json
import zlib

import pytest
from safetensors.torch import load_file, save_file

from qwengameboy import checkpoint
from qwengameboy.history import copy_history
from qwengameboy.packed_history import ROWS, PackedHistory
from qwengameboy.trace_hash import cpu_trace, phase_trace


@pytest.mark.parametrize("length", [0, 1, ROWS - 1, ROWS, ROWS + 1, ROWS * 2 + 7])
def test_every_row_slice_copy_and_wire_hash_survives_chunking(tmp_path, length):
    rows = [(i * 4, i & 65535) for i in range(length)]
    history = PackedHistory(2, rows)
    assert list(history) == rows and history == rows and len(history) == length
    for interval in (slice(None), slice(3, -1), slice(-9, None), slice(None, None, -3)):
        assert history[interval] == rows[interval]
    if length:
        for index in (0, -1, length // 2):
            assert history[index] == rows[index]
    for index in (length, -length - 1):
        with pytest.raises(IndexError):
            _ = history[index]
    assert phase_trace(history) == phase_trace(rows)
    for count in {0, length, max(0, length - 1), min(length, ROWS + 1)}:
        assert phase_trace(history, count) == phase_trace(rows[:count])
        arrays = list(history.arrays(count))
        assert all(len(a) <= ROWS and not a.flags.writeable for a in arrays)
        assert [tuple(r) for a in arrays for r in a.tolist()] == rows[:count]
        if arrays:
            with pytest.raises(ValueError):
                arrays[0][0, 0] = 42
    tokens = PackedHistory(2, [(a & 65535, b) for a, b in rows])
    assert cpu_trace(tokens) == cpu_trace(list(tokens))
    path = tmp_path / "history.safetensors"
    checkpoint.save_snapshot(history, path)
    restored = checkpoint.load_snapshot(path)
    assert type(restored) is PackedHistory and restored.width == 2 and restored == rows
    for clone in (history.copy(), copy_history(history), restored):
        clone.append((99, 42))
        assert clone[:-1] == rows and list(history) == rows
    assert len(history._tail) < ROWS
    assert len(history._chunks) == length // ROWS


def test_limits_self_extend_and_invalid_rows_are_not_coerced():
    history = PackedHistory(2, [(-(1 << 63), (1 << 63) - 1)])
    history.extend(history)
    assert list(history) == [(-(1 << 63), (1 << 63) - 1)] * 2
    for width in (True, 0, -1, 4097):
        with pytest.raises(ValueError):
            PackedHistory(width)
    for count in (True, -1, 3):
        with pytest.raises(ValueError, match="prefix count"):
            list(history.arrays(count))
    for row in ([1, 2], (True, 1), (1.0, 2), (1,), (1 << 63, 0), (-(1 << 63) - 1, 0)):
        before = list(history)
        with pytest.raises(ValueError):
            history.append(row)
        assert list(history) == before
    with pytest.raises(ValueError):
        _ = history[::0]


def test_corrupt_chunks_and_old_format_tags_reject_before_history_admission(tmp_path):
    history = PackedHistory(2, [(i, -i) for i in range(ROWS + 1)])
    chunks, tail = history.encoded()
    raw = zlib.decompress(chunks[0])
    for payload in (
        b"not zlib",
        chunks[0][:-1],
        chunks[0] + b"trailing",
        chunks[0] * 2,
        zlib.compress(raw[:-8]),
        zlib.compress(raw + bytes(8)),
    ):
        with pytest.raises(ValueError, match="integer history"):
            PackedHistory.from_encoded(2, [payload], tail)
    for bad_chunks, bad_tail in (
        (tuple(chunks), tail),
        ([bytearray(chunks[0])], tail),
        ([], [(0, 0)] * ROWS),
    ):
        with pytest.raises(ValueError):
            PackedHistory.from_encoded(2, bad_chunks, bad_tail)
    path = tmp_path / "format.safetensors"
    checkpoint.save_snapshot(history, path)
    tensors = load_file(path)
    save_file(
        tensors,
        path,
        metadata={
            "format": checkpoint.COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
            "tree_encoding": "zlib-json.v1",
        },
    )
    with pytest.raises(ValueError, match="history format"):
        checkpoint.load_snapshot(path)


def test_v4_compressed_lists_stay_plain_lists(tmp_path):
    rows = [(i, -i) for i in range(100)]
    path = tmp_path / "v4.safetensors"
    checkpoint.save_snapshot(rows, path)
    tensors = load_file(path)
    tree = json.loads(zlib.decompress(tensors["snapshot_tree"].numpy().tobytes()))
    assert tree["type"] == "compressed_integer_sequence"
    save_file(
        tensors,
        path,
        metadata={
            "format": checkpoint.COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
            "tree_encoding": "zlib-json.v1",
        },
    )
    restored = checkpoint.load_snapshot(path)
    assert type(restored) is list and restored == rows


def test_snapshot_containers_do_not_share_mutable_chunks_or_tail():
    original = PackedHistory(1, [(i,) for i in range(ROWS + 1)])
    copied = original.copy()
    chunks, tail = original.encoded()
    before = hashlib.sha256(chunks[0]).digest()
    chunks.clear()
    tail.clear()
    original.append((7,))
    copied.append((9,))
    assert original[-1] == (7,) and copied[-1] == (9,)
    assert hashlib.sha256(copied.encoded()[0][0]).digest() == before


def test_identical_admitted_chunks_compare_without_decoding(monkeypatch):
    original = PackedHistory(2, [(i, -i) for i in range(ROWS + 7)])
    copied = original.copy()
    restored = PackedHistory.from_encoded(2, *original.encoded())

    def forbidden(*_args):
        raise AssertionError("identical admitted bytes must not decode rows")

    monkeypatch.setattr(PackedHistory, "_array", staticmethod(forbidden))
    assert original == copied == restored


def test_different_encoding_falls_back_to_exact_rows_and_detects_changes():
    rows = [(i, -i) for i in range(ROWS + 7)]
    original = PackedHistory(2, rows)
    chunks, tail = original.encoded()
    changed_encoding = [zlib.compress(zlib.decompress(chunk), level=9) for chunk in chunks]
    assert changed_encoding != chunks
    equivalent = PackedHistory.from_encoded(2, changed_encoding, tail)
    assert original == equivalent == rows
    equivalent._tail[-1] = (0, 0)
    assert original != equivalent
    assert PackedHistory(1) == PackedHistory(2)
    assert original != PackedHistory(1, [(i,) for i in range(ROWS + 7)])
