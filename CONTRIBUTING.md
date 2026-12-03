# Contributing to QwenGameBoy

Thank you for helping. This page tells you how to set up, what rules a change
must follow and how to submit it. For the design, read
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The [docs index](docs/README.md)
lists every guide.

## Set up

You need Python 3.13, [uv](https://docs.astral.sh/uv/) and a C compiler.

```sh
uv sync --frozen --python 3.13
uv run pytest -q
uv run ruff check
```

Run a focused test file while you work:

```sh
uv run pytest -q tests/test_core.py
```

Some tests skip on purpose. They need a local Qwen model, a compiled checkpoint
or SameBoy sources, and each looks for an explicit path or environment variable.
No test downloads anything. See
[Verification](docs/VERIFICATION.md) for the optional ones.

Match the tests to your change:

| You change | Run |
|---|---|
| Circuit compiler, opcodes (`core.py`) | `tests/test_core.py`, `tests/test_compiled.py`, `tests/test_stock_core.py` |
| Bus phases, DMG I/O | `tests/test_timed_reads.py`, `tests/test_timed_fetches.py`, `tests/test_timed_writes.py`, `tests/test_dmg_io.py` |
| Host peripherals (`peripherals.py`, `machine.py`) | `tests/test_peripherals.py`, `tests/test_lcd_timing.py`, `tests/test_stat_irq.py`, `tests/test_dma_hardware.py`, `tests/test_timer_hardware.py` |
| Frames and PPU | `tests/test_full_frame.py`, `tests/test_dma_frame.py` |
| Link cable | `tests/test_phased_link.py`, `tests/test_async_link.py`, `tests/test_reference_link.py` |
| Native kernel, caches, replay | `tests/test_native.py`, `tests/test_idle_cache.py`, `tests/test_forward_tape.py` |
| Qwen controller, combined model | `tests/test_player.py`, `tests/test_merged.py` |
| Snapshots | `tests/test_checkpoint.py` |

## Rules for every change

These rules protect the main claim of the project. A change that breaks one is
not accepted.

1. **The CPU runs in emitted weights.** SM83 results come from compiled layers.
   That covers registers, ALU, branches, loads, stores, the stack and banking.
   Do not add a host opcode interpreter. Do not add a host instruction-fetch
   callback. Do not run an emulator on another compiled CPU.
2. **Keep the four roles separate and labelled.** The roles are an independent
   reference, the circuit IR evaluator, the emitted-weight executor and host
   peripherals. A reference checks results. It never feeds them back into
   execution. Validation and proof code (for example `validate.py`) compares the oracle with the circuit from outside. Executors and `Machine` never import the oracle.
3. **Use exact arithmetic.** Do not add an approximate argmax, an unchecked
   quantization of the CPU bank or a numerical tolerance in CPU validation. An
   optimization must be bit-exact and must keep a physical fallback. See
   [Performance](docs/PERFORMANCE.md#rules).
4. **Disclose host work.** The PPU, timer, DMA, joypad and serial port run on the
   host. Say so wherever you describe results.
5. **Claim only what is tested.** State the real scope of each result: homebrew
   or cartridge, prepared or uninterrupted, guided or autonomous.

## Add or change a feature

1. Write the test first, or with the change. Compare against an independent
   reference where one exists.
2. Keep new behaviour opt-in. The default must keep its old behaviour.
3. Bump the snapshot or peripheral schema version when you change a saved format.
   Make restore reject a state that it cannot interpret. It must never guess.
4. Update the doc that describes the feature (see [Documentation](#documentation)).
5. Run `uv run pytest -q` and `uv run ruff check` before you submit.

## Content and licences

- Never commit commercial ROMs, boot ROMs, extracted game assets, saves, runtime
  snapshots, generated checkpoints, credentials or machine-local receipts. Keep
  private files outside the checkout. The private tools reject destinations
  inside it. Keep it that way. `.gitignore` is a safety net, not a scanner.
- `docs/images/gameplay-step.gif` is the only owner-approved third-party game
  visual. Do not add other game media without the owner's approval. Follow
  [docs/RIGHTS.md](docs/RIGHTS.md).
- Before you adapt upstream code, pin the upstream commit and keep its notice.
  Record the adaptation in [PROVENANCE.md](PROVENANCE.md) and
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Do not edit existing licence
  texts, and do not relicense dependencies.
- The MIT licence covers original code, homebrew fixtures and documentation. It
  does not cover third-party material.

## Documentation

Docs describe the current design. They do not record history.

| Change | Update |
|---|---|
| Architecture, rule or scope | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| CLI flag, install or run step, snapshot format | [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) |
| Qwen controller or combined model | [docs/QWEN.md](docs/QWEN.md) |
| A new check, result or limit | [docs/VERIFICATION.md](docs/VERIFICATION.md) |
| Optimization or benchmark | [docs/PERFORMANCE.md](docs/PERFORMANCE.md) |
| Token format, bus phase, peripheral profile | [docs/REFERENCE.md](docs/REFERENCE.md) |
| Upstream source or notice | [PROVENANCE.md](PROVENANCE.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

Write plain, direct English. Use short sentences and one instruction per
sentence. Use exact commands that a reader can run. State the scope and the
limit of every result.

Keep these out of public docs:

- progress logs and status reports,
- timings from one-off runs,
- private hashes, receipts and machine paths,
- details of private cartridges, states or saves.

Put private notes in a directory outside the checkout. Add a new doc page only
when no current page fits. Check every link and CLI flag you add. Run
`uv run python -m qwengameboy.<module> --help` to confirm a flag name.

## Submit

- Make small, tested commits with clear messages.
- Do not force-push. Do not rewrite shared history.
- Describe in the pull request what you changed, which tests you ran and what the
  change does not cover.
