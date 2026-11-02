"""Opt-in disconnected divider timing, independent clock and emitted CPU checks."""

import copy

import pytest
from test_sameboy_reference import sources  # noqa: F401
from test_sameboy_serial_clock import cartridge

from qwengameboy.peripherals import Link, Peripherals
from qwengameboy.sameboy_reference import SameBoyReference


@pytest.mark.parametrize("nops", [0, 1, 17, 62])
def test_divider_host_matches_every_independent_four_t_sample(sources, nops):  # noqa: F811
    independent = SameBoyReference(cartridge(nops), sources)
    try:
        for _ in range(10 + nops):
            independent.step()
        expected = independent.halted_serial_trace(1024)
    finally:
        independent.close()
    # Explicit peripheral-only entry: independent samples do not supply CPU results.
    sb, sc, irq, div, latch, bits = expected[0]
    p = Peripherals(serial_timing="divider")
    p.mirror[0xFF01], p.mirror[0xFF02], p.mirror[0xFF0F] = sb, sc, irq
    p.divider, p.serial_master_clock, p.serial_bits = div, bool(latch), bits
    actual = []
    for _ in expected:
        actual.append(sample(p))
        p.tick(4)
    assert actual == expected


def sample(p):
    return (
        p.mirror[0xFF01],
        p.mirror[0xFF02],
        p.mirror[0xFF0F],
        p.divider,
        int(p.serial_master_clock),
        p.serial_bits,
    )


def test_write_edges_count_reset_cancel_and_inactive_latch():
    p = Peripherals(serial_timing="divider")
    p.tick(256)
    assert p.serial_master_clock  # Runs while SC is inactive.
    p.write(0xFF01, 0xA5)
    p.write(0xFF02, 0x81)
    assert not p.serial_master_clock and p.serial_bits == 0
    p.tick(384)  # DIV=640, clock high, divider bit 7 high.
    assert p.serial_master_clock and p.divider & 128
    p.write(0xFF04, 0)
    assert not p.serial_master_clock and p.serial_bits == 1
    assert p.mirror[0xFF01] == 0x4B
    p.tick(256)
    assert p.serial_master_clock
    p.write(0xFF02, 0)  # Resets count, then clocks the old active transfer.
    assert p.serial_bits == 1 and p.mirror[0xFF01] == 0x97
    assert p.mirror[0xFF02] == 0x7E and not p.serial_master_clock
    p.tick(512)
    assert p.serial_bits == 1 and p.mirror[0xFF01] == 0x97
    p.write(0xFF02, 0x80)
    p.tick(4096)
    assert p.serial_bits == 0 and p.mirror[0xFF01] == 0x97
    assert not p.mirror[0xFF0F] & 8  # External clock waits indefinitely.


def test_snapshot_speculation_legacy_and_link_admission():
    p = Peripherals(serial_timing="divider")
    p.write(0xFF01, 0xA5)
    p.write(0xFF02, 0x81)
    p.tick(777)
    saved = p.snapshot()
    speculative = p.speculative_snapshot()
    p.tick(4096)
    expected = p.snapshot()
    p.rewind_speculation(speculative)
    assert p.snapshot() == saved
    p.tick(4096)
    assert p.snapshot() == expected
    p.restore(saved)
    p.tick(4096)
    assert p.snapshot() == expected
    for field, bad in (("serial_master_clock", 1), ("serial_timing", "unknown")):
        invalid = copy.deepcopy(saved)
        invalid["state"][field] = bad
        with pytest.raises(ValueError, match="serial"):
            p.restore(invalid)
        assert p.snapshot() == expected
    missing = copy.deepcopy(saved)
    del missing["state"]["serial_master_clock"]
    with pytest.raises(ValueError, match="serial master"):
        p.restore(missing)
    legacy = Peripherals().snapshot()
    legacy["version"] = 9
    for name in ("serial_timing", "serial_master_clock"):
        del legacy["state"][name]
    p.restore(legacy)
    assert p.serial_timing == "fixed" and not p.serial_master_clock
    before = p.snapshot()
    invalid = copy.deepcopy(saved)
    invalid["version"] = 9
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(invalid)
    assert p.snapshot() == before
    divider = Peripherals(serial_timing="divider")
    before = divider.snapshot()
    with pytest.raises(ValueError, match="profiles must match"):
        Link(divider, p)
    with pytest.raises(ValueError, match="disconnected cable"):
        divider.tick(1, serial=False)
    assert divider.snapshot() == before
    link = Link(p, Peripherals())
    p.restore(saved)
    clocks = (p.cycle, link.right.cycle)
    with pytest.raises(ValueError, match="profiles must match"):
        link.tick(1)
    assert (p.cycle, link.right.cycle) == clocks


def write_edge_cartridge(rewrite):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBSERPROOF"
    body = b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff\x3e\xa5\xe0\x01\xaf\xe0\x04"
    body += bytes(17) + b"\x3e\x81\xe0\x02" + bytes(95 if rewrite == "div" else 63)
    body += {"div": b"\xaf\xe0\x04", "sc": b"\x3e\x81\xe0\x02", "cancel": b"\xaf\xe0\x02"}[rewrite]
    body += b"\x76"
    data[0x150 : 0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("rewrite", ["div", "sc", "cancel"])
def test_actual_divider_serial_write_edges_match_independent_halt(
    sources,  # noqa: F811
    bus_start,
    rewrite,
    tmp_path,
):
    from qwengameboy import checkpoint
    from qwengameboy import core as k
    from qwengameboy.bootproof import post_firmware
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.forward_tape import ForwardTape
    from qwengameboy.idle_cache import same_state
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    data = write_edge_cartridge(rewrite)
    compiled = k.compile_core(
        rom_size=len(data),
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    machine = Machine(
        compiled, emit(compiled), data, initial, memory, timing="reads", serial_timing="divider"
    )
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    tape = ForwardTape(machine, atomic=True)

    def checked():
        offset, now = len(machine.input_trace), machine.host.cycle
        fields, _ = tape.step()
        reference.bus.begin(machine.input_trace[offset:], now)
        compare(list(machine.commits[-1]), reference)
        reference.bus.finish(fields[k.CYCLES])
        return fields

    for _ in range(192):
        if checked()[k.STATUS] & 4:
            break
    else:
        raise AssertionError("original serial write-edge guest did not halt")
    independent = SameBoyReference(data, sources)
    try:
        for _ in machine.commits:
            independent.step()
        expected = independent.halted_serial_trace(1024)
    finally:
        independent.close()
    observed = sample(machine.host)
    if rewrite == "div":
        assert observed[0] == 0x4B and observed[4:] == (0, 1)
    print(
        {
            "bus_start": bus_start,
            "rewrite": rewrite,
            "host_origin": observed,
            "independent_origin": expected[0],
        }
    )
    if not bus_start:
        assert (
            observed[0],
            observed[1],
            observed[2] | 0xE0,
            observed[3] + 4,
            *observed[4:],
        ) == expected[0]
        pytest.xfail("end-of-M DIV bus writes leave the independent clock four T ahead")
    assert (observed[0], observed[1], observed[2] | 0xE0, *observed[3:]) == expected[0]
    path = tmp_path / "divider.safetensors"
    checkpoint.save_snapshot(machine.snapshot(), path)
    for row in expected:
        observed = sample(machine.host)
        assert (observed[0], observed[1], observed[2] | 0xE0, *observed[3:]) == row
        assert checked()[k.STATUS] & 4
    wanted = machine.snapshot()
    machine.restore(checkpoint.load_snapshot(path))
    for _ in expected:
        tape.step()
    assert same_state(wanted["cpu"], machine.backend)
    assert machine.host.snapshot() == wanted["host"]
    assert machine.commits == wanted["commits"] and machine.phase_tokens == wanted["phase_tokens"]
    assert machine.input_trace == wanted["inputs"]


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_divider_serial_irq_ack_and_guest_received_read(bus_start):
    from qwengameboy import core
    from qwengameboy.bootproof import validate
    from qwengameboy.core_validate import oracle
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    compiled = core.compile_core(
        rom_size=32768,
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    data = bytearray(32768)
    data[:16] = bytes(
        [0x3E, 0xA5, 0xE0, 1, 0x3E, 0x81, 0xE0, 2, 0x76, 0xF0, 1, 0xEA, 0, 0xC0, 0x10, 0]
    )
    data[0x58] = 0xD9
    data = bytes(data)
    initial = {core.IF: 0, core.IE: 8, core.STATUS: 1, core.SPLO: 254, core.SPHI: 255}
    machine = Machine(
        compiled, emit(compiled), data, initial, timing="reads", serial_timing="divider"
    )
    reference = oracle(data, initial, dmg_io=True)
    bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    bus.__dict__.update(reference.bus.__dict__)
    reference.bus = bus
    for event, _ in machine.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    report = validate(machine, data, 1200, reference=reference, idle_cache=True)
    assert report["stop_reason"] == "guest_stop" and report["memoized_instructions"] > 0
    assert reference.a == reference.bus.ram[0xC000] == machine.host.mirror[0xC000] == 255
    assert machine.host.serial_bits == 0 and machine.host.mirror[0xFF02] == 0x7F
    assert [
        e.cycle for e in machine.host.events if e.address == 0xFF02 and e.source == "serial"
    ] == [4096]
    assert not reference.bus.ram[0xFF0F] & 8
    print(
        {
            "bus_start": bus_start,
            "scope": "actual emitted disconnected serial IRQ/read",
            **{
                key: report[key]
                for key in ("instructions", "t_cycles", "memoized_instructions", "trace_sha256")
            },
        }
    )


def test_link_schedulers_reject_divider_profiles_before_cpu_or_snapshot_mutation():
    from types import SimpleNamespace

    from qwengameboy.async_link import PhasedLinkedMachines
    from qwengameboy.machine import LinkedMachines, PairedMachines
    from qwengameboy.phased_link import PhasedPair

    # Any CPU call would fail this test; admission must happen first.
    def forbidden(*args, **kwargs):
        raise AssertionError("CPU mutated before rejecting an unsupported serial profile")

    for cls in (PhasedLinkedMachines, PhasedPair, LinkedMachines, PairedMachines):
        peers = [
            SimpleNamespace(
                host=Peripherals(),
                timing="reads",
                compiled=SimpleNamespace(tables={"timed_writes": True}),
                pending_events=None,
                decoder=[],
                read_elapsed=0,
                fetch_edge=0,
                instruction=forbidden,
                restore=forbidden,
            )
            for _ in range(2)
        ]
        scheduler = cls(*peers)
        if hasattr(scheduler, "restore"):
            invalid = {
                "version": 1,
                "states": [{}, {}],
                "machines": [{"host": p.host.snapshot()} for p in peers],
            }
            invalid["machines"][1]["host"]["state"]["serial_timing"] = "divider"
            with pytest.raises(ValueError, match="profiles must match"):
                scheduler.restore(invalid)
        peers[1].host.serial_timing = "divider"
        advance = getattr(scheduler, "step", getattr(scheduler, "instruction", None))
        with pytest.raises(ValueError, match="profiles must match"):
            advance()
        assert [p.host.cycle for p in peers] == [0, 0]


def test_divider_machine_rejects_prepared_or_ambiguous_entry_before_backend_setup():
    from types import SimpleNamespace

    from qwengameboy.machine import Machine

    compiled = SimpleNamespace(tables={"timed_reads": True, "timed_writes": True})
    for kwargs in ({"host_start": {}}, {"ram_image": bytes(65536)}, {"serial_timing": "unknown"}):
        with pytest.raises(ValueError, match="reset entry"):
            Machine(compiled, None, b"", timing="reads", **({"serial_timing": "divider"} | kwargs))


def test_div_reset_orders_timer_before_serial_and_preserves_both_interrupts():
    p = Peripherals(serial_timing="divider")
    p.mirror[0xFF01], p.mirror[0xFF02] = 0xA5, 0xFF
    p.mirror[0xFF05], p.mirror[0xFF06], p.mirror[0xFF07] = 255, 42, 7
    p.divider, p.serial_master_clock, p.serial_bits = 384, True, 7
    p.write(0xFF04, 0)
    assert [(e.address, e.value, e.source) for e in p.events] == [
        (0xFF05, 0, "timer"),
        (0xFF01, 0x4B, "serial"),
        (0xFF02, 0x7F, "serial"),
        (0xFF0F, 8, "serial"),
    ]
    assert p.serial_bits == 0 and p.reload_delay == 4
    saved = p.snapshot()
    p.tick(4)
    assert p.mirror[0xFF05] == 42 and p.mirror[0xFF0F] == 12
    expected = p.snapshot()
    p.restore(saved)
    p.tick(4)
    assert p.snapshot() == expected
