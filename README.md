# QwenGameBoy

A direct SM83 circuit compiled into Qwen3.5-compatible neural weights.

**Verified compiled SM83, merged pretrained-Qwen and uninterrupted post-firmware
title-frame proofs; menu-selected Pokémon turns and serial trade remain pending.** The standalone emitted model
free-runs original homebrew and recurrent memory operations, checked against an
independent scalar oracle. Stock Hugging Face checkpoint save/load reproduces
the same generated trace. No emulator runs inside RISC-V. Private bounded
commercial frames and learned actions are checked; ROMs and assets are excluded.
The [compiled Red title frame](docs/FRAME_PROOF.md#uninterrupted-compiled-cartridge-title)
matches every independent PPU pixel at the fixed saved clock. Hardware boot
firmware and full startup/animation fidelity remain outside that result.

```sh
uv sync --frozen --python 3.13
uv run pytest -q
uv run python -m qwengameboy.validate --reload --sparse
```

The validation command creates a disposable checkpoint in the system temporary
directory for stock loading, verifies it, then removes it. No pretrained model
download is needed. Dependencies are locked in `uv.lock`.

The expanded compiler covers every documented base/CB opcode path and MBC3
banking. A sparse emitted-tensor configuration holds a 1 MiB ROM and full DMG
RAM; bounded execution matches the independent reference. Stock HF fidelity
is tested separately from optimized execution.

```sh
uv run python -m qwengameboy.capacity --full-memory
```

See [architecture and supported configurations](docs/ARCHITECTURE.md),
[trace contract](docs/TRACE.md), [measured baseline](docs/BASELINE.md), [runtime acceleration](docs/PERFORMANCE.md), [runtime and checkpoints](docs/RUNTIME.md),
[current gaps](STATUS.md), [provenance](PROVENANCE.md), and [full spec](SPEC.md).
Commercial ROMs, assets and saves are not included.

The [full-frame homebrew proof](docs/FRAME_PROOF.md) advances every LCD T-cycle
and agrees with an independent C renderer. [Compiled data-read phases](docs/READ_TIMING.md)
add timed recurrent loads. A separate [local pretrained controller smoke](docs/PLAYER.md)
checks Qwen-generated buttons through the emitted CPU; it is text-only and not
a Pokémon or autonomous game-play result.

The optional [DMG I/O profile](docs/DMG_IO.md) is checked against 142 selected
hardware-derived Mooneye vectors through original compiled homebrew.

The [private reproducible demo](docs/DEMO.md) now checks a local pretrained
RIGHT action through STOP wake, guest logic and a complete independently checked
homebrew frame: 2,994 emitted CPU instructions, no idle skipping.

The newer [combined-model proof](docs/MERGED_MODEL.md) loads pretrained Qwen text
layers and exact full-memory SM83 blocks from one safe bundle. Two learned
decisions, completed homebrew frames and fresh-loader continuation pass independent
checks. Its [offline replay exporter](docs/DEMO.md) produces one self-contained
HTML file from the retained evidence; the page performs no inference. The runtime
uses an explicit stream gate and host peripherals, rather than a stock-HF dense
merged model.

[Hardware-derived DMA and timer checks](docs/DMA_TIMER.md) cover start/restart
delay, source aliases and timer reload write windows through emitted CPU phases.
An optional beginning-of-M-cycle coefficient profile also matches the selected
rapid-toggle hardware observation; older checkpoints retain their timing.

[Paired full-phase serial](docs/PHASED_LINK.md) checks two isolated emitted CPUs,
independent references and an in-flight cable snapshot replay.

The full-phase link also supports independently generated peer schedules, with
394/468-instruction homebrew streams and mid-instruction cable disk replay.

[Private cartridge-entry validation](docs/BOOT_PROOF.md) now checks owner-supplied
Red/Blue inputs. The Red title proof above continues from a declared
post-firmware entry. Hardware boot firmware and general commercial compatibility
remain unqualified. ROM hashes, assets and receipts stay outside Git.
