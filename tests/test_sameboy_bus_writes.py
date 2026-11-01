"""Read-only independent bus clocks, with original guests and no phase fitting."""

import pytest
from test_sameboy_dma import cartridge, source_bytes
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.sameboy_reference import SameBoyReference


@pytest.mark.parametrize("restart", [False, True])
def test_write_observer_preserves_cpu_dma_pixels_and_reports_actual_write_clocks(sources, restart):  # noqa: F811
    pair = [SameBoyReference(cartridge(restart), sources) for _ in range(2)]
    observed, control = pair
    observed.begin_write_trace(capacity=1024)
    dma_writes = []
    try:
        for n in range(1600):
            before = observed.cpu_state(), observed.stats(), observed.run_calls
            old = observed.write_trace()
            assert (observed.cpu_state(), observed.stats(), observed.run_calls) == before
            for p in pair:
                p.step()
            assert observed.stats() == control.stats()
            assert observed.cpu_state() == control.cpu_state()
            assert observed.dma_state() == control.dma_state()
            events = observed.write_trace()[len(old) :]
            for event in events:
                if event["address"] == 0xFF46:
                    # LDH (a8),A writes at the start of its final M-cycle.
                    assert before[0]["pc"] >= 0xFF80
                    assert event["clock_8mhz"] == before[1]["clock_8mhz"] + 16
                    assert observed.stats()["clock_8mhz"] - event["clock_8mhz"] == 8
                    dma_writes.append(event)
            if n % 32 == 0:
                assert observed.memory() == control.memory()
                assert observed.pixels() == control.pixels()
            if observed.cpu_state()["halted"]:
                break
        else:
            raise AssertionError("original independent DMA guest exceeded budget")
        assert [e["value"] for e in dma_writes] == ([0xC0, 0xD0] if restart else [0xC0])
        assert observed.dma_state()["oam"] == source_bytes(0xD0 if restart else 0xC0)
        writes = observed.write_trace()
        assert [e["clock_8mhz"] for e in writes] == sorted(e["clock_8mhz"] for e in writes)
        assert observed.memory() == control.memory() and observed.pixels() == control.pixels()
        writes[0]["value"] ^= 255
        assert observed.write_trace()[0] != writes[0]
        print({"restart": restart, "writes": len(writes), "dma_writes": dma_writes})
    finally:
        for p in pair:
            p.close()
    with pytest.raises(RuntimeError, match="closed"):
        observed.write_trace()


def test_write_trace_admission_overflow_and_cpu_disabled_mode_are_strict(sources):  # noqa: F811
    p = SameBoyReference(cartridge(False), sources)
    try:
        with pytest.raises(ValueError, match="not been enabled"):
            p.write_trace()
        for capacity in (False, 0, 65537):
            with pytest.raises(ValueError, match="capacity"):
                p.begin_write_trace(capacity=capacity)
        p.begin_write_trace(capacity=1)
        with pytest.raises(ValueError, match="once"):
            p.begin_write_trace()
        assert p.lib.qgb_sameboy_ppu_begin(p.context, 1) == -1
        for _ in range(10):
            p.step()
        with pytest.raises(ValueError, match="overflow"):
            p.write_trace()
    finally:
        p.close()
    p = SameBoyReference(cartridge(False), sources)
    try:
        p.step()
        with pytest.raises(ValueError, match="before execution"):
            p.begin_write_trace()
    finally:
        p.close()
    p = SameBoyReference(cartridge(False), sources)
    try:
        assert p.lib.qgb_sameboy_ppu_begin(p.context, 1) == 0
        with pytest.raises(ValueError, match="CPU mode"):
            p.begin_write_trace()
    finally:
        p.close()


def test_observer_exposes_two_distinct_stat_transient_writes(sources):  # noqa: F811
    data = bytearray(32768)
    data[0x100:0x106] = b"\xf3\xaf\xe0\x41\x00\x76"
    p = SameBoyReference(bytes(data), sources)
    try:
        p.begin_write_trace(capacity=2)
        for _ in range(5):
            p.step()
        assert p.cpu_state()["halted"]
        assert p.write_trace() == [
            {"clock_8mhz": 32, "address": 0xFF41, "value": 255},
            {"clock_8mhz": 34, "address": 0xFF41, "value": 0},
        ]
        assert p.stats()["clock_8mhz"] == 56
    finally:
        p.close()
