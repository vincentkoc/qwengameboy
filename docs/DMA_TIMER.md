# DMA and timer qualification

These are original emitted-CPU fixtures modelled on selected experiments from
the MIT [Mooneye Test Suite](https://github.com/Gekkio/mooneye-test-suite/tree/31510e12eea6286d36eea060a6adde755e1067aa)
(notice in `tests/oracles/mooneye.LICENSE`). No upstream ROM is downloaded or
run. Expected values come from:
[DMA start](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_start.s),
[restart](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_restart.s),
[duration](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_timing.s),
[DMG source aliases](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma/sources-GS.s),
[TIMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tima_write_reloading.s),
[TMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tma_write_reloading.s),
[DIV-triggered increments](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tim01_div_trigger.s)
and [rapid timer toggling](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/rapid_toggle.s).

Every CPU commit in these fixtures also matches the scalar reference given the
same timestamped peripheral inputs. The host owns timer edges and DMA copying;
it never computes guest register results.

```sh
uv run pytest -q tests/test_dma_hardware.py tests/test_timer_hardware.py
```

## OAM DMA

- A fresh FF46 write leaves the bus accessible for the first machine cycle;
  the transfer activates at M=2. On restart, the old transfer continues during
  the new one's start-up delay. Pending source/start state is snapshotted.
- With end-of-M sampling, the transfer copies its first byte 12 T after the
  write and ends at +648: a compiled loop reading OAM at +644 sees FF, one NOP
  later sees the source byte. Fresh and restarted cases match hardware.
- DMG sources E000–FFFF alias C000–DFFF, including the FE/FF pages.
- A two-store instruction writing FF46 then FF47 four T later may complete the
  second write during start-up. Resuming mid-record does not restart DMA.
- Capacity checks reject a DMA request whose WRAM source a reduced circuit
  does not hold.

### Per-T DMA data profiles

`Machine(..., timing="reads", dma_timing="dmg")` opts into a hardware-derived
data pipeline: byte 0 copies at FF46+8 T and byte 159 at +644 T; the bus stays
occupied four further T. A restart cancels pending copies immediately and starts
the replacement at +8 T. It requires emitted write phases and a reset entry.
The default remains `legacy`.

`dma_timing="dmg-cycle"` further follows the independently observed first byte
at +6 T, last at +642 T and bus release at +646 T, suppresses public STAT mode 2
during transfer, and separates sprite Y/X selection from tile/flag fetch. It
requires DMG LCD clocks, split bus gates and start-of-M phases; see
[SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#per-t-dma).

`tests/test_sameboy_dma.py` compares raw OAM with a test-only SameBoy observer
at every active sample for fresh and restarted DMA under the start-of-M profile.
End-of-M samples remain four T late and are kept as strict expected failures.

## Timer reload and DIV

- **TIMA reload writes** produce C/D/E/L = `FE / 80 / 7F / 7F`, and **TMA reload
  writes** produce `FE / 7F / 7F / FE`, matching hardware. This validates the
  four-T reload delay and load window through emitted read/write phases.
- **DIV-triggered increments** match D/E = `0A / 0B`.
- **Paired DIV reads at a raw edge:** three delays place two reads before,
  across and after the 256-T divider-byte edge, yielding (0,0), (0,1), (1,1).
  The start-of-M weights agree with pinned SameBoy at every boundary, including
  after a disk restore between the reads.
- **Rapid toggle:** the start-of-M profile produces the hardware result
  BC=`FFD9`, acknowledges the timer IRQ and reaches vector 0050. The older
  end-of-M profile yields `FFD8` (one extra decrement); it is kept as a strict
  expected failure that accepts only that exact value mismatch.

Both profiles pass the other timer cases and DMA boundary/alias/replay cases.
Saved checkpoints keep the sampling convention they were compiled with; see
[READ_TIMING.md](READ_TIMING.md).

## DMA-to-frame integration

`tests/test_dma_frame.py` combines these behaviours in one original guest. The
emitted CPU draws a striped tile, clears 160 WRAM bytes, writes two object
entries, copies its DMA routine into HRAM, runs it from recurrent HRAM, then
reads transferred OAM back into a WRAM marker. Only then does it enable the LCD.
Both bus profiles check every CPU record and access, one complete 70,224-T frame
and all 23,040 pixels against a coordinate formula and the pinned C renderer.

```sh
uv run pytest tests/test_dma_frame.py -q -s
```

## Limits

These results do not cover every silicon sub-cycle edge, DMA/PPU collision
pixels in general, OAM corruption, CGB DMA, or an upstream compliance-suite pass.
