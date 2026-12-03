# Agent instructions

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. It holds the shared rules for
people and agents. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) before you
change the circuit, the runtime or a doc.

## Commands

```sh
uv sync --frozen --python 3.13
uv run pytest -q
uv run ruff check
```

## Hard rules

- Never add a host opcode interpreter, an instruction-fetch callback or an
  emulator that runs on another compiled CPU. SM83 results come from emitted
  weights.
- Never feed a reference result into execution. References only check.
- Never add an approximate argmax, an unchecked quantization of the CPU bank or a
  tolerance in CPU validation.
- Always disclose that the PPU, timer, DMA, joypad and serial port are host code.
- Only claim a result that a test covers. State its scope.
- Never commit ROMs, boot ROMs, game assets, saves, snapshots, checkpoints,
  credentials or machine-local receipts.
- Never add game media. `docs/images/gameplay-step.gif` is the only approved
  third-party game visual.
- Never edit `LICENSE`, relicense code or alter a licence text. You may edit
  [PROVENANCE.md](PROVENANCE.md) and
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) to record new upstream code
  with a pinned commit, and to keep existing notices accurate. Keep every
  existing notice.

## Working rules

- Do not commit or push unless the user asks.
- Do not force-push or rewrite shared history.
- Update the doc that matches your change. See the table in
  [CONTRIBUTING.md](CONTRIBUTING.md#documentation).
- Keep progress logs, one-off timings, private hashes and local paths out of
  public docs.
- Verify a CLI flag with `--help` before you document it.
- If a request conflicts with a rule above, stop and ask.
