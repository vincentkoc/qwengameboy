"""Independent scalar SM83 oracle. Never imported by the compiled executor."""

from dataclasses import dataclass, field

Z, N, H, C = 0x80, 0x40, 0x20, 0x10
ILLEGAL = {0xD3, 0xDB, 0xDD, 0xE3, 0xE4, 0xEB, 0xEC, 0xED, 0xF4, 0xFC, 0xFD}


class UndefinedOpcode(RuntimeError):
    pass


@dataclass
class Bus:
    """DMG address map; MBC3 without RTC. Host I/O is added through explicit events."""

    rom: bytes = bytes(0x8000)
    mapper: str = "none"
    ram: bytearray = field(default_factory=lambda: bytearray(0x10000))
    eram: bytearray = field(default_factory=lambda: bytearray(0x8000))
    bank: int = 1
    ram_bank: int = 0
    ram_enabled: bool = False
    accesses: list = field(default_factory=list)
    control: int = 0
    dmg_io: bool = False

    def idle(self, cycles):
        """Optional timing observer; ordinary semantic checks need no clock."""

    def padding_read(self, address):
        return self.read(address)

    def acknowledge(self, value):
        # IF acknowledgement is internal, including while DMA owns the bus.
        self.accesses.append(("write", 0xFF0F, value & 255))
        self.ram[0xFF0F] = value & 255

    @staticmethod
    def unused_io(a):
        return (
            a
            in (
                0xFF03,
                0xFF08,
                0xFF09,
                0xFF0A,
                0xFF0B,
                0xFF0C,
                0xFF0D,
                0xFF0E,
                0xFF15,
                0xFF1F,
                0xFF27,
                0xFF28,
                0xFF29,
            )
            or 0xFF4C <= a <= 0xFF7F
        )

    def __post_init__(self):
        if self.mapper not in {"none", "mbc3"}:
            raise ValueError("supported mappers: none, mbc3 (no RTC)")
        if len(self.rom) % 0x4000 or not 0x8000 <= len(self.rom) <= 0x200000:
            raise ValueError("ROM must contain 2..128 complete 16 KiB banks")
        banks = len(self.rom) // 0x4000
        if banks & (banks - 1):
            raise ValueError("only power-of-two ROM bank counts supported")

    def accessible(self, a, write=False):
        if self.control & 1 and not (0xFF80 <= a <= 0xFFFE or write and a == 0xFF46):
            return False
        vram, oam = (8, 16) if write and self.control & 128 else (2, 4)
        if self.control & vram and 0x8000 <= a <= 0x9FFF:
            return False
        return not (self.control & oam and 0xFE00 <= a <= 0xFEFF)

    def read(self, addr):
        a = addr & 0xFFFF
        if not self.accessible(a):
            self.accesses.append(("read", a, 255))
            return 255
        if a < 0x4000:
            value = self.rom[a]
        elif a < 0x8000:
            bank = 1 if self.mapper == "none" else self.bank
            bank &= len(self.rom) // 0x4000 - 1
            value = self.rom[bank * 0x4000 + a - 0x4000]
        elif 0xA000 <= a < 0xC000:
            value = (
                self.eram[self.ram_bank * 0x2000 + a - 0xA000]
                if self.ram_enabled and self.ram_bank < 4
                else 0xFF
            )
        elif 0xFEA0 <= a < 0xFF00:
            value = 0xFF
        else:
            value = self.ram[a - 0x2000 if 0xE000 <= a < 0xFE00 else a]
        if self.dmg_io:
            if self.unused_io(a):
                value = 255
            elif a == 0xFF00:
                value |= 0xC0
            elif a == 0xFF02:
                value |= 0x7E
            elif a == 0xFF07:
                value |= 0xF8
            elif a == 0xFF0F:
                value |= 0xE0
            elif a == 0xFF41:
                value |= 0x80
        self.accesses.append(("read", a, value))
        return value

    def write(self, addr, value):
        a, v = addr & 0xFFFF, value & 0xFF
        self.accesses.append(("write", a, v))
        if not self.accessible(a, True):
            return
        if self.dmg_io and self.unused_io(a):
            return
        if a < 0x8000:
            if self.mapper == "mbc3":
                if a < 0x2000:
                    self.ram_enabled = v & 15 == 10
                elif a < 0x4000:
                    self.bank = (v & 127) or 1
                elif a < 0x6000:
                    self.ram_bank = v
                # RTC latch writes have no effect; RTC selections read open bus.
            return
        if 0xA000 <= a < 0xC000:
            if self.ram_enabled and self.ram_bank < 4:
                self.eram[self.ram_bank * 0x2000 + a - 0xA000] = v
        elif not 0xFEA0 <= a < 0xFF00:
            self.ram[a - 0x2000 if 0xE000 <= a < 0xFE00 else a] = v


@dataclass(frozen=True)
class Commit:
    pc: int
    opcode: int | None
    cycles: int  # T-cycles, not machine cycles
    state: tuple
    accesses: tuple
    kind: str = "instruction"


@dataclass
class CPU:
    bus: Bus = field(default_factory=Bus)
    a: int = 0
    f: int = 0
    b: int = 0
    c: int = 0
    d: int = 0
    e: int = 0
    h: int = 0
    l: int = 0
    sp: int = 0
    pc: int = 0
    ime: bool = False
    ei_delay: int = 0
    halted: bool = False
    stopped: bool = False
    halt_bug: bool = False
    cycles: int = 0

    def state(self):
        return tuple(
            getattr(self, n)
            for n in [
                "a",
                "f",
                "b",
                "c",
                "d",
                "e",
                "h",
                "l",
                "sp",
                "pc",
                "ime",
                "ei_delay",
                "halted",
                "stopped",
                "halt_bug",
            ]
        )

    def pair(self, p):
        return [(self.b << 8) | self.c, (self.d << 8) | self.e, (self.h << 8) | self.l, self.sp][p]

    def set_pair(self, p, v):
        v &= 0xFFFF
        if p == 3:
            self.sp = v
        else:
            hi, lo = [("b", "c"), ("d", "e"), ("h", "l")][p]
            setattr(self, hi, v >> 8)
            setattr(self, lo, v & 255)

    def get_r(self, r):
        return self.bus.read(self.pair(2)) if r == 6 else getattr(self, "bcdehla"[r - (r > 6)])

    def set_r(self, r, v):
        v &= 255
        if r == 6:
            self.bus.write(self.pair(2), v)
        else:
            setattr(self, "bcdehla"[r - (r > 6)], v)

    def fetch(self):
        v = self.bus.read(self.pc)
        self.pc = (self.pc + 1) & 65535
        return v

    def word(self):
        lo = self.fetch()
        return lo | self.fetch() << 8

    def push(self, v):
        self.bus.idle(4)
        self.sp = (self.sp - 1) & 65535
        self.bus.write(self.sp, v >> 8)
        self.sp = (self.sp - 1) & 65535
        self.bus.write(self.sp, v)

    def pop(self):
        lo = self.bus.read(self.sp)
        self.sp = (self.sp + 1) & 65535
        hi = self.bus.read(self.sp)
        self.sp = (self.sp + 1) & 65535
        return lo | hi << 8

    def cond(self, y):
        return [not self.f & Z, bool(self.f & Z), not self.f & C, bool(self.f & C)][y]

    def alu(self, op, v):
        a, carry = self.a, bool(self.f & C)
        if op in (0, 1, 2, 3, 7):
            sub = op in (2, 3, 7)
            ci = int(carry and op in (1, 3))
            result = a - v - ci if sub else a + v + ci
            half = (a & 15) < (v & 15) + ci if sub else (a & 15) + (v & 15) + ci > 15
            self.f = (Z if result & 255 == 0 else 0) | (N if sub else 0)
            self.f |= (H if half else 0) | (C if result < 0 or result > 255 else 0)
            if op != 7:
                self.a = result & 255
        else:
            self.a = [a & v, a ^ v, a | v][op - 4]
            self.f = (Z if self.a == 0 else 0) | (H if op == 4 else 0)

    def rotate(self, y, v, zero=True):
        carry = bool(self.f & C)
        if y == 0:
            out, c = ((v << 1) | (v >> 7)) & 255, v >> 7
        elif y == 1:
            out, c = (v >> 1) | ((v & 1) << 7), v & 1
        elif y == 2:
            out, c = ((v << 1) | carry) & 255, v >> 7
        elif y == 3:
            out, c = (v >> 1) | (carry << 7), v & 1
        elif y == 4:
            out, c = (v << 1) & 255, v >> 7
        elif y == 5:
            out, c = (v >> 1) | (v & 128), v & 1
        elif y == 6:
            out, c = ((v & 15) << 4) | v >> 4, 0
        else:
            out, c = v >> 1, v & 1
        self.f = (Z if zero and out == 0 else 0) | (C if c else 0)
        return out

    def step(self):
        start, count = self.pc, len(self.bus.accesses)
        # Interrupt lines are sampled at instruction boundaries in this oracle.
        pending = self.bus.ram[0xFFFF] & self.bus.ram[0xFF0F] & 31
        kind, opcode = "instruction", None
        if self.stopped:
            cycles, kind = 4, "stop-idle"
        elif pending and self.ime:
            bit = (pending & -pending).bit_length() - 1
            self.ime, self.halted, self.halt_bug = False, False, False
            self.bus.acknowledge(self.bus.ram[0xFF0F] & ~(1 << bit))
            self.bus.idle(4)
            self.push(self.pc)
            self.pc, cycles, kind = 0x40 + bit * 8, 20, "interrupt"
        elif self.halted and not pending:
            cycles, kind = 4, "halt-idle"
        else:
            self.halted = False
            opcode = self.bus.read(self.pc)
            if not self.halt_bug:
                self.pc = (self.pc + 1) & 65535
            self.halt_bug = False
            if opcode in ILLEGAL:
                raise UndefinedOpcode(f"undefined SM83 opcode {opcode:02x} at {start:04x}")
            cycles = self.execute(opcode, pending)
            if self.ei_delay:
                self.ei_delay -= 1
                if not self.ei_delay:
                    self.ime = True
        self.f &= 0xF0
        self.cycles += cycles
        return Commit(start, opcode, cycles, self.state(), tuple(self.bus.accesses[count:]), kind)

    def execute(self, op, pending):
        x, y, z, p, q = op >> 6, (op >> 3) & 7, op & 7, (op >> 4) & 3, (op >> 3) & 1
        if x == 1:
            if op == 0x76:
                if not self.ime and pending:
                    self.halt_bug = True
                else:
                    self.halted = True
                return 4
            self.set_r(y, self.get_r(z))
            return 8 if 6 in (y, z) else 4
        if x == 2:
            self.alu(y, self.get_r(z))
            return 8 if z == 6 else 4
        if x == 0:
            if z == 0:
                if y == 0:
                    return 4
                if y == 1:
                    addr = self.word()
                    self.bus.write(addr, self.sp)
                    self.bus.write(addr + 1, self.sp >> 8)
                    return 20
                if y == 2:
                    self.bus.padding_read(self.pc)
                    self.pc = (self.pc + 1) & 65535
                    self.stopped = True
                    return 4
                offset = self.fetch()
                offset -= 256 if offset & 128 else 0
                if y == 3 or self.cond(y - 4):
                    self.pc = (self.pc + offset) & 65535
                    return 12
                return 8
            if z == 1:
                if not q:
                    self.set_pair(p, self.word())
                    return 12
                hl, v = self.pair(2), self.pair(p)
                self.f = (self.f & Z) | (H if (hl & 4095) + (v & 4095) > 4095 else 0)
                self.f |= C if hl + v > 65535 else 0
                self.set_pair(2, hl + v)
                return 8
            if z == 2:
                addr = self.pair(min(2, p))
                if q:
                    self.a = self.bus.read(addr)
                else:
                    self.bus.write(addr, self.a)
                if p > 1:
                    self.set_pair(2, addr + (1 if p == 2 else -1))
                return 8
            if z == 3:
                self.set_pair(p, self.pair(p) + (-1 if q else 1))
                return 8
            if z in (4, 5):
                v = self.get_r(y)
                new = (v + (1 if z == 4 else -1)) & 255
                self.set_r(y, new)
                self.f = (self.f & C) | (Z if not new else 0) | (N if z == 5 else 0)
                self.f |= H if (v & 15) == (15 if z == 4 else 0) else 0
                return 12 if y == 6 else 4
            if z == 6:
                self.set_r(y, self.fetch())
                return 12 if y == 6 else 8
            if y < 4:
                self.a = self.rotate(y, self.a, zero=False)
            elif y == 4:
                adjust, carry = 0, bool(self.f & C)
                if self.f & N:
                    adjust = (0x60 if carry else 0) | (6 if self.f & H else 0)
                    self.a = (self.a - adjust) & 255
                else:
                    if carry or self.a > 0x99:
                        adjust, carry = 0x60, True
                    if self.f & H or (self.a & 15) > 9:
                        adjust |= 6
                    self.a = (self.a + adjust) & 255
                self.f = (self.f & N) | (Z if self.a == 0 else 0) | (C if carry else 0)
            elif y == 5:
                self.a ^= 255
                self.f |= N | H
            elif y == 6:
                self.f = (self.f & Z) | C
            else:
                self.f = (self.f & Z) | (0 if self.f & C else C)
            return 4
        if z == 0:
            if y < 4:
                self.bus.idle(4)
                if self.cond(y):
                    self.pc = self.pop()
                    return 20
                return 8
            if y in (4, 6):
                addr = 0xFF00 + self.fetch()
                if y == 4:
                    self.bus.write(addr, self.a)
                else:
                    self.a = self.bus.read(addr)
                return 12
            v = self.fetch()
            total = self.sp + (v - 256 if v & 128 else v)
            self.f = H if (self.sp & 15) + (v & 15) > 15 else 0
            self.f |= C if (self.sp & 255) + v > 255 else 0
            if y == 5:
                self.sp = total & 65535
                return 16
            self.set_pair(2, total)
            return 12
        if z == 1:
            if not q:
                v = self.pop()
                if p == 3:
                    self.a, self.f = v >> 8, v & 0xF0
                else:
                    self.set_pair(p, v)
                return 12
            if p < 2:
                self.pc = self.pop()
                if p == 1:
                    self.ime, self.ei_delay = True, 0
                return 16
            if p == 2:
                self.pc = self.pair(2)
                return 4
            self.sp = self.pair(2)
            return 8
        if z == 2:
            if y < 4:
                addr = self.word()
                if self.cond(y):
                    self.pc = addr
                    return 16
                return 12
            addr = 0xFF00 + self.c if y in (4, 6) else self.word()
            if y < 6:
                self.bus.write(addr, self.a)
            else:
                self.a = self.bus.read(addr)
            return 8 if y in (4, 6) else 16
        if z == 3:
            if y == 0:
                self.pc = self.word()
                return 16
            if y == 1:
                cb = self.fetch()
                group, bit, r = cb >> 6, (cb >> 3) & 7, cb & 7
                v = self.get_r(r)
                if group == 0:
                    self.set_r(r, self.rotate(bit, v))
                elif group == 1:
                    self.f = (self.f & C) | H | (Z if not v & (1 << bit) else 0)
                else:
                    self.set_r(r, v & ~(1 << bit) if group == 2 else v | (1 << bit))
                return (12 if group == 1 else 16) if r == 6 else 8
            if y == 6:
                self.ime, self.ei_delay = False, 0
            else:
                if not self.ime and not self.ei_delay:
                    self.ei_delay = 2
            return 4
        if z == 4:
            addr = self.word()
            if self.cond(y):
                self.push(self.pc)
                self.pc = addr
                return 24
            return 12
        if z == 5:
            if not q:
                self.push((self.a << 8) | self.f if p == 3 else self.pair(p))
                return 16
            addr = self.word()
            self.push(self.pc)
            self.pc = addr
            return 24
        if z == 6:
            self.alu(y, self.fetch())
            return 8
        self.push(self.pc)
        self.pc = y * 8
        return 16
