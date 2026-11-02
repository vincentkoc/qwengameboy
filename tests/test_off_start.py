"""Reference-prepared LCD-off RAM; subsequent CPU execution is emitted weights."""

import copy

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.core_validate import compare, oracle
from qwengameboy.idle_cache import same_state
from qwengameboy.native_runtime import native_tape
from qwengameboy.off_start import capture, create, new_reference, validate
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit


def cartridge():
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x147], data[0x149] = 0x13, 3
    code = bytearray(b"\xf3\xaf\xe0\x40")
    boundary = 0x150 + len(code)
    code += b"\xe0\x0f\xe0\xff\x3e\x0a\xea\x00\x00"
    code += b"\x3e\x2a\xea\x00\xa0\xea\x00\xc0"
    code += b"\x21\x00\x80"
    for _ in range(8):
        code += b"\x3e\xaa\x22\x3e\x55\x22"
    code += b"\x3e\xe4\xe0\x47\x3e\x91\xe0\x40"
    code += b"\x18\xfe"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), boundary


def prepare(probe, data, boundary):
    for n in range(20):
        probe.step()
        if probe.cpu_state()["pc"] == boundary:
            return capture(probe, data, {"original_homebrew_instructions": n + 1})
    pytest.fail("original homebrew did not reach LCD-off boundary")


def scalar(machine, data, source):
    ref = oracle(data, mapper="mbc3", dmg_io=True)
    for name, pair in (("af", "af"), ("bc", "bc"), ("de", "de"), ("hl", "hl")):
        value = source["cpu"][name]
        setattr(ref, pair[0], value >> 8)
        setattr(ref, pair[1], value & 255)
    ref.pc, ref.sp = (source["cpu"][name] for name in ("pc", "sp"))
    ref.ime = bool(source["cpu"]["ime"])
    ref.bus = PhaseBus(data, "mbc3", dmg_io=True, bus_start=True)
    ref.bus.ram[:] = machine.host.mirror
    ref.bus.eram[:] = source["eram"]
    boundary = source["boundary"]
    ref.bus.bank = boundary["rom_bank"]
    ref.bus.ram_bank = boundary["ram_bank"]
    ref.bus.ram_enabled = bool(boundary["ram_enabled"])
    return ref


def checked(machine, ref):
    offset, cycle = len(machine.input_trace), machine.host.cycle
    fields, _ = machine.instruction()
    ref.bus.begin(machine.input_trace[offset:], cycle)
    compare(list(machine.commits[-1]), ref)
    ref.bus.finish(fields[k.CYCLES])
    return fields


def test_prepared_full_memory_actual_cpu_clock_pixels_and_disk(sources, tmp_path):  # noqa: F811
    data, boundary = cartridge()
    probe = SameBoyReference(data, sources)
    try:
        source = prepare(probe, data, boundary)
        source_clock = probe.stats()["clock_8mhz"]
        compiled = k.compile_core(
            k.dmg_pages(),
            rom_size=len(data),
            mapper="mbc3",
            compact_address_gates=True,
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            bus_start=True,
            split_bus=True,
        )
        weights = emit(compiled)
        machine = create(compiled, weights, data, source)
        ref = scalar(machine, data, source)
        other = new_reference(machine, data, source)
        assert vars(ref) == vars(other) | {"bus": ref.bus}
        for key in ("ram", "eram", "bank", "ram_bank", "ram_enabled"):
            assert getattr(ref.bus, key) == getattr(other.bus, key)
        assert machine.host.window_off_phase == source["boundary"]["window_clock_phase"]
        assert machine.host.completed_frames == 0
        assert machine.host.last_frame == bytes(23040)
        start_position = machine.backend.position
        tape = native_tape(machine, atomic=True)
        saved = tmp_path / "lcd-off.safetensors"
        for n in range(16000):
            fields = checked(machine, ref)
            probe.step()
            state = probe.cpu_state()
            actual = {
                name: fields[hi] * 256 + fields[lo]
                for name, hi, lo in (
                    ("af", k.A, k.F),
                    ("bc", k.B, k.C),
                    ("de", k.D, k.E),
                    ("hl", k.H, k.L),
                    ("sp", k.SPHI, k.SPLO),
                    ("pc", k.PCHI, k.PCLO),
                )
            }
            actual.update(
                divider=machine.host.divider,
                ime=int(bool(fields[k.STATUS] & 1)),
                halted=int(bool(fields[k.STATUS] & 4)),
                stopped=int(bool(fields[k.STATUS] & 8)),
                tima=machine.host.mirror[0xFF05],
                tma=machine.host.mirror[0xFF06],
                tac=machine.host.mirror[0xFF07] & 7,
                **{"if": machine.host.mirror[0xFF0F] & 31, "ie": machine.host.mirror[0xFFFF] & 31},
            )
            assert actual == {key: state[key] for key in actual}, n
            assert probe.stats()["clock_8mhz"] - source_clock == machine.host.cycle * 2, n
            if n == 30:
                save_validated(machine, ref, data, saved)
            if machine.host.completed_frames == 2:
                break
        else:
            pytest.fail("prepared generated guest did not complete two frames")
        tape.detach()
        expected = bytes(1 if x % 2 == 0 else 2 for _y in range(144) for x in range(160))
        assert machine.host.last_frame == probe.pixels() == expected
        assert machine.host.mirror[0xC000] == machine.eram[0] == 42
        peer = create(compiled, weights, data, source)
        peer_ref = restore_validated(peer, data, saved)
        peer_tape = native_tape(peer, atomic=True)
        while len(peer.commits) < len(machine.commits):
            checked(peer, peer_ref)
        peer_tape.detach()
        assert same_state(machine.backend.snapshot(), peer.backend)
        assert machine.host.snapshot() == peer.host.snapshot()
        assert machine.commits == peer.commits
        assert machine.phase_tokens == peer.phase_tokens
        print(
            {
                "actual_checked_records": len(machine.commits),
                "t_cycles": machine.host.cycle,
                "completed_frames": machine.host.completed_frames,
                "all_pixels_checked": 23040,
                "physical_forwards": machine.backend.position
                - start_position
                - machine.memoized_forwards,
                "exact_numeric_replayed_forwards": machine.memoized_forwards,
            }
        )
    finally:
        probe.close()


def test_off_start_rejects_active_ambiguous_or_foreign_source(sources):  # noqa: F811
    data, boundary = cartridge()
    probe = SameBoyReference(data, sources)
    try:
        source = prepare(probe, data, boundary)
        before = probe.stats()
        probe.buttons(1)
        with pytest.raises(ValueError, match="settled CPU and idle peripherals"):
            capture(probe, data, source["recipe"])
        probe.buttons(0)
        # Ordinary button edges may change JOYP/IF. Observation must retain
        # that new state, rather than assert that controller input was inert.
        released = capture(probe, data, source["recipe"])
        assert released["boundary"]["buttons"] == 0
        assert capture(probe, data, source["recipe"]) == released
        assert probe.stats() == before
    finally:
        probe.close()
    for section, name, value in (
        (None, "rom_sha256", "0" * 64),
        (None, "reference_revision", "unqualified"),
        (None, "reference_only", False),
        (None, "recipe", {}),
        ("cpu", "halted", 1),
        ("cpu", "stopped", 1),
        ("cpu", "timer_reload_state", 1),
        ("cpu", "divider", 65536),
        ("boundary", "ime_pending", 1),
        ("boundary", "halt_bug", 1),
        ("boundary", "dma_destination", 12),
        ("boundary", "dma_restarting", 1),
        ("boundary", "serial_count", 1),
        ("boundary", "window_clock_phase", 4),
        ("boundary", "ram_bank", 4),
        ("boundary", "cartridge_ram_size", 0),
        ("boundary", "buttons", 1),
        ("boundary", "ppu_ly", 144),
        ("boundary", "ppu_mode", 3),
        ("cpu", "pc", True),
        ("cpu", "af", 15),
    ):
        bad = copy.deepcopy(source)
        (bad if section is None else bad[section])[name] = value
        with pytest.raises(ValueError):
            validate(bad, data)
    for name in ("cpu", "boundary", "ram_image", "eram"):
        bad = copy.deepcopy(source)
        del bad[name]
        with pytest.raises(ValueError):
            validate(bad, data)
    from types import SimpleNamespace

    from qwengameboy.machine import Machine

    compiled = SimpleNamespace(tables={"dmg_io": True})
    for tables in ({"mapper": "none", "rom_size": len(data)}, {"mapper": "mbc3", "rom_size": 1}):
        with pytest.raises(ValueError, match="matching MBC3 emitted bank"):
            create(SimpleNamespace(tables=tables), None, data, source)
    with pytest.raises(ValueError, match="unexecuted prepared boundary"):
        new_reference(SimpleNamespace(host=SimpleNamespace(cycle=1)), data, source)
    profile = {
        "timing": "reads",
        "lcd_timing": "dmg",
        "lcd_startup": "dmg",
        "stat_timing": "dmg",
        "dma_timing": "dmg-cycle",
        "ram_image": source["ram_image"],
        "eram_image": source["eram"],
        "host_start": {
            "lcd_off": True,
            "divider": source["cpu"]["divider"],
            "window_off_phase": source["boundary"]["window_clock_phase"],
        },
    }
    for changes in (
        {"lcd_timing": "legacy"},
        {"dma_timing": "legacy"},
        {"ram_image": bytes(3)},
        {"eram_image": bytes(3)},
        {"memory": {0xFF40: 128}},
        {"host_start": {"lcd_off": True, "divider": 0}},
        {"host_start": {"lcd_off": True, "divider": 0, "window_off_phase": 4}},
    ):
        with pytest.raises(ValueError, match="declared LCD-off start"):
            Machine(compiled, None, data, **(profile | changes))
    for address, value in ((0xFF40, 128), (0xFF44, 1), (0xFF07, 4), (0xFF02, 128), (0xFF04, 0)):
        bad = copy.deepcopy(source)
        memory = bytearray(bad["ram_image"])
        memory[address] = value
        bad["ram_image"] = bytes(memory)
        with pytest.raises(ValueError):
            validate(bad, data)
