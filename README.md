<div align="center">

<img src="docs/images/qwengameboy-cover.webp" alt="Concept illustration of a handheld with a Qwen badge, green QWENBOY title and two original pixel robots" width="100%"/>

# QwenGameBoy

**A Game Boy CPU compiled into neural-network weights.**

Built by [Vincent Koc](https://vincent.build), building on
[Qwenputer](https://github.com/divagr18/qwenputer).

[How it works](#how-it-works) · [Try it](#try-it) · [What works](#what-works) · [Docs](#docs)

</div>

What if a language model could run a game instead of imagining what happens next?

QwenGameBoy takes the Game Boy's processor, the **SM83**, and compiles every
instruction into Qwen3.5-compatible layers. Those layers do the arithmetic,
take the branches and read and write memory. The CPU is compiled, not trained: instruction execution is deterministic.

A pretrained Qwen language model can sit alongside it and choose which button to
press. Both sets of weights live in one file, and a custom runtime routes between
them: Qwen picks an action, and the compiled processor runs the game.

It is a research project, not a practical Game Boy emulator. The companion
article is coming soon on [vincent.build](https://vincent.build).

## A look inside

<img src="docs/images/qwen-and-cpu.gif" alt="Animated replay: Qwen answers RIGHT, beside a diagram of the compiled CPU's registers and memory" width="100%"/>

*A recorded replay of a guided RIGHT action. The grid redraws the compiled CPU's
state; layer highlights are illustrative and playback is retimed, not real-time. All 2,991
instructions in this example matched a reference CPU.
[Static version](docs/images/qwen-and-cpu.png).*

<p align="center">
<img src="docs/images/battle-frame.png" alt="One Pokémon Red battle frame used to compare compiled SM83 execution with an independent reference" width="480"/>
</p>

*A Pokémon Red battle frame from one verification run. The compiled CPU played
a fixed button script from a prepared save state, and the host drew the pixels.
This image is the matching frame from an independent SameBoy replay; its hash
equals the compiled run's final frame. Qwen did not control this battle. Game
imagery belongs to its rights holders and is not covered by the MIT licence.*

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
   results afterwards; they never supply the CPU's answers.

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

The [combined-model guide](docs/MERGED_MODEL.md) adds the pinned Qwen weights,
and the [demo guide](docs/DEMO.md) exports a checked run to an offline HTML
replay. Opening the replay does not run the model.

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
  this uses prepared states and scripted buttons; Qwen does not drive it.

### Limits

- **Not real-time.** The checked battle took about six hours on a laptop,
  including validation. That is a correctness run, not a gameplay benchmark.
- **The host still owns the hardware around the CPU.** Rendering, timers, DMA,
  input and serial transport are host code, documented in
  [the trace contract](docs/TRACE.md).
- **Not yet established:** running the boot ROM, audio synthesis and general
  cartridge compatibility. An earlier battle comparison against the coarser
  Peanut-GB reference still disagrees on RNG and some pixels.

No game ROMs, boot ROMs, extracted assets, saves or model checkpoints are
included. The battle screenshot above is the only third-party game image.
Read [rights and distribution](docs/RIGHTS.md) before sharing generated files.

## Docs

- **Design:** [architecture](docs/ARCHITECTURE.md), [trace ABI](docs/TRACE.md),
  [technical specification](SPEC.md)
- **Running it:** [runtime and checkpoints](docs/RUNTIME.md),
  [Qwen controller](docs/PLAYER.md), [combined model](docs/MERGED_MODEL.md),
  [demos](docs/DEMO.md)
- **Verification:** [frame proofs](docs/FRAME_PROOF.md),
  [cartridge entry](docs/BOOT_PROOF.md),
  [prepared starts](docs/PREPARED_START.md),
  [SameBoy reference](docs/SAMEBOY_REFERENCE.md),
  [link cable](docs/PHASED_LINK.md)
- **Speed:** [baseline](docs/BASELINE.md), [performance](docs/PERFORMANCE.md)
- **Sources:** [provenance](PROVENANCE.md), [image notes](docs/images/README.md)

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
weights remain Apache-2.0; game imagery and marks are not MIT-licensed. See
[distribution requirements](docs/RIGHTS.md) before sharing model exports.
