"""Static consistency is a separate, weaker claim than generated PPU replay."""

import ctypes as c
import hashlib

import pytest
from test_palette_priority import cartridge, expected_frame
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.frameproof import run
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.static_frame_check import compare_pixels, render, video_bytes


def video_memory(palette):
    memory = bytearray(65536)
    memory[0xFF40], memory[0xFF47] = 0x93, palette
    memory[0xFF48], memory[0xFF49] = 0xE4, 0xE4
    memory[0x8000:0x8020] = bytes([0xAA, 0] * 8 + [0, 255] * 8)
    memory[0xFE00:0xFEA0] = bytes([36, 48, 1, 128]) + bytes(156)
    return bytes(memory)


@pytest.mark.parametrize("palette", [0xE4, 0], ids=("distinct", "collapsed"))
def test_static_pixels_match_independent_formula_without_guest_execution(sources, palette):  # noqa: F811
    memory, actual = video_memory(palette), expected_frame(palette)
    result = compare_pixels(memory, cartridge(palette), actual, sources)
    assert result["pixel_match"] and result["different_pixels"] == 0
    assert result["cpu_executed"] is False
    assert result["synthetic_oracle_end_cycle"] == 4 * 70224
    assert result["enabled_normal_callbacks"] >= 2
    assert not result["temporal_ppu_proof"] and not result["whole_game_reference_proof"]
    assert result["pixel_sha256"] == hashlib.sha256(actual).hexdigest()
    assert result["video_bytes_sha256"] == hashlib.sha256(video_bytes(memory)).hexdigest()
    # WRAM is not transferred: no hidden DMA or prepared CPU state is needed.
    other = bytearray(memory)
    other[0xC000:0xE000] = bytes([255]) * 8192
    other_pixels, other_result = render(bytes(other), cartridge(palette), sources)
    assert other_pixels == actual
    assert other_result["video_bytes_sha256"] == result["video_bytes_sha256"]


@pytest.mark.parametrize("prior", ("cpu", "ppu", "writes"))
def test_static_oracle_requires_a_fresh_unconnected_context(sources, prior):  # noqa: F811
    probe = SameBoyReference(cartridge(0), sources)
    try:
        if prior == "cpu":
            probe.step()
        elif prior == "ppu":
            assert probe.lib.qgb_sameboy_ppu_begin(probe.context, 8) == 0
        else:
            probe.begin_write_trace()
        before = probe.stats()
        assert (
            probe.lib.qgb_sameboy_static_video(
                probe.context, video_memory(0), (c.c_uint8 * 23040)(), (c.c_uint64 * 4)()
            )
            == -1
        )
        assert probe.stats() == before
    finally:
        probe.close()


def test_invalid_inputs_and_a_wrong_pixel_cannot_pass(sources):  # noqa: F811
    memory, image = video_memory(0), expected_frame(0)
    for invalid in (b"", bytes(65536), bytearray(memory)):
        with pytest.raises(ValueError, match="static video"):
            render(invalid, cartridge(0), sources)
    for invalid in (b"", bytes([4]) * 23040, bytearray(image)):
        with pytest.raises(ValueError, match="actual 160x144"):
            compare_pixels(memory, cartridge(0), invalid, sources)
    with pytest.raises(ValueError, match="differs at 1 pixels"):
        compare_pixels(memory, cartridge(0), bytes([1]) + image[1:], sources)


def test_static_mode_rejects_link_and_lcd_off_and_disables_cpu(sources):  # noqa: F811
    probe, peer = (SameBoyReference(cartridge(0), sources) for _ in range(2))
    try:
        pixels, metadata = (c.c_uint8 * 23040)(), (c.c_uint64 * 4)()
        api = probe.lib.qgb_sameboy_static_video
        assert api(probe.context, bytes(65536), pixels, metadata) == -1
        assert probe.stats()["clock_8mhz"] == 0
        probe.connect(peer)
        assert api(probe.context, video_memory(0), pixels, metadata) == -1
        assert probe.stats()["clock_8mhz"] == 0
        peer.close()
        assert api(probe.context, video_memory(0), pixels, metadata) == 0
        assert bytes(pixels) == expected_frame(0)
        before = probe.stats()
        with pytest.raises(RuntimeError, match="did not advance"):
            probe.step()
        assert api(probe.context, video_memory(0), pixels, metadata) == -1
        assert probe.stats() == before and probe.run_calls == 0
    finally:
        probe.close()
        peer.close()


def test_actual_full_memory_emitted_frame_has_static_independent_pixel_match(sources):  # noqa: F811
    machine, report = run(vector_feedback=True, full_memory=True)
    result = compare_pixels(
        bytes(machine.host.mirror), machine.program, machine.host.last_frame, sources
    )
    assert result["pixel_match"] and result["cpu_executed"] is False
    print({"actual_emitted_frame": report, "static_video_comparison": result})
