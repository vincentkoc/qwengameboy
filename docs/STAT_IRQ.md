# DMG STAT interrupt behaviour

The host PPU keeps the combined STAT interrupt signal as one edge-triggered
line. Clearing IF does not lower it, so consecutive enabled mode/LYC conditions
can keep it high and block another interrupt.

## STAT write transient

A DMG STAT write briefly selects every source for one M-cycle (four T), even
when writing zero. Register readback shows the requested bits; the transient
only affects IRQ selection. Mode 0/1/2 or coincidence can request IF; mode 3
without coincidence cannot. The transient can span a mode transition, expires
on the host clock, is cancelled by LCD disable, and cannot raise a second
request while the line is already high.

A separate one-T conflict model matching pinned SameBoy is available as
`stat_timing="dmg"`; see
[SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#stat-write-conflicts).

Sources: [Pan Docs STAT](https://github.com/gbdev/pandocs/blob/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/STAT.md)
and the [Mooneye blocking experiment](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/ppu/stat_irq_blocking.s).
Only original fixtures run; the upstream ROM is not claimed to pass. DMG 0 and
CGB behaviour are out of scope.

In the emitted fixture, a guest writes STAT with LDH during mode 2. The host
logs IF as an explicit input; the weights latch it and generate the IRQ stack
writes and vector 0048 themselves. A disk snapshot taken during the transient
replays identically.

## Line 153 LYC comparison

Pinned SameBoy shows the LYC comparator is briefly unavailable around the
LY=153 → 0 transition. Relative to the first visible LY=153 sample:

| Relative dot | Visible LY | LYC comparison | LYC IRQ latch |
|---|---:|---|---|
| 0–3 | 153 | unavailable; STAT.2 clear | held |
| 4–5 | 0 | 153 | updated |
| 6–9 | 0 | unavailable; STAT.2 clear | held |
| 10 onward | 0 | 0 | updated |

The host keeps a separate LYC IRQ latch and matches every single-T sample for
LYC = 0, 152 and 153. Clearing IF during an unavailable window does not
retrigger a held line. Both emitted bus profiles read STAT before dot 10 and
generate the IRQ themselves; a snapshot inside the gap replays exactly. This
is a relative qualification, not absolute LCD startup timing.

```sh
uv run pytest -q tests/test_stat_irq.py tests/test_lyc153.py
```
