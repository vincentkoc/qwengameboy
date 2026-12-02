# Qwen as a text controller

`player.py` lets a pretrained Qwen model choose buttons. Its language context
stays separate from the CPU trace and cache.

## Observation and action

The observation is text: a 20×18 grid of shade averages from the last completed
screen, its hash, a frame counter and the held buttons. CPU registers,
cartridge RAM, party data and instruction tokens are not exposed. This is not
vision.

The model must answer with exactly one JSON object, for example:

```json
{"buttons":["RIGHT"],"frames":1}
```

Only the eight Game Boy buttons and integer durations of 1–60 frames are
accepted. Anything else (extra fields, `"frames":[1]`, commands, memory writes)
is rejected before any input is applied; nothing is coerced into a valid action.

`Machine.set_buttons()` emits explicit joypad/interrupt inputs, plus a wake token
for a new press. The compiled CPU then performs the JOYP read and all program
logic.

```python
from qwengameboy.player import LocalQwenPlayer, apply, observe

player = LocalQwenPlayer("checkpoints/qwen3.5-0.8b-player")
action = player.choose(observe(machine))
next_observation = apply(machine, action, instruction_budget=10000)
```

The adapter loads only an explicitly supplied local model with
`local_files_only=True` and `trust_remote_code=False`. No network or paid API is
used during play. Multimodal Qwen3.5 checkpoints receive tokenized text only.

## Getting the model

Pinned public checkpoint: Qwen/Qwen3.5-0.8B at
`2fc06364715b967f1860aea9cf38778875588b17` (Apache-2.0, about 1.75 GB). Files
stay under the ignored `checkpoints/` directory. The runners verify the weight
file's SHA-256 (recorded in [PROVENANCE.md](../PROVENANCE.md)) before loading and
refuse a different file.

```sh
uv run hf download Qwen/Qwen3.5-0.8B \
  --revision 2fc06364715b967f1860aea9cf38778875588b17 \
  --local-dir checkpoints/qwen3.5-0.8b-player
```

## Proofs

```sh
# Controller ABI smoke: Qwen chooses RIGHT, the CPU wakes and reads JOYP.
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.playerproof \
  checkpoints/qwen3.5-0.8b-player --threads 4

# Button-to-frame: Qwen chooses RIGHT, the CPU draws a full checked frame.
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

In the button-to-frame proof, an original homebrew guest waits in STOP. The
task explicitly asks for RIGHT for one frame. After the button edge wakes it,
the guest reads JOYP, positions a sprite, writes its tile and OAM, enables the
LCD and runs a complete 70,224-T frame. RIGHT puts the sprite at X=8; no press
would leave it at X=0. All 2,994 CPU commits match the scalar reference under
both bus sampling profiles, and the frame matches the coordinate formula and
the pinned C renderer. Without a local checkpoint the pretrained case skips and
the C-renderer branch checks still run.

This proves an explicit controller task from button to checked frame. It is not
autonomous strategy, vision, or a claim about Pokémon play.

## Continuing an action

`apply()` raises `ActionIncomplete` when its instruction budget runs out. Its
`.run` keeps the button mask and absolute frame deadline:

- `run.advance(next_budget)` continues; `False` means more instructions are needed.
- Save `run.snapshot()` alongside `machine.snapshot()`; after restoring the
  machine, call `ActionRun.restore(machine, saved_action)`.
- Restore never presses the button again or extends the deadline. Position,
  clock or button mismatches reject.

## Private cartridge runs

`bootproof` (see [BOOT_PROOF.md](BOOT_PROOF.md)) can take its next action from
the local player:

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.bootproof \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --resume /private/path/checked.safetensors \
  --save-state /private/path/action-checked.safetensors \
  --private-report /private/path/action-report.json \
  --instructions 20000 --save-every 2048 --idle-cache \
  --local-player checkpoints/qwen3.5-0.8b-player
```

The default task asks for one A press; `--player-task` changes the instruction.
The model sees only the `observe()` text. Choosing an action does not advance the
virtual CPU clock. The action is applied once; if the budget expires, resume to
the report's frame deadline without asking again. Responses and observations
stay in the private report.

### Scripted buttons

- `bootproof --actions actions.json` runs an array of strict button/frame
  objects (at most 4,096). `prepared --actions` starts one from a prepared state.
- Each action has an absolute completed-frame deadline. Checked snapshots keep
  the plan, completed deadlines, pending action and bindings.
- `--continue-actions` resumes an incomplete script; a plain `--resume` that
  would discard it is rejected. `--append-actions` extends a finished script
  without resetting guest state.
- `--stop-memory stop.json` stops once exact WRAM bytes stay stable, e.g.
  `{"version":1,"bytes":[[49152,42]],"stable_frames":1}` (1–64 addresses in
  C000–DFFF, 1–120 stable frames). It is a stopping condition only, not a
  pixel or gameplay check.

Scripts supply ordinary buttons only; every CPU record is still executed by
weights and checked against the scalar CPU. The compiled controller times
deadlines at LY=0, while the C reference uses VBlank; see
[PREPARED_START.md](PREPARED_START.md#completed-checked-scripts) for how
completed scripts are compared.
