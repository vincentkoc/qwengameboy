# Direct CPU circuit

The first proof is a **standalone compiler-generated circuit**, not pretrained
Qwen playing a game. It runs under stock `Qwen3_5ForCausalLM`. All CPU results
come from emitted bf16 parameters. The graph has no RISC-V execution path.

```mermaid
flowchart LR
  seed[one-time ROM seed tokens] --> memory[DeltaNet ROM and RAM]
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

`reference.py` is independent scalar code. `vendor/q35/ir.py` evaluates circuit
nodes with exactness checks. `weights.py` emits parameter tensors and runs stock
HF inference. `sparse.py` changes only zero-free linear algebra within that same
model. `validate.py` is the boundary that imports both the oracle and circuit.
No execution backend obtains guest results from the oracle.

## Spike v0 capacity and tokens

The spike stores A/B/F and 16-bit PC in recurrent heads. It supports
NOP, LD A,d8, LD B,d8, ADD A,B, DEC B, INC A, XOR A, JR, JR NZ, JP,
LD (a16),A, LD A,(a16), HALT. **This is not a complete SM83.**
ROM: 0000–007f, initialized once by seed tokens; guest writes cannot modify it.
RAM: c000–c07f, written and read in recurrent state. ROM instruction/operand
fetches and data accesses outside these windows trap before a commit. Unwritten
in-window memory reads zero. Data loads in this spike target RAM only.
Registers C/D/E/H/L/SP, interrupts and peripherals are not in the spike.

Token integer = `family * 256 + payload`. Vocabulary has 15 families;
family zero uses STEP=0, HALT=1, TRAP=2, COMMIT=3. Seed families 1/2/3
supply address low, address high and ROM byte. Generated families 4..14 are
PC low, PC high, A, B, F, memory-address low, memory-address high, write-byte,
no-write-byte, control, T-cycles. One record is PC low/high, A/B/F,
address low/high, write or no-write byte, control, cycles, COMMIT,
then STEP or HALT: **12 generated tokens per completed instruction**.
Control bit 0 enables the write, bit 1 signals guest HALT, bit 2 traps.
The result is captured on STEP and held immutable while its fields are emitted.
The observer checks exact field order as well as values and ordered writes.

All arithmetic uses bits; no arbitrary 16-bit values are placed in a bf16 scalar.
The compiler's parallel-prefix adders compute carry/half-carry exactly. Emitter
checks reject unrepresentable weights. The exact IR evaluator also checks keys,
queries, activation ranges, intermediate values and norm ballast assumptions.
Actual forward inference requires a unique finite greedy token, without a
confidence tolerance or approximate argmax.

## Scaling boundary

The tiny bit-row layout is a proof, not a Pokémon memory design. A packed byte
ROM design can use row pairs and two value heads per key head: 8 KiB/key head,
128 KiB per 16-key/32-value layer, and eight such layers for 1 MiB ROM. One
fp32 recurrent matrix is 128 × 128 × 4 bytes; 256 value heads use 16 MiB.
These are derived capacities, not measured implementation/performance claims.
Writable RAM needs independently addressed writes; simply increasing ROM size
in a config does not implement cartridge banking or partial row writes.

The host PPU, timers, DMA, serial, joypad, snapshots and complete memory design
must pass separate gates. No commercial-game compatibility is claimed.
