"""Original paired DIV reads across a raw divider edge, without RNG fitting."""

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy import core as k
from qwengameboy.bootproof import post_firmware
from qwengameboy.core_validate import compare, oracle
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_runtime import native_machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def packet_cpu():
    compiled = k.compile_core(
        rom_size=32768,
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        feedback=True,
        phase_feedback=True,
    )
    return compiled, compact(emit(compiled))


def cartridge(nops):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBDIVPAIRS"
    # Clear interrupts/timer and reset DIV through the guest bus. The two
    # independent entry adapters' initial divider phases then cease to matter.
    code = bytearray(b"\xf3\xaf\xe0\x40\xe0\xff\xe0\x0f\xe0\x07\xe0\x04")
    code += bytes(nops)
    first = 0x150 + len(code)
    code += b"\xf0\x04\x47\xf0\x04\x57\x90\x4f"
    code += b"\x78\xea\x00\xc0\x7a\xea\x01\xc0\x79\xea\x02\xc0"
    terminal = 0x150 + len(code)
    code += b"\x18\xfe"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), first, terminal


@pytest.mark.parametrize("nops,expected", [(56, (0, 0)), (60, (0, 1)), (61, (1, 1))])
def test_actual_packet_div_pair_and_flags_match_sameboy(
    sources,  # noqa: F811
    packet_cpu,
    tmp_path,
    nops,
    expected,
):
    data, first, terminal = cartridge(nops)
    compiled, weights = packet_cpu
    initial, memory = post_firmware()
    machine = native_machine(compiled, weights, data, initial, memory)
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=True)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    independent = SameBoyReference(data, sources)
    saved_path = tmp_path / "between-div-reads.safetensors"
    reads = []
    synchronized = False
    try:
        for _ in range(128):
            offset, start = len(machine.input_trace), machine.host.cycle
            fields, _ = machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], start)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])
            independent.step()
            state = independent.cpu_state()
            actual = {
                name: fields[hi] * 256 + fields[lo]
                for name, hi, lo in (
                    ("af", k.A, k.F),
                    ("bc", k.B, k.C),
                    ("de", k.D, k.E),
                    ("hl", k.H, k.L),
                    ("sp", k.SPHI, k.SPLO),
                    ("pc", k.PCHI, k.PCLO),
                )
            }
            assert actual == {name: state[name] for name in actual}
            assert independent.stats()["clock_8mhz"] == machine.host.cycle * 2
            synchronized |= bool(
                fields[k.CONTROL] & 1 and fields[k.MLO] + 256 * fields[k.MHI] == 0xFF04
            )
            if synchronized:
                assert machine.host.divider == state["divider"]
            if actual["pc"] in (first + 2, first + 5):
                reads.append(fields[k.A])
            if actual["pc"] == first + 3:
                checkpoint.save_snapshot(machine.snapshot(), saved_path)
                saved_count = len(machine.commits)
            if actual["pc"] == terminal:
                break
        else:
            raise AssertionError("paired DIV guest exceeded its record budget")
        assert tuple(reads) == expected
        assert bytes(machine.host.mirror[0xC000:0xC003]) == independent.memory()[0xC000:0xC003]
        assert independent.memory()[0xC000:0xC003] == bytes(
            (*expected, (expected[1] - expected[0]) & 255)
        )
        wanted = machine.snapshot()
        machine.restore(checkpoint.load_snapshot(saved_path))
        for _ in range(len(wanted["commits"]) - saved_count):
            machine.instruction()
        assert same_state(wanted["cpu"], machine.backend)
        assert machine.backend.position == wanted["cpu"]["position"]
        assert machine.host.snapshot() == wanted["host"]
        assert machine.commits == wanted["commits"]
        assert machine.phase_tokens == wanted["phase_tokens"]
        assert machine.input_trace == wanted["inputs"]
    finally:
        independent.close()
