# Hardware-derived DMA and timer qualification

## Paired DIV reads at a raw edge

An original small cartridge disables interrupts/timer and resets DIV through
ordinary guest writes. Three delays place two successive reads before, across
and after the256-T divider-byte edge, yielding(0,0), (0,1) and(1,1). Actual
one-tap phase-packet weights agree with pinned SameBoy on every instruction's
CPU register/flag/clock and every post-reset raw divider boundary. Guest stores
retain both reads and their subtraction; the independent scalar CPU/access
checker agrees throughout. Saving between the reads and continuing from a disk
restore preserves every numeric CPU bit and complete host/input/phase histories.
All three cases pass in10.90 s.

This start-of-M qualification is separate from historical end-of-M commercial
continuations. A later completed battle script differs from coarse C gameplay
in RNG/move choice despite exact emitted/scalar CPU agreement. Its failed gate
is preserved; equal declared buttons/frame counts do not imply equal peripheral
read values across those different clock conventions.
[Exact failure and limits](../STATUS.md#menu-script-completion-and-failed-c-gate).

## Hardware-derived fixture sources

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

## Legacy DMA corrections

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

## Independent raw-OAM timing profile

`Machine(..., timing="reads", dma_timing="dmg")` opts into a separately
qualified data pipeline. It requires emitted write phases and a reset entry;
prepared RAM/host-clock adapters reject rather than guessing an in-flight DMA
state. The default is still `legacy`, including existing commercial proofs.

The new profile copies byte zero at FF46+8 T and byte 159 at +644 T. Its bus
remains occupied for four further T, preserving the independently specified
+644 blocked / +648 accessible guest-read observations. A restart cancels old
data copies immediately, preserves an already occupied bus during warmup, and
starts the replacement data at +8 T. Snapshot schema 11 stores the selected
profile, pending restart latch and final bus tail. Prior v6–v10 snapshots migrate
to legacy DMA; ambiguous or malformed pipeline states reject before mutation.

`tests/test_sameboy_dma.py` supplies two original valid cartridges. Ordinary
guest instructions fill two WRAM pages, copy an HRAM routine and execute fresh
or restarted DMA. HALT occurs only after transfer completion. A test-only pinned
SameBoy observer returns unblocked raw OAM/cursors without advancing clocks or
performing CPU reads. Every actual instruction still independently checks its
CPU result/access schedule; the reference clock equals twice host T throughout.
No raw reference bytes become CPU or peripheral inputs.

| Start-of-M guest | Records / T | Active independent samples | Raw OAM mismatches | Setup / execution s |
|---|---|---:|---:|---|
| Fresh DMA | 765 / 6,148 | 81 | 0 | 3.061916 / 11.445423 |
| Restart | 796 / 6,372 | 90 | 0 | 2.872225 / 12.285593 |

Both pending-transfer/restart disk replays preserve complete numeric state,
next token, position, host and CPU/access/input histories. CPU hashes are
`4226d4316f3936747d6318c037aae9b8ccf0eb6c7ae0c35c83e107d979cc0195`
and `ad6a94fefab85101c7974bd4f4a4ce7917d082f3dad7a4b69023fa6ebeead169`.
Start-of-M phase hashes are
`746cbae019b9e9a4f0866d092f6ea33ad216c4f59c344dbfaa73e9c0080cf8b8`
and `9a4d50e9c875f2703b6dc2bc5ff7b60ddb45e9c6df3eed27e1085649d81ae066`.

The new profile's end-of-M samples remain four T late (80/88 mismatched
boundaries). Legacy fresh end/start has 81/80 mismatches; restart has 90/88.
These six cases check exact known mismatch counts before explicitly xfail-ing;
CPU/access/final-byte/replay errors still fail. The independent ten-case
selection reports four passes and six expected failures in 127.55 s. Forty-nine
DMA hardware/source/replay and host regressions pass in 122.00 s; eight strengthened
schema/profile cases pass in 0.31 s. These are concurrent functional timings.
This is not a halted-DMA, OAM-corruption, collision-pixel or sub-T proof.
