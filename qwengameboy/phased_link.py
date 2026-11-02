"""Common-clock link for two CPUs with matching emitted bus schedules.

Only generated schedules are compared; opcodes and CPU results are never
decoded on the host. Asymmetric phase schedules deliberately fail closed.
"""

from . import core as k
from .peripherals import Event, Link


class PhasedPair:
    def __init__(self, left, right):
        if left is right or left.host.cycle != right.host.cycle:
            raise ValueError("two isolated CPUs must share a starting cycle")
        for m in (left, right):
            if m.compiled.tables.get("dmg_palette_edges"):
                raise ValueError("DMG palette conflict is not qualified for linked scheduling")
            if m.timing != "reads" or not m.compiled.tables.get("timed_writes"):
                raise ValueError("phased pair requires emitted fetch/read/write profiles")
        if left.fetch_edge != right.fetch_edge:
            raise ValueError("paired sampling profiles must match; use asynchronous scheduling")
        self.machines = (left, right)
        self.link = Link(left.host, right.host)
        self.failed = False
        self.elapsed = 0

    def outputs(self, family, allowed, same=False):
        values = [m.phase_output(family, allowed) for m in self.machines]
        if same and values[0] != values[1]:
            raise RuntimeError("phased pair requires matching generated bus schedules")
        return values

    def command(self, command):
        source = (
            "compiled-write-phase"
            if command in (k.WRITE_PHASE, k.WRITE2_PHASE)
            else "compiled-read-phase"
        )
        for m in self.machines:
            m.inject([Event(m.host.cycle, -3, command, source)])

    def phase(self, when, command):
        if when < self.elapsed:
            raise RuntimeError("compiled paired schedule moved backwards")
        offsets = [len(m.host.events) for m in self.machines]
        self.link.tick(when - self.elapsed)
        self.elapsed = when
        for m, offset in zip(self.machines, offsets):
            m.inject(m.host.events[offset:])
            m.read_elapsed = when
            flags = m.host.bus_flags()
            if flags != m.bus_control:
                m.inject([Event(m.host.cycle, -1, flags, "bus-control")])
        self.command(command)

    def instruction(self):
        if self.failed:
            raise RuntimeError(
                "phased pair stopped after a rejected schedule; restore a checkpoint"
            )
        try:
            return self._instruction()
        except Exception:
            self.failed = True
            raise

    def _instruction(self):
        self.link.check_profiles()
        if self.machines[0].host.cycle != self.machines[1].host.cycle:
            raise RuntimeError("paired clocks diverged")
        self.elapsed = 0
        for m in self.machines:
            if m.pending_events is not None or m.decoder or m.read_elapsed:
                raise RuntimeError("phased pair requires a complete instruction boundary")
            m.phase_writes, m.phase_attempts = [], []
            flags = m.host.bus_flags()
            if flags != m.bus_control:
                m.inject([Event(m.host.cycle, -1, flags, "bus-control")])
        self.command(k.BOUNDARY)
        if self.outputs(k.FETCH_STATE, (0, 1), same=True)[0]:
            edge = self.machines[0].fetch_edge
            self.phase(edge, k.FETCH_OPCODE)
            length = self.outputs(k.FETCH_LENGTH, range(4), same=True)[0]
            if length >= 2:
                self.phase(edge + 4, k.FETCH_OPERAND)
            if length >= 3:
                self.phase(edge + 8, k.FETCH_HIGH)
        self.command(k.PREPARE)
        reads = [
            self.outputs(family, self.machines[0].read_offsets, same=True)[0]
            for family in (k.READ_TIME, k.READ2_TIME)
        ]
        if reads[1] and (not reads[0] or reads[1] != reads[0] + 4):
            raise RuntimeError("invalid compiled paired second read")
        writes = [
            self.outputs(family, self.machines[0].write_offsets, same=True)[0]
            for family in (k.WRITE_TIME, k.WRITE2_TIME)
        ]
        for m in self.machines:
            ack = m.backend.next_token
            if ack // 256 not in (k.PHASE_ACK, k.NO_ACK):
                raise RuntimeError("invalid compiled paired IRQ acknowledge")
            m.phase_tokens.append((m.host.cycle, ack))
            m.backend.forward(ack)
            if ack // 256 == k.PHASE_ACK:
                self.link.write(m.host, 0xFF0F, ack % 256)
        for when, command in zip(reads, (k.SAMPLE, k.SAMPLE2)):
            if when:
                self.phase(when, command)
        for flag, when, command, families in (
            (1, writes[0], k.WRITE_PHASE, (k.W1LO, k.W1HI, k.W1VAL)),
            (2, writes[1], k.WRITE2_PHASE, (k.W2LO, k.W2HI, k.W2VAL)),
        ):
            if not when:
                continue
            self.phase(when, command)
            offsets = [len(m.host.events) for m in self.machines]
            for m in self.machines:
                lo, hi, value = [m.phase_output(family, range(256)) for family in families]
                address = lo + 256 * hi
                m.phase_attempts.append((flag, address, value))
                if m.host.cpu_accessible(address, m.bus_control, True):
                    if address == 0xFF46:
                        m.validate_dma_source(value, m.mapper_fields)
                    self.link.write(m.host, address, value)
                    m.phase_writes.append((flag, address, value))
            # A generated DIV/SC write can also clock the opposite endpoint.
            # Drain both hosts before either CPU commits its generated record.
            for m, offset in zip(self.machines, offsets, strict=True):
                m.inject(m.host.events[offset:])
        result = [m._commit_instruction(advance=False) for m in self.machines]
        cycles = [fields[k.CYCLES] for fields, _ in result]
        if cycles[0] != cycles[1] or cycles[0] < self.elapsed:
            raise RuntimeError("phased pair requires matching generated instruction durations")
        self.link.tick(cycles[0] - self.elapsed)
        for m in self.machines:
            m.flush_events()
        self.elapsed = 0
        return result

    def snapshot(self):
        if (
            self.failed
            or self.elapsed
            or any(
                m.pending_events is not None or m.decoder or m.read_elapsed for m in self.machines
            )
        ):
            raise RuntimeError("phased pair snapshot requires a healthy instruction boundary")
        return {
            "version": 1,
            "machines": [m.snapshot() for m in self.machines],
            "edges": self.link.edges,
        }

    def restore(self, snapshot):
        if snapshot["version"] != 1:
            raise ValueError("incompatible phased pair snapshot")
        Link.check_saved_profiles(snapshot["machines"])
        for m, state in zip(self.machines, snapshot["machines"], strict=True):
            m.restore(state)
        if self.machines[0].host.cycle != self.machines[1].host.cycle:
            raise ValueError("paired checkpoint clocks differ")
        self.link.edges = snapshot["edges"]
        self.failed, self.elapsed = False, 0
