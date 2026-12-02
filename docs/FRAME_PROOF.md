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

## Beginning-of-M-cycle proof

`uv run python -m qwengameboy.frameproof --bus-start` selects the optional
sampling profile. Its 2,985 actual emitted instructions generate 125,076 tokens
(86,565 CPU + 38,511 phases), with no idle skipping. The independent scalar
reference now checks the clock of every fetch/read/write as well as CPU results.
The complete 23,040-pixel frame still matches the pinned C renderer and coordinate
formula. Its frame SHA-256 remains the value above.

The logged LCD enable write is at T=496, and the completed frame boundary is
T=70,720: exactly 70,224 LCD T-cycles. The final CPU record ends at T=70,724.
Setup/execution measured 5.768087 / 142.380198 s; one test passed in 151.85 s
during functional work, not an isolated performance comparison. CPU trace hash:
`fd3be7fb9caf70ab74c404384b1b05b6f5c85d007172012f7ffd4d9785a72e92`;
generated phase trace hash:
`7dd0b0e03d13a25f66ae56c9d2869b6a5cda257be0536695ebaf1e7d730f4bb4`.
The profile changes emitted access offsets, while instruction durations and the
disclosed host PPU remain unchanged. It is not a full-memory gameplay benchmark.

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


The STAT increment used peripheral schema 6 to retain the DMG write transient
and its IRQ-line deadline. See [STAT fidelity](STAT_IRQ.md); the current fine
scroll schema is described below.

## Fine scroll latch

Progressive output now retains the initial SCX low three bits for the whole
scanline. A mid-transfer fine-scroll write changes the next line's offset;
it does not realign the current line's remaining pixels. The existing
initial-discard stage at dot 80 captures this value, and sprite stall alignment
uses the same latch. Static `render()` still uses current registers.

The rule comes from pinned Pan Docs
[Scrolling.md](https://github.com/gbdev/pandocs/blob/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/Scrolling.md),
SHA-256 `f8317630f2cac56b30114d153370e2a9dae73124afbfb5025f4cc1906ec542ab`.
This increment does not qualify writes during initial discard, exact hardware
sampling dots, coarse-scroll tile-fetch latency or SCY bitplane races. The PPU
still samples tile data per output pixel, rather than implementing a full FIFO.

Two actual emitted SCX-write fixtures pass all 114 CPU records and every bus
access in the end-of-M and beginning-of-M profiles. Their first two scanlines
match an independent coordinate formula: offset 3 throughout the current line,
then offset 6 throughout the next. Snapshot replay preserves the old latch even
when the register already contains the new value. An ambiguous legacy snapshot
rejects before changing host or model state. Schema 8 records this latch;
schemas 6/7 without it remain admissible outside active visible transfer, where
the next discard stage captures a fresh value. The existing legacy active
serial rejection remains in force.

Raster/window/timer/DMA/serial selection: 21 tests pass in 23.69 s. The two
compiled-write cases are then requalified with the stronger pre-mutation
snapshot check, alongside the independent beginning-of-M full-frame homebrew:
three pass in 82.89 s. Its 2,985 records, 125,076 generated tokens, all access
phases, 23,040 C/formula pixels and frame hash above are unchanged. Setup and
execution take 2.765184 / 65.970724 s during functional work; this is not a
controlled performance measurement. No host opcode executes CPU work.


## Second independent DMA cartridge renderer

`tests/test_sameboy_frame.py` wraps the original DMA guest in a valid 32 KiB
cartridge, entered at 0100 with declared post-firmware registers/IO. Guest code
turns LCD off, draws the tile, writes every WRAM source byte, copies/runs the
HRAM DMA wait, reads OAM through the CPU, enables LCD and enters HALT. ROM/VRAM,
WRAM/OAM/HRAM and the readback marker remain in emitted recurrent storage.

Pinned SameBoy `1506d8046b411bd61c10cfd23c7c5c694d16535d` separately executes
that cartridge. After six callbacks, all 23,040 stable pixels match the
coordinate formula, all 160 source/transferred bytes agree and guest readback
is 16. The actual emitted execution independently checks every CPU record and
bus access against the scalar reference; SameBoy feeds no result or pixels into
it. The full host interval after LCD enable remains exactly 70,224 T. SameBoy
callbacks include startup/artificial intervals and are not equated to those
host PPU edges.

Both sampling profiles pass in 33.21 s. End-of-M: 18,219 records / 75,660 T,
5.005286 s setup / 10.478174 s execution, 17,550 atomic records, 649,350 reused /
27,347 actual forwards. Start-of-M: 18,218 records / 75,656 T,
4.114869 / 9.186272 s, 17,549 atomic records, 649,313 reused / 27,347 actual
forwards. These are qualification timings, not controlled performance data.
Both frame hashes:
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
CPU traces, end/start-of-M:
`9e299e2502d5c7d22d1b4ce6ad3cb6556612884a245742334939af193e035514` /
`cefe70ccf8aa4584a8671f6365178016552a8e3eced71ec83df1d00998866c85`.
This strengthens stable DMA/frame integration, not LCD startup, OAM corruption,
DMA collision or complete pixel-FIFO timing fidelity.

## Independent scrolled-background/window cartridge

`tests/test_sameboy_window_frame.py` builds an original 32 KiB cartridge. Guest
code disables LCD, writes two distinct alternating-row tiles and all 1,024
background map entries, then sets SCX=5, SCY=3, WX=10 and WY=37. It reads SCX/WX
back into WRAM (5/10), enables LCD and HALTs. The declared remaining VRAM starts
at zero, as in the independent adapter. All 8 KiB VRAM is represented in
recurrent storage, with the ordinary disclosed render mirror.

Every pixel of the complete host frame matches both the coordinate formula
and six stable callbacks of pinned SameBoy. This checks a window starting at
screen x=3/y=37, fine-scrolled background and distinct local window coordinates.
It does not qualify dynamic FIFO writes, LCD startup or callback-edge identity.

| Sampling | Checked records / T | LCD enable / complete-frame T | Actual / replayed forwards | Setup / execution (s) |
|---|---|---|---|---|
| end-of-M | 20,745 / 95,776 | 25,552 / 95,776 | 130,360 / 649,350 | 6.415445 / 67.614595 |
| start-of-M | 20,744 / 95,772 | 25,548 / 95,772 | 130,360 / 649,313 | 5.246106 / 71.275062 |

Both cases pass in 156.23 s, with every CPU record and independently timed
access checked. Atomic replay covers 17,550/17,549 physically closed HALT
records; every host T and reference check still executes. Each complete display
interval is 70,224 T. SameBoy reports 744,216 8-MHz clocks, six callbacks and no
serial edges for each independently executed cartridge.

The first run uses default address gates and passes in 752.53 s. Its end/start
setup is 175.172269/176.499937 s and execution 195.169299/201.588442 s. Selecting
the existing compact-address gates preserves every CPU/phase/frame hash and all
counts while making this larger-VRAM regression practical. Current emitted
configurations use 49 layers, 16 key/32 value heads, intermediate size 3,584 and
hidden size 3,328/3,584. These runs overlap other project proofs; no gameplay
FPS or isolated whole-machine speed ratio is inferred.

Frame SHA-256:
`3bcd8710b97f7431786057b63aa7571075965dadcc18789da929135981cb6ff1`.
CPU SHA-256 (end/start):
`e473d4f4ad9688dddeba6efbb801134162703b5049bd0a44e6a908ec5b098654` /
`789bd341a6c4d58c908c9c5515aa30ced975ab50c5d0b7f1244bf9f39b3c89af`.
Phase SHA-256 (end/start):
`584628d918acee6f3a7d8790fd8e185625f9a1901563b41cfc9acd927a15e867` /
`35262eb6f00229699bf4153faff32cfb25a07d95afd4ec3cac55799f2003ac85`.


## Independent 8x16 object cartridge

`tests/test_sameboy_objects_frame.py` builds an original 32 KiB cartridge with
six original tiles and forty OAM entries written by the guest. All 8 KiB VRAM
and all OAM are recurrent. The complete 23,040-pixel frame matches both a
coordinate formula and six stable callbacks of pinned SameBoy. This checks odd
tile-number masking for 8x16 pairs, whole-pair X/Y flips, lower-X object priority,
OAM-index ties, transparency, separate object palettes, opaque objects behind
nonzero BG masking lower-priority objects, and the ten-object selection limit
including X=0 objects. Guest readbacks are 5 / 96 / 27 in C000–C002.

Both actual emitted profiles check every CPU/access phase and all frame pixels
(2 tests, 30.52 s). Lossless packed histories retain the complete trace; atomic
HALT replay follows physical numeric closure. No host opcode execution is used.

| Profile | Setup / execution s | Checked records | LCD enable / full-frame T | Atomic records | Actual / reused forwards |
|---|---|---:|---|---:|---|
| End of M | 4.836062 / 8.495175 | 18,089 | 4,344 / 74,568 | 17,550 | 22,515 / 649,350 |
| Start of M | 4.063149 / 9.085791 | 18,088 | 4,340 / 74,564 | 17,549 | 22,515 / 649,313 |

Both display intervals are exactly 70,224 T. SameBoy advances 842,248 half-T
clock units over six callbacks; those reference-only startup/callback counts
are not equated with host frame edges. Frame SHA-256:
`a0784eb5b540324578e25b053011183864db2db6ab73676053bc6b85514da8d9`.
CPU SHA-256 (end/start):
`c8827277c8d89aa3538a54b9d411512d5d3079c1eb369e7f176138b0a971c9b4` /
`c1afbf1490ed3768ccfdd8ad7dad2ffc022d828f6fdd9130ec380c5d57b8d1bd`.
Phase SHA-256:
`3f54f15e659b0bb041a4d1b7ec045632069b24f28b49bcddfc965ff8f2570ce9` /
`a88fbb68c51785c4394b1da19392fa074ddb36265f4c512a3af6fbf6b3f17f5f`.
This qualifies stable object compositing/selection; dynamic FIFO edges, OAM
corruption and DMA collision pixels remain outside this proof.

## Separate DMA data-pipeline profile

The original independent DMA cartridge also runs with `dma_timing="dmg"` in
both emitted sampling profiles. All CPU/access checks, guest DMA readback and
23,040 SameBoy/formula pixels agree. The CPU and phase hashes are unchanged from
the legacy-profile cartridge above, as is frame hash
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
The full-frame display interval remains exactly 70,224 T.

| Sampling | Setup / execution s | Checked records / T | Actual / reused forwards |
|---|---|---|---|
| End of M | 6.051257 / 12.711501 | 18,219 / 75,660 | 27,347 / 649,350 |
| Start of M | 5.450992 / 12.880154 | 18,218 / 75,656 | 27,347 / 649,313 |

Both cases pass in 42.85 s during concurrent project work. The independent
reference runs six stable callbacks (703,984 half-T clock units), separately
from the host's frame-edge contract. The start-of-M profile's additional live
OAM-copy/restart proof and the known end-of-M raw-clock offset are recorded in
[DMA timing](DMA_TIMER.md). Stable pixel agreement does not qualify LCD startup
or DMA/PPU collision pixels.

## Signed tile addressing across zero

The original scrolled/window cartridge now also draws with LCDC.4 clear.
Its background map contains FF (signed -1), selecting 8FF0; its window map
contains 00, selecting 9000. The guest writes different original tiles across
that boundary, with the same displayed coordinate formula as the unsigned
case. Both maps and both tiles are independently observed; no reference pixels
are supplied to emitted execution. Both bus sampling profiles pass every
scalar CPU/access record and all 23,040 SameBoy/formula pixels.

| Tiles / sampling | Setup / execution s | Records / T | LCD enable / complete-frame T |
|---|---|---|---|
| Unsigned / end | 6.581604 / 35.791830 | 20,745 / 95,776 | 25,552 / 95,776 |
| Unsigned / start | 3.623872 / 31.235347 | 20,744 / 95,772 | 25,548 / 95,772 |
| Signed / end | 3.227942 / 37.421533 | 20,745 / 95,776 | 25,552 / 95,776 |
| Signed / start | 4.932274 / 39.920257 | 20,744 / 95,772 | 25,548 / 95,772 |

Four tests pass in 168.48 s during concurrent project work. Each case executes
130,360 physical forwards. End/start profiles retain 17,550/17,549 atomic HALT
records and 649,350/649,313 proved reused forwards; all records remain checked.
Every display interval is 70,224 T. SameBoy independently advances 744,216
half-T units over six stable callbacks; startup edges are not equated.
All four frame hashes remain
`3bcd8710b97f7431786057b63aa7571075965dadcc18789da929135981cb6ff1`.

Signed CPU hashes (end/start):
`cceb7bf54f915e84938cd3c12d43d75a28ae4f74479dabd864125118114b457d` /
`c654847e232ab8399185a96d9f0a74b89f058784bd1f70b7e619ee865595eab4`.
Signed phase hashes:
`95e7140771c887bbf7b3a54f11a4154264b6b3a6ec2d0d9d8f8e9aa7a3a23bbf` /
`ae5fd80b7333525f7c9060e57e4961437ae523cc28bace07328a64b24c2aeade`.
This extends stable tile-addressing evidence. Dynamic fetch FIFO, startup and
collision behavior retain their existing limits.


## HBlank window pause and DMG insertion

An original cartridge disables LCDC.5 during HBlank of line 40 and enables it
again during HBlank of line 79, repeating each frame. The WY=37 match remains
latched. Window rows 0–3 appear on lines 37–40; its row counter pauses on lines
41–79 and resumes at row 4 on line 80. Both VRAM tiles/maps and the guest's
SCX/WX and disable/enable markers are independently observed.

This exposed the documented DMG window-disable insertion: with SCX=5 and
WX=10, the otherwise hidden window would start at a BG tile boundary, x=3.
Each hidden line inserts one color-ID-zero pixel there and shifts subsequent
BG pixels right. The host now models that insertion, including BG palette
mapping and object priority against color ID 0. This is disclosed host PPU
work; no reference pixel is supplied to the compiled CPU or renderer.
The behavior is described in [Pan Docs](https://raw.githubusercontent.com/gbdev/pandocs/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/Window.md)
and is independently present in the pinned SameBoy fetcher.

Both emitted bus profiles pass every scalar CPU/access check and all 23,040
independently rendered/formula pixels. Frame SHA-256:
`423aa19fd1c60abe95a184b1383e60b2c8b505f7ed2cb8ec9cbad0c20621837e`.

| Sampling | Setup / execution s | Records / final T | LCD enable / complete-frame T | Physical / reused forwards |
|---|---|---|---|---|
| End of M | 4.467642 / 108.831581 | 9,774 / 95,776 | 25,552 / 95,776 | 352,179 / 46,595 |
| Start of M | 4.395984 / 121.107118 | 9,774 / 95,776 | 25,548 / 95,772 | 354,934 / 43,840 |

Neither run uses atomic HALT-record replay: the guest polls and writes through
actual emitted instructions. Ordinary token replay is separately proved;
every record and access remains checked. Each display interval is 70,224 T.
SameBoy independently runs six callbacks / 744,216 half-T units; the adapters'
startup edges are not equated. Two tests pass in 243.94 s.

CPU SHA-256 (both):
`1b4a8a35be90313cffd4ac91b6e92a70eca3f4f83a715fbabc7ef316c521b356`.
Phase hashes (end/start):
`f4c97278d8e1b71594710559ae14add11eb09c32039b284643a827ff8025cdcf` /
`05a41f798a6af4b677149ef7e37184430a2fdf4d210d87f15cd264c5c41dd08d`.

Schema 12 retains the scanline's BG shift and checks its exact type/range
before restore. A legacy active line after a possible insertion rejects rather
than inventing its missing renderer state. Earlier safe boundaries migrate
with shift zero; each new transfer resets the latch. Four palette/alignment/
object cases survive a disk round trip, and malformed/missing/legacy states
reject before mutation. Fifty window/host/DMA/snapshot cases pass in 87.01 s.
This does not implement complete FIFO fetches, mid-scanline re-triggering,
OAM corruption, DMA collisions or silicon startup timing.

The four unchanged signed/unsigned window regressions also pass in 201.56 s,
with their previous complete CPU/phase/frame hashes and counts.

## Captured VBlank with an aborted LY=0 tail

An original stripe cartridge counts VBlank interrupts in guest WRAM, disables
LCD inside the fifth VBlank, executes a busy BC delay exceeding one display
interval, changes the palette and writes its own marker from 99 to 42. It then
re-enables LCD and waits through ordinary compiled HALT/interrupt execution.
The prepared source precedes these changes; no reference state is imported
after execution starts. The host PPU remains disclosed.

The explicit power-epoch comparator counts the display captured just before
LCD-off even though its later LY=0 tail is aborted. All eight captured VBlanks
are replayed in C; seven new full intervals complete in the host. One synthetic
C off tick is separately observed, giving nine raw callbacks. All 23,040 final
pixels match both C and the independent coordinate/palette stripe formula,
and the marker transition agrees in all three views. Default continuous-cadence
comparison rejects this run. Missing C off-event metadata also rejects even
when the final pixels match. The exporter revalidates the power-event counts.

End-of-M: 152,570 checked records, 647,948 T; 1,129,655 physical forwards and
4,568,760 separately proved reused forwards / 123,480 records. Execution takes
330.710853 s, saving 1.841867 s; the full test takes 369.24 s. Setup is not
separately instrumented for this integration test, and these are not benchmark
speed ratios. LCD off/on occurs at T=70,292 / 156,380; the final captured and
completed edges are T=643,388 / 647,948. Each complete display spans 70,224 T.

Frame SHA-256:
`0f1fa40effc7d5098bcc3e3262913e6b6b15cecfdd7a51aaa4ff1ee46e61aad3`.
CPU / phase SHA-256:
`21f171c1872084da9b86dedfcbdc6664528c822a7e8485d90ca99bc2e6565253` /
`42bc4abd3c13b992c48b281c66c099357ed008996f980c1895b9134e3d52552a`.

Start-of-M independently passes the same proof: 152,569 records / 647,944 T,
1,128,397 physical forwards and 4,569,981 reused forwards / 123,513 records.
Execution/saving take 347.523145 / 1.641583 s; its test takes 385.64 s.
Off/on occurs at T=70,288 / 156,376; the last capture/completion is
T=643,384 / 647,944. The unchanged final frame hash agrees in all views.
CPU / phase SHA-256:
`91b3103f981437c9af54ee96912a3d8192f8760493170de9e921dbae7c89ad57` /
`1445a1a5d026f10d02f98c44362f81e761e486293aee68a905dae73eff14f685`.
Both saved executions also pass a separate current-validator/export recheck,
including rejection when C off-event metadata is hidden despite matching pixels.

The last full interval is checked after at least two complete frames since
re-enable. This does not assert first-on startup behavior, equal C/host I/O
cycles, short/multiple LCD power-cycle support or a complete fetch FIFO.

## Opt-in DMG first-on blank output

`Machine(..., timing="reads", lcd_startup="dmg")` requires a reset entry and
emitted write phases. A guest LCD off→on write sets a pending first-frame blank;
ordinary PPU work, VBlank IRQs and memory/bus behavior continue. Its first
captured display is white and its second displays the computed pixels. Static
`render()` remains a diagnostic, not the captured LCD output. The default
`legacy` profile retains immediate display. Schema 13 persists the profile and
pending latch; v6–v12 snapshots retain explicit legacy behavior. Unknown latches
and legacy states carrying new blanking behavior reject before mutation.

This follows [Pan Docs LCD control](https://raw.githubusercontent.com/gbdev/pandocs/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/LCDC.md) and the
pinned SameBoy `display.c` LCD-turned-on output path. The independent callback
observer distinguishes an actual first-on normal frame from artificial/off
callbacks without pixel searching. Its startup-pending flag may also be set
while LCD is off, which alone is not a visible-frame proof.

An original stripe cartridge writes all tiles and its SRAM marker itself, then
HALTs. Both first/second emitted frames match every independent SameBoy/formula
pixel: white SHA-256 `46e2096b907947368d310929303a04005b39c4a278e3a7de2225c355b4522694`,
then stripe `75745b48724b5ae60f71045d61711a9a4d2e384baeed3cdf4b898488f4dd67e0`.
Every scalar CPU/access check passes. Relative to legacy-output execution,
all numeric recurrent/convolution bits, model position, CPU/phase hashes and
complete bus inputs remain exact. Each first-frame pending latch is saved at
a checked HALT boundary and replays from disk to identical final numeric,
host and input state. Reuse proof caches are rebuilt rather than imported.

| Bus profile | Checked records | T | Physical forwards | Reused forwards | New-profile execution / save |
|---|---:|---:|---:|---:|---:|
| End-of-M | 35,173 | 140,972 | 2,735 | 1,299,033 | 1.457699 / 0.344794 s |
| Start-of-M | 35,172 | 140,968 | 2,735 | 1,298,996 | 1.470173 / 0.334393 s |

Legacy executions take 1.557134 / 1.390072 s separately; these short functional
runs are not paired speed benchmarks. End/start disk continuations take
0.785906 / 0.723868 s and use 2,846 physical forwards, with 1,298,922 /
1,298,885 reused forwards. Different rebuilt cache histories explain their
physical accounting; all logical traces/positions and numeric state agree.
The tests take 21.97 s together under concurrent local work. Each complete
LY=0 interval is 70,224 T; initial declaration/enable times are not equated
with SameBoy's startup cycle boundaries. No gameplay FPS is inferred.

## Palette collisions and an older renderer limit

`tests/test_palette_priority.py` supplies an original 32 KiB cartridge with
alternating raw BG color IDs 1/0 and an opaque color-2 object behind BG.
Its guest writes every tile, OAM entry, palette and marker. With distinct
palette shades, both C renderers agree. With BGP=0, both BG IDs map to white,
but ID 1 still hides the object. This follows the
[documented color-index priority rule](https://raw.githubusercontent.com/gbdev/pandocs/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/OAM.md).

Both actual emitted bus profiles compare every CPU/access retirement against
the scalar reference and every full-frame pixel against pinned SameBoy and
the coordinate formula. The older unmodified Peanut renderer disagrees at
exactly 32 pixels in the collapsed-palette case: it tests mapped BG shade
against `bg_palette[0]`, losing the distinction between raw IDs 0 and 1.
The distinct-shade control has zero differences. No production rule is
changed to reproduce this oracle error; its existing commercial comparisons
retain their original results.

| Bus / BGP | Checked records / T | Setup / execution s | Physical / reused forwards |
|---|---|---|---|
| end / E4 | 17,957 / 73,472 | 5.628914 / 6.040282 | 17,015 / 649,350 |
| end / 00 | 17,957 / 73,472 | 5.156418 / 6.575518 | 17,015 / 649,350 |
| start / E4 | 17,956 / 73,468 | 5.040844 / 6.884334 | 17,015 / 649,313 |
| start / 00 | 17,956 / 73,468 | 5.660783 / 6.741129 | 17,015 / 649,313 |

Each generated LCD-enable-to-LY=0 interval is exactly 70,224 T. Frame SHA-256
is `ffba6fe30510e15c7ec68e3a663a361ae09b6bea13b26e558be782c4abf30648`
for E4 and `1c84b6d12564a32ed4e68aca35263032ed2094dac0127f110c6a36d19e1c4fa6`
for 00 in both profiles. Four cases pass in 56.94 s. These are stable full-frame
homebrew proofs, separate from commercial animation timing or a complete FIFO.

End-of-M CPU / phase hashes:
`30c8f0098eaf929dd56b61f45dfe5ace191982558c82c6b60667814c0a49dc12` /
`042ebbbb3e0b52826df6b12ee67e02bf60c4efdb553b29768b33447934080bba`.
Start-of-M:
`357a03a7147e94ecc1642bbb2f8d538c7d17e414ae73dba8cbe92175724b0dac` /
`64384998ddda14c793a27ac23814b6093de5e8887cc3c166f1d86a84bf4b3987`.
Four host/profile cases pass in 2.98 s; 43 existing host/window/raster/serial/
DMA/timing regressions pass in 3.25 s. Complete fetch FIFO, first-line cycle
quirks and commercial transient-frame equivalence remain unqualified.

## Separate object low/high data latches

The opt-in per-T DMG profile now fetches each object's low and high tile bytes
two and four T after its attribute read. The progressive renderer consumes
those retained bytes. It previously reread both bytes from current VRAM and
LCDC size at each output pixel. An original size-change diagnostic exposed
7–8 wrong pixels when LCDC.2 changed between or after those reads.

Forty-two independent full-frame cases now match around both read edges, with
three sprite alignments and both size-change directions. Four further cases
compare each latch against the read-only pinned C observer, including distinct
tile rows and X/Y flips. Pending-read replay, malformed/missing data, duplicate
deadlines and pre-mutation rejection are checked. Together with existing WRAM
DMA cases, 122 visible images (2,810,880 pixels) agree with the independent PPU.
The combined selection has 186 passes and one changed diagnostic expectation
in 50.12 s; ordering validation to preserve the old rejection resolves that
case (six focused passes, 6.24 s). The strengthened distinct-row latch and STAT
snapshot cases pass five tests in 6.91 s. Legacy host/observer selection passes
23 cases; its schema-number assertion is updated, then passes with two existing
object-frame cases (three tests, 26.59 s).

Peripheral schema 19 stores pending byte reads and retained rows. Older active
per-T object states reject because the consumed VRAM bytes cannot be recovered
honestly; inactive older states migrate to empty latches. Existing legacy and
non-per-T DMA renderers retain their behavior. Static `render()` remains a
separately labeled diagnostic view.

`tests/test_object_data_frame.py` supplies a new original cartridge. Its emitted
CPU writes all tiles/OAM, polls a timer through ordinary reads and branches,
and changes sprite size between the two reads on visible line 1. Every one of
24,630 retirements and bus phases matches the independent scalar reference.
Both CPU-disabled PPU images, the full-C transient frame and the coordinate
formula agree at T=143,748. A safe disk snapshot taken at the generated write
has low byte `55` and high byte pending one T later. A fresh machine continues
to identical numeric bits, position, host and complete CPU/input/phase history.
Literal tensor-write replay only follows physical numeric closure; the ordinary
peripheral clock still advances throughout.

The actual test passes in 211.06 s under concurrent project jobs: compilation
4.423131 s, emission 14.295355 s, construction 2.342454 s, checked prefix
182.047368 s and following execution 0.541599 s. The existing actual full-memory
startup DMA/frame/disk case also passes in 52.36 s. These are correctness costs,
not isolated performance measurements. The new visible frame SHA-256 is
`0e4d703dee8fa9069686e81f033939f892172a9beccfba514fc1feb11a71d5ea`;
CPU/phase hashes are
`97a03612237f2ccb65566662773d7583d9e7943c4c2b027907cde62c02b2e37f` /
`75ae5e5dc1430f24ee7c7b5fcd7bdff79b13ce4b35932e4ef2de31ccf1f9ef82`.

The pinned full-C CPU applies the final LCDC conflict value one T before our
nominal generated write: `31/3299/74087` versus `32/3300/74088`. Both absolute
timelines and the equal 70,788-T enable/change interval are checked; no global
clock correction is introduced. Its conflict timing and object fetch implementation
are in pinned SameBoy `Core/sm83_cpu.c` and `Core/display.c`. Matching this oracle
is not a new physical-hardware timing measurement. VRAM-source DMA conflicts,
object-enable abort edges, OAM corruption and the complete BG FIFO remain
unqualified.

## Sprite-disable fetch aborts

In the opt-in per-T profile, disabling sprites discards pending object
attributes/data reads and their selected entries, releasing the active object
stall. Completed rows stay retained. This fixes 6–8 ghost pixels in the
diagnosed ordinary visible-object cases. It does not write guest OAM or CPU
state. The existing snapshot fields already describe the resulting future
state; no new schema is required.

Seventy abort cases match independent pixels and scanout positions, including
both one/four-T disable intervals, multiple alignments, clipped objects and
overlapping objects. Forty-eight compare mode transitions through HBlank and
exact post-abort snapshot continuation. All 73 tested full images match; three
partially clipped initial-refill cases still have a scanout-clock gap and remain
explicit expected failures. The selection, including four pending-data checks,
passes 74 cases with three expected failures in 32.98 s.

An unconditional stall cancellation failed nine of the expanded position
checks. Initial clipped BG refill and an earlier queued object overlay need
FIFO state absent from the renderer; those paths retain their prior behavior.
The three remaining clipped cases assert exactly 161 / 161 / 159 unequal
scanout samples and exact image equality before reporting the known failure.
These are not hardware-compliance passes or evidence for every abort sequence.
Run `uv run pytest -q tests/test_object_fetch_abort.py` to reproduce.

The later deadline-fixture correction restores a pre-fetch state before
advancing to each requested edge; no negative tick is used as a rewind.
The real earlier edge passes, reducing the known clipped-refill gaps to two
(161 and 159 unequal scanout samples, with exact images). The same probe
exposes stale completed-object indices during the next line's OAM scan.
Clearing them at line rollover makes all 81 mode-2 boundaries restore and
continue exactly, with independent LY/STAT agreement. The combined abort,
object-data and DMA-fetch selection passes 204 tests with two expected failures
in 68.51 s. This corrects the earlier three-case characterization; it does not
add the missing background FIFO or claim complete clipped-fetch timing.

## Hidden clipped-object progress

The per-T profile separates warmup from the eight hidden FIFO pixels for
nonzero clipped objects, excluding initial window/SX=0 combinations. Fetch and
abort clocks now follow the hidden position; missed disabled objects cannot
restart at visible x=0. Peripheral schema 20 retains the remaining hidden count
and rejects ambiguous legacy active clipped transfers. Mode-2 and LCD-off
legacy states migrate safely; corrupt active progress rejects before mutation.

The expanded peripheral selection passes 492 cases in 177.88 s, including
clipped positions 1/4/7 at every fine-scroll value and exact restored abort
continuation. All 303 qualified abort images match independent pixels and
scanout. The two prior clipped expected failures now pass. A newly probed
completed-overlap edge still differs in four pixels and 154 scanout samples;
strict mismatch counts and full image hashes characterize it as a known
expected failure. The targeted final migration/known-edge check passes one
case with one expected failure in 5.53 s. Full BG/object FIFO and arbitrary
window/SX=0/queued-overlay sequences remain outside this qualification.

The original clipped-abort full-memory guest passes in 225.82 s: 24,627 checked
CPU retirements/accesses and two exact independent PPU images through T=143,748.
The final visible image also matches full C and formula. A safe mid-record
checkpoint at retirement 7,215 retains
two hidden pixels after the emitted LCDC write cancels the fetch. Fresh-disk
continuation preserves every numeric bit, host field, trace and history. The
CPU/phase SHA-256 values are
`47389257351d9498981d44498b6fe4a7511bee6a8101e4482d4d6d8a442f1303` /
`ceab327a25584340b1ccb8be9418c1f4eb0706172ceaa418131e5ee07300bdaf`;
visible image SHA-256 is
`b0cf5b8a9e4708c90c891056c30cb7cbfe297756787f76b60ab4056ee74f089f`.
Emitted LCDC writes occur at 32/3,300/74,072/74,092 T; full-C final callbacks
occur at 31/3,299/74,071/74,091 T. No guessed shift or reference pixels enter
the compiled machine. The existing qualified literal tensor-write replay runs
with all CPU/access checking and disclosed host peripheral clocks. These
contended correctness timings do not establish game FPS.

## Queued object-enable boundary

Same-X objects are scheduled together, but each fetch loop tests object enable
at entry, one T before its attribute latch. Disabling after the preceding high
byte preserves that completed row's overlay and skips the queued rows. Once a
following fetch has entered, its existing completed-overlay behavior remains.
The per-T profile now checks this boundary during clock advancement, including
a disable that begins in the second fetch and skips a third queued object.
The pending queue already records the entry clock; no snapshot field is added.

The object-abort, data-fetch and DMA-fetch selection passes 536 cases in
252.53 s. This includes 98 new queue cases across two/three objects, multiple
positions, fine scroll, one/four-T disable intervals and adjacent entry and
completion clocks. Every checked full image, 200-sample scanout comparison and
restored continuation agrees with the CPU-disabled pinned C PPU. The prior
four-pixel/154-sample expected failure is now a normal passing assertion.
Ruff passes. These checks qualify the exercised queue boundaries; full
BG/object FIFO, arbitrary window/SX=0 combinations and the separate CPU LCDC
write-conflict boundary remain outside this result.

## Window-enable history at WY comparison

The opt-in `lcd_timing="dmg"` profile requires LCDC.5 at LCD-enable and scanline
WY comparisons. An enabled match stays latched until VBlank even if LCDC.5 is
later cleared. Thus a never-enabled window cannot cause the disabled-window
insertion, while an enabled-then-disabled window still can. The legacy profile
retains its original scanline-only behavior. Snapshot schema 20 is unchanged;
restoring an older saved latch preserves it until the ordinary guest-clock
reset, rather than silently rewriting history.

Sixteen original CPU-disabled oracle cases cover WY=0/1, WX/SCX pairs 7/0,
10/5, 15/0 and 7/5, with never-enabled and enabled-then-disabled histories.
Each compares all 23,040 pixels at the fixed second callback and exact host
snapshot replay. Before the fix, the WY=0 never-enabled aligned cases insert
spurious pixels at x=0, 3 and 8. Enabled-then-disabled controls already agree.
Two actual emitted packet-CPU runs independently check every retirement
and access, execute their own long LCD-off delay and tile writes, then complete
two frames under both bus profiles. Their nonblank shade-3 frame agrees with
the CPU-disabled pinned PPU; no reference pixels enter the machine.

The private uninterrupted frame-512 CPU proof separately exposed 64 wrong
left-edge pixels in the Game Freak opening image. Capture clocks agree exactly;
that retained image is not pixel-qualified or replaced in place. A later
actual continuation must produce and independently qualify new pixels before
an export is promoted. This fix does not implement SameBoy's delayed mid-line
WY-check scheduling or a complete background FIFO.

## Delayed WY writes in the DMG profile

DMG WY/LCDC writes now schedule a comparison on the display's four-T strobe.
They evaluate the current registers when the strobe arrives; a subsequent write
can cancel a not-yet-latched match, while an already latched match persists.
The natural visible-line comparison follows the internal comparator edge.
The latch survives VBlank and resets at the internal frame boundary, four T
before the public LY/mode-2 edge. Legacy LCD timing retains its old behavior.

The read-only pinned PPU observer exposes WY latches and comparison clocks only
inside tests. Forty-eight fixed-clock full-image cases cover WY and LCDC writes,
six line positions including both line-boundary sides, and four LCD-enable
phases. Ten before/after-strobe mutation cases check the next eight T-cycles.
Four startup/reset cases check the pinned oracle's early strobe/reset ordering,
including its temporary one-T latch in off-clock phase 2. These are comparisons
with pinned SameBoy, without a hardware-measurement claim.

Snapshot schema 21 stores a pending comparison deadline and LCD-off phase.
It rejects malformed/missing latches and downgrade of active new state. A safe
disk round trip retains a pending comparison exactly. Older schemas default to
no pending check and off phase zero; they do not reconstruct a past LCD-off
clock. Startup-phase equivalence after such a legacy off-state restore requires
a later generated off/on reset that establishes the new phase.

Original emitted packet-CPU homebrew enables ordinary VBlank IRQ/EI, waits
through the startup blank, then changes WY on line 2 of the second frame before
x=88. Both bus profiles produce the complete shade-3/shade-2 image, agreeing
with the independent CPU-disabled PPU and coordinate formula. Every CPU/access
record is checked: 53,834/53,833 retirements at T=280,792/280,788, with 1,071
generated writes each. The never-enabled controls check 51,562/51,561 records
at T=255,688/255,684. All four actual runs pass in 166.61 s including setup and
checking; these costs do not establish throughput. The 79 host/window cases
pass in 35.41 s, 50 DMA/snapshot cases in 32.98 s, two enhanced disk/observer
admission cases in 4.42 s and two fresh-process packet boot/paired resumes in
54.87 s. Full background FIFO and arbitrary mid-pixel re-triggering remain
outside this qualification.

The final-code LCD/STAT/startup/raster/window/serial regression selection also
passes 545 cases in 157.17 s. Ruff and diff checks pass.

The private continuous prepared battle controller also completes 464 frames:
5,933,954 CPU/access records pass independent scalar checking, and all 23,040
final pixels match exact pinned C replay. Enemy HP 20→17, Scratch PP 35→34 and
eight other selected WRAM bytes agree across all three views. The final frame
shows the returned FIGHT menu. The initial source is reference-prepared after
move selection, before damage calculation; this is continuous attack resolution,
not compiled menu selection or cold boot. C VBlank and emitted LY=0 button
deadlines retain their disclosed clock difference. The frame/provenance export
is private. [Counts, hashes and the next menu-input gate](../STATUS.md#continuous-prepared-battle-resolution).


## Retained-frame execution ancestry

The retained final-frame checker now admits coefficient, protocol and scripted
model-transition ledgers before independent PPU replay. Each admitted ledger
must also equal the CPU report's ledger after JSON normalization. Extra,
missing or invalid ancestry cannot disappear during export. The output retains
all active ledgers and the actual CPU execution commit separately from the
verification implementation hashes.

When the CPU report records runtime source hashes, every recorded file must
match its declared local Git commit. Unknown commits/files, malformed names or
hashes, and changed bytes reject. Historical reports without these hashes keep
an explicit missing-evidence status. No source provenance is inferred from the
current checkout. Twenty-one existing and rejection cases pass in3.00 s; two
genuine original-homebrew scripted-lineage admission cases pass in25.59 s.
Those two tests use synthetic pixel metadata and establish admission only;
the existing actual full-frame C proofs remain separate. Final pixels are still
selected at the fixed checked clock, with capture-clock/ordinal differences
retained. This change supplies no new title, startup, animation or timing claim.

## Uninterrupted compiled cartridge title

The retained standalone full-memory Red continuation reaches1,400 host completed
frames,22,351,782 independently CPU/access-checked records and T=100,295,740.
Its original compiled post-firmware entry is retained through exact checked
snapshots and explicit one-tap/packet projections. No reference CPU warm start,
button input or hardware boot firmware is introduced. The actual latest execution
commit is`bfd3d6d8596114a50f632830546309f97d2fe811`; all23 recorded runtime source
hashes match that commit, independently of the current checkout.

Pinned SameBoy`1506d8046b411bd61c10cfd23c7c5c694d16535d`, with its CPU disabled,
replays only423,950 generated bus writes through the same saved end clock.
The final image is selected as the last enabled normal callback at that fixed
clock, without searching pixels. Every160×144 pixel matches the original
compiled-machine frame. Both capture clocks are100,291,163. Visual inspection
confirms the Pokemon Red title logo, trainer and Charmander.

The independent PPU observes1,404 normal callbacks versus1,400 host completed
frames. Equal final capture clocks do not qualify startup, callback ordinals or
the entire animation; earlier mismatches stay recorded. This is a final title
pixel proof for uninterrupted cartridge execution from a declared post-firmware
state. Hardware firmware and pretrained language execution are separate gates;
this continuation uses the standalone emitted CPU and disclosed host PPU.

The meaningful PNG and adjacent JSON remain private. The receipt records the
exact source checkpoint, execution commit, verified source hashes, explicit
preparation/continuation boundary and proof status. It exports the compiled
machine's pixels. No reference pixels or commercial assets enter Git.

| Evidence | SHA-256 |
|---|---|
| Checked source snapshot | `ef680e74d30a10f91768acc012d2552ff3faf5e9bd741de77442645e210946c7` |
| CPU report | `f98612ce88c2dbe7af572097876ffa928c3a1b2c3b8cda2f049449cd73e1acfe` |
| Independent final PPU report | `d299c4c366394b9228a7ae3f0cc4da81ff27ed2ca200832fe2a3d519ea2d0b2e` |
| Pixel bytes | `9e5abc9ea992de28a14f47dc49601b3952b2798b2f0d5d32a0eee07f8da0fd6c` |
| Exported PNG | `48707a26b445be80c9c387c9e8e4d49029fa73e1e1ac01c9a18ccc96fa8a5f92` |

The final4,211,472-record budget takes101.984117 s setup,8,393.680942 s checked
execution and1,577.693081 s separately reported saving on the contended local
host. These are validation costs, without unchecked inference/FPS claims. The
observation-bound battle continuation and original paired-trade route remain
active; this title image establishes neither a completed menu-selected turn nor
a trade.

## Static video-memory consistency

`python -m qwengameboy.static_frame_check` supplies a separate check for a
retained CPU-checked frame. A fresh CPU-disabled pinned SameBoy receives only
VRAM, OAM and eight video registers from the saved boundary. It receives no
WRAM, CPU state, prepared PPU latches or source pixels. A synthetic LCD reset
and fixed four-frame oracle clock establish a static rendering. The comparison
selects the last enabled normal callback at that fixed clock, without searching
images, and requires all 23,040 pixels to equal the retained machine's own frame.

This proves static video-memory pixel consistency only. It does not establish
that the game's video state stayed constant during the captured frame, or prove
generated bus replay, temporal PPU/DMA behavior, startup, animation or whole-game
reference equivalence. The generated-write checker and its long LCD-off/on
admission gate remain unchanged. In particular, this check cannot replace the
failed whole-game battle replay or qualify a completed menu-selected turn.

The private CLI reuses CPU/phase/frame and model-lineage admission, verifies
recorded runtime source hashes against the actual execution commit, and checks
that scalar and compiled host video memory agree. Its report records source
checkpoint/report hashes, comparison-source hashes, synthetic clocks and the
restricted scope. Any exported PNG contains only retained compiled-machine
pixels; independent oracle pixels are never substituted.

Original tests check distinct and collapsed palettes, object priority, WRAM
independence, rejected wrong pixels, invalid inputs, CPU/link/observer admission,
single use and disabled CPU execution. A real full-memory 1 MiB MBC3 emitted
homebrew run also passes: 2,985 independently checked instructions, 68,232 physical
forwards, T=70,724 and a complete 70,224-T-cycle LCD interval. All pixels match
the independent static renderer and the existing original formula. Setup takes
30.915558 s; execution including checking takes 54.355257 s on the contended
local host. These are validation costs, not an unchecked performance benchmark.
The three-case actual-frame/old generated-preparation selection passes in 90.14 s;
21 existing provenance/rejection cases pass in 2.29 s.

## Observed script boundaries

`bootproof --continue-actions --stop-at-frame N` treats the absolute frame
target as a read-only run bound. It stops before starting another action,
retains every original action/deadline, and can resume unchanged. It does not
replace an action's own deadline. An already reached bound executes nothing
and applies no new input. The ordinary instruction/phase comparison still
finishes before a newly reached bound is saved.

`frame_compare --completed-prefix` explicitly replays only completed actions
from such a snapshot, retaining the full saved plan. It requires no pending
action, a prepared-source start, monotonic certified bindings, and exact
instruction/position coverage through the last completed action. A certified
model migration's old final action cannot stand in for the new numeric
boundary. Future actions are counted as unstarted, never executed or silently
removed. This remains an independent C button/frame-count comparison; C and
host frame deadlines are not equal input T-cycles. It does not imply whole-game
agreement or qualify partially executed actions.

## Coarse C interrupt boundary in prepared battle replay

A bounded private diagnosis on `5e38837` replays the original pinned
`08c291b3396e57152796f2c7eb2cf859ff52ba0e` C preparation exactly, then
compares actual full-memory end-of-M and start-of-M emitted banks separately.
Both independently scalar-checked first retirements enter interrupt vector
`0x0040` in 20 T-cycles. The C call instead reaches `0x2024` after the vector's
jump and reports 16 cycles. Registers, stack pointer, IF/IE and mapper agree.
The unchanged C implementation handles interrupt entry before fetching the
handler opcode and charges only that opcode's cycles. These are different
retirement boundaries and peripheral clock timelines, before any PPU image
comparison. Neither changing bus sampling nor comparing one C call to one
compiled retirement resolves it. The known EI/HALT limitations also remain.

The old end-M file lacks declarative RAM slots and is rejected before model
execution. Its already existing RAM-declared counterpart has all 5,285 numeric
tensors byte-identical, verified before the corrected diagnosis; no coefficient
or initial RAM change is needed. Each corrected bank executes 63 physical
forwards and one independently checked retirement. The two C preparations
match the saved state, summary and pixels exactly. Private report SHA-256:
`9c8e3d020295565f2a5ca05c7d83a7175b9029054e54a52184ec14a546f2c688`.

This characterizes the reference boundary, not a corrected battle or proof
that the host PPU is temporally accurate. The failed whole-game comparison
remains failed. No reference timing is repaired by fitting clocks, and no
reference result becomes compiled CPU input. Precise SameBoy homebrew
timer/interrupt checks remain the separate hardware-timing evidence.

Comparison-only grouping of each emitted interrupt with exactly one handler
opcode then matches 508 C calls in both banks. At call 509 (compiled record
510), DIV loads A=95 versus C A=94. Generated time is 4,276 T versus C 4,256 T;
the original interrupt's uncharged 20 cycles persist. Each bank executes
20,978 physical forwards, all 510 retirements independently scalar/access
checked. No clock correction or register-driven search is applied. Grouped
report SHA-256:
`cadf0318c250c36da3f0596e9310424a6ce77149655c319b1ed5201cf979ec61`.
The frame comparison report now explicitly discloses this reference limitation.

A separate reference-only feasibility screen replays all 441 existing actions
and 14,527 callback counts under pinned SameBoy from declared post-firmware
entry. It does not reach an active battle: battle/HP markers are zero. Callback
boundaries differ, so this recipe cannot silently replace the old preparation.
It produces no compiled proof or shareable compiled frame. Report SHA-256:
`5103021cc0d158f127a8887aa57179d1e8549fc4f644b4df6c33365470c813ef`.
