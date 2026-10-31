"""Independent CPU bus timing checker; never used to execute model results.

The scalar CPU supplies its own access order and internal cycles. This bus
replays only disclosed peripheral inputs, not generated CPU register values.
"""

from .reference import Bus


class PhaseBus(Bus):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.clock = 0
        self.pending_idle = 0
        self.inputs = []
        self.cursor = 0
        self.start = 0
        self.phase_accesses = []

    def begin(self, inputs, cycle):
        if self.clock != cycle or self.cursor != len(self.inputs):
            raise AssertionError("reference clock/input cursor is not at its boundary")
        self.inputs = [e for e, _ in inputs]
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

    def advance_access(self, write=False):
        self.clock += 4 + self.pending_idle
        self.pending_idle = 0
        self.drain(self.clock, before_write=write)

    def idle(self, cycles):
        # Defer internal cycles until the next access. The compiled record may
        # precede an instruction's final internal-cycle tail as documented.
        self.pending_idle += cycles

    def read(self, address):
        self.advance_access()
        value = super().read(address)
        self.phase_accesses.append((self.clock - self.start, "read", address & 65535, value))
        return value

    def padding_read(self, address):
        return super().read(address)

    def write(self, address, value):
        self.advance_access(write=True)
        super().write(address, value)
        self.phase_accesses.append((self.clock - self.start, "write", address & 65535, value & 255))
        self.drain(self.clock)

    def finish(self, cycles):
        target = self.start + cycles
        if self.clock > target:
            raise AssertionError("independent accesses exceed instruction duration")
        self.clock = target
        self.pending_idle = 0
        self.drain(target)
        if self.cursor != len(self.inputs):
            raise AssertionError("unconsumed peripheral input after reference instruction")
