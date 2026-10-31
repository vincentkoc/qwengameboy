from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit


def test_compiled_dma_bus_and_last_mcycle_write_timing():
    c = core.compile_core(core.DEFAULT_PAGES + ((0xC080, "ram"), (0xFE80, "ram")), bus_control=True)
    code = bytes([0x3E, 0xC0, 0xE0, 0x46, 0x06, 41, 0x05, 0x20, 0xFD, 0xFA, 0, 0xFE, 0x10, 0])
    memory = dict(enumerate(code, 0xFF80)) | {0xC000 + i: (i * 37 + 1) & 255 for i in range(160)}
    initial = {core.PCHI: 0xFF, core.PCLO: 0x80}
    m = Machine(c, emit(c), b"", initial, memory, backend=NativeExecutor, timing="mcycle")
    reference = oracle(b"", initial, memory)
    for _ in range(100):
        reference.bus.control = m.host.bus_flags()
        offset = len(m.input_trace)
        fields, _ = m.instruction()
        compare(list(m.commits[-1]), reference)
        for event, _ in m.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        if fields[core.STATUS] & 8:
            break
    else:
        raise AssertionError("DMA fixture exceeded budget")
    dma = [e for e, _ in m.input_trace if e.source == "dma"]
    assert dma[0].cycle == 32 and dma[-1].cycle == 668
    assert m.host.mirror[0xFE00:0xFEA0] == bytes((i * 37 + 1) & 255 for i in range(160))
    assert fields[core.A] == 1
    assert any(e.address == -1 and e.value & 1 for e, _ in m.input_trace)
