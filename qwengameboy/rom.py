"""Packed immutable ROM in DeltaNet matrices, initialized once before execution.

Row-pair / byte-column representation adapted from Qwenputer's generic DROM
layout, with original SM83 address routing. See PROVENANCE.md. No host fetch API.
"""

import numpy as np

from .vendor.q35.ir import A_REF, Head, K
from .vendor.q35.prims import onehot_bits


def read(g, address, size, name, enable):
    if size < 0x8000 or size > 0x200000 or size & (size - 1):
        raise ValueError("ROM capacity must be a power of two, 32 KiB..2 MiB")
    if g.target.value_heads // g.target.key_heads < 2:
        raise ValueError("packed ROM requires two value heads per key head")
    one = g.one

    def lits(bits, value):
        return [b if value >> i & 1 else one - b for i, b in enumerate(bits)]

    def pre(bits):
        return sum(bits, one * 0) - len(bits) + 1

    total = g.ffn([(1, one, one * 0)], name + ".byte")
    tables = {}
    for h in range(size // 8192):
        q = {}
        high = lits(address[13:], h) + [enable]
        for p in range(64):
            selected = K * (2 * pre(lits(address[6:12], p) + high) - 1)
            q[p] = q[p + 64] = selected
        vhs = []
        for x in range(2):
            z, outs, _into = {}, {}, []
            for half in range(2):
                for byte in range(32):
                    col = 2 + 32 * half + byte
                    z[col] = K * pre(
                        lits(address[:5], byte) + lits([address[5]], half) + lits([address[12]], x)
                    )
                    outs[col] = 128.0
            vhs.append(
                {"v": {}, "a": 0, "z": z, "outs": list(outs.items()), "into": [total] * len(outs)}
            )
        headname = f"{name}.packed.{h}"
        g.head(
            headname,
            q,
            {},
            vhs[0]["v"],
            0,
            vhs[0]["z"],
            vhs[0]["outs"],
            into=vhs[0]["into"],
            vx=[vhs[1]],
        )
        tables[headname] = h
    byte = total * 256
    low = g.nib_onehot(byte, 0, 255, name + ".low")
    high = g.nib_onehot(byte, 0, 255, name + ".high", div=16)
    return onehot_bits(low, 4) + onehot_bits(high, 4), tables


def rows(data):
    """Complete pair of value-head matrices per 8 KiB, with exact row ballast."""
    if len(data) < 0x8000 or len(data) > 0x200000 or len(data) & (len(data) - 1):
        raise ValueError("ROM must exactly match a power-of-two cartridge capacity")
    result = []
    for h in range(len(data) // 8192):
        values = []
        for x in range(2):
            matrix = np.zeros((128, 128), np.float32)
            matrix[:, 0:2] = A_REF
            for i, byte in enumerate(data[h * 8192 + x * 4096 : h * 8192 + (x + 1) * 4096]):
                pair, half, column = i >> 6, (i >> 5) & 1, i & 31
                matrix[pair + 64 * half, 2 + 32 * half + column] = byte
            values.append(matrix)
        result.append(values)
    return result


def initialize(executor, compiled, data):
    """One-time recurrent-state initialization, before any token is consumed."""
    if executor.position != 0:
        raise ValueError("ROM initialization is allowed only before first token")
    metadata = compiled.tables or {}
    if len(data) != metadata.get("rom_size"):
        raise ValueError("ROM size does not match compiled capacity")
    content = rows(data)
    at = {}
    ratio = compiled.graph.target.value_heads // compiled.graph.target.key_heads
    for node in compiled.graph.nodes:
        if not isinstance(node, Head):
            continue
        layer = (node.level - 1) // 2
        keyhead = at.get(layer, 0)
        at[layer] = keyhead + 1
        if node.name not in metadata["rom_heads"]:
            continue
        h = metadata["rom_heads"][node.name]
        for x, matrix in enumerate(content[h]):
            executor.state[layer]["recurrent"][keyhead * ratio + x] = matrix.copy()


def initialize_hf(cache, compiled, data):
    """Seed already allocated stock HF recurrent matrices once, before CPU STEP."""
    metadata = compiled.tables or {}
    if len(data) != metadata.get("rom_size"):
        raise ValueError("ROM size mismatch")
    content = rows(data)
    positions = {}
    ratio = compiled.graph.target.value_heads // compiled.graph.target.key_heads
    for node in compiled.graph.nodes:
        if not isinstance(node, Head):
            continue
        layer = (node.level - 1) // 2
        index = positions.get(layer, 0)
        positions[layer] = index + 1
        if node.name not in metadata["rom_heads"]:
            continue
        state = cache.get_recurrent_state(layer, state_idx=0)
        if state is None:
            raise ValueError("stock cache must be allocated by a bootstrap token")
        import torch

        for x, matrix in enumerate(content[metadata["rom_heads"][node.name]]):
            state[0, index * ratio + x].copy_(torch.from_numpy(matrix))
