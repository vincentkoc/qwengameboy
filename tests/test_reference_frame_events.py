"""Independent reference event identity across LCD-off synthetic callbacks."""

import copy
import hashlib
from pathlib import Path

import pytest
from test_reference_play import original_cartridge

from qwengameboy.bootproof import post_firmware
from qwengameboy.cartridge_oracle import CartridgeOracle
from qwengameboy.player import Action
from qwengameboy.reference_play import ReferencePlay


def power_cycle_cartridge():
    data = bytearray(original_cartridge())
    # LCD off, busy BC loop > three display intervals, then original stripes.
    # No HALT shortcuts or external RAM/state preparation drives this sequence.
    delay = bytes([0x01, 0, 0x20, 0x0B, 0x78, 0xB1, 0x20, 0xFB])
    code = data[:14] + delay + data[14:36]
    loop = len(code)
    code += bytes([0xC3, loop, 0])
    data[: len(code)] = code
    return bytes(data)


def test_observation_preserves_every_raw_cpu_memory_timing_counter_and_pixel():
    data = power_cycle_cartridge()
    plain = CartridgeOracle(data, post_firmware()[1])
    observed = CartridgeOracle(data, post_firmware()[1], observe_frames=True)
    try:
        before = observed.initial_state()
        assert observed.frame_events() == {"on_vblanks": 0, "off_ticks": 0}
        assert observed.initial_state() == before
        for i in range(9):
            assert plain.frame() == observed.frame()
            assert plain.initial_state() == observed.initial_state()
            assert plain.clock() == observed.clock()
            assert sum(observed.frame_events().values()) == i + 1
        assert observed.frame_events() == {"on_vblanks": 6, "off_ticks": 3}
        hashes = observed.frame_observation
        header = Path(__file__).parent / "oracles/peanut_gb.h"
        assert hashes["original_header_sha256"] == hashlib.sha256(header.read_bytes()).hexdigest()
        assert hashes["original_header_sha256"] != hashes["instrumented_header_sha256"]
        assert hashes["hook_sites"] == 2
    finally:
        plain.close()
        observed.close()


def test_visible_boundary_matches_independent_raw_callbacks_without_pixel_search():
    data = power_cycle_cartridge()
    raw = CartridgeOracle(data, post_firmware()[1], observe_frames=True)
    visible = CartridgeOracle(data, post_firmware()[1], observe_frames=True)
    try:
        totals = {"instructions": 0, "t_cycles": 0}
        callbacks = 0
        while raw.frame_events()["on_vblanks"] == 0:
            pixels, stats = raw.frame()
            callbacks += 1
            for key in totals:
                totals[key] += stats[key]
        actual_pixels, stats = visible.visible_vblank()
        assert stats == dict(totals, raw_callbacks=callbacks, on_vblanks=1, off_ticks=3)
        assert actual_pixels == pixels  # First LCD-on frame is blank in pinned C.
        assert raw.initial_state() == visible.initial_state()
        assert raw.clock() == visible.clock()
        for _ in range(3):
            expected, raw_stats = raw.frame()
            actual, stats = visible.visible_vblank()
            assert actual == expected and len(set(actual)) == 2
            assert stats == dict(raw_stats, raw_callbacks=1, on_vblanks=1, off_ticks=0)
            assert raw.initial_state() == visible.initial_state()
    finally:
        raw.close()
        visible.close()


def test_observed_recipe_replays_original_raw_counts_and_separate_visible_continuation():
    data = power_cycle_cartridge()
    plain = ReferencePlay(data, None, None)
    try:
        plain.apply(Action.parse('{"buttons":[],"frames":5}'))
        record = copy.deepcopy(plain.record)
        state, pixels = plain.probe.initial_state(), plain.pixels
    finally:
        plain.close()
    replay = ReferencePlay.replay(data, record, observe_frames=True)
    try:
        assert replay.record == record and replay.summary() == record["summary"]
        assert replay.pixels == pixels and replay.probe.initial_state() == state
        assert replay.probe.frame_events() == {"on_vblanks": 2, "off_ticks": 3}
        stats = replay.execute_visible(Action.parse('{"buttons":[],"frames":2}'))
        assert stats["on_vblanks"] == 2 and stats["off_ticks"] == 0
        assert replay.frames == 7 and replay.record == record
    finally:
        replay.close()


def test_visible_boundary_guards_and_bounded_lcd_off_wait():
    data = power_cycle_cartridge()
    plain = CartridgeOracle(data, post_firmware()[1])
    observed = CartridgeOracle(data, post_firmware()[1], observe_frames=True)
    try:
        with pytest.raises(ValueError, match="open frame-observed"):
            plain.visible_vblank()
        for invalid in (True, -1, 256, "A"):
            with pytest.raises(ValueError, match="byte"):
                observed.visible_vblank(invalid)
        for invalid in (True, 0, 1201, 1.5):
            with pytest.raises(ValueError, match="limit"):
                observed.visible_vblank(raw_callback_limit=invalid)
        with pytest.raises(RuntimeError, match="VBlank error -3"):
            observed.visible_vblank(raw_callback_limit=1)
        assert observed.frame_events() == {"on_vblanks": 0, "off_ticks": 1}
        observed.close()
        with pytest.raises(ValueError, match="open frame-observed"):
            observed.frame_events()
    finally:
        plain.close()
        observed.close()


def test_unknown_c_event_sites_fail_closed_and_do_not_modify_selected_sources(tmp_path):
    root = Path(__file__).parent / "oracles"
    for name in ("peanut_gb.h", "peanut_cartridge.c", "peanut_prepare.c"):
        content = (root / name).read_bytes()
        if name.endswith(".h"):
            content = content.replace(b"gb->gb_frame = true;", b"gb->gb_frame = 1;", 1)
        (tmp_path / name).write_bytes(content)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(ValueError, match="two known C event sites"):
        CartridgeOracle(
            original_cartridge(), post_firmware()[1], source_dir=tmp_path, observe_frames=True
        )
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before
