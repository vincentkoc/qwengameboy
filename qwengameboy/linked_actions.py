"""Ordinary paired buttons with durable shared-clock deadlines.

Inputs are applied at the first independently checked peer completion at or
after the deadline. Actual application clocks are retained; this is not a
claim of cycle-exact replay of a reference controller.
"""

import copy


def parse_actions(actions):
    if not isinstance(actions, list) or not 1 <= len(actions) <= 4096:
        raise ValueError("paired script requires 1..4096 actions")
    result = []
    for action in actions:
        if not isinstance(action, dict) or set(action) != {"masks", "t_cycles"}:
            raise ValueError("paired action requires masks and t_cycles only")
        masks, cycles = action["masks"], action["t_cycles"]
        if (
            not isinstance(masks, list)
            or len(masks) != 2
            or any(type(m) is not int or not 0 <= m <= 255 for m in masks)
            or type(cycles) is not int
            or not 4 <= cycles <= 70224 * 10000
            or cycles % 4
        ):
            raise ValueError("two byte masks and a positive whole-M-cycle duration required")
        result.append({"masks": masks.copy(), "t_cycles": cycles})
    return result


class LinkedActionScript:
    def __init__(self, driver, actions):
        driver.check_running()
        self.driver, self.actions = driver, parse_actions(actions)
        self.index, self.deadline, self.started_at = 0, None, None
        self.start_checked, self.completed = None, []
        self.binding = self.current_binding()

    def current_binding(self):
        result = []
        for m in self.driver.scheduler.machines:
            result.extend(
                (
                    m.backend.model_hash,
                    m.backend.position,
                    m.host.cycle,
                    m.host.buttons,
                    len(m.commits),
                    len(m.input_trace),
                )
            )
        return tuple(result + self.driver.checked + self.driver.cursors)

    def check_binding(self):
        self.driver.check_running()
        if self.binding != self.current_binding():
            raise ValueError("paired script does not match checked model/clock/input position")

    @property
    def done(self):
        return self.index == len(self.actions)

    def before_step(self):
        self.check_binding()
        now = self.driver.scheduler.machines[0].host.cycle
        if self.deadline is not None and now >= self.deadline:
            self.completed.append(
                {
                    "index": self.index,
                    "started_at": self.started_at,
                    "completed_at": now,
                    "checked_records": [
                        n - start for n, start in zip(self.driver.checked, self.start_checked)
                    ],
                }
            )
            self.index += 1
            self.deadline = None
        if self.done:
            return False
        if self.deadline is None:
            action = self.actions[self.index]
            self.started_at, self.start_checked = now, self.driver.checked.copy()
            self.deadline = now + action["t_cycles"]
            for i, mask in enumerate(action["masks"]):
                self.driver.set_buttons(i, mask)
            self.binding = self.current_binding()
        return True

    def checked_step(self):
        self.driver.check_running()
        if self.deadline is None:
            raise ValueError("paired script has no pending checked step")
        self.binding = self.current_binding()

    def snapshot(self):
        self.check_binding()
        return copy.deepcopy(
            {
                "version": 1,
                "actions": self.actions,
                "index": self.index,
                "deadline": self.deadline,
                "started_at": self.started_at,
                "start_checked": self.start_checked,
                "completed": self.completed,
                "binding": self.binding,
            }
        )

    @classmethod
    def restore(cls, driver, saved):
        if saved.get("version") != 1:
            raise ValueError("incompatible paired action script")
        result = cls(driver, saved["actions"])
        index, deadline = saved["index"], saved["deadline"]
        now = driver.scheduler.machines[0].host.cycle
        if (
            type(index) is not int
            or not 0 <= index <= len(result.actions)
            or len(saved["completed"]) != index
            or tuple(saved["binding"]) != result.binding
        ):
            raise ValueError("paired script checkpoint binding/index mismatch")
        previous_end = -1
        for i, row in enumerate(saved["completed"]):
            if (
                row["index"] != i
                or type(row["started_at"]) is not int
                or type(row["completed_at"]) is not int
                or row["started_at"] < previous_end
                or row["completed_at"] < row["started_at"] + result.actions[i]["t_cycles"]
                or row["completed_at"] > now
            ):
                raise ValueError("paired script completed interval mismatch")
            previous_end = row["completed_at"]
        if deadline is not None:
            if (
                index == len(result.actions)
                or type(deadline) is not int
                or type(saved["started_at"]) is not int
                or not previous_end <= saved["started_at"] <= now
                or deadline != saved["started_at"] + result.actions[index]["t_cycles"]
                or not isinstance(saved["start_checked"], list)
                or len(saved["start_checked"]) != 2
                or any(
                    type(v) is not int or not 0 <= v <= n
                    for v, n in zip(saved["start_checked"], driver.checked)
                )
                or [m.host.buttons for m in driver.scheduler.machines]
                != result.actions[index]["masks"]
            ):
                raise ValueError("paired script pending interval mismatch")
        elif index not in (0, len(result.actions)):
            raise ValueError("paired script is missing its pending interval")
        result.index, result.deadline = index, deadline
        result.started_at = saved["started_at"]
        result.start_checked = copy.deepcopy(saved["start_checked"])
        result.completed = copy.deepcopy(saved["completed"])
        return result
