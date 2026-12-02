# QwenGameBoy technical specification

QwenGameBoy compiles the Game Boy (DMG) SM83 CPU directly into
Qwen3.5-compatible layers, using Gated DeltaNet recurrent state as addressable
machine memory. Unmodified Game Boy software runs through that compiled circuit.
A pretrained Qwen model can optionally act as a text-based controller in the
same routed bundle.

This document states the design contract. [ARCHITECTURE.md](docs/ARCHITECTURE.md)
and [TRACE.md](docs/TRACE.md) describe the implementation and token ABI.

## Goals

- Execute the SM83 directly as compiler-generated weights. There is no
  emulator running on another compiled CPU (for example Qwenputer's RISC-V core).
- Hold authoritative guest memory, cartridge banks and mapper registers in
  recurrent state.
- Run original homebrew and owner-supplied cartridges, with Pokémon Red/Blue as
  the flagship workload: boot to title, battle and a two-instance serial trade.
- Integrate a pretrained Qwen model as a controller that sees text observations
  and issues button presses.

## Execution contract

1. **Four separate roles.** (a) Independent reference emulators and scalar
   oracles, (b) the compiler IR evaluator, (c) emitted model weights and their
   executors, (d) host peripherals and UI. They are labelled separately in code,
   reports and docs.
2. **CPU results come from weights.** Register updates, ALU results, branches,
   loads/stores, stack and bank selection are produced by compiled layers.
   Reference code may check them but never supplies them.
3. **Exact arithmetic.** Representations respect the emitter's bf16 constraints.
   Greedy output must be a unique finite maximum; no approximate argmax,
   tolerance, drift or inferred CPU state is accepted.
4. **Memory in recurrent state.** ROM is loaded once from the cartridge into
   read-only recurrent tables; instructions are not fetched through a host ROM
   callback. Writable RAM, VRAM, OAM, HRAM and mapper state are recurrent too.
5. **Disclosed host peripherals.** The PPU, timer, DMA, joypad and serial cable
   run on the host. Their effects reach the CPU only as explicit, timestamped
   trace inputs. The host mirror of VRAM/OAM is driven by generated writes.
   The host never computes game logic, edits party data or renders frames
   independently of executed guest code.
6. **Determinism.** No network access during execution. No learned model is
   needed to validate the circuit. Modified ROMs are never presented as
   unmodified execution.
7. **Complete snapshots.** A checkpoint includes every recurrent matrix,
   convolution history, pending token, partial trace record, mapper state and
   host peripheral state. A RAM dump alone is not a checkpoint.
8. **Honest measurement.** Report wall time, token counts, memory and backend
   configuration, keep setup separate from steady execution, and label any
   accelerated or replayed playback.

## Machine scope

- **Target:** original DMG. CGB, audio synthesis and MBC3 RTC are out of scope.
- **CPU:** the full SM83 instruction set including CB-prefixed operations;
  registers A/F/B/C/D/E/H/L, SP, PC; exact Z/N/H/C flags, DAA, signed SP
  arithmetic, HALT/STOP, interrupt priority, IME, EI delay, RETI and the HALT
  bug. Undefined opcodes trap.
- **Address map:** fixed and banked ROM windows, VRAM, cartridge RAM, WRAM and
  echo, OAM, the unusable region (reads FF), I/O, HRAM and IE.
- **Mapper:** MBC3 with power-of-two ROM sizes up to 128 banks (bank 0 remapped
  to 1), four 8 KiB RAM banks and RAM enable. Unavailable RAM/RTC selections
  read as open bus.
- **Timing:** the ABI preserves machine-cycle timing for timers, DMA, graphics
  and serial. Optional profiles emit per-access fetch/read/write phases
  ([READ_TIMING.md](docs/READ_TIMING.md)).
- **Idle reuse:** allowed only when bit-exact numeric state is proven to repeat;
  every T-cycle still advances the host ([IDLE_CACHE.md](docs/IDLE_CACHE.md)).

## Language-model integration

The pretrained model receives an explicit text observation (a shade grid of the
last completed frame plus counters) and returns strict JSON button actions. Its
language context is kept separate from CPU trace tokens. It is not a vision model
and does not see hidden CPU or cartridge state. See
[PLAYER.md](docs/PLAYER.md) and [MERGED_MODEL.md](docs/MERGED_MODEL.md).

## Data and rights

Commercial ROMs, boot ROMs, saves, extracted assets, prepared states and
generated checkpoints stay outside the repository. Owner-supplied cartridges
are verified against a private manifest. See [RIGHTS.md](docs/RIGHTS.md) and
[PROVENANCE.md](PROVENANCE.md).

## Upstream starting points

- [Qwenputer](https://github.com/divagr18/qwenputer): q35 compiler, IR,
  primitives and emitter (MIT). Generic machinery is adapted with attribution.
- [NESformer](https://github.com/dbreunig/nesformer): an analogous direct 6502
  circuit with a host PPU split. Used as a research reference only.
- [Peanut-GB](https://github.com/deltabeard/Peanut-GB) and
  [SameBoy](https://github.com/LIJI32/SameBoy): independent test references.
- [pret/pokered](https://github.com/pret/pokered): symbol and memory-layout
  reference for owner-built validation inputs.
- Pan Docs, RGBDS GBZ80 docs and the Mooneye Test Suite for hardware behaviour.

Exact revisions and adaptations are recorded in [PROVENANCE.md](PROVENANCE.md).
