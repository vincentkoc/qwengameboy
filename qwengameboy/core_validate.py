"""Differential validation boundary for the expanded emitted CPU."""

from . import core as k
from .circuit import COMMIT, CONTROL, CYCLES, HALT, MHI, MLO, MVAL, NOVAL, PCHI, PCLO, STEP, A, B, F
from .reference import CPU, Bus


def oracle(program, initial=None, memory=None, mapper="none", dmg_io=False):
    m = CPU(Bus(program.ljust(0x8000, b"\0"), mapper, dmg_io=dmg_io))
    names = {A: "a", B: "b", F: "f", k.C: "c", k.D: "d", k.E: "e", k.H: "h", k.L: "l"}
    for field, value in (initial or {}).items():
        if field in names:
            setattr(m, names[field], value)
        elif field == PCLO:
            m.pc = (m.pc & 0xFF00) | value
        elif field == PCHI:
            m.pc = (m.pc & 255) | (value << 8)
        elif field == k.SPLO:
            m.sp = (m.sp & 0xFF00) | value
        elif field == k.SPHI:
            m.sp = (m.sp & 255) | (value << 8)
        elif field == k.ROMBANK:
            m.bus.bank = value
        elif field == k.RAMBANK:
            m.bus.ram_bank = value
        elif field == k.RAMENABLE:
            m.bus.ram_enabled = bool(value & 1)
        elif field == k.IF:
            m.bus.ram[0xFF0F] = value
        elif field == k.IE:
            m.bus.ram[0xFFFF] = value
        elif field == k.BUS:
            m.bus.control = value
        elif field == k.STATUS:
            m.ime = bool(value & 1)
            m.ei_delay = int(bool(value & 2))
            m.halted = bool(value & 4)
            m.stopped = bool(value & 8)
            m.halt_bug = bool(value & 16)
    for addr, value in (memory or {}).items():
        if addr in (0xFF0F, 0xFFFF):
            field = k.IF if addr == 0xFF0F else k.IE
            m.bus.ram[addr] = (initial or {}).get(field, value)
        elif 0xA000 <= addr < 0xC000:
            if m.bus.ram_enabled and m.bus.ram_bank < 4:
                m.bus.eram[m.bus.ram_bank * 8192 + addr - 0xA000] = value
        else:
            m.bus.ram[addr - 0x2000 if 0xE000 <= addr < 0xFE00 else addr] = value
    return m


def compare(tokens, m):
    width = len(k.FIELDS) + 2
    if len(tokens) % width:
        raise AssertionError("incomplete expanded instruction record")
    n = 0
    for pos in range(0, len(tokens), width):
        fields = {}
        raw = tokens[pos : pos + len(k.FIELDS)]
        for r, t in zip(k.FIELDS, raw):
            allowed = (MVAL, NOVAL) if r == MVAL else (k.M2VAL, k.NO2) if r == k.M2VAL else (r,)
            if t // 256 not in allowed:
                raise AssertionError(f"bad field order: {r},{t}")
            fields[r] = t % 256
        if tokens[pos + len(k.FIELDS)] != COMMIT:
            raise AssertionError("missing commit")
        event = m.step()
        expected = [
            m.pc & 255,
            m.pc >> 8,
            m.a,
            m.b,
            m.f,
            m.c,
            m.d,
            m.e,
            m.h,
            m.l,
            m.sp & 255,
            m.sp >> 8,
            int(m.ime)
            | (int(m.ei_delay > 0) << 1)
            | (int(m.halted) << 2)
            | (int(m.stopped) << 3)
            | (int(m.halt_bug) << 4),
            m.bus.ram[0xFF0F],
            m.bus.ram[0xFFFF],
            m.bus.bank,
            m.bus.ram_bank,
            int(m.bus.ram_enabled),
        ]
        actual = [fields[r] for r in k.REGISTER_FIELDS]
        if actual != expected:
            differences = {
                r: (a, b) for r, a, b in zip(k.REGISTER_FIELDS, actual, expected) if a != b
            }
            raise AssertionError(f"commit {n}, pc={event.pc:04x} op={event.opcode}: {differences}")
        writes = [(0xFF0F, fields[k.ACK])] if fields[CONTROL] & 16 else []
        if fields[CONTROL] & 1:
            writes.append((fields[MLO] + 256 * fields[MHI], fields[MVAL]))
        if fields[CONTROL] & 2:
            writes.append((fields[k.M2LO] + 256 * fields[k.M2HI], fields[k.M2VAL]))
        expected_writes = [(a, v) for kind, a, v in event.accesses if kind == "write"]
        if writes != expected_writes:
            raise AssertionError(f"write mismatch {writes} != {expected_writes}")
        if fields[CYCLES] != event.cycles:
            raise AssertionError(f"cycle mismatch: {fields[CYCLES]} != {event.cycles}")
        end = HALT if m.halted or m.stopped else STEP
        if tokens[pos + width - 1] != end:
            raise AssertionError("bad continuation")
        n += 1
    return n
