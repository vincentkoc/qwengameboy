"""Original fast JOYP switches: emitted reads, independent clocks and pending disk state."""

import copy
from types import SimpleNamespace

import pytest
from test_sameboy_reference import sources  # noqa: F401
from test_sameboy_session import bank  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import capture, create, new_reference
from qwengameboy.peripherals import Peripherals
from qwengameboy.player import Action
from qwengameboy.sameboy_ppu import generated_writes
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sameboy_session import SameBoySession, ideal_buttons


def cartridge(old, new, delay, restart=None):
    data = bytearray(32768)
    data[0x100:0x103] = bytes.fromhex("c35001")
    data[0x147], data[0x149] = 0x13, 3
    code = bytes.fromhex("f3 af e040") + bytes([0x3E, old, 0xE0, 0]) + bytes(128)
    code += bytes([0xAF, 0xE0, 0x0F, 0x3E, new, 0x0E, 0, 0xE2])
    if restart is not None:
        code += bytes([0x3E, restart, 0xE2])
    code += bytes(delay) + bytes.fromhex("f2 ea00c0")
    code += bytes.fromhex("f2 ea01c0 f2 ea02c0 f2 ea03c0 00")
    end = 0x150 + len(code)
    data[0x150:end] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), end


def prepare(probe, data):
    for n in range(150):
        probe.step()
        if probe.cpu_state()["pc"] == 0x1D8:
            return capture(probe, data, {"original_joypad_settle_instructions": n + 1})
    pytest.fail("original guest failed to settle its input row")


@pytest.mark.parametrize(
    "old,new,mask,restart",
    [
        (0, 0x10, 1, None),
        (0x20, 0x10, 1, None),
        (0, 0x20, 16, None),
        (0x10, 0x20, 16, None),
        (0x10, 0x30, 16, None),
        (0x30, 0x20, 1, None),
        (0x20, 0x10, 1, 0),
        (0x20, 0x10, 1, 0x20),
        (0x20, 0x10, 1, 0x30),
        (0, 0x10, 1, 0),
        (0, 0x30, 16, 0x10),
        (0x20, 0x30, 1, 0x20),
    ],
)
@pytest.mark.parametrize("delay", range(7))
def test_actual_row_switch(sources, bank, old, new, mask, delay, restart, tmp_path):  # noqa: F811
    data, end = cartridge(old, new, delay, restart)
    probe = SameBoyReference(data, sources)
    tapes = []
    try:
        ideal_buttons(probe)
        probe.begin_write_trace(capacity=64)
        source = prepare(probe, data)
        machine = create(*bank, data, source, joypad_timing="dmg")
        ref = new_reference(machine, data, source)
        tapes.append(native_tape(machine, atomic=True))
        session = SameBoySession(
            machine, ref, probe, source["reference_clock"]["clock_8mhz"], forward_tape=tapes[0]
        )
        button = "RIGHT" if mask == 1 else "A"
        session.begin_action(Action.parse('{"buttons":["' + button + '"],"frames":1}'))
        peer = peer_ref = None
        pending = None
        for _ in range(32):
            session.step()
            if peer is None and machine.host.joypad_until:
                pending = tmp_path / "row-settling.safetensors"
                save_validated(machine, ref, data, pending)
                peer = create(*bank, data, source, joypad_timing="dmg")
                peer_ref = restore_validated(peer, data, pending)
                tapes.append(native_tape(peer, atomic=True))
            if ref.pc == end:
                break
        else:
            pytest.fail("original input read guest exceeded its CPU budget")
        assert machine.host.joypad_until == 0
        if pending is not None:
            # Separate scalar/access checking from the saved physical interval;
            # C has already checked the original stream at every exact clock.
            from qwengameboy.core_validate import compare

            while len(peer.commits) < len(machine.commits):
                offset, cycle = len(peer.input_trace), peer.host.cycle
                fields, _ = tapes[1].step()
                peer_ref.bus.begin(peer.input_trace[offset:], cycle)
                compare(peer.commits[-1], peer_ref)
                peer_ref.bus.finish(fields[k.CYCLES])
            assert same_state(machine.backend.snapshot(), peer.backend)
            assert machine.backend.position == peer.backend.position
            assert machine.host.snapshot() == peer.host.snapshot()
            assert machine.commits == peer.commits and machine.phase_tokens == peer.phase_tokens
            assert machine.input_trace == peer.input_trace
        raw = probe.ram_image()
        assert machine.host.mirror[0xC000:0xC004] == raw[0xC000:0xC004]
        origin = source["reference_clock"]["clock_8mhz"]
        actual_writes = [
            (cycle * 2, value)
            for cycle, address, value in generated_writes(machine.phase_tokens, machine.host.cycle)
            if address == 0xFF00
        ]
        observed_writes = [
            (edge["clock_8mhz"] - origin, edge["value"])
            for edge in probe.write_trace()
            if edge["address"] == 0xFF00 and edge["clock_8mhz"] >= origin
        ]
        assert actual_writes == observed_writes
    finally:
        for tape in tapes:
            tape.detach()
        probe.close()


def test_legacy_fast_read_is_a_strict_negative(sources, bank):  # noqa: F811
    data, _ = cartridge(0x10, 0x20, 0)
    probe = SameBoyReference(data, sources)
    try:
        ideal_buttons(probe)
        source = prepare(probe, data)
        machine = create(*bank, data, source)
        ref = new_reference(machine, data, source)
        origin = source["reference_clock"]["clock_8mhz"]
        session = SameBoySession(machine, ref, probe, origin)
        session.begin_action(Action.parse('{"buttons":["A"],"frames":1}'))
        for _ in range(16):
            try:
                session.step()
            except AssertionError as error:
                assert "'af': (61312, 61056)" in str(error)
                assert probe.stats()["clock_8mhz"] - origin == machine.host.cycle * 2
                break
        else:
            pytest.fail("instantaneous legacy row unexpectedly matched the fast read")
    finally:
        probe.close()


def test_pending_row_snapshot_admission_and_legacy_defaults():
    host = Peripherals(dmg_io=True, joypad_timing="dmg")
    host.mirror[0xFF00] = 0xDF
    host.initialize_io()
    host.joypad(16)
    host.write(0xFF00, 0x20)
    original = host.snapshot()
    assert host.joypad_until == 12
    for name, value in (
        ("joypad_until", 25),
        ("joypad_select", 0x30),
        ("joypad_requested", 0x10),
        ("joypad_timing", "legacy"),
    ):
        bad = copy.deepcopy(original)
        bad["state"][name] = value
        with pytest.raises(ValueError, match="joypad"):
            host.restore(bad)
        assert host.snapshot() == original
    old = Peripherals().snapshot()
    old["version"] = 21
    for name in ("joypad_timing", "joypad_select", "joypad_requested", "joypad_until"):
        old["state"].pop(name)
    host.restore(old)
    assert host.joypad_timing == "legacy" and host.joypad_until == 0


def test_dmg_profile_requires_timed_writes_and_a_reset_entry():
    tables = {"timed_writes": True, "dmg_io": True}
    for changed, profile in (
        ({}, {"joypad_timing": "unknown"}),
        ({}, {"timing": "boundary"}),
        ({"timed_writes": False}, {}),
        ({"dmg_io": False}, {}),
        ({}, {"ram_image": bytes(65536)}),
    ):
        with pytest.raises(ValueError, match="DMG joypad timing"):
            Machine(
                SimpleNamespace(tables=tables | changed),
                None,
                b"",
                **({"timing": "reads", "joypad_timing": "dmg"} | profile),
            )
