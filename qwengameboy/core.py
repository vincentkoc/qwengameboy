"""Expanded SM83 compiler. Opcode dispatch here is compile-time gate construction only.

The emitted executor never imports this module's instruction rules. Physical
memory windows are deliberately configurable and capacity-checked; initial
fixtures use small windows, not a claimed cartridge-sized machine.
"""

from .circuit import (
    COMMIT,
    CONTROL,
    CYCLES,
    HALT,
    MHI,
    MLO,
    MVAL,
    NOVAL,
    PCHI,
    PCLO,
    SEED_HI,
    SEED_LO,
    SEED_VAL,
    STEP,
    TRAP,
    A,
    B,
    Compiled,
    F,
    Logic,
    token,
)
from .vendor.q35.ir import Target
from .vendor.q35.prims import from_bits

D, E, H, L, C, SPLO, SPHI, M2LO, M2HI, M2VAL, NO2, STATUS, IF, IE = range(15, 29)
ACK, WAKE = 29, 4
ROMBANK, RAMBANK, RAMENABLE = 30, 31, 32
BUS = 33
READ_TIME, READ2_TIME = 34, 35
PREPARE, SAMPLE, SAMPLE2 = 5, 6, 7
FETCH_STATE, FETCH_LENGTH = 36, 37
BOUNDARY, FETCH_OPCODE, FETCH_OPERAND, FETCH_HIGH = 8, 9, 10, 11
WRITE_TIME, WRITE2_TIME, W1LO, W1HI, W1VAL, W2LO, W2HI, W2VAL, PHASE_ACK, NO_ACK = range(38, 48)
WRITE_PHASE, WRITE2_PHASE = 12, 13
FEEDBACK = 14
REGS = [B, C, D, E, H, L, None, A]
FIELDS = [
    PCLO,
    PCHI,
    A,
    B,
    F,
    C,
    D,
    E,
    H,
    L,
    SPLO,
    SPHI,
    ROMBANK,
    RAMBANK,
    RAMENABLE,
    ACK,
    MLO,
    MHI,
    MVAL,
    M2LO,
    M2HI,
    M2VAL,
    STATUS,
    IF,
    IE,
    CONTROL,
    CYCLES,
]
REGISTER_FIELDS = [
    PCLO,
    PCHI,
    A,
    B,
    F,
    C,
    D,
    E,
    H,
    L,
    SPLO,
    SPHI,
    STATUS,
    IF,
    IE,
    ROMBANK,
    RAMBANK,
    RAMENABLE,
]
ILLEGAL = frozenset([0xD3, 0xDB, 0xDD, 0xE3, 0xE4, 0xEB, 0xEC, 0xED, 0xF4, 0xFC, 0xFD])
DEFAULT_PAGES = (
    (0, "rom"),
    (0xC000, "ram"),
    (0x8000, "ram"),
    (0x9800, "ram"),
    (0xFF00, "ram"),
    (0xFF80, "ram"),
    (0xFE00, "ram"),
)


def seed(program, initial=None, memory=None):
    if len(program) > 128:
        raise ValueError("default core ROM is 128 bytes")
    result = [
        t
        for addr, value in enumerate(program)
        if value
        for t in (token(SEED_LO, addr & 255), token(SEED_HI, addr >> 8), token(SEED_VAL, value))
    ]
    registers = {ROMBANK: 1}
    for addr, value in (memory or {}).items():
        if addr in (0xFF0F, 0xFFFF):
            registers[IF if addr == 0xFF0F else IE] = value
    registers.update(initial or {})
    for fam, value in registers.items():
        if fam not in REGISTER_FIELDS + [BUS]:
            raise ValueError("invalid initial register field")
        result.append(token(fam, value))
    for addr, value in (memory or {}).items():
        result += [token(SEED_LO, addr & 255), token(SEED_HI, addr >> 8), token(SEED_VAL, value)]
    return result + [STEP]


def compile_core(
    pages=DEFAULT_PAGES,
    rom_size=None,
    mapper="none",
    compact_address_gates=False,
    bus_control=False,
    timed_reads=False,
    timed_fetches=False,
    timed_writes=False,
    dmg_io=False,
    bus_start=False,
    split_bus=False,
    feedback=False,
    phase_feedback=False,
    lcd_power_edges=False,
    dmg_palette_edges=False,
):
    if mapper not in ("none", "mbc3"):
        raise ValueError("unsupported mapper")
    if timed_reads and not bus_control:
        raise ValueError("timed reads require compiled bus-control gates")
    if timed_fetches and not timed_reads:
        raise ValueError("timed fetches require compiled read phases")
    if timed_writes and not timed_fetches:
        raise ValueError("timed writes require compiled fetch phases")
    if bus_start and not timed_writes:
        raise ValueError("start-of-M bus sampling requires compiled write phases")
    if type(split_bus) is not bool or split_bus and not bus_control:
        raise ValueError("split bus access requires compiled bus-control gates")
    if type(feedback) is not bool or feedback and not timed_writes:
        raise ValueError("vector feedback requires compiled fetch/read/write phases")
    if type(phase_feedback) is not bool or phase_feedback and not feedback:
        raise ValueError("phase feedback requires explicit vector feedback")
    if (
        type(lcd_power_edges) is not bool
        or lcd_power_edges
        and (not bus_start or not dmg_io or (0xFF00, "ram") not in pages)
    ):
        raise ValueError("LCD power edges require start-of-M, DMG I/O and its RAM page")
    if (
        type(dmg_palette_edges) is not bool
        or dmg_palette_edges
        and (not bus_start or not dmg_io or (0xFF00, "ram") not in pages)
    ):
        raise ValueError("DMG palette edges require start-of-M, DMG I/O and its RAM page")
    from . import rom as packed_rom

    tables = {}
    ram_heads = []
    family_bits = 6
    g = Logic(Target(key_heads=16, value_heads=32 if rom_size else 16, intermediate=3584))
    one = g.one
    const = g.const
    family_count = 33
    if bus_control:
        family_count = 34
    if timed_reads:
        family_count = 36
    if timed_fetches:
        family_count = 38
    if timed_writes:
        family_count = 48
    fam = {
        i: g.token_feature(f"family{i}", lambda t, i=i: int(t // 256 == i))
        for i in range(family_count)
    }
    step = g.token_feature("STEP", lambda t: int(t == STEP))
    commit = g.token_feature("COMMIT", lambda t: int(t == COMMIT))
    val = [g.token_feature(f"payload{i}", lambda t, i=i: (t >> i) & 1) for i in range(8)]
    packet = g.token_feature("feedback.commit", lambda t: 0) if feedback else None
    packet_values = {}

    def capture(bits, command, name):
        trigger = g.token_feature(name + ".capture", lambda t: int(t == command))
        return g.slot_head(
            name, {0: trigger}, {0: one}, {i + 2: b for i, b in enumerate(bits)}, one
        )

    state = {}
    state_order = REGISTER_FIELDS + [MLO, MHI] + ([BUS] if bus_control else [])
    if timed_writes:
        state_order = [MLO, MHI, BUS] + [r for r in REGISTER_FIELDS if r not in (IF, IE)] + [IF, IE]
    for field in state_order:
        write = fam[field]
        if field == MLO:
            write += fam[SEED_LO] + fam[M2LO]
            if timed_writes:
                write += fam[W1LO] + fam[W2LO]
        if field == MHI:
            write += fam[SEED_HI] + fam[M2HI]
            if timed_writes:
                write += fam[W1HI] + fam[W2HI]
        if timed_writes and field in (IF, IE):
            address = 0xFF0F if field == IF else 0xFFFF
            current_address = state[MLO] + state[MHI]
            match = g.and_(
                [b if address >> i & 1 else one - b for i, b in enumerate(current_address)]
                + [one - state[BUS][0]],
                f"phase.io{field}.address",
            )
            write += g.and_([fam[W1VAL] + fam[W2VAL], match], f"phase.io{field}.write")
            if field == IF:
                write += fam[PHASE_ACK]
        data = val
        if feedback and field != BUS:
            packet_values[field] = [
                g.token_feature(f"feedback.{field}.{i}", lambda t: 0) for i in range(8)
            ]
            data = [a + b for a, b in zip(val, packet_values[field])]
            write += packet
        state[field] = g.slot_head(
            f"state.{field}", {0: write}, {0: one}, {i + 2: b for i, b in enumerate(data)}, one
        )
    wake_event = g.token_feature("WAKE", lambda t: int(t == WAKE))
    wake = g.slot_head(
        "wake",
        {0: wake_event + fam[STATUS] + (packet if feedback else 0)},
        {0: one},
        {2: wake_event},
        one,
    )[0]
    pc, sp = state[PCLO] + state[PCHI], state[SPLO] + state[SPHI]
    af, flags, status = state[A], state[F], state[STATUS]
    pairs = [state[C] + state[B], state[E] + state[D], state[L] + state[H], sp]
    zp = const(0, 16)
    addr = state[MLO] + state[MHI]
    key_rows = g.onehot_of_bits(addr[:7], "memory.key")

    def eq(bits, value, name):
        return g.and_([b if value >> i & 1 else one - b for i, b in enumerate(bits)], name)

    def choose(cases, n, name):
        return g.select_bits([([cond], v) for cond, v in cases], n, name)

    def increment(bits, n, name):
        return g.increment(bits, n, name)

    def select_default(cases, old, name):
        enabled = sum((cond for cond, _ in cases), const(0)[0])
        return choose(cases + [(one - enabled, old)], len(old), name)

    def match_page(bits, base, name):
        direct = eq(bits[7:], base >> 7, name)
        if 0xC000 <= base < 0xDE00:
            direct += eq(bits[7:], (base + 0x2000) >> 7, name + ".echo")
        if base == 0xFE80:
            direct = g.and_([direct, eq(bits[5:7], 0, name + ".oam.tail")], name + ".oam")
        return direct

    def allowed(bits, name, write=False):
        if not bus_control:
            return one
        hram = g.and_(
            [eq(bits[8:], 255, name + ".ff"), bits[7], one - eq(bits[:8], 255, name + ".ie")],
            name + ".hram",
        )
        restart = eq(bits, 0xFF46, name + ".restart") if write else one * 0
        dma = one - g.and_([state[BUS][0], one - hram - restart], name + ".dma")
        vram = one - g.and_(
            [state[BUS][3 if split_bus and write else 1], eq(bits[13:], 4, name + ".vram.range")],
            name + ".vram",
        )
        oam = one - g.and_(
            [state[BUS][4 if split_bus and write else 2], eq(bits[8:], 0xFE, name + ".oam.range")],
            name + ".oam",
        )
        return g.and_([dma, vram, oam], name + ".allowed")

    def unused_io(bits, name):
        individual = sum(
            (
                eq(bits[:8], address, name + f".{address}")
                for address in (3, 8, 9, 10, 11, 12, 13, 14, 0x15, 0x1F, 0x27, 0x28, 0x29)
            ),
            const(0)[0],
        )
        high_range = g.and_(
            [one - bits[7], bits[6], g.node(g.t_ge(from_bits(bits[:6]), 12, 0, 63), name + ".4c")],
            name + ".4c-7f",
        )
        return g.and_([eq(bits[8:], 255, name + ".ff"), individual + high_range], name + ".unused")

    seed_flag = fam[SEED_VAL]
    write_flag = fam[W1VAL] + fam[W2VAL] if timed_writes else fam[MVAL] + fam[M2VAL]
    if bus_control:
        write_flag = g.and_(
            [write_flag, allowed(addr, "memory.write.bus", True)], "memory.write.allowed"
        )
    if dmg_io:
        write_flag = g.and_(
            [write_flag, one - unused_io(addr, "memory.write.io")], "memory.write.mapped"
        )
    page_writes = {}

    def page_match(bits, base, kind, name):
        match = match_page(bits, base, name)
        if kind.startswith("eram"):
            if mapper != "mbc3":
                return one * 0
            bank = int(kind[4:])
            match = g.and_(
                [match, state[RAMENABLE][0], eq(state[RAMBANK], bank, name + ".bank")],
                name + ".enabled",
            )
        return match

    for base, kind in pages:
        if rom_size and kind == "rom":
            continue
        if base % 128 or not (kind in ("rom", "ram") or kind.startswith("eram")):
            raise ValueError("pages must be aligned 128-byte rom/ram windows")
        active = g.and_(
            [
                seed_flag + (write_flag if kind != "rom" else 0),
                page_match(addr, base, kind, f"write.window.{base}.{kind}"),
            ],
            f"write.{base}",
        )
        page_writes[base, kind] = {
            row: (
                k + active - one
                if compact_address_gates
                else g.and_([k, active], f"write.{base}.{row}")
            )
            for row, k in enumerate(key_rows)
        }
    ie, irq = state[IE], state[IF]

    def memory(bits, name):
        rows = g.onehot_of_bits(bits[:7], name + ".row")
        output = const(0)
        valid = const(0)[0]
        if rom_size:
            bankbits = (rom_size // 16384).bit_length() - 1
            if mapper == "none":
                physical = bits[:15] + [one * 0] * (bankbits - 1)
            else:
                physical = bits[:14] + [
                    g.and_([bits[14], b], name + f".bankbit{i}")
                    for i, b in enumerate(state[ROMBANK][:bankbits])
                ]
            rb, rt = packed_rom.read(g, physical, rom_size, name + ".rom", one - bits[15])
            output = rb
            valid = one - bits[15]
            tables.update(rt)
        for base, kind in pages:
            if rom_size and kind == "rom":
                continue
            window = page_match(bits, base, kind, name + f".window.{base}.{kind}")
            valid += window
            q = {
                row: (
                    window + sel - one
                    if compact_address_gates
                    else g.and_([window, sel], name + f".query.{base}.{row}")
                )
                for row, sel in enumerate(rows)
            }
            data = g.slot_head(
                name + f".page.{base}",
                page_writes[base, kind],
                q,
                {i + 2: b for i, b in enumerate(val)},
                one,
            )
            if kind != "rom":
                ram_heads.append((len(g.nodes) - 1, base, kind))
            output = [a + b for a, b in zip(output, data)]
        if mapper == "mbc3":
            cartridge = eq(bits[13:16], 5, name + ".eram")
            unavailable = one - g.and_(
                [state[RAMENABLE][0], eq(state[RAMBANK][2:], 0, name + ".ram.validbank")],
                name + ".ram.available",
            )
            openbus = g.and_([cartridge, unavailable], name + ".ram.openbus")
            output = [b + openbus for b in output]
            valid += openbus
        unusable = g.and_(
            [
                eq(bits[8:], 0xFE, name + ".unusable.page"),
                bits[7],
                one - g.zero(bits[5:7], name + ".unusable.low"),
            ],
            name + ".unusable",
        )
        output = [b + unusable for b in output]
        valid += unusable
        isif = eq(bits, 0xFF0F, name + ".IF")
        isie = eq(bits, 0xFFFF, name + ".IE")
        # Special interrupt registers are authoritative state heads, not host responses.
        output = choose(
            [(isif, state[IF]), (isie, state[IE]), (one - isif - isie, output)], 8, name + ".io"
        )
        valid += g.and_([one - valid, isif + isie], name + ".special.valid")
        if dmg_io:
            unused = unused_io(bits, name + ".io.unused")
            ff = eq(bits[8:], 255, name + ".io.page")
            masks = [(unused, const(255))]
            for address, mask in [(0, 0xC0), (2, 0x7E), (7, 0xF8), (15, 0xE0), (0x41, 0x80)]:
                active = g.and_(
                    [ff, eq(bits[:8], address, name + f".io.reg{address}")],
                    name + f".io.mask{address}",
                )
                masks.append((active, [one if mask >> i & 1 else b for i, b in enumerate(output)]))
            output = select_default(masks, output, name + ".io.read")
            valid += g.and_([one - valid, unused], name + ".io.unused.valid")
        if bus_control:
            ok = allowed(bits, name + ".bus")
            output = choose([(ok, output), (one - ok, const(255))], 8, name + ".bus.result")
            valid = one - g.and_([ok, one - valid], name + ".bus.valid")
        return output, valid

    pc1 = increment(pc, 1, "pc+1")
    # The HALT bug suppresses exactly the opcode fetch's PC increment.
    fetch1 = select_default([(status[4], pc)], pc1, "fetch1")
    fetch2 = increment(fetch1, 1, "fetch2")
    fetch3 = increment(fetch2, 1, "fetch3")
    op, valid_op = memory(pc, "fetch.op")
    imm, valid_imm = memory(fetch1, "fetch.imm")
    high, valid_high = memory(fetch2, "fetch.high")
    if timed_reads:
        if timed_fetches:
            first = capture(op + [valid_op], FETCH_OPCODE, "fetch.op.latch")
            second = capture(imm + [valid_imm], FETCH_OPERAND, "fetch.imm.latch")
            third = capture(high + [valid_high], FETCH_HIGH, "fetch.high.latch")
            op, imm, high = first[:8], second[:8], third[:8]
            valid_op, valid_imm, valid_high = first[8], second[8], third[8]
        else:
            fetch = capture(
                op + imm + high + [valid_op, valid_imm, valid_high], PREPARE, "fetch.latch"
            )
            op, imm, high = fetch[:8], fetch[8:16], fetch[16:24]
            valid_op, valid_imm, valid_high = fetch[24:]
        boundary = capture(ie + irq, BOUNDARY if timed_fetches else PREPARE, "boundary.irq")
        ie, irq = boundary[:8], boundary[8:]
    opcodes = {i: eq(op, i, f"op.{i:02x}") for i in range(256)}
    cb_ops = {i: eq(imm, i, f"cb.{i:02x}") for i in range(256)}
    cond = [one - flags[7], flags[7], one - flags[4], flags[4]]
    reg = [state[f] if f is not None else None for f in REGS]
    # Select one shared read address for every base/CB data-read class.
    read_cases, read_enable, read2_enable = [], const(0)[0], const(0)[0]
    read_times = []
    for opcode in range(256):
        x, y, z, p, q = (
            opcode >> 6,
            (opcode >> 3) & 7,
            opcode & 7,
            (opcode >> 4) & 3,
            (opcode >> 3) & 1,
        )
        address, enabled, second, read_cycle = None, one, False, 8
        if x == 0 and z == 2 and q:
            address = pairs[min(2, p)]
        elif x == 0 and z in (4, 5) and y == 6 or x in (1, 2) and z == 6 and opcode != 0x76:
            address = pairs[2]
        elif opcode == 0xCB:
            address = pairs[2]
            enabled = eq(imm[:3], 6, "cb.memory")
            read_cycle = 12
        elif x == 3 and z == 0 and y < 4:
            address, enabled, second = sp, cond[y], True
            read_cycle = 12
        elif x == 3 and z == 1 and (not q or p < 2):
            address, second = sp, True
        elif opcode in (0xF0, 0xF2, 0xFA):
            read_cycle = 16 if opcode == 0xFA else 12 if opcode == 0xF0 else 8
            address = (
                imm + const(0xFF)
                if opcode == 0xF0
                else state[C] + const(0xFF)
                if opcode == 0xF2
                else imm + high
            )
        if address is not None:
            active = g.and_([opcodes[opcode], enabled], f"read.{opcode:02x}")
            read_cases.append((active, address))
            read_times.append((active, const(read_cycle)))
            read_enable += active
            if second:
                read2_enable += active
    data_addr = choose(read_cases + [(one - read_enable, zp)], 16, "read.address")
    data, valid_data = memory(data_addr, "read.data")
    data2, valid_data2 = memory(increment(data_addr, 1, "read.address+1"), "read.data2")
    if timed_reads:
        first = capture(data + [valid_data], SAMPLE, "read.latch")
        second = capture(data2 + [valid_data2], SAMPLE2, "read2.latch")
        data, valid_data = first[:8], first[8]
        data2, valid_data2 = second[:8], second[8]
    reg[6] = data
    source = choose([(eq(op[:3], i, f"source.{i}"), r) for i, r in enumerate(reg)], 8, "source")
    dest = choose([(eq(op[3:6], i, f"dest.{i}"), r) for i, r in enumerate(reg)], 8, "dest")
    immediate_alu = sum((opcodes[i] for i in range(0xC6, 0x100, 8)), const(0)[0])
    operand = select_default([(immediate_alu, imm)], source, "operand")

    def alu_add(a, b, carry_in, subtract, name):
        bb = [one - v for v in b] if subtract else b
        result, carries = g.add(a, bb, name + ".base")
        if subtract:
            # a + ~b + (1 - borrow)
            extra = one - carry_in
        else:
            extra = carry_in
        result2, carry2 = g.add(result, [extra] + const(0, 7), name + ".carry")
        hc = carries[3] + carry2[3]  # disjoint carries, since first sum may carry or overflow on +1
        cc = carries[7] + carry2[7]
        if subtract:
            hc, cc = one - hc, one - cc
        outflags = const(0)
        outflags[7], outflags[6], outflags[5], outflags[4] = (
            g.zero(result2, name + ".zero"),
            one * subtract,
            hc,
            cc,
        )
        return result2, outflags

    arithmetic = []
    for i in range(8):
        if i < 4 or i == 7:
            arithmetic.append(
                alu_add(
                    af, operand, flags[4] if i in (1, 3) else const(0)[0], i in (2, 3, 7), f"alu{i}"
                )
            )
        else:
            if i == 4:
                result = [
                    g.and_([a, b], f"and{i}.{j}") for j, (a, b) in enumerate(zip(af, operand))
                ]
            elif i == 5:
                result = [g.bitxor(a, b, f"xor.{j}") for j, (a, b) in enumerate(zip(af, operand))]
            else:
                result = [
                    a + b - g.and_([a, b], f"or.{j}") for j, (a, b) in enumerate(zip(af, operand))
                ]
            outflags = const(0)
            outflags[7], outflags[5] = g.zero(result, f"alu{i}.zero"), one * (i == 4)
            arithmetic.append((result, outflags))
    inc = increment(dest, 1, "inc8")
    dec = increment(dest, 255, "dec8")
    incflags = const(0)
    incflags[7], incflags[5], incflags[4] = (
        g.zero(inc, "inc.zero"),
        eq(dest[:4], 15, "inc.h"),
        flags[4],
    )
    decflags = const(0)
    decflags[7], decflags[6], decflags[5], decflags[4] = (
        g.zero(dec, "dec.zero"),
        one,
        eq(dest[:4], 0, "dec.h"),
        flags[4],
    )
    pair_src = choose(
        [(eq(op[4:6], i, f"pair.source{i}"), r) for i, r in enumerate(pairs)], 16, "pair.source"
    )
    addhl, hlcarry = g.add(pairs[2], pair_src, "add.hl")
    hlflags = const(0)
    hlflags[7], hlflags[5], hlflags[4] = flags[7], hlcarry[11], hlcarry[15]
    signed = imm + [imm[7]] * 8
    addsp, spcarry = g.add(sp, signed, "add.sp")
    spflags = const(0)
    spflags[5], spflags[4] = spcarry[3], spcarry[7]

    def rotate(v, i, zero, name):
        if i == 0:
            result, carry = [v[7]] + v[:7], v[7]
        elif i == 1:
            result, carry = v[1:] + [v[0]], v[0]
        elif i == 2:
            result, carry = [flags[4]] + v[:7], v[7]
        elif i == 3:
            result, carry = v[1:] + [flags[4]], v[0]
        elif i == 4:
            result, carry = const(0, 1) + v[:7], v[7]
        elif i == 5:
            result, carry = v[1:] + [v[7]], v[0]
        elif i == 6:
            result, carry = v[4:] + v[:4], const(0)[0]
        else:
            result, carry = v[1:] + const(0, 1), v[0]
        f = const(0)
        f[7], f[4] = g.zero(result, name + ".z") if zero else const(0)[0], carry
        return result, f

    cb_source = choose(
        [(eq(imm[:3], i, f"cb.src{i}"), r) for i, r in enumerate(reg)], 8, "cb.source"
    )
    cb_rotate = [rotate(cb_source, i, True, f"cb.rot{i}") for i in range(8)]
    # DAA conditions are computed from the incoming binary flags and byte.
    aval = from_bits(af)
    greater99 = g.node(g.t_ge(aval, 0x9A, 0, 255), "daa.gt99")
    greater9 = g.node(g.t_ge(from_bits(af[:4]), 10, 0, 15), "daa.gt9")
    need60 = flags[4] + g.and_([one - flags[4], one - flags[6], greater99], "daa.60")
    need6 = flags[5] + g.and_([one - flags[5], one - flags[6], greater9], "daa.6")
    adjust = [const(0)[0], need6, need6, const(0)[0], const(0)[0], need60, need60, const(0)[0]]
    plus = g.add(af, adjust, "daa.plus")[0]
    minus = alu_add(af, adjust, const(0)[0], True, "daa.minus")[0]
    daa = choose([(flags[6], minus), (one - flags[6], plus)], 8, "daa")
    daaf = const(0)
    daaf[7], daaf[6], daaf[4] = g.zero(daa, "daa.zero"), flags[6], need60

    changes = {r: [] for r in REGISTER_FIELDS}
    pc_cases, write1, write2, cycles, lengths = [], [], [], [], []
    read_ok = one - g.and_([read_enable, one - valid_data], "invalid.read")
    read_ok2 = one - g.and_([read2_enable, one - valid_data2], "invalid.read2")
    validity = [valid_op, read_ok, read_ok2]
    pc_after = {1: fetch1, 2: fetch2, 3: fetch3}
    spminus1 = increment(sp, 65535, "sp-1")
    spminus2 = increment(sp, 65534, "sp-2")
    spplus2 = increment(sp, 2, "sp+2")
    pair_inc = [increment(pair, 1, f"pair{i}+1") for i, pair in enumerate(pairs)]
    pair_dec = [increment(pair, 65535, f"pair{i}-1") for i, pair in enumerate(pairs)]
    jr = g.add(fetch2, signed, "jr")[0]
    legal = one - sum((opcodes[i] for i in ILLEGAL), const(0)[0])
    halt, status_ime, _status_delay, _status_halted, status_stop, _status_bug = (
        [],
        [],
        [],
        [],
        [],
        [],
    )

    def assign(r, value, active):
        changes[r].append((active, value))

    def pair_assign(p, value, active):
        lo, hi = ([C, B], [E, D], [L, H], [SPLO, SPHI])[p]
        assign(lo, value[:8], active)
        assign(hi, value[8:], active)

    def register_assign(r, value, active):
        if r == 6:
            write1.append((active, pairs[2], value))
        else:
            assign(REGS[r], value, active)

    def stack_push(value, active):
        write1.append((active, spminus1, value[8:]))
        write2.append((active, spminus2, value[:8]))
        pair_assign(3, spminus2, active)

    for opcode in range(256):
        if opcode in ILLEGAL:
            continue
        active = opcodes[opcode]
        x, y, z, p, q = (
            opcode >> 6,
            (opcode >> 3) & 7,
            opcode & 7,
            (opcode >> 4) & 3,
            (opcode >> 3) & 1,
        )
        size, cy, nextpc = 1, 4, None
        if x == 1:
            if opcode == 0x76:
                halt.append(active)
            else:
                register_assign(y, reg[z], active)
                cy = 8 if 6 in (y, z) else 4
        elif x == 2:
            result, f = arithmetic[y]
            if y != 7:
                assign(A, result, active)
            assign(F, f, active)
            cy = 8 if z == 6 else 4
        elif x == 0:
            if z == 0:
                if y == 1:
                    size, cy = 3, 20
                    write1.append((active, imm + high, sp[:8]))
                    write2.append((active, increment(imm + high, 1, "store.sp+1"), sp[8:]))
                elif y == 2:
                    size = 2
                    status_stop.append(active)
                elif y >= 3:
                    size = 2
                    take = one if y == 3 else cond[y - 4]
                    nextpc = choose([(take, jr), (one - take, fetch2)], 16, f"jr.{y}")
                    cycles += [
                        (g.and_([active, take], f"jr.taken{y}"), 12),
                        (g.and_([active, one - take], f"jr.not{y}"), 8),
                    ]
                    cy = None
            elif z == 1:
                if not q:
                    size, cy = 3, 12
                    pair_assign(p, imm + high, active)
                else:
                    cy = 8
                    pair_assign(2, addhl, active)
                    assign(F, hlflags, active)
            elif z == 2:
                address = pairs[min(2, p)]
                if q:
                    assign(A, data, active)
                else:
                    write1.append((active, address, af))
                if p >= 2:
                    pair_assign(2, pair_inc[2] if p == 2 else pair_dec[2], active)
                cy = 8
            elif z == 3:
                pair_assign(p, pair_dec[p] if q else pair_inc[p], active)
                cy = 8
            elif z in (4, 5):
                register_assign(y, inc if z == 4 else dec, active)
                assign(F, incflags if z == 4 else decflags, active)
                cy = 12 if y == 6 else 4
            elif z == 6:
                size, cy = 2, 12 if y == 6 else 8
                register_assign(y, imm, active)
            elif y < 4:
                r, f = rotate(af, y, False, f"rotate.a{y}")
                assign(A, r, active)
                assign(F, f, active)
            elif y == 4:
                assign(A, daa, active)
                assign(F, daaf, active)
            elif y == 5:
                assign(A, [one - b for b in af], active)
                assign(F, flags[:5] + [one, one, flags[7]], active)
            elif y == 6:
                assign(F, const(0, 4) + [one, const(0)[0], const(0)[0], flags[7]], active)
            else:
                assign(
                    F, const(0, 4) + [one - flags[4], const(0)[0], const(0)[0], flags[7]], active
                )
        elif z == 0:
            if y < 4:
                take = cond[y]
                nextpc = choose([(take, data + data2), (one - take, fetch1)], 16, f"ret.{y}")
                pair_assign(3, spplus2, g.and_([active, take], f"ret.sp{y}"))
                cycles += [
                    (g.and_([active, take], f"ret.yes{y}"), 20),
                    (g.and_([active, one - take], f"ret.no{y}"), 8),
                ]
                cy = None
            elif y in (4, 6):
                size, cy = 2, 12
                if y == 4:
                    write1.append((active, imm + const(0xFF), af))
                else:
                    assign(A, data, active)
            else:
                size, cy = 2, 16 if y == 5 else 12
                if y == 5:
                    pair_assign(3, addsp, active)
                else:
                    pair_assign(2, addsp, active)
                assign(F, spflags, active)
        elif z == 1:
            if not q:
                if p == 3:
                    assign(F, const(0, 4) + data[4:], active)
                    assign(A, data2, active)
                else:
                    pair_assign(p, data + data2, active)
                pair_assign(3, spplus2, active)
                cy = 12
            elif p < 2:
                nextpc = data + data2
                pair_assign(3, spplus2, active)
                cy = 16
                if p == 1:
                    status_ime.append(active)
            elif p == 2:
                nextpc = pairs[2]
            else:
                pair_assign(3, pairs[2], active)
                cy = 8
        elif z == 2:
            if y < 4:
                size = 3
                take = cond[y]
                nextpc = choose([(take, imm + high), (one - take, fetch3)], 16, f"jp.{y}")
                cycles += [
                    (g.and_([active, take], f"jp.yes{y}"), 16),
                    (g.and_([active, one - take], f"jp.no{y}"), 12),
                ]
                cy = None
            else:
                size, cy = (1, 8) if y in (4, 6) else (3, 16)
                address = state[C] + const(0xFF) if y in (4, 6) else imm + high
                if y < 6:
                    write1.append((active, address, af))
                else:
                    assign(A, data, active)
        elif z == 3:
            if y == 0:
                nextpc = imm + high
                size, cy = 3, 16
            elif y == 1:
                size, cy = 2, None
                for cb in range(256):
                    group, bit, r = cb >> 6, (cb >> 3) & 7, cb & 7
                    cbactive = g.and_([active, cb_ops[cb]], f"cb.active{cb}")
                    if group == 0:
                        value, f = cb_rotate[bit]
                        register_assign(r, value, cbactive)
                        assign(F, f, cbactive)
                    elif group == 1:
                        f = const(0)
                        f[7], f[5], f[4] = one - cb_source[bit], one, flags[4]
                        assign(F, f, cbactive)
                    else:
                        value = cb_source[:]
                        value[bit] = one * (group == 3)
                        register_assign(r, value, cbactive)
                    cycles.append((cbactive, 12 if group == 1 and r == 6 else 16 if r == 6 else 8))
            # DI/EI status fields are handled below.
        elif z == 4:
            size, cy = 3, None
            take = cond[y]
            taking = g.and_([active, take], f"call.yes{y}")
            nextpc = choose([(take, imm + high), (one - take, fetch3)], 16, f"call.{y}")
            stack_push(fetch3, taking)
            cycles += [(taking, 24), (g.and_([active, one - take], f"call.no{y}"), 12)]
        elif z == 5:
            if not q:
                stack_push(flags + af if p == 3 else pairs[p], active)
                cy = 16
            else:
                size, cy, nextpc = 3, 24, imm + high
                stack_push(fetch3, active)
        elif z == 6:
            size, cy = 2, 8
            result, f = arithmetic[y]
            if y != 7:
                assign(A, result, active)
            assign(F, f, active)
        else:
            nextpc = const(y * 8, 16)
            stack_push(fetch1, active)
            cy = 16
        pc_cases.append((active, pc_after[size] if nextpc is None else nextpc))
        lengths.append((active, size))
        if cy is not None:
            cycles.append((active, cy))

    pending = [g.and_([ie[i], irq[i]], f"pending{i}") for i in range(5)]
    priority = [
        g.and_([pending[i]] + [one - pending[j] for j in range(i)], f"priority{i}")
        for i in range(5)
    ]
    any_pending = sum(priority, const(0)[0])
    stopped = g.and_([status[3], one - wake], "stopped")
    service = g.and_([status[0], any_pending, one - stopped], "service")
    asleep = g.and_([status[2], one - any_pending], "asleep")
    execute = g.and_([one - stopped, one - service, one - asleep], "execute")
    vector = choose(
        [(p, const(0x40 + i * 8, 16)) for i, p in enumerate(priority)], 16, "irq.vector"
    )
    acknowledged = [
        g.and_([b, one - priority[i]], f"ack{i}") if i < 5 else b for i, b in enumerate(irq)
    ]
    halt_bug = g.and_([opcodes[0x76], one - status[0], any_pending], "halt.bug")
    oldime, delay = status[0], status[1]
    di, ei, reti = opcodes[0xF3], opcodes[0xFB], opcodes[0xD9]
    nextime = g.and_(
        [
            one - di,
            oldime
            + g.and_(
                [one - oldime, delay + g.and_([one - delay, reti], "reti.ime")], "ime.enabled"
            ),
        ],
        "ime",
    )
    nextdelay = g.and_([ei, one - oldime, one - delay], "ei.delay")
    nextstatus = [
        nextime,
        nextdelay,
        sum(halt, const(0)[0]) - halt_bug,
        sum(status_stop, const(0)[0]),
        halt_bug,
    ] + const(0, 3)
    assign(STATUS, nextstatus, one)
    nextpc = choose(pc_cases, 16, "next.pc")
    assign(PCLO, nextpc[:8], one)
    assign(PCHI, nextpc[8:], one)
    generated = {r: select_default(cases, state[r], f"next.reg{r}") for r, cases in changes.items()}

    # Boundary events select architectural transitions entirely inside the circuit.
    for r in REGISTER_FIELDS:
        generated[r] = select_default([(execute, generated[r])], state[r], f"execute.reg{r}")
    irq_status = [const(0)[0], status[1], const(0)[0], const(0)[0], const(0)[0]] + const(0, 3)
    generated[STATUS] = select_default([(service, irq_status)], generated[STATUS], "irq.status")
    for r, bits in [
        (PCLO, vector[:8]),
        (PCHI, vector[8:]),
        (SPLO, spminus2[:8]),
        (SPHI, spminus2[8:]),
    ]:
        generated[r] = select_default([(service, bits)], generated[r], f"irq.reg{r}")
    write1 = [
        (g.and_([execute, a], f"execute.write1.{i}"), addr, v)
        for i, (a, addr, v) in enumerate(write1)
    ] + [(service, spminus1, pc[8:])]
    write2 = [
        (g.and_([execute, a], f"execute.write2.{i}"), addr, v)
        for i, (a, addr, v) in enumerate(write2)
    ] + [(service, spminus2, pc[:8])]

    write_permissions = {}

    def emit_write(cases, name):
        enabled = sum((a for a, _, _ in cases), const(0)[0])
        address = choose(
            [(a, addr) for a, addr, _ in cases] + [(one - enabled, zp)], 16, name + ".address"
        )
        value = choose(
            [(a, v) for a, _, v in cases] + [(one - enabled, const(0))], 8, name + ".value"
        )
        # ROM writes are legal no-ops for mapper-less cartridges.
        available = sum(
            (page_match(address, b, k, name + f".window{b}.{k}") for b, k in pages if k != "rom"),
            const(0)[0],
        )
        if dmg_io:
            available += g.and_(
                [one - available, unused_io(address, name + ".io")], name + ".unused.available"
            )
        romwrite = g.and_([one - address[15], one - address[14]], name + ".rom0") + g.and_(
            [one - address[15], address[14]], name + ".rom1"
        )
        if mapper == "mbc3":
            cartridge = eq(address[13:16], 5, name + ".eram")
            unavailable = one - g.and_(
                [state[RAMENABLE][0], eq(state[RAMBANK][2:], 0, name + ".ram.validbank")],
                name + ".ram.available",
            )
            available += g.and_([cartridge, unavailable], name + ".ignored.eram")
        unusable = g.and_(
            [
                eq(address[8:], 0xFE, name + ".unusable.page"),
                address[7],
                one - g.zero(address[5:7], name + ".unusable.low"),
            ],
            name + ".unusable",
        )
        valid = one - g.and_([enabled, one - available - romwrite - unusable], name + ".invalid")
        if bus_control:
            ok = allowed(address, name + ".bus", True)
            if timed_writes:
                ok = capture(
                    [ok], WRITE_PHASE if name == "write1" else WRITE2_PHASE, name + ".permission"
                )[0]
                write_permissions[name] = ok
            valid = one - g.and_([ok, one - valid], name + ".bus.valid")
        return enabled, address, value, valid

    w1, wa1, wv1, valid1 = emit_write(write1, "write1")
    w2, wa2, wv2, valid2 = emit_write(write2, "write2")
    # Echo pages are mapped by match_page; IF and IE are coherently updated by CPU writes.
    for r, address in [(IF, 0xFF0F), (IE, 0xFFFF)]:
        if timed_writes:
            # Early ACK and phase value tokens already updated the live head.
            generated[r] = state[r]
            continue
        first = g.and_([w1, eq(wa1, address, f"{r}.write1.addr")], f"{r}.write1")
        second = g.and_([w2, eq(wa2, address, f"{r}.write2.addr")], f"{r}.write2")
        if bus_control:
            first = g.and_([first, allowed(wa1, f"io{r}.bus1", True)], f"io{r}.allowed1")
            second = g.and_([second, allowed(wa2, f"io{r}.bus2", True)], f"io{r}.allowed2")
        base = (
            select_default([(service, acknowledged)], state[r], "irq.IF") if r == IF else state[r]
        )
        generated[r] = select_default([(first, wv1), (second, wv2)], base, f"next.io{r}")
    if mapper == "mbc3":
        for r, region in [(RAMENABLE, 0), (ROMBANK, 1), (RAMBANK, 2)]:
            result = state[r]
            for i, (enabled, address, value) in enumerate([(w1, wa1, wv1), (w2, wa2, wv2)]):
                active = g.and_(
                    [enabled, eq(address[13:], region, f"mapper.{r}.{i}.region")], f"mapper.{r}.{i}"
                )
                if bus_control:
                    active = g.and_(
                        [
                            active,
                            write_permissions[f"write{i + 1}"]
                            if timed_writes
                            else allowed(address, f"mapper{r}.{i}.bus", True),
                        ],
                        f"mapper{r}.{i}.allowed",
                    )
                if r == ROMBANK:
                    zero = g.zero(value[:7], f"mapper.bank.zero{i}")
                    value = [value[0] + zero] + value[1:7] + const(0, 1)
                elif r == RAMENABLE:
                    value = [eq(value[:4], 10, f"mapper.ram.enable{i}")] + const(0, 7)
                result = select_default([(active, value)], result, f"mapper.next.{r}.{i}")
            generated[r] = result
    length2 = sum((a for a, n in lengths if n >= 2), const(0)[0])
    length3 = sum((a for a, n in lengths if n >= 3), const(0)[0])
    if timed_fetches:
        # STOP advances PC over its padding without another M-cycle. Oscillator
        # and STOP edge behavior remain separate hardware-qualification gates.
        length2 -= opcodes[0x10]
    validity += [
        legal,
        valid1,
        valid2,
        one - g.and_([length2, one - valid_imm], "bad.imm"),
        one - g.and_([length3, one - valid_high], "bad.high"),
    ]
    instruction_valid = g.and_(validity, "valid.instruction")
    valid = g.and_(
        [one - g.and_([execute, one - instruction_valid], "bad.execute"), valid1, valid2],
        "valid.boundary",
    )
    haltbit = generated[STATUS][2] + generated[STATUS][3]
    generated |= {
        MLO: wa1[:8],
        MHI: wa1[8:],
        MVAL: wv1,
        M2LO: wa2[:8],
        M2HI: wa2[8:],
        M2VAL: wv2,
        ACK: acknowledged,
        CONTROL: [w1, w2, haltbit, one - valid, service] + const(0, 3),
        CYCLES: choose(
            [
                (execute, choose(cycles, 8, "instruction.cycles")),
                (service, const(20)),
                (one - execute - service, const(4)),
            ],
            8,
            "boundary.cycles",
        ),
    }
    flat = [b for r in FIELDS for b in generated[r]]
    latch = []
    for i in range(0, len(flat), 120):
        latch += g.slot_head(
            f"latch.{i}",
            {0: step},
            {0: one},
            {j + 2: b for j, b in enumerate(flat[i : i + 120])},
            one,
        )
    out = {r: latch[i * 8 : (i + 1) * 8] for i, r in enumerate(FIELDS)}
    ct = out[CONTROL]
    cases = [
        ([step, one - ct[3]], const(0, family_bits) + const(FEEDBACK))
        if feedback
        else ([step, one - ct[3]], const(PCLO, family_bits) + out[PCLO]),
        ([step, ct[3]], const(0, family_bits) + const(TRAP)),
    ]
    if timed_reads:
        first_time = choose(read_times, 8, "read.time")
        second_time = increment(first_time, 4, "read2.time")
        if bus_start:
            first_time = increment(first_time, 252, "read.start")
            second_time = increment(second_time, 252, "read2.start")
        first_time = choose(
            [(g.and_([execute, read_enable], "read.active"), first_time)], 8, "read.when"
        )
        second_time = choose(
            [(g.and_([execute, read2_enable], "read2.active"), second_time)], 8, "read2.when"
        )
        prepare = g.token_feature("PREPARE", lambda t: int(t == PREPARE))
        cases += [
            ([prepare], const(0, family_bits) + const(FEEDBACK))
            if phase_feedback
            else ([prepare], const(READ_TIME, family_bits) + first_time),
            ([fam[READ_TIME]], const(READ2_TIME, family_bits) + second_time),
        ]
    if timed_writes:
        normal_first = choose(
            [
                (w2, increment(generated[CYCLES], 252, "write.first-4")),
                (one - w2, generated[CYCLES]),
            ],
            8,
            "write.first.normal",
        )
        first_when = choose(
            [(w1, select_default([(service, const(12))], normal_first, "write.first.irq"))],
            8,
            "write.first.when",
        )
        second_when = choose(
            [(w2, select_default([(service, const(16))], generated[CYCLES], "write.second.irq"))],
            8,
            "write.second.when",
        )
        if bus_start:
            first_when = choose(
                [(w1, increment(first_when, 252, "write.first.start"))], 8, "write.first.edge"
            )
            second_when = choose(
                [(w2, increment(second_when, 252, "write.second.start"))], 8, "write.second.edge"
            )
        if lcd_power_edges:
            # Only a power-bit toggle with all other LCDC bits retained. Its
            # earlier conflict write retains the old byte, so the sole visible
            # store occurs one T before the generic edge. All decisions live
            # in generated gates; the host receives no opcode or read answer.
            old_lcdc = g.slot_head(
                "power.LCDC",
                page_writes[0xFF00, "ram"],
                {row: one * int(row == 0x40) for row in range(128)},
                {i + 2: bit for i, bit in enumerate(val)},
                one,
            )
            ram_heads.append((len(g.nodes) - 1, 0xFF00, "ram"))

            def power_when(when, enabled, address, value, name):
                differences = [
                    g.bitxor(a, b, name + f".diff{i}")
                    for i, (a, b) in enumerate(zip(old_lcdc, value))
                ]
                power = g.and_(
                    [
                        enabled,
                        eq(address, 0xFF40, name + ".address"),
                        differences[7],
                        g.zero(differences[:7], name + ".retained"),
                    ],
                    name + ".active",
                )
                return select_default(
                    [(power, increment(when, 255, name + ".early"))], when, name + ".when"
                )

            first_when = power_when(first_when, w1, wa1, wv1, "power.first")
            second_when = power_when(second_when, w2, wa2, wv2, "power.second")
        if dmg_palette_edges:

            def palette_when(when, enabled, address, name):
                palette = g.and_(
                    [
                        enabled,
                        sum(eq(address, a, name + f".addr{a}") for a in (0xFF47, 0xFF48, 0xFF49)),
                    ],
                    name + ".active",
                )
                return select_default(
                    [(palette, increment(when, 254, name + ".early"))], when, name + ".when"
                )

            first_when = palette_when(first_when, w1, wa1, "palette.first")
            second_when = palette_when(second_when, w2, wa2, "palette.second")
        cases += [
            ([fam[READ2_TIME]], const(WRITE_TIME, family_bits) + first_when),
            ([fam[WRITE_TIME]], const(WRITE2_TIME, family_bits) + second_when),
            ([fam[WRITE2_TIME], service], const(PHASE_ACK, family_bits) + acknowledged),
            ([fam[WRITE2_TIME], one - service], const(NO_ACK, family_bits) + const(0)),
        ]
        for command, lo, hi, value, address, data, valid_write in [
            (WRITE_PHASE, W1LO, W1HI, W1VAL, wa1, wv1, valid1),
            (WRITE2_PHASE, W2LO, W2HI, W2VAL, wa2, wv2, valid2),
        ]:
            trigger = g.token_feature(
                f"write.command{command}", lambda t, command=command: int(t == command)
            )
            cases += [
                ([trigger, valid_write], const(lo, family_bits) + address[:8]),
                ([trigger, one - valid_write], const(0, family_bits) + const(TRAP)),
                ([fam[lo]], const(hi, family_bits) + address[8:]),
                ([fam[hi]], const(value, family_bits) + data),
            ]
    if timed_fetches:
        boundary_command = g.token_feature("BOUNDARY", lambda t: int(t == BOUNDARY))
        fetch_command = g.token_feature("FETCH_OPCODE", lambda t: int(t == FETCH_OPCODE))
        fetch_length = select_default(
            [(opcodes[0x10], const(1))],
            choose([(a, const(n)) for a, n in lengths], 8, "fetch.length"),
            "fetch.bus.length",
        )
        cases += [
            ([boundary_command], const(FETCH_STATE, family_bits) + [execute] + const(0, 7)),
            ([fetch_command], const(FETCH_LENGTH, family_bits) + fetch_length),
        ]
    for i, r in enumerate(FIELDS[:-1]):
        active = fam[r] + (fam[NOVAL] if r == MVAL else fam[NO2] if r == M2VAL else 0)
        nxt = FIELDS[i + 1]
        if nxt in (MVAL, M2VAL):
            flag = ct[0 if nxt == MVAL else 1]
            no = NOVAL if nxt == MVAL else NO2
            cases += [
                ([active, flag], const(nxt, family_bits) + out[nxt]),
                ([active, one - flag], const(no, family_bits) + out[nxt]),
            ]
        else:
            cases.append(([active], const(nxt, family_bits) + out[nxt]))
    cases += [
        ([fam[CYCLES]], const(0, family_bits) + const(COMMIT)),
        ([commit, ct[2]], const(0, family_bits) + const(HALT)),
        ([commit, one - ct[2]], const(0, family_bits + 8)),
    ]
    bits = g.select_bits(cases, family_bits + 8, "next.token")
    code = [g.ffn([(2, b, one), (-1, one, one)], f"output.signed{i}") for i, b in enumerate(bits)]
    feedback_projections = None
    if feedback:
        cpu_mode = one - prepare if phase_feedback else one
        inputs = {next(iter(fam[0].terms)): cpu_mode}
        inputs.update({next(iter(e.terms)): cpu_mode for e in (commit, packet)})
        if phase_feedback:
            # The generated input must consume the emitted ACK, including its
            # IF-head write. A phase packet is not a register-commit packet.
            inputs[next(iter(fam[PHASE_ACK].terms))] = g.and_(
                [prepare, service], "feedback.phase.ack.active"
            )
            inputs[next(iter(fam[NO_ACK].terms))] = g.and_(
                [prepare, one - service], "feedback.phase.noack.active"
            )
            inputs.update(
                {
                    next(iter(feature.terms)): g.and_(
                        [prepare, service, bit], f"feedback.phase.payload{i}"
                    )
                    for i, (feature, bit) in enumerate(zip(val, acknowledged))
                }
            )
        for field, features in packet_values.items():
            # Ordinary field serialization leaves the second write address last.
            source = M2LO if field == MLO else M2HI if field == MHI else field
            inputs.update(
                {
                    next(iter(e.terms)): g.and_([cpu_mode, b], f"feedback.cpu.{field}.{i}")
                    if phase_feedback
                    else b
                    for i, (e, b) in enumerate(zip(features, out[source]))
                }
            )
        trace = []
        for field in FIELDS:
            if field in (MVAL, M2VAL):
                enabled = ct[0 if field == MVAL else 1]
                absent = NOVAL if field == MVAL else NO2
                family = g.select_bits(
                    [
                        ([enabled], const(field, family_bits)),
                        ([one - enabled], const(absent, family_bits)),
                    ],
                    family_bits,
                    f"feedback.family.{field}",
                )
            else:
                family = const(field, family_bits)
            trace.extend(family + out[field])
        if phase_feedback:
            for family, value in (
                (READ_TIME, first_time),
                (READ2_TIME, second_time),
                (WRITE_TIME, first_when),
                (WRITE2_TIME, second_when),
            ):
                trace.extend(const(family, family_bits) + value)
            ack_family = g.select_bits(
                [
                    ([service], const(PHASE_ACK, family_bits)),
                    ([one - service], const(NO_ACK, family_bits)),
                ],
                family_bits,
                "feedback.phase.ack",
            )
            trace.extend(
                ack_family
                + [
                    g.and_([service, bit], f"feedback.phase.ack{i}")
                    for i, bit in enumerate(acknowledged)
                ]
            )
            trace.extend(const(CONTROL, family_bits) + [prepare] + const(0, 7))
        feedback_projections = {"command": FEEDBACK, "inputs": inputs, "trace": trace}
    g.reschedule()
    return Compiled(
        g,
        code,
        state,
        latch,
        vocab_size=family_count * 256,
        family_bits=family_bits,
        tables={
            "rom_heads": tables,
            "ram_heads": ram_heads,
            "rom_size": rom_size,
            "mapper": mapper,
            "pages": pages,
            "bus_control": bus_control,
            "timed_reads": timed_reads,
            "timed_fetches": timed_fetches,
            "timed_writes": timed_writes,
            "dmg_io": dmg_io,
            "bus_start": bus_start,
            "split_bus": split_bus,
            **({"feedback_command": FEEDBACK} if feedback else {}),
            **({"phase_feedback": True} if phase_feedback else {}),
            **({"lcd_power_edges": True} if lcd_power_edges else {}),
            **({"dmg_palette_edges": True} if dmg_palette_edges else {}),
        },
        feedback=feedback_projections,
    )


def dmg_pages(cartridge_ram=True):
    """Complete DMG VRAM, WRAM, OAM, IO/HRAM and optional four-bank cartridge RAM."""
    ordinary = tuple(
        (base, "ram")
        for start, end in [(0x8000, 0xA000), (0xC000, 0xE000), (0xFE00, 0xFF00), (0xFF00, 0x10000)]
        for base in range(start, end, 128)
    )
    cartridge = (
        tuple((base, f"eram{bank}") for bank in range(4) for base in range(0xA000, 0xC000, 128))
        if cartridge_ram
        else ()
    )
    return ordinary + cartridge
