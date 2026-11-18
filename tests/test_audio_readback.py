"""DMG sound-register read-back: host table, snapshot admission and strict emitted checks."""

import copy
from types import SimpleNamespace

import pytest
from test_sameboy_reference import sources  # noqa: F401
from test_sameboy_session import bank  # noqa: F401

from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.machine import Machine
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import capture, create, new_reference
from qwengameboy.peripherals import AUDIO_READBACK, Peripherals
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sameboy_session import SameBoySession, ideal_buttons

REGISTERS = [address for address in AUDIO_READBACK if address != 0xFF26]


def test_readback_table_power_and_feedback_events():
    host = Peripherals(dmg_io=True, audio_registers="dmg")
    host.initialize_io()
    assert host.mirror[0xFF26] == 0x70
    assert all(host.mirror[a] == AUDIO_READBACK[a] for a in REGISTERS)
    host.write(0xFF11, 0xCC)  # ignored while sound is off
    assert host.mirror[0xFF11] == 0x3F
    assert (host.events[-1].address, host.events[-1].value) == (0xFF11, 0x3F)
    host.write(0xFF26, 0x8F)  # only the power bit is writable
    assert host.mirror[0xFF26] == 0xF0
    assert (host.events[-1].address, host.events[-1].value) == (0xFF26, 0xF0)
    for address in REGISTERS:
        for value in (0x00, 0x5A, 0xA5, 0xFF):
            host.cycle += 4  # each bus write is its own M-cycle
            count = len(host.events)
            host.write(address, value)
            expected = value | AUDIO_READBACK[address]
            assert host.mirror[address] == expected
            # A correction is logged exactly when the CPU's own byte is not the read-back.
            new = host.events[count:]
            assert [(e.address, e.value, e.source) for e in new] == (
                [] if expected == value else [(address, expected, "io-feedback")]
            )
    host.write(0xFF12, 0xA5)
    host.write(0xFF24, 0x77)
    count = len(host.events)
    host.write(0xFF26, 0x00)  # power off clears every register
    assert host.mirror[0xFF26] == 0x70
    assert all(host.mirror[a] == AUDIO_READBACK[a] for a in REGISTERS)
    cleared = {e.address: e.value for e in host.events[count:]}
    assert cleared[0xFF12] == 0x00 and cleared[0xFF24] == 0x00 and cleared[0xFF26] == 0x70


def test_legacy_profile_keeps_the_written_bytes():
    host = Peripherals(dmg_io=True)
    host.initialize_io()
    count = len(host.events)
    host.write(0xFF26, 0x80)
    host.write(0xFF11, 0xCC)
    assert host.mirror[0xFF26] == 0x80 and host.mirror[0xFF11] == 0xCC
    assert len(host.events) == count


def test_snapshot_admission_and_legacy_defaults():
    host = Peripherals(dmg_io=True, audio_registers="dmg")
    host.initialize_io()
    host.write(0xFF26, 0x80)
    host.write(0xFF11, 0xCC)
    original = host.snapshot()
    assert original["version"] == 24
    for change in (
        lambda s: s["state"].__setitem__("audio_registers", "unknown"),
        lambda s: s["state"].pop("audio_registers"),
        lambda s: s.__setitem__("version", 23),
        lambda s: s["state"]["mirror"].__setitem__(0xFF11, 0xCC),  # unreadable bits clear
        lambda s: s["state"]["mirror"].__setitem__(0xFF26, 0x80),
        lambda s: s["state"].__setitem__("dmg_io", False),
    ):
        bad = copy.deepcopy(original)
        change(bad)
        with pytest.raises(ValueError):
            host.restore(bad)
        assert host.snapshot() == original
    off = copy.deepcopy(original)
    off["state"]["mirror"][0xFF26] = 0x70  # sound off but a register still holds a value
    with pytest.raises(ValueError, match="audio register"):
        host.restore(off)
    old = Peripherals(dmg_io=True).snapshot()
    old["version"] = 23
    old["state"].pop("audio_registers")
    host.restore(old)
    assert host.audio_registers == "legacy"


def test_profile_requires_the_dmg_io_page():
    with pytest.raises(ValueError, match="audio register"):
        Peripherals(audio_registers="dmg")
    for tables, profile in (
        ({"dmg_io": False}, "dmg"),
        ({"dmg_io": True}, "unknown"),
    ):
        with pytest.raises(ValueError, match="audio register"):
            Machine(SimpleNamespace(tables=tables), None, b"", audio_registers=profile)


def cartridge():
    """Original guest: power sound off and on, write every register, read each back."""
    data = bytearray(32768)
    data[0x100:0x103] = bytes.fromhex("c35001")
    data[0x147], data[0x149] = 0x13, 3
    code = bytes.fromhex("f3 af e040 3e30 e000") + bytes(128)
    start = 0x150 + len(code)
    read_all = b"".join(bytes([0xF0, a & 255]) for a in AUDIO_READBACK)
    code += bytes.fromhex("3e00 e026") + read_all  # off: everything reads cleared
    code += bytes.fromhex("3e80 e026 f026")
    for address in REGISTERS:
        trigger = address in (0xFF14, 0xFF19, 0xFF1E, 0xFF23)
        for value in (0x00, 0xA5, 0x5A):
            # Bit 7 of NRx4 would start a channel; channel status is not modelled.
            code += bytes([0x3E, value & 0x7F if trigger else value, 0xE0, address & 255])
            code += bytes([0xF0, address & 255])
    code += bytes.fromhex("f026 3e00 e026") + read_all + b"\0"
    end = 0x150 + len(code)
    data[0x150:end] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), start, end


def prepare(probe, data, start):
    for n in range(150):
        probe.step()
        if probe.cpu_state()["pc"] == start:
            return capture(probe, data, {"original_audio_guest_instructions": n + 1})
    pytest.fail("original guest failed to reach its sound-register code")


def run(session, ref, end, budget=400):
    for _ in range(budget):
        session.step()
        if ref.pc == end:
            return
    pytest.fail("original sound-register guest exceeded its CPU budget")


@pytest.mark.parametrize("adopt", [False, True], ids=["created", "adopted"])
def test_actual_register_readback(sources, bank, adopt, tmp_path):  # noqa: F811
    data, start, end = cartridge()
    probe = SameBoyReference(data, sources)
    tapes = []
    try:
        ideal_buttons(probe)
        source = prepare(probe, data, start)
        machine = create(*bank, data, source, audio_registers="legacy" if adopt else "dmg")
        ref = new_reference(machine, data, source)
        tapes.append(native_tape(machine, atomic=True))
        session = SameBoySession(
            machine, ref, probe, source["reference_clock"]["clock_8mhz"], forward_tape=tapes[0]
        )
        events = len(machine.host.events)
        if adopt:  # a legacy state adopts the profile at a checked boundary
            session.adopt_audio_readback()
            with pytest.raises(ValueError, match="checked instruction before saving"):
                session.require_boundary()
        run(session, ref, end)
        corrections = [e for e in machine.host.events[events:] if e.address in AUDIO_READBACK]
        assert len(corrections) >= 30 and all(e.source == "io-feedback" for e in corrections)
        assert machine.host.mirror[0xFF26] == 0x70
        saved = tmp_path / "audio.safetensors"
        save_validated(machine, ref, data, saved)
        peer = create(*bank, data, source, audio_registers="dmg")
        restore_validated(peer, data, saved)
        assert peer.host.audio_registers == "dmg"
        assert peer.host.snapshot() == machine.host.snapshot()
    finally:
        for tape in tapes:
            tape.detach()
        probe.close()


def test_legacy_readback_is_a_strict_negative(sources, bank):  # noqa: F811
    data, start, end = cartridge()
    probe = SameBoyReference(data, sources)
    try:
        ideal_buttons(probe)
        source = prepare(probe, data, start)
        machine = create(*bank, data, source)
        ref = new_reference(machine, data, source)
        origin = source["reference_clock"]["clock_8mhz"]
        session = SameBoySession(machine, ref, probe, origin)
        with pytest.raises(AssertionError, match="independent CPU/clock mismatch: {'af'"):
            run(session, ref, end)
        assert probe.stats()["clock_8mhz"] - origin == machine.host.cycle * 2
    finally:
        probe.close()
