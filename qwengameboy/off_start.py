"""Restricted reference preparation at LCD-off, never runtime CPU feedback."""

import hashlib
from pathlib import Path

from . import core as k
from .native_runtime import native_machine
from .sameboy_reference import REVISION

FORMAT = "qwengameboy.sameboy-off-start.v1"


def validate(source, data):
    if (
        not isinstance(source, dict)
        or source.get("format") != FORMAT
        or source.get("reference_only") is not True
        or source.get("rom_sha256") != hashlib.sha256(data).hexdigest()
        or source.get("reference_revision") != REVISION
        or len(data) < 32768
        or data[0x147] != 0x13
        or data[0x149] != 3
        or data[0x148] > 6
        or len(data) != 32768 << data[0x148]
        or not isinstance(source.get("recipe"), dict)
        or not source["recipe"]
    ):
        raise ValueError("LCD-off preparation provenance mismatch")
    cpu, boundary = source.get("cpu"), source.get("boundary")
    memory, eram = source.get("ram_image"), source.get("eram")
    ranges = {
        "cpu": {
            **dict.fromkeys(("af", "bc", "de", "hl", "sp", "pc", "divider"), 65536),
            **dict.fromkeys(("ime", "halted", "stopped"), 2),
            "timer_reload_state": 4,
        },
        "boundary": {
            **dict.fromkeys(
                ("ime_pending", "halt_bug", "just_halted", "dma_restarting", "ram_enabled"), 2
            ),
            "serial_count": 9,
            "window_clock_phase": 4,
            "buttons": 256,
            "ppu_ly": 154,
            "ppu_mode": 4,
            "rom_bank": len(data) // 16384,
            "ram_bank": 4,
            "dma_destination": 162,
            "cartridge_ram_size": 32769,
        },
    }
    if any(
        not isinstance(source.get(section), dict)
        or any(
            type(source[section].get(name)) is not int or not 0 <= source[section][name] < limit
            for name, limit in fields.items()
        )
        for section, fields in ranges.items()
    ):
        raise ValueError("LCD-off preparation contains missing or invalid numeric state")
    if (
        type(memory) is not bytes
        or len(memory) != 65536
        or type(eram) is not bytes
        or len(eram) != 32768
        or memory[0xFF40] & 128
        or memory[0xFF44]
        or memory[0xFF07] & 4
        or memory[0xFF02] & 128
        or any(cpu[name] for name in ("halted", "stopped", "timer_reload_state"))
        or any(
            boundary[name]
            for name in (
                "ime_pending",
                "halt_bug",
                "just_halted",
                "dma_restarting",
                "serial_count",
                "buttons",
                "ppu_ly",
                "ppu_mode",
            )
        )
        or boundary["dma_destination"] != 161
        or boundary["cartridge_ram_size"] != 32768
        or not 0 <= boundary["ram_bank"] < 4
        or not 0 <= cpu["divider"] < 65536
        or memory[0xFF04] != cpu["divider"] >> 8
        or cpu["af"] & 15
    ):
        raise ValueError("LCD-off preparation requires settled CPU and idle peripherals")


def capture(probe, data, recipe):
    """Read an independently executed source; write no files or model state."""
    source = {
        "format": FORMAT,
        "reference_only": True,
        "reference_revision": REVISION,
        "adapter_sha256": hashlib.sha256(
            (Path(__file__).resolve().parents[1] / "tests/oracles/sameboy_probe.c").read_bytes()
        ).hexdigest(),
        "rom_sha256": hashlib.sha256(data).hexdigest(),
        "recipe": recipe,
        "cpu": probe.cpu_state(),
        "boundary": probe.boundary_state(),
        "ram_image": probe.ram_image(),
        "eram": probe.cartridge_ram(),
        "reference_clock": probe.stats(),
        "limits": "reference-prepared guest bytes, divider and observed window phase; LCD-off reset peripheral "
        "condition, not arbitrary hardware restore; no source pixels or runtime feedback",
    }
    validate(source, data)
    return source


def _initial(source):
    cpu, boundary = source["cpu"], source["boundary"]
    initial = {}
    for name, hi, lo in (
        ("af", k.A, k.F),
        ("bc", k.B, k.C),
        ("de", k.D, k.E),
        ("hl", k.H, k.L),
        ("sp", k.SPHI, k.SPLO),
        ("pc", k.PCHI, k.PCLO),
    ):
        initial[hi], initial[lo] = cpu[name] >> 8, cpu[name] & 255
    initial.update(
        {
            k.STATUS: cpu["ime"],
            k.IF: source["ram_image"][0xFF0F],
            k.IE: source["ram_image"][0xFFFF],
            k.ROMBANK: boundary["rom_bank"],
            k.RAMBANK: boundary["ram_bank"],
            k.RAMENABLE: boundary["ram_enabled"],
        }
    )
    return initial


def create(compiled, weights, data, source, *, joypad_timing="legacy", audio_registers="legacy"):
    """Load disclosed initial RAM once; all subsequent CPU work uses weights."""
    validate(source, data)
    if compiled.tables.get("mapper") != "mbc3" or compiled.tables.get("rom_size") != len(data):
        raise ValueError("LCD-off preparation requires a matching MBC3 emitted bank")
    return native_machine(
        compiled,
        weights,
        data,
        _initial(source),
        ram_image=source["ram_image"],
        eram_image=source["eram"],
        host_start={
            "lcd_off": True,
            "divider": source["cpu"]["divider"],
            "window_off_phase": source["boundary"]["window_clock_phase"],
        },
        timing="reads",
        lcd_timing="dmg",
        lcd_startup="dmg",
        stat_timing="dmg",
        dma_timing="dmg-cycle",
        serial_timing="divider",
        joypad_timing=joypad_timing,
        audio_registers=audio_registers,
    )


def new_reference(machine, data, source):
    """Separate scalar/access checker; never called by the execution loader."""
    from .core_validate import oracle
    from .phase_reference import PhaseBus

    validate(source, data)
    if machine.host.cycle or machine.commits:
        raise ValueError("LCD-off checker requires the unexecuted prepared boundary")
    reference = oracle(data, _initial(source), mapper="mbc3", dmg_io=True)
    old = reference.bus
    bus = PhaseBus(
        data,
        "mbc3",
        dmg_io=True,
        bus_start=True,
        lcd_power_edges=machine.compiled.tables.get("lcd_power_edges", False),
        dmg_palette_edges=machine.compiled.tables.get("dmg_palette_edges", False),
    )
    bus.ram[:] = machine.host.mirror
    bus.eram[:] = source["eram"]
    bus.bank, bus.ram_bank, bus.ram_enabled = old.bank, old.ram_bank, old.ram_enabled
    reference.bus = bus
    return reference
