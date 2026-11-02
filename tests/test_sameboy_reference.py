"""Optional pinned per-bit oracle qualification, using original homebrew only."""

from pathlib import Path

import pytest
from test_reference_link import cartridge
from test_reference_play import original_cartridge

from qwengameboy.sameboy_reference import REVISION, SameBoyReference, verify_sources


@pytest.fixture(scope="module")
def sources():
    root = Path(__file__).resolve().parents[1] / "checkpoints/sameboy-reference" / REVISION
    if not root.exists():
        pytest.skip("optional pinned SameBoy sources are absent; no runtime download")
    return verify_sources(root)


@pytest.mark.parametrize("payload", [(0x96,), (0x96, 0x11)])
@pytest.mark.parametrize("master", [0, 1])
def test_bit_oracle_consecutive_guest_bytes(sources, payload, master):
    other = (0x69,) if len(payload) == 1 else (0x69, 0xCC)
    pair = [
        SameBoyReference(cartridge(payload, 0x81 if master == 0 else 0x80), sources),
        SameBoyReference(cartridge(other, 0x81 if master == 1 else 0x80), sources),
    ]
    try:
        pair[0].connect(pair[1])
        clocks, marker = [0, 0], 0xC000 + len(payload)
        for n in range(5000):
            i = 0 if clocks[0] <= clocks[1] else 1
            clocks[i] += pair[i].step()
            if n % 32 == 0 and all(p.memory()[marker] == 42 for p in pair):
                break
        else:
            raise AssertionError("SameBoy bit exchange budget exceeded")
        assert [p.memory()[0xC000:marker] for p in pair] == [bytes(other), bytes(payload)]
        assert pair[master].stats()["internal_bit_edges"] == 8 * len(payload)
        assert pair[master ^ 1].stats()["internal_bit_edges"] == 0
        assert all(p.memory()[0xFF0F] & 8 and not p.memory()[0xFF02] & 128 for p in pair)
    finally:
        for p in pair:
            p.close()


def test_original_guest_frame_and_button_bounds(sources):
    p = SameBoyReference(original_cartridge(), sources)
    try:
        with pytest.raises(ValueError, match="isolated"):
            p.connect(p)
        for value in (True, -1, 256):
            with pytest.raises(ValueError, match="byte"):
                p.buttons(value)
        p.buttons(1)
        for n in range(100000):
            p.step()
            if n % 64 == 0 and p.stats()["frame_callbacks"] >= 4:
                break
        else:
            raise AssertionError("SameBoy original frame budget exceeded")
        expected = bytes(1 if x % 2 == 0 else 2 for _y in range(144) for x in range(160))
        assert p.pixels() == expected
        assert p.memory()[0xA000] == 42
    finally:
        p.close()
    p.close()
    for method in (p.step, p.memory, p.pixels, p.stats, lambda: p.buttons(0)):
        with pytest.raises(RuntimeError, match="closed"):
            method()


def test_raw_cartridge_ram_observer_keeps_all_guest_written_banks_when_disabled(sources):
    import ctypes

    data = bytearray(original_cartridge())
    code = bytearray(b"\xf3\x3e\x0a\xea\x00\x00")
    expected = bytearray(32768)
    for bank in range(4):
        code += bytes([0x3E, bank, 0xEA, 0, 0x40])
        code += bytes([0x3E, 16 + bank, 0xEA, 0, 0xA0])
        code += bytes([0x3E, 255 - bank, 0xEA, 255, 0xBF])
        expected[bank * 8192], expected[(bank + 1) * 8192 - 1] = 16 + bank, 255 - bank
    code += b"\xaf\xea\x00\x00\x76"
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x150 : 0x150 + len(code)] = code
    pair = [SameBoyReference(bytes(data), sources) for _ in range(2)]
    try:
        for _ in range(100):
            for probe in pair:
                probe.step()
            before = pair[0].stats(), pair[0].run_calls, pair[0].cpu_state()
            pair[0].cartridge_ram()
            assert (pair[0].stats(), pair[0].run_calls, pair[0].cpu_state()) == before
            assert pair[0].cpu_state() == pair[1].cpu_state()
            if before[2]["halted"]:
                break
        else:
            pytest.fail("original SRAM guest did not halt")
        assert pair[0].boundary_state()["ram_enabled"] == 0
        # Disabled MBC3 RAM returns the oracle's open bus, not its raw bank.
        assert pair[0].memory()[0xA000] != expected[3 * 8192]
        assert pair[0].cartridge_ram() == pair[1].cartridge_ram() == expected
        copy = bytearray(pair[0].cartridge_ram())
        copy[0] = 0
        assert pair[0].cartridge_ram() == expected
        canary = (ctypes.c_uint8 * 1)(42)
        assert pair[0].lib.qgb_sameboy_ram(pair[0].context, 1, canary) == -1
        assert canary[0] == 42 and pair[0].cartridge_ram() == expected
    finally:
        for probe in pair:
            probe.close()
    with pytest.raises(RuntimeError, match="closed"):
        pair[0].cartridge_ram()


@pytest.mark.parametrize("cart,ram_size", [(0, 0), (0x1B, 4)])
def test_cartridge_ram_observer_empty_and_unsupported_size(sources, cart, ram_size):
    data = bytearray(original_cartridge())
    data[0x147], data[0x149] = cart, ram_size
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    probe = SameBoyReference(bytes(data), sources)
    try:
        if ram_size:
            with pytest.raises(ValueError, match="32 KiB"):
                probe.cartridge_ram()
        else:
            assert probe.cartridge_ram() == b""
        assert probe.run_calls == 0
    finally:
        probe.close()


def test_raw_ram_image_observer_preserves_cpu_bus_and_guest_storage(sources):
    data = bytearray(original_cartridge())
    code = b"\xf3\xaf\xe0\x40"
    for address, value in ((0x8000, 17), (0xC123, 42), (0xFE00, 23), (0xFF90, 61)):
        code += bytes([0x3E, value, 0xEA, address & 255, address >> 8])
    # Disabled cartridge RAM returns data-bus contents. A raw observer must
    # preserve that latch; scanning GB_read_memory would replace it.
    code += b"\xaf\xea\x00\x00\x3e\x69\xfa\x00\xa0\xea\x24\xc1\x76"
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x150 : 0x150 + len(code)] = code
    pair = [SameBoyReference(bytes(data), sources) for _ in range(2)]
    try:
        for _ in range(100):
            for probe in pair:
                probe.step()
            before = pair[0].stats(), pair[0].run_calls, pair[0].boundary_state()
            image = pair[0].ram_image()
            assert (pair[0].stats(), pair[0].run_calls, pair[0].boundary_state()) == before
            assert pair[0].cpu_state() == pair[1].cpu_state()
            if pair[0].cpu_state()["halted"]:
                break
        else:
            pytest.fail("original raw RAM guest did not halt")
        assert len(image) == 65536
        assert image[0x8000] == 17 and image[0xC123] == image[0xE123] == 42
        assert image[0xFE00] == 23 and image[0xFF90] == 61
        assert image[0xC124] == pair[1].ram_image()[0xC124]
        assert image[:0x8000] == bytes(0x8000) and image[0xA000:0xC000] == bytes(8192)
        assert image[0xFF04] == pair[0].cpu_state()["divider"] >> 8
        copy = bytearray(image)
        copy[0xC123] = 0
        assert pair[0].ram_image()[0xC123] == 42
    finally:
        for probe in pair:
            probe.close()
    with pytest.raises(RuntimeError, match="closed"):
        pair[0].ram_image()


def test_rapid_toggle_irq_independently_observes_hardware_bc(sources):
    # Same timed body as the Mooneye-derived emitted fixture. The ISR only
    # records BC through ordinary guest stores after the timer IRQ arrives.
    data = bytearray(32768)
    data[0x50:0x5C] = bytes([0x78, 0xEA, 0, 0xC0, 0x79, 0xEA, 1, 0xC0, 0x18, 0xFE, 0, 0])
    code = bytearray([0x3E, 4, 0xE0, 0xFF, 0xAF, 0xE0, 0x0F, 0xE0, 4])
    code += bytes([0x3E, 0xF0, 0xE0, 5, 0x3E, 4, 0xE0, 7, 0x01, 0xFF, 0xFF, 0xFB])
    loop = len(code)
    code += bytes([0x3E, 4, 0xE0, 7, 0x3E, 0, 0xE0, 7, 0x0B, 0x79, 0xB0])
    code += bytes([0x20, (loop - len(code) - 2) & 255, 0x18, 0xFE])
    data[0x100 : 0x100 + len(code)] = code
    p = SameBoyReference(bytes(data), sources)
    try:
        for n in range(1000):
            p.step()
            if n % 16 == 0 and p.memory()[0xC000] == 0xFF:
                break
        else:
            raise AssertionError("SameBoy rapid-toggle IRQ budget exceeded")
        assert p.memory()[0xC000:0xC002] == bytes([0xFF, 0xD9])
    finally:
        p.close()


@pytest.mark.parametrize("left,right", [((0x96,), (0x69,)), ((0x96, 0x11), (0x69, 0xCC))])
def test_actual_compiled_peer_bytes_match_sameboy_bits(sources, left, right):
    from test_reference_link import run_actual_linked_weight_bytes

    pair = [
        SameBoyReference(cartridge(left, 0x81), sources),
        SameBoyReference(cartridge(right, 0x80), sources),
    ]
    try:
        pair[0].connect(pair[1])
        clocks, marker = [0, 0], 0xC000 + len(left)
        for n in range(5000):
            i = 0 if clocks[0] <= clocks[1] else 1
            clocks[i] += pair[i].step()
            if n % 32 == 0 and all(p.memory()[marker] == 42 for p in pair):
                break
        else:
            raise AssertionError("SameBoy bit reference budget exceeded")
        expected = [p.memory()[0xC000:marker] for p in pair]
        assert pair[0].stats()["internal_bit_edges"] == 8 * len(left)
    finally:
        for p in pair:
            p.close()
    # Actual weights execute independently with scalar access checks and the
    # separate pinned C byte oracle. No SameBoy result is fed to either CPU.
    assert run_actual_linked_weight_bytes(left, right) == expected


def test_battery_input_is_only_accepted_before_guest_execution(sources):
    p = SameBoyReference(original_cartridge(), sources)
    try:
        with pytest.raises(ValueError, match="matching RAM size"):
            p.load_battery(bytes(32767))
        p.load_battery(bytes([7]) * 32768)
        for _ in range(3):
            p.step()  # Guest jump, LD A, RAM enable; it has not stored yet.
        assert p.memory()[0xA000] == 7
        with pytest.raises(ValueError, match="before execution"):
            p.load_battery(bytes(32768))
        assert p.memory()[0xA000] == 7
        p.step()
        p.step()
        assert p.memory()[0xA000] == 42  # The ordinary guest performs this store.
    finally:
        p.close()


def test_bounded_frame_runner_matches_instruction_stepping(sources):
    slow, fast = (SameBoyReference(original_cartridge(), sources) for _ in range(2))
    try:
        for value in (True, 0, 1000001):
            with pytest.raises(ValueError, match="run limit"):
                fast.frame(run_limit=value)
        partial = fast.frame(run_limit=1)
        assert not partial["frame_callback_complete"] and partial["run_calls"] == 1
        for _ in range(4):
            target = fast.stats()["frame_callbacks"] + 1
            result = fast.frame()
            assert result["frame_callback_complete"]
            while slow.stats()["frame_callbacks"] < target:
                slow.step()
            assert slow.stats() == fast.stats()
            assert slow.memory() == fast.memory() and slow.pixels() == fast.pixels()
            assert slow.run_calls == fast.run_calls
        fast.connect(slow)
        with pytest.raises(ValueError, match="shared step"):
            fast.frame()
    finally:
        slow.close()
        fast.close()


@pytest.mark.parametrize("master", [0, 1])
def test_bounded_link_runner_matches_shared_instruction_schedule(sources, master):
    groups = [
        [
            SameBoyReference(cartridge((0x96, 0x11), 0x81 if master == 0 else 0x80), sources),
            SameBoyReference(cartridge((0x69, 0xCC), 0x81 if master == 1 else 0x80), sources),
        ]
        for _ in range(2)
    ]
    slow, fast = groups
    try:
        with pytest.raises(ValueError, match="connected"):
            fast[0].advance_link()
        for group in groups:
            group[0].connect(group[1])
        for kwargs in (
            {"clock_8mhz": True},
            {"clock_8mhz": 0},
            {"run_limit": False},
            {"run_limit": 4000001},
        ):
            with pytest.raises(ValueError):
                fast[0].advance_link(**kwargs)
        for interval, limit in ((1, 1), (128, 10000), (16384, 100000)):
            target = max(p.stats()["clock_8mhz"] for p in slow) + interval
            targets = [target, target]
            result = fast[0].advance_link(clock_8mhz=interval, run_limit=limit)
            clocks = [p.stats()["clock_8mhz"] for p in slow]
            calls = [0, 0]
            while any(clocks[i] < targets[i] for i in range(2)) and sum(calls) < limit:
                i = (
                    1
                    if clocks[0] >= targets[0]
                    else 0
                    if clocks[1] >= targets[1]
                    else 0
                    if clocks[0] <= clocks[1]
                    else 1
                )
                clocks[i] += slow[i].step()
                calls[i] += 1
            assert result["interval_complete"] == all(clocks[i] >= targets[i] for i in range(2))
            assert result["run_calls"] == calls
            for a, b in zip(slow, fast):
                assert a.stats() == b.stats() and a.run_calls == b.run_calls
                assert a.memory() == b.memory() and a.pixels() == b.pixels()
        assert [p.memory()[0xC000:0xC002] for p in fast] == [b"\x69\xcc", b"\x96\x11"]
    finally:
        for group in groups:
            for p in group:
                p.close()


def test_link_batches_rejoin_one_absolute_clock_horizon(sources):
    pair = [
        SameBoyReference(cartridge((0x96,), 0x81), sources),
        SameBoyReference(cartridge((0x69,), 0x80), sources),
    ]
    try:
        for _ in range(5):
            pair[0].step()
        assert pair[0].stats()["clock_8mhz"] > 48
        pair[0].connect(pair[1])
        for _ in range(100):
            result = pair[0].advance_link(clock_8mhz=13)
            assert result["interval_complete"]
            clocks = [p.stats()["clock_8mhz"] for p in pair]
            assert abs(clocks[0] - clocks[1]) < 48
    finally:
        for p in pair:
            p.close()
