<div align="center">

<img src="docs/images/qwengameboy-cover.webp" alt="Concept illustration of a handheld with a Qwen badge, green QWENBOY title and two original pixel robots" width="100%"/>

# QwenGameBoy

**A Game Boy CPU compiled into neural-network weights.**

Built by [Vincent Koc](https://vincent.build), building on
[Qwenputer](https://github.com/divagr18/qwenputer).

[How it works](#how-it-works) · [Try it](#try-it) · [What works](#what-works) · [Docs](#docs)

</div>

What if a language model could run a game instead of making up what happens next?

QwenGameBoy takes the Game Boy's processor—the **SM83**—and compiles its
instructions into Qwen3.5-compatible layers. Those layers do the arithmetic,
take branches and read and write memory. The CPU is compiled, not trained:
there is no guessing the next instruction.

A separate, pretrained Qwen language model can choose which button to press.
Both sets of weights can live in one file, with a custom runtime switching
between them. Qwen chooses an action; the compiled processor executes the game.

**The long-term goal is two instances exchanging game data over a virtual link
cable. A complete in-game trade is not demonstrated.** This is a research
project, not a practical replacement for a Game Boy emulator.

The companion article is forthcoming on [vincent.build](https://vincent.build).
Its planned path is `/qwengameboy/`; it is not published yet.

## A look inside

<img src="docs/images/qwen-and-cpu.gif" alt="Animated replay: Qwen answers RIGHT, beside a diagram of the compiled CPU's registers and memory" width="100%"/>

*Animated replay of a recorded, guided RIGHT action. The grid redraws the
compiled CPU's state; layer highlights are illustrative, and playback is not
real-time. The recorded example checked 2,991 instructions against a reference
CPU. [Static version](docs/images/qwen-and-cpu.png).*

<p align="center">
<img src="docs/images/battle-frame.png" alt="One Pokémon Red battle frame used to compare compiled SM83 execution with an independent reference" width="480"/>
</p>

*One verification example: a Pokémon Red battle frame. The compiled CPU ran
fixed inputs from an emulator-prepared state. This image comes from a SameBoy
replay and matches the compiled run's final frame hash. The host renders the
pixels. Qwen did not control this battle. This comparison does not establish
general game compatibility. Game imagery belongs to its respective rights
holders and is not covered by any source-code licence.*

## How it works

There are three parts, and the distinction matters:

1. **Qwen chooses.** Frozen Qwen3.5 text layers receive a text observation and
   return a button action. This is not vision, and a guided RIGHT request is
   not evidence of autonomous gameplay.
2. **The compiled CPU executes.** Generated weights implement the SM83's
   registers, arithmetic and instruction flow. Cartridge ROM and RAM are held
   in recurrent state. The full-memory configuration has 176 active CPU layers,
   alongside Qwen's 24 text layers.
3. **The host handles peripherals.** Graphics rendering, timers, DMA, buttons
   and serial transport remain host code. Independent reference implementations
   check results; they do not supply the CPU's answers.

The combined file needs our **custom routed runtime**. It is not a stock
Hugging Face model that plays Game Boy games through an ordinary chat prompt.
The standalone compiler has separate stock-HF save/load checks.

## Try it

You need **Python 3.13** and [uv](https://docs.astral.sh/uv/).
Start with the original homebrew validation—no cartridge or pretrained Qwen
download is needed:

```sh
uv sync --frozen --python 3.13
uv run python -m qwengameboy.validate --reload --sparse
```

This runs the compiled-CPU validation and checks checkpoint reloading.
Its temporary checkpoint is removed when validation finishes.

For the test suite:

```sh
uv run pytest -q
```

For the larger memory configuration:

```sh
uv run python -m qwengameboy.capacity --full-memory
```

The [combined-model guide](docs/MERGED_MODEL.md) explains how to add the pinned
pretrained Qwen weights. The [demo guide](docs/DEMO.md) covers inference and
exporting a checked run to an offline HTML replay. Opening that replay does not
run the model.

## What works

- **Compiled CPU and memory.** Documented base and CB opcode paths, MBC3
  banking, recurrent ROM/RAM, and original homebrew tests.
- **Qwen plus CPU.** Guided learned actions, independently checked homebrew
  frames, and save/reload continuation in one routed bundle.
- **A Pokémon Red title frame.** Standalone compiled execution from a disclosed
  post-firmware entry, with every final pixel checked. This does not establish
  hardware boot or the fidelity of the whole opening animation.
- **One scripted battle turn.** A reference-prepared starting state, 28 fixed
  actions, 1,272 checked frames and 13,520,814 checked records. One run, not a
  repeated benchmark or a Qwen-controlled battle.
- **Link primitives.** Two isolated compiled CPUs exchange homebrew serial
  data. An authentic Pokémon trade remains unfinished.

It is **not real-time**. The checked battle run took about six hours on a shared
laptop; that is an instrumented validation time, not a gameplay benchmark.
Audio synthesis, general cartridge compatibility and hardware boot remain
unqualified. An older battle run still has an unresolved RNG/pixel mismatch.

[STATUS.md](STATUS.md) keeps the detailed results, failed attempts and remaining
limits. One screenshot above shows Pokémon Red for the technical comparison.
No game ROMs, boot ROMs, extracted asset packs, saves or model checkpoints are included.
See [rights and distribution](docs/RIGHTS.md) before sharing generated files.

## Docs

- [Architecture](docs/ARCHITECTURE.md) and [trace contract](docs/TRACE.md)
- [Combined Qwen + CPU model](docs/MERGED_MODEL.md)
- [Demonstrations and offline replay](docs/DEMO.md)
- [Frame verification](docs/FRAME_PROOF.md) and [link-cable tests](docs/PHASED_LINK.md)
- [Runtime and checkpoints](docs/RUNTIME.md), [baseline](docs/BASELINE.md)
  and [performance measurements](docs/PERFORMANCE.md)
- [Current status](STATUS.md), [project specification](SPEC.md)
  and [provenance](PROVENANCE.md)
- [Image sources and presentation notes](docs/images/README.md)

## Credits

Built by [Vincent Koc](https://github.com/vincentkoc). I write about experiments
like this at [vincent.build](https://vincent.build).

[Divyansh Agrawal's Qwenputer](https://github.com/divagr18/qwenputer) supplies
the generic circuit machinery this project builds on.
[NESformer](https://github.com/dbreunig/nesformer) is a related direct-CPU
experiment. [Peanut-GB](https://github.com/deltabeard/Peanut-GB) and
[SameBoy](https://github.com/LIJI32/SameBoy) are used as independent references,
not production CPU backends.

Upstream code retains its own license notices; [PROVENANCE.md](PROVENANCE.md)
records the pinned sources and adaptations. Game Boy and Pokémon are trademarks
of their respective owners. Qwen is a third-party model family. These names identify the hardware, software or test
subject discussed here. This independent project is not affiliated with or
endorsed by Nintendo, The Pokémon Company or the Qwen team. Attribution is not
a grant of permission to redistribute their content.


## Licence

Original code, homebrew fixtures and project documentation: [MIT](LICENSE).
[Third-party notices](THIRD_PARTY_NOTICES.md) cover the adapted code. Optional
Qwen weights remain Apache-2.0; game imagery and marks are not MIT-licensed.
See [distribution requirements](docs/RIGHTS.md) before sharing model exports.
