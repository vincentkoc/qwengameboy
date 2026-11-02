"""Ordinary button sequences with checked, resumable frame deadlines.

This controller supplies buttons only. It never supplies CPU results, RAM or
reference pixels, and its frame clock is the disclosed host PPU's clock.
"""

import copy
import json
from types import SimpleNamespace

from .player import Action, ActionRun


def parse_actions(data):
    if not isinstance(data, list) or not 1 <= len(data) <= 4096:
        raise ValueError("action script requires 1..4096 strict button/frame objects")
    return tuple(Action.parse(json.dumps(value)) for value in data)


def snapshot_boundary(machine, *, controller_history=None):
    """Read-only controller admission view; no execution or button methods."""
    host, cpu = machine["host"]["state"], machine["cpu"]
    # This read-only view has no execution or button methods. Reuse the real
    # controller's admission checks without constructing an inference backend.
    return SimpleNamespace(
        backend=SimpleNamespace(model_hash=cpu["model_hash"], position=cpu["position"]),
        host=SimpleNamespace(
            cycle=host["cycle"],
            completed_frames=host["completed_frames"],
            buttons=host["buttons"],
        ),
        commits=machine["commits"],
        input_trace=machine["inputs"],
        controller_history=controller_history,
    )


def completed_snapshot_actions(machine, saved, *, controller_history=None, allow_unstarted=False):
    """Inspect a complete executed interval; optionally exclude unstarted actions."""
    boundary = snapshot_boundary(machine, controller_history=controller_history)
    script = ActionScript.restore(boundary, saved)
    if (
        (not script.done and not allow_unstarted)
        or script.run is not None
        or not script.completed
        or script.start_frames != 0
    ):
        raise ValueError("comparison requires a completed script beginning at the prepared source")
    position, cycle = -1, -1
    for record in script.completed:
        binding = record["binding"]
        if (
            any(type(v) is not int for v in binding[1:])
            or binding[1] <= position
            or binding[2] <= cycle
        ):
            raise ValueError("completed script boundaries must advance position and clock")
        position, cycle = binding[1:3]
    if (
        sum(record["instructions"] for record in script.completed) != len(boundary.commits)
        or tuple(script.completed[-1]["binding"]) != script.binding[:5]
    ):
        raise ValueError("completed script does not cover the checked instruction interval")
    return script.actions[: script.index]


class ActionScript:
    def __init__(self, machine, actions):
        self.actions = parse_actions(actions)
        self.machine = machine
        self.index, self.run = 0, None
        self.completed = []
        self.start_frames = machine.host.completed_frames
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
        if self.binding != self.current_binding():
            raise ValueError("action script does not match checked machine position/clock/inputs")

    @property
    def done(self):
        return self.index == len(self.actions)

    def before_instruction(self):
        self.check_binding()
        if self.done:
            return False
        if self.run is None:
            self.run = ActionRun(self.machine, self.actions[self.index])
            self.binding = self.current_binding()
        else:
            self.run.check_binding()
        return True

    def checked_instruction(self):
        # The independent CPU/access comparison must finish before this call.
        if self.run is None:
            raise ValueError("action script has no pending instruction")
        self.run.instructions += 1
        self.run.binding = self.run.current_binding()
        self.binding = self.current_binding()
        if self.run.done:
            self.completed.append(self.run.snapshot())
            self.index += 1
            self.run = None

    def snapshot(self):
        self.check_binding()
        return {
            "version": 1,
            "actions": [{"buttons": list(a.buttons), "frames": a.frames} for a in self.actions],
            "index": self.index,
            "start_frames": self.start_frames,
            "completed": copy.deepcopy(self.completed),
            "pending": self.run.snapshot() if self.run is not None else None,
            "binding": self.binding,
        }

    def append_actions(self, actions):
        """Extend a finished plan without losing its checked source/history."""
        self.check_binding()
        if not self.done:
            raise ValueError("finish the pending script before appending actions")
        extra = parse_actions(actions)
        saved = self.snapshot()
        saved["actions"].extend(
            {"buttons": list(action.buttons), "frames": action.frames} for action in extra
        )
        return type(self).restore(self.machine, saved)

    @classmethod
    def restore(cls, machine, saved):
        if saved.get("version") != 1:
            raise ValueError("unsupported checked action script")
        script = cls(machine, saved["actions"])
        index, start = saved["index"], saved["start_frames"]
        if (
            type(index) is not int
            or not 0 <= index <= len(script.actions)
            or type(start) is not int
            or start < 0
            or not isinstance(saved["completed"], list)
            or len(saved["completed"]) != index
        ):
            raise ValueError("inconsistent checked action script progress")
        frame = start
        history = getattr(machine, "controller_history", None)
        if history is not None and (not isinstance(history, list) or len(history) > index):
            raise ValueError("inconsistent certified controller history")
        for i, (action, record) in enumerate(
            zip(script.actions[:index], saved["completed"], strict=True)
        ):
            if (
                record["version"] != 1
                or Action.parse(json.dumps(record["action"])) != action
                or record["start_frames"] != frame
                or record["target_frames"] != frame + action.frames
                or type(record["instructions"]) is not int
                or record["instructions"] < 1
                or len(record["binding"]) != 5
                or (
                    record != history[i]
                    if history is not None and i < len(history)
                    else record["binding"][0] != machine.backend.model_hash
                )
                or record["binding"][3] != frame + action.frames
                or record["binding"][4] != action.mask
            ):
                raise ValueError("inconsistent completed action deadline")
            frame += action.frames
        script.index, script.start_frames = index, start
        script.completed = copy.deepcopy(saved["completed"])
        script.binding = tuple(saved["binding"])
        script.check_binding()
        pending = saved["pending"]
        if pending is not None:
            if script.done:
                raise ValueError("completed action script has a pending action")
            run = ActionRun.restore(machine, pending)
            if run.action != script.actions[index] or run.start_frames != frame or run.done:
                raise ValueError("inconsistent pending action deadline")
            script.run = run
        elif machine.host.completed_frames != frame:
            raise ValueError("action script has an unaccounted frame interval")
        return script
