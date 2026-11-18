"""Checked emitted execution with ordinary, resumable button actions.

SameBoy and the scalar CPU only check results. Neither supplies execution state.
Inputs and saves are forbidden inside the sole admitted HALT/IRQ record group.
"""

import ctypes as c
import hashlib
import json

from . import core as k
from .core_validate import compare
from .forward_tape import ForwardTape
from .player import Action, ActionRun
from .sameboy_compare import SameBoyCompare


def ideal_buttons(probe):
    """Select upstream's deterministic digital input, before new button edges.

    The original test adapter's first member is GB_gameboy_t, so its context
    address is also a valid GB pointer under the C first-member rule. This
    calls the pinned public peripheral API; it changes no CPU/RAM/clock state.
    Existing bounce timers must already be settled. Default oracle use keeps
    upstream's mechanical bounce emulation unchanged.
    """
    probe.check_open()
    setter = probe.lib.GB_set_emulate_joypad_bouncing
    setter.argtypes, setter.restype = [c.c_void_p, c.c_bool], None
    setter(probe.context, False)


class SameBoySession:
    def __init__(self, machine, reference, probe, clock_origin, *, forward_tape=None):
        if (
            machine.decoder
            or machine.pending_events is not None
            or machine.read_elapsed
            or reference.cycles != machine.host.cycle
            or reference.bus.clock != machine.host.cycle
        ):
            raise ValueError("scalar checker is not at the machine clock boundary")
        if forward_tape is not None and (
            not isinstance(forward_tape, ForwardTape)
            or forward_tape.machine is not machine
            or getattr(machine.backend.forward, "__self__", None) is not forward_tape
        ):
            raise ValueError("forward tape must own this emitted machine")
        self.machine, self.reference, self.probe = machine, reference, probe
        self.runner = forward_tape.step if forward_tape is not None else machine.instruction
        self.checker = SameBoyCompare(probe, clock_origin, machine.host.cycle)
        self.start_records = len(machine.commits)
        self.last_frame = machine.host.completed_frames
        self.frames, self.button_edges, self.completed_actions = [], [], []
        self.action = None
        self.input_offset = None
        self.failed = False
        self.binding = self.current_binding()

    def current_binding(self):
        m = self.machine
        return (
            m.backend.model_hash,
            m.backend.position,
            m.host.cycle,
            m.host.completed_frames,
            m.host.buttons,
            len(m.commits),
            len(m.input_trace),
        )

    def check_binding(self):
        if self.failed:
            raise ValueError("session failed validation; retain evidence before continuing")
        if self.binding != self.current_binding():
            raise ValueError("session machine changed outside checked execution")

    def require_boundary(self):
        self.check_binding()
        self.checker.require_boundary()
        if self.input_offset is not None:
            raise ValueError("button edge needs a checked instruction before saving")

    def begin_action(self, action):
        self.require_boundary()
        if self.action is not None:
            raise ValueError("resume the pending action instead of pressing again")
        if not isinstance(action, Action):
            raise TypeError("validated Action required")
        Action.parse(json.dumps({"buttons": list(action.buttons), "frames": action.frames}))
        self.input_offset = len(self.machine.input_trace)
        self.action = ActionRun(self.machine, action)
        self.probe.buttons(action.mask)
        self.button_edges.append(
            {
                "records": len(self.machine.commits),
                "t_cycles": self.machine.host.cycle,
                "sameboy_run_calls": self.checker.run_calls,
                "clock_8mhz": self.probe.stats()["clock_8mhz"],
                "mask": action.mask,
                "input_offset": self.input_offset,
            }
        )
        self.binding = self.current_binding()

    def adopt_audio_readback(self):
        """Adopt DMG sound-register read-back for a legacy state, between records.

        The corrections are ordinary logged host inputs. The scalar checker
        replays them with the next record, and SameBoy still judges every one.
        """
        self.require_boundary()
        self.input_offset = len(self.machine.input_trace)
        self.machine.enable_audio_readback()
        if self.action is not None:
            self.action.binding = self.action.current_binding()
        self.binding = self.current_binding()

    def pending_action(self):
        """Save alongside the complete machine, never as an execution checkpoint alone."""
        self.require_boundary()
        return self.action.snapshot() if self.action is not None else None

    def resume_action(self, saved):
        """Restore the deadline without repeating either machine's button edge."""
        self.require_boundary()
        if self.action is not None:
            raise ValueError("session already has a pending action")
        self.action = ActionRun.restore(self.machine, saved)

    def step(self):
        self.check_binding()
        m, ref = self.machine, self.reference
        offset = self.input_offset if self.input_offset is not None else len(m.input_trace)
        cycle = m.host.cycle
        try:
            fields, _ = self.runner()
            inputs = m.input_trace[offset:]
            ref.bus.begin(inputs, cycle)
            for event, _ in inputs:
                if event.address == -2:
                    if event.cycle != cycle:
                        raise ValueError("controller wake must be at the instruction boundary")
                    ref.stopped = False
            compare(m.commits[-1], ref)
            ref.bus.finish(fields[k.CYCLES])
            complete = self.checker.check(m, fields)
            if complete:
                if self.start_records + self.checker.checked_records != len(m.commits):
                    raise AssertionError("independent checker did not cover every CPU record")
                if m.host.completed_frames != self.last_frame:
                    if m.host.completed_frames != self.last_frame + 1:
                        raise AssertionError("completed frame was skipped")
                    actual, expected = m.host.last_frame, self.probe.pixels()
                    self.frames.append(
                        {
                            "frame": m.host.completed_frames,
                            "t_cycles": m.host.cycle,
                            "compiled_sha256": hashlib.sha256(actual).hexdigest(),
                            "sameboy_sha256": hashlib.sha256(expected).hexdigest(),
                            "all_pixels_equal": actual == expected,
                        }
                    )
                    if actual != expected:
                        raise AssertionError("independent completed frame differs")
                    self.last_frame = m.host.completed_frames
            if self.action is not None:
                self.action.instructions += 1
                self.action.binding = self.action.current_binding()
                if complete and self.action.done:
                    self.completed_actions.append(self.action.snapshot())
                    self.action = None
            self.input_offset = None
            self.binding = self.current_binding()
            return fields, complete
        except Exception:
            self.failed = True
            raise
