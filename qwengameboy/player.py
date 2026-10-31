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


def apply(machine, action, instruction_budget=100000):
    if not isinstance(action, Action):
        raise TypeError("validated Action required")
    goal = machine.host.completed_frames + action.frames
    machine.set_buttons(action.mask)
    for _ in range(instruction_budget):
        machine.instruction()
        if machine.host.completed_frames >= goal:
            return observe(machine)
    raise RuntimeError("action instruction budget exhausted; LCD off or guest not progressing")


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
