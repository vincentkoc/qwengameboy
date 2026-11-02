"""Independent CPU bus timing checker; never used to execute model results.

The scalar CPU supplies its own access order and internal cycles. This bus
replays only disclosed peripheral inputs, not generated CPU register values.
"""

from .core import FETCH_HIGH, FETCH_OPCODE, FETCH_OPERAND, SAMPLE, SAMPLE2
from .reference import Bus


class PhaseBus(Bus):
    def __init__(
        self, *args, bus_start=False, lcd_power_edges=False, dmg_palette_edges=False, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.bus_start = bus_start
        self.lcd_power_edges = lcd_power_edges
        self.dmg_palette_edges = dmg_palette_edges
        self.clock = 0
        self.pending_idle = 0
        self.inputs = []
        self.cursor = 0
        self.start = 0
        self.phase_accesses = []
        self.read_times = []
        self.read_cursor = 0

    def begin(self, inputs, cycle):
        if self.clock != cycle or self.cursor != len(self.inputs):
            raise AssertionError("reference clock/input cursor is not at its boundary")
        self.inputs = [e for e, _ in inputs]
        self.read_times = [
            e.cycle
            for e in self.inputs
            if e.address == -3
            and e.value in (FETCH_OPCODE, FETCH_OPERAND, FETCH_HIGH, SAMPLE, SAMPLE2)
        ]
        self.read_cursor = 0
        self.cursor = 0
        self.start = cycle
        self.pending_idle = 0
        self.phase_accesses = []
        self.drain(cycle)

    def drain(self, when, before_write=False):
        found_write = False
        while self.cursor < len(self.inputs):
            event = self.inputs[self.cursor]
            if event.cycle > when:
                break
            # A sampled read can end exactly where the next write M-cycle
            # starts. Preserve the CPU's independent access order at that edge.
            if (
                self.bus_start
                and not before_write
                and event.cycle == when
                and event.source == "compiled-write-phase"
            ):
                break
            self.cursor += 1
            if event.source == "compiled-write-phase":
                if not before_write or event.cycle != when:
                    raise AssertionError(
                        "generated write phase differs from independent CPU timing"
                    )
                found_write = True
                break
            if event.address >= 0:
                physical = (
                    event.address - 0x2000 if 0xE000 <= event.address < 0xFE00 else event.address
                )
                self.ram[physical] = event.value
            elif event.address == -1:
                self.control = event.value
        if before_write and not found_write:
            raise AssertionError("independent CPU write has no matching generated phase")

    def advance_access(self, write=False, offset=0):
        self.clock += (0 if self.bus_start else 4) + self.pending_idle + offset
        self.pending_idle = 0
        self.drain(self.clock, before_write=write)

    def idle(self, cycles):
        # Defer internal cycles until the next access. The compiled record may
        # precede an instruction's final internal-cycle tail as documented.
        self.pending_idle += cycles

    def read(self, address):
        self.advance_access()
        if (
            self.read_cursor >= len(self.read_times)
            or self.read_times[self.read_cursor] != self.clock
        ):
            raise AssertionError("generated read phase differs from independent CPU timing")
        self.read_cursor += 1
        value = super().read(address)
        self.phase_accesses.append((self.clock - self.start, "read", address & 65535, value))
        if self.bus_start:
            self.clock += 4
        return value

    def padding_read(self, address):
        return super().read(address)

    def write(self, address, value):
        offset = -int(
            self.lcd_power_edges and address == 0xFF40 and self.ram[0xFF40] ^ value == 128
        )
        if self.dmg_palette_edges and address in (0xFF47, 0xFF48, 0xFF49):
            offset = -2
        self.advance_access(write=True, offset=offset)
        super().write(address, value)
        self.phase_accesses.append((self.clock - self.start, "write", address & 65535, value & 255))
        self.drain(self.clock)
        if self.bus_start:
            self.clock += 4 - offset

    def finish(self, cycles):
        target = self.start + cycles
        if self.clock > target:
            raise AssertionError("independent accesses exceed instruction duration")
        self.clock = target
        self.pending_idle = 0
        self.drain(target)
        if self.read_cursor != len(self.read_times):
            raise AssertionError("generated read phase has no independent CPU access")
        if self.cursor != len(self.inputs):
            raise AssertionError("unconsumed peripheral input after reference instruction")
