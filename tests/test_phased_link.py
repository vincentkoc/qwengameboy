import copy
import hashlib
import time

import pytest

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.phased_link import PhasedPair
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True], ids=("end-of-M", "start-of-M"))
def compiled(request):
    c = k.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=request.param,
    )
    return c, emit(c)


def test_actual_phased_serial_exchange_reference_and_disk_replay(compiled, tmp_path):
    start = time.perf_counter()
    c, w = compiled
    programs = [
        bytes(
            [
                0x3E,
                byte,
                0xE0,
                1,
                0x3E,
                sc,
                0xE0,
                2,
                0xF0,
                2,
                0xE6,
                128,
                0x20,
                0xFA,
                0xF0,
                1,
                0xEA,
                0,
                0xC0,
                0x10,
                0,
            ]
        )
        for byte, sc in ((0x96, 0x81), (0x69, 0x80))
    ]
    machines = [Machine(c, w, p, timing="reads") for p in programs]
    references = [oracle(p, dmg_io=True) for p in programs]
    pair = PhasedPair(*machines)
    for m, ref in zip(machines, references):
        old = ref.bus
        bus = PhaseBus(old.rom, dmg_io=True, bus_start=c.tables["bus_start"])
        bus.__dict__.update(old.__dict__)
        ref.bus = bus
        for event, _ in m.input_trace:
            if event.address >= 0:
                ref.bus.ram[event.address] = event.value

    def instruction():
        offsets = [len(m.input_trace) for m in machines]
        result = pair.instruction()
        for m, ref, offset, (fields, _) in zip(machines, references, offsets, result):
            inputs = m.input_trace[offset:]
            ref.bus.begin(inputs, ref.cycles)
            compare(list(m.commits[-1]), ref)
            ref.bus.finish(fields[k.CYCLES])
        return all(fields[k.STATUS] & 8 for fields, _ in result)

    for _ in range(80):
        assert not instruction()
    path = tmp_path / "phased-link.safetensors"
    checkpoint.save_snapshot(pair.snapshot(), path)
    saved_references = copy.deepcopy(references)
    assert 0 < pair.link.edges < 8
    for _ in range(500):
        if instruction():
            break
    else:
        raise AssertionError("phased serial fixture instruction budget exceeded")
    seconds = time.perf_counter() - start
    assert pair.link.edges == 8
    assert [m.host.mirror[0xC000] for m in machines] == [0x69, 0x96]
    wanted = pair.snapshot()
    pair.restore(checkpoint.load_snapshot(path))
    references[:] = copy.deepcopy(saved_references)
    for _ in range(500):
        if instruction():
            break
    else:
        raise AssertionError("phased serial replay instruction budget exceeded")
    for m, expected in zip(machines, wanted["machines"]):
        assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
        assert m.phase_tokens == expected["phase_tokens"] and m.host.snapshot() == expected["host"]
    print(
        {
            "bus_sampling": "start-of-M" if c.tables["bus_start"] else "end-of-M",
            "first_run_seconds_including_snapshot": seconds,
            "cable_edges": pair.link.edges,
            "total_t_cycles": machines[0].host.cycle,
            "instructions_per_cpu": [len(m.commits) for m in machines],
            "generated_tokens_per_cpu": [
                sum(map(len, m.commits)) + len(m.phase_tokens) for m in machines
            ],
            "trace_sha256": [
                hashlib.sha256(
                    b"".join(t.to_bytes(2, "little") for r in m.commits for t in r)
                ).hexdigest()
                for m in machines
            ],
        }
    )


def test_mismatched_generated_schedule_fails_closed_and_recovers(compiled):
    c, w = compiled
    left = Machine(c, w, b"\0", timing="reads")
    right = Machine(c, w, b"\x3e\x01", timing="reads")
    pair = PhasedPair(left, right)
    saved = pair.snapshot()
    with pytest.raises(RuntimeError, match="matching generated bus schedules"):
        pair.instruction()
    assert left.host.cycle == right.host.cycle == left.fetch_edge
    with pytest.raises(RuntimeError, match="stopped after"):
        pair.instruction()
    with pytest.raises(RuntimeError, match="healthy instruction boundary"):
        pair.snapshot()
    pair.restore(saved)
    assert not pair.failed and left.host.cycle == right.host.cycle == 0


def test_mismatched_generated_duration_fails_before_clock_tail(compiled):
    c, w = compiled
    left = Machine(c, w, b"\x20\0", initial={k.F: 0x80}, timing="reads")
    right = Machine(c, w, b"\x20\0", timing="reads")
    pair = PhasedPair(left, right)
    with pytest.raises(RuntimeError, match="matching generated instruction durations"):
        pair.instruction()
    assert pair.failed and left.host.cycle == right.host.cycle == left.fetch_edge + 4


def test_actual_paired_irq_ack_and_stack_match_independent_cpus(compiled):
    c, w = compiled
    initial = [{k.IF: irq, k.IE: irq, k.STATUS: 1, k.SPLO: 0xFE, k.SPHI: 0xFF} for irq in (4, 1)]
    machines = [Machine(c, w, b"\0", initial=state, timing="reads") for state in initial]
    pair = PhasedPair(*machines)
    result = pair.instruction()
    for m, state, (fields, _) in zip(machines, initial, result):
        ref = oracle(b"\0", state, dmg_io=True)
        old = ref.bus
        ref.bus = PhaseBus(old.rom, dmg_io=True, bus_start=c.tables["bus_start"])
        ref.bus.__dict__.update(old.__dict__)
        ref.bus.begin(m.input_trace, 0)
        assert compare(list(m.commits[-1]), ref) == 1
        ref.bus.finish(fields[k.CYCLES])
        assert fields[k.IF] == m.host.mirror[0xFF0F] == 0 and m.host.cycle == 20
        assert m.host.mirror[0xFFFC:0xFFFE] == b"\0\0"
    assert [fields[k.PCLO] for fields, _ in result] == [0x50, 0x40]
