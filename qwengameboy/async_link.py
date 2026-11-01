"""Serializable common-clock scheduling of independent emitted CPU bus phases."""

import copy

from . import core as k
from .peripherals import Event, Link


class PhasedLinkedMachines:
    """Two isolated tensor CPUs with independently generated phase schedules.

    Scheduler state is explicit data, so a snapshot can retain one peer inside
    an instruction while the other has just reached its boundary. No opcode
    decoder or Python generator stack is part of this execution route.
    """

    def __init__(self, left, right):
        if left is right or left.host.cycle != right.host.cycle:
            raise ValueError("isolated link peers must share a starting clock")
        for m in (left, right):
            if m.timing != "reads" or not m.compiled.tables.get("timed_writes"):
                raise ValueError("asynchronous phased link requires full emitted bus profiles")
            if m.pending_events is not None or m.decoder or m.read_elapsed:
                raise ValueError("attach peers at complete instruction boundaries")
        self.machines = (left, right)
        self.link = Link(left.host, right.host)
        self.failed = False
        self.forward_tapes = None
        self.states = [
            {
                "stage": "boundary",
                "due": m.host.cycle,
                "start": m.host.cycle,
                "cursor": len(m.host.events),
                "queue": [],
                "result": None,
                "finished": False,
            }
            for m in self.machines
        ]

    def enable_forward_tapes(self, **bounds):
        """Opt in at any healthy phase; capture starts at each next boundary."""
        if self.failed or self.forward_tapes is not None:
            raise ValueError("forward tapes require a healthy unwrapped scheduler")
        from .feedback import NativeFeedbackExecutor
        from .feedback_tape import FeedbackTape
        from .forward_tape import ForwardTape

        tapes = []
        try:
            for m in self.machines:
                tape = (
                    FeedbackTape if isinstance(m.backend, NativeFeedbackExecutor) else ForwardTape
                )
                tapes.append(tape(m, **bounds))
        except Exception:
            for tape in tapes:
                tape.detach()
            raise
        self.forward_tapes = tapes

    def command(self, i, command):
        m = self.machines[i]
        source = (
            "compiled-write-phase"
            if command in (k.WRITE_PHASE, k.WRITE2_PHASE)
            else "compiled-read-phase"
        )
        m.inject([Event(m.host.cycle, -3, command, source)])

    def inputs(self, i, bus=False):
        m, state = self.machines[i], self.states[i]
        m.inject(m.host.events[state["cursor"] :])
        state["cursor"] = len(m.host.events)
        if bus:
            flags = m.host.bus_flags()
            if flags != m.bus_control:
                m.inject([Event(m.host.cycle, -1, flags, "bus-control")])

    def schedule(self, i, stage, offset):
        state = self.states[i]
        due = state["start"] + offset
        if due < self.machines[i].host.cycle:
            raise RuntimeError("compiled asynchronous schedule moved backwards")
        state["stage"], state["due"] = stage, due

    def next_bus(self, i):
        state = self.states[i]
        if state["queue"]:
            self.schedule(i, "bus", state["queue"][0][0])
        else:
            state["stage"], state["due"] = "commit", self.machines[i].host.cycle

    def transition(self, i):
        m, state = self.machines[i], self.states[i]
        stage = state["stage"]
        now = m.host.cycle
        if stage == "boundary":
            if self.forward_tapes is not None:
                self.forward_tapes[i].begin_record()
            state["start"] = now
            m.read_elapsed = 0
            m.phase_writes, m.phase_attempts = [], []
            self.inputs(i, bus=True)
            if self.forward_tapes is not None:
                result = self.forward_tapes[i].replay_atomic_record()
                if result is not None:
                    state["result"] = result
                    self.schedule(i, "end", result[0][k.CYCLES])
                    return None
            self.command(i, k.BOUNDARY)
            if m.phase_output(k.FETCH_STATE, (0, 1)):
                self.schedule(i, "opcode", m.fetch_edge)
            else:
                state["stage"] = "prepare"
        elif stage in ("opcode", "operand", "high"):
            self.inputs(i, bus=True)
            m.read_elapsed = now - state["start"]
            command = {"opcode": k.FETCH_OPCODE, "operand": k.FETCH_OPERAND, "high": k.FETCH_HIGH}[
                stage
            ]
            self.command(i, command)
            if stage == "opcode":
                state["length"] = m.phase_output(k.FETCH_LENGTH, range(4))
            if stage == "opcode" and state["length"] >= 2:
                self.schedule(i, "operand", m.fetch_edge + 4)
            elif stage == "operand" and state["length"] >= 3:
                self.schedule(i, "high", m.fetch_edge + 8)
            else:
                state["stage"] = "prepare"
        elif stage == "prepare":
            self.command(i, k.PREPARE)
            reads = [m.phase_output(f, m.read_offsets) for f in (k.READ_TIME, k.READ2_TIME)]
            if reads[1] and (not reads[0] or reads[1] != reads[0] + 4):
                raise RuntimeError("invalid asynchronous second read schedule")
            writes = [m.phase_output(f, m.write_offsets) for f in (k.WRITE_TIME, k.WRITE2_TIME)]
            ack = m.backend.next_token
            if ack // 256 not in (k.PHASE_ACK, k.NO_ACK):
                raise RuntimeError("invalid asynchronous IRQ acknowledge")
            m.phase_tokens.append((now, ack))
            m.backend.forward(ack)
            if ack // 256 == k.PHASE_ACK:
                m.host.write(0xFF0F, ack % 256)
            state["queue"] = [
                (when, command, flag, families)
                for when, command, flag, families in (
                    (reads[0], k.SAMPLE, 0, ()),
                    (reads[1], k.SAMPLE2, 0, ()),
                    (writes[0], k.WRITE_PHASE, 1, (k.W1LO, k.W1HI, k.W1VAL)),
                    (writes[1], k.WRITE2_PHASE, 2, (k.W2LO, k.W2HI, k.W2VAL)),
                )
                if when
            ]
            self.next_bus(i)
        elif stage == "bus":
            when, command, flag, families = state["queue"].pop(0)
            self.inputs(i, bus=True)
            m.read_elapsed = when
            self.command(i, command)
            if flag:
                lo, hi, value = [m.phase_output(f, range(256)) for f in families]
                address = lo + 256 * hi
                m.phase_attempts.append((flag, address, value))
                if m.host.cpu_accessible(address, m.bus_control, True):
                    if address == 0xFF46:
                        m.validate_dma_source(value, m.mapper_fields)
                    m.host.write(address, value)
                    self.inputs(i)
                    m.phase_writes.append((flag, address, value))
            self.next_bus(i)
        elif stage == "commit":
            elapsed = m.read_elapsed
            state["result"] = m._commit_instruction(advance=False)
            cycles = state["result"][0][k.CYCLES]
            if cycles < elapsed:
                raise RuntimeError("asynchronous bus phases exceed generated instruction duration")
            self.schedule(i, "end", cycles)
        elif stage == "end":
            m.flush_events()
            if self.forward_tapes is not None:
                self.forward_tapes[i].end_record()
            state["cursor"] = len(m.host.events)
            fields, control = state["result"]
            state["finished"] = bool(fields[k.STATUS] & 8)
            state["stage"], state["due"] = "boundary", now
            state["result"] = None
            return i, fields, control
        else:
            raise RuntimeError("invalid asynchronous scheduler stage")
        return None

    def step(self):
        """Run to at least one instruction end, keeping both T-cycle clocks equal."""
        if self.failed:
            raise RuntimeError("asynchronous link stopped; restore a healthy checkpoint")
        try:
            return self._step()
        except Exception:
            self.failed = True
            raise

    def _step(self):
        self.link.check_profiles()
        while True:
            now = self.machines[0].host.cycle
            if self.machines[1].host.cycle != now:
                raise RuntimeError("asynchronous link clocks diverged")
            completed = []
            for i, state in enumerate(self.states):
                # Do not start another instruction after reporting this peer's
                # end; the caller may inspect or snapshot that exact boundary.
                while not state["finished"] and state["due"] == now:
                    result = self.transition(i)
                    if result is not None:
                        completed.append(result)
                        break
            if completed:
                return completed
            active = [s["due"] for s in self.states if not s["finished"]]
            if not active:
                return []
            when = min(active)
            if when <= now:
                raise RuntimeError("asynchronous scheduler made no progress")
            self.link.tick(when - now)

    def set_buttons(self, peer, mask):
        """Ordinary input at the shared clock, including inside a peer record."""
        if self.failed:
            raise RuntimeError("asynchronous link stopped; restore a healthy checkpoint")
        if type(peer) is not int or peer not in (0, 1):
            raise ValueError("peer 0 or 1 required")
        if type(mask) is not int or not 0 <= mask <= 255:
            raise ValueError("byte button mask required")
        self.inputs(peer)
        self.machines[peer].set_buttons(mask)
        # Machine input has already been injected. Do not replay its host events
        # at the next phase; other pending cable events were drained above.
        self.states[peer]["cursor"] = len(self.machines[peer].host.events)

    def snapshot(self):
        if self.failed:
            raise RuntimeError("cannot snapshot failed asynchronous link")
        return {
            "version": 1,
            "machines": [m.snapshot() for m in self.machines],
            "states": copy.deepcopy(self.states),
            "edges": self.link.edges,
        }

    def restore(self, snapshot):
        if snapshot["version"] != 1 or len(snapshot["states"]) != 2:
            raise ValueError("incompatible asynchronous link snapshot")
        if any(
            saved["host"]["state"].get("serial_timing", "fixed") != "fixed"
            for saved in snapshot["machines"]
        ):
            raise ValueError("divider serial profile currently requires a disconnected cable")
        for m, state in zip(self.machines, snapshot["machines"], strict=True):
            m.restore(state)
        now = self.machines[0].host.cycle
        if self.machines[1].host.cycle != now:
            raise ValueError("asynchronous checkpoint clocks differ")
        self.states = copy.deepcopy(snapshot["states"])
        if any(s["due"] < now for s in self.states if not s["finished"]):
            raise ValueError("asynchronous checkpoint has a past deadline")
        self.link.edges, self.failed = snapshot["edges"], False
