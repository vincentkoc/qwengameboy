"""Original emitted-CPU fixtures for pinned hardware timer observations."""

from qwengameboy import core as k
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.sparse_weights import emit


def test_actual_tima_reload_write_window_matches_mooneye_observations():
    # Adapted timing experiment: Mooneye tima_write_reloading.s at the revision
    # in PROVENANCE.md; its MIT notice is in tests/oracles/mooneye.LICENSE.
    code = bytearray([0xF3, 0xAF, 0x06, 0xFE, 0x26, 0x7F])
    code += bytes([0xE0, 0xFF, 0xE0, 0x0F, 0xE0, 4, 0x78, 0xE0, 5, 0xE0, 6, 0x3E, 6, 0xE0, 7])
    for nops, store in ((27, 0x57), (28, 0x5F), (29, 0x4F), (30, 0x6F)):
        code += bytes([0x78, 0xE0, 4, 0xE0, 5, 0xE0, 4, 0x7C])
        code += bytes(nops) + bytes([0xE0, 5, 0xF0, 5, store])
    code += bytes([0x10, 0])
    c = k.compile_core(
        rom_size=32768,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    m = Machine(c, emit(c), code.ljust(32768, b"\0"), timing="reads")
    reference = oracle(code, dmg_io=True)
    for event, _ in m.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    for _ in range(200):
        offset = len(m.input_trace)
        fields, _ = m.instruction()
        for event, _ in m.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        compare(list(m.commits[-1]), reference)
        for event, _ in m.input_trace[offset:]:
            if event.address >= 0:
                reference.bus.ram[event.address] = event.value
        if fields[k.STATUS] & 8:
            break
    else:
        raise AssertionError("timer hardware-observation instruction budget exceeded")
    assert [fields[r] for r in (k.C, k.D, k.E, k.L)] == [0xFE, 0x80, 0x7F, 0x7F]
