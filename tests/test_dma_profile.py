"""Separate DMA data-copy and bus-release timing, restart and durable phases."""

import copy
from types import SimpleNamespace

import pytest

from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals


def prepared():
    p = Peripherals(dma_timing="dmg")
    p.mirror[0xC000:0xC0A0] = bytes(range(1, 161))
    p.mirror[0xD000:0xD0A0] = bytes(range(161, 1, -1))
    return p


def test_first_last_byte_and_four_t_bus_tail_with_snapshot():
    p = prepared()
    p.write(0xFF46, 0xC0)
    p.tick(7)
    assert not p.bus_flags() & 1 and p.mirror[0xFE00] == 0
    p.tick(1)
    assert p.bus_flags() & 1 and p.mirror[0xFE00] == 1 and p.dma_index == 1
    p.tick(636)
    assert p.mirror[0xFE00:0xFEA0] == bytes(range(1, 161))
    assert p.dma_index == 160 and p.dma_tail == 4 and p.bus_flags() & 1
    saved = p.snapshot()
    p.tick(3)
    assert p.bus_flags() & 1
    p.tick(1)
    assert not p.bus_flags() & 1
    expected = p.snapshot()
    p.restore(saved)
    p.tick(4)
    assert p.snapshot() == expected


@pytest.mark.parametrize("start", [0, 4, 40, 644, 646])
def test_restart_cancels_old_copy_pipeline_and_preserves_busy_bus(start):
    p = prepared()
    p.write(0xFF46, 0xC0)
    p.tick(start)
    old = bytes(p.mirror[0xFE00:0xFEA0])
    p.write(0xFF46, 0xD0)
    assert p.bus_flags() & 1  # Includes a second write during initial warmup.
    p.tick(4)
    assert bytes(p.mirror[0xFE00:0xFEA0]) == old and p.bus_flags() & 1
    saved = p.snapshot()
    p.tick(4)
    assert p.mirror[0xFE00] == 161
    assert bytes(p.mirror[0xFE01:0xFEA0]) == old[1:]
    p.tick(636)
    assert p.mirror[0xFE00:0xFEA0] == bytes(range(161, 1, -1))
    assert p.bus_flags() & 1 and p.dma_tail == 4
    p.tick(4)
    assert not p.bus_flags() & 1
    expected = p.snapshot()
    p.restore(saved)
    p.tick(644)
    assert p.snapshot() == expected


def test_dma_schema_rejects_missing_latches_and_migrates_legacy_before_mutation():
    p = prepared()
    p.write(0xFF46, 0xC0)
    p.tick(644)
    saved = p.snapshot()
    for field, bad in (
        ("dma_timing", "unknown"),
        ("dma_tail", True),
        ("dma_tail", 5),
        ("dma_wait_active", 0),
    ):
        invalid = copy.deepcopy(saved)
        invalid["state"][field] = bad
        with pytest.raises(ValueError, match="DMA"):
            p.restore(invalid)
        assert p.snapshot() == saved
    for field in ("dma_timing", "dma_tail", "dma_wait_active"):
        invalid = copy.deepcopy(saved)
        del invalid["state"][field]
        with pytest.raises(ValueError, match="DMA"):
            p.restore(invalid)
    for changes in (
        {"dma_timing": "legacy"},
        {"dma_index": 159},
        {"dma_pending_source": 0xC000},
        {"dma_tail": 0, "dma_wait_active": True},
    ):
        invalid = copy.deepcopy(saved)
        invalid["state"].update(changes)
        with pytest.raises(ValueError, match="DMA"):
            p.restore(invalid)
        assert p.snapshot() == saved
    legacy = Peripherals().snapshot()
    legacy["version"] = 10
    for field in ("dma_timing", "dma_tail", "dma_wait_active"):
        del legacy["state"][field]
    p.restore(legacy)
    assert p.dma_timing == "legacy" and p.dma_tail == 0 and not p.dma_wait_active
    before = p.snapshot()
    invalid = copy.deepcopy(saved)
    invalid["version"] = 10
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(invalid)
    assert p.snapshot() == before


def test_dma_profile_rejects_ambiguous_machine_entry_before_backend_setup():
    compiled = SimpleNamespace(tables={"timed_reads": True, "timed_writes": True})
    for kwargs in ({"host_start": {}}, {"ram_image": bytes(65536)}, {"dma_timing": "unknown"}):
        with pytest.raises(ValueError, match="DMG DMA timing"):
            Machine(compiled, None, b"", timing="reads", **({"dma_timing": "dmg"} | kwargs))
