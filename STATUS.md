# Status

## Verified checkpoints
- M1: independent scalar SM83 oracle and explicit trace/token contract. All
  documented base/CB paths, DAA, stack, signed SP, IME/EI/RETI, interrupt priority,
  HALT bug, MBC3 masks/enable and RAM execution are tested. A separately pinned
  Peanut-GB C oracle agrees on the tested base/CB cases and 2,000 random ALU/DAA
  cases. This is not an external ROM compliance-suite or hardware proof.
- M2: actual emitted bf16 Qwen3.5 weights free-run the original 21-instruction
  loop/store/clear/load program. Stock HF checkpoint save/load reproduces every
  generated token. See `docs/BASELINE.md` for measured early baseline.
- Expanded M2: all documented base and CB opcode paths execute in emitted tensors
  and match independent registers, flags, cycles, ordered writes and continuation.
  Arithmetic boundaries, stack/RAM fetch, IRQ/EI/RETI, HALT bug and STOP/wake pass.
  Stock unmodified HF also executes a 7-instruction expanded CB/stack program:
  203 tokens in 57.2371 seconds, identical to the sparse tensor executor.
- M3 memory: packed recurrent ROM, compiled MBC3 banking and all four RAM banks.
  A full 1 MiB ROM + DMG memory configuration runs a 17-instruction boundary
  program: 493 tokens, 204 T-cycles, 37.2640 seconds, 2.78 GB peak process RSS.
  Dense chip size would be 67.33 GB bf16; sparse coordinate payload estimate is
  334.22 MB. Full dense stock loading has not been attempted. See architecture.
- Deterministic host peripheral primitives have separate timer, PPU, joypad,
  serial and DMA tests. Compiled host integration is the active next checkpoint.

## Validation
The full base/CB emitted path matrix passed in 544.73 seconds; the corrected
five-vector IRQ fixture passes separately. Stock expanded CPU, stock 1 MiB ROM
probe, C oracle and boundary capacity execution are separate fidelity surfaces.
No repo-wide benchmark or commercial compatibility result is inferred from them.
`uv run ruff check qwengameboy tests` and `git diff --check` pass.

## Remaining gates and real limits
M3 integration is in progress: host PPU has fixed mode timing and a static VRAM/OAM frame renderer,
not a pixel FIFO. The homebrew image is checked after 452 T-cycles, before a full
frame interval; tokens/frame and game FPS are unknown. CPU DMA bus restrictions
and precise intra-instruction I/O timing are not implemented. Guest VRAM/OAM and
CPU state remain recurrent; host mirrors serve disclosed rendering/DMA only.
RTC, CGB and audio are unsupported. No idle skipping is implemented.

No owner ROM/save has been supplied in the project. M4 Pokémon boot/battle and
M5 authentic evolution/trade require those external inputs; no commercial assets
were downloaded. Independent homebrew, compiler and serial work continue.
No pretrained Qwen layers are attached; M6 language-model play is not claimed.
No generated checkpoint, commercial asset, secret or local receipt is committed.
