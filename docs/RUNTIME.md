# Runtime, checkpoints and the host boundary

The CPU executes emitted Qwen3.5 coefficients. `Machine` reads generated
fields, never opcodes. ROM, registers, mapper state, guest RAM, VRAM and OAM are
recurrent. The host owns deterministic clocks, PPU rendering, controller input
and the serial cable. Generated writes update the host mirror; peripheral
feedback is logged and injected into recurrent memory as explicit inputs.

## Compile and run

```sh
uv sync --frozen --python 3.13
uv run python -m qwengameboy compile \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/cpu.safetensors
uv run python -m qwengameboy run \
  --checkpoint checkpoints/cpu.safetensors --rom /path/to/owner-cartridge.gb \
  --instructions 100
```

- Create the output directory first; `compile` refuses to overwrite.
- The sparse `.safetensors` file holds numeric matrices, config and declarative
  ROM-table locations. Loading needs no graph compilation, executable Python
  payload or opcode interpreter. It is **not** a stock HF model directory.
- The ROM must match the compiled capacity exactly. Nothing is downloaded.
- Reset is PC=0, zero CPU/RAM, ROM bank 1, LCD off and no boot ROM: a homebrew
  harness. Python callers can pass explicit initial registers and memory;
  cartridge runs use the declared entry in [BOOT_PROOF.md](BOOT_PROOF.md).
- The CLI continues through HALT idle steps and stops on STOP or the budget. It
  reports time, counters and completed frame hashes. Reaching the budget, HALT
  idling or a static image does not mean a commercial game has booted.
- Audio synthesis, CGB and MBC3 RTC are unsupported.

Common compile options (see [TRACE.md](TRACE.md#other-compiler-options)):
`--timed-reads`, `--timed-fetches`, `--timed-writes`, `--bus-start`,
`--dmg-io`, `--split-bus`, `--legacy-bus`. Run phased checkpoints with
`run --timing reads`.

## Backends

`Machine` defaults to the native C tensor executor. Pass `backend=Executor`
from `numpy_backend` for the generic NumPy implementation, or use
`--backend numpy` on the CLI. Stock HF remains the separate fidelity reference.
Native optimizations are bit-exact and summarized in
[PERFORMANCE.md](PERFORMANCE.md).

## Snapshots

```python
from qwengameboy import checkpoint

checkpoint.save_snapshot(machine.snapshot(), "private-resume.safetensors")
machine.restore(checkpoint.load_snapshot("private-resume.safetensors"))
```

A snapshot includes every recurrent matrix, convolution history, pending greedy
token, partial decoder record, mapper state, ROM image, host mirrors and
clocks, timer/DMA/serial/PPU phase and the input and commit logs. Restore
requires matching emitted coefficients. Files are numeric safetensors (no
pickle). **Snapshots contain cartridge data; keep them private.**

Format notes:

- The container is `qwengameboy.snapshot.v5`. Long integer histories and event
  sequences use lossless compressed int64 payloads; remaining metadata is
  compressed JSON in a uint8 tensor so long runs never hit the safetensors header
  limit. The loader still reads v1–v4; older readers reject v5.
- Machine and peripheral schemas are versioned separately. Each new peripheral
  profile bumps the peripheral schema; restore rejects states it cannot
  interpret instead of guessing missing timing state.
- Boot and link CLIs accept `--packed-histories` to store CPU and phase
  histories as lossless append-only 4,096-row chunks. Every row stays available.

Derived caches (projection results, support sets, interval trees, replay
tapes) are never serialized; they are rebuilt on bind, reset or restore.

## Linked machines

Two separate model caches can be joined by a host serial cable. Only cable bits
and serial interrupts cross between them; every CPU commit is checked against an
independent reference fed the same peripheral events.

- `PairedMachines`: requires equal instruction durations.
- `LinkedMachines`: shared T-cycle clock, independent instruction boundaries.
- `PhasedPair` and `PhasedLinkedMachines`: full emitted bus-phase scheduling.
  Use these for current work; see [PHASED_LINK.md](PHASED_LINK.md).

## Opt-in host profiles

Defaults preserve the original behaviour; each profile is chosen at
construction (reset entry) or at a checked LCD-off boundary.

| Argument | Profile | Doc |
|---|---|---|
| `timing="reads"` | Follow emitted fetch/read/write phases | [READ_TIMING.md](READ_TIMING.md) |
| `lcd_timing="dmg"`, `lcd_startup="dmg"` | DMG LCD clocks and blank first frame | [FRAME_PROOF.md](FRAME_PROOF.md) |
| `stat_timing="dmg"` | One-T STAT write conflicts | [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#stat-write-conflicts) |
| `dma_timing="dmg"` / `"dmg-cycle"` | Hardware-derived DMA pipeline | [DMA_TIMER.md](DMA_TIMER.md) |
| `serial_timing="divider"` | DMG divider-driven serial clock | [PHASED_LINK.md](PHASED_LINK.md#divider-cable) |
| `joypad_timing="dmg"` | DMG-B JOYP row settling | [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#joypad-row-settling) |
| `audio_registers="dmg"` | Sound-register read-back masks | [DMG_IO.md](DMG_IO.md#sound-register-read-back) |

`Machine.configure_lcd_while_off(timing=..., startup=..., stat_timing=...)`
selects LCD profiles on an existing run after a complete LCD-off retirement;
`Machine.enable_audio_readback()` adopts the audio profile between records.

## Known host limits

- The PPU is progressive with documented stalls, not a complete tile-fetch FIFO.
  OAM corruption and some DMA/PPU collisions are not modelled.
- Interrupts are sampled at instruction boundaries unless bus phases are
  compiled; silicon sub-T races are not qualified.
- STOP oscillator behaviour is not qualified.

These limits are why no complete hardware-compatibility claim is made.
