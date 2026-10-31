"""Independent C byte callbacks; distinct from compiled and host-bit proofs."""

import pytest

from qwengameboy.reference_link import ReferenceLink


def cartridge(byte, clock, *, delay=0):
    data = bytearray(32768)
    data[0x100:0x103] = bytes([0xC3, 0x50, 1])
    data[0x147], data[0x149] = 0x13, 3
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    payload = (byte,) if type(byte) is int else tuple(byte)
    code = bytearray(delay)
    for i, value in enumerate(payload):
        code += bytes([0x3E, value, 0xE0, 1, 0x3E, clock, 0xE0, 2])
        loop = len(code)
        code += bytes([0xF0, 2, 0xCB, 0x7F, 0x20, (loop - len(code) - 6) & 255])
        code += bytes([0xF0, 1, 0xEA, i, 0xC0])
    code += bytes([0x3E, 42, 0xEA, len(payload), 0xC0, 0x18, 0xFE])
    data[0x150 : 0x150 + len(code)] = code
    return bytes(data)


@pytest.mark.parametrize("left,right", [(0x96, 0x69), (0, 255), (255, 0)])
@pytest.mark.parametrize("master", [0, 1])
def test_independent_c_pair_exchanges_guest_bytes(left, right, master):
    pair = ReferenceLink(
        cartridge(left, 0x81 if master == 0 else 0x80),
        cartridge(right, 0x81 if master == 1 else 0x80),
    )
    try:
        for n in range(3000):
            pair.step()
            if n % 32 == 0:
                memories = [pair.memory(i) for i in range(2)]
                if all(m[0xC001] == 42 for m in memories):
                    break
        else:
            raise AssertionError("C serial exchange budget exhausted")
        assert [m[0xC000] for m in memories] == [right, left]
        assert all(m[0xFF0F] & 8 and not m[0xFF02] & 128 for m in memories)
        assert pair.stats() == {"exchanges": 1, "error": 0, "pending_mask": 0}
        assert abs(pair.clocks[0] - pair.clocks[1]) <= 24
    finally:
        pair.close()


def test_external_clock_pair_waits_without_inventing_bytes():
    pair = ReferenceLink(cartridge(0x96, 0x80), cartridge(0x69, 0x80))
    try:
        for _ in range(3000):
            pair.step()
        memories = [pair.memory(i) for i in range(2)]
        assert all(m[0xC001] == 0 and m[0xFF02] & 128 for m in memories)
        assert [m[0xFF01] for m in memories] == [0x96, 0x69]
        assert pair.stats()["exchanges"] == 0
    finally:
        pair.close()


def test_dual_internal_clock_and_closed_oracle_reject():
    pair = ReferenceLink(cartridge(0x96, 0x81), cartridge(0x69, 0x81))
    try:
        with pytest.raises(RuntimeError, match="single internal clock"):
            for _ in range(100):
                pair.step()
        before = list(pair.instructions)
        with pytest.raises(RuntimeError, match="stopped"):
            pair.step()
        assert pair.instructions == before
    finally:
        pair.close()
    pair.close()
    for call in (pair.step, pair.stats, lambda: pair.memory(0)):
        with pytest.raises(RuntimeError, match="closed"):
            call()


@pytest.mark.parametrize("left,right", [((0x96,), (0x69,)), ((0x96, 0x11), (0x69, 0xCC))])
def test_actual_linked_weights_match_separate_c_callback_bytes(left, right):
    from qwengameboy import core
    from qwengameboy.async_link import PhasedLinkedMachines
    from qwengameboy.bootproof import post_firmware
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    programs = (cartridge(left, 0x81), cartridge(right, 0x80))
    marker = 0xC000 + len(left)
    independent = ReferenceLink(*programs)
    try:
        for n in range(3000):
            independent.step()
            if n % 32 == 0:
                expected = [independent.memory(i) for i in range(2)]
                if all(m[marker] == 42 for m in expected):
                    break
        else:
            raise AssertionError("C byte-oracle budget exhausted")
        assert independent.stats()["exchanges"] == len(left)
    finally:
        independent.close()
    compiled = core.compile_core(
        pages=((0xC000, "ram"), (0xFF00, "ram"), (0xFF80, "ram")),
        rom_size=32768,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
    )
    weights = emit(compiled)
    initial, memory = post_firmware()
    machines = [
        Machine(compiled, weights, data, initial, memory, timing="reads") for data in programs
    ]
    references = []
    for m, data in zip(machines, programs, strict=True):
        ref = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
        bus = PhaseBus(data, "mbc3", dmg_io=True, bus_start=True)
        bus.ram[:] = m.host.mirror
        ref.bus = bus
        references.append(ref)
    pair = PhasedLinkedMachines(*machines)
    cursors = [0, 0]
    for _ in range(3000):
        for i, fields, _ in pair.step():
            m, ref = machines[i], references[i]
            ref.bus.begin(m.input_trace[cursors[i] :], ref.cycles)
            compare(list(m.commits[-1]), ref)
            ref.bus.finish(fields[core.CYCLES])
            cursors[i] = len(m.input_trace)
        if all(m.host.mirror[marker] == 42 for m in machines):
            break
    else:
        raise AssertionError("actual linked-weight budget exhausted")
    for m, ref, c_memory in zip(machines, references, expected, strict=True):
        for address in (*range(0xC000, marker + 1), 0xFF01, 0xFF02):
            assert m.host.mirror[address] == ref.bus.ram[address] == c_memory[address]
        assert m.host.mirror[0xFF0F] & ref.bus.ram[0xFF0F] & c_memory[0xFF0F] & 8
    assert pair.link.edges == 8 * len(left)
    print(
        {
            "records": [len(m.commits) for m in machines],
            "clock": machines[0].host.cycle,
            "received": [list(m.host.mirror[0xC000:marker]) for m in machines],
            "C_scope": "bytes only; not equal edge clocks",
        }
    )


def test_reference_rejects_unwakeable_halt_without_spinning():
    data = bytearray(cartridge(0, 0x80))
    # Original guest disables LCD and interrupts, then enters HALT.
    data[0x150:0x158] = bytes([0xAF, 0xE0, 0x40, 0xEA, 0xFF, 0xFF, 0x76, 0])
    pair = ReferenceLink(bytes(data), cartridge(0, 0x80))
    try:
        with pytest.raises(RuntimeError, match="limitation/error -2"):
            for _ in range(100):
                pair.step()
        before = list(pair.instructions)
        with pytest.raises(RuntimeError, match="stopped"):
            pair.step()
        assert pair.instructions == before
    finally:
        pair.close()
