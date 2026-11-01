"""Lossless append-only peripheral events with bounded decoded chunks.

Storage only: no CPU semantics, event inference or dropped trace rows. Read
results are values; mutable list containers do not mutate retained history.
"""

import operator
import struct
import zlib
from collections.abc import Sequence

import numpy as np

from .peripherals import Event

ROWS = 4096
MAX_BYTES = 64 * 1024 * 1024
MAX_TOKENS = (MAX_BYTES - ROWS * 48) // 8


def integer(value):
    return type(value) is int and -(1 << 63) <= value < (1 << 63)


class PackedEvents(Sequence):
    def __init__(self, rows=(), *, paired=True):
        if type(paired) is not bool:
            raise ValueError("event history paired mode must be boolean")
        self.paired = paired
        self.sources, self._source_ids = [], {}
        self._chunks, self._tail = [], []
        self._tokens = self._tail_tokens = 0
        self._cached_index = self._cached_rows = None
        self.extend(rows)

    @property
    def token_count(self):
        return self._tokens

    def __len__(self):
        return len(self._chunks) * ROWS + len(self._tail)

    def _freeze(self, value):
        flags, tokens = 0, ()
        if self.paired:
            if type(value) not in (tuple, list) or len(value) != 2:
                raise ValueError("event history requires event/token pairs")
            event, tokens = value
            if type(tokens) not in (tuple, list) or not all(integer(t) for t in tokens):
                raise ValueError("event history tokens require signed int64 values")
            flags = int(type(value) is tuple) | (int(type(tokens) is tuple) << 1)
            tokens = tuple(tokens)
        else:
            event = value
        if (
            type(event) is not Event
            or type(event.source) is not str
            or not all(integer(v) for v in (event.cycle, event.address, event.value))
        ):
            raise ValueError("event history requires immutable typed events")
        if len(tokens) + self._tail_tokens > MAX_TOKENS:
            raise ValueError("event history chunk token bound exceeded")
        return event, tokens, flags

    def _thaw(self, row):
        event, tokens, flags = row
        if not self.paired:
            return event
        payload = tokens if flags & 2 else list(tokens)
        return (event, payload) if flags & 1 else [event, payload]

    def append(self, value):
        row = self._freeze(value)
        event, tokens, _ = row
        if event.source not in self._source_ids:
            self._source_ids[event.source] = len(self.sources)
            self.sources.append(event.source)
        self._tail.append(row)
        self._tail_tokens += len(tokens)
        self._tokens += len(tokens)
        if len(self._tail) == ROWS:
            headers = np.empty((ROWS, 6 if self.paired else 4), dtype="<i8")
            flat = np.empty(self._tail_tokens, dtype="<i8")
            offset = 0
            for i, (event, tokens, flags) in enumerate(self._tail):
                fields = (event.cycle, event.address, event.value, self._source_ids[event.source])
                headers[i] = (*fields, len(tokens), flags) if self.paired else fields
                flat[offset : offset + len(tokens)] = tokens
                offset += len(tokens)
            codec = zlib.compressobj(1)
            payload = codec.compress(memoryview(headers).cast("B"))
            payload += codec.compress(memoryview(flat).cast("B")) + codec.flush()
            self._chunks.append(struct.pack("<Q", self._tail_tokens) + payload)
            self._tail, self._tail_tokens = [], 0

    def extend(self, values):
        for value in self.copy() if values is self else values:
            self.append(value)

    def _unpack(self, payload):
        if type(payload) is not bytes or len(payload) < 9:
            raise ValueError("invalid event history chunk")
        count = struct.unpack("<Q", payload[:8])[0]
        if count > MAX_TOKENS or not self.paired and count:
            raise ValueError("invalid event history token count")
        width = 6 if self.paired else 4
        size = ROWS * width * 8 + count * 8
        codec = zlib.decompressobj()
        try:
            raw = codec.decompress(payload[8:], size + 1)
        except zlib.error as error:
            raise ValueError("invalid event history compression") from error
        if len(raw) != size or not codec.eof or codec.unused_data or codec.unconsumed_tail:
            raise ValueError("invalid event history chunk size or stream")
        words = np.frombuffer(raw, dtype="<i8")
        headers, flat = words[: ROWS * width].reshape(ROWS, width), words[ROWS * width :]
        if np.any(headers[:, 3] < 0) or np.any(headers[:, 3] >= len(self.sources)):
            raise ValueError("invalid event history source index")
        if self.paired and (
            np.any(headers[:, 4] < 0)
            or np.any(headers[:, 4] > count)
            or np.any(headers[:, 5] < 0)
            or np.any(headers[:, 5] > 3)
        ):
            raise ValueError("invalid event history payload counts or flags")
        # Each count is bounded above, so ROWS * MAX_TOKENS cannot overflow int64.
        if self.paired and int(headers[:, 4].sum()) != count:
            raise ValueError("event history token count differs from payload")
        return headers, flat

    def _decode(self, payload):
        headers, flat = self._unpack(payload)
        count = len(flat)
        rows, offset = [], 0
        for values in headers.tolist():
            cycle, address, number, source = values[:4]
            n, flags = values[4:] if self.paired else (0, 0)
            if n > count - offset:
                raise ValueError("event history payload exceeds chunk")
            event = Event(cycle, address, number, self.sources[source])
            rows.append((event, tuple(flat[offset : offset + n].tolist()), flags))
            offset += n
        if offset != count:
            raise ValueError("event history token count differs from payload")
        return rows

    def _rows(self, chunk):
        if chunk == len(self._chunks):
            return self._tail
        if self._cached_index != chunk:
            self._cached_rows = self._decode(self._chunks[chunk])
            self._cached_index = chunk
        return self._cached_rows

    def __getitem__(self, key):
        if isinstance(key, slice):
            return [self[i] for i in range(*key.indices(len(self)))]
        key = operator.index(key)
        if key < 0:
            key += len(self)
        if not 0 <= key < len(self):
            raise IndexError("event history index outside retained rows")
        chunk, offset = divmod(key, ROWS)
        return self._thaw(self._rows(chunk)[offset])

    def __iter__(self):
        for chunk in range(len(self._chunks) + 1):
            for row in self._rows(chunk):
                yield self._thaw(row)

    def __eq__(self, other):
        if not isinstance(other, Sequence):
            return NotImplemented
        if len(self) != len(other):
            return False
        if (
            type(other) is PackedEvents
            and self.paired == other.paired
            and self.sources == other.sources
            and self._chunks == other._chunks
            and self._tail == other._tail
        ):
            return True
        return all(a == b for a, b in zip(self, other, strict=True))

    def __delitem__(self, key):
        if not isinstance(key, slice) or key.stop is not None or key.step not in (None, 1):
            raise TypeError("event histories support only suffix truncation")
        self.truncate(key.indices(len(self))[0])

    def truncate(self, count):
        if type(count) is not int or not 0 <= count <= len(self):
            raise ValueError("event history truncation outside retained rows")
        chunk, offset = divmod(count, ROWS)
        self._tail = self._rows(chunk)[:offset]
        self._chunks = self._chunks[:chunk]
        self._tail_tokens = sum(len(row[1]) for row in self._tail)
        self._tokens = sum(struct.unpack("<Q", p[:8])[0] for p in self._chunks) + self._tail_tokens
        self._cached_index = self._cached_rows = None

    def copy(self):
        result = PackedEvents(paired=self.paired)
        result.sources, result._source_ids = self.sources.copy(), self._source_ids.copy()
        result._chunks, result._tail = self._chunks.copy(), self._tail.copy()
        result._tokens, result._tail_tokens = self._tokens, self._tail_tokens
        return result

    def __deepcopy__(self, memo):
        result = self.copy()
        memo[id(self)] = result
        return result

    def encoded(self):
        return (
            self.paired,
            self.sources.copy(),
            self._chunks.copy(),
            [self._thaw(row) for row in self._tail],
        )

    @classmethod
    def from_encoded(cls, paired, sources, chunks, tail):
        if (
            type(sources) is not list
            or any(type(s) is not str for s in sources)
            or len(set(sources)) != len(sources)
            or type(chunks) is not list
            or type(tail) is not list
            or len(tail) >= ROWS
        ):
            raise ValueError("invalid event history encoded containers")
        result = cls(paired=paired)
        result.sources = sources.copy()
        result._source_ids = {source: i for i, source in enumerate(sources)}
        for payload in chunks:
            result._unpack(payload)
        result._chunks = chunks.copy()
        result._tokens = sum(struct.unpack("<Q", p[:8])[0] for p in chunks)
        for row in tail:
            event, _, _ = result._freeze(row)
            if event.source not in result._source_ids:
                raise ValueError("event history tail source is not declared")
            result.append(row)
        return result
