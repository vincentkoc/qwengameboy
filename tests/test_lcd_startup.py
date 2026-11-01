"""Opt-in DMG first-frame output; ordinary PPU clocks and bus events continue."""

import copy
import hashlib
from types import SimpleNamespace

import pytest
from test_reference_play import original_cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import new_reference, post_firmware, validate
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.peripherals import Peripherals
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def screen(profile="dmg"):
    p = Peripherals(lcd_startup=profile)
    p.write(0xFF47, 0xE4)
    for y in range(8):
        p.write(0x8000 + y * 2, 0xAA)
        p.write(0x8001 + y * 2, 0x55)
    p.write(0xFF40, 0x91)
    return p


def test_first_on_frame_is_blank_with_equal_ppu_bus_events_and_second_frame():
    actual, legacy = screen(), screen("legacy")
    expected = bytes(1 if x % 2 == 0 else 2 for _ in range(144) for x in range(160))
    for p in (actual, legacy):
        p.tick(65664)
        assert p.frame_pixels == expected and p.ly == 144 and p.mirror[0xFF0F] & 1
        assert not p.startup_blank
    assert actual.last_frame == bytes(23040) and legacy.last_frame == expected
    assert actual.events == legacy.events
    for p in (actual, legacy):
        p.tick(70224)
        assert p.last_frame == expected
        assert p.frame_cycles == [70224]
    assert actual.events == legacy.events
    assert actual.render() == legacy.render() == expected  # static diagnostic, not LCD output


def test_pending_blank_replays_and_disable_restarts_without_losing_ppu_work():
    p = screen()
    p.tick(150)
    assert p.startup_blank and any(p.frame_pixels)
    p.write(0xFF40, 0x91)
    assert p.startup_blank
    saved = p.snapshot()
    p.tick(70074)
    expected = p.snapshot()
    p.restore(saved)
    p.tick(70074)
    assert p.snapshot() == expected
    p.write(0xFF40, 0x91)
    assert not p.startup_blank
    p.write(0xFF40, 0x11)
    assert not p.startup_blank
    p.write(0xFF40, 0x91)
    assert p.startup_blank
    p.tick(65664)
    assert p.last_frame == bytes(23040) and not p.startup_blank


def test_snapshot_profile_and_latch_admission_happens_before_mutation():
    p = screen()
    before = p.snapshot()
    for changes in (
        {"lcd_startup": "unknown"},
        {"startup_blank": 1},
        {"lcd_startup": "legacy"},
        {"ly": 144},
        {"mirror": bytearray(65536)},
    ):
        bad = copy.deepcopy(before)
        bad["state"].update(changes)
        with pytest.raises(ValueError, match="LCD startup"):
            p.restore(bad)
        assert p.snapshot() == before
    for name in ("lcd_startup", "startup_blank"):
        bad = copy.deepcopy(before)
        del bad["state"][name]
        with pytest.raises(ValueError, match="LCD startup"):
            p.restore(bad)
    old = screen("legacy").snapshot()
    old["version"] = 12
    for name in ("lcd_startup", "startup_blank"):
        del old["state"][name]
    p.restore(old)
    assert p.lcd_startup == "legacy" and not p.startup_blank and p.snapshot()["version"] == 18
    bad = copy.deepcopy(before)
    bad["version"] = 12
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(bad)


def test_profile_requires_reset_entry_with_generated_write_phases():
    compiled = SimpleNamespace(tables={"timed_reads": True, "timed_writes": True})
    for options in (
        {"lcd_startup": "unknown"},
        {"lcd_startup": "dmg", "host_start": {}},
        {"lcd_startup": "dmg", "ram_image": bytes(65536)},
    ):
        with pytest.raises(ValueError, match="LCD startup"):
            Machine(compiled, None, b"", timing="reads", **options)
    compiled.tables["timed_writes"] = False
    with pytest.raises(ValueError, match="LCD startup"):
        Machine(compiled, None, b"", timing="reads", lcd_startup="dmg")


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_first_and_second_frames_match_independent_startup_and_disk_replay(
    sources,  # noqa: F811
    tmp_path,
    bus_start,
):
    data = bytearray(original_cartridge())
    data[36:39] = b"\x76\x18\xfd"  # Ordinary HALT after all original stripe writes.
    data = bytes(data)
    expected = bytes(1 if x % 2 == 0 else 2 for _ in range(144) for x in range(160))
    independent = SameBoyReference(data, sources)
    try:
        reference_frames = []
        for _ in range(6):
            assert independent.frame()["frame_callback_complete"]
            event = independent.frame_events()
            if event["last_type"] == "normal":
                reference_frames.append((event, independent.pixels()))
            if len(reference_frames) == 2:
                break
        assert len(reference_frames) == 2
        assert reference_frames[0][0]["last_startup_pending"]
        assert not reference_frames[1][0]["last_startup_pending"]
        assert [pixels for _, pixels in reference_frames] == [bytes(23040), expected]
        assert independent.memory()[0xA000] == 42
    finally:
        independent.close()
    compiled = core.compile_core(
        core.DEFAULT_PAGES + ((0xA000, "eram0"),),
        rom_size=len(data),
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    weights = emit(compiled)
    initial, memory = post_firmware()
    expected_numeric = None
    reports = []
    pending = tmp_path / "pending.safetensors"
    for profile in ("legacy", "dmg"):
        m = Machine(compiled, weights, data, initial, memory, timing="reads", lcd_startup=profile)
        ref = new_reference(m, data)
        m.enable_halt_io()
        capture = FrameCapture(tmp_path / profile)

        def progress(n, elapsed, profile=profile, m=m, ref=ref):
            if profile == "dmg" and m.host.startup_blank and ref.halted and not pending.exists():
                save_validated(m, ref, data, pending)

        tape = ForwardTape(m, atomic=True)
        try:
            result = validate(
                m,
                data,
                40000,
                reference=ref,
                forward_tape=tape,
                stop_at_frame=2,
                frame_capture=capture,
                save_path=tmp_path / (profile + ".safetensors"),
                progress=progress,
            )
        finally:
            tape.detach()
        assert result["stop_reason"] == "completed_frame_target"
        assert len(capture.frames) == 2
        assert m.host.frame_hashes == [
            hashlib.sha256(p).hexdigest()
            for p in ([expected, expected] if profile == "legacy" else [bytes(23040), expected])
        ]
        assert m.host.frame_cycles[1] - m.host.frame_cycles[0] == 70224
        assert m.host.last_frame == expected and m.host.mirror[0xA000] == ref.bus.eram[0] == 42
        if expected_numeric is None:
            expected_numeric = m.backend.snapshot()
            expected_inputs = list(m.input_trace)
            expected_trace = result["trace_sha256"], result["phase_trace_sha256"]
        else:
            assert same_state(expected_numeric, m.backend)
            assert m.backend.position == expected_numeric["position"]
            assert list(m.input_trace) == expected_inputs
            assert (result["trace_sha256"], result["phase_trace_sha256"]) == expected_trace
        reports.append(result)
    assert (
        pending.exists()
        and checkpoint.load_snapshot(pending)["machine"]["host"]["state"]["startup_blank"]
    )
    final_numeric, final_host = m.backend.snapshot(), m.host.snapshot()
    replay = Machine(compiled, weights, data, initial, memory, timing="reads")
    ref = restore_validated(replay, data, pending)
    assert replay.host.lcd_startup == "dmg" and replay.host.startup_blank
    tape = ForwardTape(replay, atomic=True)
    try:
        result = validate(replay, data, 40000, reference=ref, forward_tape=tape, stop_at_frame=2)
    finally:
        tape.detach()
    assert same_state(final_numeric, replay.backend) and replay.host.snapshot() == final_host
    assert replay.backend.position == final_numeric["position"]
    assert list(replay.input_trace) == expected_inputs
    assert (result["trace_sha256"], result["phase_trace_sha256"]) == expected_trace
    keys = (
        "instructions",
        "t_cycles",
        "completed_frames",
        "execution_seconds",
        "save_seconds",
        "actual_forward_tokens",
        "memoized_forward_tokens",
        "trace_sha256",
        "phase_trace_sha256",
    )
    print(
        {
            "bus_start": bus_start,
            "profiles": [{k: r[k] for k in keys if k in r} for r in reports],
            "pending_replay": {k: result[k] for k in keys if k in result},
        }
    )
