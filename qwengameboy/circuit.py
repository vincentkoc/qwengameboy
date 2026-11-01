"""Direct SM83 subset circuit. Python constructs gates; it never executes guest opcodes."""

from dataclasses import dataclass

from .vendor.q35.ir import Target
from .vendor.q35.prims import Circ

STEP, HALT, TRAP, COMMIT = 0, 1, 2, 3
SEED_LO, SEED_HI, SEED_VAL = 1, 2, 3
PCLO, PCHI, A, B, F, MLO, MHI, MVAL, NOVAL, CONTROL, CYCLES = range(4, 15)
FIELDS = [PCLO, PCHI, A, B, F, MLO, MHI, MVAL, CONTROL, CYCLES]
VOCAB = 15 * 256
SUPPORTED = {0x00, 0x3E, 0x06, 0x80, 0x05, 0x3C, 0xAF, 0x20, 0x18, 0xC3, 0xEA, 0xFA, 0x76}


def token(family, value):
    return family * 256 + value


def seed_tokens(program):
    if len(program) > 128:
        raise ValueError("spike ROM capacity is 128 bytes")
    return [
        t
        for addr, v in enumerate(program)
        for t in [token(SEED_LO, addr), token(SEED_HI, 0), token(SEED_VAL, v)]
    ]


class Logic(Circ):
    def bitxor(self, a, b, name):
        return a + b - 2 * self.and_([a, b], name)

    def add(self, a, b, name):
        """Parallel-prefix binary adder; no wide integers in bf16 residuals."""
        prop = [self.bitxor(x, y, f"{name}.p{i}") for i, (x, y) in enumerate(zip(a, b))]
        gen = [self.and_([x, y], f"{name}.g{i}") for i, (x, y) in enumerate(zip(a, b))]
        original = prop[:]
        distance = 1
        while distance < len(a):
            oldp, oldg = prop[:], gen[:]
            for i in range(distance, len(a)):
                gen[i] = oldg[i] + self.and_(
                    [oldp[i], oldg[i - distance]], f"{name}.g{distance}.{i}"
                )
                prop[i] = self.and_([oldp[i], oldp[i - distance]], f"{name}.p{distance}.{i}")
            distance *= 2
        result = [original[0]] + [
            self.bitxor(original[i], gen[i - 1], f"{name}.s{i}") for i in range(1, len(a))
        ]
        return result, gen

    def const(self, n, bits=8):
        return [self.one * ((n >> i) & 1) for i in range(bits)]

    def increment(self, bits, n, name):
        if n != 1:
            return self.add(bits, self.const(n, len(bits)), name)[0]
        carry = [self.one] + [self.and_(bits[:i], f"{name}.c{i}") for i in range(1, len(bits))]
        return [self.bitxor(x, c, f"{name}.s{i}") for i, (x, c) in enumerate(zip(bits, carry))]

    def zero(self, bits, name):
        return self.and_([self.one - b for b in bits], name)


@dataclass
class Compiled:
    graph: Logic
    code: list
    state: dict
    latch: list
    vocab_size: int = VOCAB
    family_bits: int = 4
    tables: dict | None = None
    feedback: dict | None = None


def compile_spike():
    c = Logic(Target(key_heads=16, value_heads=16, intermediate=3584))
    one = c.one
    family = {
        j: c.token_feature(f"family{j}", lambda t, j=j: int(t // 256 == j)) for j in range(15)
    }
    is_step = c.token_feature("step", lambda t: int(t == STEP))
    is_commit = c.token_feature("commit", lambda t: int(t == COMMIT))
    payload = [c.token_feature(f"payload{i}", lambda t, i=i: (t >> i) & 1) for i in range(8)]
    # Architectural registers are written only by generated field tokens.
    state = {}
    for f in (PCLO, PCHI, A, B, F, MLO, MHI):
        write = family[f]
        if f == MLO:
            write += family[SEED_LO]
        if f == MHI:
            write += family[SEED_HI]
        state[f] = c.slot_head(
            f"reg{f}", {0: write}, {0: one}, {2 + i: b for i, b in enumerate(payload)}, one
        )
    pc = state[PCLO] + state[PCHI]
    pc1 = c.increment(pc, 1, "pc+1")
    pc2 = c.increment(pc, 2, "pc+2")
    pc3 = c.increment(pc, 3, "pc+3")
    address = state[MLO] + state[MHI]

    def read_small(addr, name):
        high_zero = c.zero(addr[7:], name + ".window")
        seed_window = c.zero(address[7:], name + ".seed.window")
        write = c.and_([family[SEED_VAL], seed_window], name + ".seed")
        keys = c.onehot_of_bits(address[:7], name + ".key")
        queries = c.onehot_of_bits(addr[:7], name + ".query")
        return c.slot_head(
            name,
            {i: c.and_([write, k], name + f".write{i}") for i, k in enumerate(keys)},
            {i: c.and_([high_zero, q], name + f".read{i}") for i, q in enumerate(queries)},
            {2 + i: b for i, b in enumerate(payload)},
            one,
        )

    op = read_small(pc, "rom.op")
    imm = read_small(pc1, "rom.lo")
    hi = read_small(pc2, "rom.hi")

    def wram_window(bits, name):
        return c.and_(
            [b if (0xC000 >> i) & 1 else one - b for i, b in enumerate(bits) if i >= 7], name
        )

    wr = c.and_([family[MVAL], wram_window(address, "ram.write.window")], "ram.write")
    rq = wram_window(imm + hi, "ram.read.window")
    keys = c.onehot_of_bits(address[:7], "ram.key")
    queries = c.onehot_of_bits(imm[:7], "ram.query")
    ram = c.slot_head(
        "ram",
        {i: c.and_([wr, k], f"ram.write{i}") for i, k in enumerate(keys)},
        {i: c.and_([rq, q], f"ram.read{i}") for i, q in enumerate(queries)},
        {2 + i: b for i, b in enumerate(payload)},
        one,
    )
    select = {
        v: c.and_([b if v >> i & 1 else one - b for i, b in enumerate(op)], f"op{v:02x}")
        for v in sorted(SUPPORTED)
    }
    a, b, f = state[A], state[B], state[F]
    add, carry = c.add(a, b, "add.ab")
    inc = c.increment(a, 1, "inc.a")
    dec, _ = c.add(b, c.const(255), "dec.b")
    add_flags = c.const(0)
    add_flags[7], add_flags[5], add_flags[4] = c.zero(add, "add.zero"), carry[3], carry[7]
    inc_flags = c.const(0)
    inc_flags[7], inc_flags[5], inc_flags[4] = c.zero(inc, "inc.zero"), c.and_(a[:4], "inc.h"), f[4]
    dec_flags = c.const(0)
    dec_flags[7], dec_flags[6], dec_flags[5], dec_flags[4] = (
        c.zero(dec, "dec.zero"),
        one,
        c.zero(b[:4], "dec.h"),
        f[4],
    )
    next_a = c.select_bits(
        [
            ([select[v]], val)
            for v, val in [(0x3E, imm), (0xFA, ram), (0x80, add), (0x3C, inc), (0xAF, 0)]
        ]
        + [([one - select[0x3E] - select[0xFA] - select[0x80] - select[0x3C] - select[0xAF]], a)],
        8,
        "next.a",
    )
    next_b = c.select_bits(
        [([select[0x06]], imm), ([select[0x05]], dec), ([one - select[0x06] - select[0x05]], b)],
        8,
        "next.b",
    )
    next_f = c.select_bits(
        [
            ([select[v]], val)
            for v, val in [(0x80, add_flags), (0x3C, inc_flags), (0x05, dec_flags), (0xAF, 0x80)]
        ]
        + [([one - select[0x80] - select[0x3C] - select[0x05] - select[0xAF]], f)],
        8,
        "next.f",
    )
    branch = select[0x18] + c.and_([select[0x20], one - f[7]], "branch.nz")
    target = c.add(pc2, imm + [imm[7]] * 8, "jr")[0]
    two = select[0x3E] + select[0x06] + select[0x20] + select[0x18]
    three = select[0xC3] + select[0xEA] + select[0xFA]
    next_pc = c.select_bits(
        [
            ([branch], target),
            ([select[0xC3]], imm + hi),
            ([two - branch], pc2),
            ([select[0xEA] + select[0xFA]], pc3),
            ([one - two - three], pc1),
        ],
        16,
        "next.pc",
    )
    valid_fetch = c.and_(
        [
            c.zero(pc[7:], "valid.fetch"),
            one - c.and_([two + three, one - c.zero(pc1[7:], "valid.operand1")], "bad.operand1"),
            one - c.and_([three, one - c.zero(pc2[7:], "valid.operand2")], "bad.operand2"),
        ],
        "valid.fetch.all",
    )
    valid_data = one - c.and_([select[0xEA] + select[0xFA], one - rq], "invalid.data")
    valid = c.and_([valid_fetch, valid_data, sum(select.values(), c.const(0)[0])], "valid")
    ctrl = [c.and_([select[0xEA], valid], "valid.write"), select[0x76], one - valid] + c.const(0, 5)
    # T-cycle counts are selected in the circuit and appear in the emitted trace.
    cy = c.select_bits(
        [
            (
                [select[v]],
                (12 if v == 0x18 else 8)
                if v in (0x3E, 0x06, 0x18)
                else 16
                if v in (0xEA, 0xFA, 0xC3)
                else 4,
            )
            for v in sorted(SUPPORTED - {0x20})
        ]
        + [([select[0x20], one - f[7]], 12), ([select[0x20], f[7]], 8)],
        8,
        "cycles",
    )
    values = next_pc + next_a + next_b + next_f + imm + hi + a + ctrl + cy
    # Capture once on STEP. Later output phases read this immutable instruction result.
    latch = c.slot_head(
        "instruction.latch", {0: is_step}, {0: one}, {2 + i: v for i, v in enumerate(values)}, one
    )
    fields = {}
    pos = 0
    for fam, width in [
        (PCLO, 8),
        (PCHI, 8),
        (A, 8),
        (B, 8),
        (F, 8),
        (MLO, 8),
        (MHI, 8),
        (MVAL, 8),
        (CONTROL, 8),
        (CYCLES, 8),
    ]:
        fields[fam] = latch[pos : pos + width]
        pos += width
    cases = [
        ([is_step, one - fields[CONTROL][2]], c.const(PCLO, 4) + fields[PCLO]),
        ([is_step, fields[CONTROL][2]], c.const(0, 4) + c.const(TRAP)),
    ]
    order = FIELDS
    for i, fam in enumerate(order[:-1]):
        active = family[fam] + (family[NOVAL] if fam == MVAL else 0)
        nxt = order[i + 1]
        if nxt == MVAL:
            cases += [
                ([active, fields[CONTROL][0]], c.const(MVAL, 4) + fields[MVAL]),
                ([active, one - fields[CONTROL][0]], c.const(NOVAL, 4) + fields[MVAL]),
            ]
        else:
            cases.append(([active], c.const(nxt, 4) + fields[nxt]))
    cases += [
        ([family[CYCLES]], c.const(0, 4) + c.const(COMMIT)),
        ([is_commit, fields[CONTROL][2]], c.const(0, 4) + c.const(TRAP)),
        ([is_commit, one - fields[CONTROL][2], fields[CONTROL][1]], c.const(0, 4) + c.const(HALT)),
        ([is_commit, one - fields[CONTROL][2], one - fields[CONTROL][1]], c.const(0, 12)),
    ]
    # Code bits: family LSB-first then payload LSB-first. Untied output head uses Hamming score.
    code_bits = c.select_bits(cases, 12, "output")
    code = [
        c.ffn([(2, bit, one), (-1, one, one)], f"output.signed{i}")
        for i, bit in enumerate(code_bits)
    ]
    c.reschedule()
    return Compiled(c, code, state, latch)


def decode_code(t):
    return [(t // 256 >> i) & 1 for i in range(4)] + [(t >> i) & 1 for i in range(8)]
