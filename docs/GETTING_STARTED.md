# Getting started

This guide takes you from a clean checkout to a passing check in two
commands. Run every command from the repository root.

## Install

You need Python 3.13, [uv](https://docs.astral.sh/uv/) and a C compiler (`cc`)
for the native tensor kernel.

```sh
uv sync --frozen --python 3.13
```

Some tests skip when they need a local Qwen model, a compiled checkpoint or
SameBoy sources. No test downloads anything.

## First check

```sh
uv run python -m qwengameboy.validate --reload --sparse
```

An original homebrew program adds 5+4+3+2+1, stores 15 at C000, reads it back
from recurrent RAM and halts. The command uses a small circuit and checks that:

- All 21 commits match the independent oracle (registers, T-cycles, ordered
  writes).
- All 252 generated tokens stay identical after stock `save_pretrained` and
  `from_pretrained(local_files_only=True)`.
- The sparse executor gives the same trace.

It needs no cartridge and no Qwen download.

## Run a full frame

```sh
uv run python -m qwengameboy.frameproof
```

An original homebrew program draws a sprite and runs one complete LCD frame
(70,224 T-cycles). The command checks every CPU commit against the scalar
reference and all 23,040 pixels against a coordinate formula and the pinned
Peanut-GB renderer. It still needs no cartridge.
[Verification](VERIFICATION.md#homebrew-checks) lists the variants.

## Compile and run your own program

Set a private directory first. Keep ROMs, saves, snapshots and reports there,
outside the checkout. The tools that write reports, snapshots and frames reject
destinations inside the checkout.

```sh
export PRIVATE="$HOME/qwengameboy-private"
mkdir -p "$PRIVATE" checkpoints
uv run python -m qwengameboy compile --timed-writes --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-cpu.safetensors
uv run python -m qwengameboy run --timing reads \
  --checkpoint checkpoints/dmg-cpu.safetensors \
  --rom "$PRIVATE/program.gb" --instructions 100
```

`compile` refuses to overwrite a file, and the ROM you run must match
`--rom-size` exactly. Run `compile --help` and `run --help` for every option.
[Reference](REFERENCE.md#compiler-options) explains them.

`run` starts at PC=0 with zeroed CPU and RAM, ROM bank 1, the LCD off and no boot
ROM. It is a homebrew harness, not DMG post-boot state. It stops on STOP or when
the instruction budget ends. Reaching the budget, idling in HALT or showing a
static image does not mean a commercial game has booted.

The `.safetensors` file holds numeric matrices, configuration and ROM-table
locations. It is not a stock Hugging Face model directory, and it never contains
a cartridge. To check capacity without writing a file, run
`uv run python -m qwengameboy.capacity --full-memory`.

`Machine` uses the native C executor by default. Pass `--backend numpy` (or
`backend=Executor` from `numpy_backend`) for the generic NumPy executor. See
[Performance](PERFORMANCE.md#backends).

## Snapshots

```python
import os
from pathlib import Path
from qwengameboy import checkpoint

path = Path(os.environ["PRIVATE"]) / "resume.safetensors"
checkpoint.save_snapshot(machine.snapshot(), path)
machine.restore(checkpoint.load_snapshot(path))
```

A full snapshot holds all CPU numeric state, mapper state, the ROM image, and the
host's timer, DMA, serial and PPU state. Restore needs matching emitted
coefficients and rejects a state it cannot interpret. Files are numeric
safetensors with no pickle. The container is `qwengameboy.snapshot.v5`, and the
loader still reads v1 to v4.

**A snapshot contains cartridge data.** Keep it outside the checkout.

## Run a cartridge

`qwengameboy.bootproof` runs an owner-supplied cartridge on emitted weights and
checks every instruction against independent references. It downloads nothing.

1. Write a manifest at `$PRIVATE/manifest.json` that maps a name to a local path,
   SHA-1 and size. The runner refuses a file that does not match.

   ```json
   {"pokered.gbc": {"path": "/absolute/path/to/pokered.gbc", "sha1": "…", "bytes": 1048576}}
   ```

   The header must be MBC3 without RTC, with 32 KiB of cartridge RAM and a ROM
   size equal to the checkpoint's `--rom-size`.

2. Use a checkpoint compiled with `--timed-writes --dmg-io` as above, then run:

   ```sh
   uv run python -m qwengameboy.bootproof \
     --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
     --checkpoint checkpoints/dmg-cpu.safetensors \
     --private-report "$PRIVATE/boot-report.json" --instructions 64 --c-oracle
   ```

The run starts from a declared post-firmware state: PC=0100, AF=01B0, BC=0013,
DE=00D8, HL=014D, SP=FFFE, LCDC=91 and zeroed VRAM and WRAM. It does not run the
boot ROM. The initial sound-register bytes are declared state, not audio
emulation.

Common options (run `bootproof --help` for the rest):

| Option | Purpose |
|---|---|
| `--instructions N` | Budget of new instructions. |
| `--save-state PATH`, `--resume PATH` | Save a checked state, then verify and continue from it. `--save-every N` saves periodically. |
| `--stop-at-frame N`, `--stop-on-lcd-off` | Stop at a guest-driven boundary. |
| `--private-frames DIR` | Record checked VBlank images. |
| `--idle-cache`, `--loop-cache` | [Exact idle reuse](PERFORMANCE.md#exact-reuse). |
| `--actions`, `--local-player` | [Scripted buttons or the Qwen controller](QWEN.md#scripted-buttons). |

A failed segment leaves the previous saved boundary intact. A save path is
replaced only after every new instruction matches.

## Prepared starts

Reaching a battle from power-on takes millions of instructions. A prepared start
lets a reference emulator do the setup with ordinary button input and then hands
the state to the emitted weights. Everything after the hand-off runs in weights
and is checked independently. Every report calls a prepared run prepared, and it
is never an emitted boot-to-battle.

```sh
# 1. Drive the pinned Peanut-GB reference with buttons (JSON lines on stdin).
uv run python -m qwengameboy.reference_play \
  --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
  --private-record "$PRIVATE/reference-play.json" \
  --private-image "$PRIVATE/reference-frame.png" \
  --export-start "$PRIVATE/reference-start.safetensors"

# 2. Hand off at VBlank to the compiled machine.
uv run python -m qwengameboy.prepared \
  --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
  --checkpoint checkpoints/dmg-cpu.safetensors \
  --private-start "$PRIVATE/reference-start.safetensors" \
  --private-report "$PRIVATE/prepared-report.json" \
  --save-state "$PRIVATE/prepared-checked.safetensors" --instructions 64
```

Send one button object per line on standard input, in the
[action format](QWEN.md#observation-and-action). `{"export_start":true}` exports
the start state, `{"save_ram":true}` exports cartridge RAM (use `--save-ram`) and
`{"quit":true}` exits. `reference_play` is a reference, not a backend.

`prepared` admits a start only when the reference CPU is settled with IME on,
buttons are released, the LCD is on in VBlank, the timer is off and serial is
idle. It rejects ambiguous cases and never guesses pending timer, DMA, serial or
pixel-FIFO state. A newly executed frame spans the next LY=0 to the following
LY=0. To start from an LCD-off state, see
[`off_start`](VERIFICATION.md#lcd-off-prepared-starts). To compare the result with
the reference, see [Verification](VERIFICATION.md#compare-and-export-frames).

## Declared RAM images

`Machine(..., ram_image=mirror, eram_image=cartridge_ram)` takes a 64 KiB mirror
and a 32 KiB banked cartridge-RAM image at construction only. Initialization
writes the same seed values that tokens would write. After that, every load,
store and mapper write runs in weights. Pass both images together. Only declared
pages load, and ROM bytes in the mirror never replace recurrent ROM. An image is
an initial condition, not an execution checkpoint, so a prepared-start report must
disclose its source.

## Known limits

- The PPU is progressive with documented stalls, not a tile-fetch FIFO. OAM
  corruption and some DMA and PPU collisions are not modelled.
- Without bus phases, interrupts are sampled at instruction boundaries.
- STOP oscillator behaviour is not qualified.
- Audio synthesis, CGB and the MBC3 real-time clock are unsupported.

The project makes no complete hardware-compatibility claim.

## Next

- [Qwen guide](QWEN.md): let a language model choose buttons.
- [Verification](VERIFICATION.md): what each check proves and where it stops.
- [Contributing](../CONTRIBUTING.md): change the code or docs.
