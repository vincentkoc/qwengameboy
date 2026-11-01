"""Generated power-reset captures versus an independent CPU-disabled PPU."""

import copy
import json
import shutil

import pytest
from test_frame_power_epoch import redraw_cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import validate
from qwengameboy.capture_check import CaptureCheck
from qwengameboy.clip_export import export_clip
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.frame_compare import compare_frame
from qwengameboy.player import Action
from qwengameboy.ppu_capture_compare import admit_comparison, compare_captures
from qwengameboy.prepared import create
from qwengameboy.reference_play import ReferencePlay
from qwengameboy.sparse_weights import emit


def check_export_bundle(data, source_path, checked_path, manifest, result, oracle_sources):
    """Reuse a completed actual guest for receipt rejection and real GIF checks."""
    source, checked = (checkpoint.load_snapshot(p) for p in (source_path, checked_path))
    proof = compare_captures(source_path, checked_path, manifest, oracle_sources)
    capture = CaptureCheck(manifest, checked_path, checked)
    admit_comparison(proof, source_path, checked_path, source, checked, capture)
    for mutation in (
        lambda d: d["binding"].__setitem__("checked_checkpoint_sha256", "0" * 64),
        lambda d: d["binding"]["report_binding"].__setitem__("instructions", 0),
        lambda d: d.__setitem__("sameboy_revision", "0" * 40),
        lambda d: d["ppu_replay"].__setitem__("cpu_executed", True),
        lambda d: d["ppu_replay"].__setitem__("generated_write_sha256", "0" * 64),
        lambda d: d["ppu_replay"].__setitem__("prepared_memory_sha256", "0" * 64),
        lambda d: d["reference_pixel_sha256_by_capture"].clear(),
        lambda d: d["captured_frames"].__setitem__("frames_compared", 0),
        lambda d: d["captured_frames"].__setitem__("pixel_match", 1),
        lambda d: d["host_alignment"].__setitem__("last_capture_cycle", 0),
    ):
        changed = copy.deepcopy(proof)
        mutation(changed)
        with pytest.raises(ValueError, match="PPU comparison"):
            admit_comparison(changed, source_path, checked_path, source, checked, capture)
    if shutil.which("ffmpeg") is None:
        return proof
    play = ReferencePlay.replay(data, source["recipe"], observe_frames=True)
    try:
        final = compare_frame(
            data, source, checked, play, transitions=((0xC001, 99, 42),), visible_vblanks=True
        )
    finally:
        play.close()
    parent = checked_path.parent
    report_path, comparison_path, ppu_path = (
        parent / name for name in ("report.json", "final-c.json", "ppu.json")
    )
    for path, document in (
        (report_path, dict(result, succeeded=True)), (comparison_path, final), (ppu_path, proof)
    ):
        path.write_text(json.dumps(document))
    clip = parent / "compiled.gif"
    exported = export_clip(
        source_path, checked_path, report_path, comparison_path, manifest, clip,
        commit="test-independent-ppu", ppu_comparison_path=ppu_path,
    )
    assert exported["per_frame_reference"]["cpu_executed"] is False
    assert exported["codec"]["frames"] == len(capture.pixels)
    assert exported["codec"]["decoded_pixels_matched"] == 23040 * len(capture.pixels)
    original_clip = clip.read_bytes()
    final["markers_match"] = False
    comparison_path.write_text(json.dumps(final))
    with pytest.raises(ValueError, match="proof provenance"):
        export_clip(
            source_path, checked_path, report_path, comparison_path, manifest, clip,
            commit="test-independent-ppu", ppu_comparison_path=ppu_path,
        )
    assert clip.read_bytes() == original_clip
    return proof


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_prepared_power_reset_captures_match_independent_ppu(
    sources, tmp_path, bus_start  # noqa: F811
):
    data = redraw_cartridge()
    play = ReferencePlay(data, None, None)
    try:
        play.apply(Action.parse('{"buttons":[],"frames":3}'))
        source_path = tmp_path / "source.safetensors"
        play.export_start(source_path)
    finally:
        play.close()
    source = checkpoint.load_snapshot(source_path)
    compiled = core.compile_core(
        pages=tuple((a, "ram") for a in (0x8000, 0xC000, 0xFE00, 0xFE80, 0xFF00, 0xFF80))
        + tuple((0xA000, f"eram{i}") for i in range(4)),
        rom_size=len(data), mapper="mbc3", compact_address_gates=True,
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True,
        dmg_io=True, bus_start=bus_start,
    )
    machine, reference = create(compiled, emit(compiled), data, source)
    machine.enable_halt_io()

    def run(**kwargs):
        tape = ForwardTape(machine, atomic=True)
        try:
            return validate(machine, data, 180000, reference=reference, forward_tape=tape, **kwargs)
        finally:
            tape.detach()

    prefix = run(stop_on_lcd_off=True)
    assert prefix["stop_reason"] == "guest_lcd_disabled"
    declaration = machine.configure_lcd_while_off(timing="dmg", startup="dmg")
    capture = FrameCapture(tmp_path / "frames", provenance={"inactive_lcd_configuration": declaration})
    checked_path = tmp_path / "checked.safetensors"
    result = run(stop_at_frame=8, frame_capture=capture, save_path=checked_path)
    assert result["stop_reason"] == "completed_frame_target"
    proof = check_export_bundle(
        data, source_path, checked_path, capture.directory / "capture.json", result, sources
    )
    frames = proof["captured_frames"]
    assert frames["pixel_match"] and frames["frames_compared"] == frames["frames"] >= 2
    assert proof["ppu_replay"]["cpu_executed"] is False
    assert proof["host_alignment"]["lcd_timing"] == "dmg"
    assert capture.frames[0]["pixel_sha256"] != capture.frames[-1]["pixel_sha256"]
    assert len(set(machine.host.last_frame)) == 2
    expected = bytes(2 if x % 2 == 0 else 1 for _ in range(144) for x in range(160))
    assert bytes(machine.host.last_frame) == expected
    # Admission and callback alignment cannot be waived by matching final pixels.
    manifest = capture.directory / "capture.json"
    original = manifest.read_text()
    changed = json.loads(original)
    changed["frames"][0]["capture_cycle_bounds"] = [0, 1]
    manifest.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="capture interval|history/index"):
        compare_captures(source_path, checked_path, manifest, sources)
    manifest.write_text(original)
    changed = copy.deepcopy(source)
    changed["recipe"]["rom_sha256"] = "0" * 64
    checkpoint.save_snapshot(changed, source_path)
    with pytest.raises(ValueError, match="prepared memory"):
        compare_captures(source_path, checked_path, manifest, sources)
    print(json.dumps({
        "execution": {k: result[k] for k in ("instructions", "t_cycles", "execution_seconds")},
        "captures": frames, "alignment": proof["host_alignment"],
    }))
