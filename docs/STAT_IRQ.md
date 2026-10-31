# DMG STAT interrupt qualification

The host PPU keeps the combined STAT interrupt signal as one edge-triggered
line. Clearing IF does not lower that signal. Consecutive enabled mode/LYC
conditions can keep it high and block another interrupt.

A DMG STAT write transiently selects every source for one M-cycle (four T),
even when writing zero. The requested register bits remain the final readback;
the transient changes IRQ selection. Mode 0/1/2 or coincidence can request IF.
Mode 3 without coincidence cannot. The transient can span a mode transition,
expires on the host clock and is canceled by LCD disable. It cannot generate a
second request while the combined line is already high.

Sources: [pinned Pan Docs STAT](https://github.com/gbdev/pandocs/blob/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/STAT.md),
[pinned Mooneye hardware blocking experiment](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/ppu/stat_irq_blocking.s).
Only original tiny fixtures are executed; the upstream compiled test ROM is
neither distributed nor claimed to pass. Its documented DMG 0 failure is outside
this qualification. CGB behavior is not implemented. Silicon sub-T-cycle races
and all revision-specific LYC timing remain unqualified.

The original emitted fixture writes STAT with LDH at T=12 while mode 2 is active.
The host logs IF as an explicit input; the weights latch it and generate the
subsequent IRQ stack writes/vector 0048 themselves. Both commits and independent
access times match. A safe numeric disk snapshot taken during the transient
replays to identical CPU/phase/input traces and peripheral state.

Peripheral snapshot schema 6 retains the deadline and combined line, and rejects
older versions. Machine schema remains 4. Earlier private commercial prefix
snapshots use schema 5 and remain historical proof, not current resumable state.
Fresh checked prefixes are required; nothing is silently repaired from a host
CPU emulator. Compiler weights and their CPU semantics are unchanged.

```sh
uv run pytest -q tests/test_stat_irq.py tests/test_bootproof.py tests/test_machine.py
uv run pytest -q tests/test_peripherals.py tests/test_raster.py tests/test_window.py \
  tests/test_dma_hardware.py tests/test_timer_hardware.py
```

The first combined gate passes 21 tests in 22.86 s. The related regression gate,
including the host-only STAT cases, passes 30 tests in 40.33 s. Runs overlap other
local project tests; these durations are not speed comparisons.
