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
