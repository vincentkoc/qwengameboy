"""Asset-free checks for local lossless review playback, not CPU execution proof."""

import shutil
import subprocess

import pytest

from qwengameboy.clip_export import encode_review_gif, export_clip


def test_native_grays_and_repeated_frames_survive_actual_gif_round_trip():
    if shutil.which("ffmpeg") is None:
        pytest.skip("optional local FFmpeg is not installed")
    pixels = bytes(i % 4 for i in range(23040))
    encoded, result = encode_review_gif([pixels, pixels, bytes(reversed(pixels))])
    assert encoded.startswith(b"GIF89a")
    assert result["frames"] == 3
    assert result["decoded_pixels_matched"] == 3 * 23040
    assert result["review_frames_per_second"] == 10
    assert "neither measured execution speed nor guest cadence" in result["timing_scope"]


@pytest.mark.parametrize("frames", [[], [b""], [bytes([4]) * 23040], [bytes(23040)] * 4097])
def test_invalid_frame_inputs_reject_before_subprocess(frames, monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("invalid inputs reached FFmpeg")

    monkeypatch.setattr(subprocess, "run", unexpected)
    with pytest.raises(ValueError, match="native DMG"):
        encode_review_gif(frames)


def test_decoded_pixel_or_frame_loss_rejects(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        output = b"GIF89a\xa0\0\x90\0" if len(calls) == 1 else bytes(23039)
        return subprocess.CompletedProcess(command, 0, stdout=output)

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(ValueError, match="frame count/order/pixels"):
        encode_review_gif([bytes(23040)])
    assert len(calls) == 2


def test_clip_output_admission_preserves_existing_png(tmp_path):
    png = tmp_path / "compiled.png"
    png.write_bytes(b"existing checked output")
    with pytest.raises(ValueError, match="private GIF"):
        export_clip(None, None, None, None, None, png, commit="test")
    assert png.read_bytes() == b"existing checked output"
