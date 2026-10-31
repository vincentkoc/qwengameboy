"""Original link ROMs executed by isolated compiled CPUs with a host cable."""

import hashlib
import struct
import time

from qwengameboy import core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine, PairedMachines
from qwengameboy.sparse_weights import emit


def test_two_compiled_instances_exchange_serial_bytes():
    c = core.compile_core(pages=((0, "rom"), (0xC000, "ram"), (0xFF00, "ram")))
    w = emit(c)

    def program(value, clock):
        # Poll SC through compiled memory until the cable clears transfer-start.
        return bytes(
            [
                0x3E,
                value,
                0xE0,
                1,
                0x3E,
                clock,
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

    programs = [program(0x5A, 0x81), program(0x3C, 0x80)]
    machines = [Machine(c, w, p) for p in programs]
    references = [oracle(p) for p in programs]
    pair = PairedMachines(*machines)
    start = time.perf_counter()
    for _ in range(500):
        offsets = [len(m.input_trace) for m in machines]
        records = pair.instruction()
        for m, reference, offset in zip(machines, references, offsets):
            assert compare(list(m.commits[-1]), reference) == 1
            for event, _ in m.input_trace[offset:]:
                reference.bus.ram[event.address] = event.value
        if all(fields[core.STATUS] & 8 for fields, _ in records):
            break
    else:
        raise AssertionError("serial homebrew exceeded instruction budget")
    assert pair.link.edges == 8
    assert [m.host.mirror[0xC000] for m in machines] == [0x3C, 0x5A]
    for m in machines:
        completion = [e for e, _ in m.input_trace if e.source == "serial" and e.address == 0xFF0F]
        assert len(completion) == 1 and completion[0].cycle == 28 + 4096
        assert m.host.mirror[0xFF0F] & 8
        assert not m.host.mirror[0xFF02] & 128
    trace = b"".join(struct.pack("<H", t) for m in machines for r in m.commits for t in r)
    print(
        {
            "seconds": time.perf_counter() - start,
            "cycles": machines[0].host.cycle,
            "instructions_per_instance": len(machines[0].commits),
            "tokens": sum(len(r) for m in machines for r in m.commits),
            "trace_sha256": hashlib.sha256(trace).hexdigest(),
        }
    )


def test_asymmetric_compiled_link_and_inflight_disk_resume(tmp_path):
    from qwengameboy import checkpoint
    from qwengameboy.machine import LinkedMachines

    c = core.compile_core(pages=((0, "rom"), (0xC000, "ram"), (0xFF00, "ram")))
    weights = emit(c)

    def program(value, clock, delay):
        return bytes(
            [0] * delay
            + [
                0x3E,
                value,
                0xE0,
                1,
                0x3E,
                clock,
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

    programs = [program(0x96, 0x81, 3), program(0x69, 0x80, 0)]
    machines = [Machine(c, weights, p) for p in programs]
    references = [oracle(p) for p in programs]
    scheduler = LinkedMachines(*machines)
    offsets, checkpoint_path = [0, 0], tmp_path / "linked.safetensors"
    saved = False
    start = time.perf_counter()
    for _ in range(1200):
        for index, _, _ in scheduler.step():
            machine, reference = machines[index], references[index]
            compare(list(machine.commits[-1]), reference)
            for event, _ in machine.input_trace[offsets[index] :]:
                reference.bus.ram[event.address] = event.value
            offsets[index] = len(machine.input_trace)
        if scheduler.link.edges == 7 and not saved and any(scheduler.remaining):
            checkpoint.save_snapshot(scheduler.snapshot(), checkpoint_path)
            saved = True
        if all(scheduler.finished):
            break
    else:
        raise AssertionError("asymmetric link exceeded bounded schedule")
    assert saved and scheduler.link.edges == 8
    assert [m.host.mirror[0xC000] for m in machines] == [0x69, 0x96]
    assert len(machines[0].commits) != len(machines[1].commits)
    for machine in machines:
        irq = [e for e, _ in machine.input_trace if e.source == "serial" and e.address == 0xFF0F]
        assert len(irq) == 1 and irq[0].cycle == 40 + 4096
    expected = scheduler.snapshot()
    scheduler.restore(checkpoint.load_snapshot(checkpoint_path))
    for _ in range(200):
        scheduler.step()
        if all(scheduler.finished):
            break
    else:
        raise AssertionError("linked resume failed to finish")
    actual = scheduler.snapshot()
    assert actual["remaining"] == expected["remaining"] and actual["edges"] == expected["edges"]
    for machine, before in zip(machines, expected["machines"]):
        assert machine.commits == before["commits"]
        assert machine.input_trace == before["inputs"]
        assert machine.host.snapshot() == before["host"]
        assert machine.backend.position == before["cpu"]["position"]
    print(
        {
            "asymmetric_seconds_with_resume": time.perf_counter() - start,
            "instructions": [len(m.commits) for m in machines],
            "cycle": machines[0].host.cycle,
        }
    )
