"""Declared initial RAM images are not guest execution or full snapshots."""

import numpy as np
import pytest

from qwengameboy import checkpoint, core, ram
from qwengameboy.circuit import token
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit


def test_recurrent_ram_images_match_explicit_seed_tokens_and_checkpoint_layout(tmp_path):
    pages = ((0, "rom"), (0xC000, "ram")) + tuple((0xA000, f"eram{b}") for b in range(4))
    compiled = core.compile_core(pages=pages, mapper="mbc3")
    weights = emit(compiled)
    path = tmp_path / "ram-cpu.safetensors"
    checkpoint.save(weights, path)
    restored = checkpoint.load(path)
    descriptor = checkpoint.descriptor(restored)
    assert ram.locations(compiled) == [tuple(row) for row in ram.locations(descriptor)]
    mirror, eram = bytearray(65536), bytearray(32768)
    mirror[0xC000:0xC080] = bytes((i * 73 + 19) & 255 for i in range(128))
    for b in range(4):
        eram[b * 8192 : b * 8192 + 128] = bytes((i + b * 39) & 255 for i in range(128))
    direct, seeded = NativeExecutor(restored), NativeExecutor(restored)
    ram.initialize(direct, descriptor, mirror, eram)
    prompt = core.seed(b"", memory={0xC000 + i: mirror[0xC000 + i] for i in range(128)})[:-1]
    prompt += [token(core.RAMENABLE, 1)]
    for b in range(4):
        prompt += [token(core.RAMBANK, b)]
        prompt += core.seed(b"", memory={0xA000 + i: eram[b * 8192 + i] for i in range(128)})[1:-1]
    for t in prompt:
        seeded.forward(t)
    for layer, head, _base, _kind in ram.locations(descriptor):
        assert np.array_equal(
            direct.state[layer]["recurrent"][head].view(np.uint32),
            seeded.state[layer]["recurrent"][head].view(np.uint32),
        )
    assert direct.position == 0  # Initial condition, not generated work.
    direct.forward(0)
    with pytest.raises(ValueError, match="untouched"):
        ram.initialize(direct, descriptor, mirror, eram)

    # Production loads both ordinary RAM and every cartridge bank from recurrent
    # storage; no reference or host read callback supplies these bytes.
    program = bytearray([0xFA, 0, 0xC0, 0x3E, 10, 0xEA, 0, 0])
    for bank in (3, 0, 2, 1):
        program += bytes([0x3E, bank, 0xEA, 0, 0x40, 0xFA, 1, 0xA0])
    program += b"\x76"
    machine = Machine(descriptor, restored, program, ram_image=mirror, eram_image=eram)
    loaded = []
    for _ in range(20):
        fields, _ = machine.instruction()
        loaded.append(fields[core.A])
        if fields[core.STATUS] & 4:
            break
    else:
        raise AssertionError("original RAM-image guest failed to halt")
    assert loaded[0] == mirror[0xC000]
    assert [loaded[i] for i in (5, 8, 11, 14)] == [eram[b * 8192 + 1] for b in (3, 0, 2, 1)]
    assert machine.eram == eram

    mirror[0xFF0F], mirror[0xFFFF] = 4, 4
    irq = Machine(
        descriptor,
        restored,
        program,
        initial={core.STATUS: 1, core.SPLO: 64, core.SPHI: 0xC0},
        ram_image=mirror,
        eram_image=eram,
    )
    fields, _ = irq.instruction()
    assert fields[core.PCLO] == 0x50 and fields[core.PCHI] == 0
    assert fields[core.CYCLES] == 20 and fields[core.IF] == 0


def test_ram_image_rejects_bad_capacity_and_old_layout_before_mutation():
    compiled = core.compile_core(pages=((0, "rom"), (0xC000, "ram")))
    executor = NativeExecutor(emit(compiled))
    before = executor.snapshot()
    with pytest.raises(ValueError, match="64 KiB"):
        ram.initialize(executor, compiled, bytes(1), bytes(32768))
    compiled.tables.pop("ram_heads")
    with pytest.raises(ValueError, match="re-emit"):
        ram.initialize(executor, compiled, bytes(65536), bytes(32768))
    for a, b in zip(before["state"], executor.state):
        for head in a["recurrent"]:
            assert np.array_equal(a["recurrent"][head], b["recurrent"][head])
