"""Independent DMG-B serial-divider characterization; no compiled-clock claim."""

from itertools import pairwise

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.sameboy_reference import SameBoyReference


def cartridge(nops):
    data = bytearray(32768)
    # The guest resets DIV, selects an internal transfer and genuinely halts.
    code = bytes([0xF3, 0xAF, 0xE0, 0x40, 0xE0, 0x0F, 0xE0, 0xFF, 0xE0, 1, 0xE0, 4])
    code += bytes(nops) + bytes([0x3E, 0x81, 0xE0, 2, 0x76])
    data[0x100 : 0x100 + len(code)] = code
    return bytes(data)


@pytest.mark.parametrize("nops", [0, 1, 17, 62])
def test_independent_serial_shifts_follow_divider_and_persisted_master_latch(sources, nops):  # noqa: F811
    p = SameBoyReference(cartridge(nops), sources)
    try:
        with pytest.raises(ValueError, match="genuine guest HALT"):
            p.halted_serial_trace(1)
        for count in (True, 0, 1025):
            with pytest.raises(ValueError, match="M-cycles"):
                p.halted_serial_trace(count)
        for _ in range(10 + nops):
            p.step()
        calls, start = p.run_calls, p.stats()["clock_8mhz"]
        samples = p.halted_serial_trace(1024)
        assert p.run_calls == calls and p.stats()["clock_8mhz"] == start + 8192
        shifts = []
        for i, (before, after) in enumerate(pairwise(samples), 1):
            sb, sc, irq, div, clock, count = before
            new_div = (div + 4) & 65535
            falling = bool(div & 128 and not new_div & 128)
            clock ^= falling
            if falling and not clock and sc & 0x81 == 0x81:
                shifts.append(i * 4)
                sb = ((sb << 1) | 1) & 255
                count += 1
                if count == 8:
                    count = 0
                    sc &= 127
                    irq |= 8
            assert after == (sb, sc, irq, new_div, clock, count)
        assert len(shifts) == 8
        assert all(b - a == 512 for a, b in pairwise(shifts))
        assert samples[-1][0] == 255 and not samples[-1][1] & 128 and samples[-1][2] & 8
        print(
            {
                "nops": nops,
                "origin_divider": samples[0][3],
                "origin_master_clock": samples[0][4],
                "shift_t_offsets": shifts,
                "scope": "reference-only four-T serial divider characterization",
            }
        )
    finally:
        p.close()
    with pytest.raises(RuntimeError, match="closed"):
        p.halted_serial_trace(1)


def test_serial_peripheral_trace_matches_ordinary_guest_halt_steps(sources):  # noqa: F811
    pair = [SameBoyReference(cartridge(17), sources) for _ in range(2)]
    try:
        for p in pair:
            for _ in range(27):
                p.step()
        pair[0].halted_serial_trace(1024)
        for _ in range(1024):
            assert pair[1].step() == 8
        assert pair[0].memory() == pair[1].memory()
        assert pair[0].stats() == pair[1].stats()
    finally:
        for p in pair:
            p.close()


def test_serial_peripheral_trace_rejects_connected_peers_before_advancement(sources):  # noqa: F811
    pair = [SameBoyReference(cartridge(0), sources) for _ in range(2)]
    try:
        for p in pair:
            for _ in range(10):
                p.step()
        pair[0].connect(pair[1])
        before = [p.stats() for p in pair]
        for p in pair:
            with pytest.raises(ValueError, match="isolated serial trace"):
                p.halted_serial_trace(1)
        assert [p.stats() for p in pair] == before
    finally:
        for p in pair:
            p.close()
