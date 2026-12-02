# Contributing to QwenGameBoy

Start with [SPEC.md](SPEC.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Ground rules

- **The CPU runs in emitted weights.** SM83 results (registers, ALU, branches,
  loads/stores, stack, banking) must come from compiled layers. Never add a host
  opcode interpreter, a host instruction-fetch callback or an emulator running
  on another compiled CPU.
- **Keep the four roles separate and labelled:** independent reference,
  circuit IR evaluator, emitted-weight executor and host peripherals. References
  check results; they never feed them back into execution.
- **Exact arithmetic only.** No approximate argmax, unchecked quantization of the
  CPU bank, or numerical tolerances in CPU validation. Optimizations must be
  bit-exact and keep a physical fallback.
- **Disclose host work.** PPU, timers, DMA, joypad and serial are host-side;
  state that wherever results are described.
- **Claim only what is tested.** Describe each result with its real scope
  (homebrew vs. cartridge, prepared vs. uninterrupted, guided vs. autonomous).

## Content and licences

- Never commit commercial ROMs, boot ROMs, extracted game assets, saves, runtime
  snapshots, generated checkpoints, credentials or machine-local receipts.
  Private tools reject destinations inside the checkout; keep it that way.
- `docs/images/gameplay-step.gif` is the only owner-approved third-party game visual.
  Do not add other game media without the owner's approval. Follow
  [docs/RIGHTS.md](docs/RIGHTS.md).
- Pin upstream commits and keep their notices before adapting code. Record the
  adaptation in [PROVENANCE.md](PROVENANCE.md) and
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Workflow

- Use `uv sync --frozen --python 3.13`, then `uv run pytest -q` and
  `uv run ruff check`.
- Make small, tested commits. Do not force-push or rewrite shared history.
- Update the relevant doc when an API, CLI flag, snapshot schema or limitation
  changes. Keep progress logs, timings from one-off runs and private hashes out
  of the public docs.
