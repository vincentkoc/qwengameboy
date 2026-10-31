import pytest

from qwengameboy.reference import CPU, ILLEGAL, Bus, C, H, N, UndefinedOpcode, Z


def cpu(*program):
    return CPU(Bus(bytes(program).ljust(0x8000, b"\0")))


def test_original_loop_and_writes():
    m = cpu(0x3E, 0, 0x06, 5, 0x80, 0x05, 0x20, 0xFC, 0xEA, 0, 0xC0, 0x76)
    commits = []
    while not m.halted:
        commits.append(m.step())
    assert (m.a, m.b, m.f, m.pc, m.cycles) == (15, 0, Z | N, 12, 132)
    assert m.bus.ram[0xC000] == 15
    assert ("write", 0xC000, 15) in commits[-2].accesses


@pytest.mark.parametrize(
    "op,a,v,carry,result,flags",
    [
        (0xC6, 0xFF, 1, 0, 0, Z | H | C),
        (0xCE, 0x0F, 0, C, 0x10, H),
        (0xDE, 0, 0xFF, C, 0, Z | N | H | C),
        (0xD6, 0x10, 1, 0, 15, N | H),
        (0xFE, 0x10, 0x10, 0, 0x10, Z | N),
    ],
)
def test_alu_boundaries(op, a, v, carry, result, flags):
    m = cpu(op, v)
    m.a, m.f = a, carry
    assert m.step().cycles == 8
    assert (m.a, m.f) == (result, flags)


def test_daa_all_valid_bcd_additions_and_subtractions():
    bcd = lambda n: (n // 10) * 16 + n % 10
    for a in range(100):
        for b in range(100):
            for sub in (False, True):
                m = cpu(0xD6 if sub else 0xC6, bcd(b), 0x27)
                m.a = bcd(a)
                m.step()
                m.step()
                n = a - b if sub else a + b
                assert m.a == bcd(n % 100)
                assert bool(m.f & C) == (n < 0 or n >= 100)
                assert not m.f & H


def test_signed_sp_flags():
    m = cpu(0xE8, 0xFF, 0xF8, 1)
    m.sp = 1
    m.step()
    assert (m.sp, m.f) == (0, H | C)
    m.sp = 0xFFFF
    m.step()
    assert (m.pair(2), m.sp, m.f) == (0, 0xFFFF, H | C)


def test_stack_call_ret_and_af_mask():
    m = cpu(0xCD, 5, 0, 0xF1, 0x76, 0xC9)
    m.sp = 0xD000
    assert m.step().cycles == 24
    assert m.bus.ram[0xCFFE:0xD000] == bytes([3, 0])
    assert m.step().cycles == 16
    assert m.pc == 3
    m.bus.ram[0xD000:0xD002] = bytes([0xFF, 0x12])
    m.step()
    assert (m.a, m.f) == (0x12, 0xF0)


def test_ei_delay_interrupt_priority_and_reti():
    m = cpu(0xFB, 0, 0)
    m.sp = 0xD000
    m.bus.ram[0xFFFF] = m.bus.ram[0xFF0F] = 0x1F
    m.step()
    assert not m.ime
    m.step()
    assert m.ime
    event = m.step()
    assert (m.pc, event.kind, event.cycles, m.bus.ram[0xFF0F]) == (0x40, "interrupt", 20, 30)
    m.pc = 0xC000
    m.bus.ram[0xC000] = 0xD9
    m.step()
    assert (m.pc, m.ime) == (2, True)


def test_halt_bug_and_halt_wake():
    m = cpu(0x76, 0x3E, 0x42)
    m.bus.ram[0xFFFF] = m.bus.ram[0xFF0F] = 1
    m.step()
    assert m.halt_bug and not m.halted
    m.step()
    assert (m.a, m.pc) == (0x3E, 2)
    m = cpu(0x76, 0)
    m.step()
    assert m.step().kind == "halt-idle"
    m.bus.ram[0xFFFF] = m.bus.ram[0xFF0F] = 1
    assert m.step().opcode == 0


@pytest.mark.parametrize("op", sorted(ILLEGAL))
def test_undefined_opcodes(op):
    with pytest.raises(UndefinedOpcode):
        cpu(op).step()


def test_all_documented_opcode_paths_and_cb_flags():
    for op in set(range(256)) - ILLEGAL:
        m = cpu(op, 0, 0)
        m.sp = 0xD000
        m.set_pair(2, 0xC000)
        event = m.step()
        assert event.cycles in range(4, 25, 4)
        assert not m.f & 15
    for cb in range(256):
        m = cpu(0xCB, cb)
        m.set_pair(2, 0xC000)
        m.set_r(cb & 7, 0x81)
        m.f = C
        event = m.step()
        group, bit = cb >> 6, (cb >> 3) & 7
        if group == 1:
            assert m.get_r(cb & 7) == 0x81
            assert m.f == C | H | (0 if bit in (0, 7) else Z)
        elif group == 2:
            assert m.get_r(cb & 7) == 0x81 & ~(1 << bit)
        elif group == 3:
            assert m.get_r(cb & 7) == 0x81 | (1 << bit)
        assert event.cycles == ((12 if group == 1 else 16) if cb & 7 == 6 else 8)


def test_mbc3_masks_ram_enable_echo_and_open_bus():
    rom = b"".join(bytes([i]) * 0x4000 for i in range(8))
    b = Bus(rom, "mbc3")
    b.write(0x2000, 0)
    assert b.read(0x4000) == 1
    b.write(0x2000, 10)
    assert b.read(0x4000) == 2
    b.write(0xA000, 99)
    assert b.read(0xA000) == 255
    b.write(0, 10)
    b.write(0x4000, 3)
    b.write(0xA000, 99)
    assert b.read(0xA000) == 99
    b.write(0x4000, 8)
    assert b.read(0xA000) == 255
    b.write(0xE123, 42)
    assert b.read(0xC123) == 42
    b.write(0xFEA0, 42)
    assert b.read(0xFEA0) == 255


def test_execution_from_wram_and_pc_wrap():
    m = cpu()
    m.pc = 0xC000
    m.bus.ram[0xC000:0xC004] = bytes([0x3E, 42, 0x76, 0])
    m.step()
    assert m.a == 42
    m.pc = 0xFFFF
    m.step()
    assert m.pc == 0
