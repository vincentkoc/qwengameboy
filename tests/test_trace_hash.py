import hashlib

import pytest

from qwengameboy.trace_hash import cpu_trace, phase_trace


@pytest.mark.parametrize("size", [0, 1, 4095, 4096, 4097, 8193])
def test_chunked_hashes_match_canonical_scalar_byte_contract(size):
    rows = [tuple((i * 17 + j) & 65535 for j in range(29)) for i in range(size)]
    phases = [(i * 4, (i * 31) & 65535) for i in range(size)]
    wanted = hashlib.sha256(
        b"".join(t.to_bytes(2, "little") for row in rows for t in row)
    ).hexdigest()
    assert cpu_trace(rows) == (wanted, size * 29)
    expected = hashlib.sha256(
        b"".join(c.to_bytes(8, "little") + t.to_bytes(2, "little") for c, t in phases)
    ).hexdigest()
    assert phase_trace(phases) == expected
    if size:
        prefix = size - 1
        expected = hashlib.sha256(
            b"".join(t.to_bytes(2, "little") for row in rows[:prefix] for t in row)
        ).hexdigest()
        assert cpu_trace(rows, prefix) == (expected, prefix * 29)
        assert phase_trace(phases, prefix) == phase_trace(phases[:prefix])


def test_hashes_preserve_unsigned_limits_and_reject_lossy_inputs():
    phases = [(0, 65535), ((1 << 63) - 1, 0), ((1 << 64) - 1, 1)]
    expected = hashlib.sha256(
        b"".join(c.to_bytes(8, "little") + t.to_bytes(2, "little") for c, t in phases)
    ).hexdigest()
    assert phase_trace(phases) == expected
    for value in (-1, 65536):
        with pytest.raises(OverflowError):
            cpu_trace([(value,)])
        with pytest.raises(OverflowError):
            phase_trace([(0, value)])
    for value in (-1, 1 << 64):
        with pytest.raises(OverflowError):
            phase_trace([(value, 0)])
    for value in (True, -1, 2):
        with pytest.raises(ValueError, match="prefix count"):
            cpu_trace([(1,)], value)
        with pytest.raises(ValueError, match="prefix count"):
            phase_trace([(0, 1)], value)
    for operation in (lambda: cpu_trace([(1.5,)]), lambda: phase_trace([(1.5, 1)])):
        with pytest.raises((AttributeError, TypeError)):
            operation()
    for operation in (lambda: cpu_trace([1]), lambda: phase_trace([(1, 2, 3)])):
        with pytest.raises(ValueError):
            operation()
