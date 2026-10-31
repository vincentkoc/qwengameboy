# Status

## Verified checkpoints
- M1: independent scalar SM83 oracle covers all documented base/CB decode paths.
  Original tests cover DAA, arithmetic boundaries, cycles, stack, EI delay,
  interrupt priority, HALT bug, MBC3 banking/RAM enable and execution from RAM.
  This is not an external compliance-suite or hardware proof.
- M2 early subset: **actual emitted bf16 Qwen3.5 model**, 21 homebrew instructions,
  252 generated tokens, exact differential PC/A/B/F/HALT/cycles/writes, recurrent
  ROM fetch and recurrent RAM store/clear/load. Stock HF save/load and exact-zero
  sparse backend reproduce the entire trace. No host CPU interpreter bypass.
- 26 tests; `uv run pytest -q`, `uv run ruff check qwengameboy tests`.
- Measured baseline and reproducible command: `docs/BASELINE.md`.

## Next gate
Expand compiled ISA and memory, then deterministic host peripherals/homebrew
frame validation. The direct-emission architecture risk is reduced, not finished.

## Real limits
The emitted subset is 13 base instructions, A/B/F/PC, 128-byte ROM, 128-byte
WRAM. See `docs/ARCHITECTURE.md`. Other registers, complete ISA, banking,
interrupts, RAM instruction fetch and peripherals are not compiled yet.
Reference bus operations are instruction-ordered, not mid-cycle accurate.
No hardware/compliance suites, complete snapshots, PPU/DMA/timer/joypad/serial,
Pokémon, evolution/trade, or pretrained-language integration claims.
No owner ROM/save supplied in this project; commercial validation awaits data,
while independent CPU/compiler work continues. No generated checkpoints,
commercial assets, credentials or local receipts are committed.
