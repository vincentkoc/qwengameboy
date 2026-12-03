# Verification

This page lists what the project checks, which results it supports and where
they stop. Commercial inputs, states and images stay private.

Contents: [Results](#results-and-scope) · [Checkers](#checkers) ·
[Homebrew checks](#homebrew-checks) · [SameBoy](#sameboy) ·
[Compare and export frames](#compare-and-export-frames) ·
[Link cable and trading](#link-cable-and-trading) ·
[Hardware experiments](#hardware-experiments) · [Limits](#limits)

## Results and scope

| Result | Scope |
|---|---|
| Every documented base and CB opcode on emitted weights | Compared with the scalar oracle. Path coverage (501 first-decode cases), not exhaustive operand coverage. |
| Homebrew frame: 70,224 T, 23,040 pixels | Original program. Matches a coordinate formula and the pinned Peanut-GB renderer. |
| Qwen chooses, CPU runs, host draws | Two guided RIGHT/1 actions on original homebrew. Not autonomous gameplay. |
| Pokémon Red to the title screen | Uninterrupted from the declared post-firmware entry. No buttons, no prepared state. About 22.4 million records were independently checked. The final frame of each screen matched an independent replay of the generated writes, and the **final** title frame matched pixel for pixel. This is a final-frame result, not an every-frame comparison. |
| Battle frame, HP change, damage calculation, evolution | Each starts from its own reference-prepared state. Separate intervals, not one game. |
| Scripted battle turn | Prepared state, 28 fixed button presses, 1,272 frames. All 13,520,814 instruction records and **every** completed frame matched SameBoy. Not autonomous. |
| Pokémon trade | Two compiled CPUs on a host-relayed cable. Validated from prepared states with scripted buttons. Qwen does not drive the trade. |

The title-screen run switched partway to [one-tap weights](PERFORMANCE.md#one-tap-weights) and later to [phase packets](PERFORMANCE.md#phase-packets), with explicit ledgered state projections. Its command is in [Getting started](GETTING_STARTED.md#run-a-cartridge).

Not established: running the boot ROM, audio synthesis, CGB, general cartridge
compatibility, silicon sub-cycle behaviour, vision, autonomous play and
real-time speed. An earlier whole-game battle comparison against the coarser
Peanut-GB reference still disagrees on RNG and some pixels.

## Checkers

A reference checks results. It never feeds them back into execution.

| Role | What it is |
|---|---|
| Scalar oracle (`reference.CPU`) | Independent SM83 and bus model. Every emitted commit must match it. |
| Circuit IR evaluator | Checks the compiled graph before emission. |
| Stock Hugging Face | Loads the emitted tensors as ordinary layers. Fidelity check on smaller circuits. |
| Peanut-GB (C) | Coarse test-only CPU and renderer. Pinned. |
| SameBoy Core (C) | Precise test-only CPU and PPU. Pinned. |

Only validation and proof code imports the oracle (for example `validate.py`,
`core_validate.py` and `linked_validation.py`). The executors and `Machine` never
import it. A commit records the pre-fetch PC, opcode, T-cycles, post-state and
ordered bus operations ([Reference](REFERENCE.md#reference-commit)).

Peanut-GB enters interrupts before it fetches the handler opcode, samples I/O
before it advances the instruction clock and drops scanline overshoot. Its clock
drifts from the compiled machine's, and it can disagree on LY reads at line
boundaries. Use it as a coarse second check and use SameBoy for precise
comparisons.

## Homebrew checks

These need no cartridge.

```sh
uv run python -m qwengameboy.frameproof              # final-M-cycle host writes
uv run python -m qwengameboy.frameproof --timed-bus  # emitted fetch/read/write phases
uv run python -m qwengameboy.frameproof --bus-start  # start-of-M sampling
uv run pytest tests/test_full_frame.py -q -s
```

`frameproof` also accepts `--full-memory` and `--vector-feedback`. The program
writes a striped sprite into recurrent VRAM, enables the LCD and runs about 2,985
instructions, then one complete 154-line frame. Every CPU commit matches the
scalar reference, including each access clock under phased profiles. All 23,040
pixels match both the formula and Peanut-GB's next stable image (Peanut-GB
suppresses its startup frame, and its timing is not used). Neither run is a speed
benchmark.

Other original cartridges check one feature each against SameBoy and formulas:

| Tests | Covers |
|---|---|
| `test_dma_frame.py`, `test_sameboy_frame.py` | Guest-driven HRAM DMA, OAM readback, objects |
| `test_sameboy_window_frame.py`, `test_window_enable.py`, `test_window_schedule.py` | Scrolling, window, WY latch, tile addressing |
| `test_sameboy_objects_frame.py`, `test_palette_priority.py` | 8×16 objects, priority, colliding palettes |
| `test_frame_power_epoch.py` | LCD off and on, blank first frame |
| `test_object_data_frame.py`, `test_object_fetch_abort.py` | Per-T object fetch latches and aborts |

## SameBoy

`sameboy_reference.py` builds pinned [SameBoy](https://github.com/LIJI32/SameBoy)
Core `1506d8046b411bd61c10cfd23c7c5c694d16535d` as a test-only oracle. Production
code never imports it, and its output never becomes CPU input. Its Expat notice is
`tests/oracles/sameboy.LICENSE`.

```sh
uv run python -m qwengameboy.sameboy_reference --acquire-sources \
  checkpoints/sameboy-reference/1506d8046b411bd61c10cfd23c7c5c694d16535d
uv run pytest tests/test_sameboy_reference.py -q
```

Sources must match every Git blob in `tests/oracles/sameboy-source.json`.
Execution never downloads anything, and the project distributes no firmware,
cartridge or built library. The adapter selects DMG-B and starts from declared
post-firmware registers.

| Mode | API | Checks |
|---|---|---|
| Full CPU | `SameBoyCompare`, `SameBoySession` | Registers, status, timer, IF, IE and raw clock at every instruction boundary |
| PPU only | `SameBoyPPUTrace` | Pixels, by replaying generated bus writes with the SameBoy CPU disabled |
| Serial | `advance_link()` | Two isolated contexts that exchange cable bits |
| Observation | `frame_events()`, `boundary_state()`, `write_trace()`, … | Read-only metadata. Advances no clocks. |

`SameBoyCompare` admits one fold only: pinned `GB_run` can merge the last halted
sampling M-cycle into dispatch, shown as a 4-T idle-HALT record plus a 20-T IRQ
record. It never searches records and never allows a clock offset.
`SameBoySession` drives actual emitted instructions and checks each record against
the scalar reference and SameBoy, and each completed frame. Its button deadlines
survive save and load, and restore never repeats a press. The scripted battle
turn above uses this route.

`SameBoyPPUTrace` applies the emitted write families at their recorded T-cycles
and keeps blocked attempts, so SameBoy applies its own access rules. It excludes
host pixels, DMA bytes and read answers. `ppu_capture_compare` applies it to a
capture manifest.

### LCD-off prepared starts

`off_start.capture()` records a reference-only state from ordinary SameBoy
execution. `off_start.create()` loads it once into a compiled machine, and
`new_reference()` builds the scalar checker. The LCD must be off at LY 0 with
released buttons and idle timer, serial and DMA. It selects the precise LCD, STAT,
DMA, serial, split-gate and start-of-M profiles. This is a prepared continuation,
not a boot.

### Known differences

The tests keep these as strict expected failures.

- **HALT dispatch.** On one timer guest, SameBoy reaches the timer vector 4 T
  later. Hardware-derived Mooneye timing requires equal dispatch, so the host adds
  no wake delay.
- **TIMA write during reload.** Hardware cancels the reload and the IRQ. Pinned
  SameBoy still raises IF bit 2. The host keeps the hardware behaviour.
- **End-of-M serial sampling** runs 4 T behind SameBoy. Start-of-M matches.

## Compare and export frames

All commands here read private files from [Getting started](GETTING_STARTED.md#prepared-starts).

`frame_compare` replays the reference recipe, advances the C reference by the same
released-button frames and compares the newly rendered frame (and optional WRAM
markers) with the emitted run. By default it compares only the **final** frame.
`--capture-manifest PATH` compares **every** recorded capture.

```sh
uv run python -m qwengameboy.frame_compare \
  --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
  --source "$PRIVATE/reference-start.safetensors" \
  --checked "$PRIVATE/prepared-checked.safetensors" \
  --private-report "$PRIVATE/frame-comparison.json" --marker c000
```

Other options: `--transition c000:00:01` (byte must change 00 to 01),
`--completed-script` and `--completed-prefix` (replay a finished or partial button
script), `--visible-vblanks`, `--reference-revision SHA` (use the sources of an
older recipe) and `--recipe PATH`. Run `--help` for details.

Comparisons use VBlank ordinals with no pixel search and no inferred offset. They
require a continuous 70,224-T cadence and reject incomplete frames. They are
stable-boundary checks, not cycle-aligned traces. The C reference times button
actions at VBlank and the compiled host at LY=0, so a completed-script comparison
does not assert equal input T-cycles. Each compiled record still gets its own
scalar comparison with the real inputs.

`frame_export` writes only the compiled host's own newly completed frame, bound to
its hashes and comparison in an adjacent JSON file. It never copies reference
pixels. `bootproof --private-frames DIR` records checked frames, and `clip_export`
encodes them into a lossless GIF at a fixed 10 fps review cadence that says
nothing about inference speed. Run `--help` on each for arguments. All outputs
stay outside the repository.

Other retained-frame tools: `retained_ppu_check` re-verifies the **final** frame of
a saved run without running the CPU, by replaying generated writes into
CPU-disabled SameBoy. Pixel equality at the end clock does not prove startup
timing or frame-ordinal equivalence. `static_frame_check` only proves that saved
VRAM, OAM and video registers render consistently.

## Link cable and trading

Two isolated compiled CPUs connect through a host-relayed virtual cable. Each has
its own recurrent memory and cartridge. Only serial bits, serial registers and
serial interrupts cross, and every CPU instruction stays in each peer's weights.
Trading uses this route: validated from prepared states with scripted buttons, and
Qwen does not drive it.

| Class | Use |
|---|---|
| `PhasedLinkedMachines` (`async_link.py`) | General driver. Each CPU follows its own generated schedule on a shared clock. |
| `PhasedPair` (`phased_link.py`) | Both CPUs share one clock. Needs matching schedules. |
| `ParallelCommitMachines`, `ParallelPhaseMachines` (`parallel_link.py`) | Opt-in two-thread dispatch. |
| `LinkedValidation` (`linked_validation.py`) | Scalar CPU and access checks per peer. |

`PairedMachines` and `LinkedMachines` are older schedulers. Both peers need the
full fetch, read and write profile ([Bus phases](REFERENCE.md#bus-phases)). The
host follows each CPU's generated schedule and never decodes an opcode.

```python
from qwengameboy.async_link import PhasedLinkedMachines

link = PhasedLinkedMachines(left, right)
completed = link.step()   # (peer_index, generated_fields, continuation)
saved = link.snapshot()   # restore with link.restore(saved), even mid-instruction
link.set_buttons(peer, mask)
```

Independent checks: `LinkedValidation` per peer, two isolated SameBoy contexts (bytes and divider-edge timing) and the Peanut-GB byte oracle `ReferenceLink`.

```sh
uv run pytest -q -s tests/test_phased_link.py tests/test_async_link.py tests/test_reference_link.py
```

The divider-cable test needs a checkpoint and SameBoy sources and skips without
them:

```sh
uv run python -m qwengameboy compile --bus-start --split-bus --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-link.safetensors
QWENGAMEBOY_DIVIDER_CHECKPOINT=checkpoints/dmg-link.safetensors \
  uv run pytest tests/test_divider_link.py -q -s
```

To run a linked cartridge pair, use `qwengameboy.linked_proof` with `--left-name`,
`--right-name`, `--left-start`, `--right-start`, `--actions` (paired button masks
with shared `t_cycles` durations), `--save-state` and `--resume`. The controller
supplies only joypad input. It never reads game state and never edits RAM.

## Hardware experiments

Original fixtures run emitted weights on small programs, each modelled on a
hardware-verified experiment from the MIT
[Mooneye Test Suite](https://github.com/Gekkio/mooneye-test-suite/tree/31510e12eea6286d36eea060a6adde755e1067aa)
(notice: `tests/oracles/mooneye.LICENSE`). No upstream ROM is downloaded or run,
and [PROVENANCE.md](../PROVENANCE.md) lists the source links. The scalar
reference checks every commit. The host owns timer edges and DMA copying.

```sh
uv run pytest -q tests/test_dma_hardware.py tests/test_timer_hardware.py \
  tests/test_dmg_io.py tests/test_stat_irq.py tests/test_lyc153.py tests/test_dma_frame.py
```

- **OAM DMA** start, restart, duration and source aliasing (E000–FFFF alias
  C000–DFFF).
- **Timer** TIMA and TMA reload writes, DIV-triggered increments and paired DIV
  reads. Start-of-M weights agree with SameBoy at every boundary.
- **Rapid toggle.** Start-of-M gives the hardware result BC=`FFD9`. End-of-M gives
  `FFD8`, kept as a strict expected failure.
- **DMG I/O.** `tests/oracles/dmg_io_vectors.json` adapts 142 non-audio cases from
  Mooneye `unused_hwio-GS.s`. All 142 pass. This is selected-vector qualification,
  not a pass of the upstream ROM.
- **STAT blocking and line 153.** The LYC=153 to 0 gap matches SameBoy at every
  single-T sample for LYC 0, 152 and 153.
- **DMA to frame.** One guest combines tile drawing, HRAM DMA, OAM readback and a
  full 70,224-T frame, with all 23,040 pixels checked under both bus profiles.

## Limits

- The tests qualify the tested homebrew programs and recorded game intervals at
  instruction-boundary and per-T resolution.
- They do not establish silicon sub-T behaviour, OAM corruption, CGB DMA, general
  DMA and PPU collision pixels, an upstream compliance-suite pass, boot firmware
  execution or general compatibility.
- Agreement with an independent renderer shows that images match, not universal
  hardware compatibility.
- A linked run relays serial bits and runs both PPUs on the host. The silicon
  serial clock phase at reset, STOP oscillator behaviour and linked PPU fidelity
  are not qualified. The trade is not real-time.
- An independent PPU can count a few more frame callbacks than the host. The
  title-screen result proves the final pixels, not identical startup timing or
  animation cadence.
