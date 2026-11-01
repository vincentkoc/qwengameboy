"""Bounded byte encoding of existing trace contracts; no machine-state logic."""

import hashlib

import numpy as np

from .packed_history import PackedHistory

_BLOCK = 4096
_PHASE_DTYPE = np.dtype([("cycle", "<u8"), ("token", "<u2")], align=False)


def _blocks(records, count):
    if type(records) is PackedHistory:
        yield from records.arrays(count)
    else:
        for offset in range(0, count, _BLOCK):
            yield records[offset : min(count, offset + _BLOCK)]


def cpu_trace(records, count=None):
    """SHA-256 and token count for little-endian uint16 record contents."""
    count = len(records) if count is None else count
    if type(count) is not int or not 0 <= count <= len(records):
        raise ValueError("trace prefix count is outside the retained records")
    digest, tokens = hashlib.sha256(), 0
    for rows in _blocks(records, count):
        array = np.asarray(rows)
        if array.dtype.kind not in "iu":
            # Preserve the scalar encoder for unusual Python integer types or
            # values beyond NumPy's common signed range. Floats still reject.
            for row in rows:
                for token in row:
                    digest.update(token.to_bytes(2, "little"))
                    tokens += 1
            continue
        if array.ndim != 2:
            raise ValueError("CPU trace requires fixed-width records")
        if array.size and (array.min() < 0 or array.max() > 65535):
            raise OverflowError("trace token does not fit unsigned 16 bits")
        digest.update(array.astype("<u2", copy=False).tobytes())
        tokens += array.size
    return digest.hexdigest(), int(tokens)


def phase_trace(phases, count=None):
    """SHA-256 of uint64 clocks followed immediately by uint16 tokens."""
    count = len(phases) if count is None else count
    if type(count) is not int or not 0 <= count <= len(phases):
        raise ValueError("phase prefix count is outside the retained records")
    digest = hashlib.sha256()
    for rows in _blocks(phases, count):
        array = np.asarray(rows)
        if array.dtype.kind not in "iu":
            for cycle, token in rows:
                digest.update(cycle.to_bytes(8, "little") + token.to_bytes(2, "little"))
            continue
        if array.ndim != 2 or array.shape[1] != 2:
            raise ValueError("phase trace requires clock/token pairs")
        if array.min() < 0 or array[:, 1].max() > 65535:
            raise OverflowError("phase trace does not fit unsigned clock/token widths")
        packed = np.empty(len(rows), dtype=_PHASE_DTYPE)
        packed["cycle"], packed["token"] = array[:, 0], array[:, 1]
        digest.update(packed.tobytes())
    return digest.hexdigest()
