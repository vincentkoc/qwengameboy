"""Object-enable changes discard in-flight fetches without inventing pixels."""

import copy

import pytest
from test_object_data_fetch import data_scene
from test_sameboy_reference import sources  # noqa: F401


def test_selected_object_mode2_snapshots_restore_after_previous_line_fetch(sources):  # noqa: F811
    p, checker, _ = data_scene(sources, objects=bytes([16, 7, 1, 0]) + bytes(156))
    try:
        p.tick(70222 + 455)
        assert p.ly == 1 and p.lcd_dot == 0
        for dot in range(81):
            assert p.lcd_dot == dot
            assert not p.sprite_done and not p.object_rows
            saved = p.snapshot()
            p.tick(1)
            expected = p.snapshot()
            p.restore(saved)
            p.tick(1)
            assert p.snapshot() == expected
            checker._advance(p.cycle)
            signals = checker.signals()
            assert p.mirror[0xFF44] == signals["ly"]
            assert p.mirror[0xFF41] & 3 == signals["stat"] & 3
    finally:
        checker.close()


@pytest.mark.parametrize("offset", [-6, -3, -1, 0, 1, 2, 3, 4])
@pytest.mark.parametrize("x,attribute_dot", [(8, 108), (15, 110), (24, 124)])
@pytest.mark.parametrize("disabled_t", [1, 4])
def test_object_abort_pixels_position_and_snapshot_match_independent_ppu(
    sources,  # noqa: F811
    x,
    attribute_dot,
    offset,
    disabled_t,
):
    p, checker, store = data_scene(sources, x)
    try:
        enable = p.cycle
        dot = attribute_dot + offset
        p.tick(70222 + 455 + dot)
        checker._advance(p.cycle)
        store(0xFF40, 0x91)
        saved = p.snapshot()
        follow_t = 350 - dot
        for elapsed in range(follow_t):
            if elapsed == disabled_t:
                store(0xFF40, 0x93)
            assert p.ppu_x == checker.position()["lcd_x"], (dot, elapsed)
            assert p.mirror[0xFF41] & 3 == checker.signals()["stat"] & 3, (dot, elapsed)
            p.tick(1)
            checker._advance(p.cycle)
        expected = p.snapshot()
        p.restore(saved)
        p.tick(disabled_t)
        p.write(0xFF40, 0x93)
        p.tick(follow_t - disabled_t)
        assert p.snapshot() == expected
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert p.last_frame == frames[-1]["pixels"]
    finally:
        checker.close()


@pytest.mark.parametrize("offset", [-4, -1, 0, 1, 2, 3, 4, 7])
@pytest.mark.parametrize(
    "objects",
    [bytes([16, x, 1, 0]) + bytes(156) for x in range(10)] + [
        bytes([16, 16, 1, 0, 16, 16, 0, 32]) + bytes(152),
    ],
)
def test_clipped_and_overlapping_object_aborts_match_independent_fifo(
    sources,  # noqa: F811
    objects,
    offset,
    fine=0,
    disabled_t=4,
):
    p, checker, store = data_scene(sources, objects=objects)
    try:
        store(0xFF43, fine)
        enable = p.cycle
        p.tick(70222 + 455 + 80)
        checker._advance(p.cycle)
        before_fetch = p.snapshot()
        for _ in range(100):
            p.tick(1)
            if p.object_fetches:
                break
        else:
            raise AssertionError("first selected object fetch not reached")
        target = p.object_fetches[0][0] + offset
        p.restore(before_fetch)
        assert target >= p.cycle
        p.tick(target - p.cycle)
        assert p.cycle == target
        checker._advance(p.cycle)
        saved = p.snapshot()
        store(0xFF40, 0x91)
        disabled = p.snapshot()
        p.restore(disabled)
        assert p.snapshot() == disabled
        p.tick(disabled_t)
        checker._advance(p.cycle)
        store(0xFF40, 0x93)
        differences = []
        for elapsed in range(200):
            cx = checker.position()["lcd_x"]
            if p.ppu_x != cx:
                differences.append((elapsed, p.ppu_x, cx))
            p.tick(1)
            checker._advance(p.cycle)
        expected = p.snapshot()
        p.restore(saved)
        p.write(0xFF40, 0x91)
        p.tick(disabled_t)
        p.write(0xFF40, 0x93)
        p.tick(200)
        assert p.snapshot() == expected
        p.tick(enable + 140448 - p.cycle)
        checker._advance(p.cycle)
        frames = [f for f in checker.frames() if f["type"] == 0 and f["lcd_enabled"]]
        assert p.last_frame == frames[-1]["pixels"]
        assert differences == []
    finally:
        checker.close()


@pytest.mark.parametrize("x,fine,count", [
    (8, 0, 2), (15, 0, 2), (16, 0, 2), (24, 0, 3),
    (8, 3, 3), (15, 7, 3), (16, 3, 2), (24, 7, 2),
])
@pytest.mark.parametrize("offset", [3, 4, 5, 6, 7])
@pytest.mark.parametrize("disabled_t", [1, 4])
def test_completed_overlay_gates_only_not_yet_started_same_x_fetches(
    sources, x, fine, count, offset, disabled_t,  # noqa: F811
):
    objects = bytes([16, x, 1, 0, 16, x, 0, 32])
    if count == 3:
        objects += bytes([16, x, 1, 16])
    objects += bytes(160 - len(objects))
    test_clipped_and_overlapping_object_aborts_match_independent_fifo(
        sources, objects, offset, fine, disabled_t
    )


@pytest.mark.parametrize("x,fine", [(8, 0), (16, 3), (24, 7)])
@pytest.mark.parametrize("offset", [9, 10, 11])
@pytest.mark.parametrize("disabled_t", [1, 4])
def test_second_completed_overlay_checks_the_third_fetch_entry(
    sources, x, fine, offset, disabled_t,  # noqa: F811
):
    objects = bytes([16, x, 1, 0, 16, x, 0, 32, 16, x, 1, 16]) + bytes(148)
    test_clipped_and_overlapping_object_aborts_match_independent_fifo(
        sources, objects, offset, fine, disabled_t
    )


@pytest.mark.parametrize("fine", range(1, 8))
@pytest.mark.parametrize("x", [1, 4, 7])
@pytest.mark.parametrize("offset", [-4, -1, 0, 1, 2, 3, 4, 7])
def test_fine_scrolled_clipped_abort_pixels_and_continuation(sources, fine, x, offset):  # noqa: F811
    test_clipped_and_overlapping_object_aborts_match_independent_fifo(
        sources, bytes([16, x, 1, 0]) + bytes(156), offset, fine
    )


def test_clipped_hidden_progress_snapshot_rejects_unknown_future_state(sources):  # noqa: F811
    p, checker, _ = data_scene(sources, objects=bytes([16, 6, 1, 0]) + bytes(156))
    try:
        p.tick(70222 + 455 + 80)
        old = p.snapshot()
        old["version"] = 19
        del old["state"]["ppu_hidden"]
        p.restore(old)
        assert p.ppu_hidden == 0
        p.tick(10)
        assert p.ppu_hidden == 3
        saved = p.snapshot()
        for changes in (
            {"ppu_hidden": -1}, {"ppu_hidden": 9}, {"ppu_hidden": True},
            {"ppu_hidden": None}, {"ppu_x": 1}, {"ly": 144},
            {"dma_timing": "legacy"}, {"lcd_dot": 79},
        ):
            damaged = copy.deepcopy(saved)
            damaged["state"].update(changes)
            with pytest.raises(ValueError, match="clipped object progress"):
                p.restore(damaged)
            assert p.snapshot() == saved
        for version in (19, 20):
            damaged = copy.deepcopy(saved)
            damaged["version"] = version
            del damaged["state"]["ppu_hidden"]
            with pytest.raises(ValueError, match="clipped object progress"):
                p.restore(damaged)
            assert p.snapshot() == saved
        p.write(0xFF40, 0x13)
        assert p.ppu_hidden == 0
        old = p.snapshot()
        old["version"] = 19
        del old["state"]["ppu_hidden"]
        p.restore(old)
        assert p.snapshot()["version"] >= 20 and p.ppu_hidden == 0
    finally:
        checker.close()
