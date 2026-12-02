# Architecture: the direct CPU circuit

The SM83 is compiled into a **standalone Qwen3.5-compatible circuit**. All CPU
results come from emitted bf16 parameters; there is no RISC-V or other
intermediate CPU in the graph. The pretrained language model is a separate bank,
described in [MERGED_MODEL.md](MERGED_MODEL.md).

```mermaid
flowchart LR
  seed[one-time ROM tables] --> memory[DeltaNet ROM and RAM]
  trace[generated register and memory tokens] --> regs[DeltaNet architectural state]
  trace --> memory
  regs --> pc[bitwise PC and address adders]
  pc --> fetch[recurrent instruction and operand fetch]
  memory --> fetch
  fetch --> decode[opcode gates]
  decode --> alu[parallel-prefix ALU and branch gates]
  regs --> alu
  alu --> latch[DeltaNet instruction result latch]
  latch --> output[phase selection and exact greedy trace output]
  output --> trace
```

## Code map

| Module | Role |
|---|---|
| `reference.py` | Independent scalar SM83 oracle. Never imported by executors. |
| `vendor/q35/ir.py` | Circuit IR evaluator with exactness checks. |
| `core.py` | SM83 circuit compiler (`compile_core`) and token families (`core.FIELDS`). |
| `weights.py`, `sparse_weights.py` | Emit parameter tensors; stock HF inference. |
| `numpy_backend.py`, `native_backend.py` | Generic sparse tensor executors (NumPy, C). |
| `machine.py`, `peripherals.py` | Host runtime: trace decoding, PPU, timer, DMA, joypad, serial. |
| `validate.py` | The one boundary that imports both oracle and circuit. |

No execution backend obtains guest results from an oracle. The native kernel
contains only sparse products, RMS norms, convolution, SiLU, bf16 rounding and
Gated DeltaNet recurrence; no opcode, address map or game rule.

## Exactness

All arithmetic is bitwise: no 16-bit value is placed in a single bf16 scalar.
Parallel-prefix adders compute carry and half-carry exactly. The emitter rejects
unrepresentable weights, and the IR evaluator checks keys, queries, activation
ranges, intermediates and norm ballast. Inference requires a unique finite
greedy token, with no confidence tolerance.

## Instruction coverage

`core.py` implements every documented base and CB opcode as circuit operations:
A/F/B/C/D/E/H/L, SP, PC, flags, stack, DAA, signed SP arithmetic, conditional
branches, execution from RAM/HRAM, IME/EI/RETI, interrupt priority and
acknowledge, the HALT bug, STOP and explicit wake. Undefined opcodes trap.

Every legal base/CB first-decode path (501 cases) runs through actual emitted
tensors and is checked against the scalar oracle; stock HF tests cover
representative register, CB and stack programs; a Peanut-GB C oracle checks
scalar instruction results. Path coverage is not an exhaustive operand or
hardware-conformance proof.

## Memory

- **ROM:** packed immutable tables, 8 KiB per key head / two value heads,
  initialized once before the first step. There is no host opcode-fetch callback.
- **Mapper:** MBC3 bank masking, bank-zero behaviour, RAM enable, four 8 KiB RAM
  banks and unavailable RTC selections are compiled gates.
- **Writable memory:** independent 128-byte page heads, including VRAM and OAM.
  `dmg_pages()` maps the full DMG address space and all four RAM banks. Reduced
  configurations trap on unallocated accesses rather than falling back to host
  memory. Echo RAM aliases WRAM; the unusable OAM tail reads FF and ignores writes.

Optional compiler features (timed bus phases, DMG I/O masks, split bus
permissions, vector feedback, one-tap convolution) are listed in
[TRACE.md](TRACE.md) and [READ_TIMING.md](READ_TIMING.md).

## Capacity

The compiler reports capacity directly. For the full configuration (1 MiB ROM,
8 KiB VRAM, 8 KiB WRAM, OAM/I/O/HRAM and 32 KiB cartridge RAM) the base circuit
has about 172 layers, 2,603 logical memory heads and hidden size 7,168. Its
dense equivalent would be about 33.7 billion parameters (67 GB in bf16), but only
about 5.7 million coefficients are nonzero, so the sparse checkpoint is a few
hundred megabytes. The full dense checkpoint has never been materialized; the
sparse format is not a stock HF directory. The fully phased build used for
cartridge work has 176 layers.

```sh
uv run python -m qwengameboy.capacity --full-memory
```

This compiles the full-memory circuit and runs an original 17-instruction
boundary program (banked ROM, cartridge RAM bank 3, the last VRAM/WRAM bytes,
echo RAM and IE), comparing every register, cycle and write with the oracle.

## The original spike

The first proof (v0) held only A/B/F and PC, supported 13 instructions, a 128-byte
ROM and a 128-byte RAM window, and emitted 12 tokens per instruction. It is kept
as the stock-HF fidelity fixture behind `qwengameboy.validate`; see
[BASELINE.md](BASELINE.md).
