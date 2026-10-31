from qwengameboy.circuit import (
    COMMIT,
    CONTROL,
    CYCLES,
    HALT,
    MHI,
    MLO,
    MVAL,
    PCHI,
    PCLO,
    STEP,
    A,
    B,
    F,
    compile_spike,
    decode_code,
    seed_tokens,
)
from qwengameboy.reference import CPU, Bus
from qwengameboy.vendor.q35.ir import ev, evaluate

PROGRAM = bytes(
    [0x3E, 0, 0x06, 5, 0x80, 0x05, 0x20, 0xFC, 0xEA, 0, 0xC0, 0xAF, 0xFA, 0, 0xC0, 0x76]
)


def ir_run(c, program=PROGRAM):
    carry, result = {}, []
    batch = seed_tokens(program) + [STEP]
    for _ in range(512):
        m = evaluate(c.graph, batch, carry=carry)
        bits = [int((ev(e, m)[-1] + 1) / 2) for e in c.code]
        nxt = sum(b << i for i, b in enumerate(bits[:4])) * 256 + sum(
            b << i for i, b in enumerate(bits[4:])
        )
        result.append(nxt)
        if nxt in (HALT, 2):
            return result
        batch = [nxt]
    raise AssertionError("IR budget exhausted")


def check_commits(tokens, program=PROGRAM):
    ref, fields, writes, count = CPU(Bus(program.ljust(0x8000, b"\0"))), {}, [], 0
    for t in tokens:
        if t == COMMIT:
            event = ref.step()
            assert (
                fields[A],
                fields[B],
                fields[F],
                fields[PCLO] + 256 * fields[PCHI],
                bool(fields[CONTROL] & 2),
                fields[CYCLES],
            ) == (ref.a, ref.b, ref.f, ref.pc, ref.halted, event.cycles)
            expected = [(a, v) for kind, a, v in event.accesses if kind == "write"]
            assert writes == expected
            fields, writes, count = {}, [], count + 1
        elif t >= 256:
            fam, val = divmod(t, 256)
            fields[fam] = val
            if fam == MVAL:
                writes.append((fields[MLO] + 256 * fields[MHI], val))
    assert tokens[-1] == HALT and ref.halted and ref.a == 15
    return count


def test_actual_ir_not_scalar_reference():
    c = compile_spike()
    tokens = ir_run(c)
    assert check_commits(tokens) == 21
    import pytest

    from qwengameboy.validate import compare
    assert compare(tokens, PROGRAM) == (21, 152)
    for broken in (tokens+[HALT], tokens[1:], tokens[:5]+tokens[4:]):
        with pytest.raises(AssertionError):
            compare(broken, PROGRAM)
    assert all(len(decode_code(t)) == 12 for t in range(15 * 256))
