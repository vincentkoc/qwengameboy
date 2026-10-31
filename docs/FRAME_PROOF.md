# Actual full-frame homebrew proof

```sh
uv run python -m qwengameboy.frameproof
uv run pytest tests/test_full_frame.py -q -s
```

An original mapper-less program writes a striped 8x8 sprite into recurrent VRAM,
sets OAM position and palette, enables the LCD, then executes recursive CALLs.
Return addresses are intentionally pushed into ROM: legal ignored writes for
this mapper-less synthetic cartridge. No host opcode interpreter or idle skip
advances the test. The compiled CPU supplies every instruction result and cycle
count. This is original homebrew, not modified commercial software.

The test executes **2,985 instructions / 86,565 generated tokens** and 3,031
visible peripheral input tokens. LCD enable occurs at T-cycle 500; the first
complete 154-line frame interval ends at 70,724: exactly **70,224 LCD T-cycles**.
Setup (compile, emit, executor, ROM/register seeding) measured 3.1218 seconds;
instruction execution including guest initialization measured **128.7052 seconds**.
This circuit uses small recurrent windows covering every CPU and PPU address
used by this fixture, including both OAM pages. It is not the full-memory
performance benchmark. No throughput extrapolation to Pokémon is made.

Frame SHA-256:
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`

Little-endian uint16 generated-token SHA-256:
`9ff31181f3e0cf96373c3331a742ce9f314f5d1209b0f278e5a0337ab3a792cd`

Every CPU commit is checked against the independent scalar reference, including
registers, cycles and attempted bus writes. The complete shade image matches
both an explicit coordinate formula and the separately pinned Peanut-GB C
renderer. Peanut suppresses its LCD startup frame, so its next complete stable
image is compared; its coarse PPU timing is not used as a timing oracle. The
fixture asserts the full interval against 154×456 independently.

## Peripheral fidelity increment

Host PPU output is now progressive, rather than a single VRAM render at VBlank:
80-dot OAM selection, 12-dot initial output delay, SCX discard, six-dot window
startup and documented object fetch penalties. Palette writes can change only
the remaining pixels of the current line. Window line progression, first-ten
OAM selection and DMG sprite priority are retained. LY reads zero from dot 4 of
line 153 while the internal line remains in VBlank. A full completed frame
buffer and all pipeline counters/selection sets are included in snapshots.

A separately enabled compiled bus head receives visible DMA/PPU signals. Gates
inside the emitted CPU return ff for blocked fetches/reads and suppress memory,
IF/IE and mapper writes. Host mirrors ignore the same blocked writes; peripheral
seed updates remain allowed. This includes ROM fetch blocking during DMG DMA,
HRAM access, the DMA restart register, VRAM mode-3 and OAM mode-2/3 restrictions.
The default compile CLI now emits these gates; `--legacy-bus` preserves the
older performance/fidelity configuration.

`Machine(timing="mcycle")` applies guest writes at their final machine-cycle
boundaries (two ordered stack/store writes where applicable). An HRAM DMA test
starts the register write at cycle 20, copies its first byte at 24 and its last
at 660, then reads the result through compiled memory. Timer tests cover the
four-T-cycle reload window: TIMA writes are ignored while TMA updates propagate.
The CLI defaults to this write timing. The independent linked scheduler still
uses explicitly disclosed boundary write timing and rejects the other mode.

## Remaining limits

This is a progressive pixel/output-stall model, not a complete tile-fetch FIFO.
Tile data are sampled per emitted pixel; exact fetch-latch races, OAM corruption,
DMA/PPU collision pixels, startup blanking and mid-instruction CPU read timing
are unqualified. Bus permission signals are sampled at instruction boundaries,
so an instruction crossing a mode edge is not yet an exact bus-cycle proof.
The independent C renderer establishes image agreement, not universal hardware
compatibility. CGB, audio and cartridge RTC remain outside this increment.
