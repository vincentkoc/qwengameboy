# Execution boundaries and trace ABI v0

Four components have separate labels: scalar `reference.CPU`, circuit IR evaluator,
emitted Qwen3.5 model, and host peripherals. Neither compiler nor executor imports
`reference`. The reference is an oracle, never a source of generated CPU results.

An instruction commit records pre-fetch PC, opcode (null for interrupt/idle),
T-cycles, post-state `(A,F,B,C,D,E,H,L,SP,PC,IME,EI-delay,halted,stopped,halt-bug)`,
and ordered bus `(read|write,address,value)` operations. F's low nibble is zero.
Undefined opcodes trap explicitly; production support must declare its subset.
Reset begins at PC=0 with zero registers, no boot ROM; this is not DMG post-boot state.

Circuit token families will encode seed address/value writes, step, computed
register/memory writes and commit. Only the model predicts CPU results. Boot
seeding is explicit and precedes free running. One commit closes an instruction;
intermediate trace tokens are not independent instructions. Exact token IDs and
supported states belong to each versioned compiler, not to an implicit decoder.

Authoritative memory includes ROM, registers and mapper registers in recurrent
state. ROM is seeded once, then immutable to guest writes. Bus mapping:
0000–3fff fixed ROM, 4000–7fff banked ROM, 8000–9fff VRAM, a000–bfff
cartridge RAM, c000–dfff WRAM, e000–fdff echo, fe00–fe9f OAM,
fea0–feff open bus (ff), ff00–ff7f I/O, ff80–fffe HRAM, ffff IE.
MBC3 supports power-of-two 2–128 bank ROMs, zero remapped to bank one before
physical address masking, four enabled RAM banks, and open bus for unavailable
RAM/RTC selections. RTC clock/latch behavior is unsupported.

Host event ABI: timestamped inputs, deterministic ordering (CPU bus operation,
then elapsed T-cycle peripheral events, then boundary interrupt sampling).
Controller wake, I/O read answers, timer/PPU/DMA writes and interrupt injection
must be explicit inputs. The initial reference samples lines at instruction
boundaries; precise mid-instruction bus timing is a later fidelity gate.
No idle skipping is implemented. A full snapshot needs all recurrent matrices,
convolution buffers, trace phase, mapper and host peripheral clocks/state.

The implemented spike's exact token layout and capacity are in
`ARCHITECTURE.md`. HALT is terminal for the spike; the reference separately models
wake/interrupt behavior. No rendered frame or complete-Game-Boy claim follows
from this CPU proof.

## Expanded ABI

Expanded `core.FIELDS` adds C/D/E/H/L/SP, second write address/value, IME/HALT/STOP
status, IF/IE, IRQ acknowledge and MBC3 ROM/RAM/enable state. There are 27 fields,
then COMMIT and STEP/HALT. No-write tokens use NOVAL/NO2 rather than memory-write
families. CONTROL bits: write one, write two, halted/stopped, trap, interrupt.
STATUS bits: IME, delayed EI, halted, stopped, HALT bug. WAKE=4 is an explicit
host input. The instruction result latch remains immutable during the record.

Initial register tokens precede memory seed tokens, so enabled cartridge RAM can
be seeded in the selected bank. IF/IE seeds also initialize their dedicated
register heads. All seeding assumes a fresh reset cache. Full ROM tables are
initialized once instead of streamed through seed tokens.


`machine.Machine` consumes only emitted fields, never opcodes. Writes are
observed before advancing the instruction T-cycles. Peripheral changes become
ordered `Event(cycle,address,value,source)` inputs and explicit recurrent-memory
seed/IF/IE tokens before the next instruction. This timing convention does not
claim precise intra-instruction bus timing. The mirror serves rendering and
DMA source reads; CPU reads still use recurrent memory. Reduced circuits reject
DMA with omitted source/destination pages. Full snapshots also retain a pending
peripheral interval and partially decoded record. See `RUNTIME.md` for usage,
measured link proof and precise limitations.

## Optional timed-read ABI

[READ_TIMING.md](READ_TIMING.md) defines the emitted read schedule and explicit
PREPARE/SAMPLE inputs. Boundary and final-write modes retain the original record;
the read-timed circuit adds two generated schedule tokens per instruction.

## Optional split bus permissions

`compile_core(..., bus_control=True, split_bus=True)` / `compile --split-bus`
emits separate read/write permission gates. The existing BUS byte then uses:

| Bit | Blocked access |
| --- | --- |
| 0 | DMA owns the bus, with existing HRAM/restart exceptions |
| 1 | VRAM read |
| 2 | OAM read |
| 3 | VRAM write |
| 4 | OAM write |
| 7 | Split ABI marker for host/reference decoding |

Bits 5/6 are zero. The marker does not select or execute guest instructions.
Compiled coefficients route the appropriate permission bit to read/fetch or
write gates; addresses and resulting memory operations remain in the model.
BUS inputs must match the checkpoint's declared ABI. Default checkpoints keep
the original coupled bits 1/2 for both reads and writes.

With `lcd_timing="dmg"`, the split host profile distinguishes the early VRAM
read gate, the OAM write opening before mode 3, the first LCD-on line and the
line-153 OAM read edge. The host reports these signals as timestamped inputs;
it never performs a CPU load or store on the model's behalf. Peripheral schema
15 retains the ABI choice and machine restore rejects a different compiled
profile before changing numeric state. Older host states migrate as coupled.
