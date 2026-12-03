<div align="center">

<img src="docs/images/qwengameboy-cover.webp" alt="Concept illustration of a handheld with a Qwen badge, green QWENBOY title and two original pixel robots" width="100%"/>

# QwenGameBoy

**A Game Boy CPU compiled into neural-network weights.**

Built by [Vincent Koc](https://vincent.build), building on
[Qwenputer](https://github.com/divagr18/qwenputer).

[Read the article](https://vincent.build/qwengameboy/) · [How it works](#how-it-works) · [Try it](#try-it) · [What works](#what-works) · [Docs](#docs) · [Contributing](#contributing)

</div>

What if a language model could run a game instead of imagining what happens next?

QwenGameBoy takes the Game Boy's processor, the **SM83**, and compiles every
instruction into Qwen3.5-compatible layers. Those layers do the arithmetic,
take the branches and read and write memory. The CPU is compiled, not trained: instruction execution is deterministic.

A pretrained Qwen language model can sit alongside it and choose which button to
press. Both sets of weights live in one file, and a custom runtime routes between
them: Qwen picks an action, and the compiled processor runs the game.

It is a research project, not a practical Game Boy emulator. Read the
[companion article](https://vincent.build/qwengameboy/) for the Qwen-controlled
gameplay, link-cable demos and the engineering behind them.

## A look inside

<img src="docs/images/gameplay-step.gif" alt="Recorded Pokémon Red replay: a scripted RIGHT moves the player one tile, beside the compiled CPU's registers and memory" width="100%"/>

*One scripted RIGHT, one tile forward. Recorded gameplay from a prepared save
state, executed by the compiled CPU with host-rendered graphics. Qwen is idle.
It did not choose this action. Playback is retimed, and the register/memory
panel is an explanatory visualization. Game imagery belongs to its rights
holders and is not covered by the MIT licence.*

## How it works

There are three parts, and keeping them separate is the point:

1. **Qwen chooses.** Frozen Qwen3.5 text layers read a short text description
   of the screen and reply with a button press. There is no vision model.
2. **The compiled CPU executes.** Generated weights implement the SM83's
   registers, arithmetic and control flow. Cartridge ROM and RAM live in the
   model's recurrent state. The full-memory build has 176 CPU layers next to
   Qwen's 24 text layers.
3. **The host handles peripherals.** Graphics, timers, DMA, buttons and the link
   cable are ordinary host code. Independent reference emulators check the
   results afterwards. They never supply the CPU's answers.

The combined file needs this project's **custom routed runtime**. It is not a
stock Hugging Face checkpoint you can prompt into playing games. The standalone
CPU compiler has its own stock Hugging Face save/load checks.

## Try it

You need **Python 3.13** and [uv](https://docs.astral.sh/uv/). The first check
uses original homebrew code, so no cartridge or Qwen download is needed:

```sh
uv sync --frozen --python 3.13
uv run python -m qwengameboy.validate --reload --sparse
```

That compiles a small CPU, runs it, compares every instruction with a reference
and checks that the saved checkpoint reloads. Then:

```sh
uv run pytest -q                                      # test suite
uv run python -m qwengameboy.capacity --full-memory   # full 1 MiB memory build
```

The [getting-started guide](docs/GETTING_STARTED.md) covers compiling a
checkpoint and running a cartridge. The [Qwen guide](docs/QWEN.md) adds the
pinned Qwen weights and exports a checked run to an offline HTML replay.
Opening the replay does not run the model.

## What works

- **Compiled CPU and memory.** Every documented base and CB opcode, MBC3 bank
  switching and recurrent ROM/RAM, checked against independent references.
- **Qwen plus CPU.** Qwen chooses guided actions, the compiled CPU executes the homebrew
  program and host-rendered frames are checked pixel by pixel. Both halves resume
  exactly after a save and reload.
- **Pokémon Red title screen.** The compiled CPU runs from the cartridge entry
  point (after the boot firmware) to the title screen, and every final pixel
  matches an independent renderer.
- **A scripted battle turn.** From a prepared save state, 28 fixed button
  presses run for 1,272 frames. All 13,520,814 instruction records and every
  frame matched SameBoy.
- **Pokémon trading.** Two compiled CPU instances, joined by a host-relayed
  virtual link cable, have been validated trading Pokémon. Like the battle,
  this uses prepared states and scripted buttons. Qwen does not drive it.

### Limits

- **Not real-time.** The checked battle took hours on a laptop, including
  independent validation. That is a correctness run, not a gameplay benchmark.
- **The host still owns the hardware around the CPU.** Rendering, timers, DMA,
  input and serial transport are host code, documented in
  [the reference](docs/REFERENCE.md#host-peripherals).
- **Not yet established:** running the boot ROM, audio synthesis and general
  cartridge compatibility. An earlier battle comparison against the coarser
  Peanut-GB reference still disagrees on RNG and some pixels.

No game ROMs, boot ROMs, extracted assets, saves or model checkpoints are
included. The short gameplay replay above is the only third-party game visual included.
Read [rights and distribution](docs/RIGHTS.md) before sharing generated files.

## Docs

[docs/README.md](docs/README.md) is the full index. The main guides:

- **[Architecture](docs/ARCHITECTURE.md):** design rules, code map, memory and
  capacity.
- **[Getting started](docs/GETTING_STARTED.md):** install, compile, run,
  snapshots and private cartridge runs.
- **[Qwen controller and combined model](docs/QWEN.md):** text interface,
  routing, snapshots and offline replay.
- **[Verification](docs/VERIFICATION.md):** references, results and scope, link
  cable and trading.
- **[Performance](docs/PERFORMANCE.md):** exact optimizations and how to measure
  them.
- **[Reference](docs/REFERENCE.md):** token format, bus phases, DMG I/O and host
  profiles.
- **[Rights and distribution](docs/RIGHTS.md)**, [provenance](PROVENANCE.md) and
  [third-party notices](THIRD_PARTY_NOTICES.md).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). The short version: the CPU must run in
emitted weights, references only check, and each doc claim needs a test behind
it.

## Credits

Built by [Vincent Koc](https://github.com/vincentkoc). I write about experiments
like this at [vincent.build](https://vincent.build).

[Divyansh Agrawal's Qwenputer](https://github.com/divagr18/qwenputer) supplies
the circuit-compiler machinery this project builds on.
[NESformer](https://github.com/dbreunig/nesformer) is a related direct-CPU
experiment. [Peanut-GB](https://github.com/deltabeard/Peanut-GB) and
[SameBoy](https://github.com/LIJI32/SameBoy) serve as independent references,
never as the CPU backend.

Game Boy and Pokémon are trademarks of their respective owners, and Qwen is a
third-party model family. The names identify what this project studies. It is
not affiliated with or endorsed by Nintendo, The Pokémon Company or the Qwen
team, and attribution is not permission to redistribute their content.

## Licence

Original code, homebrew fixtures and documentation: [MIT](LICENSE).
[Third-party notices](THIRD_PARTY_NOTICES.md) cover adapted code, and
[PROVENANCE.md](PROVENANCE.md) records pinned upstream sources. Optional Qwen
weights remain Apache-2.0. Game imagery and marks are not MIT-licensed. See
[distribution requirements](docs/RIGHTS.md) before sharing model exports.
