"""Original emitted guests exercise timer writes across overflow/reload edges."""

import pytest
from test_off_start import prepare
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.core_validate import compare
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.off_start import create, new_reference
from qwengameboy.sameboy_compare import SameBoyCompare, cpu_state
from qwengameboy.sameboy_ppu import generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(port, delay, indirect):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x147], data[0x149] = 0x13, 3
    code = b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff"
    code += b"\x3e\x42\xe0\x06\x3e\xff\xe0\x05"
    code += bytes((0x06, 0x66, 0x0E, port))
    code += b"\xaf\xe0\x04\x3e\x05\xe0\x07"
    code += bytes(delay) + b"\x78"
    code += b"\xe2" if indirect else bytes((0xE0, port))
    code += b"\xf2\xea\x03\xc0\xf0\x05\xea\x00\xc0"
    code += b"\xf0\x06\xea\x01\xc0\xf0\x0f\xea\x02\xc0\xaf\xe0\x07\x76"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.fixture(scope="module")
def bank():
    c = k.compile_core(
        k.DEFAULT_PAGES,
        32768,
        "mbc3",
        True,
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
        dmg_palette_edges=True,
    )
    return c, compact(emit(c))


@pytest.mark.parametrize("port", [5, 6], ids=("TIMA", "TMA"))
@pytest.mark.parametrize("delay", range(6))
@pytest.mark.parametrize("indirect", [False, True], ids=("LDH", "LD-C"))
def test_actual_timer_write_conflicts(sources, bank, port, delay, indirect, tmp_path):  # noqa: F811
    data = cartridge(port, delay, indirect)
    probe = SameBoyReference(data, sources)
    shadow = shadow_ref = None
    saved = False
    canceled = port == 5 and delay == 0 and indirect
    try:
        probe.begin_write_trace(capacity=128)
        source = prepare(probe, data, 0x154)
        m = create(*bank, data, source)
        ref = new_reference(m, data, source)
        checker = SameBoyCompare(probe, source["reference_clock"]["clock_8mhz"])
        for _ in range(128):
            offset, cycle = len(m.input_trace), m.host.cycle
            fields, _ = m.instruction()
            ref.bus.begin(m.input_trace[offset:], cycle)
            compare(m.commits[-1], ref)
            ref.bus.finish(fields[k.CYCLES])
            try:
                checker.check(m, fields)
            except AssertionError:
                if not canceled:
                    raise
                actual, state = cpu_state(m, fields), probe.cpu_state()
                assert {n: (v, state[n]) for n, v in actual.items() if v != state[n]} == {
                    "if": (0, 4)
                }
                assert checker.clock() == m.host.cycle * 2
                assert m.host.divider == 36 and m.host.reload_delay == 0
                assert fields[k.CONTROL] & 1 and fields[k.CYCLES] == 8
                assert (fields[k.MHI], fields[k.MLO], fields[k.MVAL]) == (255, 5, 0x66)
                assert m.host.mirror[0xFF05] == state["tima"] == 0x66
                when = next(
                    c
                    for c, a, v in generated_writes(m.phase_tokens, m.host.cycle)
                    if a == 0xFF05 and v == 0x66
                )
                event = [
                    e for e in probe.write_trace() if e["address"] == 0xFF05 and e["value"] == 0x66
                ]
                assert len(event) == 1
                assert event[0]["clock_8mhz"] == source["reference_clock"]["clock_8mhz"] + when * 2
                # The pinned oracle retains RELOADING after the write. Keep
                # hardware-backed cancellation; never normalize this IF gap.
                return
            if shadow is not None:
                offset, cycle = len(shadow.input_trace), shadow.host.cycle
                other, _ = shadow.instruction()
                shadow_ref.bus.begin(shadow.input_trace[offset:], cycle)
                compare(shadow.commits[-1], shadow_ref)
                shadow_ref.bus.finish(other[k.CYCLES])
                assert other == fields
            if port == 5 and delay == 2 and indirect and m.host.reload_delay and not saved:
                path = tmp_path / "pending-timer.safetensors"
                save_validated(m, ref, data, path)
                shadow = create(*bank, data, source)
                shadow_ref = restore_validated(shadow, data, path)
                assert shadow.host.reload_delay == m.host.reload_delay == 4
                saved = True
            if fields[k.CONTROL] & 4:
                break
        else:
            pytest.fail("original timer conflict guest exceeded its record budget")
        checker.require_boundary()
        assert not canceled, "the pinned cancellation discrepancy was not observed"
        assert checker.checked_records == len(m.commits) and checker.halt_irq_groups == 0
        writes = generated_writes(m.phase_tokens, m.host.cycle)
        enable = next(c for c, a, v in writes if a == 0xFF07 and v == 5)
        when = next(c for c, a, v in writes if a == 0xFF00 + port and v == 0x66)
        assert when - enable == (12 if indirect else 16) + delay * 4
        c_writes = [
            e for e in probe.write_trace() if e["address"] == 0xFF00 + port and e["value"] == 0x66
        ]
        assert len(c_writes) == 1
        assert c_writes[0]["clock_8mhz"] == source["reference_clock"]["clock_8mhz"] + when * 2
        assert m.host.mirror[0xC001] == (0x66 if port == 6 else 0x42)
        assert m.host.mirror[0xC002] & 4 == 4
        if port == 6:
            assert m.host.mirror[0xC003] == 0x66
        elif delay == int(indirect):
            assert m.host.mirror[0xC003] == 0x42
        if port == 5 and delay == 2 and indirect:
            assert saved
            assert same_state(m.backend.snapshot(), shadow.backend)
            assert m.backend.position == shadow.backend.position
            assert m.host.snapshot() == shadow.host.snapshot()
            assert m.commits == shadow.commits and m.phase_tokens == shadow.phase_tokens
            assert m.input_trace == shadow.input_trace
    finally:
        probe.close()
