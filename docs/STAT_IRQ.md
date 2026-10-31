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
and other revision-specific LYC timing remain unqualified.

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

## Selected DMG-B line-153 comparison edges

Pinned SameBoy `1506d8046b411bd61c10cfd23c7c5c694d16535d` supplies an
independent single-T observation of LY, STAT, IF and its internal LYC latch after original guest code
executes HALT with IE=0. The adapter advances peripheral clocks only, retires no
CPU instruction and cannot service a connected peer or enabled interrupt.
Its clock and complete bus/pixels are checked against ordinary halted GB_run
steps. This observation API is test-only, separate from all gameplay budgets.

Times below are relative to the first visible LY=153 sample. They do not
qualify absolute LCD startup or a whole-frame phase against silicon.

| Relative dot | Visible LY | LYC comparison | LYC IRQ latch |
|---|---:|---|---|
| 0–3 | 153 | unavailable; STAT.2 clear | held |
| 4–5 | 0 | 153 | updated |
| 6–9 | 0 | unavailable; STAT.2 clear | held |
| 10 onward | 0 | 0 | updated |

The host previously used the visible LY value for both coincidence and IRQ,
requesting LYC=0 at dot 4 and omitting the LYC=153 pulse. The independent
negative control fails those two cases; LYC=152 supplies the held-latch case.
The corrected host matches all 25 relative single-T samples for each LYC.
Clearing IF during an unavailable comparison does not retrigger a held line.

Both actual emitted bus profiles read STAT through LD A,(HL) before dot 10,
preserve C1 in guest WRAM, then generate the IRQ stack/vector and ISR marker
42 themselves. Every commit/access matches the scalar phase reference. A disk
snapshot inside the comparison gap replays to identical recurrent bits,
CPU/phase/input histories and host state. This is a declared original synthetic
entry at line 153, not commercial-game preparation or a continuous boot.

Peripheral schema 9 stores the separate Boolean LYC latch. Older schema 6–8
states lacking it reject before mutation during line 153 dots 0–9; elsewhere
the stable comparator supplies the missing value. Existing serial/fine-scroll
migration guards remain. Active processes keep their loaded implementation;
resume qualification must use the snapshot's actual profile and admission.

```sh
uv run pytest -q tests/test_stat_irq.py tests/test_bootproof.py tests/test_machine.py
uv run pytest -q tests/test_peripherals.py tests/test_raster.py tests/test_window.py \
  tests/test_dma_hardware.py tests/test_timer_hardware.py
```

The first combined gate passes 21 tests in 22.86 s. The related regression gate,
including the host-only STAT cases, passes 30 tests in 40.33 s. Runs overlap other
local project tests; these durations are not speed comparisons.

The final independent relative-vector/ordinary-clock gate passes four cases in
5.08 s. Both emitted read/IRQ/replay cases pass. Related regression results and
unchanged independently rendered full-frame evidence are recorded in STATUS.md;
no speed comparison is inferred from concurrent qualification durations.
