import pytest
import torch

from qwengameboy import core as k
from qwengameboy.circuit import PCLO, TRAP, A, B, F
from qwengameboy.core_validate import compare, oracle
from qwengameboy.native_backend import NativeExecutor as Executor
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def executor():
    torch.set_num_threads(1)
    compiled = k.compile_core()
    result = Executor(emit(compiled))
    return result


def run(executor, program, initial=None, memory=None, limit=300):
    executor.reset()
    tokens = executor.run(k.seed(program, initial, memory), limit=limit)
    return compare(tokens, oracle(program, initial, memory))


def test_all_base_and_cb_paths_in_emitted_weights(executor):
    initial = {
        PCLO: 64,
        A: 0x81,
        B: 0xC0,
        F: 0x10,
        k.C: 1,
        k.D: 0xC0,
        k.E: 2,
        k.H: 0xC0,
        k.L: 3,
        k.SPLO: 0x40,
        k.SPHI: 0xC0,
    }
    memory = {0xC001: 0x42, 0xC002: 0x24, 0xC003: 0x81, 0xC040: 0x10, 0xC041: 0}
    for opcode in range(256):
        program = bytearray(128)
        for stop in [0, 8, 16, 24, 32, 40, 48, 56, 67, 82]:
            program[stop] = 0x76
        program[64:67] = bytes([opcode, 0x10, 0])
        executor.reset()
        case_memory = dict(memory)
        if opcode == 0xE9:
            case_memory[0xC003] = 0x76
        tokens = executor.run(k.seed(program, initial, case_memory), limit=150)
        if opcode in k.ILLEGAL:
            assert tokens == [TRAP]
        else:
            try:
                compare(tokens, oracle(bytes(program), initial, case_memory))
            except AssertionError as error:
                raise AssertionError(f"base opcode {opcode:02x}: {error}") from error
    for opcode in range(256):
        program = bytearray(128)
        for stop in [0, 8, 16, 24, 32, 40, 48, 56, 67, 82]:
            program[stop] = 0x76
        program[64:66] = bytes([0xCB, opcode])
        program[66] = 0x76
        try:
            run(executor, bytes(program), initial, memory)
        except AssertionError as error:
            raise AssertionError(f"CB opcode {opcode:02x}: {error}") from error


def test_compiled_interrupts_halt_bug_stop_wake_and_ime(executor):
    # Interrupt priority, IF acknowledgment and the two stack writes are circuit outputs.
    program = bytearray(128)
    program[:3] = bytes([0xFB, 0, 0x76])
    for vector in range(0x40, 0x68, 8):
        program[vector] = 0xD9
    initial = {k.SPLO: 0x40, k.SPHI: 0xC0, k.IF: 31, k.IE: 31}
    run(executor, bytes(program), initial, limit=2000)
    program = bytes([0x76, 0x3E, 0x42, 0x76])
    # Pending interrupt + IME=0: duplicate opcode fetch, then LD B,D, then HALT bug again.
    # Use a bounded exact commit segment rather than claiming a terminal HALT.
    executor.reset()
    prompt = k.seed(program, {k.IF: 1, k.IE: 1})
    for t in prompt:
        executor.forward(t)
    tokens = []
    for _ in range((len(k.FIELDS) + 2) * 3):
        tokens.append(executor.next_token)
        executor.forward(executor.next_token)
    compare(tokens, oracle(program, {k.IF: 1, k.IE: 1}))
    # STOP idles until an explicit WAKE token. The next guest instruction remains compiled.
    executor.reset()
    executor.run(k.seed(bytes([0x10, 0, 0x3C, 0x76])))
    tokens = executor.run([k.WAKE, 0], limit=100)
    m = oracle(bytes([0x10, 0, 0x3C, 0x76]))
    m.step()
    m.stopped = False
    compare(tokens, m)


def test_arithmetic_boundaries_stack_and_ram_execution(executor):
    for opcode in [0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE]:
        for a, b, flags in [(255, 1, 0), (0, 255, 16), (15, 1, 0), (128, 128, 16)]:
            run(executor, bytes([opcode, b, 0x76]), {A: a, F: flags})
    for subtract in (False, True):
        for a, b in [(99, 1), (0, 1), (9, 1), (50, 50), (1, 99)]:
            bcd = lambda n: n // 10 * 16 + n % 10
            run(executor, bytes([0xD6 if subtract else 0xC6, bcd(b), 0x27, 0x76]), {A: bcd(a)})
    for sp in [0, 1, 0xFFF, 0xFFFF]:
        for signed in [1, 255, 128, 127]:
            run(
                executor,
                bytes([0xE8, signed, 0xF8, signed, 0x76]),
                {k.SPLO: sp & 255, k.SPHI: sp >> 8},
            )
    program = bytearray(32)
    program[:7] = bytes([0x31, 0x40, 0xC0, 0xCD, 0x10, 0, 0x76])
    program[16:18] = bytes([0x3C, 0xC9])
    run(executor, bytes(program))
    for address in [0xC000, 0xE000, 0xFF80]:
        physical = 0xC000 if address == 0xE000 else address
        memory = {physical + i: v for i, v in enumerate([0x3E, 42, 0x3C, 0x76])}
        run(executor, b"", {PCLO: address & 255, k.PCHI: address >> 8}, memory)
