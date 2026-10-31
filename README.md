# QwenGameBoy

A direct SM83 circuit compiled into Qwen3.5-compatible neural weights.

**Working early CPU proof, not a complete Game Boy or Pokémon demo.** The
standalone emitted model free-runs a homebrew loop and recurrent RAM store/load,
checked against an independent scalar oracle. Stock Hugging Face checkpoint
save/load reproduces the same generated trace. No emulator runs inside RISC-V.

```sh
uv sync --frozen --python 3.13
uv run pytest -q
uv run python -m qwengameboy.validate --reload --sparse
```

The validation command creates a disposable checkpoint in the system temporary
directory for stock loading, verifies it, then removes it. No pretrained model
download is needed. Dependencies are locked in `uv.lock`.

See [architecture and exact supported subset](docs/ARCHITECTURE.md),
[trace contract](docs/TRACE.md), [measured baseline](docs/BASELINE.md),
[current gaps](STATUS.md), [provenance](PROVENANCE.md), and [full spec](SPEC.md).
Commercial ROMs, assets and saves are not included.
