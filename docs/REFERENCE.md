# Reference

Exact contracts: the token record, the bus map, bus phases, DMG I/O and the
opt-in host peripheral profiles. Read [Architecture](ARCHITECTURE.md) first.
Peripheral rules live in `peripherals.py` and `machine.py`. This page states
what they promise.

Contents: [Reference commit](#reference-commit) · [Bus map](#bus-map-and-mapper) ·
[Token record](#token-record) · [Host events](#host-events) ·
[Bus phases](#bus-phases) · [Split bus](#split-bus-permissions) ·
[DMG I/O](#dmg-io) · [Host peripherals](#host-peripherals) ·
[Serial](#serial-and-the-link-cable) · [Compiler options](#compiler-options)

## Reference commit

A reference commit records the pre-fetch PC, the opcode (null for an interrupt or
idle step), the T-cycles, the post-state
`(A,F,B,C,D,E,H,L,SP,PC,IME,EI-delay,halted,stopped,halt-bug)` and the ordered bus
operations `(read|write, address, value)`. The low nibble of F is zero. Undefined
opcodes trap.

Reset starts at PC=0 with zeroed registers and no boot ROM, which is not the DMG
post-boot state. Cartridge runs use a
[declared post-firmware state](GETTING_STARTED.md#run-a-cartridge).

## Bus map and mapper

| Range | Region | Range | Region |
|---|---|---|---|
| 0000–3fff | Fixed ROM | c000–dfff | WRAM |
| 4000–7fff | Banked ROM | e000–fdff | Echo of WRAM |
| 8000–9fff | VRAM | fe00–fe9f | OAM |
| a000–bfff | Cartridge RAM | fea0–feff | Unusable (reads ff) |
| ff00–ff7f | I/O | ff80–fffe, ffff | HRAM, IE |

MBC3 supports power-of-two ROMs of 2 to 128 banks. It remaps bank 0 to 1 before
masking, supports four RAM banks when enabled and returns open bus for
unavailable RAM and RTC selections. RTC clock and latch behaviour is unsupported.
ROM and mapper registers live in recurrent state. The loader seeds the ROM once,
and guest writes cannot change it.

## Token record

A token integer is `family * 256 + payload`. Each instruction, interrupt or idle
step emits 29 tokens: the 27 fields in `core.FIELDS`, then COMMIT, then STEP or
HALT. Fields cover A to L, SP, PC, two ordered write address-and-value pairs,
IME, HALT and STOP status, IF, IE, IRQ acknowledge, MBC3 state and elapsed
T-cycles. Empty write slots use NOVAL and NO2. `WAKE=4` is an explicit host
input.

The circuit latches the instruction result on STEP and holds it while it emits
the fields. Initial register tokens come before memory seed tokens. The loader
initializes full ROM tables directly and does not stream them as tokens.

## Host events

`machine.Machine` consumes only emitted fields and never reads an opcode.
Peripheral changes become ordered `Event(cycle, address, value, source)` inputs,
delivered as explicit seed, IF and IE tokens before the next instruction. Order
inside one timestamp: the CPU bus operation, the peripheral events of the elapsed
T-cycles, then interrupt sampling.

The host memory mirror serves rendering and DMA source reads. CPU reads always use
recurrent memory. A reduced circuit rejects a DMA that touches omitted pages.
`Machine(timing="mcycle")` (the CLI default) applies writes at the final M-cycle.
For per-access timing, compile bus phases and use `timing="reads"`.

## Bus phases

Optional profiles make the model emit **when** each fetch, read and write
happens, so the host can advance peripherals to exactly that point first. The host
follows the schedule. It never decodes an opcode, calls back into CPU memory or
computes a load result. Weights still produce registers, ALU results, branches,
addresses, bank decisions and written values. Each level includes the previous
one:

| Compiler flag | Adds |
|---|---|
| `--timed-reads` | Data-read phases |
| `--timed-fetches` | Opcode and operand fetch phases |
| `--timed-writes` | Write phases and early IRQ acknowledge |
| `--bus-start` | Sampling at the start of each M-cycle instead of the end |

`--legacy-bus` disables the DMA and PPU permission gates, which are on by default.

**Sequence per instruction** (token IDs from `core.py`):

1. `BOUNDARY=8` captures IRQ lines. The model generates `FETCH_STATE=36`
   (1 = instruction, 0 = interrupt or idle).
2. The host advances to the opcode fetch and sends `FETCH_OPCODE=9`. The model
   generates `FETCH_LENGTH=37` (1 to 3, 0 for an undefined opcode). The host then
   sends `FETCH_OPERAND=10` and `FETCH_HIGH=11`. STOP skips its padding byte.
3. `PREPARE=5` captures the bytes. The model generates `READ_TIME=34` and
   `READ2_TIME=35` (0 for no read, else the T offset: 8, 12 or 16 in the end-of-M
   profile). The host advances peripherals to that offset, then sends `SAMPLE=6`
   and `SAMPLE2=7`. The model latches the data from recurrent memory.
4. `STEP=0` computes the instruction. PREPARE also generates `WRITE_TIME=38`,
   `WRITE2_TIME=39` and `PHASE_ACK=46` or `NO_ACK=47`. An IRQ acknowledge updates
   the IF head before the stack-write cycles.
5. For each write, `WRITE_PHASE=12` and `WRITE2_PHASE=13` generate address-low,
   address-high and value tokens. The model writes recurrent memory under the
   current BUS permission, and the host reads the same tokens for its mirror. The
   final 29-token record repeats the intent, and the host checks that it matches.

An IRQ that arrives during a load does not replace that instruction. The live IF
head keeps the bit for the next boundary.

**Start-of-M sampling** (`--bus-start`) samples fetches at offsets 0, 4 and 8 and
data accesses 4 T earlier than end-of-M. For example `LD A,(HL)` reads at 4 and
`LDH (a8),A` writes at 8. Durations and boundary IRQ selection do not change. This
profile matches several hardware-derived edges that end-of-M misses, notably the
Mooneye rapid-toggle case. A snapshot binds to its sampling profile and cannot
migrate to the other one.

The runtime records host commands in `input_trace` and generated phase outputs in
`phase_tokens`. Snapshots keep both, so a resumed record never repeats a side
effect such as starting DMA.

Tests under each profile cover these cases: DIV changes between accesses,
blocked VRAM, IRQs during fetch or load, DMA that ends before a blocked fetch and
snapshot replay mid-record. They also cover every legal first-decode and
undefined-opcode path. They qualify tested edges, not every silicon T-phase. The
host samples peripheral events at M-cycle boundaries.

## Split bus permissions

`compile --split-bus` (`compile_core(..., bus_control=True, split_bus=True)`) emits
separate read and write gates. BUS input bits block these accesses:

| Bit | Blocked access |
|---|---|
| 0 | DMA owns the bus (HRAM and restart exceptions apply) |
| 1, 2 | VRAM read, OAM read |
| 3, 4 | VRAM write, OAM write |
| 7 | Split ABI marker. Bits 5 and 6 are zero. |

Default checkpoints keep coupled bits 1 and 2 for reads and writes. BUS inputs must
match the checkpoint's ABI, and restore rejects a snapshot compiled with another
profile. With `lcd_timing="dmg"`, the host also reports the early VRAM read gate,
the OAM write opening before mode 3, the first LCD-on line and the line-153 OAM
read edge as timestamped inputs.

## DMG I/O

`compile --dmg-io` emits read masks inside the model so unused I/O bits read as
ones: JOYP bits 6–7, SC bits 1–6, TAC bits 3–7, IF bits 5–7 and STAT bit 7. IE
keeps its written high bits, and raw IF and IE heads keep written bytes. Unmapped
I/O (FF03, FF08–FF0E, FF15, FF1F, FF27–FF29, FF4C–FF7F) reads FF and ignores
writes, even when a reduced circuit omits the page. Without `--dmg-io`, raw I/O
stays available for synthetic fixtures. That is not a DMG compatibility profile.

### Sound-register read-back

By default the host returns the byte the CPU wrote. A DMG returns ones for
unreadable bits (for example NR11 written CC reads FF). A strict battle
comparison stopped on exactly that read. The opt-in `audio_registers="dmg"`
profile (on `Machine` and `off_start.create`, needs `--dmg-io`) models read-back
for FF10–FF26. Unreadable bits (read as ones) by register:

```text
NR10 80  NR11 3F  NR12 00  NR13 FF  NR14 BF
NR21 3F  NR22 00  NR23 FF  NR24 BF
NR30 7F  NR31 FF  NR32 9F  NR33 FF  NR34 BF
NR41 FF  NR42 00  NR43 00  NR44 BF
NR50 00  NR51 00
```

NR52 keeps only its power bit and reads 70 or F0. While sound is off, other
registers read cleared and ignore writes. Values follow Pan Docs "Audio
Registers".

The CPU still stores its own byte, and the host sends the read-back as a logged
`io-feedback` input (the route LY uses), so CPU coefficients do not change.
Snapshots record the profile and older states load as `legacy`.
`Machine.enable_audio_readback()` adopts it between records. Not modelled:
synthesis, NR52 channel bits, wave RAM rules, length and sweep effects. Strict
SameBoy checking fails closed on those differences.

## Host peripherals

The host owns the PPU, timer, DMA, joypad and serial port. The weights never
compute them, and every effect reaches the CPU as a logged input.

Defaults keep the original behaviour. Choose a profile when you construct the
machine or at a checked LCD-off boundary. Older snapshots load a missing profile as
`legacy`.

| Argument | Profile |
|---|---|
| `timing="reads"` | Follow emitted fetch, read and write phases |
| `lcd_timing="dmg"`, `lcd_startup="dmg"` | DMG LCD clocks and blank first frame |
| `stat_timing="dmg"` | One-T STAT write conflicts |
| `dma_timing="dmg"` or `"dmg-cycle"` | Hardware-derived DMA pipeline |
| `serial_timing="divider"` | DMG divider-driven serial clock |
| `joypad_timing="dmg"` | DMG-B JOYP row settling |
| `audio_registers="dmg"` | Sound-register read-back |

`Machine.configure_lcd_while_off(timing=..., startup=..., stat_timing=...)` selects
LCD profiles after a complete LCD-off retirement. `bootproof --resume
--configure-lcd-off dmg` and `--configure-stat-off dmg` do the same and record it.

**PPU.** The host PPU turns generated VRAM, OAM and register writes into pixels,
progressively rather than in one render at VBlank. It models 80-dot OAM selection
with ten objects, a 12-dot initial delay, SCX fine scroll, window start-up,
object fetch penalties, DMG object priority, mid-line palette writes, the WY latch
and LY reading 0 from dot 4 of line 153. It supplies the bus-permission signals
for DMA, VRAM (mode 3) and OAM (modes 2 and 3). It is a pixel-and-stall model, not
a tile-fetch FIFO. `render()` is a static diagnostic, separate from captured
output.

**LCD clocks.** `lcd_timing="dmg"` models the short first line, LY readback before
mode 2, the one-T OAM IRQ pulse, the HBlank IRQ edge, VBlank entry and line 153.
The first wrap comes at enable + 70,222 T, then every 70,224 T. Pair it with
`lcd_startup="dmg"`. SameBoy blocks VRAM reads but not writes at some dots, which
needs `--split-bus`.

**STAT.** The combined STAT interrupt is one edge-triggered line, and clearing IF
does not lower it. A DMG STAT write briefly selects every source for one M-cycle,
even when writing zero, and it affects only IRQ selection.
`stat_timing="dmg"` adds a one-T conflict model matching pinned SameBoy. Replay it
with `SameBoyPPUTrace(..., stat_writes="dmg")`.

**Line 153 LYC.** Pinned SameBoy shows the LYC comparator unavailable around the
LY=153 to 0 transition. Relative to the first visible LY=153 sample:

| Dots | Visible LY | LYC comparison |
|---|---:|---|
| 0–3 | 153 | unavailable, STAT.2 clear |
| 4–5 | 0 | 153 |
| 6–9 | 0 | unavailable, STAT.2 clear |
| 10+ | 0 | 0 |

A separate LYC IRQ latch holds during unavailable windows, so clearing IF does not
retrigger it. This is relative qualification, not absolute startup timing. DMG 0
and CGB are out of scope. Sources: Pan Docs `STAT.md` and Mooneye
`stat_irq_blocking.s`, pinned in [PROVENANCE.md](../PROVENANCE.md).

**OAM DMA.** `dma_timing="dmg"` (needs `timing="reads"` and a reset entry) copies
byte 0 at FF46 + 8 T and byte 159 at +644 T, and the bus stays occupied 4 T longer.
A restart cancels pending copies and starts the replacement at +8 T.
`"dmg-cycle"` follows the independently observed first byte at +6 T, last byte at
+642 T and bus release at +646 T, suppresses public STAT mode 2 during the
transfer and reads the current DMA OAM word at the delayed attribute clock. It needs
DMG LCD clocks, split bus gates and start-of-M phases. It covers tested
WRAM-source attribute collisions. VRAM-source conflicts and OAM corruption stay
outside it.

**Joypad.** `joypad_timing="dmg"` separates the requested JOYP row from the
physical row while it settles (12 or 24 T on DMG-B). A second write during that
time uses the previous target. Independent checks use `ideal_buttons(probe)`,
which disables SameBoy's simulated key bounce. Rules adapt SameBoy's Expat source
([PROVENANCE.md](../PROVENANCE.md)).

**Compiled write edges.** `compile_core(..., lcd_power_edges=True)` moves an LCDC
power-bit write one T early (needs start-of-M, DMG I/O and the DMG LCD profile).
`dmg_palette_edges=True` moves the first BGP, OBP0 or OBP1 strobe 2 T early, and
the host applies `old | requested` for one T first. Linked schedulers reject this
profile. The circuit decides these edges from its own storage, and the host only
consumes the times.

Not qualified: OAM corruption, general DMA and PPU collisions, fetch-latch races,
silicon sub-T edges, CGB, audio synthesis and RTC.

## Serial and the link cable

**Fixed cable (default).** An internal-clock transfer shifts one bit every 512 T
from the SC start. `Link` samples both outgoing bits before either peer shifts. A
standalone `Machine` with no cable receives FF on an internal-clock transfer, and
an external-clock transfer waits for a cable clock.

**Divider cable.** Peers built with `serial_timing="divider"` (both must match)
toggle serial latches on DIV bit-7 falling edges, with shifts every 512 T.
Generated DIV and SC writes can produce edges, and the sender's output bit stays
latched across an SB rewrite until its next shift. `Link.write(peer, address,
value)` applies stores that can cause edges, and `Link.tick` advances both
peripherals before it delivers edges. Legacy instruction-start schedulers and dual
internal masters reject this profile. Rules adapt pinned SameBoy
([PROVENANCE.md](../PROVENANCE.md)). Edge timing matches SameBoy under start-of-M
sampling and runs 4 T behind under end-of-M (kept as an expected failure). Link
runs need both peers on the full phase profile. See
[Verification](VERIFICATION.md#link-cable-and-trading).

## Compiler options

`compile` exposes `--rom-size`, `--mapper none|mbc3`, `--timed-reads`,
`--timed-fetches`, `--timed-writes`, `--bus-start`, `--dmg-io`, `--split-bus` and
`--legacy-bus`. The full-memory default is `--rom-size 0x100000 --mapper mbc3`.
The rest are `compile_core` arguments.

| Option | Effect |
|---|---|
| `timed_reads`, `timed_fetches`, `timed_writes`, `bus_start` | [Bus phases](#bus-phases) |
| `dmg_io` | [DMG I/O](#dmg-io) |
| `split_bus` | [Split bus](#split-bus-permissions) |
| `lcd_power_edges`, `dmg_palette_edges` | Compiled write edges (above) |
| `feedback`, `phase_feedback` | [Vector feedback](PERFORMANCE.md#vector-feedback) |
| One-tap transform | [One-tap weights](PERFORMANCE.md#one-tap-weights) |
