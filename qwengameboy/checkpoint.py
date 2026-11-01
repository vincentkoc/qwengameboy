"""Safe standalone sparse tensor checkpoints, distinct from stock HF directories.

Only numeric coefficients, shapes/configuration and memory-table locations are
serialized. There are no Python objects, executable graph nodes or CPU microcode.
"""

import json
import zlib
from types import SimpleNamespace

import torch
from safetensors import safe_open
from safetensors.torch import load_file

from .safe_file import save_file
from .sparse_weights import Coordinates, TensorCircuit

FORMAT = "qwengameboy.sparse.v1"


def save(circuit, path):
    tensors, matrices = {}, {}
    for name, weight in circuit.weights.items():
        if isinstance(weight, Coordinates):
            r, c, v = weight.arrays()
            tensors[name + ".rows"] = torch.from_numpy(r).contiguous()
            tensors[name + ".cols"] = torch.from_numpy(c).contiguous()
            tensors[name + ".values"] = torch.from_numpy(v).contiguous()
            matrices[name] = weight.shape
        else:
            tensors[name] = weight.contiguous()
    metadata = {
        "format": FORMAT,
        "config": json.dumps(circuit.config),
        "machine": json.dumps(circuit.machine),
        "matrices": json.dumps(matrices),
        "chip_layers": str(circuit.chip_layers),
    }
    save_file(tensors, str(path), metadata=metadata)


def load(path):
    with safe_open(str(path), framework="pt") as handle:
        metadata = handle.metadata()
    if not metadata or metadata.get("format") != FORMAT:
        raise ValueError("not a supported QwenGameBoy sparse tensor checkpoint")
    tensors = load_file(str(path))
    for name, shape in json.loads(metadata["matrices"]).items():
        if len(shape) != 2 or min(shape) <= 0:
            raise ValueError("invalid matrix shape")
        rows = tensors.pop(name + ".rows").numpy()
        cols = tensors.pop(name + ".cols").numpy()
        values = tensors.pop(name + ".values").numpy()
        if not (len(rows) == len(cols) == len(values)):
            raise ValueError("invalid coordinate arrays")
        if ((rows < 0) | (rows >= shape[0]) | (cols < 0) | (cols >= shape[1])).any():
            raise ValueError("matrix coordinate out of bounds")
        matrix = Coordinates(*shape)
        matrix.data = {(int(r), int(c)): float(v) for r, c, v in zip(rows, cols, values)}
        if len(matrix.data) != len(values):
            raise ValueError("duplicate matrix coordinates")
        tensors[name] = matrix
    config = json.loads(metadata["config"])
    return TensorCircuit(
        tensors,
        config,
        SimpleNamespace(hidden=config["hidden_size"]),
        int(metadata["chip_layers"]),
        json.loads(metadata["machine"]),
    )


def descriptor(circuit):
    """Only declarative address layout and ROM slots are needed by the host ABI."""
    tables = circuit.machine.copy()
    tables["pages"] = tuple(tuple(page) for page in tables.get("pages", ()))
    return SimpleNamespace(tables=tables)


SNAPSHOT_FORMAT = "qwengameboy.snapshot.v6"
CHUNKED_INTEGER_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v5"
COMPRESSED_INTEGER_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v4"
PACKED_EVENT_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v3"
PREVIOUS_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v2"
LEGACY_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v1"


def _integer_rows(array):
    """Convert validated numeric rows in bounded C-backed batches."""
    for start in range(0, len(array), 4096):
        yield from array[start : start + 4096].tolist()


def save_snapshot(snapshot, path):
    """One safe numeric file for full recurrent, convolution, host and decoder state."""
    import numpy as np

    from .packed_events import PackedEvents
    from .packed_history import PackedHistory
    from .peripherals import Event

    tensors = {}

    def packed_integers(value):
        if type(value) not in (list, tuple) or not value:
            return None
        row = None
        if len(value) >= 32 and all(type(v) is int for v in value):
            entries = value
        elif (
            len(value) >= 4
            and type(value[0]) in (list, tuple)
            and len(value[0])
            and all(type(v) is type(value[0]) and len(v) == len(value[0]) for v in value)
        ):
            entries = (v for values in value for v in values)
            row = "tuple" if type(value[0]) is tuple else "list"
        else:
            return None
        if not all(type(v) is int and -(1 << 63) <= v < (1 << 63) for v in entries):
            return None
        name = f"array{len(tensors)}"
        array = np.asarray(value, dtype="<i8")
        packed = zlib.compress(array.tobytes(), level=1)
        compressed = len(packed) < array.nbytes
        tensors[name] = (
            torch.from_numpy(np.frombuffer(packed, dtype=np.uint8).copy())
            if compressed
            else torch.from_numpy(array)
        )
        result = {
            "type": "compressed_integer_sequence" if compressed else "integer_sequence",
            "tensor": name,
            "outer": "tuple" if type(value) is tuple else "list",
            "row": row,
        }
        if compressed:
            result["shape"] = list(array.shape)
        return result

    def packed_events(value):
        if type(value) not in (list, tuple) or len(value) < 32:
            return None
        first = value[0]
        paired = type(first) in (list, tuple) and len(first) == 2 and isinstance(first[0], Event)
        if not paired and not isinstance(first, Event):
            return None
        sources, token_count = {}, 0
        for entry in value:
            if paired:
                if type(entry) not in (list, tuple) or len(entry) != 2:
                    return None
                event, tokens = entry
                if type(tokens) not in (list, tuple) or not all(
                    type(t) is int and -(1 << 63) <= t < (1 << 63) for t in tokens
                ):
                    return None
                token_count += len(tokens)
            else:
                event = entry
            if (
                not isinstance(event, Event)
                or not isinstance(event.source, str)
                or not all(
                    type(v) is int and -(1 << 63) <= v < (1 << 63)
                    for v in (event.cycle, event.address, event.value)
                )
            ):
                return None
            sources.setdefault(event.source, len(sources))
        headers = np.empty((len(value), 6 if paired else 4), dtype="<i8")
        flat = np.empty(token_count, dtype="<i8")
        offset = 0
        for i, entry in enumerate(value):
            event = entry[0] if paired else entry
            fields = (event.cycle, event.address, event.value, sources[event.source])
            if paired:
                tokens = entry[1]
                flags = int(type(entry) is tuple) | (int(type(tokens) is tuple) << 1)
                headers[i] = (*fields, len(tokens), flags)
                flat[offset : offset + len(tokens)] = tokens
                offset += len(tokens)
            else:
                headers[i] = fields
        compressor = zlib.compressobj(level=1)
        payload = compressor.compress(memoryview(headers).cast("B"))
        if paired:
            payload += compressor.compress(memoryview(flat).cast("B"))
        payload += compressor.flush()
        name = f"array{len(tensors)}"
        tensors[name] = torch.from_numpy(np.frombuffer(payload, dtype=np.uint8).copy())
        return {
            "type": "event_token_sequence" if paired else "event_sequence",
            "tensor": name,
            "rows": len(value),
            "tokens": token_count,
            "sources": list(sources),
            "outer": "tuple" if type(value) is tuple else "list",
        }

    def encode(value):
        if type(value) is PackedEvents:
            paired, sources, chunks, tail = value.encoded()
            return {
                "type": "chunked_event_history",
                "paired": paired,
                "sources": sources,
                "chunks": [encode(payload) for payload in chunks],
                "tail": encode(tail),
            }
        if type(value) is PackedHistory:
            chunks, tail = value.encoded()
            return {
                "type": "chunked_integer_history",
                "width": value.width,
                "chunks": [encode(payload) for payload in chunks],
                "tail": encode(tail),
            }
        if isinstance(value, (np.ndarray, bytes, bytearray)):
            name = f"array{len(tensors)}"
            array = (
                np.frombuffer(value, dtype=np.uint8).copy()
                if isinstance(value, (bytes, bytearray))
                else value.copy()
            )
            tensors[name] = torch.from_numpy(array).contiguous()
            kind = (
                "bytes"
                if isinstance(value, bytes)
                else "bytearray"
                if isinstance(value, bytearray)
                else "ndarray"
            )
            return {"type": kind, "tensor": name}
        if isinstance(value, Event):
            return {
                "type": "event",
                "value": [value.cycle, value.address, value.value, value.source],
            }
        if isinstance(value, dict):
            return {"type": "dict", "items": [[encode(k), encode(v)] for k, v in value.items()]}
        if isinstance(value, (tuple, list, set)):
            packed = packed_events(value)
            if packed is not None:
                return packed
            packed = packed_integers(value)
            if packed is not None:
                return packed
            return {
                "type": "tuple"
                if isinstance(value, tuple)
                else "set"
                if isinstance(value, set)
                else "list",
                "items": [encode(v) for v in value],
            }
        if isinstance(value, np.generic):
            return value.item()
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        raise TypeError(f"unsupported snapshot value type: {type(value).__name__}")

    tree = json.dumps(encode(snapshot), separators=(",", ":")).encode()
    # Long exact traces must not consume safetensors' bounded JSON header.
    tensors["snapshot_tree"] = torch.from_numpy(
        np.frombuffer(zlib.compress(tree, level=1), dtype=np.uint8).copy()
    )
    save_file(
        tensors,
        str(path),
        metadata={"format": SNAPSHOT_FORMAT, "tree_encoding": "zlib-json.v1"},
    )


def load_snapshot(path):
    from .packed_events import PackedEvents
    from .packed_history import PackedHistory
    from .peripherals import Event

    with safe_open(str(path), framework="pt") as handle:
        metadata = handle.metadata()
    if not metadata or metadata.get("format") not in (
        SNAPSHOT_FORMAT,
        CHUNKED_INTEGER_SNAPSHOT_FORMAT,
        COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
        PACKED_EVENT_SNAPSHOT_FORMAT,
        PREVIOUS_SNAPSHOT_FORMAT,
        LEGACY_SNAPSHOT_FORMAT,
    ):
        raise ValueError("not a supported QwenGameBoy snapshot")
    tensors = load_file(str(path))

    def decode(value):
        if not isinstance(value, dict):
            return value
        kind = value["type"]
        if kind == "chunked_event_history":
            if metadata["format"] != SNAPSHOT_FORMAT or type(value["chunks"]) is not list:
                raise ValueError("invalid chunked event history format")
            return PackedEvents.from_encoded(
                value["paired"],
                value["sources"],
                [decode(p) for p in value["chunks"]],
                decode(value["tail"]),
            )
        if kind == "chunked_integer_history":
            if (
                metadata["format"] not in (SNAPSHOT_FORMAT, CHUNKED_INTEGER_SNAPSHOT_FORMAT)
                or type(value["chunks"]) is not list
            ):
                raise ValueError("invalid chunked integer history format")
            return PackedHistory.from_encoded(
                value["width"], [decode(p) for p in value["chunks"]], decode(value["tail"])
            )
        if kind in ("ndarray", "bytes", "bytearray"):
            array = tensors[value["tensor"]].numpy().copy()
            return (
                array
                if kind == "ndarray"
                else array.tobytes()
                if kind == "bytes"
                else bytearray(array.tobytes())
            )
        if kind in ("event_sequence", "event_token_sequence"):
            import numpy as np

            array = tensors[value["tensor"]]
            rows, tokens, sources, outer = (
                value[k] for k in ("rows", "tokens", "sources", "outer")
            )
            paired = kind == "event_token_sequence"
            if (
                metadata["format"]
                not in (
                    SNAPSHOT_FORMAT,
                    CHUNKED_INTEGER_SNAPSHOT_FORMAT,
                    COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
                    PACKED_EVENT_SNAPSHOT_FORMAT,
                )
                or array.dtype != torch.uint8
                or array.ndim != 1
                or type(rows) is not int
                or rows < 32
                or type(tokens) is not int
                or tokens < 0
                or not paired
                and tokens
                or type(sources) is not list
                or not sources
                or any(type(v) is not str for v in sources)
                or len(set(sources)) != len(sources)
                or outer not in ("list", "tuple")
            ):
                raise ValueError("invalid packed event sequence")
            columns = 6 if paired else 4
            size = (rows * columns + tokens) * 8
            if size >= (1 << 63) - 1:
                raise ValueError("invalid packed event payload size")
            inflater = zlib.decompressobj()
            raw = inflater.decompress(array.numpy().tobytes(), size + 1)
            if (
                len(raw) != size
                or not inflater.eof
                or inflater.unused_data
                or inflater.unconsumed_tail
            ):
                raise ValueError("invalid packed event payload")
            header = np.frombuffer(raw, dtype="<i8", count=rows * columns).reshape(rows, columns)
            flat = np.frombuffer(raw, dtype="<i8", offset=rows * columns * 8)
            items, offset = [], 0
            for row in _integer_rows(header):
                if paired:
                    cycle, address, number, source, length, flags = row
                else:
                    cycle, address, number, source = row
                if not 0 <= source < len(sources):
                    raise ValueError("invalid packed event source")
                event = Event(cycle, address, number, sources[source])
                if paired:
                    if length < 0 or offset + length > tokens or not 0 <= flags <= 3:
                        raise ValueError("invalid packed event tokens")
                    values = flat[offset : offset + length].tolist()
                    offset += length
                    if flags & 2:
                        values = tuple(values)
                    items.append((event, values) if flags & 1 else [event, values])
                else:
                    items.append(event)
            if paired and offset != tokens:
                raise ValueError("invalid packed event token count")
            return tuple(items) if outer == "tuple" else items
        if kind in ("integer_sequence", "compressed_integer_sequence"):
            array = tensors[value["tensor"]]
            if kind == "compressed_integer_sequence":
                import math
                import sys

                import numpy as np

                shape = value.get("shape")
                if (
                    metadata["format"]
                    not in (
                        SNAPSHOT_FORMAT,
                        CHUNKED_INTEGER_SNAPSHOT_FORMAT,
                        COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
                    )
                    or array.dtype != torch.uint8
                    or array.ndim != 1
                    or type(shape) is not list
                    or len(shape) != (1 if value["row"] is None else 2)
                    or any(type(n) is not int or n <= 0 for n in shape)
                    or math.prod(shape) > (sys.maxsize - 1) // 8
                ):
                    raise ValueError("invalid compressed integer sequence")
                size = math.prod(shape) * 8
                decoder = zlib.decompressobj()
                try:
                    raw = decoder.decompress(array.numpy().tobytes(), size + 1)
                except zlib.error as error:
                    raise ValueError("invalid compressed integer sequence") from error
                if (
                    len(raw) != size
                    or not decoder.eof
                    or decoder.unused_data
                    or decoder.unconsumed_tail
                ):
                    raise ValueError("invalid compressed integer sequence payload")
                array = torch.from_numpy(np.frombuffer(raw, dtype="<i8").reshape(shape).copy())
            if (
                array.dtype != torch.int64
                or array.ndim != (1 if value["row"] is None else 2)
                or value["outer"] not in ("list", "tuple")
                or value["row"] not in (None, "list", "tuple")
            ):
                raise ValueError("invalid packed integer sequence")
            items = array.tolist()
            if value["row"] == "tuple":
                items = [tuple(row) for row in items]
            return tuple(items) if value["outer"] == "tuple" else items
        if kind == "event":
            return Event(*value["value"])
        if kind == "dict":
            return {decode(k): decode(v) for k, v in value["items"]}
        if kind in ("tuple", "list", "set"):
            items = [decode(v) for v in value["items"]]
            return tuple(items) if kind == "tuple" else set(items) if kind == "set" else items
        raise ValueError("unsupported snapshot type tag")

    if metadata["format"] == LEGACY_SNAPSHOT_FORMAT:
        tree = metadata["tree"]
    else:
        if metadata.get("tree_encoding") != "zlib-json.v1":
            raise ValueError("unsupported snapshot tree encoding")
        packed = tensors.pop("snapshot_tree")
        if packed.dtype != torch.uint8 or packed.ndim != 1:
            raise ValueError("invalid snapshot tree storage")
        tree = zlib.decompress(packed.numpy().tobytes())
    return decode(json.loads(tree))
