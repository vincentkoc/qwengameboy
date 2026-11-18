"""Deterministic host ABI around an emitted-tensor CPU; no opcode interpreter.

The host observes generated fields and advances disclosed peripherals. All
peripheral responses are logged inputs written into recurrent machine memory.
"""

import copy

from . import core as k
from .circuit import COMMIT, CONTROL, CYCLES, HALT, MHI, MLO, MVAL, NOVAL, STEP, TRAP, token
from .history import copy_history
from .peripherals import Event, Peripherals
from .rom import initialize


class Machine:
    vector_feedback = False

    def __init__(
        self,
        compiled,
        weights,
        program,
        initial=None,
        memory=None,
        backend=None,
        timing="boundary",
        ram_image=None,
        eram_image=None,
        host_start=None,
        serial_timing="fixed",
        dma_timing="legacy",
        lcd_startup="legacy",
        lcd_timing="legacy",
        stat_timing="legacy",
        joypad_timing="legacy",
        audio_registers="legacy",
    ):
        prepared_off = isinstance(host_start, dict) and host_start.get("lcd_off") is True
        if prepared_off and (
            set(host_start) != {"lcd_off", "divider", "window_off_phase"}
            or type(host_start["window_off_phase"]) is not int
            or not 0 <= host_start["window_off_phase"] < 4
            or type(host_start["divider"]) is not int
            or not 0 <= host_start["divider"] < 65536
            or type(ram_image) not in (bytes, bytearray)
            or len(ram_image) != 65536
            or type(eram_image) not in (bytes, bytearray)
            or len(eram_image) != 32768
            or memory
            or ram_image[0xFF40] & 128
            or ram_image[0xFF44]
            or ram_image[0xFF07] & 4
            or ram_image[0xFF02] & 128
            or lcd_timing != "dmg"
            or lcd_startup != "dmg"
            or stat_timing != "dmg"
            or dma_timing != "dmg-cycle"
            or not compiled.tables.get("dmg_io")
        ):
            raise ValueError(
                "declared LCD-off start requires complete RAM and idle precise peripherals"
            )
        unqualified_preparation = (
            host_start is not None or ram_image is not None
        ) and not prepared_off
        if joypad_timing not in ("legacy", "dmg") or joypad_timing == "dmg" and (
            timing != "reads" or not compiled.tables.get("timed_writes")
            or not compiled.tables.get("dmg_io") or unqualified_preparation
        ):
            raise ValueError("DMG joypad timing requires emitted writes and a reset entry")
        if audio_registers not in ("legacy", "dmg") or (
            audio_registers == "dmg" and not compiled.tables.get("dmg_io")
        ):
            raise ValueError("DMG audio register read-back requires the emitted DMG I/O page")
        if bool(compiled.tables.get("feedback_command")) != self.vector_feedback:
            raise ValueError("vector feedback requires its explicit experimental machine")
        split_bus = compiled.tables.get("split_bus", False)
        if stat_timing not in ("legacy", "dmg") or (
            stat_timing == "dmg"
            and (
                lcd_timing != "dmg"
                or unqualified_preparation
                or timing != "reads"
                or not compiled.tables.get("timed_writes")
            )
        ):
            raise ValueError("DMG STAT timing requires a reset entry and DMG LCD/write clocks")
        if type(split_bus) is not bool:
            raise ValueError("invalid compiled split bus profile")
        if timing not in ("boundary", "mcycle", "reads"):
            raise ValueError("invalid bus timing")
        if bool(compiled.tables.get("timed_reads")) != (timing == "reads"):
            raise ValueError("timed-read circuit and reads timing must be selected together")
        if serial_timing not in ("fixed", "divider") or (
            serial_timing == "divider"
            and (
                unqualified_preparation
                or timing != "reads"
                or not compiled.tables.get("timed_writes")
            )
        ):
            raise ValueError("divider serial timing requires a reset entry")
        if dma_timing not in ("legacy", "dmg", "dmg-cycle") or (
            dma_timing in ("dmg", "dmg-cycle")
            and (
                unqualified_preparation
                or timing != "reads"
                or not compiled.tables.get("timed_writes")
            )
        ):
            raise ValueError("DMG DMA timing requires a reset entry with emitted write phases")
        if dma_timing == "dmg-cycle" and (
            lcd_timing != "dmg" or not split_bus or not compiled.tables.get("bus_start")
        ):
            raise ValueError("per-T DMA timing requires DMG LCD, split bus and start-of-M phases")
        self.timing = timing
        if lcd_startup not in ("legacy", "dmg") or (
            lcd_startup == "dmg"
            and (
                unqualified_preparation
                or timing != "reads"
                or not compiled.tables.get("timed_writes")
            )
        ):
            raise ValueError("DMG LCD startup requires a reset entry with emitted write phases")
        self.bus_control = 0
        if lcd_timing not in ("legacy", "dmg") or (
            lcd_timing == "dmg"
            and (
                unqualified_preparation
                or timing != "reads"
                or not compiled.tables.get("timed_writes")
            )
        ):
            raise ValueError("DMG LCD timing requires a reset entry with emitted write phases")
        self.compiled = compiled
        start = bool(compiled.tables.get("bus_start"))
        self.fetch_edge = 0 if start else 4
        self.read_offsets = (0, 4, 8, 12, 16) if start else (0, 8, 12, 16)
        self.write_offsets = (0, 4, 8, 12, 16, 20, 24) if start else (0, 8, 12, 16, 20, 24)
        if compiled.tables.get("lcd_power_edges"):
            if not start or lcd_timing != "dmg":
                raise ValueError("LCD power edges require the DMG start-of-M profile")
            self.write_offsets += (3, 7, 11, 15, 19, 23)
        if compiled.tables.get("dmg_palette_edges"):
            if not start or lcd_timing != "dmg":
                raise ValueError("DMG palette edges require the DMG start-of-M profile")
            self.write_offsets += (2, 6, 10, 14, 18, 22)
        if backend is None:
            from .native_backend import NativeExecutor

            backend = NativeExecutor
        self.backend = backend(weights)
        self.host = Peripherals(
            joypad_timing=joypad_timing,
            audio_registers=audio_registers,
            dmg_io=bool(compiled.tables.get("dmg_io")),
            serial_timing=serial_timing,
            dma_timing=dma_timing,
            lcd_startup=lcd_startup,
            lcd_timing=lcd_timing,
            split_bus=split_bus,
            stat_timing=stat_timing,
        )
        self.input_trace = []
        self.commits = []
        self.decoder = []
        self.pending_events = None
        self.read_elapsed = 0
        self.phase_tokens = []
        self.phase_writes = []
        self.phase_attempts = []
        self.memoized_instructions = 0
        self.memoized_forwards = 0
        self.inference_epoch = 0
        self.halt_io = None
        self.mapper_fields = {
            r: (initial or {}).get(r, 1 if r == k.ROMBANK else 0)
            for r in (k.ROMBANK, k.RAMBANK, k.RAMENABLE)
        }
        self.program = bytes(program)
        if ram_image is not None or eram_image is not None:
            if (
                ram_image is None
                or eram_image is None
                or len(ram_image) != 65536
                or len(eram_image) != 32768
            ):
                raise ValueError("paired 64 KiB / 32 KiB initial RAM images required")
            self.host.mirror[:] = ram_image
        self.eram = bytearray(eram_image) if eram_image is not None else bytearray(32768)
        self.host.mirror[: min(len(program), 32768)] = program[:32768]
        for address, value in (memory or {}).items():
            physical = address - 0x2000 if 0xE000 <= address < 0xFE00 else address
            self.host.mirror[physical] = value
            bank = (initial or {}).get(k.RAMBANK, 0)
            if 0xA000 <= address < 0xC000 and bank < 4 and (initial or {}).get(k.RAMENABLE, 0) & 1:
                self.eram[bank * 8192 + address - 0xA000] = value
        for field, address in [(k.IF, 0xFF0F), (k.IE, 0xFFFF)]:
            self.host.mirror[address] = (initial or {}).get(field, self.host.mirror[address])
        if serial_timing == "divider" and self.host.mirror[0xFF02] & 128:
            raise ValueError("divider serial timing requires an initially inactive transfer")
        self.sync_mapper(self.mapper_fields, [])
        if prepared_off:
            # Explicit reset peripheral condition while retaining declared guest
            # RAM/divider. This does not restore an arbitrary running PPU/DMA.
            self.host.divider = host_start["divider"]
            self.host.window_off_phase = host_start["window_off_phase"]
            self.host.mirror[0xFF04] = self.host.divider >> 8
        elif host_start is not None:
            serial_wait = host_start.get("serial_wait", False)
            if (
                ram_image is None
                or set(host_start)
                not in (
                    {"ly", "lcd_dot", "divider"},
                    {"ly", "lcd_dot", "divider", "serial_wait"},
                )
                or type(serial_wait) is not bool
                or any(type(host_start[name]) is not int for name in ("ly", "lcd_dot", "divider"))
                or not 144 <= host_start["ly"] <= 152
                or not 0 <= host_start["lcd_dot"] < 456
                or not 0 <= host_start["divider"] < 65536
                or not self.host.mirror[0xFF40] & 128
                or self.host.mirror[0xFF07] & 4
                or (
                    self.host.mirror[0xFF02] & 0x81 != 0x80
                    if serial_wait
                    else self.host.mirror[0xFF02] & 128
                )
                or any(a in (0xFF04, 0xFF44) for a in (memory or {}))
            ):
                raise ValueError(
                    "declared VBlank start requires RAM images, LCD on, idle timer and idle or declared unclocked external serial"
                )
            self.host.ly = host_start["ly"]
            self.host.lcd_dot = host_start["lcd_dot"]
            self.host.divider = host_start["divider"]
            self.host.mirror[0xFF44] = self.host.ly
            self.host.mirror[0xFF04] = self.host.divider >> 8
            stat = self.host.mirror[0xFF41]
            self.host.stat_line = bool(
                stat & 16 or stat & 64 and self.host.ly == self.host.mirror[0xFF45]
            )
        self.host.initialize_io()
        if ram_image is not None:
            from .ram import initialize as initialize_ram

            initialize_ram(self.backend, compiled, self.host.mirror, self.eram)
            initial = dict(initial or {})
            for field, address in ((k.IF, 0xFF0F), (k.IE, 0xFFFF)):
                initial.setdefault(field, self.host.mirror[address])
        if compiled.tables and compiled.tables["rom_size"]:
            initialize(self.backend, compiled, program)
            prompt = k.seed(b"", initial, memory)
        else:
            prompt = k.seed(program, initial, memory)
        self.feed(prompt[:-1])
        if self.host.dmg_io:
            self.inject(self.host.events.copy())

    def feed(self, tokens):
        for t in tokens:
            self.backend.forward(t)

    def enable_audio_readback(self):
        """Adopt DMG sound-register read-back at an instruction boundary.

        Retained bytes are taken as the last values written. Each correction
        enters the CPU as a logged host input, like any other peripheral
        response. Writes made while sound was off cannot be recovered from a
        legacy state, so adopt this before the guest depends on them.
        """
        if self.decoder or self.pending_events is not None or self.read_elapsed:
            raise RuntimeError("audio read-back is adopted only at an instruction boundary")
        if not self.host.dmg_io:
            raise ValueError("DMG audio register read-back requires the emitted DMG I/O page")
        if self.host.audio_registers == "dmg":
            return
        start = len(self.host.events)
        self.host.audio_registers = "dmg"
        self.host.settle_audio()
        self.inject(self.host.events[start:])

    def enable_halt_io(self):
        """Coalesce host-only DIV/STAT/LY/bus changes during generated HALT."""
        if (
            self.halt_io is not None
            or self.timing != "reads"
            or not self.compiled.tables.get("timed_fetches")
            or self.pending_events is not None
            or self.decoder
            or self.read_elapsed
        ):
            raise ValueError("HALT IO requires a fresh complete phased boundary")
        from .halt_io import HaltIO

        self.halt_io = HaltIO(self)
        if self.commits:
            self.halt_io.active = bool(self.commits[-1][k.FIELDS.index(k.STATUS)] % 256 & 4)

    def configure_lcd_while_off(self, *, timing, startup, stat_timing=None):
        """Select disclosed LCD profiles at an inactive, complete CPU boundary.

        No active PPU phase is inferred and no numeric CPU state is changed.
        The returned declaration belongs in the caller's proof provenance.
        """
        if timing not in ("legacy", "dmg") or startup not in ("legacy", "dmg"):
            raise ValueError("invalid inactive LCD configuration")
        h = self.host
        if stat_timing not in (None, "legacy", "dmg") or (
            (h.stat_timing if stat_timing is None else stat_timing) == "dmg" and timing != "dmg"
        ):
            raise ValueError("inactive DMG STAT configuration requires the DMG LCD clock")
        if (
            self.timing != "reads"
            or not self.compiled.tables.get("timed_writes")
            or self.pending_events is not None
            or self.decoder
            or self.read_elapsed
            or self.phase_writes
            or self.phase_attempts
            or h.mirror[0xFF40] & 128
            or h.ly
            or h.lcd_dot
            or h.ppu_x
            or h.lcd_first_line
            or h.startup_blank
            or h.ppu_hblank_at
            or h.stat_write_until
            or h.stat_write_mask
            or any(h.frame_pixels)
        ):
            raise ValueError(
                "LCD configuration requires a complete boundary with LCD off and reset latches"
            )
        declaration = {
            "cycle": h.cycle,
            "retired_records": len(self.commits),
            "previous": {"timing": h.lcd_timing, "startup": h.lcd_startup},
            "selected": {"timing": timing, "startup": startup},
            "condition": "LCD off; no active PPU phase or CPU numeric state imported",
        }
        h.lcd_timing, h.lcd_startup = timing, startup
        if stat_timing is not None:
            declaration["previous"]["stat_timing"] = h.stat_timing
            declaration["selected"]["stat_timing"] = stat_timing
            h.stat_timing = stat_timing
        self.inference_epoch += 1
        return declaration

    def injection_inputs(self, events):
        """Prepare logged host inputs without advancing model arithmetic."""
        if self.halt_io is not None:
            events = self.halt_io.filter(events)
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
            yield tuple(inputs)

    def inject(self, events):
        for inputs in self.injection_inputs(events):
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
        for index in range(160):
            address = self.host.dma_address(value * 256, index)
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
        if not self.decoder:
            if self.compiled.tables and self.compiled.tables.get("bus_control"):
                flags = self.host.bus_flags()
                if flags != self.bus_control:
                    self.inject([Event(self.host.cycle, -1, flags, "bus-control")])
            if self.timing == "reads":
                self.prepare_reads()
        return self._commit_instruction(advance)

    def _read_record(self):
        """Consume the model-generated record, including its register feedback."""
        record = self.decoder.copy()
        if not record:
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
        return record

    def _commit_instruction(self, advance):
        """Consume a prepared record; the paired phase driver owns its clock."""
        if self.pending_events is not None:
            raise RuntimeError("finish the pending peripheral clock before another instruction")
        record = self._read_record()
        continuation = record[-1]
        fields = {r: t % 256 for r, t in zip(k.FIELDS, record)}
        start = len(self.host.events)
        phase_writes = bool(self.compiled.tables.get("timed_writes"))
        if fields[CONTROL] & 16 and not phase_writes:
            self.host.write(0xFF0F, fields[k.ACK])
        attempts = []
        for flag, lo, hi, data in [(1, MLO, MHI, MVAL), (2, k.M2LO, k.M2HI, k.M2VAL)]:
            if fields[CONTROL] & flag:
                address = fields[lo] + 256 * fields[hi]
                attempts.append((flag, address, fields[data]))
        if phase_writes:
            if attempts != self.phase_attempts:
                raise RuntimeError("compiled write phases differ from final commit")
            writes = self.phase_writes.copy()
        else:
            writes = [
                (flag, address, value)
                for flag, address, value in attempts
                if not self.compiled.tables.get("bus_control")
                or self.host.cpu_accessible(address, self.bus_control, True)
            ]
        elapsed = self.read_elapsed
        if elapsed > fields[CYCLES]:
            raise RuntimeError("compiled bus phase exceeded instruction duration")
        for flag, address, value in [] if phase_writes else writes:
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
        self.sync_mapper(fields, writes)
        self.pending_events = start
        self.commits.append(tuple(record))
        if self.halt_io is not None:
            self.halt_io.committed(fields)
        self.decoder = []
        self.read_elapsed = 0
        self.phase_writes = []
        self.phase_attempts = []
        if advance:
            self.host.tick(fields[CYCLES] - elapsed)
            self.flush_events()
        return fields, continuation

    def sync_mapper(self, fields, writes):
        self.mapper_fields = {r: fields[r] for r in (k.ROMBANK, k.RAMBANK, k.RAMENABLE)}
        if len(self.program) >= 32768:
            bank = (
                fields[k.ROMBANK] & (len(self.program) // 16384 - 1)
                if self.compiled.tables.get("mapper") == "mbc3"
                else 1
            )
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

    def prepare_reads(self):
        """Read phases come from weights; the host has no opcode/address decoder."""
        self.read_elapsed = 0
        self.phase_writes = []
        self.phase_attempts = []
        if self.compiled.tables.get("timed_fetches"):
            self.prepare_fetches()
        times, writes, ack = self.phase_schedule()
        if ack is not None and ack // 256 == k.PHASE_ACK:
            self.host.write(0xFF0F, ack % 256)
        for when, command in zip(times, (k.SAMPLE, k.SAMPLE2)):
            if not when:
                continue
            self.read_phase(when, command)
        for flag, when, command, families in (
            (1, writes[0] if writes else 0, k.WRITE_PHASE, (k.W1LO, k.W1HI, k.W1VAL)),
            (2, writes[1] if writes else 0, k.WRITE2_PHASE, (k.W2LO, k.W2HI, k.W2VAL)),
        ):
            if not when:
                continue
            self.read_phase(when, command)
            lo, hi, value = [self.phase_output(family, range(256)) for family in families]
            address = lo + 256 * hi
            self.phase_attempts.append((flag, address, value))
            if self.host.cpu_accessible(address, self.bus_control, True):
                if address == 0xFF46:
                    self.validate_dma_source(value, self.mapper_fields)
                offset = len(self.host.events)
                if self.compiled.tables.get("dmg_palette_edges") and 0xFF47 <= address <= 0xFF49:
                    # The emitted edge starts the DMG palette conflict. Its
                    # intermediate OR byte lasts one T; the final byte follows.
                    # No CPU access occurs during this peripheral interval.
                    self.host.write(address, self.host.mirror[address] | value)
                    self.host.tick(1)
                    self.read_elapsed += 1
                    if not self.host.cpu_accessible(address, self.host.bus_flags(), True):
                        self.inject(self.host.events[offset:])
                        self.phase_writes.append((flag, address, value))
                        continue
                self.host.write(address, value)
                self.inject(self.host.events[offset:])
                self.phase_writes.append((flag, address, value))

    def phase_schedule(self):
        """Return the emitted timing fields and optional early IRQ acknowledgment."""
        self.inject([Event(self.host.cycle, -3, k.PREPARE, "compiled-read-phase")])
        times = []
        for family in (k.READ_TIME, k.READ2_TIME):
            output = self.backend.next_token
            if output // 256 != family or output % 256 not in self.read_offsets:
                raise RuntimeError("invalid compiled read schedule")
            self.phase_tokens.append((self.host.cycle, output))
            times.append(output % 256)
            self.backend.forward(output)
        if times[1] and (not times[0] or times[1] != times[0] + 4):
            raise RuntimeError("invalid compiled second read schedule")
        writes, ack = [], None
        if self.compiled.tables.get("timed_writes"):
            for family in (k.WRITE_TIME, k.WRITE2_TIME):
                writes.append(self.phase_output(family, self.write_offsets))
            ack = self.backend.next_token
            if ack // 256 not in (k.PHASE_ACK, k.NO_ACK):
                raise RuntimeError("invalid compiled early IRQ acknowledge")
            self.phase_tokens.append((self.host.cycle, ack))
            self.backend.forward(ack)
        return times, writes, ack

    def read_phase(self, when, command):
        if when < self.read_elapsed:
            raise RuntimeError("compiled read schedule moved backwards")
        self.inject(self.host.tick(when - self.read_elapsed))
        self.read_elapsed = when
        flags = self.host.bus_flags()
        if flags != self.bus_control:
            self.inject([Event(self.host.cycle, -1, flags, "bus-control")])
        source = (
            "compiled-write-phase"
            if command in (k.WRITE_PHASE, k.WRITE2_PHASE)
            else "compiled-read-phase"
        )
        self.inject([Event(self.host.cycle, -3, command, source)])

    def phase_output(self, family, allowed):
        output = self.backend.next_token
        if output == TRAP:
            raise RuntimeError("compiled CPU capacity/undefined-opcode trap")
        if output // 256 != family or output % 256 not in allowed:
            raise RuntimeError("invalid compiled bus phase")
        self.phase_tokens.append((self.host.cycle, output))
        self.backend.forward(output)
        return output % 256

    def prepare_fetches(self):
        self.inject([Event(self.host.cycle, -3, k.BOUNDARY, "compiled-read-phase")])
        if not self.phase_output(k.FETCH_STATE, (0, 1)):
            return
        edge = self.fetch_edge
        self.read_phase(edge, k.FETCH_OPCODE)
        length = self.phase_output(k.FETCH_LENGTH, range(4))
        if length >= 2:
            self.read_phase(edge + 4, k.FETCH_OPERAND)
        if length >= 3:
            self.read_phase(edge + 8, k.FETCH_HIGH)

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
        result = {
            "version": 5 if self.halt_io is not None else 4,
            "timing": self.timing,
            "bus_control": self.bus_control,
            "cpu": self.backend.snapshot(),
            "host": self.host.snapshot(),
            "inputs": copy_history(self.input_trace),
            "commits": copy_history(self.commits),
            "decoder": self.decoder.copy(),
            "pending_events": self.pending_events,
            "read_elapsed": self.read_elapsed,
            "phase_tokens": self.phase_tokens.copy(),
            "phase_writes": self.phase_writes.copy(),
            "phase_attempts": self.phase_attempts.copy(),
            "mapper_fields": self.mapper_fields.copy(),
            "program": self.program,
            "eram": bytes(self.eram),
            "memoized_instructions": self.memoized_instructions,
            "memoized_forwards": self.memoized_forwards,
        }
        if self.halt_io is not None:
            result["halt_io"] = self.halt_io.snapshot()
        return result

    def enable_packed_histories(self):
        """Losslessly replace CPU/phase storage; model and host state are untouched."""
        from .packed_history import PackedHistory

        commits = (
            self.commits
            if type(self.commits) is PackedHistory
            else PackedHistory(len(k.FIELDS) + 2, self.commits)
        )
        phases = (
            self.phase_tokens
            if type(self.phase_tokens) is PackedHistory
            else PackedHistory(2, self.phase_tokens)
        )
        self.commits, self.phase_tokens = commits, phases

    def enable_packed_events(self):
        """Losslessly store host/input histories; no event or model state changes."""
        from .packed_events import PackedEvents

        inputs = self.input_trace
        events = self.host.events
        if type(inputs) is not PackedEvents:
            inputs = PackedEvents(inputs)
        if type(events) is not PackedEvents:
            events = PackedEvents(events, paired=False)
        if not inputs.paired or events.paired:
            raise ValueError("packed input/host event modes differ from their contracts")
        self.input_trace, self.host.events = inputs, events

    def restore(self, snapshot):
        if snapshot["version"] not in (4, 5):
            raise ValueError("incompatible machine snapshot")
        if (snapshot["version"] == 5) != ("halt_io" in snapshot):
            raise ValueError("incompatible HALT IO snapshot version")
        halt_io = None
        if snapshot["version"] == 5:
            from .halt_io import HaltIO

            halt_io = HaltIO.from_snapshot(self, snapshot["halt_io"], snapshot["commits"])
        self.host.check_snapshot(snapshot["host"])
        if snapshot["host"]["state"].get("split_bus", False) != bool(
            self.compiled.tables.get("split_bus", False)
        ):
            raise ValueError("snapshot split bus profile differs from compiled gates")
        self.inference_epoch += 1
        self.memoized_instructions = snapshot.get("memoized_instructions", 0)
        self.memoized_forwards = snapshot.get("memoized_forwards", 0)
        self.timing = snapshot["timing"]
        self.bus_control = snapshot["bus_control"]
        self.program = snapshot["program"]
        self.eram = bytearray(snapshot["eram"])
        self.backend.restore(snapshot["cpu"])
        self.host.restore(snapshot["host"])
        self.input_trace = copy_history(snapshot["inputs"])
        self.commits = copy_history(snapshot["commits"])
        self.decoder = snapshot["decoder"].copy()
        self.pending_events = snapshot["pending_events"]
        self.read_elapsed = snapshot["read_elapsed"]
        self.phase_tokens = snapshot["phase_tokens"].copy()
        self.phase_writes = snapshot["phase_writes"].copy()
        self.phase_attempts = snapshot["phase_attempts"].copy()
        self.mapper_fields = snapshot["mapper_fields"].copy()
        self.halt_io = halt_io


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
        self.link.check_profiles(fixed_only=True)

    def instruction(self):
        self.link.check_profiles(fixed_only=True)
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
        self.link.check_profiles(fixed_only=True)
        self.remaining = [0, 0]
        self.pending = [None, None]
        self.finished = [False, False]

    def step(self):
        self.link.check_profiles(fixed_only=True)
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
        self.link.check_saved_profiles(snapshot["machines"], fixed_only=True)
        for machine, saved in zip(self.machines, snapshot["machines"], strict=True):
            machine.restore(saved)
        if self.machines[0].host.cycle != self.machines[1].host.cycle:
            raise ValueError("link snapshot clocks differ")
        self.remaining = snapshot["remaining"].copy()
        self.pending = copy.deepcopy(snapshot["pending"])
        self.finished = snapshot["finished"].copy()
        self.link.edges = snapshot["edges"]
