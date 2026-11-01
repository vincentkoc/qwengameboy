"""Original mid-fetch LCDC-size writes, checked against independent PPU pixels."""

import copy

import pytest
from test_dma_object_fetch import scene
from test_sameboy_reference import sources  # noqa: F401


def data_scene(oracle_sources, x=8, flags=0, tall=False, varied_rows=False, objects=None):
    p, checker, store = scene(
        oracle_sources,
        x,
        bytes(160),
        bytes([16, x + 8, 1, flags]) + bytes(156) if objects is None else objects,
    )
    store(0xFF40, 0x13)
    tiles = bytes([0xAA, 0x55] * 8 + [0x55, 0xAA] * 8)
    if varied_rows:
        tiles = bytes(
            (17 + tile * 53 + row * 19 + lane * 71) & 255
            for tile in range(2)
            for row in range(8)
            for lane in (0, 1)
        )
    for address, value in enumerate(tiles, 0x8000):
        store(address, value)
    p.tick(75000)
    checker._advance(p.cycle)
    store(0xFF40, 0x97 if tall else 0x93)
    return p, checker, store


@pytest.mark.parametrize("offset", [-1, 0, 1, 2, 3, 4, 5])
@pytest.mark.parametrize("x,attribute_dot", [(8, 108), (15, 110), (24, 124)])
@pytest.mark.parametrize("tall", [False, True])
def test_size_change_between_object_data_reads_matches_independent_frame(
    sources,  # noqa: F811
    x,
    attribute_dot,
    offset,
    tall,
):
    p, checker, store = data_scene(sources, x, tall=tall)
    try:
        enable = p.cycle
        p.tick(70222 + 455 + attribute_dot + offset)
        checker._advance(p.cycle)
        store(0xFF40, 0x93 if tall else 0x97)
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        normal = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert p.last_frame == normal[-1]["pixels"]
    finally:
        checker.close()


@pytest.mark.parametrize("flags", [0, 32, 64, 96])
def test_each_data_latch_and_pending_snapshot_match_independent_reads(sources, flags):  # noqa: F811
    p, checker, store = data_scene(sources, flags=flags, varied_rows=True)
    try:
        p.tick(70222 + 455 + 107)
        checker._advance(p.cycle)
        pending = None
        for dot in range(107, 116):
            before = checker._probe.stats()
            observed = checker.object_pipeline()
            assert checker.object_pipeline() == observed and checker._probe.stats() == before
            if dot >= 110:
                assert p.object_rows[0][0] == observed["tile_low"]
            if dot >= 112:
                assert p.object_rows[0][1] == observed["tile_high"]
            if dot == 110:
                pending = p.snapshot()
                assert pending["state"]["object_rows"][0][1] is None
                store(0xFF40, 0x97)
                # Restore must reject future-input corruption before mutation.
                saved = p.snapshot()
                for changes in (
                    {"object_rows": {}},
                    {"object_rows": {0: (True, None)}},
                    {"object_rows": {0: (None, 1)}},
                    {"object_reads": []},
                    {"object_reads": [(p.cycle + 4, 0, 1)]},
                    {"object_reads": [(p.cycle + 2, 0, 1)] * 2},
                    {"object_reads": [(p.cycle + 2, 1, 1)]},
                    {"object_reads": [(p.cycle + 2, 0, True)]},
                    {"object_reads": [(p.cycle, 0, 1)]},
                ):
                    bad = copy.deepcopy(saved)
                    bad["state"].update(changes)
                    with pytest.raises(ValueError, match="object data fetch"):
                        p.restore(bad)
                    assert p.snapshot() == saved
            p.tick(1)
            checker._advance(p.cycle)
        wanted = p.snapshot()
        p.restore(pending)
        p.write(0xFF40, 0x97)
        p.tick(wanted["state"]["cycle"] - p.cycle)
        assert p.snapshot() == wanted
        for field in ("object_reads", "object_rows"):
            bad = copy.deepcopy(wanted)
            del bad["state"][field]
            with pytest.raises(ValueError, match="object data fetch"):
                p.restore(bad)
        old = copy.deepcopy(wanted)
        old["version"] = 18
        with pytest.raises(ValueError, match="legacy active object data fetch"):
            p.restore(old)
        store(0xFF40, 0x13)
        assert not p.object_rows and not p.object_reads
        old = p.snapshot()
        old["version"] = 18
        for field in ("object_reads", "object_rows"):
            del old["state"][field]
        p.restore(old)
        assert not p.object_rows and not p.object_reads
    finally:
        checker.close()
