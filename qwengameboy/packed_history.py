"""Lossless append-only integer rows with bounded decoded chunks.

This is trace storage, independent of machine state and token semantics.
"""

import operator
import zlib
from collections.abc import Sequence

import numpy as np

ROWS = 4096


class PackedHistory(Sequence):
    def __init__(self, width, rows=()):
        if type(width) is not int or not 1 <= width <= 4096:
            raise ValueError("invalid integer history width")
        self.width = width
        self._chunks = []
        self._tail = []
        self._cached_index = None
        self._cached_rows = None
        self.extend(rows)

    def __len__(self):
        return len(self._chunks) * ROWS + len(self._tail)

    def append(self, row):
        if (
            type(row) is not tuple
            or len(row) != self.width
            or any(type(v) is not int or not -(1 << 63) <= v < (1 << 63) for v in row)
        ):
            raise ValueError("integer history requires fixed-width signed int64 tuples")
        self._tail.append(row)
        if len(self._tail) == ROWS:
            self._chunks.append(zlib.compress(np.asarray(self._tail, dtype="<i8").tobytes(), 1))
            self._tail = []

    def extend(self, rows):
        # Extending from this object itself must not iterate over its new rows.
        for row in self.copy() if rows is self else rows:
            self.append(row)

    def _array(self, payload):
        size = ROWS * self.width * 8
        decoder = zlib.decompressobj()
        try:
            raw = decoder.decompress(payload, size + 1)
        except zlib.error as error:
            raise ValueError("invalid integer history chunk") from error
        if len(raw) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError("invalid integer history chunk size or stream")
        return np.frombuffer(raw, dtype="<i8").reshape(ROWS, self.width)

    def _rows(self, chunk):
        if chunk == len(self._chunks):
            return self._tail
        if self._cached_index != chunk:
            self._cached_rows = [tuple(row) for row in self._array(self._chunks[chunk]).tolist()]
            self._cached_index = chunk
        return self._cached_rows

    def __getitem__(self, key):
        if isinstance(key, slice):
            start, stop, step = key.indices(len(self))
            if step != 1:
                return [self[i] for i in range(start, stop, step)]
            result = []
            while start < stop:
                chunk, offset = divmod(start, ROWS)
                count = min(stop - start, ROWS - offset)
                result.extend(self._rows(chunk)[offset : offset + count])
                start += count
            return result
        key = operator.index(key)
        if key < 0:
            key += len(self)
        if not 0 <= key < len(self):
            raise IndexError("integer history index out of range")
        chunk, offset = divmod(key, ROWS)
        return self._rows(chunk)[offset]

    def __iter__(self):
        for chunk in range(len(self._chunks)):
            yield from self._rows(chunk)
        yield from self._tail

    def arrays(self, count=None):
        """Read-only numeric prefix blocks without materializing Python rows."""
        count = len(self) if count is None else count
        if type(count) is not int or not 0 <= count <= len(self):
            raise ValueError("integer history prefix count is outside retained rows")
        for payload in self._chunks:
            if not count:
                return
            block = self._array(payload)[:count]
            yield block
            count -= len(block)
        if count:
            block = np.asarray(self._tail[:count], dtype="<i8")
            block.flags.writeable = False
            yield block

    def __eq__(self, other):
        if (
            type(other) is PackedHistory
            and self.width == other.width
            and self._chunks == other._chunks
            and self._tail == other._tail
        ):
            return True
        if not isinstance(other, Sequence):
            return NotImplemented
        return len(self) == len(other) and all(a == b for a, b in zip(self, other))

    def copy(self):
        result = PackedHistory(self.width)
        result._chunks = self._chunks.copy()  # Immutable byte payloads can be shared.
        result._tail = self._tail.copy()
        return result

    def encoded(self):
        """Independent containers; immutable payloads and rows remain shared."""
        return self._chunks.copy(), self._tail.copy()

    @classmethod
    def from_encoded(cls, width, chunks, tail):
        result = cls(width)
        if (
            type(chunks) is not list
            or any(type(p) is not bytes for p in chunks)
            or type(tail) is not list
            or len(tail) >= ROWS
        ):
            raise ValueError("invalid integer history containers")
        for payload in chunks:
            result._array(payload)  # Validate all streams without expanding Python rows.
        result._chunks = chunks.copy()
        result.extend(tail)
        return result
