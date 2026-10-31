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

## Full emitted bus-phase proof

```sh
uv run python -m qwengameboy.frameproof --timed-bus
uv run pytest tests/test_full_frame.py -q -s -k True
```

The same original program also passes with emitted opcode/operand/data sampling,
write phases and early IRQ acknowledgement. All 2,985 CPU records match the
independent scalar oracle. This fixed fixture disables interrupts and reads only
immutable ROM; assertions enforce both conditions. Phase-time peripheral inputs
are applied before comparing a record, with internal-cycle tail inputs applied
after it. This does not turn the boundary-based scalar oracle into a general
bus-cycle reference. The independent C image and explicit pixel formula still
agree byte-for-byte. LCD enable remains cycle 500 and frame wrap cycle 70,724.

| Profile | Setup s | Execution s including guest initialization | CPU tokens | Bus-phase tokens | Runtime input tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Final-M-cycle host writes | 3.1218 | 128.7052 | 86,565 | 0 | 3,031 |
| Emitted fetch/read/write phases | 3.7848 | 233.8428 | 86,565 | 38,511 | 23,750 |

The complete bus profile generates **125,076 total tokens**. The exact 70,224-T
LCD interval, excluding guest initialization, contains 2,926 instructions and
**122,892 generated tokens**. Added phase work explains the different workload;
this table is not the same-workload native-kernel speedup benchmark. The host
PPU remains progressive with scanline stalls; no complete FIFO claim is made.
No idle skipping is used in either profile.

CPU-record uint16 little-endian trace SHA-256:
`fd3be7fb9caf70ab74c404384b1b05b6f5c85d007172012f7ffd4d9785a72e92`.
Bus-phase trace SHA-256, each cycle as uint64 LE followed by token as uint16 LE:
`c2a577ca1dba6e20e10fa4e3baefff247c5ffce38df4df9b38dba15f09db027a`.
The CPU trace differs from the coarser profile because peripheral state is
visible at its later compute phase. The completed frame hash is unchanged.

The optional full bus profile removes the instruction-boundary fetch/read and
stale write-permission limits described above; see `READ_TIMING.md` for its
explicit token contract and remaining silicon T-phase qualification limits.

## Window Y condition increment

The progressive host PPU now latches the DMG window Y condition when WY matches
LY at the beginning of a visible scanline, retains that match through later WY
changes, and clears it on VBlank or LCD disable. Disabling only the window bit
retains the DMG match; hidden lines pause its row counter. A late WY write cannot
retroactively create a match. Static `render()` remains a register-snapshot
diagnostic, separate from historical progressive output.

Research source: pinned Pan Docs
[Window.md](https://github.com/gbdev/pandocs/blob/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/Window.md).
Four direct raster/snapshot cases and an actual compiled 114-instruction WY
write fixture pass. The latter advances to T=1008 with every CPU commit checked
against the scalar reference and the first two scanlines checked against an
explicit background-only formula. Window/raster/button regressions pass together
(10 tests, 15.24 s); window/raster/peripheral unit checks pass (12, 0.17 s).
Peripheral snapshot schema 5 retains the latch and pending DMA. This does not
qualify WX=0/166 glitches, repeated triggers in one line, complete FIFO behavior
or silicon sub-cycle edges.


The current peripheral schema is 6, adding the DMG STAT-write transient and its
IRQ-line deadline. Older snapshots reject explicitly. See [STAT fidelity](STAT_IRQ.md).
