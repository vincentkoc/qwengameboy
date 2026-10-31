import copy
import hashlib
import time

import pytest

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def compiled():
    c = k.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    return c, emit(c)


def checked_driver(scheduler, programs, initials=None, memories=None):
    references = [
        oracle(p, initial, memory, dmg_io=True)
        for p, initial, memory in zip(programs, initials or [None, None], memories or [None, None])
    ]
    cursors = [0, 0]
    log = []

    def step():
        completed = scheduler.step()
        for i, fields, _ in completed:
            m, ref = scheduler.machines[i], references[i]
            inputs = m.input_trace[cursors[i] :]
            when = max(e.cycle for e, _ in inputs if e.address == -3)
            ref.bus.control = m.bus_control
            for event, _ in inputs:
                if event.address >= 0 and event.cycle <= when:
                    ref.bus.ram[event.address] = event.value
            compare(list(m.commits[-1]), ref)
            for event, _ in inputs:
                if event.address >= 0:
                    ref.bus.ram[event.address] = event.value
            cursors[i] = len(m.input_trace)
            log.append((i, m.host.cycle, fields[k.PCLO], fields[k.PCHI]))
        return completed

    return step, references, cursors, log


def test_different_fetch_lengths_and_mid_instruction_snapshot(compiled, tmp_path):
    c, w = compiled
    programs = [
        bytes([0x3E, 1, 0xEA, 0, 0xC0, 0x10, 0]),
        bytes([0, 1, 0x34, 0x12, 0x3E, 2, 0x10, 0]),
    ]
    machines = [Machine(c, w, p, timing="reads") for p in programs]
    scheduler = PhasedLinkedMachines(*machines)
    step, refs, cursors, log = checked_driver(scheduler, programs)
    assert step()[0][0] == 1
    assert [m.host.cycle for m in machines] == [4, 4]
    assert scheduler.states[0]["stage"] == "operand" and machines[0].read_elapsed == 4
    path = tmp_path / "async-instruction.safetensors"
    checkpoint.save_snapshot(scheduler.snapshot(), path)
    saved = copy.deepcopy((refs, cursors, log))
    for _ in range(20):
        if not step():
            break
    else:
        raise AssertionError("asynchronous fetch fixture budget exceeded")
    wanted = scheduler.snapshot()
    assert [len(m.commits) for m in machines] == [3, 4]
    assert machines[0].host.mirror[0xC000] == 1 and machines[1].commits[-1][2] % 256 == 2
    assert machines[0].host.cycle == machines[1].host.cycle == 28
    scheduler.restore(checkpoint.load_snapshot(path))
    refs[:], cursors[:], log[:] = copy.deepcopy(saved)
    for _ in range(20):
        if not step():
            break
    else:
        raise AssertionError("asynchronous fetch replay budget exceeded")
    for m, expected in zip(machines, wanted["machines"]):
        assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
        assert m.phase_tokens == expected["phase_tokens"] and m.host.snapshot() == expected["host"]


def test_asymmetric_actual_serial_and_mid_instruction_cable_disk_replay(compiled, tmp_path):
    c, w = compiled
    start = time.perf_counter()
    programs = [
        bytes(
            [
                0x3E,
                0x96,
                0xE0,
                1,
                0x3E,
                0x81,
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
        ),
        bytes(
            [
                0x3E,
                0x69,
                0xE0,
                1,
                0x3E,
                0x80,
                0,
                0xE0,
                2,
                0xF0,
                2,
                0xE6,
                128,
                0,
                0x20,
                0xF9,
                0xF0,
                1,
                0xEA,
                0,
                0xC0,
                0x10,
                0,
            ]
        ),
    ]
    machines = [Machine(c, w, p, timing="reads") for p in programs]
    scheduler = PhasedLinkedMachines(*machines)
    step, refs, cursors, log = checked_driver(scheduler, programs)
    for _ in range(200):
        step()
        if scheduler.link.edges and any(
            m.pending_events is not None or m.read_elapsed for m in machines
        ):
            break
    else:
        raise AssertionError("no in-flight asymmetric instruction/cable snapshot point")
    assert 0 < scheduler.link.edges < 8
    path = tmp_path / "async-cable.safetensors"
    checkpoint.save_snapshot(scheduler.snapshot(), path)
    saved = copy.deepcopy((refs, cursors, log))

    def finish():
        for _ in range(1000):
            if not step():
                return
        raise AssertionError("asymmetric phased serial instruction budget exceeded")

    finish()
    first_seconds = time.perf_counter() - start
    assert scheduler.link.edges == 8
    assert [m.host.mirror[0xC000] for m in machines] == [0x69, 0x96]
    wanted = scheduler.snapshot()
    wanted_log = log.copy()
    scheduler.restore(checkpoint.load_snapshot(path))
    refs[:], cursors[:], log[:] = copy.deepcopy(saved)
    finish()
    assert log == wanted_log
    for m, expected in zip(machines, wanted["machines"]):
        assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
        assert m.phase_tokens == expected["phase_tokens"] and m.host.snapshot() == expected["host"]
    print(
        {
            "first_run_seconds_including_machine_setup_and_snapshot": first_seconds,
            "cable_edges": scheduler.link.edges,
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


def test_independent_irq_ack_stack_and_data_read_schedules(compiled):
    c, w = compiled
    isr = bytearray(128)
    isr[0x50:0x52] = bytes([0x10, 0])
    programs = [bytes(isr), bytes([0x21, 0, 0xC0, 0x7E, 0x10, 0])]
    initials = [{k.STATUS: 1, k.IF: 4, k.IE: 4, k.SPLO: 0xFE, k.SPHI: 0xFF}, {}]
    memories = [{}, {0xC000: 42}]
    machines = [
        Machine(c, w, p, initial=initial, memory=memory, timing="reads")
        for p, initial, memory in zip(programs, initials, memories)
    ]
    scheduler = PhasedLinkedMachines(*machines)
    step, _, _, _ = checked_driver(scheduler, programs, initials, memories)
    for _ in range(10):
        if not step():
            break
    else:
        raise AssertionError("asynchronous IRQ fixture budget exceeded")
    assert [len(m.commits) for m in machines] == [2, 3]
    assert machines[0].host.cycle == machines[1].host.cycle == 24
    assert machines[0].host.mirror[0xFF0F] == 0 and machines[1].commits[-1][2] % 256 == 42


def test_halted_peer_timer_irq_wakes_on_shared_clock(compiled):
    c, w = compiled
    isr = bytearray(128)
    isr[0], isr[0x50] = 0x76, 0x10
    programs = [bytes(isr), bytes([0x06, 3, 0x05, 0x20, 0xFD, 0x10, 0])]
    initials = [{k.STATUS: 1, k.IE: 4, k.SPLO: 0xFE, k.SPHI: 0xFF}, {}]
    memories = [{0xFF05: 255, 0xFF06: 42, 0xFF07: 5}, {}]
    machines = [
        Machine(c, w, p, initial=initial, memory=memory, timing="reads")
        for p, initial, memory in zip(programs, initials, memories)
    ]
    scheduler = PhasedLinkedMachines(*machines)
    step, _, _, log = checked_driver(scheduler, programs, initials, memories)
    for _ in range(30):
        if not step():
            break
    else:
        raise AssertionError("asynchronous HALT/IRQ fixture budget exceeded")
    assert (0, 44, 0x52, 0) in log
    assert machines[0].host.cycle == machines[1].host.cycle == 56
    assert any(e.source == "timer-reload" and e.cycle == 20 for e, _ in machines[0].input_trace)


def test_snapshot_retains_generated_commit_waiting_for_clock_tail(compiled, tmp_path):
    c, w = compiled
    programs = [bytes([0xC3, 3, 0, 0x10, 0]), bytes([0, 0, 0, 0, 0x10, 0])]
    machines = [Machine(c, w, p, timing="reads") for p in programs]
    scheduler = PhasedLinkedMachines(*machines)
    step, refs, cursors, log = checked_driver(scheduler, programs)
    for _ in range(3):
        step()
    assert machines[0].host.cycle == 12 and len(machines[0].commits) == 1
    assert machines[0].pending_events is not None and scheduler.states[0]["stage"] == "end"
    path = tmp_path / "async-pending-commit.safetensors"
    checkpoint.save_snapshot(scheduler.snapshot(), path)
    saved = copy.deepcopy((refs, cursors, log))
    for _ in range(10):
        if not step():
            break
    else:
        raise AssertionError("asynchronous pending-commit fixture budget exceeded")
    wanted = scheduler.snapshot()
    scheduler.restore(checkpoint.load_snapshot(path))
    refs[:], cursors[:], log[:] = copy.deepcopy(saved)
    for _ in range(10):
        if not step():
            break
    else:
        raise AssertionError("asynchronous pending-commit replay budget exceeded")
    for m, expected in zip(machines, wanted["machines"]):
        assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
        assert m.phase_tokens == expected["phase_tokens"] and m.host.snapshot() == expected["host"]


def test_undefined_opcode_stops_link_and_healthy_snapshot_restores(compiled):
    c, w = compiled
    machines = [Machine(c, w, p, timing="reads") for p in (b"\xd3", b"\0")]
    scheduler = PhasedLinkedMachines(*machines)
    saved = scheduler.snapshot()
    with pytest.raises(RuntimeError, match="capacity/undefined-opcode trap"):
        scheduler.step()
    assert scheduler.failed
    with pytest.raises(RuntimeError, match="stopped"):
        scheduler.step()
    with pytest.raises(RuntimeError, match="failed asynchronous"):
        scheduler.snapshot()
    scheduler.restore(saved)
    assert not scheduler.failed and [m.host.cycle for m in machines] == [0, 0]
