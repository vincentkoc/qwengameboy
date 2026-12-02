# Execution boundaries and trace ABI

Four components are kept separate: the scalar `reference.CPU`, the circuit IR
evaluator, the emitted Qwen3.5 model and the host peripherals. Neither the
compiler nor any executor imports `reference`; it is an oracle, never a source
of CPU results.

## Reference commit record

A reference commit records the pre-fetch PC, opcode (null for interrupt/idle),
T-cycles, the post-state `(A,F,B,C,D,E,H,L,SP,PC,IME,EI-delay,halted,stopped,halt-bug)`
and ordered bus operations `(read|write, address, value)`. F's low nibble is
zero. Undefined opcodes trap. Reset starts at PC=0 with zero registers and no
boot ROM; this is not DMG post-boot state. Cartridge runs use a declared
post-firmware profile instead ([BOOT_PROOF.md](BOOT_PROOF.md)).

## Bus map and mapper

| Range | Region |
|---|---|
| 0000–3fff | Fixed ROM |
| 4000–7fff | Banked ROM |
| 8000–9fff | VRAM |
| a000–bfff | Cartridge RAM |
| c000–dfff | WRAM |
| e000–fdff | Echo of WRAM |
| fe00–fe9f | OAM |
| fea0–feff | Unusable (reads ff) |
| ff00–ff7f | I/O |
| ff80–fffe | HRAM |
| ffff | IE |

MBC3 supports power-of-two ROMs of 2–128 banks (bank 0 remapped to 1 before
masking), four RAM banks when enabled, and open bus for unavailable RAM/RTC
selections. RTC clock/latch behaviour is not supported. ROM, registers and
mapper registers live in recurrent state; ROM is seeded once and immutable to
guest writes.

## Token record

Token integer = `family * 256 + payload`. Each instruction, interrupt or idle
step emits a **29-token record**: the 27 fields in `core.FIELDS`, then COMMIT,
then STEP or HALT. The fields cover A–L, SP, PC, two ordered write
address/value pairs, IME/HALT/STOP status, IF/IE, IRQ acknowledge, MBC3
ROM/RAM/enable state and elapsed T-cycles. No-write slots use NOVAL/NO2.

- CONTROL bits: write one, write two, halted/stopped, trap, interrupt.
- STATUS bits: IME, delayed EI, halted, stopped, HALT bug.
- WAKE=4 is an explicit host input.

The instruction result is latched on STEP and stays immutable while its fields
are emitted. Initial register tokens precede memory seed tokens, so enabled
cartridge RAM is seeded in the selected bank. Full ROM tables are initialized
directly rather than streamed as seed tokens.

## Host event ABI

`machine.Machine` consumes only emitted fields, never opcodes. Peripheral
changes become ordered `Event(cycle, address, value, source)` inputs, delivered
as explicit recurrent-memory seed and IF/IE tokens before the next instruction.
Ordering within a timestamp is: CPU bus operation, then elapsed T-cycle
peripheral events, then interrupt sampling at the boundary. Controller wake,
I/O read answers, timer/PPU/DMA writes and interrupt injection are all explicit
inputs.

The host mirror of memory serves rendering and DMA source reads; CPU reads still
use recurrent memory. Reduced circuits reject DMA that touches omitted pages.

`Machine(timing="mcycle")`, the CLI default, applies writes at their final
machine-cycle boundary. For per-access timing, compile the optional bus phases
below and use `timing="reads"`. See [RUNTIME.md](RUNTIME.md) for usage and snapshots.

## Optional timed-bus ABI

[READ_TIMING.md](READ_TIMING.md) defines generated fetch, read and write phase
tokens and the explicit PREPARE/SAMPLE commands. The 29-token record is
unchanged; phase tokens are additional.

## Optional split bus permissions

`compile_core(..., bus_control=True, split_bus=True)` (CLI `compile --split-bus`)
emits separate read/write permission gates. The BUS input byte then uses:

| Bit | Blocked access |
| --- | --- |
| 0 | DMA owns the bus (with HRAM/restart exceptions) |
| 1 | VRAM read |
| 2 | OAM read |
| 3 | VRAM write |
| 4 | OAM write |
| 7 | Split ABI marker for host/reference decoding |

Bits 5/6 are zero. The marker does not select or execute instructions.
Default checkpoints keep coupled bits 1/2 for both reads and writes; BUS inputs
must match the checkpoint's declared ABI.

With `lcd_timing="dmg"`, the split host profile distinguishes the early VRAM
read gate, the OAM write opening before mode 3, the first LCD-on line and the
line-153 OAM read edge. The host reports these as timestamped inputs; it never
performs a CPU load or store. Snapshots record the ABI, and restore rejects a
checkpoint compiled with a different profile.

## Other compiler options

| Option | Effect | Doc |
|---|---|---|
| `timed_reads`, `timed_fetches`, `timed_writes`, `bus_start` | Emitted bus phases and sampling edge | [READ_TIMING.md](READ_TIMING.md) |
| `dmg_io` | DMG I/O read masks and unmapped addresses | [DMG_IO.md](DMG_IO.md) |
| `lcd_power_edges`, `dmg_palette_edges` | Precise LCDC power and palette write edges | [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#compiled-write-edges) |
| `feedback`, `phase_feedback` | Generated embeddings instead of serialized fields | [VECTOR_FEEDBACK.md](VECTOR_FEEDBACK.md) |
| one-tap transform | Convolution width 4 → 1 | [CURRENT_SAMPLE.md](CURRENT_SAMPLE.md) |

The earlier 12-token v0 spike ABI is described in [ARCHITECTURE.md](ARCHITECTURE.md#the-original-spike).
