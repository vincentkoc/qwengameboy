import numpy as np
import torch

from qwengameboy import rom
from qwengameboy.circuit import Compiled, Logic
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.vendor.q35.ir import Target
from qwengameboy.weights import emit


def probe(size):
    addresses = [
        0,
        1,
        31,
        32,
        63,
        64,
        4095,
        4096,
        8191,
        8192,
        16383,
        16384,
        32767,
        32768,
        size - 2,
        size - 1,
    ]
    g = Logic(Target(key_heads=16, value_heads=32, intermediate=3584))
    bits = [
        g.token_feature(
            f"addr{i}", lambda t, i=i: ((addresses[t] if t < len(addresses) else 0) >> i) & 1
        )
        for i in range((size - 1).bit_length())
    ]
    result, tables = rom.read(g, bits, size, "ROM", g.one)
    code = [g.ffn([(2, b, g.one), (-1, g.one, g.one)], f"code{i}") for i, b in enumerate(result)]
    g.reschedule()
    return Compiled(g, code, {}, [], 256, 0, {"rom_heads": tables, "rom_size": size}), addresses


def test_one_mib_packed_rom_stock_hf_and_emitted_executor():
    torch.set_num_threads(1)
    compiled, addresses = probe(0x100000)
    positions = np.arange(0x100000, dtype=np.uint32)
    data = (
        (((positions * 73) ^ (positions >> 8) ^ (positions >> 16)) & 255).astype(np.uint8).tobytes()
    )
    model, _ = emit(compiled)
    with torch.inference_mode():
        output = model(torch.tensor([[0]]), use_cache=True)
        cache = output.past_key_values
        rom.initialize_hf(cache, compiled, data)
        for token, address in enumerate(addresses):
            output = model(torch.tensor([[token]]), past_key_values=cache, use_cache=True)
            cache = output.past_key_values
            assert int(output.logits[0, -1].argmax()) == data[address]
    executor = Executor(model)
    rom.initialize(executor, compiled, data)
    before = executor.snapshot()
    assert [executor.forward(t) for t in range(len(addresses))] == [data[a] for a in addresses]
    # ROM query operations never mutate its recurrent byte tables.
    for old, new in zip(before["state"], executor.state):
        for head in old["recurrent"]:
            assert np.array_equal(old["recurrent"][head], new["recurrent"][head])

    native = NativeExecutor(model)
    rom.initialize(native, compiled, data)
    assert [native.forward(t) for t in range(len(addresses))] == [data[a] for a in addresses]
