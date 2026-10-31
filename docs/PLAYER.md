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
