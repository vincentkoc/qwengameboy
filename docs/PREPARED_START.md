# Restricted reference-prepared execution

`qwengameboy.prepared` starts actual emitted weights from an explicitly private
reference-derived initial condition. It does not claim an emitted boot-to-title,
a restored hardware machine, or source peripheral equivalence. CPU registers
and RAM are declared once before execution. The independent scalar CPU starts
from the same declared values, then computes every result independently; it
never supplies production CPU results. Every subsequent fetch/read/write phase
is checked against its own bus clock.

Only a completed reference HALT with IME enabled, released buttons, in VBlank
(LY 144–152, dot 0–455), LCD enabled,
timer disabled and serial idle is accepted. HALT excludes a pending EI delay.
The declared divider and PPU position initialize the host; its shared STAT line
starts at the already-held level. This does not import a C fetch FIFO, timer
reload in flight, DMA progress or serial transfer. Those cases are unsupported.
The C reference's early I/O/overshoot limits still qualify the provenance.

The reference image is labeled input. The initial VBlank tail is partial and
does not qualify as a complete new frame. A complete newly executed interval
requires the following LY=0 through the next LY=0, with independently checked
CPU execution throughout. The existing original homebrew full-frame gate
remains separate; a prepared image cannot substitute for it.

```sh
uv run python -m qwengameboy.prepared \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --private-start /private/path/reference-start.safetensors \
  --private-report /private/path/prepared-proof.json \
  --save-state /private/path/prepared-checked.safetensors --instructions 64
```

Re-emit an older checkpoint to include [RAM slots](RAM_IMAGES.md). The full
1 MiB phased configuration has 1,940 RAM replicas; its regenerated numeric
model hash is identical to the preceding checkpoint. Only metadata differs.
Private source/report/snapshot destinations must stay outside Git. A checked
result can continue through the ordinary private boot snapshot runner.

An original stripe guest normally executes RAM writes, enables VBlank IRQs
and waits in HALT. A reference export starts actual full-phase weights, services
the pending IRQ and matches all CPU/bus phases. An eight-instruction disk split
replays exactly, including host state. Wrong provenance, missing HALT and an
active timer reject. This qualifies the initialization mechanism, not Pokémon
battle compatibility or pretrained game strategy.

The first private Red battle prefix passes 64 actual emitted instructions /
2,387 generated tokens / 624 T-cycles against independent CPU and bus phases.
Setup/execution: 2.960018 / 8.535976 s. Its ordinary-button preparation obtains
a starter, performs a genuine in-game save (original complemented checksum
checked privately), then enters the rival battle. This bounded prefix produces
no complete new frame or attack outcome. It is not emitted boot-to-battle.
