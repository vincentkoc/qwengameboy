from qwengameboy import core, rom
from qwengameboy.circuit import A
from qwengameboy.core_validate import compare, oracle
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit


def test_emitted_mbc3_banks_ram_disable_masks_and_open_bus():
    c = core.compile_core(
        pages=tuple((0xA000, f"eram{i}") for i in range(4)),
        rom_size=0x10000,
        mapper="mbc3",
        compact_address_gates=True,
    )
    executor = Executor(emit(c))
    # Enable RAM; select each bank; store unique values; select an unavailable
    # RTC register; disable RAM; clamp bank zero; mask physical ROM banks.
    program = bytearray([0x3E, 10, 0xEA, 0, 0])
    for bank in range(4):
        program += bytes([0x3E, bank, 0xEA, 0, 0x40, 0x3E, bank + 40, 0xEA, 0, 0xA0])
    for bank in [3, 0, 2, 1, 8]:
        program += bytes([0x3E, bank, 0xEA, 0, 0x40, 0xFA, 0, 0xA0])
    program += bytes([0x3E, 0, 0xEA, 0, 0, 0xFA, 0, 0xA0])
    for bank in [0, 7, 4]:
        program += bytes([0x3E, bank, 0xEA, 0, 0x20, 0xFA, 0, 0x40])
    program += b"\x76"
    data = bytearray(0x10000)
    for bank in range(4):
        data[bank * 16384] = bank + 50
    data[: len(program)] = program
    rom.initialize(executor, c, data)
    tokens = executor.run(core.seed(b""), limit=3000)
    assert compare(tokens, oracle(bytes(data), mapper="mbc3")) == 46


def test_unusable_oam_tail_open_bus_and_seeded_interrupt_registers():
    c = core.compile_core(pages=((0, "rom"), (0xFE80, "ram")))
    executor = Executor(emit(c))
    program = bytes([0x3E, 99, 0xEA, 0xA0, 0xFE, 0xFA, 0xA0, 0xFE, 0x76])
    memory = {0xFF0F: 1, 0xFFFF: 0}
    tokens = executor.run(core.seed(program, memory=memory))
    assert compare(tokens, oracle(program, memory=memory)) == 4
    assert tokens[-(len(core.FIELDS) + 2) + core.FIELDS.index(A)] % 256 == 255
