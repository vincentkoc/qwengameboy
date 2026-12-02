# SameBoy as an independent reference

`sameboy_reference.py` builds pinned [SameBoy](https://github.com/LIJI32/SameBoy)
Core `1506d8046b411bd61c10cfd23c7c5c694d16535d` as a **test-only oracle**.
Production `Machine` and the emitted executors never import it, and no SameBoy
output ever becomes CPU input. Its Expat notice is in
`tests/oracles/sameboy.LICENSE`.

## Setup

```sh
uv run python -m qwengameboy.sameboy_reference --acquire-sources \
  checkpoints/sameboy-reference/1506d8046b411bd61c10cfd23c7c5c694d16535d
uv run pytest tests/test_sameboy_reference.py -q
```

Sources must match every Git blob listed in `tests/oracles/sameboy-source.json`;
execution never downloads anything. Firmware, cartridges, saves and built
libraries are not distributed. The adapter selects DMG-B with no border and a
grey palette, disables debugger/cheats/rewind/real-time clock, and starts from
declared post-firmware registers with empty RAM; no firmware runs.

`GB_run` returns **8 MHz clock units** (two per T-cycle). Memory inspection uses
the CPU bus view, including access restrictions.

## Comparison modes

| Mode | API | What it checks |
|---|---|---|
| Full CPU | `SameBoyCompare`, `SameBoySession` | CPU registers, status, timer, IF/IE and raw clock at every instruction boundary |
| PPU-only | `SameBoyPPUTrace` | Pixels, by replaying generated bus writes with SameBoy's CPU disabled |
| Serial | `advance_link()`, bit callbacks | Two isolated contexts exchanging cable bits |
| Observation | `frame_events()`, `boundary_state()`, `cartridge_ram()`, `ram_image()`, `write_trace()`, `halted_serial_trace()`, `signals()` | Read-only metadata; advances no clocks |

### Full CPU comparison

`SameBoyCompare` checks each emitted record against SameBoy's CPU. Pinned
`GB_run` can fold the final halted sampling M-cycle into the interrupt dispatch
call. The comparator admits only that exact pattern, a 4-T idle-HALT record
followed by one 20-T IRQ record, as one group. No record search or clock offset
is ever allowed.

`SameBoySession` drives actual emitted instructions (optionally through a
numeric replay tape) and checks each record against both the scalar reference
and SameBoy, plus each completed frame. Buttons are ordinary controller events.

### PPU-only replay

`SameBoyPPUTrace` decodes the emitted W1/W2 write families and IRQ
acknowledgements and applies them at their recorded T-cycles to SameBoy with
`GB_run` disabled (`GB_advance_cycles` only). Blocked attempts are kept so
SameBoy applies its own access rules. Host pixels, DMA bytes and read answers
are excluded. `python -m qwengameboy.ppu_capture_compare` applies this to a
private capture manifest, and `clip_export --ppu-comparison` accepts its receipt.

## Host profiles qualified against SameBoy

Each is opt-in, keeps the original behaviour as default, and is stored in the
peripheral snapshot schema (older states load as `legacy`).

### LCD clocks

`lcd_timing="dmg"` models the short first LCD-on line, LY readback before mode 2,
the one-T OAM IRQ pulse, the later HBlank IRQ edge, VBlank entry and line 153.
The first wrap is enable + 70,222 T, then every 70,224 T. Combine with
`lcd_startup="dmg"` for the blank first frame. On an existing run,
`Machine.configure_lcd_while_off(...)` or
`bootproof --resume ... --configure-lcd-off dmg` adopts it after a complete
LCD-off retirement, recording the declaration in the report.

This clock profile alone cannot express that SameBoy blocks VRAM reads but not
writes at certain dots; compile `split_bus` for that ([TRACE.md](TRACE.md#optional-split-bus-permissions)).

### STAT write conflicts

`stat_timing="dmg"` (with `lcd_timing="dmg"`) applies SameBoy's DMG STAT
conflict: transient enables for one T, then the requested byte, plus the
suppressed OAM enable at a specific HBlank/OAM boundary. Replay with
`SameBoyPPUTrace(..., stat_writes="dmg")`. Adopt on a running game with
`--configure-stat-off dmg`.

### Per-T DMA

`dma_timing="dmg-cycle"` follows the observed first byte at +6 T, last at
+642 T and bus release at +646 T; suppresses public STAT mode 2 during
transfer; and separates object Y/X selection from tile/flag fetch, reading the
current DMA OAM word at the delayed attribute clock. It requires DMG LCD clocks,
split bus gates and start-of-M phases. It covers the tested WRAM-source
attribute collisions; VRAM-source conflicts and OAM corruption remain outside.

### Joypad row settling

`joypad_timing="dmg"` separates the requested JOYP row from the physical row
while it settles for SameBoy's DMG-B delay of 12 or 24 T; a second write during
that time uses the previous target. The rules adapt SameBoy's Expat source
([PROVENANCE.md](../PROVENANCE.md)). Independent checks use
`ideal_buttons(probe)`, which calls SameBoy's public
`GB_set_emulate_joypad_bouncing(..., false)`, because the host supplies ideal
digital buttons while upstream defaults to simulated key bounce.

### Divider serial

`serial_timing="divider"` and the paired divider cable are described in
[PHASED_LINK.md](PHASED_LINK.md#divider-cable).

### Audio read-back

`audio_registers="dmg"` is described in [DMG_IO.md](DMG_IO.md#sound-register-read-back).
It was added after a strict battle comparison stopped on an NR11 read: the CPU
read CC (the byte it wrote) while SameBoy read FF. The CPU was correct for the
memory it was given; the host had not modelled read-back masks.

## Compiled write edges

Two compiler options move specific writes to the edges SameBoy observes:

- `compile_core(..., lcd_power_edges=True)`: an LCDC write that changes exactly
  bit 7 (power) takes effect one T early. Requires start-of-M, DMG I/O and the
  DMG LCD profile.
- `compile_core(..., dmg_palette_edges=True)`: the first BGP/OBP0/OBP1 strobe
  arrives two T before the generic edge; the host applies `old | requested`,
  advances one T, then applies the requested byte. Linked schedulers reject this
  profile.

The circuit decides these from its own LCDC/palette storage and the write
address; the host only consumes the emitted times.

## LCD-off prepared starts

`off_start.capture()` records a reference-only state after ordinary SameBoy
execution: raw RAM/I/O, all cartridge RAM, CPU registers, mapper fields, divider
and window-clock phase, held buttons. `off_start.create()` loads it once into a
compiled machine; `new_reference()` builds the separate scalar checker. The
loader requires LCD off at LY 0, released buttons, idle timer/serial/DMA and no
pending EI, HALT bug or timer reload. It selects the precise LCD, STAT, per-T
DMA, divider serial, split gates and start-of-M profiles. It never infers a
running PPU or DMA state. This is a prepared continuation, not a cartridge boot.

## Checked button sessions

A `SameBoySession` keeps each action's absolute frame deadline across a full
save/load; restoring never repeats the press. Inputs wait for complete HALT/IRQ
groups so none can slip into SameBoy's combined dispatch. Any external mutation
or failed comparison ends the session.

The Pokémon Red scripted battle uses this route: from an LCD-off prepared
state, 28 button actions run for 1,272 frames; all 13,520,814 records and every
completed frame match SameBoy. It is a scripted turn from a prepared state, not
autonomous play.

## Known differences

These are kept as strict, exact-value expected failures:

- **HALT dispatch sampling.** On one timer guest, SameBoy reaches the timer
  vector 4 T later than the compiled machine. Hardware-derived Mooneye timing
  requires equal dispatch, so no HALT wake delay is added.
- **TIMA write during reload.** Hardware cancels the reload and the timer IRQ.
  The pinned SameBoy still raises IF.2. The host keeps the hardware behaviour.
- **End-of-M serial sampling** is four T behind SameBoy; start-of-M matches.

## Limits

These checks qualify the tested homebrew and recorded game intervals at
instruction-boundary and per-T resolution. They do not establish silicon sub-T
behaviour, firmware boot, OAM corruption or general compatibility.
