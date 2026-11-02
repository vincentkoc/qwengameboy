"""Actual paired weights and pinned per-bit clocks; no commercial data."""

import copy
import hashlib
import json
import os
from pathlib import Path

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.core_validate import compare
from qwengameboy.current_sample_state import numeric_hash
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_runtime import native_machine
from qwengameboy.off_start import capture, create, new_reference
from qwengameboy.peripherals import Link, Peripherals
from qwengameboy.sameboy_compare import cpu_state
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit
from qwengameboy.trace_hash import cpu_trace, phase_trace


def cartridge(master, nops=17, rewrite=None, rom_size=32768):
    assert rom_size in (32768, 1048576)
    data = bytearray(rom_size)
    data[0x100:0x103] = bytes.fromhex("c35001")
    data[0x147], data[0x149] = 0x13, 3
    data[0x148] = 0 if rom_size == 32768 else 5
    # Settle reset JOYP, then reset DIV and the free-running serial latch.
    code = bytes.fromhex("f3 af e040") + bytes(128) + bytes.fromhex("af e00f e0ff e004 e002")
    start = 0x150 + len(code)
    code += bytes([0x3E, 0x96 if master else 0x69, 0xE0, 1])
    sc = 0x81 if master else 0x80
    code += bytes(nops) + bytes([0x3E, sc, 0xE0, 2])
    if rewrite == "div":
        code += bytes(95) + bytes.fromhex("af e004")
    elif rewrite == "sc":
        code += bytes(63) + bytes([0x3E, sc, 0xE0, 2])
    elif rewrite == "sb":
        code += bytes(63) + bytes.fromhex("af e001")
    code += bytes([0x76])
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), start


def prepare(probe, data, pc):
    for count in range(150):
        probe.step()
        if probe.cpu_state()["pc"] == pc:
            return capture(probe, data, {"original_link_reset_instructions": count + 1})
    pytest.fail("original serial preparation exceeded its budget")


def assert_serial(host, probe):
    raw, cpu, boundary = probe.ram_image(), probe.cpu_state(), probe.boundary_state()
    assert host.mirror[0xFF01:0xFF03] == raw[0xFF01:0xFF03]
    assert host.mirror[0xFF0F] & 31 == raw[0xFF0F] & 31
    assert host.divider == cpu["divider"]
    assert host.serial_bits == boundary["serial_count"]


@pytest.mark.parametrize("master", [0, 1])
@pytest.mark.parametrize("nops", [0, 1, 17, 62])
def test_linked_divider_every_four_t_matches_independent_bits(sources, master, nops):  # noqa: F811
    probes = [SameBoyReference(cartridge(i == master, nops)[0], sources) for i in range(2)]
    try:
        hosts = []
        for probe in probes:
            for _ in range(250):
                probe.step()
                if probe.cpu_state()["halted"]:
                    break
            else:
                pytest.fail("serial guest failed to HALT")
            sample = probe.halted_serial_trace(1)[0]
            sb, sc, irq, div, latch, bits = sample
            host = Peripherals(serial_timing="divider")
            host.mirror[0xFF01], host.mirror[0xFF02], host.mirror[0xFF0F] = sb, sc, irq
            host.divider, host.serial_master_clock, host.serial_bits = div, bool(latch), bits
            host.serial_outgoing = sb >> 7
            host.tick(4)  # Same isolated interval as the read-only trace sampler.
            assert_serial(host, probe)
            hosts.append(host)
        probes[0].connect(probes[1])
        cable = Link(*hosts)
        for _ in range(1024):
            for probe in probes:
                assert probe.step() == 8
            cable.tick(4)
            for host, probe in zip(hosts, probes, strict=True):
                assert_serial(host, probe)
        assert cable.edges == probes[master].stats()["internal_bit_edges"] == 8
        assert [h.mirror[0xFF01] for h in hosts] == ([0x69, 0x96] if master == 0 else [0x96, 0x69])
    finally:
        for probe in probes:
            probe.close()


def test_divider_transport_snapshot_guards_and_legacy_unknown_latch():
    hosts = [Peripherals(serial_timing="divider") for _ in range(2)]
    cable = Link(*hosts)
    cable.write(hosts[0], 0xFF01, 0x96)
    cable.write(hosts[0], 0xFF02, 0x81)
    saved = [host.snapshot() for host in hosts]
    for bad in (True, 2, None):
        invalid = copy.deepcopy(saved[0])
        invalid["state"]["serial_outgoing"] = bad
        with pytest.raises(ValueError, match="serial output latch"):
            hosts[0].restore(invalid)
        assert hosts[0].snapshot() == saved[0]
    missing = copy.deepcopy(saved[0])
    del missing["state"]["serial_outgoing"]
    with pytest.raises(ValueError, match="serial output latch"):
        hosts[0].restore(missing)
    missing["version"] = 22
    hosts[0].restore(missing)
    assert hosts[0].serial_outgoing == -1
    before = [host.snapshot() for host in hosts]
    for mutation in (lambda: cable.tick(1), lambda: cable.write(hosts[0], 0xFF04, 0)):
        with pytest.raises(ValueError, match="retained serial output latch"):
            mutation()
        assert [host.snapshot() for host in hosts] == before
    # A legacy disconnected machine can still cancel and save its transfer.
    hosts[0].write(0xFF02, 0)
    Peripherals.check_snapshot(hosts[0].snapshot())
    hosts[0].restore(saved[0])
    before = [host.snapshot() for host in hosts]
    with pytest.raises(ValueError, match="dual internal-clock"):
        cable.write(hosts[1], 0xFF02, 0x81)
    assert [host.snapshot() for host in hosts] == before
    for states in (
        [missing, saved[1]],
        [saved[0], Peripherals().snapshot()],
    ):
        with pytest.raises(ValueError, match="serial"):
            Link.check_saved_profiles([{"host": state} for state in states])

    from types import SimpleNamespace

    from qwengameboy.machine import LinkedMachines, PairedMachines

    for cls in (LinkedMachines, PairedMachines):
        peers = [SimpleNamespace(host=Peripherals(serial_timing="divider")) for _ in range(2)]
        with pytest.raises(ValueError, match="phased linked scheduling"):
            cls(*peers)


def edge_programs():
    return [
        bytes([0x3E, byte, 0xE0, 1, 0x3E, sc, 0xE0, 2])
        + bytes.fromhex("1800") * 22
        + bytes([0x3E, sc, 0xE0, 2, 0xF0, 1])
        for byte, sc in ((0x96, 0x81), (0x69, 0x80))
    ]


def test_stock_hf_actual_divider_write_edge_matches_native_and_scalar():
    import torch
    from test_async_link import checked_driver

    from qwengameboy.feedback import FeedbackMachine, StockExecutor
    from qwengameboy.stock_loader import from_circuit

    torch.set_num_threads(1)
    compiled = k.compile_core(
        ((0, "rom"), (0xFF00, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        feedback=True,
        phase_feedback=True,
    )
    weights = compact(emit(compiled))
    stock_model = from_circuit(weights)
    programs = edge_programs()
    stock = PhasedLinkedMachines(
        *[
            FeedbackMachine(
                compiled,
                stock_model,
                program,
                backend=StockExecutor,
                timing="reads",
                serial_timing="divider",
            )
            for program in programs
        ]
    )
    native = PhasedLinkedMachines(
        *[
            native_machine(compiled, weights, program, serial_timing="divider")
            for program in programs
        ]
    )
    stock_step, *_ = checked_driver(stock, programs)
    native_step, *_ = checked_driver(native, programs)
    for _ in range(29):
        assert stock_step() == native_step()
        assert stock.states == native.states
        for actual, expected in zip(native.machines, stock.machines, strict=True):
            assert actual.commits == expected.commits
            assert actual.phase_tokens == expected.phase_tokens
            assert actual.input_trace == expected.input_trace
            assert actual.host.snapshot() == expected.host.snapshot()
            assert actual.backend.position == expected.backend.position
            assert actual.backend.next_token == expected.backend.next_token
    assert stock.link.edges == native.link.edges == 1
    assert native.machines[0].host.cycle == 336
    assert [machine.host.serial_bits for machine in native.machines] == [1, 0]
    assert [machine.commits[-1][k.FIELDS.index(k.A)] % 256 for machine in native.machines] == [
        0x2C,
        0xD3,
    ]


@pytest.mark.parametrize("master", [0, 1])
def test_token_pair_delivers_cross_peer_write_input_before_commit(master):
    from types import SimpleNamespace

    from test_async_link import checked_driver

    from qwengameboy.phased_link import PhasedPair

    compiled = k.compile_core(
        ((0, "rom"), (0xFF00, "ram")),
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
    )
    weights = emit(compiled)
    programs = edge_programs()[:: 1 if master == 0 else -1]
    pair = PhasedPair(
        *[
            native_machine(compiled, weights, program, serial_timing="divider")
            for program in programs
        ]
    )

    def step():
        return [(i, *result) for i, result in enumerate(pair.instruction())]

    checked, *_ = checked_driver(SimpleNamespace(machines=pair.machines, step=step), programs)
    for _ in range(29):
        checked()
    assert pair.link.edges == 1
    expected = [0x2C, 0xD3][:: 1 if master == 0 else -1]
    assert [m.commits[-1][k.FIELDS.index(k.A)] % 256 for m in pair.machines] == expected
    assert [m.host.mirror[0xFF01] for m in pair.machines] == expected


@pytest.fixture(scope="module")
def bank():
    compiled = k.compile_core(
        k.DEFAULT_PAGES,
        rom_size=32768,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        split_bus=True,
        feedback=True,
        phase_feedback=True,
        lcd_power_edges=True,
    )
    return compiled, compact(emit(compiled))


@pytest.mark.parametrize("master", [0, 1])
@pytest.mark.parametrize("rewrite", [None, "div", "sc", "sb"])
def test_actual_paired_divider_cpu_clock_bits_and_pending_disk(
    sources,  # noqa: F811
    bank,
    master,
    rewrite,
    tmp_path,
):
    run_actual_pair(sources, bank, master, rewrite, tmp_path)


def run_actual_pair(source_root, bank, master, rewrite, tmp_path, rom_size=32768):
    images = [cartridge(i == master, rewrite=rewrite, rom_size=rom_size) for i in range(2)]
    probes = [SameBoyReference(data, source_root) for data, _ in images]
    pairs = []
    try:
        starts = [prepare(p, data, pc) for p, (data, pc) in zip(probes, images, strict=True)]
        machines = [
            create(*bank, data, source) for (data, _), source in zip(images, starts, strict=True)
        ]
        refs = [
            new_reference(m, data, source)
            for m, (data, _), source in zip(machines, images, starts, strict=True)
        ]
        probes[0].connect(probes[1])
        pair = PhasedLinkedMachines(*machines)
        pair.enable_forward_tapes(atomic=True)
        pairs.append(pair)
        cursors = [0, 0]

        def checked(run, references, offsets, independent=False):
            records = run.step()
            assert len(records) == 2
            for i, fields, _ in records:
                machine, ref = run.machines[i], references[i]
                ref.bus.begin(machine.input_trace[offsets[i] :], ref.cycles)
                compare(machine.commits[-1], ref)
                ref.bus.finish(fields[k.CYCLES])
                offsets[i] = len(machine.input_trace)
            if independent:
                # Fixed left-to-right oracle stepping, matching generated write
                # ordering. Compare only after both reach the joint boundary.
                for i in range(2):
                    probes[i].step()
                for i, fields, _ in records:
                    machine = run.machines[i]
                    actual, state = cpu_state(machine, fields), probes[i].cpu_state()
                    assert actual == {name: state[name] for name in actual}
                    assert state["raw_tima"] == state["tima"] and state["timer_reload_state"] == 0
                    origin = starts[i]["reference_clock"]["clock_8mhz"]
                    assert probes[i].stats()["clock_8mhz"] - origin == machine.host.cycle * 2
                    assert_serial(machine.host, probes[i])
            return records

        saved = None
        for _ in range(1300):
            checked(pair, refs, cursors, True)
            if pair.link.edges == 3 and saved is None:
                saved = tmp_path / "third-bit.safetensors"
                checkpoint.save_snapshot(pair.snapshot(), saved)
                saved_refs, saved_cursors = copy.deepcopy(refs), list(cursors)
                saved_counts = [len(m.commits) for m in machines]
            if pair.link.edges == 8:
                break
        else:
            pytest.fail("actual serial exchange exceeded its CPU budget")
        assert saved is not None
        expected = pair.snapshot()
        peers = [
            create(*bank, data, source) for (data, _), source in zip(images, starts, strict=True)
        ]
        other = PhasedLinkedMachines(*peers)
        other.restore(checkpoint.load_snapshot(saved))
        other.enable_forward_tapes(atomic=True)
        pairs.append(other)
        while other.link.edges < 8:
            checked(other, saved_refs, saved_cursors)
        assert other.snapshot()["states"] == expected["states"]
        for actual, restored in zip(machines, peers, strict=True):
            assert same_state(actual.backend.snapshot(), restored.backend)
            assert actual.backend.position == restored.backend.position
            assert actual.host.snapshot() == restored.host.snapshot()
            assert actual.commits == restored.commits
            assert actual.input_trace == restored.input_trace
            assert actual.phase_tokens == restored.phase_tokens
        assert probes[master].stats()["internal_bit_edges"] == pair.link.edges == 8
        result = {
            "master": master,
            "rewrite": rewrite,
            "rom_size": rom_size,
            "rom_sha256": [hashlib.sha256(data).hexdigest() for data, _ in images],
            "records_each": [len(m.commits) for m in machines],
            "resumed_records_each": [
                len(m.commits) - count for m, count in zip(machines, saved_counts, strict=True)
            ],
            "T": machines[0].host.cycle,
            "cable_edges": 8,
            "cpu_trace_sha256": [cpu_trace(m.commits)[0] for m in machines],
            "phase_trace_sha256": [phase_trace(m.phase_tokens) for m in machines],
            "numeric_sha256": [numeric_hash(m.backend) for m in machines],
        }
        print(json.dumps(result, sort_keys=True))
        return result
    finally:
        for pair in pairs:
            for tape in pair.forward_tapes or []:
                tape.detach()
        for probe in probes:
            probe.close()


@pytest.fixture(scope="module")
def full_memory_bank():
    path = os.environ.get("QWENGAMEBOY_DIVIDER_CHECKPOINT")
    if not path:
        pytest.skip("optional explicit local full-memory emitted checkpoint is absent")
    weights = checkpoint.load(Path(path))
    compiled = checkpoint.descriptor(weights)
    tables = compiled.tables
    assert tables["rom_size"] == 1048576 and tables["mapper"] == "mbc3"
    assert set(k.dmg_pages()) <= set(tables["pages"])
    assert all(
        tables.get(name)
        for name in (
            "timed_reads",
            "timed_fetches",
            "timed_writes",
            "dmg_io",
            "bus_start",
            "split_bus",
        )
    )
    assert not tables.get("dmg_palette_edges")  # Still separately rejected by linked scheduling.
    return compiled, weights


@pytest.mark.parametrize("master", [0, 1])
def test_optional_full_memory_divider_pair(sources, full_memory_bank, master, tmp_path):  # noqa: F811
    run_actual_pair(sources, full_memory_bank, master, "sb", tmp_path, rom_size=1048576)
