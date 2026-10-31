"""One-time declared RAM images in actual recurrent slots, never runtime reads."""

import numpy as np

from .vendor.q35.ir import A_BIT, A_REF, Head


def locations(compiled):
    metadata = compiled.tables or {}
    if "ram_locations" in metadata:
        return metadata["ram_locations"]
    if "ram_heads" not in metadata:
        return []
    by_node = {index: (base, kind) for index, base, kind in metadata["ram_heads"]}
    ratio = compiled.graph.target.value_heads // compiled.graph.target.key_heads
    at, result = {}, []
    for index, node in enumerate(compiled.graph.nodes):
        if not isinstance(node, Head):
            continue
        layer = (node.level - 1) // 2
        head = at.get(layer, 0)
        at[layer] = head + 1
        if index in by_node:
            result.append((layer, head * ratio, *by_node[index]))
    return result


def initialize(executor, compiled, memory, eram):
    """Seed all declared RAM read replicas before consuming any model token.

    This supplies an explicit initial condition, not a save-state restore or a
    reference-derived CPU result. The CPU's subsequent reads/writes use weights.
    Unmapped image bytes are not made available to the circuit.
    """
    if executor.position != 0:
        raise ValueError("RAM images may only initialize an untouched executor")
    if len(memory) != 65536 or len(eram) != 32768:
        raise ValueError("RAM images require 64 KiB address mirror and 32 KiB cartridge RAM")
    slots = locations(compiled)
    if not slots:
        raise ValueError("compiled checkpoint lacks declarative RAM slots; re-emit it")
    # Validate everything before mutating any state.
    pages = set(map(tuple, compiled.tables["pages"]))
    images = []
    for layer, head, base, kind in slots:
        if (base, kind) not in pages or base % 128:
            raise ValueError("RAM slot does not match the declared address layout")
        if kind == "ram":
            data = memory[base : base + 128]
        elif kind in ("eram0", "eram1", "eram2", "eram3") and 0xA000 <= base < 0xC000:
            offset = int(kind[4:]) * 8192 + base - 0xA000
            data = eram[offset : offset + 128]
        else:
            raise ValueError("unsupported recurrent RAM slot")
        values = np.frombuffer(bytes(data), dtype=np.uint8)
        matrix = executor.state[layer]["recurrent"][head]
        images.append((matrix, values))
    for matrix, values in images:
        matrix.fill(0)
        matrix[:, :2] = A_REF
        matrix[:, 2:10] = ((values[:, None] >> np.arange(8)) & 1) * A_BIT
