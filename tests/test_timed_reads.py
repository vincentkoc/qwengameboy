import pytest

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.circuit import COMMIT, STEP, TRAP
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def compiled():
    c = k.compile_core(bus_control=True, timed_reads=True)
    return c, emit(c)


def test_divider_read_samples_last_read_cycle_and_snapshot_replays(compiled, tmp_path):
    c, w = compiled
    # LDH A,(DIV) samples T=12, not the old boundary value at T=0.
    m = Machine(c, w, bytes([0xF0, 4, 0x76]), timing="reads")
    m.host.divider = 250
    m.prepare_reads()
    m.backend.forward(STEP)
    for _ in range(2):
        t = m.backend.next_token
        m.decoder.append(t)
        m.backend.forward(t)
    assert m.read_elapsed == m.host.cycle == 12
    p = tmp_path / "reads.safetensors"
    checkpoint.save_snapshot(m.snapshot(), p)
    fields, _ = m.instruction()
    assert fields[k.A] == 1 and m.host.cycle == 12
    assert [t % 256 for _, t in m.phase_tokens] == [12, 0]
    assert [(e.cycle, e.value) for e, _ in m.input_trace if e.source == "compiled-read-phase"] == [
        (0, k.PREPARE),
        (12, k.SAMPLE),
    ]
    wanted = m.snapshot()
    m.restore(checkpoint.load_snapshot(p))
    m.instruction()
    assert m.commits == wanted["commits"] and m.host.snapshot() == wanted["host"]


def test_ppu_read_permission_changes_between_fetch_and_read(compiled):
    c, w = compiled
    # Opcode is fetched in mode 2; the VRAM read occurs after mode 3 begins.
    m = Machine(c, w, bytes([0x7E, 0x76]), initial={k.H: 0x80}, memory={0x8000: 42}, timing="reads")
    m.host.write(0xFF40, 0x80)
    m.inject(m.host.tick(76))
    fields, _ = m.instruction()
    assert m.host.lcd_dot == 84 and fields[k.A] == 255
    assert any(e.cycle == 84 and e.source == "bus-control" for e, _ in m.input_trace)


def test_new_interrupt_during_read_waits_for_next_instruction(compiled):
    c, w = compiled
    m = Machine(
        c,
        w,
        bytes([0x7E, 0x76]),
        initial={k.STATUS: 1, k.IE: 4, k.H: 0xC0},
        memory={0xC000: 42},
        timing="reads",
    )
    m.host.reload_delay = 4
    m.host.mirror[0xFF06] = 99
    fields, _ = m.instruction()
    assert fields[k.A] == 42 and fields[k.PCLO] == 1 and fields[k.IF] == 4
    # The following boundary services it. Use HRAM for the IRQ stack.
    m.feed([k.token(k.SPLO, 0xFE), k.token(k.SPHI, 0xFF)])
    fields, _ = m.instruction()
    assert fields[k.PCLO] == 0x50 and fields[k.IF] == 0 and fields[k.CYCLES] == 20


def test_scheduled_reads_keep_exact_reference_commits(compiled):
    c, w = compiled
    program = bytes(
        [
            0x31,
            0x40,
            0xC0,
            0x3E,
            42,
            0xF5,
            0xAF,
            0xF1,
            0x21,
            0,
            0xC0,
            0x36,
            0x81,
            0xCB,
            0x16,
            0x7E,
            0x76,
        ]
    )
    m = Machine(c, w, program, timing="reads")
    m.run()
    assert compare([t for r in m.commits for t in r], oracle(program)) == 10
    assert [t % 256 for _, t in m.phase_tokens if t // 256 == k.READ_TIME].count(12) == 1


def static_record(executor, fetches=False, writes=False):
    if fetches:
        executor.forward(k.BOUNDARY)
        t = executor.next_token
        assert t // 256 == k.FETCH_STATE
        executor.forward(t)
        if t % 256:
            executor.forward(k.FETCH_OPCODE)
            t = executor.next_token
            assert t // 256 == k.FETCH_LENGTH
            executor.forward(t)
            if t % 256 >= 2:
                executor.forward(k.FETCH_OPERAND)
            if t % 256 >= 3:
                executor.forward(k.FETCH_HIGH)
    executor.forward(k.PREPARE)
    times = []
    for family in (k.READ_TIME, k.READ2_TIME):
        t = executor.next_token
        assert t // 256 == family
        times.append(t % 256)
        executor.forward(t)
    write_times = []
    if writes:
        for family in (k.WRITE_TIME, k.WRITE2_TIME):
            t = executor.next_token
            assert t // 256 == family
            write_times.append(t % 256)
            executor.forward(t)
        t = executor.next_token
        assert t // 256 in (k.PHASE_ACK, k.NO_ACK)
        executor.forward(t)
    for when, command in zip(times, (k.SAMPLE, k.SAMPLE2)):
        if when:
            executor.forward(command)
    for when, command, families in (
        (write_times[0] if writes else 0, k.WRITE_PHASE, (k.W1LO, k.W1HI, k.W1VAL)),
        (write_times[1] if writes else 0, k.WRITE2_PHASE, (k.W2LO, k.W2HI, k.W2VAL)),
    ):
        if when:
            executor.forward(command)
            for family in families:
                t = executor.next_token
                assert t // 256 == family
                executor.forward(t)
    executor.forward(STEP)
    record = []
    for _ in range(len(k.FIELDS) + 2):
        t = executor.next_token
        record.append(t)
        executor.forward(t)
        if t == TRAP:
            break
    if record != [TRAP]:
        assert record[-2] == COMMIT
    return record


@pytest.mark.parametrize("fetches", [False, True, "writes"])
def test_all_base_cb_instructions_with_staged_read_latches(compiled, fetches):
    _c, w = compiled
    if fetches:
        w = emit(
            k.compile_core(
                bus_control=True,
                timed_reads=True,
                timed_fetches=True,
                timed_writes=fetches == "writes",
            )
        )
    executor = NativeExecutor(w)
    initial = {
        k.PCLO: 64,
        k.A: 0x81,
        k.B: 0xC0,
        k.F: 0x10,
        k.C: 1,
        k.D: 0xC0,
        k.E: 2,
        k.H: 0xC0,
        k.L: 3,
        k.SPLO: 0x40,
        k.SPHI: 0xC0,
    }
    memory = {0xC001: 0x42, 0xC002: 0x24, 0xC003: 0x81, 0xC040: 0x10, 0xC041: 0}
    for prefix in (False, True):
        for opcode in range(256):
            program = bytes(64) + bytes([0xCB, opcode] if prefix else [opcode, 0x10, 0])
            executor.reset()
            for t in k.seed(program, initial, memory)[:-1]:
                executor.forward(t)
            record = static_record(executor, fetches, writes=fetches == "writes")
            if not prefix and opcode in k.ILLEGAL:
                assert record == [TRAP]
            else:
                assert compare(record, oracle(program, initial, memory)) == 1


@pytest.mark.parametrize("fetches", [False, True])
def test_stock_hf_read_phase_tokens_and_late_memory_sample(fetches):
    import torch

    from qwengameboy.weights import emit as dense

    torch.set_num_threads(1)
    c = k.compile_core(
        ((0, "rom"), (0xC000, "ram")), bus_control=True, timed_reads=True, timed_fetches=fetches
    )
    model, _ = dense(c)
    native = NativeExecutor(model)
    cache = None

    @torch.inference_mode()
    def feed(tokens):
        nonlocal cache
        output = model(torch.tensor([tokens]), past_key_values=cache, use_cache=True)
        cache = output.past_key_values
        top = torch.topk(output.logits[0, -1].float(), 2)
        assert torch.isfinite(top.values).all() and top.values[0] > top.values[1]
        for t in tokens:
            native.forward(t)
        assert int(top.indices[0]) == native.next_token
        return native.next_token

    program = bytes([0x7E, 0x76])
    initial = {k.H: 0xC0}
    feed(k.seed(program, initial, {0xC000: 1})[:-1])
    if fetches:
        feed([k.BOUNDARY])
        assert native.next_token == k.token(k.FETCH_STATE, 1)
        feed([native.next_token])
        feed([k.FETCH_OPCODE])
        assert native.next_token == k.token(k.FETCH_LENGTH, 1)
        feed([native.next_token])
    feed([k.PREPARE])
    assert native.next_token == k.token(k.READ_TIME, 8)
    feed([native.next_token])
    assert native.next_token == k.token(k.READ2_TIME, 0)
    feed([native.next_token])
    # An explicitly visible peripheral input changes recurrent storage after
    # preflight. Neither host backend supplies the CPU load result.
    feed([k.token(k.SEED_LO, 0), k.token(k.SEED_HI, 0xC0), k.token(k.SEED_VAL, 42)])
    feed([k.SAMPLE])
    feed([STEP])
    record = []
    for _ in range(len(k.FIELDS) + 2):
        record.append(native.next_token)
        feed([native.next_token])
    assert compare(record, oracle(program, initial, {0xC000: 42})) == 1
