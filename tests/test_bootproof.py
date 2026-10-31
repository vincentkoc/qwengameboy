import hashlib
import json

import pytest

from qwengameboy.bootproof import post_firmware, verified_input
from qwengameboy.cartridge_oracle import CartridgeOracle
from qwengameboy.core_validate import oracle


def cartridge():
    data = bytearray(32768)
    data[0x100:0x104] = bytes([0, 0xC3, 0x50, 1])
    data[0x150:0x155] = bytes([0x3E, 42, 0xEA, 0, 0xC0])
    data[0x147], data[0x149] = 0x13, 3
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def test_private_provenance_verification_and_tamper_rejection(tmp_path):
    data = cartridge()
    rom = tmp_path / "original.gbc"
    rom.write_bytes(data)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "original": {
                    "path": str(rom),
                    "sha1": hashlib.sha1(data).hexdigest(),
                    "bytes": len(data),
                }
            }
        )
    )
    assert verified_input(manifest, "original") == data
    rom.write_bytes(bytes(len(data)))
    with pytest.raises(ValueError, match="provenance"):
        verified_input(manifest, "original")


def test_original_cartridge_pinned_c_checker_matches_post_firmware_cpu():
    from qwengameboy import core as k

    data = cartridge()
    initial, memory = post_firmware()
    reference = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
    probe = CartridgeOracle(data, memory)
    try:
        for _ in range(4):
            event = reference.step()
            fields = {
                r: getattr(reference, name)
                for r, name in (
                    (k.A, "a"),
                    (k.F, "f"),
                    (k.B, "b"),
                    (k.C, "c"),
                    (k.D, "d"),
                    (k.E, "e"),
                    (k.H, "h"),
                    (k.L, "l"),
                )
            }
            fields |= {
                k.SPLO: reference.sp & 255,
                k.SPHI: reference.sp >> 8,
                k.PCLO: reference.pc & 255,
                k.PCHI: reference.pc >> 8,
                k.CYCLES: event.cycles,
                k.IF: reference.bus.ram[0xFF0F],
                k.IE: 0,
                k.ROMBANK: 1,
                k.RAMBANK: 0,
            }
            probe.check(fields)
        assert probe.checked == 4 and reference.bus.ram[0xC000] == 42
    finally:
        probe.close()


def test_pinned_c_checker_samples_ly_before_instruction_clock_advance():
    # Original cartridge: jump past header, 108 NOPs, LDH A,(LY).
    data = bytearray(cartridge())
    data[0x100:0x104] = bytes([0xC3, 0x50, 1, 0])
    data[0x150:0x1C0] = bytes(108) + bytes([0xF0, 0x44, 0, 0])
    _, memory = post_firmware()
    probe = CartridgeOracle(bytes(data), memory)
    try:
        for _ in range(109):
            probe.step()
        assert probe.clock() == {"t_cycles": 448, "ly": 0, "dot": 448}
        record = probe.step()
        assert record[0] == 0  # C reads before crossing the line at T=456.
        assert probe.clock() == {"t_cycles": 460, "ly": 1, "dot": 0}
        # The adapter preserves upstream behavior: even 4 overshoot T are lost.
    finally:
        probe.close()


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_private_checked_snapshot_resumes_model_and_independent_reference(tmp_path, bus_start):
    import numpy as np

    from qwengameboy import core as k
    from qwengameboy.bootstate import private_path, restore_validated, save_validated
    from qwengameboy.core_validate import compare
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit

    data = bytearray(cartridge())
    data[0x155:0x159] = bytes([0xAF, 0xFA, 0, 0xC0])
    data = bytes(data)
    c = k.compile_core(
        rom_size=len(data),
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    weights = emit(c)
    initial, memory = post_firmware()

    def machine():
        m = Machine(c, weights, data, initial, memory, timing="reads")
        m.host.divider = 0xAB00
        return m

    def advance(m, reference, count):
        for _ in range(count):
            offset, start = len(m.input_trace), m.host.cycle
            fields, _ = m.instruction()
            reference.bus.begin(m.input_trace[offset:], start)
            compare(list(m.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])

    original = machine()
    reference = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
    bus = PhaseBus(data, "mbc3", dmg_io=True, bus_start=bus_start)
    bus.ram, bus.eram = reference.bus.ram, reference.bus.eram
    reference.bus = bus
    for event, _ in original.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    advance(original, reference, 3)
    path = tmp_path / "private.safetensors"
    save_validated(original, reference, data, path)
    assert path.stat().st_mode & 0o777 == 0o600
    advance(original, reference, 3)
    resumed = machine()
    independent = restore_validated(resumed, data, path)
    assert independent.bus.bus_start is bus_start
    advance(resumed, independent, 3)
    assert independent.state() == reference.state() and independent.a == 42
    assert independent.cycles == reference.cycles
    assert independent.bus.ram == reference.bus.ram
    assert resumed.commits == original.commits and resumed.input_trace == original.input_trace
    assert resumed.phase_tokens == original.phase_tokens
    assert resumed.host.snapshot() == original.host.snapshot()
    for a, b in zip(resumed.backend.state, original.backend.state):
        assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
        for head in a["recurrent"]:
            assert np.array_equal(
                a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
            )
    with pytest.raises(ValueError, match="provenance"):
        restore_validated(resumed, bytes(len(data)), path)
    with pytest.raises(ValueError, match="outside"):
        private_path(__file__)

    # Reuse the coefficients with a second original cartridge: the guest, not
    # the validator, disables the LCD. Save every two checked instructions.
    from qwengameboy.bootproof import validate

    lcd_data = bytearray(data)
    lcd_data[0x150:0x155] = bytes([0x3E, 0, 0xE0, 0x40, 0x76])
    lcd_data = bytes(lcd_data)
    lcd = Machine(c, weights, lcd_data, initial, memory, timing="reads")
    lcd.host.divider = 0xAB00
    report = validate(lcd, lcd_data, 16, save_path=path, save_every=2, stop_on_lcd_off=True)
    assert report["new_instructions"] == 4 and report["t_cycles"] == 40
    assert report["stop_reason"] == "guest_lcd_disabled" and not report["lcd_enabled"]
    assert report["last_saved_commits"] == 4 and report["save_seconds"] > 0
    restored_lcd = Machine(c, weights, lcd_data, initial, memory, timing="reads")
    independent = restore_validated(restored_lcd, lcd_data, path)
    assert independent.cycles == 40 and not restored_lcd.host.mirror[0xFF40] & 128
