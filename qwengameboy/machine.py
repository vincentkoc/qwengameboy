"""Deterministic host ABI around an emitted-tensor CPU; no opcode interpreter.

The host observes generated fields and advances disclosed peripherals. All
peripheral responses are logged inputs written into recurrent machine memory.
"""

import copy

from . import core as k
from .circuit import COMMIT, CONTROL, CYCLES, HALT, MHI, MLO, MVAL, NOVAL, STEP, TRAP, token
from .peripherals import Event, Peripherals
from .rom import initialize


class Machine:
    def __init__(
        self,
        compiled,
        weights,
        program,
        initial=None,
        memory=None,
        backend=None,
        timing="boundary",
    ):
        if timing not in ("boundary", "mcycle", "reads"):
            raise ValueError("invalid bus timing")
        if bool(compiled.tables.get("timed_reads")) != (timing == "reads"):
            raise ValueError("timed-read circuit and reads timing must be selected together")
        self.timing = timing
        self.bus_control = 0
        self.compiled = compiled
        if backend is None:
            from .native_backend import NativeExecutor

            backend = NativeExecutor
        self.backend = backend(weights)
        self.host = Peripherals()
        self.input_trace = []
        self.commits = []
        self.decoder = []
        self.pending_events = None
        self.read_elapsed = 0
        self.phase_tokens = []
        self.program = bytes(program)
        self.eram = bytearray(32768)
        self.host.mirror[: min(len(program), 32768)] = program[:32768]
        for address, value in (memory or {}).items():
            physical = address - 0x2000 if 0xE000 <= address < 0xFE00 else address
            self.host.mirror[physical] = value
            bank = (initial or {}).get(k.RAMBANK, 0)
            if 0xA000 <= address < 0xC000 and bank < 4 and (initial or {}).get(k.RAMENABLE, 0) & 1:
                self.eram[bank * 8192 + address - 0xA000] = value
        for field, address in [(k.IF, 0xFF0F), (k.IE, 0xFFFF)]:
            self.host.mirror[address] = (initial or {}).get(field, self.host.mirror[address])
        if compiled.tables and compiled.tables["rom_size"]:
            initialize(self.backend, compiled, program)
            prompt = k.seed(b"", initial, memory)
        else:
            prompt = k.seed(program, initial, memory)
        self.feed(prompt[:-1])

    def feed(self, tokens):
        for t in tokens:
            self.backend.forward(t)

    def inject(self, events):
        for event in events:
            if event.address == -1:
                inputs = [token(k.BUS, event.value)]
                self.bus_control = event.value
            elif event.address == -2:
                inputs = [k.WAKE]
            elif event.address == -3:
                inputs = [event.value]
            elif event.address == 0xFF0F:
                inputs = [token(k.IF, event.value)]
            elif event.address == 0xFFFF:
                inputs = [token(k.IE, event.value)]
            else:
                inputs = [
                    token(k.SEED_LO, event.address & 255),
                    token(k.SEED_HI, event.address >> 8),
                    token(k.SEED_VAL, event.value),
                ]
            self.input_trace.append((event, tuple(inputs)))
            self.feed(inputs)

    def set_buttons(self, buttons):
        """Visible joypad input only; STOP wake is an explicit circuit input."""
        if not 0 <= buttons <= 255:
            raise ValueError("button mask must fit one byte")
        old = self.host.buttons
        start = len(self.host.events)
        self.host.joypad(buttons)
        self.inject(self.host.events[start:])
        if buttons & ~old:
            self.inject([Event(self.host.cycle, -2, 1, "joypad-wake")])

    def validate_dma_source(self, value, fields):
        """A reduced test circuit must never DMA bytes it does not actually store."""
        tables = self.compiled.tables or {}
        pages = set(tables.get("pages", ()))
        if not {(0xFE00, "ram"), (0xFE80, "ram")} <= pages:
            raise RuntimeError("DMA destination requires both compiled OAM memory pages")
        for address in range(value * 256, value * 256 + 160):
            if address < min(len(self.program), 32768):
                continue
            address = address - 0x2000 if 0xE000 <= address < 0xFE00 else address
            if (address & ~127, "ram") in pages:
                continue
            if 0xA000 <= address < 0xC000 and tables.get("mapper") == "mbc3":
                bank = fields[k.RAMBANK]
                if not fields[k.RAMENABLE] & 1 or bank >= 4:
                    continue
                if (address & ~127, f"eram{bank}") in pages:
                    continue
            raise RuntimeError(
                "DMA source requires a compiled memory page; use the full-memory core"
            )

    def instruction(self, advance=True):
        if not advance and self.timing != "boundary":
            raise RuntimeError("linked scheduling currently requires boundary write timing")
        if self.pending_events is not None:
            raise RuntimeError("finish the pending peripheral clock before another instruction")
        record = self.decoder.copy()
        if not record:
            if self.compiled.tables and self.compiled.tables.get("bus_control"):
                flags = self.host.bus_flags()
                if flags != self.bus_control:
                    self.inject([Event(self.host.cycle, -1, flags, "bus-control")])
            if self.timing == "reads":
                self.prepare_reads()
            self.backend.forward(STEP)
        for expected in k.FIELDS[len(record) :]:
            t = self.backend.next_token
            if t == TRAP:
                raise RuntimeError("compiled CPU capacity/undefined-opcode trap")
            allowed = (
                (MVAL, NOVAL)
                if expected == MVAL
                else (k.M2VAL, k.NO2)
                if expected == k.M2VAL
                else (expected,)
            )
            if t // 256 not in allowed:
                raise RuntimeError("invalid emitted field order")
            record.append(t)
            self.decoder = record.copy()
            self.backend.forward(t)
        if self.backend.next_token != COMMIT:
            raise RuntimeError("missing emitted COMMIT")
        record.append(COMMIT)
        continuation = self.backend.forward(COMMIT)
        record.append(continuation)
        if continuation not in (STEP, HALT):
            raise RuntimeError("invalid emitted continuation")
        fields = {r: t % 256 for r, t in zip(k.FIELDS, record)}
        start = len(self.host.events)
        if fields[CONTROL] & 16:
            self.host.write(0xFF0F, fields[k.ACK])
        writes = []
        for flag, lo, hi, data in [(1, MLO, MHI, MVAL), (2, k.M2LO, k.M2HI, k.M2VAL)]:
            if fields[CONTROL] & flag:
                address = fields[lo] + 256 * fields[hi]
                if not self.compiled.tables.get("bus_control") or self.host.cpu_accessible(
                    address, self.bus_control, True
                ):
                    writes.append((flag, address, fields[data]))
        elapsed = self.read_elapsed
        for flag, address, value in writes:
            if advance and self.timing in ("mcycle", "reads"):
                offset = (
                    fields[CYCLES] - (8 if flag == 1 else 4)
                    if fields[CONTROL] & 16
                    else fields[CYCLES] - (4 if flag == 1 and fields[CONTROL] & 2 else 0)
                )
                self.host.tick(offset - elapsed)
                elapsed = offset
            if address == 0xFF46:
                self.validate_dma_source(value, fields)
            self.host.write(address, value)
        if len(self.program) >= 32768:
            bank = fields[k.ROMBANK] & (len(self.program) // 16384 - 1)
            self.host.mirror[0x4000:0x8000] = self.program[bank * 16384 : (bank + 1) * 16384]
        if self.compiled.tables and self.compiled.tables.get("mapper") == "mbc3":
            bank = fields[k.RAMBANK]
            enabled = bool(fields[k.RAMENABLE] & 1) and bank < 4
            for _, address, value in writes:
                if enabled and 0xA000 <= address < 0xC000:
                    self.eram[bank * 8192 + address - 0xA000] = value
            self.host.mirror[0xA000:0xC000] = (
                self.eram[bank * 8192 : (bank + 1) * 8192] if enabled else bytes([255]) * 8192
            )
        self.pending_events = start
        self.commits.append(tuple(record))
        self.decoder = []
        self.read_elapsed = 0
        if advance:
            self.host.tick(fields[CYCLES] - elapsed)
            self.flush_events()
        return fields, continuation

    def prepare_reads(self):
        """Read phases come from weights; the host has no opcode/address decoder."""
        self.read_elapsed = 0
        if self.compiled.tables.get("timed_fetches"):
            self.prepare_fetches()
        self.inject([Event(self.host.cycle, -3, k.PREPARE, "compiled-read-phase")])
        times = []
        for family in (k.READ_TIME, k.READ2_TIME):
            output = self.backend.next_token
            if output // 256 != family or output % 256 not in (0, 8, 12, 16):
                raise RuntimeError("invalid compiled read schedule")
            self.phase_tokens.append((self.host.cycle, output))
            times.append(output % 256)
            self.backend.forward(output)
        if times[1] and (not times[0] or times[1] != times[0] + 4):
            raise RuntimeError("invalid compiled second read schedule")
        for when, command in zip(times, (k.SAMPLE, k.SAMPLE2)):
            if not when:
                continue
            self.read_phase(when, command)

    def read_phase(self, when, command):
        if when < self.read_elapsed:
            raise RuntimeError("compiled read schedule moved backwards")
        self.inject(self.host.tick(when - self.read_elapsed))
        self.read_elapsed = when
        flags = self.host.bus_flags()
        if flags != self.bus_control:
            self.inject([Event(self.host.cycle, -1, flags, "bus-control")])
        self.inject([Event(self.host.cycle, -3, command, "compiled-read-phase")])

    def phase_output(self, family, allowed):
        output = self.backend.next_token
        if output // 256 != family or output % 256 not in allowed:
            raise RuntimeError("invalid compiled fetch schedule")
        self.phase_tokens.append((self.host.cycle, output))
        self.backend.forward(output)
        return output % 256

    def prepare_fetches(self):
        self.inject([Event(self.host.cycle, -3, k.BOUNDARY, "compiled-read-phase")])
        if not self.phase_output(k.FETCH_STATE, (0, 1)):
            return
        self.read_phase(4, k.FETCH_OPCODE)
        length = self.phase_output(k.FETCH_LENGTH, range(4))
        if length >= 2:
            self.read_phase(8, k.FETCH_OPERAND)
        if length >= 3:
            self.read_phase(12, k.FETCH_HIGH)

    def flush_events(self):
        if self.pending_events is None:
            raise RuntimeError("no pending peripheral interval")
        self.inject(self.host.events[self.pending_events :])
        self.pending_events = None

    def run(self, limit=10000):
        for _ in range(limit):
            fields, control = self.instruction()
            if control == HALT:
                return fields
        raise RuntimeError("instruction budget exhausted")

    def snapshot(self):
        return {
            "version": 3,
            "timing": self.timing,
            "bus_control": self.bus_control,
            "cpu": self.backend.snapshot(),
            "host": self.host.snapshot(),
            "inputs": copy.deepcopy(self.input_trace),
            "commits": copy.deepcopy(self.commits),
            "decoder": self.decoder.copy(),
            "pending_events": self.pending_events,
            "read_elapsed": self.read_elapsed,
            "phase_tokens": self.phase_tokens.copy(),
            "program": self.program,
            "eram": bytes(self.eram),
        }

    def restore(self, snapshot):
        if snapshot["version"] != 3:
            raise ValueError("incompatible machine snapshot")
        self.timing = snapshot["timing"]
        self.bus_control = snapshot["bus_control"]
        self.program = snapshot["program"]
        self.eram = bytearray(snapshot["eram"])
        self.backend.restore(snapshot["cpu"])
        self.host.restore(snapshot["host"])
        self.input_trace = copy.deepcopy(snapshot["inputs"])
        self.commits = copy.deepcopy(snapshot["commits"])
        self.decoder = snapshot["decoder"].copy()
        self.pending_events = snapshot["pending_events"]
        self.read_elapsed = snapshot["read_elapsed"]
        self.phase_tokens = snapshot["phase_tokens"].copy()


class PairedMachines:
    """Common-clock serial fixture for equal-duration guest instruction streams.

    Both CPUs remain separate tensor caches. This bounded scheduler rejects
    asymmetric cycle counts; it is not a general asynchronous link scheduler.
    """

    def __init__(self, left, right):
        from .peripherals import Link

        if left is right or left.host.cycle != right.host.cycle:
            raise ValueError("two isolated machines must start on the same cycle")
        self.left, self.right = left, right
        self.link = Link(left.host, right.host)

    def instruction(self):
        a, ac = self.left.instruction(advance=False)
        b, bc = self.right.instruction(advance=False)
        if a[CYCLES] != b[CYCLES]:
            raise RuntimeError("paired fixture requires equal instruction durations")
        self.link.tick(a[CYCLES])
        self.left.flush_events()
        self.right.flush_events()
        return (a, ac), (b, bc)


class LinkedMachines:
    """Common T-cycle scheduler with independent emitted instruction durations.

    CPU bus effects follow the same instruction-start convention as Machine.
    Peripheral input is delivered only when that CPU reaches its next boundary.
    No guest opcode or game state is inspected by this scheduler.
    """

    def __init__(self, left, right):
        from .peripherals import Link

        if left is right or left.host.cycle != right.host.cycle:
            raise ValueError("isolated link peers must share a starting clock")
        self.machines = [left, right]
        self.link = Link(left.host, right.host)
        self.remaining = [0, 0]
        self.pending = [None, None]
        self.finished = [False, False]

    def step(self):
        for i, machine in enumerate(self.machines):
            if self.remaining[i] == 0 and not self.finished[i]:
                self.pending[i] = machine.instruction(advance=False)
                self.remaining[i] = self.pending[i][0][CYCLES]
        active = [n for n in self.remaining if n > 0]
        if not active:
            return []
        elapsed = min(active)
        self.link.tick(elapsed)
        completed = []
        for i, machine in enumerate(self.machines):
            if self.remaining[i] <= 0:
                continue
            self.remaining[i] -= elapsed
            if self.remaining[i] == 0:
                machine.flush_events()
                fields, control = self.pending[i]
                self.finished[i] = bool(fields[k.STATUS] & 8)
                completed.append((i, fields, control))
                self.pending[i] = None
        return completed

    def snapshot(self):
        return {
            "version": 1,
            "machines": [m.snapshot() for m in self.machines],
            "remaining": self.remaining.copy(),
            "pending": copy.deepcopy(self.pending),
            "finished": self.finished.copy(),
            "edges": self.link.edges,
        }

    def restore(self, snapshot):
        if snapshot["version"] != 1:
            raise ValueError("incompatible link snapshot")
        for machine, saved in zip(self.machines, snapshot["machines"], strict=True):
            machine.restore(saved)
        if self.machines[0].host.cycle != self.machines[1].host.cycle:
            raise ValueError("link snapshot clocks differ")
        self.remaining = snapshot["remaining"].copy()
        self.pending = copy.deepcopy(snapshot["pending"])
        self.finished = snapshot["finished"].copy()
        self.link.edges = snapshot["edges"]
