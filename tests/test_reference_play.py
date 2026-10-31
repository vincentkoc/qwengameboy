import json

import pytest

from qwengameboy.bootproof import post_firmware
from qwengameboy.cartridge_oracle import CartridgeOracle
from qwengameboy.player import Action
from qwengameboy.reference_play import ReferencePlay, png


def original_cartridge():
    data = bytearray(32768)
    # The reference guest enables cartridge RAM and writes 42 itself.
    prefix = bytes([0x3E, 10, 0xEA, 0, 0, 0x3E, 42, 0xEA, 0, 0xA0])
    code = bytes(
        [
            0x3E,
            0,
            0xE0,
            0x40,
            0x21,
            0,
            0x80,
            0x06,
            8,
            0x3E,
            0xAA,
            0x22,
            0x3E,
            0x55,
            0x22,
            0x05,
            0x20,
            0xF7,
            0x3E,
            0xE4,
            0xE0,
            0x47,
            0x3E,
            0x91,
            0xE0,
            0x40,
        ]
    )
    loop = len(prefix) + len(code)
    code = prefix + code + bytes([0xC3, loop, 0])
    data[: len(code)] = code
    data[0x100:0x103] = bytes([0xC3, 0, 0])
    data[0x147], data[0x149] = 0x13, 3
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def test_reference_only_private_video_and_button_replay_and_guest_sram(tmp_path):
    data = original_cartridge()
    record, image, ram = (tmp_path / name for name in ("session.json", "frame.png", "save.sav"))
    first = ReferencePlay(data, record, image)
    try:
        first.apply(Action.parse('{"buttons":[],"frames":3}'))
        assert first.pixels == bytes(1 if x % 2 == 0 else 2 for y in range(144) for x in range(160))
        expected = first.apply(Action.parse('{"buttons":["RIGHT"],"frames":1}'))
        exported = first.export_ram(ram)
        assert exported["bytes"] == 32768 and ram.read_bytes() == bytes([42]) + bytes(32767)
        for path in (record, image, ram):
            assert path.stat().st_mode & 0o777 == 0o600
        assert image.read_bytes() == png(first.pixels)
        from qwengameboy import checkpoint, core

        before = first.probe.initial_state()
        assert before["eram"] == ram.read_bytes()
        assert before["memory"][0x8000:0x8010] == bytes([0xAA, 0x55] * 8)
        assert before["registers"][core.RAMENABLE] == 1
        assert before["source_timing"]["ly"] == 144
        prepared = tmp_path / "declared-start.safetensors"
        first.export_start(prepared)
        saved = checkpoint.load_snapshot(prepared)
        assert saved["reference_only"] and saved["state"] == before
        assert saved["pixels"] == first.pixels and prepared.stat().st_mode & 0o777 == 0o600
        assert first.probe.initial_state() == before  # Export is read-only.
        with pytest.raises(ValueError, match="outside"):
            first.export_start(__file__)
    finally:
        first.close()
    resumed = ReferencePlay(data, record, image)
    try:
        assert resumed.summary() == expected
    finally:
        resumed.close()
    document = json.loads(record.read_text())
    memory_replay = ReferencePlay.replay(data, document)
    try:
        assert memory_replay.summary() == expected
        before_action = memory_replay.start_document()
        memory_replay.apply(Action.parse('{"buttons":[],"frames":1}'))
        assert memory_replay.frames == expected["frames"] + 1
        assert json.loads(record.read_text()) == document
        assert memory_replay.record is not document
        assert before_action["recipe"] == document
        assert before_action["state"]["memory"][0x8000:0x8010] == bytes([0xAA, 0x55] * 8)
    finally:
        memory_replay.close()
    document["oracle_sha256"] = "incorrect"
    record.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="provenance"):
        ReferencePlay(data, record, image)
    with pytest.raises(ValueError, match="outside"):
        ReferencePlay(data, __file__, image)


def test_reference_frame_rejects_unwakeable_lcd_off_halt():
    data = bytearray(original_cartridge())
    data[0] = 0x76
    _, memory = post_firmware()
    memory[0xFF40] = 0
    probe = CartridgeOracle(bytes(data), memory)
    try:
        with pytest.raises(RuntimeError, match="frame error -2"):
            probe.frame()
        with pytest.raises(ValueError, match="byte"):
            probe.frame(256)
    finally:
        probe.close()


def test_reference_only_ei_guard_excludes_immediate_ei_and_non_rom_successors():
    data = bytearray(original_cartridge())
    data[0x100:0x107] = bytes([0xFB, 0, 0xF3, 0xFB, 0xC3, 0, 0xC0])
    probe = CartridgeOracle(bytes(data), post_firmware()[1])
    try:
        for expected in (False, True, False, False, False):
            probe.step()
            before = probe.initial_state()
            assert probe.ei_settled() is expected
            assert probe.initial_state() == before
    finally:
        probe.close()
