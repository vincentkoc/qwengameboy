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


class SameBoyPPUTrace:
    """Reset-entry checker receiving only generated bus writes and elapsed time.

    This is a separate independent peripheral oracle. It runs no CPU, imports
    no prepared RAM/CPU state and supplies no inputs or pixels to the machine.
    Callback ordinals and clocks are reported; equality is never searched for.
    """

    def __init__(self, data, sources, *, capacity=600):
        if type(capacity) is not int or not 1 <= capacity <= 4096:
            raise ValueError("PPU callback capacity must be an integer in 1..4096")
        self._probe = SameBoyReference(data, sources)
        self.cycle, self.replayed = 0, False
        if self._probe.lib.qgb_sameboy_ppu_begin(self._probe.context, capacity):
            self.close()
            raise RuntimeError("independent PPU trace admission failed")

    def replay(self, phases, end_cycle):
        self._probe.check_open()
        if self.replayed:
            raise ValueError("PPU trace already replayed")
        writes = generated_writes(phases, end_cycle)
        # A malformed phase stream fails before any independent state advances.
        self.replayed = True
        digest = hashlib.sha256()
        for cycle, address, value in writes:
            self._advance(cycle)
            if self._probe.lib.qgb_sameboy_ppu_write(self._probe.context, address, value):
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
            "scope": "independent SameBoy PPU driven by emitted bus attempts at their generated T-cycles; reset entry only",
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

    def close(self):
        self._probe.close()
