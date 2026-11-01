"""Original palette-collision proof; priority uses raw BG color, not shade."""

import hashlib
import time

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.cartridge_oracle import CartridgeOracle
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.machine import Machine
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge(palette):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBPALETTE!"
    body = bytearray([0xF3, 0xAF, 0xE0, 0x40, 0xE0, 0x0F])
    # Alternating raw BG colors 1/0 and an opaque color-2 object behind BG.
    tiles = bytes([0xAA, 0] * 8 + [0, 255] * 8)
    objects = bytes([36, 48, 1, 128]) + bytes(156)
    for address, values in ((0x8000, tiles), (0xFE00, objects)):
        body += bytes([0x21, address & 255, address >> 8])
        for value in values:
            body += bytes([0x3E, value, 0x22])
    for register, value in ((0x47, palette), (0x48, 0xE4), (0x49, 0xE4)):
        body += bytes([0x3E, value, 0xE0, register])
    body += bytes([0x3E, 42, 0xEA, 0, 0xC0, 0x3E, 0x93, 0xE0, 0x40, 0x76])
    data[0x150 : 0x150 + len(body)] = body
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


def expected_frame(palette):
    return bytes(
        2 if 20 <= y < 28 and 40 <= x < 48 and x % 2 else (palette >> (2 if x % 2 == 0 else 0)) & 3
        for y in range(144)
        for x in range(160)
    )


@pytest.mark.parametrize("palette", [0xE4, 0], ids=("distinct-shades", "collapsed-shades"))
@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_priority_matches_sameboy_despite_collapsed_bg_palette(
    sources,  # noqa: F811
    palette,
    bus_start,
):
    data, expected = cartridge(palette), expected_frame(palette)
    independent = SameBoyReference(data, sources)
    try:
        for _ in range(4):
            assert independent.frame()["frame_callback_complete"]
        assert independent.pixels() == expected
        assert independent.memory()[0xC000] == 42
    finally:
        independent.close()

    # Preserve the older oracle unchanged and expose its specific limitation.
    # This renderer never supplies pixels or CPU inputs to the actual machine.
    peanut = CartridgeOracle(data, post_firmware()[1])
    try:
        for _ in range(4):
            pixels, _ = peanut.frame()
        different = [i for i, (a, b) in enumerate(zip(pixels, expected, strict=True)) if a != b]
        assert different == (
            [y * 160 + x for y in range(20, 28) for x in range(40, 48, 2)] if palette == 0 else []
        )
        assert all(pixels[i] == 2 and expected[i] == 0 for i in different)
    finally:
        peanut.close()

    start = time.perf_counter()
    compiled = core.compile_core(
        core.DEFAULT_PAGES + ((0xFE80, "ram"),),
        rom_size=len(data),
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    machine = Machine(compiled, emit(compiled), data, initial, memory, timing="reads")
    machine.enable_halt_io()
    machine.enable_packed_histories()
    tape = ForwardTape(machine, atomic=True)
    setup = time.perf_counter() - start
    try:
        result = validate(machine, data, 22000, stop_at_frame=1, forward_tape=tape)
    finally:
        tape.detach()
    assert result["stop_reason"] == "completed_frame_target"
    assert machine.host.last_frame == expected
    assert machine.host.mirror[0xC000] == 42
    enabled = next(
        event.cycle
        for event, _ in machine.input_trace
        if event.address == 0xFF40 and event.value & 128
    )
    assert machine.host.frame_cycles[0] - enabled == 70224
    assert tape.atomic_records > 17000
    print(
        {
            "bus_start": bus_start,
            "palette": palette,
            "setup_seconds": setup,
            **{
                key: result[key]
                for key in (
                    "instructions",
                    "t_cycles",
                    "trace_sha256",
                    "phase_trace_sha256",
                    "actual_forward_tokens",
                    "memoized_forward_tokens",
                    "execution_seconds",
                )
            },
            "frame_sha256": hashlib.sha256(expected).hexdigest(),
            "peanut_different_pixels": len(different),
            "scope": "complete emitted full frame and every CPU/access check; stable pixels independently checked against SameBoy and formula",
        }
    )
