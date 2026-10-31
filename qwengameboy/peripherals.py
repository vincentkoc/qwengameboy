"""Disclosed deterministic DMG host peripherals; no CPU opcode or game logic.

Guest-addressable storage in this object is a render/DMA mirror. The compiled
core receives every peripheral write as a visible input and remains authoritative.
Bus writes are applied before advancing the committed instruction's T-cycles.
PPU timing uses fixed 80/172/204-dot modes, not a pixel FIFO implementation.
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


@dataclass
class Peripherals:
    mirror: bytearray = field(default_factory=lambda: bytearray(65536))
    cycle: int = 0
    divider: int = 0
    reload_delay: int = 0
    lcd_dot: int = 0
    ly: int = 0
    stat_line: bool = False
    dma_source: int = 0
    dma_index: int = 160
    dma_dot: int = 0
    serial_bits: int = 0
    serial_dot: int = 0
    buttons: int = 0
    events: list = field(default_factory=list)
    frame_hashes: list = field(default_factory=list)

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
        if self.reload_delay:
            return
        value = self.mirror[0xFF05]
        self.emit(0xFF05, (value + 1) & 255, "timer")
        if value == 255:
            self.reload_delay = 4

    def joypad(self, buttons):
        old = self.mirror[0xFF00] & 15
        self.buttons = buttons & 255
        selected = self.mirror[0xFF00] & 0x30
        low = 15
        if not selected & 0x10:
            low &= ~(self.buttons & 15)
        if not selected & 0x20:
            low &= ~((self.buttons >> 4) & 15)
        self.emit(0xFF00, 0xC0 | selected | (low & 15), "joypad")
        if old & ~low & 15:
            self.interrupt(4, "joypad")

    def write(self, address, value):
        """Observe one compiled CPU bus write; this never supplies a CPU result."""
        address, value = address & 65535, value & 255
        if address < 0x8000 or 0xFEA0 <= address < 0xFF00:
            return
        if 0xE000 <= address < 0xFE00:
            address -= 0x2000
        if address in (0xFF04, 0xFF07):
            old = self.timer_signal()
            if address == 0xFF04:
                self.divider = 0
                self.emit(address, 0, "timer")
            else:
                self.emit(address, value, "timer")
            if old and not self.timer_signal():
                self.increment_timer()
        elif address == 0xFF05:
            self.reload_delay = 0
            self.emit(address, value, "cpu-mirror")
        elif address == 0xFF44:
            self.events.append(Event(self.cycle, address, self.mirror[address], "io-feedback"))
        elif address == 0xFF41:
            self.emit(address, (self.mirror[address] & 7) | (value & 0x78) | 0x80, "ppu")
            self.update_stat()
        elif address == 0xFF40:
            was_on = bool(self.mirror[address] & 128)
            self.emit(address, value, "cpu-mirror")
            if was_on and not value & 128:
                self.lcd_dot, self.ly, self.stat_line = 0, 0, False
                self.emit(0xFF44, 0, "ppu")
            if was_on != bool(value & 128):
                self.update_stat()
        elif address == 0xFF46:
            self.mirror[address] = value
            self.dma_source, self.dma_index, self.dma_dot = value << 8, 0, 0
        elif address == 0xFF02:
            self.mirror[address] = value
            if value & 128:
                self.serial_bits, self.serial_dot = 0, 0
        elif address == 0xFF00:
            self.mirror[address] = (self.mirror[address] & 0xCF) | (value & 0x30)
            self.joypad(self.buttons)
        else:
            self.mirror[address] = value
            if address == 0xFF45:
                self.update_stat()

        if 0xFF00 <= address < 0xFF80 and self.mirror[address] != value:
            correction = Event(self.cycle, address, self.mirror[address], "io-feedback")
            if not self.events or (
                self.events[-1].cycle,
                self.events[-1].address,
                self.events[-1].value,
            ) != (correction.cycle, correction.address, correction.value):
                self.events.append(correction)

    def update_stat(self):
        on = bool(self.mirror[0xFF40] & 128)
        mode = 1 if self.ly >= 144 else 2 if self.lcd_dot < 80 else 3 if self.lcd_dot < 252 else 0
        if not on:
            mode = 0
        coincidence = self.ly == self.mirror[0xFF45]
        stat = (self.mirror[0xFF41] & 0x78) | 0x80 | mode | (int(coincidence) << 2)
        self.emit(0xFF41, stat, "ppu")
        line = on and bool(
            (mode == 0 and stat & 8)
            or (mode == 1 and stat & 16)
            or (mode == 2 and stat & 32)
            or (coincidence and stat & 64)
        )
        if line and not self.stat_line:
            self.interrupt(1, "ppu")
        self.stat_line = line

    def tick(self, cycles):
        start = len(self.events)
        for _ in range(cycles):
            self.cycle += 1
            if self.reload_delay:
                self.reload_delay -= 1
                if not self.reload_delay:
                    self.emit(0xFF05, self.mirror[0xFF06], "timer-reload")
                    self.interrupt(2, "timer-reload")
            old = self.timer_signal()
            self.divider = (self.divider + 1) & 65535
            self.emit(0xFF04, self.divider >> 8, "timer")
            if old and not self.timer_signal():
                self.increment_timer()
            if self.dma_index < 160:
                self.dma_dot += 1
                if self.dma_dot == 4:
                    self.emit(
                        0xFE00 + self.dma_index,
                        self.mirror[
                            (self.dma_source + self.dma_index - 0x2000)
                            if 0xE000 <= self.dma_source + self.dma_index < 0xFE00
                            else self.dma_source + self.dma_index
                        ],
                        "dma",
                    )
                    self.dma_index += 1
                    self.dma_dot = 0
            if self.mirror[0xFF40] & 128:
                self.lcd_dot += 1
                if self.lcd_dot == 456:
                    self.lcd_dot = 0
                    self.ly = (self.ly + 1) % 154
                    self.emit(0xFF44, self.ly, "ppu")
                    if self.ly == 144:
                        self.interrupt(0, "ppu-vblank")
                        self.frame_hashes.append(hashlib.sha256(self.render()).hexdigest())
                if self.lcd_dot in (0, 80, 252):
                    self.update_stat()
        return self.events[start:]

    def render(self):
        """Return 160x144 shade indices. Only guest-written VRAM/OAM/I/O determine pixels."""
        m = self.mirror
        lcdc = m[0xFF40]
        if not lcdc & 128:
            return bytes(160 * 144)
        pixels = bytearray(160 * 144)

        def tile_pixel(tile, x, y):
            base = (
                0x8000 + tile * 16
                if lcdc & 16
                else 0x9000 + (tile - 256 if tile & 128 else tile) * 16
            )
            low, high = m[base + y * 2], m[base + y * 2 + 1]
            bit = 7 - x
            return ((low >> bit) & 1) | (((high >> bit) & 1) << 1)

        for y in range(144):
            sprites = [
                i for i in range(40) if 0 <= y - (m[0xFE00 + 4 * i] - 16) < (16 if lcdc & 4 else 8)
            ][:10]
            sprites.sort(key=lambda i: (m[0xFE01 + 4 * i], i))
            for x in range(160):
                color = 0
                if lcdc & 1:
                    window = bool(lcdc & 32 and y >= m[0xFF4A] and x >= m[0xFF4B] - 7)
                    xx, yy = (
                        (x - m[0xFF4B] + 7, y - m[0xFF4A])
                        if window
                        else ((x + m[0xFF43]) & 255, (y + m[0xFF42]) & 255)
                    )
                    base = 0x9C00 if lcdc & (64 if window else 8) else 0x9800
                    tile = m[base + (yy // 8) * 32 + xx // 8]
                    color = tile_pixel(tile, xx & 7, yy & 7)
                shade = (m[0xFF47] >> (2 * color)) & 3 if lcdc & 1 else 0
                if lcdc & 2:
                    for i in sprites:
                        address = 0xFE00 + 4 * i
                        sy, sx, tile, attr = m[address : address + 4]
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
                            tile = (tile & 254) + (dy // 8)
                        low, high = m[
                            0x8000 + tile * 16 + (dy & 7) * 2 : 0x8000
                            + tile * 16
                            + (dy & 7) * 2
                            + 2
                        ]
                        sprite = ((low >> (7 - dx)) & 1) | (((high >> (7 - dx)) & 1) << 1)
                        if not sprite:
                            continue
                        if not (attr & 128 and color):
                            palette = m[0xFF49 if attr & 16 else 0xFF48]
                            shade = (palette >> (2 * sprite)) & 3
                        break
                pixels[y * 160 + x] = shade
        return bytes(pixels)

    def snapshot(self):
        return {"version": 1, "state": copy.deepcopy(self.__dict__)}

    def restore(self, snapshot):
        if snapshot["version"] != 1:
            raise ValueError("incompatible peripheral snapshot")
        self.__dict__ = copy.deepcopy(snapshot["state"])


@dataclass
class Link:
    left: Peripherals
    right: Peripherals
    edges: int = 0

    def tick(self, cycles):
        """One common T-cycle clock; only cable bits and timing cross instance boundaries."""
        for _ in range(cycles):
            self.left.tick(1)
            self.right.tick(1)
            masters = [p for p in (self.left, self.right) if p.mirror[0xFF02] & 0x81 == 0x81]
            if len(masters) > 1:
                raise ValueError("dual internal-clock serial collision unsupported")
            if not masters:
                continue
            master = masters[0]
            master.serial_dot += 1
            if master.serial_dot < 512:
                continue
            master.serial_dot = 0
            self.edges += 1
            active = [p for p in (self.left, self.right) if p.mirror[0xFF02] & 128]
            a = (self.left.mirror[0xFF01] >> 7) if self.left in active else 1
            b = (self.right.mirror[0xFF01] >> 7) if self.right in active else 1
            for peer, bit in [(self.left, b), (self.right, a)]:
                if not peer.mirror[0xFF02] & 128:
                    continue
                peer.emit(0xFF01, (peer.mirror[0xFF01] << 1) | bit, "serial")
                peer.serial_bits += 1
                if peer.serial_bits == 8:
                    peer.emit(0xFF02, peer.mirror[0xFF02] & 127, "serial")
                    peer.interrupt(3, "serial")
