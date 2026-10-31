# Status

## M1 checkpoint
- Independent scalar SM83 oracle implements all documented base/CB decode paths,
  flags, control flow/stack, signed SP, DAA, EI delay, interrupt priority and HALT bug.
- 25 original tests pass, including every documented opcode path, all CB paths,
  20,000 valid BCD add/sub cases, explicit illegal-opcode traps, stack, RAM
  execution and MBC3 bank masks/RAM enable. These are not external compliance proof.
- Trace/memory/host boundary specified in `docs/TRACE.md`.
- Generic Qwenputer machinery pinned with MIT notice. Project environment frozen
  in `uv.lock`: Python 3.13, Torch 2.15.0, Transformers 5.22.1, NumPy 2.5.4.
- Validation: `uv run pytest -q`; `uv run ruff check qwengameboy/reference.py tests`.

## Next gate
M2: minimal actual emitted Qwen3.5 SM83 subset, free-running generated trace,
independent differential check, stock HF save/load fidelity and measured baseline.

## Real limits
No compiled CPU proof yet. No compliance-suite or hardware-cycle validation.
The reference's bus operations are instruction-ordered, not mid-cycle accurate.
No PPU, DMA, timer, joypad, serial or RTC implementation yet. No Pokémon ROM or
save supplied in this project; commercial validation awaits owner data. No
commercial assets, pretrained weights, generated checkpoints or local receipts
are committed. This is not a working Pokémon demo.
