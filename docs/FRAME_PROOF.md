# Frame proofs and the host PPU

The compiled CPU draws frames by writing VRAM, OAM and video registers like any
Game Boy program. The **host PPU** turns those writes into pixels; it is
disclosed host code, not part of the weights. This page describes the homebrew
frame proofs and what the host PPU models.

## The homebrew frame proof

```sh
uv run python -m qwengameboy.frameproof              # final-M-cycle host writes
uv run python -m qwengameboy.frameproof --timed-bus  # emitted fetch/read/write phases
uv run python -m qwengameboy.frameproof --bus-start  # start-of-M sampling
uv run pytest tests/test_full_frame.py -q -s
```

`frameproof` also accepts `--full-memory` and `--vector-feedback`.

An original mapper-less program writes a striped 8×8 sprite into recurrent VRAM,
sets OAM position and palette, enables the LCD, then executes recursive CALLs
(their return addresses are legal ignored writes to ROM). The compiled CPU
supplies every instruction result and cycle count, with no idle skipping.

- About 2,985 instructions; the LCD runs one complete 154-line frame,
  exactly **70,224 T-cycles** after the generated LCD-enable write.
- Every CPU commit (registers, cycles, writes, and under phased profiles the
  clock of every access) matches the independent scalar reference.
- All 23,040 pixels match both an explicit coordinate formula and the pinned
  Peanut-GB renderer. Peanut suppresses its LCD startup frame, so its next
  stable image is compared; its coarse timing is not used as an oracle.

The default fixture uses small memory windows; `--full-memory` runs the same
guest on the full 1 MiB MBC3 circuit. Neither is a gameplay speed benchmark.

## Other homebrew cartridges

Original 32 KiB cartridges, entered at 0100 with declared post-firmware
registers, check specific features against pinned SameBoy (CPU disabled,
driven by the generated bus writes) and coordinate formulas:

| Test | Covers |
|---|---|
| `tests/test_dma_frame.py`, `tests/test_sameboy_frame.py` | Guest-driven HRAM DMA, OAM readback, objects |
| `tests/test_sameboy_window_frame.py` | SCX/SCY scrolling, window, signed tile addressing across 8FF0/9000 |
| `tests/test_sameboy_objects_frame.py` | 8×16 objects: tile masking, whole-pair flips, lower-X priority |
| `tests/test_palette_priority.py` | BG-over-object priority with colliding palettes |
| `tests/test_window_enable.py`, `tests/test_window_schedule.py` | Window pause/resume and WY latch history |
| `tests/test_frame_power_epoch.py` | LCD off/on cycles and the blank first frame |
| `tests/test_object_data_frame.py`, `tests/test_object_fetch_abort.py` | Per-T object fetch latches and aborts |

Every CPU record in these runs is also checked by the scalar reference, and
snapshot/restore mid-frame replays exactly.

## Host PPU model

Output is **progressive**, not a single render at VBlank:

- 80-dot OAM selection (first ten objects), 12-dot initial output delay, SCX
  fine-scroll discard latched per line, six-dot window start-up and object fetch
  penalties; DMG object priority.
- Palette writes affect only the remaining pixels of the current line.
- Window: WY match latched at line start and held until VBlank or LCD off; the
  row counter pauses on hidden lines; enable history follows the DMG profile.
- LY reads 0 from dot 4 of line 153 ([STAT_IRQ.md](STAT_IRQ.md)).
- Bus permission gates for DMA, VRAM (mode 3) and OAM (modes 2/3) are compiled
  into the CPU; the host supplies the signals. `--legacy-bus` disables them.

Opt-in profiles (reset entry with emitted bus phases, or adopted at a checked
LCD-off boundary) add precision:

| Profile | Adds |
|---|---|
| `lcd_timing="dmg"` | Short first LCD-on line, LY/STAT/IRQ edges, line-153 sequence |
| `lcd_startup="dmg"` | Blank first frame after LCD enable |
| `stat_timing="dmg"` | One-T STAT write conflicts |
| `dma_timing="dmg"` / `"dmg-cycle"` | DMA data pipeline; per-T object attribute/data latches and fetch aborts |

`render()` is a static register-snapshot diagnostic, separate from the captured
progressive output.

## Limits

This is a progressive pixel/stall model, not a complete tile-fetch FIFO. OAM
corruption, general DMA/PPU collisions, all fetch-latch races and silicon sub-T
edges are not qualified. Independent renderer agreement shows the images match,
not universal hardware compatibility. CGB, audio and RTC are out of scope.

## Commercial frames

Frame checks on Pokémon Red are described in [BOOT_PROOF.md](BOOT_PROOF.md)
(uninterrupted run to the title screen), [PREPARED_START.md](PREPARED_START.md)
(prepared intervals) and [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#checked-button-sessions)
(the scripted battle). Only the authorized contextual battle still is included
in the README; other commercial images stay private.

`bootproof --continue-actions --stop-at-frame N` stops a script at a frame
boundary without starting a new action; `frame_compare --completed-prefix`
compares only its completed actions.

The coarser Peanut-GB reference enters interrupts before fetching the handler
opcode and charges only that opcode's cycles. Its clock therefore drifts from
the compiled machine's, which is why an earlier whole-game battle comparison
against it disagrees on RNG and some pixels. Precise comparisons use SameBoy.
