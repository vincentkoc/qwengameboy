"""Text-observation/button bridge with an optional local pretrained language model.

Language generation never supplies CPU results or sees machine trace tokens.
No model download, network API, vision claim or paid compute is implicit.
"""

import hashlib
import json
from dataclasses import dataclass

BUTTONS = {"RIGHT": 1, "LEFT": 2, "UP": 4, "DOWN": 8, "A": 16, "B": 32, "SELECT": 64, "START": 128}


@dataclass(frozen=True)
class Action:
    buttons: tuple
    frames: int

    @classmethod
    def parse(cls, text):
        data = json.loads(text)
        if (
            not isinstance(data, dict)
            or set(data) != {"buttons", "frames"}
            or not isinstance(data["buttons"], list)
        ):
            raise ValueError("expected buttons list and frames integer only")
        buttons = data["buttons"]
        frames = data["frames"]
        if any(not isinstance(b, str) or b not in BUTTONS for b in buttons) or len(
            set(buttons)
        ) != len(buttons):
            raise ValueError("invalid or duplicate button")
        if type(frames) is not int or not 1 <= frames <= 60:
            raise ValueError("frames must be 1..60")
        return cls(tuple(buttons), frames)

    @property
    def mask(self):
        return sum(BUTTONS[b] for b in self.buttons)


def observe(machine):
    """20x18 shade averages from the completed screen; no hidden RAM or CPU state."""
    frame = machine.host.last_frame
    rows = []
    for y in range(0, 144, 8):
        rows.append(
            "".join(
                str(sum(frame[(y + dy) * 160 + x + dx] for dy in range(8) for dx in range(8)) // 64)
                for x in range(0, 160, 8)
            )
        )
    return {
        "modality": "text shade grid, not vision",
        "frames": machine.host.completed_frames,
        "screen_sha256": hashlib.sha256(frame).hexdigest(),
        "grid": "\n".join(rows),
        "held_buttons": [name for name, bit in BUTTONS.items() if machine.host.buttons & bit],
    }


class ActionRun:
    """A button/frame deadline that survives bounded execution and checkpoints."""

    def __init__(self, machine, action):
        if not isinstance(action, Action):
            raise TypeError("validated Action required")
        self.machine, self.action = machine, action
        self.start_frames = machine.host.completed_frames
        self.target_frames = self.start_frames + action.frames
        self.instructions = 0
        machine.set_buttons(action.mask)
        self.binding = self.current_binding()

    def current_binding(self):
        m = self.machine
        return (
            m.backend.model_hash,
            m.backend.position,
            m.host.cycle,
            m.host.completed_frames,
            m.host.buttons,
        )

    def check_binding(self):
        if self.binding != self.current_binding():
            raise ValueError("action continuation does not match machine position/clock/buttons")

    @property
    def done(self):
        return self.machine.host.completed_frames >= self.target_frames

    def advance(self, instruction_budget):
        if type(instruction_budget) is not int or instruction_budget < 1:
            raise ValueError("positive instruction budget required")
        self.check_binding()
        if self.done:
            return True
        for _ in range(instruction_budget):
            self.machine.instruction()
            self.instructions += 1
            self.binding = self.current_binding()
            if self.done:
                return True
        return False

    def snapshot(self):
        self.check_binding()
        return {
            "version": 1,
            "action": {"buttons": list(self.action.buttons), "frames": self.action.frames},
            "start_frames": self.start_frames,
            "target_frames": self.target_frames,
            "instructions": self.instructions,
            "binding": self.binding,
        }

    @classmethod
    def restore(cls, machine, snapshot):
        if snapshot["version"] != 1:
            raise ValueError("unsupported action continuation")
        action = Action.parse(json.dumps(snapshot["action"]))
        run = cls.__new__(cls)  # Do not repeat the button press or reset its deadline.
        run.machine, run.action = machine, action
        run.start_frames, run.target_frames = snapshot["start_frames"], snapshot["target_frames"]
        run.instructions, run.binding = snapshot["instructions"], tuple(snapshot["binding"])
        if (
            run.target_frames != run.start_frames + action.frames
            or run.start_frames < 0
            or run.instructions < 0
            or machine.host.buttons != action.mask
            or not run.start_frames <= machine.host.completed_frames <= run.target_frames
        ):
            raise ValueError("inconsistent action continuation")
        run.check_binding()
        return run


class ActionIncomplete(RuntimeError):
    def __init__(self, run):
        self.run = run
        super().__init__("action instruction budget exhausted; resume the pending action run")


def apply(machine, action, instruction_budget=100000):
    if type(instruction_budget) is not int or instruction_budget < 1:
        raise ValueError("positive instruction budget required")
    run = ActionRun(machine, action)
    if not run.advance(instruction_budget):
        raise ActionIncomplete(run)
    return observe(machine)


class LocalQwenPlayer:
    """Separate HF language context, loading only an explicitly supplied local model."""

    def __init__(self, path, task="Choose the next useful game action."):
        from transformers import (
            AutoConfig,
            AutoModelForCausalLM,
            AutoModelForImageTextToText,
            AutoTokenizer,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            path, local_files_only=True, trust_remote_code=False
        )
        config = AutoConfig.from_pretrained(path, local_files_only=True, trust_remote_code=False)
        factory = (
            AutoModelForImageTextToText if config.model_type == "qwen3_5" else AutoModelForCausalLM
        )
        self.model = factory.from_pretrained(
            path, local_files_only=True, trust_remote_code=False, dtype="auto"
        ).eval()
        self.context = [
            {
                "role": "system",
                "content": 'Control the Game Boy using only the text screen observation. Return one JSON object and nothing else. Example format: {"buttons":["A"],"frames":1}. buttons is an array of names from RIGHT LEFT UP DOWN A B SELECT START. frames is a single integer from 1 through 60, never an array or string. The observation is text, not vision. Task: '
                + task,
            }
        ]
        self.last_response = None

    def choose(self, observation):
        import torch

        self.context.append({"role": "user", "content": json.dumps(observation)})
        prompt = self.tokenizer.apply_chat_template(
            self.context, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        inputs = self.tokenizer(prompt, return_tensors="pt")
        with torch.inference_mode():
            output = self.model.generate(**inputs, max_new_tokens=64, do_sample=False)
        text = self.tokenizer.decode(
            output[0, inputs["input_ids"].shape[1] :], skip_special_tokens=True
        )
        self.last_response = text
        try:
            action = Action.parse(text)
        except ValueError as error:
            raise ValueError(f"invalid pretrained action {text!r}: {error}") from error
        self.context.append({"role": "assistant", "content": text})
        return action
