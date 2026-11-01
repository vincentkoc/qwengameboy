"""Capture is a read-only checked-output consumer, not a display oracle."""

import json
import subprocess
import sys

import pytest

from qwengameboy import core
from qwengameboy.bootproof import validate
from qwengameboy.core_validate import oracle
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.frame_capture import FrameCapture, file_digest
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.reference_play import png
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def circuit():
    c = core.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    return c, emit(c)


def near_vblank(circuit):
    c, w = circuit
    data = bytes([0, 0x76])
    memory = {0xFF40: 0x91, 0xFF47: 0xE4}
    memory.update({0x8000 + 2 * y: 0xAA for y in range(8)})
    memory.update({0x8001 + 2 * y: 0x55 for y in range(8)})
    m = Machine(c, w, data, memory=memory, timing="reads")
    # Disclosed host-only near-VBlank fixture, not an emitted boot/full-frame
    # claim. It makes a source-image/capture mixup observable on the first NOP.
    m.inject(m.host.tick(143 * 456 + 452))
    m.host.last_frame = bytes([3]) * (160 * 144)
    ref = oracle(data, memory=memory, dmg_io=True)
    ref.bus = PhaseBus(data.ljust(32768, b"\0"), dmg_io=True)
    ref.bus.ram[:] = m.host.mirror
    ref.cycles = ref.bus.clock = m.host.cycle
    return m, ref, data


@pytest.mark.parametrize("atomic", [False, True], ids=("fixed-point", "atomic"))
def test_actual_checked_capture_preserves_all_execution_bits_and_soft_limit(
    circuit, tmp_path, atomic
):
    m, ref, data = near_vblank(circuit)
    capture = FrameCapture(tmp_path / "frames", limit=1, provenance={"execution_commit": "fixture"})

    def run(machine, reference, **options):
        if atomic:
            machine.enable_halt_io()
            tape = ForwardTape(machine, atomic=True)
            try:
                return validate(
                    machine,
                    data,
                    20000,
                    reference=reference,
                    stop_at_frame=2,
                    forward_tape=tape,
                    **options,
                )
            finally:
                tape.detach()
        return validate(
            machine, data, 20000, reference=reference, stop_at_frame=2, idle_cache=True, **options
        )

    result = run(m, ref, save_path=tmp_path / "checked.safetensors", frame_capture=capture)
    assert result["stop_reason"] == "completed_frame_target"
    assert m.host.completed_frames == 2 and len(m.host.frame_hashes) == 2
    assert len(capture.frames) == 1 and capture.limit_reached and capture.closed
    first = capture.frames[0]
    assert first["checked_records"] == 1 and first["capture_index"] == 0
    assert first["capture_cycle_bounds"] == [65660, 65664]
    expected = bytes(1 if x % 2 == 0 else 2 for y in range(144) for x in range(160))
    assert (capture.directory / first["image"]).read_bytes() == png(expected)
    document = json.loads((capture.directory / "capture.json").read_text())
    assert document["status"] == "cpu_and_access_checked_frames"
    assert document["independent_pixel_proof"] == "not performed by this capture"
    assert document["source_checkpoint_sha256"] == file_digest(tmp_path / "checked.safetensors")
    assert result["frame_capture"]["manifest_sha256"] == file_digest(
        capture.directory / "capture.json"
    )
    for p in capture.directory.iterdir():
        assert p.stat().st_mode & 0o777 == 0o600
    assert capture.directory.stat().st_mode & 0o777 == 0o700
    plain, plain_ref, _ = near_vblank(circuit)
    baseline = run(plain, plain_ref)
    for key in (
        "trace_sha256",
        "phase_trace_sha256",
        "instructions",
        "t_cycles",
        "actual_forward_tokens",
        "memoized_forward_tokens",
    ):
        assert result[key] == baseline[key]
    assert m.host.snapshot() == plain.host.snapshot()
    assert m.input_trace == plain.input_trace and m.phase_tokens == plain.phase_tokens
    assert m.commits == plain.commits and m.backend.position == plain.backend.position
    assert plain.backend.matches_numeric_state(m.backend.capture_numeric_state())
    with pytest.raises(ValueError, match="owner/lifetime"):
        capture.checked(m, ref)
    with pytest.raises(ValueError, match="already belongs"):
        capture.begin(plain)


def test_failing_reference_never_finalizes_or_captures_new_pixels(circuit, tmp_path):
    m, ref, data = near_vblank(circuit)
    ref.a = 1  # Deliberate independent-register mismatch on the genuine next NOP.
    capture = FrameCapture(tmp_path / "failed")
    with pytest.raises(AssertionError):
        validate(
            m,
            data,
            1,
            reference=ref,
            save_path=tmp_path / "unchecked.safetensors",
            frame_capture=capture,
        )
    assert len(m.host.frame_hashes) == 1 and not capture.frames
    manifest = json.loads((capture.directory / "capture.json").read_text())
    assert manifest["status"] == "unfinalized_capture" and manifest["frames"] == []
    assert not (tmp_path / "unchecked.safetensors").exists()
    assert not list(capture.directory.glob("*.png"))


def test_capture_rejects_unknown_ownership_limits_and_unsaved_runs(circuit, tmp_path):
    for limit in (True, 0, 4097, 1.5):
        with pytest.raises(ValueError, match="capture limit"):
            FrameCapture(tmp_path / "invalid", limit=limit)
    with pytest.raises(ValueError, match="outside"):
        FrameCapture(__file__)
    with pytest.raises(ValueError, match="new private directory"):
        FrameCapture(tmp_path)
    m, ref, data = near_vblank(circuit)
    capture = FrameCapture(tmp_path / "unsaved")
    position = m.backend.position
    with pytest.raises(ValueError, match="saved snapshot"):
        validate(m, data, 1, reference=ref, frame_capture=capture)
    assert m.backend.position == position and not capture.directory.exists()
    capture.begin(m)
    ref.cycles += 4
    with pytest.raises(ValueError, match="checked CPU/access"):
        capture.checked(m, ref)
    ref.cycles -= 4
    with pytest.raises(ValueError, match="owner/lifetime"):
        capture.checked(object(), ref)
    m.host.frame_hashes.extend(["corrupt omitted frame", "corrupt later frame"])
    with pytest.raises(ValueError, match="missed a VBlank"):
        capture.checked(m, ref)
    assert not capture.frames and not list(capture.directory.glob("*.png"))


def test_cli_rejects_capture_without_snapshot_before_loading_inputs(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "qwengameboy.bootproof",
            "--manifest",
            str(tmp_path / "absent.json"),
            "--name",
            "unused",
            "--checkpoint",
            str(tmp_path / "absent.safetensors"),
            "--private-report",
            str(tmp_path / "report.json"),
            "--private-frames",
            str(tmp_path / "frames"),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2 and "--private-frames requires --save-state" in result.stderr
    assert not (tmp_path / "frames").exists() and not (tmp_path / "report.json").exists()
