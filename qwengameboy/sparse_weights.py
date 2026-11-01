"""Sparse parameter emission for large circuits, using the same bf16 emitter.

Coordinate tables are real matrix coefficients, not graph nodes or executable
microcode. Zero entries stay implicit; small checkpoints still use stock HF.
"""

from dataclasses import dataclass, field

import numpy as np
import torch

from . import feedback_weights
from .vendor.q35.emit import allocate, check_bf16, embedding_rows, emit_layers
from .vendor.q35.tiny import BASE, pick_layout


class Row:
    def __init__(self, matrix, row):
        self.matrix, self.row = matrix, row

    def __getitem__(self, col):
        return self.matrix[self.row, col]

    def __setitem__(self, col, value):
        self.matrix[self.row, col] = value


class Coordinates:
    def __init__(self, *shape, dtype=None):
        self.shape, self.data = tuple(shape), {}

    def __getitem__(self, index):
        if isinstance(index, int):
            return Row(self, index)
        return self.data.get(index, 0.0)

    def __setitem__(self, index, value):
        index = tuple(i % n for i, n in zip(index, self.shape))
        if value:
            self.data[index] = float(value)
        else:
            self.data.pop(index, None)

    def coefficient_values(self):
        return list(self.data.values())

    def arrays(self):
        indexes = np.asarray(list(self.data), dtype=np.int32).reshape(-1, 2)
        return indexes[:, 0], indexes[:, 1], np.asarray(list(self.data.values()), dtype=np.float32)


def zeros(*shape, dtype=None):
    return Coordinates(*shape) if len(shape) == 2 else torch.zeros(*shape, dtype=dtype)


@dataclass
class TensorCircuit:
    weights: dict
    config: dict
    layout: object
    chip_layers: int
    machine: dict = field(default_factory=dict)

    def capacity(self):
        dense = sum(int(np.prod(w.shape)) for w in self.weights.values())
        nonzero = sum(
            len(w.data) if isinstance(w, Coordinates) else int(torch.count_nonzero(w))
            for w in self.weights.values()
        )
        # Python dictionaries add overhead; this is the serialized coordinate payload estimate.
        payload = sum(
            len(w.data) * 12 if isinstance(w, Coordinates) else w.numel() * 4
            for w in self.weights.values()
        )
        return {
            "dense_parameters": dense,
            "nonzero_parameters": nonzero,
            "coordinate_payload_bytes": payload,
            "dense_bf16_bytes": dense * 2,
        }


def emit(compiled):
    graph = compiled.graph
    keep = feedback_weights.keep(compiled)
    alloc = allocate(graph, None, keep, graph.target.intermediate)
    layout = pick_layout(alloc.n_slots + 1)
    layout.slots = alloc.slots
    tc = dict(
        BASE,
        hidden_size=layout.hidden,
        vocab_size=compiled.vocab_size,
        num_hidden_layers=graph.n_layers() + 1,
        intermediate_size=graph.target.intermediate,
        linear_num_key_heads=graph.target.key_heads,
        linear_num_value_heads=graph.target.value_heads,
        layer_types=["linear_attention"] * graph.n_layers() + ["full_attention"],
        tie_word_embeddings=False,
    )
    weights = emit_layers(graph, layout, tc, 0, "model.", alloc, zeros=zeros)
    weights.update(feedback_weights.emit(compiled, layout, zeros))
    weights["model.embed_tokens.weight"] = embedding_rows(
        graph, layout, list(range(compiled.vocab_size)), layout.hidden
    )
    norm = torch.full((layout.hidden,), -1.0)
    head = Coordinates(compiled.vocab_size, layout.hidden)
    for i, e in enumerate(compiled.code):
        dim = next(iter(e.terms))
        norm[layout.dim(dim)] = 1 / layout.scale
        for t in range(compiled.vocab_size):
            bit = (
                (t // 256 >> i) & 1
                if i < compiled.family_bits
                else (t >> (i - compiled.family_bits)) & 1
            )
            head[t, layout.dim(dim)] = 2 * bit - 1
    check_bf16("final norm", norm)
    weights["model.norm.weight"], weights["lm_head.weight"] = norm, head
    from .ram import locations as ram_locations
    from .rom import locations

    machine = dict(compiled.tables or {})
    machine["rom_locations"] = locations(compiled)
    machine["ram_locations"] = ram_locations(compiled)
    machine.pop("rom_heads", None)
    machine.pop("ram_heads", None)
    return TensorCircuit(weights, tc, layout, graph.n_layers(), machine)
