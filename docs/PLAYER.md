# Local pretrained text-controller bridge

`player.py` keeps language context separate from emitted machine trace/cache.
The observation is a 20×18 grid of shade averages from the last completed screen,
its hash, frame counter and held buttons. Hidden CPU registers, cartridge RAM,
party data and instruction tokens are not exposed. This is text, not vision.

A language response must be exactly JSON, for example:

```json
{"buttons":["RIGHT"],"frames":1}
```

Only the eight named Game Boy buttons and integer frame durations 1–60 are
accepted. No commands, arbitrary memory writes or CPU results are accepted.
`Machine.set_buttons()` emits explicit joypad/interrupt inputs and a wake token
for a new press. The compiled CPU performs the subsequent JOYP load and program
logic. The frame runner advances only generated instruction cycles, with a
bounded instruction budget; an LCD-off or stalled guest returns a concrete error.

```python
from qwengameboy.player import LocalQwenPlayer, apply, observe

player = LocalQwenPlayer("checkpoints/qwen3.5-0.8b-player")
action = player.choose(observe(machine))
next_observation = apply(machine, action, instruction_budget=10000)
```

The adapter loads only an explicitly supplied local model with HF
`local_files_only=True` and `trust_remote_code=False`. No network or paid API is
used during play. Qwen3.5 multimodal checkpoints receive tokenized text only;
no image tensor is provided. Generated buttons enter the normal host controller
ABI, and never replace CPU tensor execution. This is an external text controller,
not pretrained language weights fused into the compiled circuit.

Public local-test checkpoint: Qwen/Qwen3.5-0.8B, revision
`2fc06364715b967f1860aea9cf38778875588b17`, Apache-2.0. Downloaded files and their
license stay under ignored `checkpoints/`; no learned weights are committed.
The strict parser, compiled JOYP read and STOP-wake path are unit-tested.
A successful controller smoke test must be reported separately from game play.

## Measured local pretrained smoke

Optional public-checkpoint acquisition (about 1.75 GB plus tokenizer files):

```sh
uv run hf download Qwen/Qwen3.5-0.8B \
  --revision 2fc06364715b967f1860aea9cf38778875588b17 \
  --local-dir checkpoints/qwen3.5-0.8b-player
```

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.playerproof \
  checkpoints/qwen3.5-0.8b-player --threads 4
```

The bounded original guest selects direction keys, enters STOP, reads JOYP after
wake, masks its low nibble, stores it in WRAM and stops. The language task
explicitly asks for only RIGHT for one frame. With a text observation of the
blank LCD, the pretrained model generated `{"buttons":["RIGHT"],"frames":1}`.
The compiled guest then stored `14`; all seven instruction commits (203 generated
CPU tokens) match the independent scalar oracle. Trace SHA-256:
`3048132361b2834fed4e2f4e7fba0b70b045d14c0edab088d970313d39fe60c5`.

On the same Darwin arm64 environment, CPU bf16 / four Torch threads: model load
3.2645 s, language choice 26.8337 s, four post-button compiled instructions
0.16656 s. These are separate language and CPU costs, not a gameplay FPS result.
The LCD remains off; the requested one-frame duration is parsed but not executed
by this ABI-only smoke. The general `apply()` frame runner is a separate path.
No claim of autonomous strategy, vision or pretrained-weight fusion follows.

An earlier prompt produced `"frames":[1]`; the strict parser rejected it before
any button input. The current prompt gives an explicit JSON example. Invalid
responses still fail, with no coercion to an allowed action.

The runner verifies the 1,746,942,600-byte learned weight file's SHA-256 against
the official pinned repository's LFS metadata:
`04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`.
It refuses a different weight file rather than mislabeling the report.

## Actual button-to-frame proof

The additional [private homebrew demo](DEMO.md) executes the requested frame
duration through emitted fetch/read/write phases and DMG I/O gates. The same
pinned pretrained model chose RIGHT/1, and the original guest computed a sprite
shift before drawing a full frame. All 2,994 CPU commits match independently;
C-rendered pixels and the coordinate formula also match. Language generation
25.1683 s and compiled button-to-frame execution 251.9097 s are separate costs.
This closes the LCD-off duration limit of the ABI smoke for this fixture; it
still proves an explicit controller task, not autonomous game strategy.
