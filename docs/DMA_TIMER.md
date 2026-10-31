# Hardware-derived DMA and timer qualification

These are original local emitted-CPU fixtures based on selected experiments in
the MIT Mooneye Test Suite, revision
`31510e12eea6286d36eea060a6adde755e1067aa`. Its complete notice is retained in
`tests/oracles/mooneye.LICENSE`. No upstream compiled ROM is downloaded or run.

The independently recorded expectations come from
[DMA start](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_start.s),
[restart](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_restart.s),
[duration](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_timing.s),
[DMG source aliases](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma/sources-GS.s),
[TIMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tima_write_reloading.s),
[TMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tma_write_reloading.s),
[DIV-triggered increments](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tim01_div_trigger.s),
and [rapid timer toggling](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/rapid_toggle.s).

## DMA corrections

The previous host implementation immediately replaced a DMA transfer on FF46
write. This was wrong: the first machine cycle remains accessible on a fresh
request; a running transfer continues during a restart's delay. The new transfer
becomes active at M=2. The host now retains a pending source/start cycle and
continues advancing any old DMA until activation. Its pending state is included
in peripheral snapshot schema 4; older peripheral snapshots reject explicitly.

In the current end-of-M-cycle sampling convention, the new transfer activates
8 T-cycles after the write, copies its first byte four T-cycles later, and ends
at +648. A compiled 40-iteration DEC/JR loop reads OAM at +644 and obtains FF;
one additional NOP moves that read to +648 and obtains the source byte. Both
fresh and restarted cases agree with the independent hardware expectations.
Every CPU commit in these four fixtures also matches the scalar CPU reference
given the same timestamped peripheral inputs and generated bus permission.

DMG DMA sources E000–FFFF alias C000–DFFF, including FE/FF. The previous
implementation incorrectly sampled OAM/IO for those last two source pages.
Actual emitted HRAM programs now copy distinct DE/DF patterns and read back the
expected OAM byte. Capacity qualification checks effective WRAM storage before
accepting a DMA request, so a reduced circuit cannot invent missing source RAM.

A two-store instruction writing FF46 then FF47 four T-cycles later must permit
the second write during startup. The former immediate-blocking test was wrong
and is corrected. Its mid-record snapshot replay checks that resuming does not
restart the pending transfer. Existing active-DMA denial tests remain separate.
The legacy final-M-cycle profile waits long enough before its boundary-sampled
OAM read; the new exact-boundary fixtures use emitted fetch/read/write phases.

## Timer reload experiment

Actual compiled 32 KiB recurrent-ROM fixtures reproduce four reload-write
offsets each from the pinned TIMA and TMA experiments. TIMA results C/D/E/L are
`FE / 80 / 7F / 7F`, matching the hardware source. Every CPU commit also matches
the independent CPU reference with timestamped peripheral feedback and independently
checked fetch/read/write phases. This validates
the existing four-T-cycle reload delay and load-window behavior through the
emitted write and read phases. The host remains responsible for timer edges;
it never computes the guest's register results.

The additional TMA fixture obtains C/D/E/L = `FE / 7F / 7F / FE`, matching
its independently recorded hardware result. The two later writes distinguish
updating TMA during the reload window from updating it after that window. This
qualifies the existing host behavior without changing it. Both timer fixtures
now use the independent phase bus at every instruction, rather than applying
all feedback before the scalar instruction. Two tests pass in 18.55 s while a
separate boot proof runs; this duration is functional evidence only.

An additional 34-record physical fixture matches DIV-trigger D/E = `0A / 0B`.
The rapid-toggle composite probe currently **fails** the hardware expectation:
BC is `FFD8`, expected `FFD9`. Every CPU and bus phase agrees with the scalar
oracle, and the emitted interrupt reaches the timer vector and acknowledges IF.
The timer request arrives during DEC BC after the overflowing TAC write, leaving
one extra decrement under the current end-of-M-cycle write/IRQ convention.
This older profile is not a qualified rapid-toggle pass. A strict expected
failure accepts only the dedicated hardware
value mismatch; CPU/phase, vector and acknowledgement errors still fail normally.

A separately selectable beginning-of-M-cycle coefficient profile corrects this
case without changing host timer behavior. All opcode, operand, data-read and
write accesses consistently sample at their M-cycle beginnings. The actual
321-record rapid-toggle run now produces the hardware BC=`FFD9`, acknowledges
the timer IRQ and reaches vector 0050 before the fixture's STOP. No memoization
is used. Every CPU commit and bus phase matches the independent scalar clock.
This is a general emitted bus-edge profile, not a TAC-specific timer adjustment.

Both profiles retain the TIMA/TMA reload and DIV-trigger observations: seven
timer cases pass and the older rapid-toggle case remains an expected failure
(108.62 s during concurrent functional work). DMA start/restart end-boundary
fixtures pass with both profiles, independently checking CPU access phases;
the eight boundary cases pass in 59.44 s. DMA source aliases and pending-transfer
disk replay also pass for each profile. Existing saved checkpoints continue
using their original sampling convention. See [bus contract](READ_TIMING.md).

```sh
uv run pytest -q tests/test_dma_hardware.py tests/test_timer_hardware.py
```

The qualified results do not establish all silicon sub-cycle bus edges, PPU DMA
collision pixels, OAM corruption, CGB DMA, or an upstream compliance-suite pass.
No idle skipping or host opcode execution is used.

Qualification evidence: seven new DMA cases passed; the timer experiment and
remaining peripheral/write regressions passed together (15 tests, 41.39 s).
Pending-DMA disk replay, legacy HRAM DMA replay and DMA-before-fetch completion
passed together (3 tests, 21.96 s). Ruff and whitespace checks pass. The initial
host corrections leave compiler and native tensor arithmetic unchanged; the
later optional sampling profile changes coefficients.

## Original DMA-to-frame integration

`tests/test_dma_frame.py` combines the qualified boundaries in one original
guest program. The actual emitted CPU draws a striped tile, clears all 160
WRAM source bytes, writes two object entries and copies its DMA routine into
HRAM. It executes that routine from recurrent HRAM while DMA transfers WRAM to
OAM, then reads transferred OAM through the CPU into a separate WRAM marker.
No host-seeded HRAM routine, source array or OAM image supplies these results.

Only after readback does the guest enable the LCD. Both emitted bus profiles
check every CPU record/access, all 23,040 pixels against a coordinate formula
and a separate pinned C renderer, and one complete 70,224-T LCD interval.
The host PPU and DMA remain disclosed. The C renderer checks stable pixels;
it does not provide an independent DMA edge or collision-pixel oracle. Those
edge observations remain the separately pinned hardware fixtures above.

```sh
uv run pytest tests/test_dma_frame.py -q -s
```
