"""Original button-polling guest, precise IRQ admission and disk continuation."""

import json

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import capture, create, new_reference
from qwengameboy.player import Action
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sameboy_session import SameBoySession, ideal_buttons
from qwengameboy.sparse_weights import emit


def cartridge():
    data = bytearray(32768)
    data[0x100:0x103] = bytes.fromhex("c35001")
    # Real joypad reads after VBlank IRQs, with sufficient JOYP settling time.
    # Also settle the reset entry's JOYP switching pipeline before capture.
    code = (
        bytes.fromhex("f3 af e040")
        + bytes(128)
        + bytes.fromhex(
            "af e00f 3180c0 3e01 e0ff 3e91 e040 fb 00 76 3e20 e000 00 00 f000 e60f ea00c0 18f0"
        )
    )
    data[0x150 : 0x150 + len(code)] = code
    data[0x40] = 0xD9
    data[0x147], data[0x149] = 0x13, 3
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def prepare(probe, data):
    for n in range(150):
        probe.step()
        if probe.cpu_state()["pc"] == 0x1D4:
            return capture(probe, data, {"original_homebrew_instructions": n + 1})
    pytest.fail("guest did not settle its declared LCD-off entry")


@pytest.fixture(scope="module")
def bank():
    compiled = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"),),
        rom_size=32768,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
        split_bus=True,
        feedback=True,
        phase_feedback=True,
        lcd_power_edges=True,
        dmg_palette_edges=True,
    )
    return compiled, compact(emit(compiled))


def action(buttons, frames):
    return Action.parse(json.dumps({"buttons": buttons, "frames": frames}))


@pytest.mark.parametrize("joypad_timing", ["legacy", "dmg"])
def test_actual_buttons_pending_irq_guard_and_resume(
    sources,  # noqa: F811
    bank,
    tmp_path,
    joypad_timing,
):
    data = cartridge()
    probes = [SameBoyReference(data, sources) for _ in range(2)]
    tapes = []
    try:
        for probe in probes:
            before = probe.cpu_state(), probe.stats(), probe.ram_image()
            ideal_buttons(probe)
            assert (probe.cpu_state(), probe.stats(), probe.ram_image()) == before
        source = prepare(probes[0], data)
        assert prepare(probes[1], data) == source
        machine = create(*bank, data, source, joypad_timing=joypad_timing)
        machine.enable_halt_io()
        ref = new_reference(machine, data, source)
        tapes.append(native_tape(machine, atomic=True))
        origin = source["reference_clock"]["clock_8mhz"]
        session = SameBoySession(machine, ref, probes[0], origin, forward_tape=tapes[0])
        session.begin_action(action(["RIGHT"], 2))
        with pytest.raises(ValueError, match="checked instruction"):
            session.pending_action()
        for _ in range(64):
            session.step()
        with pytest.raises(ValueError, match="pending action"):
            session.begin_action(action([], 1))
        saved_action = session.pending_action()
        saved = tmp_path / "pending.safetensors"
        save_validated(machine, ref, data, saved)

        # Independent replay reconstructs C at the exact saved clock. No C
        # register/RAM/clock values are imported into the compiled instance.
        probes[1].buttons(1)
        for _ in range(session.checker.run_calls):
            probes[1].step()
        peer = create(*bank, data, source, joypad_timing=joypad_timing)
        peer_ref = restore_validated(peer, data, saved)
        tapes.append(native_tape(peer, atomic=True))
        other = SameBoySession(peer, peer_ref, probes[1], origin, forward_tape=tapes[1])
        inputs, position = len(peer.input_trace), peer.backend.position
        other.resume_action(saved_action)
        assert len(peer.input_trace) == inputs and peer.backend.position == position
        assert not other.button_edges  # Restoring must not inject another edge.

        guarded = 0
        for _ in range(40000):
            for run in (session, other):
                if run.action is None:
                    continue
                _, complete = run.step()
                if not complete:
                    before = run.current_binding(), run.probe.stats(), run.probe.run_calls
                    for mutation in (
                        lambda run=run: run.begin_action(action([], 1)),
                        run.pending_action,
                    ):
                        with pytest.raises(ValueError, match="group is incomplete"):
                            mutation()
                    assert (run.current_binding(), run.probe.stats(), run.probe.run_calls) == before
                    guarded += 1
            if session.action is None and other.action is None:
                break
        else:
            pytest.fail("button guest did not finish the pending two-frame action")
        assert guarded >= 2
        assert session.completed_actions == other.completed_actions
        assert machine.host.mirror[0xC000] == peer.host.mirror[0xC000] == 14
        assert machine.host.completed_frames == 2
        for run in (session, other):
            run.begin_action(action([], 1))
        for _ in range(20000):
            for run in (session, other):
                if run.action is not None:
                    run.step()
            if session.action is None and other.action is None:
                break
        else:
            pytest.fail("button guest did not finish release")
        assert machine.host.mirror[0xC000] == peer.host.mirror[0xC000] == 15
        assert machine.host.completed_frames == 3
        assert session.pending_action() is other.pending_action() is None
        assert all(frame["all_pixels_equal"] for frame in session.frames + other.frames)
        assert len(session.frames) == len(other.frames) == 3
        assert machine.host.snapshot() == peer.host.snapshot()
        assert machine.commits == peer.commits
        assert machine.phase_tokens == peer.phase_tokens
        assert machine.input_trace == peer.input_trace
        assert machine.backend.position == peer.backend.position
        assert same_state(machine.backend.snapshot(), peer.backend)
        assert session.button_edges[-1]["mask"] == 0
        assert session.checker.checked_records == len(machine.commits)
        assert other.start_records + other.checker.checked_records == len(peer.commits)
        print({"actual_records_per_stream": len(machine.commits), "checked_frames_each": 3})
    finally:
        for tape in tapes:
            tape.detach()
        for probe in probes:
            probe.close()


def test_failed_clock_check_cannot_continue(sources, bank):  # noqa: F811
    data = cartridge()
    probe = SameBoyReference(data, sources)
    try:
        source = prepare(probe, data)
        machine = create(*bank, data, source)
        ref = new_reference(machine, data, source)
        session = SameBoySession(machine, ref, probe, source["reference_clock"]["clock_8mhz"])
        probe.step()  # A deliberately advanced oracle is never clock-fitted.
        with pytest.raises(AssertionError, match="skipped a CPU or clock boundary"):
            session.step()
        before = session.current_binding(), probe.stats(), probe.run_calls
        with pytest.raises(ValueError, match="failed validation"):
            session.step()
        assert (session.current_binding(), probe.stats(), probe.run_calls) == before
    finally:
        probe.close()


def test_default_mechanical_bounce_is_not_normalized(sources, bank):  # noqa: F811
    data = cartridge()
    probe = SameBoyReference(data, sources)
    try:
        source = prepare(probe, data)
        machine = create(*bank, data, source)
        ref = new_reference(machine, data, source)
        origin = source["reference_clock"]["clock_8mhz"]
        session = SameBoySession(machine, ref, probe, origin)
        session.begin_action(action(["RIGHT"], 2))
        for _ in range(64):
            try:
                session.step()
            except AssertionError as error:
                # Mechanical bounce raises another falling-edge IRQ after the
                # guest clears IF. The ideal digital host supplies no bounce.
                assert "{'if': (0, 16)}" in str(error)
                assert probe.stats()["clock_8mhz"] - origin == machine.host.cycle * 2
                assert session.failed and not session.completed_actions
                break
        else:
            pytest.fail("default bouncing oracle unexpectedly matched ideal input")
    finally:
        probe.close()
