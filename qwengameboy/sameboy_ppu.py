"""Independent PPU-only bus-trace replay; never a CPU execution backend."""

import ctypes as c
import hashlib

from . import core
from .sameboy_reference import SameBoyReference


def generated_writes(phases, end_cycle):
    """Decode emitted write families, including blocked bus attempts, without opcodes."""
    if type(end_cycle) is not int or end_cycle < 0:
        raise ValueError("PPU trace requires a nonnegative final T-cycle")
    writes, pending, previous = [], [], 0
    triples = {
        core.W1LO: (core.W1LO, core.W1HI, core.W1VAL),
        core.W2LO: (core.W2LO, core.W2HI, core.W2VAL),
    }
    remaining = {core.W1HI, core.W1VAL, core.W2HI, core.W2VAL}
    for cycle, token in phases:
        if (
            type(cycle) is not int
            or not previous <= cycle <= end_cycle
            or type(token) is not int
            or not 0 <= token < (core.NO_ACK + 1) * 256
        ):
            raise ValueError("PPU trace requires ordered bounded generated phases")
        previous = cycle
        family, value = divmod(token, 256)
        if pending:
            first_cycle, first_family, values = pending
            if cycle != first_cycle or family != triples[first_family][len(values)]:
                raise ValueError("PPU trace has an incomplete generated write triple")
            values.append(value)
            if len(values) == 3:
                writes.append((cycle, values[0] + 256 * values[1], values[2]))
                pending = []
        elif family in triples:
            pending = [cycle, family, [value]]
        elif family in remaining:
            raise ValueError("PPU trace has an orphan generated write field")
        elif family == core.PHASE_ACK:
            writes.append((cycle, 0xFF0F, value))
    if pending:
        raise ValueError("PPU trace has an incomplete generated write triple")
    return writes


def prepared_power_epoch(writes, end_cycle):
    """Require a real long off/on reset; no guessed initial PPU latches."""
    changes, enabled = [], True
    for cycle, address, value in writes:
        if address == 0xFF46 and not 0xC0 <= value <= 0xFD:
            raise ValueError("prepared PPU trace DMA requires WRAM or its echo")
        if address == 0xFF40 and bool(value & 128) != enabled:
            enabled = not enabled
            changes.append(cycle)
    if (
        len(changes) != 2
        or not enabled
        or changes[1] - changes[0] < 70224
        or end_cycle < changes[1] + 2 * 70224
    ):
        raise ValueError("prepared PPU trace requires one long LCD-off/on epoch and two frames")
    return {"off_cycle": changes[0], "enable_cycle": changes[1]}


class SameBoyPPUTrace:
    """Reset-entry checker receiving only generated bus writes and elapsed time.

    This independent peripheral oracle runs no CPU and supplies no inputs or
    pixels to the machine. Optional declared video/WRAM bytes require a later
    generated long off/on reset; CPU/PPU latches and images are never imported.
    Callback ordinals and clocks are reported; equality is never searched for.
    """

    def __init__(self, data, sources, *, capacity=600, prepared_memory=None, stat_writes="raw"):
        if type(capacity) is not int or not 1 <= capacity <= 4096:
            raise ValueError("PPU callback capacity must be an integer in 1..4096")
        if stat_writes not in ("raw", "dmg"):
            raise ValueError("PPU STAT writes require raw or dmg peripheral timing")
        self.stat_writes = stat_writes
        if prepared_memory is not None and (
            type(prepared_memory) is not bytes
            or len(prepared_memory) != 65536
            or not prepared_memory[0xFF40] & 128
        ):
            raise ValueError("prepared PPU memory requires 65536 bytes and an enabled source LCD")
        self._probe = SameBoyReference(data, sources)
        self.cycle, self.replayed = 0, False
        self.prepared_memory_sha256 = (
            hashlib.sha256(prepared_memory).hexdigest() if prepared_memory is not None else None
        )
        if self._probe.lib.qgb_sameboy_ppu_begin(self._probe.context, capacity):
            self.close()
            raise RuntimeError("independent PPU trace admission failed")
        if prepared_memory is not None and self._probe.lib.qgb_sameboy_ppu_seed(
            self._probe.context, prepared_memory
        ):
            self.close()
            raise RuntimeError("independent PPU declared-memory admission failed")

    def replay(self, phases, end_cycle):
        self._probe.check_open()
        if self.replayed:
            raise ValueError("PPU trace already replayed")
        writes = generated_writes(phases, end_cycle)
        epoch = prepared_power_epoch(writes, end_cycle) if self.prepared_memory_sha256 else None
        # A malformed phase stream fails before any independent state advances.
        self.replayed = True
        digest = hashlib.sha256()
        for cycle, address, value in writes:
            self._advance(cycle)
            result = (
                self._probe.lib.qgb_sameboy_ppu_stat_write(self._probe.context, value)
                if address == 0xFF41 and self.stat_writes == "dmg"
                else self._probe.lib.qgb_sameboy_ppu_write(self._probe.context, address, value)
            )
            if result:
                raise RuntimeError("independent PPU trace write failed")
            digest.update(
                cycle.to_bytes(8, "little") + address.to_bytes(2, "little") + bytes([value])
            )
        self._advance(end_cycle)
        return {
            "generated_writes": len(writes),
            "generated_write_sha256": digest.hexdigest(),
            "t_cycles": self.cycle,
            "cpu_executed": False,
            "stat_writes": self.stat_writes,
            "prepared_memory_sha256": self.prepared_memory_sha256,
            "power_epoch": epoch,
            "scope": "independent SameBoy PPU driven by emitted bus attempts at their generated T-cycles; declared memory needs long off/on reset; pre-reset phase/images excluded; startup requires explicit clock/output qualification",
        }

    def _advance(self, cycle):
        while self.cycle < cycle:
            count = min(cycle - self.cycle, 4194304)
            if self._probe.lib.qgb_sameboy_ppu_advance(self._probe.context, count):
                raise RuntimeError("independent PPU trace advance/callback capacity failed")
            self.cycle += count

    def frames(self):
        self._probe.check_open()
        result = []
        for index in range(self._probe.stats()["frame_callbacks"]):
            metadata = (c.c_uint64 * 4)()
            pixels = (c.c_uint8 * 23040)()
            if self._probe.lib.qgb_sameboy_ppu_frame(self._probe.context, index, metadata, pixels):
                raise RuntimeError("independent PPU trace frame/capacity failed")
            result.append(
                dict(
                    zip(("cycle", "type", "lcd_enabled", "startup_pending"), metadata),
                    pixels=bytes(pixels),
                )
            )
        return result

    def position(self):
        """Read-only pinned-oracle pipeline metadata, not guest-visible CPU input."""
        self._probe.check_open()
        values = (c.c_uint16 * 6)()
        if self._probe.lib.qgb_sameboy_ppu_position(self._probe.context, values):
            raise RuntimeError("independent PPU position observation failed")
        return dict(zip(("line", "cycles_for_line", "lcd_x", "fetch_x_u8", "mode", "ly"), values))

    def window_pipeline(self):
        """Read-only independent WY latches; never an execution input."""
        self._probe.check_open()
        values = (c.c_uint16 * 5)()
        if self._probe.lib.qgb_sameboy_ppu_window(self._probe.context, values):
            raise RuntimeError("independent PPU window observation failed")
        return dict(zip(("triggered", "scheduled", "modulo", "line", "ly_comparison"), values))

    def object_pipeline(self):
        """Read-only fetch latches for bounded tests, never an execution input."""
        self._probe.check_open()
        values = (c.c_uint16 * 12)()
        if self._probe.lib.qgb_sameboy_ppu_object(self._probe.context, values):
            raise RuntimeError("independent PPU object observation failed")
        return dict(
            zip(
                (
                    "fetching",
                    "oam_y_or_tile",
                    "flags",
                    "tile_line_address",
                    "objects_remaining",
                    "dma_destination",
                    "fetch_state",
                    "fetch_x_u8",
                    "lcd_x",
                    "cycles_for_line",
                    "tile_low",
                    "tile_high",
                ),
                values,
            )
        )

    def close(self):
        self._probe.close()

    def signals(self):
        """Read-only DMG oracle IRQ and bus gates, never a machine input."""
        self._probe.check_open()
        values = (c.c_uint8 * 9)()
        if self._probe.lib.qgb_sameboy_ppu_signals(self._probe.context, values):
            raise RuntimeError("independent PPU signal observation failed")
        names = (
            "ly",
            "stat",
            "if",
            "lyc_line",
            "stat_line",
            "oam_read_blocked",
            "oam_write_blocked",
            "vram_read_blocked",
            "vram_write_blocked",
        )
        return dict(zip(names, values))
