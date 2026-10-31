"""Safe standalone sparse tensor checkpoints, distinct from stock HF directories.

Only numeric coefficients, shapes/configuration and memory-table locations are
serialized. There are no Python objects, executable graph nodes or CPU microcode.
"""

import json
import zlib
from types import SimpleNamespace

import torch
from safetensors import safe_open
from safetensors.torch import load_file, save_file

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


SNAPSHOT_FORMAT = "qwengameboy.snapshot.v2"
LEGACY_SNAPSHOT_FORMAT = "qwengameboy.snapshot.v1"


def save_snapshot(snapshot, path):
    """One safe numeric file for full recurrent, convolution, host and decoder state."""
    import numpy as np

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
        tensors[name] = torch.from_numpy(np.asarray(value, dtype=np.int64))
        return {
            "type": "integer_sequence",
            "tensor": name,
            "outer": "tuple" if type(value) is tuple else "list",
            "row": row,
        }

    def encode(value):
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
    from .peripherals import Event

    with safe_open(str(path), framework="pt") as handle:
        metadata = handle.metadata()
    if not metadata or metadata.get("format") not in (SNAPSHOT_FORMAT, LEGACY_SNAPSHOT_FORMAT):
        raise ValueError("not a supported QwenGameBoy snapshot")
    tensors = load_file(str(path))

    def decode(value):
        if not isinstance(value, dict):
            return value
        kind = value["type"]
        if kind in ("ndarray", "bytes", "bytearray"):
            array = tensors[value["tensor"]].numpy().copy()
            return (
                array
                if kind == "ndarray"
                else array.tobytes()
                if kind == "bytes"
                else bytearray(array.tobytes())
            )
        if kind == "integer_sequence":
            array = tensors[value["tensor"]]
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
