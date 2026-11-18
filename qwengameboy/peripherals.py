"""Disclosed deterministic DMG host peripherals; no CPU opcode or game logic.

Guest-addressable storage in this object is a render/DMA mirror. The compiled
core receives every peripheral write as a visible input and remains authoritative.
Bus writes follow the selected runtime profile; the complete profile applies
them at each emitted write phase.
PPU emits pixels progressively with documented scroll/window/object stalls.
This is not a complete tile-fetch FIFO or OAM-corruption implementation.
The opt-in JOYP settling table/state transitions adapt pinned SameBoy
Core/memory.c and joypad.c, copyright 2015–2026 Lior Halphon, Expat.
See PROVENANCE.md and the complete notice in tests/oracles/sameboy.LICENSE.
"""

import copy
import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Event:
    cycle: int
    address: int
    value: int
    source: str


# DMG sound registers: bits that cannot be read back return 1 (Pan Docs,
# "Audio Registers"). Only this read-back is modelled. Sound synthesis, the
# NR52 channel-status bits and wave-RAM access rules are not.
AUDIO_READBACK = {
    0xFF10: 0x80,
    0xFF11: 0x3F,
    0xFF12: 0x00,
    0xFF13: 0xFF,
    0xFF14: 0xBF,
    0xFF16: 0x3F,
    0xFF17: 0x00,
    0xFF18: 0xFF,
    0xFF19: 0xBF,
    0xFF1A: 0x7F,
    0xFF1B: 0xFF,
    0xFF1C: 0x9F,
    0xFF1D: 0xFF,
    0xFF1E: 0xBF,
    0xFF20: 0xFF,
    0xFF21: 0x00,
    0xFF22: 0x00,
    0xFF23: 0xBF,
    0xFF24: 0x00,
    0xFF25: 0x00,
    0xFF26: 0x70,
}


@dataclass
class Peripherals:
    mirror: bytearray = field(default_factory=lambda: bytearray(65536))
    cycle: int = 0
    divider: int = 0
    reload_delay: int = 0
    reload_until: int = 0
    lcd_dot: int = 0
    ly: int = 0
    stat_line: bool = False
    lyc_line: bool = False
    stat_write_until: int = 0
    stat_timing: str = "legacy"
    stat_write_mask: int = 0
    dma_source: int = 0
    dma_index: int = 160
    dma_dot: int = 0
    dma_pending_source: int | None = None
    dma_start_cycle: int = 0
    dma_timing: str = "legacy"
    dma_tail: int = 0
    dma_wait_active: bool = False
    serial_bits: int = 0
    serial_dot: int = 0
    serial_timing: str = "fixed"
    serial_master_clock: bool = False
    serial_outgoing: int = 0
    buttons: int = 0
    joypad_timing: str = "legacy"
    joypad_select: int = 0
    joypad_requested: int = 0
    joypad_until: int = 0
    audio_registers: str = "legacy"
    events: list = field(default_factory=list)
    frame_hashes: list = field(default_factory=list)
    frame_pixels: bytearray = field(default_factory=lambda: bytearray(160 * 144))
    last_frame: bytes = bytes(160 * 144)
    frame_cycles: list = field(default_factory=list)
    completed_frames: int = 0
    ppu_x: int = 0
    ppu_stall: int = 0
    ppu_hidden: int = 0
    line_scx_fine: int = 0
    line_sprites: list = field(default_factory=list)
    sprite_done: set = field(default_factory=set)
    object_fetches: list = field(default_factory=list)
    object_reads: list = field(default_factory=list)
    object_rows: dict = field(default_factory=dict)
    considered_tiles: set = field(default_factory=set)
    window_started: bool = False
    window_line: int = 0
    window_y_triggered: bool = False
    window_bg_shift: int = 0
    window_check_at: int = 0
    window_off_phase: int = 0
    dmg_io: bool = False
    lcd_startup: str = "legacy"
    startup_blank: bool = False
    lcd_timing: str = "legacy"
    lcd_first_line: bool = False
    ppu_hblank_at: int = 0
    split_bus: bool = False

    def __post_init__(self):
        if self.audio_registers not in ("legacy", "dmg") or (
            self.audio_registers == "dmg" and not self.dmg_io
        ):
            raise ValueError("DMG audio register read-back requires the DMG I/O profile")
        if self.joypad_timing not in ("legacy", "dmg") or any(
            type(value) is not int or value
            for value in (self.joypad_select, self.joypad_requested, self.joypad_until)
        ):
            raise ValueError("joypad timing latches require a validated snapshot")
        if self.stat_timing not in ("legacy", "dmg") or (
            self.stat_timing == "dmg" and self.lcd_timing != "dmg"
        ):
            raise ValueError("DMG STAT timing requires the DMG LCD clock")
        if type(self.stat_write_mask) is not int or self.stat_write_mask:
            raise ValueError("STAT transient mask requires a validated snapshot")
        if self.stat_timing == "dmg" and (
            type(self.stat_write_until) is not int or self.stat_write_until
        ):
            raise ValueError("STAT transient deadline requires a validated snapshot")
        if type(self.split_bus) is not bool:
            raise ValueError("invalid split bus profile")
        if self.serial_timing not in ("fixed", "divider"):
            raise ValueError("invalid serial timing profile")
        if type(self.serial_outgoing) is not int or self.serial_outgoing not in (0, 1):
            raise ValueError("invalid serial output latch")
        if self.dma_timing not in ("legacy", "dmg", "dmg-cycle") or (
            self.dma_timing == "dmg-cycle" and (self.lcd_timing != "dmg" or not self.split_bus)
        ):
            raise ValueError("invalid DMA timing profile")
        if self.lcd_startup not in ("legacy", "dmg"):
            raise ValueError("invalid LCD startup profile")
        if type(self.startup_blank) is not bool or self.startup_blank:
            raise ValueError("LCD startup pending state requires a validated snapshot")
        if self.lcd_timing not in ("legacy", "dmg"):
            raise ValueError("invalid LCD timing profile")
        if (
            type(self.lcd_first_line) is not bool
            or self.lcd_first_line
            or type(self.ppu_hblank_at) is not int
            or self.ppu_hblank_at
        ):
            raise ValueError("LCD timing latches require a validated snapshot")

    @staticmethod
    def unused_io(address):
        return (
            address
            in (
                0xFF03,
                0xFF08,
                0xFF09,
                0xFF0A,
                0xFF0B,
                0xFF0C,
                0xFF0D,
                0xFF0E,
                0xFF15,
                0xFF1F,
                0xFF27,
                0xFF28,
                0xFF29,
            )
            or 0xFF4C <= address <= 0xFF7F
        )

    def initialize_io(self):
        if self.dmg_io:
            for address in range(0xFF00, 0xFF80):
                if self.unused_io(address):
                    self.mirror[address] = 255
            if self.audio_registers == "dmg":
                self.settle_audio()
            self.joypad_select = self.joypad_requested = self.mirror[0xFF00] & 0x30
            self.joypad(self.buttons)
            self.update_stat()

    def audio_value(self, address, value):
        """What a DMG returns when this sound register holds ``value``."""
        if address == 0xFF26:
            return value & 0x80 | 0x70
        if not self.mirror[0xFF26] & 0x80:
            return AUDIO_READBACK[address]  # sound off: cleared, writes ignored
        return value | AUDIO_READBACK[address]

    def settle_audio(self):
        """Replace retained written bytes by their read-back; idempotent."""
        for address in (0xFF26, *AUDIO_READBACK):
            self.emit(address, self.audio_value(address, self.mirror[address]), "io-feedback")

    def emit(self, address, value, source):
        value &= 255
        if self.mirror[address] != value:
            self.mirror[address] = value
            self.events.append(Event(self.cycle, address, value, source))

    def interrupt(self, bit, source):
        self.emit(0xFF0F, self.mirror[0xFF0F] | (1 << bit), source)

    def timer_signal(self):
        tac = self.mirror[0xFF07]
        return bool(tac & 4 and self.divider & (1 << [9, 3, 5, 7][tac & 3]))

    def increment_timer(self):
        if self.reload_delay or self.cycle < self.reload_until:
            return
        value = self.mirror[0xFF05]
        self.emit(0xFF05, (value + 1) & 255, "timer")
        if value == 255:
            self.reload_delay = 4

    def joypad(self, buttons):
        old = self.mirror[0xFF00] & 15
        self.buttons = buttons & 255
        if self.joypad_timing == "legacy":
            self.joypad_select = self.joypad_requested = self.mirror[0xFF00] & 0x30
        selected = self.joypad_select
        low = 15
        if not selected & 0x10:
            low &= ~(self.buttons & 15)
        if not selected & 0x20:
            low &= ~((self.buttons >> 4) & 15)
        self.emit(0xFF00, 0xC0 | self.joypad_requested | (low & 15), "joypad")
        if old & ~low & 15:
            self.interrupt(4, "joypad")

    def write(self, address, value, *, serial_edge=None):
        """Observe one compiled CPU bus write; this never supplies a CPU result."""
        address, value = address & 65535, value & 255
        if self.dmg_io and self.unused_io(address):
            return
        if address < 0x8000 or 0xFEA0 <= address < 0xFF00:
            return
        if 0xE000 <= address < 0xFE00:
            address -= 0x2000
        if address in (0xFF04, 0xFF07):
            old = self.timer_signal()
            if address == 0xFF04:
                serial_fall = bool(self.divider & 128)
                self.divider = 0
                self.emit(address, 0, "timer")
            else:
                self.emit(address, value, "timer")
            if old and not self.timer_signal():
                self.increment_timer()
            if address == 0xFF04 and self.serial_timing == "divider" and serial_fall:
                self.serial_master_edge(serial_edge)
        elif address == 0xFF05:
            if self.cycle >= self.reload_until:
                self.reload_delay = 0
                self.emit(address, value, "cpu-mirror")
        elif address == 0xFF06:
            self.mirror[address] = value
            if self.cycle < self.reload_until:
                self.emit(0xFF05, value, "timer-reload-write")
        elif address == 0xFF44:
            self.events.append(Event(self.cycle, address, self.mirror[address], "io-feedback"))
        elif address == 0xFF41:
            # The qualified profile holds the peripheral conflict for one T,
            # including that next PPU edge. Legacy keeps its original M-cycle.
            on = bool(self.mirror[0xFF40] & 128)
            precise = self.stat_timing == "dmg"
            self.stat_write_until = self.cycle + (1 if precise else 4) if on else 0
            self.stat_write_mask = (
                0x58
                if precise and not self.lcd_first_line and (
                    0 < self.ly < 144 and self.lcd_dot == 0
                    or self.ly == 153 and self.lcd_dot == 457
                ) and self.mirror[0xFF41] & 0x28 == 8
                else 0x78
            ) if on else 0
            # No CPU read can share its own write edge. Keep requested readback;
            # the transient mask belongs only to the shared interrupt circuit.
            self.emit(address, (self.mirror[address] & 7) | (value & 0x78) | 0x80, "ppu")
            self.update_stat(io_write=precise)
        elif address == 0xFF40:
            was_on = bool(self.mirror[address] & 128)
            if self.dma_timing == "dmg-cycle" and self.mirror[address] & 2 and not value & 2:
                self.abort_object_fetches()
            self.emit(address, value, "cpu-mirror")
            if was_on and not value & 128:
                if self.lcd_timing == "dmg":
                    self.window_off_phase = 0
                self.lcd_dot, self.ly, self.stat_line = 0, 0, False
                self.stat_write_until = 0
                self.stat_write_mask = 0
                self.window_line = 0
                self.window_y_triggered = False
                self.window_bg_shift = 0
                self.window_check_at = 0
                self.line_sprites = []
                self.object_fetches = []
                self.object_reads, self.object_rows = [], {}
                self.ppu_x = 0
                self.ppu_hidden = 0
                self.line_scx_fine = 0
                self.frame_pixels = bytearray(160 * 144)
                self.emit(0xFF44, 0, "ppu")
            if was_on != bool(value & 128):
                self.startup_blank = bool(value & 128) and self.lcd_startup == "dmg"
                self.lcd_first_line = bool(value & 128) and self.lcd_timing == "dmg"
                self.ppu_hblank_at = 0
                if value & 128 and self.lcd_timing == "legacy":
                    self.window_y_triggered = self.ly == self.mirror[0xFF4A]
                self.update_stat()
            self.schedule_window_check()
        elif address == 0xFF46:
            self.mirror[address] = value
            if self.dma_timing in ("dmg", "dmg-cycle"):
                # Restart replaces the data pipeline immediately while keeping
                # an already occupied bus blocked during the new warmup.
                self.dma_wait_active = bool(
                    self.dma_index < 160
                    or self.dma_tail
                    or self.dma_wait_active
                    or self.dma_pending_source is not None
                )
                self.dma_index, self.dma_dot, self.dma_tail = 160, 0, 0
            # The original profiles sample at M boundaries. The separate
            # per-T profile observes the first byte two T earlier, at +6.
            self.dma_pending_source = value << 8
            self.dma_start_cycle = self.cycle + (6 if self.dma_timing == "dmg-cycle" else 8)
            if self.dma_timing == "dmg-cycle":
                self.update_stat()
        elif address == 0xFF02:
            if self.serial_timing == "divider":
                # SC resets the count before clocking the *old* control value.
                self.serial_bits = 0
                if self.serial_master_clock:
                    self.serial_master_edge(serial_edge)
                self.mirror[address] = value | 0x7E
                if value & 0x81 == 0x81:
                    self.serial_outgoing = self.mirror[0xFF01] >> 7
            else:
                self.mirror[address] = value
            if value & 128 and self.serial_timing == "fixed":
                self.serial_bits, self.serial_dot = 0, 0
        elif address == 0xFF00:
            requested = value & 0x30
            if self.joypad_timing == "legacy":
                self.mirror[address] = (self.mirror[address] & 0xCF) | requested
                self.joypad(self.buttons)
            elif self.joypad_select != requested:
                # Requested row bits read back immediately. The physical rows
                # pass through their AND combination until DMG-B settling ends.
                if self.joypad_until:
                    self.joypad_select = self.joypad_requested
                previous = self.joypad_select
                self.joypad_requested = requested
                transition = previous >> 4 | requested >> 2
                delay = {0x4: 24, 0x6: 24, 0x8: 12, 0x9: 12,
                         0xC: 24, 0xD: 12, 0xE: 24}.get(transition, 0)
                self.joypad_until = max(self.joypad_until, self.cycle + delay) if (
                    self.joypad_until or delay
                ) else 0
                self.joypad_select = requested & previous if self.joypad_until else requested
                self.joypad(self.buttons)
        elif self.audio_registers == "dmg" and address in AUDIO_READBACK:
            # The CPU stored its own byte; the common correction below returns
            # the hardware read-back to it as a logged host input.
            if address == 0xFF26 and not value & 0x80:
                self.mirror[address] = 0x70
                for other, cleared in AUDIO_READBACK.items():
                    if other != 0xFF26:
                        self.emit(other, cleared, "io-feedback")
            else:
                self.mirror[address] = self.audio_value(address, value)
        else:
            self.mirror[address] = value
            if address == 0xFF45:
                self.update_stat(io_write=self.stat_timing == "dmg")
            elif address == 0xFF4A:
                self.schedule_window_check()

        if 0xFF00 <= address < 0xFF80 and self.mirror[address] != value:
            correction = Event(self.cycle, address, self.mirror[address], "io-feedback")
            if not self.events or (
                self.events[-1].cycle,
                self.events[-1].address,
                self.events[-1].value,
            ) != (correction.cycle, correction.address, correction.value):
                self.events.append(correction)

    def update_stat(self, *, io_write=False):
        on = bool(self.mirror[0xFF40] & 128)
        mode = 1 if self.ly >= 144 else 2 if self.lcd_dot < 80 else 3 if self.ppu_x < 160 else 0
        irq_mode = mode
        if self.lcd_timing == "dmg":
            dot = self.lcd_dot
            if self.ly == 153:
                mode = 0 if dot == 457 else 1
                irq_mode = 1
            elif self.ly >= 144:
                mode = 0 if self.ly == 144 and dot < 3 else 1
                irq_mode = mode
            else:
                start = int(self.ly != 0)
                mode = (
                    0
                    if dot < start or self.lcd_first_line and dot < 80
                    else 2
                    if dot < 80 + start
                    else 3
                    if self.ppu_x < 160
                    else 0
                )
                # OAM IRQ precedes mode-2 readback and is only a pulse.
                irq_mode = (
                    2
                    if self.ly and dot == 0
                    else -1
                    if mode == 2 or self.lcd_first_line and dot < 80
                    else 3
                    if mode == 0 and self.cycle < self.ppu_hblank_at and not io_write
                    else mode
                )
        if not on:
            mode = 0
        if mode == 2 and self.dma_timing == "dmg-cycle" and self.dma_ppu_active():
            # DMA hides OAM mode readback, while the independent IRQ circuit
            # retains its own mode. Warmup and the final bus tail count here.
            mode = 0
        if self.lcd_timing == "dmg" and (not on or self.lcd_first_line and self.lcd_dot < 2):
            # LCD-off writes do not evaluate LY=LYC. Enable evaluates it at T=2.
            self.emit(0xFF41, (self.mirror[0xFF41] & 0x7C) | 0x80, "ppu")
            self.stat_line = False
            return
        comparison = self.mirror[0xFF44]
        if (
            on
            and self.lcd_timing == "dmg"
            and (
                0 < self.ly < 144
                and self.lcd_dot == 0
                or self.ly == 143
                and self.lcd_dot >= 453
                or 144 <= self.ly < 153
                and (self.lcd_dot < 2 or self.lcd_dot >= 454)
            )
        ):
            comparison = None
        if on and self.ly == 153:
            # DMG-B: LY readback changes before the comparator switches to 0.
            # Unavailable comparisons clear STAT.2 but retain the IRQ latch.
            comparison = 153 if 4 <= self.lcd_dot < 6 else 0 if self.lcd_dot >= 10 else None
        coincidence = comparison is not None and comparison == self.mirror[0xFF45]
        if comparison is not None:
            self.lyc_line = coincidence
        stat = (self.mirror[0xFF41] & 0x78) | 0x80 | mode | (int(coincidence) << 2)
        self.emit(0xFF41, stat, "ppu")
        transient = self.cycle < self.stat_write_until or (
            self.stat_timing == "dmg" and self.stat_write_until
            and self.stat_write_until == self.cycle
        )
        enables = (self.stat_write_mask or 0x78) if transient else stat & 0x78
        line = on and bool(
            (irq_mode == 0 and enables & 8)
            or (irq_mode == 1 and enables & 16)
            or (irq_mode == 2 and enables & 32)
            or (self.lyc_line and enables & 64)
        )
        if line and not self.stat_line:
            self.interrupt(1, "ppu")
        self.stat_line = line

    def serial_clock_edge(self):
        """Declared 512-T clock ABI; silicon reset/divider phase is unqualified."""
        if self.serial_timing != "fixed":
            raise ValueError("fixed serial clock driver cannot advance divider timing")
        if self.mirror[0xFF02] & 0x81 != 0x81:
            return False
        self.serial_dot += 1
        if self.serial_dot < 512:
            return False
        self.serial_dot = 0
        return True

    def serial_master_edge(self, transport=None):
        """DMG divider/SC edge; an explicit cable transports the sampled bits."""
        self.serial_master_clock = not self.serial_master_clock
        if not self.serial_master_clock and self.mirror[0xFF02] & 0x81 == 0x81:
            if transport is None:
                self.serial_shift(1)
            else:
                transport(self)

    def serial_shift(self, incoming):
        if not self.mirror[0xFF02] & 128:
            return
        self.emit(0xFF01, (self.mirror[0xFF01] << 1) | incoming, "serial")
        self.serial_bits += 1
        if self.serial_bits == 8:
            self.emit(0xFF02, self.mirror[0xFF02] & 127, "serial")
            self.interrupt(3, "serial")
            if self.serial_timing == "divider":
                self.serial_bits = 0
        elif self.serial_timing == "divider" and self.mirror[0xFF02] & 1:
            self.serial_outgoing = self.mirror[0xFF01] >> 7

    def schedule_window_check(self):
        if self.lcd_timing != "dmg" or not self.mirror[0xFF40] & 128 or self.window_y_triggered:
            self.window_check_at = 0
            return
        # DMG comparison strobes every four T relative to LCD enable. The
        # short line 0 and delayed public LY edges determine its current phase.
        phase = self.lcd_dot + (
            0 if self.lcd_first_line or self.ly >= 144 else 2 if self.ly == 0 else 1
        )
        delay = 4 - ((phase + 1) & 3)
        if self.lcd_first_line and self.lcd_dot == 0:
            # A strobe one T after enable precedes the startup latch reset.
            # Otherwise the restarted display clock reaches its strobe at +3.
            delay = 1 if self.window_off_phase == 2 else 3
        self.window_check_at = self.cycle + delay

    def check_window_write(self):
        if self.window_y_triggered:
            self.window_check_at = 0
        elif self.window_check_at == self.cycle:
            self.window_check_at = 0
            comparison = self.mirror[0xFF44]
            if (
                0 < self.ly < 144 and self.lcd_dot == 0
                or self.ly == 143 and self.lcd_dot >= 453
                or 144 <= self.ly < 153 and (self.lcd_dot < 2 or self.lcd_dot >= 454)
            ):
                comparison = None
            if self.ly == 153:
                comparison = 153 if 4 <= self.lcd_dot < 6 else 0 if self.lcd_dot >= 10 else None
            if self.mirror[0xFF40] & 32 and comparison == self.mirror[0xFF4A]:
                self.window_y_triggered = True

    def tick(self, cycles, *, serial=True, serial_edge=None):
        divider_serial = self.serial_timing == "divider"
        if not serial and divider_serial:
            raise ValueError("divider serial profile currently requires a disconnected cable")
        start = len(self.events)
        for _ in range(cycles):
            self.cycle += 1
            if self.reload_delay:
                self.reload_delay -= 1
                if not self.reload_delay:
                    self.reload_until = self.cycle + 4
                    self.emit(0xFF05, self.mirror[0xFF06], "timer-reload")
                    self.interrupt(2, "timer-reload")
            old = self.timer_signal()
            serial_fall = divider_serial and self.divider & 255 == 255
            self.divider = (self.divider + 1) & 65535
            self.emit(0xFF04, self.divider >> 8, "timer")
            if old and not self.timer_signal():
                self.increment_timer()
            if self.joypad_until and self.cycle == self.joypad_until:
                self.joypad_until = 0
                self.joypad_select = self.joypad_requested
                self.joypad(self.buttons)
            # Attribute fetch observes the old DMA word on a coincident copy
            # edge; external OAM observation sees the copy after this T.
            if self.object_fetches:
                # Same-X rows are queued together, but object enable is tested
                # again when each row enters the fetch loop, one T before its
                # attribute latch. The preceding completed row still overlays.
                if (
                    not self.mirror[0xFF40] & 2 and not self.object_reads
                    and min(cycle for cycle, _ in self.object_fetches) == self.cycle + 1
                    and any(
                        row[1] is not None and obj[1] - 8 == self.ppu_x
                        for index, row in self.object_rows.items()
                        for i, obj in self.line_sprites if i == index
                    )
                ):
                    self.discard_object_fetches()
                pending = []
                for cycle, index in self.object_fetches:
                    if cycle == self.cycle:
                        self.latch_object(index)
                    else:
                        pending.append((cycle, index))
                self.object_fetches = pending
            if self.object_reads:
                pending = []
                for cycle, index, lane in self.object_reads:
                    if cycle == self.cycle:
                        self.latch_object_data(index, lane)
                    else:
                        pending.append((cycle, index, lane))
                self.object_reads = pending
            if self.dma_tail:
                self.dma_tail -= 1
            if self.dma_index < 160:
                self.dma_dot += 1
                if self.dma_dot == 4:
                    self.dma_copy()
            if self.dma_pending_source is not None and self.cycle == self.dma_start_cycle:
                self.dma_source, self.dma_index, self.dma_dot = self.dma_pending_source, 0, 0
                self.dma_pending_source = None
                self.dma_wait_active = False
                if self.dma_timing in ("dmg", "dmg-cycle"):
                    self.dma_copy()
            if (
                self.stat_timing == "legacy" and self.stat_write_until
                and self.cycle >= self.stat_write_until
            ):
                self.stat_write_until = 0
                self.stat_write_mask = 0
                self.update_stat()
            if self.mirror[0xFF40] & 128:
                self.tick_ppu()
            elif self.lcd_timing == "dmg":
                self.window_off_phase = (self.window_off_phase + 1) & 3
            if self.window_check_at:
                self.check_window_write()
            if (
                self.stat_timing == "dmg" and self.stat_write_until
                and self.cycle >= self.stat_write_until
            ):
                self.stat_write_until = self.stat_write_mask = 0
                self.update_stat(io_write=True)
            if divider_serial:
                if serial_fall:
                    self.serial_master_edge(serial_edge)
            elif serial and self.serial_clock_edge():
                # A disconnected cable pulls the input high. A linked driver
                # disables this path and relays both peers' outgoing bits.
                self.serial_shift(1)
        return self.events[start:]

    def bus_flags(self):
        mode = self.mirror[0xFF41] & 3 if self.mirror[0xFF40] & 128 else 0
        dma = self.dma_index < 160 or self.dma_tail > 0 or self.dma_wait_active
        if self.split_bus:
            vr, vw = mode == 3, mode == 3
            ore, ow = mode in (2, 3), mode in (2, 3)
            if self.lcd_timing == "dmg" and self.mirror[0xFF40] & 128:
                dot = self.lcd_dot
                if self.ly < 144:
                    offset = int(self.ly != 0)
                    if self.lcd_first_line:
                        ore = vr = vw = dot >= 80 and self.ppu_x < 160
                        ow = dot >= 78 and self.ppu_x < 160
                    else:
                        ore = dot < 80 + offset or self.ppu_x < 160
                        ow = 1 <= dot < 76 + offset or dot >= 80 + offset and self.ppu_x < 160
                        if self.ly == 0 and dot == 0:
                            ow = True
                        vr = dot >= 76 + offset and self.ppu_x < 160
                        vw = dot >= 80 + offset and self.ppu_x < 160
                elif self.ly == 153 and dot == 457:
                    ore, ow = True, False
            return (
                128 | int(dma) | (int(vr) << 1) | (int(ore) << 2) | (int(vw) << 3) | (int(ow) << 4)
            )
        return int(dma) | (int(mode == 3) << 1) | (int(mode in (2, 3)) << 2)

    def dma_copy(self):
        self.emit(
            0xFE00 + self.dma_index,
            self.mirror[self.dma_address(self.dma_source, self.dma_index)],
            "dma",
        )
        self.dma_index += 1
        self.dma_dot = 0
        if self.dma_timing in ("dmg", "dmg-cycle") and self.dma_index == 160:
            self.dma_tail = 4

    def dma_ppu_active(self):
        if self.dma_timing == "dmg-cycle":
            return bool(self.dma_pending_source is not None or self.dma_index < 160 or self.dma_tail)
        return self.dma_index < 160

    def latch_object(self, index):
        # DMG OAM selection retains Y/X. Tile/flags are read later, during
        # fetch, from the current DMA word when the data pipeline is active.
        base = index * 4 + 2
        if 0 < self.dma_index < 160:
            base = self.dma_index & ~1
        tile, flags = self.mirror[0xFE00 + base:0xFE02 + base]
        self.line_sprites = [
            (i, (obj[0], obj[1], tile, flags)) if i == index else (i, obj)
            for i, obj in self.line_sprites
        ]
        self.object_rows[index] = (None, None)
        self.object_reads.extend((self.cycle + 2 + 2 * lane, index, lane) for lane in (0, 1))

    def latch_object_data(self, index, lane):
        sy, _, tile, flags = next(obj for i, obj in self.line_sprites if i == index)
        height = 16 if self.mirror[0xFF40] & 4 else 8
        row = (self.ly - sy) & (height - 1)
        if flags & 64:
            row ^= height - 1
        address = 0x8000 + (tile & (254 if height == 16 else 255)) * 16 + row * 2 + lane
        values = list(self.object_rows[index])
        values[lane] = self.mirror[address]
        self.object_rows[index] = tuple(values)

    def abort_object_fetches(self):
        # Retain unsupported initial-refill paths and completed queued overlays.
        # Explicit hidden-pixel progress permits the nonzero clipped path.
        if not self.ppu_hidden and self.ppu_x == 0 and any(obj[1] < 8 for _, obj in self.line_sprites):
            return
        for index, row in self.object_rows.items():
            left = next(obj[1] - 8 for i, obj in self.line_sprites if i == index)
            if row[1] is not None and left <= self.ppu_x < left + 8:
                return
        self.discard_object_fetches()

    def discard_object_fetches(self):
        discarded = {index for _, index in self.object_fetches}
        discarded.update(index for _, index, _ in self.object_reads)
        if discarded:
            self.line_sprites = [(i, obj) for i, obj in self.line_sprites if i not in discarded]
            for index in discarded:
                self.object_rows.pop(index, None)
            self.object_fetches, self.object_reads = [], []
            self.ppu_stall = 0

    @staticmethod
    def dma_address(source, index):
        # DMG DMA decodes E000-FFFF as C000-DFFF, including FE/FF sources.
        address = source + index
        return address - 0x2000 if address >= 0xE000 else address

    @staticmethod
    def cpu_accessible(address, flags, write=False):
        if flags & 1 and not (0xFF80 <= address < 0xFFFF or write and address == 0xFF46):
            return False
        vram, oam = (8, 16) if write and flags & 128 else (2, 4)
        return not (
            flags & vram
            and 0x8000 <= address < 0xA000
            or flags & oam
            and 0xFE00 <= address < 0xFF00
        )

    def objects(self, y):
        height = 16 if self.mirror[0xFF40] & 4 else 8
        found = []
        for i in range(40):
            obj = tuple(self.mirror[0xFE00 + 4 * i : 0xFE04 + 4 * i])
            if 0 <= y - (obj[0] - 16) < height:
                found.append((i, obj))
                if len(found) == 10:
                    break
        return found

    def pixel(
        self,
        x,
        y,
        objects,
        window_y=None,
        window_active=None,
        background_x=None,
        blank_background=False,
        latched_objects=False,
    ):
        m = self.mirror
        lcdc = m[0xFF40]
        color = 0
        if lcdc & 1 and not blank_background:
            window = (
                bool(lcdc & 32 and y >= m[0xFF4A] and x >= m[0xFF4B] - 7)
                if window_active is None
                else window_active
            )
            xx, yy = (
                (x - m[0xFF4B] + 7, y - m[0xFF4A] if window_y is None else window_y)
                if window
                else (
                    (x + m[0xFF43]) & 255 if background_x is None else background_x,
                    (y + m[0xFF42]) & 255,
                )
            )
            tile = m[
                (0x9C00 if lcdc & (64 if window else 8) else 0x9800) + (yy // 8) * 32 + xx // 8
            ]
            base = (
                0x8000 + tile * 16
                if lcdc & 16
                else 0x9000 + (tile - 256 if tile & 128 else tile) * 16
            )
            low, high = m[base + (yy & 7) * 2 : base + (yy & 7) * 2 + 2]
            bit = 7 - (xx & 7)
            color = ((low >> bit) & 1) | (((high >> bit) & 1) << 1)
        shade = (m[0xFF47] >> (2 * color)) & 3 if lcdc & 1 else 0
        if lcdc & 2:
            for index, (sy, sx, tile, attr) in sorted(objects, key=lambda o: (o[1][1], o[0])):
                dx = x - (sx - 8)
                dy = y - (sy - 16)
                height = 16 if lcdc & 4 else 8
                if not 0 <= dx < 8:
                    continue
                if attr & 32:
                    dx = 7 - dx
                if attr & 64:
                    dy = height - 1 - dy
                if height == 16:
                    tile = (tile & 254) + dy // 8
                base = 0x8000 + tile * 16 + (dy & 7) * 2
                if latched_objects and index in self.object_rows:
                    low, high = self.object_rows[index]
                    if low is None or high is None:
                        continue
                else:
                    low, high = m[base : base + 2]
                sprite = ((low >> (7 - dx)) & 1) | (((high >> (7 - dx)) & 1) << 1)
                if not sprite:
                    continue
                if not (attr & 128 and color):
                    shade = (m[0xFF49 if attr & 16 else 0xFF48] >> (2 * sprite)) & 3
                break
        return shade

    def tick_ppu(self):
        self.lcd_dot += 1
        m = self.mirror
        precise = self.lcd_timing == "dmg"
        if precise and self.lcd_first_line and self.lcd_dot == 2:
            self.window_y_triggered = False
        if precise and self.ly == 153 and self.lcd_dot == 454:
            # The internal frame boundary precedes public LY's mode-2 edge.
            self.window_y_triggered = bool(m[0xFF40] & 32 and m[0xFF4A] == 0)
        if (
            precise and 0 < self.ly < 144 and self.lcd_dot == 1
            and m[0xFF40] & 32 and self.ly == m[0xFF4A]
        ):
            self.window_y_triggered = True
        dot = self.lcd_dot - int(precise and 0 < self.ly < 144)
        if self.ly < 144:
            if 0 < dot <= 80 and dot % 2 == 0 and not self.lcd_first_line:
                i = dot // 2 - 1
                obj = tuple(m[0xFE00 + 4 * i : 0xFE04 + 4 * i])
                if (
                    not self.dma_ppu_active()
                    and len(self.line_sprites) < 10
                    and 0 <= self.ly - (obj[0] - 16) < (16 if m[0xFF40] & 4 else 8)
                ):
                    self.line_sprites.append((i, obj))
            if dot == 80:
                self.ppu_x = 0
                self.line_scx_fine = m[0xFF43] & 7
                # Separate warmup from the eight discarded FIFO pixels so a
                # left-clipped object can pause, then abort, before visible x=0.
                self.ppu_hidden = 8 if (
                    self.dma_timing == "dmg-cycle" and not m[0xFF40] & 32
                    and any(0 < obj[1] < 8 for _, obj in self.line_sprites)
                    and not any(obj[1] == 0 for _, obj in self.line_sprites)
                ) else 0
                self.ppu_stall = (4 if self.ppu_hidden else 12) + self.line_scx_fine
                self.sprite_done = set()
                self.considered_tiles = set()
                self.window_started = False
                self.window_bg_shift = 0
                self.update_stat()
            elif dot > 80 and self.ppu_x < 160:
                if self.ppu_stall:
                    self.ppu_stall -= 1
                else:
                    stall = 0
                    x = -self.ppu_hidden if self.ppu_hidden else self.ppu_x
                    window = bool(
                        m[0xFF40] & 0x21 == 0x21 and self.window_y_triggered and x >= m[0xFF4B] - 7
                    )
                    if window and not self.window_started:
                        self.window_started = True
                        stall += 6
                    if m[0xFF40] & 2:
                        for i, obj in sorted(self.line_sprites, key=lambda o: (o[1][1], o[0])):
                            left = obj[1] - 8
                            if i in self.sprite_done or (left if self.ppu_hidden else max(0, left)) != x:
                                continue
                            self.sprite_done.add(i)
                            xx = (
                                left - m[0xFF4B] + 7
                                if window
                                else (left + (m[0xFF43] & 248) + self.line_scx_fine) & 255
                            )
                            tile = (window, xx // 8)
                            stall += (
                                11
                                if obj[1] == 0
                                else 6
                                + (max(0, 5 - (xx & 7)) if tile not in self.considered_tiles else 0)
                            )
                            if self.dma_timing == "dmg-cycle":
                                self.object_fetches.append((self.cycle + stall - 5, i))
                            self.considered_tiles.add(tile)
                    if stall:
                        self.ppu_stall = stall - 1
                    elif self.ppu_hidden:
                        self.ppu_hidden -= 1
                        # Objects passed while disabled cannot restart at visible x=0.
                        self.line_sprites = [
                            (i, obj) for i, obj in self.line_sprites
                            if i in self.sprite_done or obj[1] - 8 > x
                        ]
                    else:
                        # DMG window-disable insertion at a BG tile boundary.
                        # The inserted color ID is 0; objects still composite
                        # against that ID and subsequent BG pixels shift right.
                        inserted = bool(
                            m[0xFF40] & 0x21 == 1
                            and self.window_y_triggered
                            and not self.window_bg_shift
                            and x == m[0xFF4B] - 7
                            and (x + self.line_scx_fine) % 8 == 0
                        )
                        if inserted:
                            self.window_bg_shift = 1
                        self.frame_pixels[self.ly * 160 + x] = self.pixel(
                            x,
                            self.ly,
                            self.line_sprites,
                            self.window_line,
                            window,
                            (x + (m[0xFF43] & 248) + self.line_scx_fine - self.window_bg_shift)
                            & 255,
                            blank_background=inserted,
                            latched_objects=self.dma_timing == "dmg-cycle",
                        )
                        self.ppu_x += 1
                        if self.ppu_x == 160:
                            if precise:
                                self.ppu_hblank_at = self.cycle + 1
                            if self.window_started:
                                self.window_line += 1
                            self.update_stat()
        if self.ly == 153 and self.lcd_dot == 4:
            self.emit(0xFF44, 0, "ppu")
            self.update_stat()
        elif self.ly == 153 and self.lcd_dot in (6, 10):
            self.update_stat()
        if precise and self.ly == 144 and self.lcd_dot == 3:
            if not self.stat_line and m[0xFF41] & 32:
                self.interrupt(1, "ppu")
            self.capture_vblank()
        line_length = (
            (
                453
                if self.lcd_first_line
                else 455
                if self.ly in (0, 143)
                else 458
                if self.ly == 153
                else 456
            )
            if precise
            else 456
        )
        if self.lcd_dot == line_length:
            self.lcd_dot = 0
            self.ly = (self.ly + 1) % 154
            self.lcd_first_line = False
            self.emit(0xFF44, self.ly, "ppu")
            self.line_sprites = []
            self.object_fetches = []
            self.object_reads, self.object_rows = [], {}
            self.sprite_done = set()
            self.ppu_hidden = 0
            self.ppu_x = 0
            if self.ly == 144:
                if not precise:
                    self.window_y_triggered = False
                self.window_bg_shift = 0
                if precise:
                    if not self.stat_line and m[0xFF41] & 32:
                        self.interrupt(1, "ppu")
                else:
                    self.capture_vblank()
            elif self.ly == 0:
                self.completed_frames += 1
                self.frame_cycles.append(self.cycle)
                self.window_line = 0
                self.frame_pixels = bytearray(160 * 144)
                if not precise:
                    self.window_y_triggered = False
            if (
                self.ly < 144
                and self.ly == m[0xFF4A]
                and (not precise or self.ly == 0 and m[0xFF40] & 32)
            ):
                # DMG WY comparison requires window enable; a match already
                # latched while enabled survives a later disable.
                self.window_y_triggered = True
            if precise and self.ly == 0 and not self.stat_line and m[0xFF41] & 32:
                self.interrupt(1, "ppu")
            self.update_stat()
        if precise:
            self.update_stat()

    def capture_vblank(self):
        self.interrupt(0, "ppu-vblank")
        self.last_frame = bytes(160 * 144) if self.startup_blank else bytes(self.frame_pixels)
        self.startup_blank = False
        self.frame_hashes.append(hashlib.sha256(self.last_frame).hexdigest())

    def render(self):
        """Static diagnostic view, distinct from the progressively captured frame."""
        if not self.mirror[0xFF40] & 128:
            return bytes(160 * 144)
        result = bytearray()
        for y in range(144):
            objects = self.objects(y)
            result.extend(self.pixel(x, y, objects) for x in range(160))
        return bytes(result)

    def snapshot(self):
        return {"version": 24, "state": copy.deepcopy(self.__dict__)}

    def speculative_snapshot(self):
        """Local tick rollback; immutable history entries are append-only.

        This is not a serialized snapshot. Keep the original history lists and
        their lengths, but copy every other mutable field before speculation.
        """
        history = ("events", "frame_hashes", "frame_cycles")
        state = {
            name: value if name in history else copy.deepcopy(value)
            for name, value in self.__dict__.items()
        }
        return state, {name: len(state[name]) for name in history}

    def rewind_speculation(self, saved):
        state, lengths = saved
        for name, length in lengths.items():
            del state[name][length:]
        self.__dict__ = state

    @staticmethod
    def check_snapshot(snapshot):
        if snapshot["version"] not in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24):
            raise ValueError("incompatible peripheral snapshot")
        if snapshot["version"] == 6 and snapshot["state"]["mirror"][0xFF02] & 128:
            raise ValueError("legacy active serial snapshot requires its original clock driver")
        state = snapshot["state"]
        audio = state.get("audio_registers", "legacy")
        sound_on = state["mirror"][0xFF26] & 0x80
        if (
            audio not in ("legacy", "dmg")
            or snapshot["version"] < 24 and audio != "legacy"
            or snapshot["version"] >= 24 and "audio_registers" not in state
            or audio == "dmg" and (
                not state.get("dmg_io")
                or state["mirror"][0xFF26] & 0x7F != 0x70
                or any(
                    state["mirror"][address] & unreadable != unreadable
                    or not sound_on and state["mirror"][address] != unreadable
                    for address, unreadable in AUDIO_READBACK.items()
                    if address != 0xFF26
                )
            )
        ):
            raise ValueError("invalid audio register profile or read-back state")
        row = state["mirror"][0xFF00] & 0x30
        profile = state.get("joypad_timing", "legacy")
        selected, requested, until = (
            state.get("joypad_select", row),
            state.get("joypad_requested", row),
            state.get("joypad_until", 0),
        )
        if (
            profile not in ("legacy", "dmg")
            or any(type(v) is not int or v not in (0, 0x10, 0x20, 0x30)
                   for v in (selected, requested))
            or type(until) is not int
            or until != 0 and not state["cycle"] < until <= state["cycle"] + 24
            or profile == "dmg" and (requested != row or not until and selected != requested)
            or until and (profile != "dmg" or selected & requested != selected)
            or snapshot["version"] < 22 and (profile != "legacy" or until)
            or snapshot["version"] >= 22 and not {
                "joypad_timing", "joypad_select", "joypad_requested", "joypad_until"
            } <= state.keys()
        ):
            raise ValueError("invalid joypad timing profile or settling latch")
        pending_wy = state.get("window_check_at", 0)
        off_phase = state.get("window_off_phase", 0)
        if (
            snapshot["version"] >= 21 and "window_off_phase" not in state
            or type(off_phase) is not int or not 0 <= off_phase < 4
        ):
            raise ValueError("invalid window off-clock phase")
        if snapshot["version"] < 21 and off_phase:
            raise ValueError("legacy snapshot cannot carry window off-clock phase")
        if (
            snapshot["version"] >= 21 and "window_check_at" not in state
            or type(pending_wy) is not int
            or pending_wy != 0 and not state["cycle"] < pending_wy <= state["cycle"] + 4
            or pending_wy and (
                state.get("lcd_timing") != "dmg"
                or not state["mirror"][0xFF40] & 128
                or state["window_y_triggered"]
            )
        ):
            raise ValueError("invalid pending WY comparison")
        if snapshot["version"] < 21 and pending_wy:
            raise ValueError("legacy snapshot cannot carry pending WY comparison")
        hidden = state.get("ppu_hidden", 0)
        if (
            snapshot["version"] >= 20 and "ppu_hidden" not in state
            or type(hidden) is not int or not 0 <= hidden <= 8
            or hidden and (
                snapshot["version"] < 20 or state.get("dma_timing") != "dmg-cycle"
                or not state["mirror"][0xFF40] & 128 or state["ly"] >= 144
                or state["ppu_x"] != 0 or state["lcd_dot"] < 80
            )
            or snapshot["version"] < 20 and state.get("dma_timing") == "dmg-cycle"
            and state["mirror"][0xFF40] & 128 and state["ly"] < 144
            and state["lcd_dot"] - int(0 < state["ly"] < 144) >= 80
            and state["ppu_x"] == 0
            and not state["mirror"][0xFF40] & 32
            and not any(obj[1] == 0 for _, obj in state["line_sprites"])
            and any(0 < obj[1] < 8 for _, obj in state["line_sprites"])
        ):
            raise ValueError("invalid or legacy active clipped object progress")
        rows, reads = state.get("object_rows", {}), state.get("object_reads", [])
        selected = {i for i, _ in state["line_sprites"]}
        if (
            type(rows) is not dict or type(reads) is not list
            or snapshot["version"] >= 19 and not {"object_rows", "object_reads"} <= state.keys()
            or any(
                type(index) is not int or index not in selected or index not in state["sprite_done"]
                or type(row) is not tuple or len(row) != 2
                or any(v is not None and (type(v) is not int or not 0 <= v < 256) for v in row)
                or row[1] is not None and row[0] is None
                for index, row in rows.items()
            )
            or any(
                type(item) is not tuple or len(item) != 3
                or type(item[0]) is not int or not state["cycle"] < item[0] <= state["cycle"] + 4
                or type(item[1]) is not int or item[1] not in rows
                or type(item[2]) is not int or item[2] not in (0, 1)
                for item in reads
            )
        ):
            raise ValueError("invalid object data fetch latches")
        pending = {(index, lane) for _, index, lane in reads}
        missing = {(index, lane) for index, row in rows.items() for lane in (0, 1) if row[lane] is None}
        if (
            len(pending) != len(reads) or pending != missing
            or any(
                len(pair := sorted((lane, cycle) for cycle, i, lane in reads if i == index)) == 2
                and pair[1][1] != pair[0][1] + 2
                for index in rows
            )
            or (rows or reads) and (
                snapshot["version"] < 19 or state.get("dma_timing") != "dmg-cycle"
                or not state["mirror"][0xFF40] & 128 or state["ly"] >= 144
            )
            or reads and (not state["ppu_stall"] or state["ppu_x"] >= 160)
        ):
            raise ValueError("invalid or legacy active object data fetch")
        fetches = state.get("object_fetches", [])
        if (
            type(fetches) is not list
            or snapshot["version"] >= 18 and "object_fetches" not in state
            or any(
                type(item) is not tuple or len(item) != 2
                or type(item[0]) is not int or not state["cycle"] < item[0] <= state["cycle"] + 120
                or type(item[1]) is not int or not 0 <= item[1] < 40
                or item[1] not in state["sprite_done"]
                or item[1] not in {i for i, _ in state["line_sprites"]}
                for item in fetches
            )
            or len({item[1] for item in fetches}) != len(fetches)
            or fetches and (
                snapshot["version"] < 18 or state.get("dma_timing") != "dmg-cycle"
                or not state["mirror"][0xFF40] & 128 or not state["ppu_stall"]
                or state["ly"] >= 144 or state["ppu_x"] >= 160
            )
            or snapshot["version"] < 18 and state.get("dma_timing") == "dmg-cycle"
            and state["sprite_done"] and state["ly"] < 144 and state["mirror"][0xFF40] & 128
        ):
            raise ValueError("invalid or legacy active object fetch timing")
        if snapshot["version"] < 19 and state.get("dma_timing") == "dmg-cycle" and (
            state["sprite_done"] and state["ly"] < 144 and state["mirror"][0xFF40] & 128
        ):
            raise ValueError("legacy active object data fetch cannot be reconstructed")
        if snapshot["version"] >= 19 and state.get("dma_timing") == "dmg-cycle" and (
            set(rows) != (selected & state["sprite_done"]) - {i for _, i in fetches}
            or any(lane == 1 and deadline > state["cycle"] + 2 and rows[index][0] is not None
                   for deadline, index, lane in reads)
        ):
            raise ValueError("missing or mistimed object data fetch latches")
        if state.get("dma_timing") == "dmg-cycle" and (
            snapshot["version"] < 17 or state.get("lcd_timing") != "dmg"
            or state.get("split_bus") is not True
            or type(state.get("dma_dot")) is not int or not 0 <= state["dma_dot"] < 4
            or type(state.get("dma_index")) is not int or not 1 <= state["dma_index"] <= 160
            or state.get("dma_pending_source") is not None and (
                type(state["dma_pending_source"]) is not int
                or not 0 <= state["dma_pending_source"] <= 0xFF00
                or state["dma_pending_source"] & 255
                or type(state.get("dma_start_cycle")) is not int
                or not state["cycle"] < state["dma_start_cycle"] <= state["cycle"] + 6
                or state["dma_index"] != 160 or state["dma_dot"] != 0
            )
        ):
            raise ValueError("invalid per-T DMA timing or pending pipeline")
        if snapshot["version"] >= 16:
            profile, mask, until = (
                state.get(name) for name in ("stat_timing", "stat_write_mask", "stat_write_until")
            )
            if (
                profile not in ("legacy", "dmg") or type(mask) is not int
                or mask not in (0, 0x58, 0x78) or type(until) is not int
                or not 0 <= until <= state["cycle"] + 4
                or profile == "legacy" and mask not in (0, 0x78)
                or profile == "dmg" and (
                    state.get("lcd_timing") != "dmg" or until not in (0, state["cycle"] + 1)
                    or bool(until) != bool(mask)
                    or until and not state["mirror"][0xFF40] & 128
                    or mask == 0x58 and not (
                        not state.get("lcd_first_line") and (
                            0 < state["ly"] < 144 and state["lcd_dot"] == 0
                            or state["ly"] == 153 and state["lcd_dot"] == 457
                        )
                    )
                )
            ):
                raise ValueError("invalid STAT timing profile or transient latch")
        elif state.get("stat_timing", "legacy") != "legacy" or state.get("stat_write_mask", 0):
            raise ValueError("legacy snapshot cannot carry STAT transient timing")
        if snapshot["version"] >= 15:
            if type(state.get("split_bus")) is not bool:
                raise ValueError("invalid split bus profile")
        elif state.get("split_bus", False) is not False:
            raise ValueError("legacy snapshot cannot carry split bus gates")
        if snapshot["version"] >= 14:
            if state.get("lcd_timing") not in ("legacy", "dmg"):
                raise ValueError("invalid LCD timing profile")
            if type(state.get("lcd_first_line")) is not bool:
                raise ValueError("invalid LCD timing first-line latch")
            hblank = state.get("ppu_hblank_at")
            if type(hblank) is not int or not 0 <= hblank <= state["cycle"] + 1:
                raise ValueError("invalid LCD timing HBlank latch")
            if state["lcd_first_line"] and (
                state["lcd_timing"] != "dmg"
                or not state["mirror"][0xFF40] & 128
                or state["ly"] != 0
                or not 0 <= state["lcd_dot"] < 453
            ):
                raise ValueError("invalid LCD timing first-line epoch")
            if state["lcd_timing"] == "legacy" and hblank:
                raise ValueError("legacy LCD timing cannot carry an HBlank latch")
            if state["lcd_timing"] == "dmg":
                ly, dot = state["ly"], state["lcd_dot"]
                if type(ly) is not int or not 0 <= ly < 154 or type(dot) is not int:
                    raise ValueError("invalid LCD timing position")
                length = (
                    453
                    if state["lcd_first_line"]
                    else 455
                    if ly in (0, 143)
                    else 458
                    if ly == 153
                    else 456
                )
                if not 0 <= dot < length:
                    raise ValueError("invalid LCD timing dot")
        elif (
            state.get("lcd_timing", "legacy") != "legacy"
            or state.get("lcd_first_line", False) is not False
            or state.get("ppu_hblank_at", 0) != 0
        ):
            raise ValueError("legacy snapshot cannot carry LCD timing latches")
        if snapshot["version"] >= 13:
            if state.get("lcd_startup") not in ("legacy", "dmg"):
                raise ValueError("invalid LCD startup profile")
            if type(state.get("startup_blank")) is not bool:
                raise ValueError("invalid LCD startup blank latch")
            if state["startup_blank"] and (
                state["lcd_startup"] != "dmg"
                or not state["mirror"][0xFF40] & 128
                or not (
                    0 <= state["ly"] < 144
                    or state.get("lcd_timing") == "dmg"
                    and state["ly"] == 144
                    and state["lcd_dot"] < 3
                )
            ):
                raise ValueError("LCD startup blank latch requires an active first visible frame")
        elif (
            state.get("lcd_startup", "legacy") != "legacy"
            or state.get("startup_blank", False) is not False
        ):
            raise ValueError("legacy snapshot cannot carry LCD startup blanking")
        if "line_scx_fine" not in state:
            if snapshot["version"] >= 8 or (
                state["mirror"][0xFF40] & 128
                and state["ly"] < 144
                and state["lcd_dot"] >= 80
                and state["ppu_x"] < 160
            ):
                raise ValueError("snapshot is missing the active fine-scroll latch")
        elif type(state["line_scx_fine"]) is not int or not 0 <= state["line_scx_fine"] < 8:
            raise ValueError("invalid fine-scroll latch")
        if "lyc_line" not in state:
            if snapshot["version"] >= 9 or (
                state["mirror"][0xFF40] & 128 and state["ly"] == 153 and state["lcd_dot"] < 10
            ):
                raise ValueError("snapshot is missing the active LYC latch")
        elif type(state["lyc_line"]) is not bool:
            raise ValueError("invalid LYC latch")
        shift = state.get("window_bg_shift", 0)
        if type(shift) is not int or shift not in (0, 1):
            raise ValueError("invalid window background shift")
        if snapshot["version"] >= 12:
            if "window_bg_shift" not in state:
                raise ValueError("snapshot is missing the window background shift")
        elif shift:
            raise ValueError("legacy snapshot cannot carry a window background shift")
        elif (
            state["mirror"][0xFF40] & 0xA1 == 0x81
            and state["window_y_triggered"]
            and state["ly"] < 144
            and state["lcd_dot"] >= 80
            and 0 <= state["mirror"][0xFF4B] - 7 < state["ppu_x"] < 160
            and (state["mirror"][0xFF4B] - 7 + state.get("line_scx_fine", 0)) % 8 == 0
        ):
            raise ValueError("legacy active disabled-window line requires its original renderer")
        if snapshot["version"] >= 10:
            if state.get("serial_timing") not in ("fixed", "divider"):
                raise ValueError("invalid serial timing profile")
            if type(state.get("serial_master_clock")) is not bool:
                raise ValueError("invalid serial master latch")
        outgoing = state.get("serial_outgoing", 0)
        if type(outgoing) is not int or outgoing not in (-1, 0, 1) or (
            outgoing == -1 and state.get("serial_timing") != "divider"
        ) or snapshot["version"] >= 23 and "serial_outgoing" not in state:
            raise ValueError("invalid or missing serial output latch")
        if snapshot["version"] < 10 and (
            state.get("serial_timing", "fixed") != "fixed"
            or state.get("serial_master_clock", False) is not False
        ):
            raise ValueError("legacy snapshot cannot carry divider serial timing")
        if snapshot["version"] >= 11:
            if state.get("dma_timing") not in ("legacy", "dmg", "dmg-cycle"):
                raise ValueError("invalid DMA timing profile")
            if type(state.get("dma_tail")) is not int or not 0 <= state["dma_tail"] <= 4:
                raise ValueError("invalid DMA bus tail")
            if type(state.get("dma_wait_active")) is not bool:
                raise ValueError("invalid DMA restart latch")
            if state["dma_timing"] == "legacy" and (state["dma_tail"] or state["dma_wait_active"]):
                raise ValueError("legacy DMA profile cannot carry a new pipeline latch")
            if state["dma_wait_active"] and state["dma_pending_source"] is None:
                raise ValueError("DMA restart latch requires a pending source")
            if state["dma_tail"] and (
                state["dma_index"] != 160 or state["dma_pending_source"] is not None
            ):
                raise ValueError("DMA bus tail requires a completed copy")
        elif (
            state.get("dma_timing", "legacy") != "legacy"
            or state.get("dma_tail", 0) != 0
            or state.get("dma_wait_active", False) is not False
        ):
            raise ValueError("legacy snapshot cannot carry DMG DMA timing")

    def restore(self, snapshot):
        self.check_snapshot(snapshot)
        self.__dict__ = copy.deepcopy(snapshot["state"])
        self.__dict__.setdefault("joypad_timing", "legacy")
        self.__dict__.setdefault("audio_registers", "legacy")
        self.__dict__.setdefault("joypad_select", self.mirror[0xFF00] & 0x30)
        self.__dict__.setdefault("joypad_requested", self.mirror[0xFF00] & 0x30)
        self.__dict__.setdefault("joypad_until", 0)
        # Legacy states outside pixel transfer acquire a fresh latch at dot 80.
        self.__dict__.setdefault("line_scx_fine", 0)
        self.__dict__.setdefault("window_bg_shift", 0)
        self.__dict__.setdefault("window_check_at", 0)
        self.__dict__.setdefault("window_off_phase", 0)
        self.__dict__.setdefault("lyc_line", self.mirror[0xFF44] == self.mirror[0xFF45])
        self.__dict__.setdefault("serial_timing", "fixed")
        self.__dict__.setdefault("serial_master_clock", False)
        # Older disconnected states did not retain the internal data-line
        # latch. Preserve their standalone use, but never infer a linked bit.
        self.__dict__.setdefault("serial_outgoing", -1 if (
            self.serial_timing == "divider" and self.mirror[0xFF02] & 0x81 == 0x81
        ) else 0)
        self.__dict__.setdefault("dma_timing", "legacy")
        self.__dict__.setdefault("dma_tail", 0)
        self.__dict__.setdefault("dma_wait_active", False)
        self.__dict__.setdefault("lcd_startup", "legacy")
        self.__dict__.setdefault("startup_blank", False)
        self.__dict__.setdefault("lcd_timing", "legacy")
        self.__dict__.setdefault("lcd_first_line", False)
        self.__dict__.setdefault("ppu_hblank_at", 0)
        self.__dict__.setdefault("split_bus", False)
        self.__dict__.setdefault("stat_timing", "legacy")
        self.__dict__.setdefault("stat_write_mask", 0)
        self.__dict__.setdefault("object_fetches", [])
        self.__dict__.setdefault("object_reads", [])
        self.__dict__.setdefault("object_rows", {})
        self.__dict__.setdefault("ppu_hidden", 0)


@dataclass
class Link:
    left: Peripherals
    right: Peripherals
    edges: int = 0

    def __post_init__(self):
        self.check_profiles()

    def check_profiles(self, *, fixed_only=False):
        profiles = {p.serial_timing for p in (self.left, self.right)}
        if profiles not in ({"fixed"}, {"divider"}):
            raise ValueError("linked serial profiles must match")
        if fixed_only and profiles != {"fixed"}:
            raise ValueError("divider serial timing requires phased linked scheduling")
        if profiles == {"divider"}:
            if self.left is self.right or self.left.cycle != self.right.cycle:
                raise ValueError("divider cable requires isolated peers at the same clock")
            if any(p.serial_outgoing not in (0, 1) for p in (self.left, self.right)):
                raise ValueError("divider cable requires a retained serial output latch")
            if sum(p.mirror[0xFF02] & 0x81 == 0x81 for p in (self.left, self.right)) > 1:
                raise ValueError("dual internal-clock serial collision unsupported")

    @staticmethod
    def check_saved_profiles(machines, *, fixed_only=False):
        hosts = [m["host"]["state"] for m in machines]
        profiles = {h.get("serial_timing", "fixed") for h in hosts}
        if len(hosts) != 2 or profiles not in ({"fixed"}, {"divider"}):
            raise ValueError("linked serial profiles must match")
        if fixed_only and profiles != {"fixed"}:
            raise ValueError("divider serial timing requires phased linked scheduling")
        if profiles == {"divider"} and any(
            type(h.get("serial_outgoing")) is not int or h["serial_outgoing"] not in (0, 1)
            for h in hosts
        ):
            raise ValueError("divider cable requires a retained serial output latch")
        if profiles == {"divider"} and (
            hosts[0]["cycle"] != hosts[1]["cycle"]
            or sum(h["mirror"][0xFF02] & 0x81 == 0x81 for h in hosts) > 1
        ):
            raise ValueError("divider cable snapshot has mismatched clocks or dual masters")

    def write(self, peer, address, value):
        """Apply a generated write, including divider/SC-induced cable edges."""
        self.check_profiles()
        address, value = address & 65535, value & 255
        if peer is not self.left and peer is not self.right:
            raise ValueError("write requires a member of this cable")
        if peer.serial_timing == "divider":
            other = self.right if peer is self.left else self.left
            if address == 0xFF02 and value & 0x81 == 0x81 and other.mirror[0xFF02] & 0x81 == 0x81:
                raise ValueError("dual internal-clock serial collision unsupported")
            peer.write(address, value, serial_edge=self.exchange)
        else:
            peer.write(address, value)

    def exchange(self, master):
        """The internal sender's latched bit crosses only the serial cable."""
        self.check_profiles()
        if master is not self.left and master is not self.right:
            raise ValueError("edge requires a member of this cable")
        peer = self.right if master is self.left else self.left
        if master.serial_timing != "divider" or master.mirror[0xFF02] & 0x81 != 0x81:
            raise ValueError("divider edge requires an active internal master")
        incoming = peer.mirror[0xFF01] >> 7 if peer.mirror[0xFF02] & 0x81 == 0x80 else 0
        outgoing = master.serial_outgoing
        self.edges += 1
        master.serial_shift(incoming)
        peer.serial_shift(outgoing)

    def tick(self, cycles):
        """One common T-cycle clock; only cable bits and timing cross instance boundaries."""
        self.check_profiles()
        for _ in range(cycles):
            if self.left.serial_timing == "divider":
                pending = []
                # Both hosts reach this T before either observes the cable.
                # No process-local callback is retained in a saved host state.
                self.left.tick(1, serial_edge=pending.append)
                self.right.tick(1, serial_edge=pending.append)
                for master in pending:
                    self.exchange(master)
                continue
            self.left.tick(1, serial=False)
            self.right.tick(1, serial=False)
            masters = [p for p in (self.left, self.right) if p.mirror[0xFF02] & 0x81 == 0x81]
            if len(masters) > 1:
                raise ValueError("dual internal-clock serial collision unsupported")
            if not masters:
                continue
            master = masters[0]
            if not master.serial_clock_edge():
                continue
            self.edges += 1
            a = (self.left.mirror[0xFF01] >> 7) if self.left.mirror[0xFF02] & 128 else 1
            b = (self.right.mirror[0xFF01] >> 7) if self.right.mirror[0xFF02] & 128 else 1
            for peer, bit in [(self.left, b), (self.right, a)]:
                peer.serial_shift(bit)
