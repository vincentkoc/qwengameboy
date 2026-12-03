# Architecture

QwenGameBoy compiles the Game Boy (DMG) SM83 CPU into Qwen3.5-compatible
layers. The layers use Gated DeltaNet recurrent state as addressable machine
memory. A pretrained Qwen model can join the same bundle as a text controller.

This page explains the design and the rules that keep it honest. For commands,
read [Getting started](GETTING_STARTED.md). For token formats, read the
[reference](REFERENCE.md).

## Design rules

1. **Four roles stay separate.** Code, reports and docs label each result as one
   of these:
   - an independent reference (scalar oracle, Peanut-GB, SameBoy),
   - the circuit IR evaluator,
   - the emitted-weight executor,
   - a host peripheral.
2. **Weights produce CPU results.** Register updates, ALU results, branches,
   loads, stores, stack operations and bank selection come from compiled layers.
   A reference may check a result. It never supplies one.
3. **Arithmetic is exact.** Values respect the emitter's bf16 limits. Greedy
   output must be a unique finite maximum. The project accepts no approximate
   argmax, tolerance, drift or inferred CPU state.
4. **Memory lives in recurrent state.** The loader writes the ROM once into
   read-only recurrent tables. No host callback fetches instructions. Writable
   RAM, VRAM, OAM, HRAM and mapper state are recurrent too.
5. **The host owns peripherals, and says so.** The PPU, timer, DMA, joypad and
   serial cable run on the host. Their effects reach the CPU only as explicit,
   timestamped inputs. The host never computes game logic, edits party data or
   draws frames without executed guest code.
6. **Runs are deterministic.** Execution uses no network. Validating the circuit
   needs no learned model. A modified ROM is never presented as unmodified.
7. **Snapshots are complete.** A checkpoint holds every recurrent matrix,
   convolution history, pending token, partial trace record, mapper state and
   host peripheral state. A RAM dump alone is not a checkpoint.
8. **Measurements are labelled.** Report wall time, token counts, memory and
   backend. Keep setup separate from steady execution. Label any accelerated or
   replayed playback.

## How the circuit works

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

The compiler emits bf16 parameters. No RISC-V or other intermediate CPU sits in
the graph. All arithmetic is bitwise, so no 16-bit value occupies a single bf16
scalar. Parallel-prefix adders compute carry and half-carry exactly.

The emitter rejects weights it cannot represent. The IR evaluator checks keys,
queries, activation ranges, intermediates and norm ballast. Inference requires a
unique finite greedy token.

## Code map

| Module | Role |
|---|---|
| `reference.py` | Independent scalar SM83 oracle. Executors and `Machine` never import it. |
| `vendor/q35/ir.py` | Circuit IR evaluator with exactness checks. |
| `core.py` | SM83 circuit compiler (`compile_core`) and token families (`core.FIELDS`). |
| `weights.py`, `sparse_weights.py`, `stock_loader.py` | Emit parameter tensors and load them as stock Hugging Face layers. |
| `numpy_backend.py`, `native_backend.py` | Generic sparse tensor executors (NumPy and C). |
| `machine.py`, `peripherals.py` | Host runtime: trace decoding, PPU, timer, DMA, joypad, serial. |
| `merged.py` | Combined Qwen and CPU bundle with a custom router. |
| `player.py` | Text observation and strict action parsing for the Qwen controller. |
| `validate.py`, `core_validate.py`, `linked_validation.py` | Validation code. It compares the oracle with the circuit and the executors from outside. |

The native kernel holds only sparse products, RMS norms, convolution, SiLU, bf16
rounding and Gated DeltaNet recurrence. It has no opcode, address map or game
rule.

## Instruction coverage

`core.py` implements every documented base and CB opcode as circuit operations.
That includes the registers A, F, B, C, D, E, H, L, SP and PC, exact flags, DAA,
signed SP arithmetic, conditional branches, the stack, execution from RAM and
HRAM, IME, EI delay, RETI, interrupt priority and acknowledge, the HALT bug,
STOP and explicit wake. Undefined opcodes trap.

Tests run every legal base and CB first-decode path (501 cases) through the
emitted tensors and compare it with the scalar oracle. Stock Hugging Face tests
cover representative register, CB and stack programs. A Peanut-GB C oracle
checks scalar instruction results. Path coverage is not an exhaustive operand
proof or a hardware-conformance proof.

## Memory

- **ROM.** Packed immutable tables hold 8 KiB per key head and two value heads.
  The loader initializes them once, before the first step.
- **Mapper.** MBC3 bank masking, bank-zero remapping, RAM enable, four 8 KiB RAM
  banks and unavailable RTC selections are compiled gates.
- **Writable memory.** Independent 128-byte page heads hold RAM, including VRAM
  and OAM. `dmg_pages()` maps the full DMG address space and all four RAM banks.
  A reduced build traps on an unallocated access. It never falls back to host
  memory. Echo RAM aliases WRAM. The unusable OAM tail reads FF and ignores
  writes.

## Machine scope

The target is the original DMG with MBC3 (power-of-two ROMs up to 128 banks). The
token format keeps machine-cycle timing, and optional
[bus phases](REFERENCE.md#bus-phases) add per-access timing. The
[bus map](REFERENCE.md#bus-map-and-mapper) lists the address space. The runtime
may reuse results only when it proves the numeric state repeats bit for bit, and
every T-cycle still advances the host ([Performance](PERFORMANCE.md#exact-reuse)).
The pretrained Qwen model sees only a text observation and answers with a strict
JSON action ([Qwen guide](QWEN.md)).

## Capacity

The compiler reports capacity directly. For the full configuration (1 MiB ROM,
8 KiB VRAM, 8 KiB WRAM, OAM, I/O, HRAM and 32 KiB cartridge RAM), the base
circuit has about 172 layers, 2,603 logical memory heads and hidden size 7,168.
The fully phased build used for cartridge work has 176 layers.

The dense equivalent would hold about 33.7 billion parameters (67 GB in bf16).
Only about 5.7 million coefficients are nonzero, so the sparse checkpoint takes a
few hundred megabytes. Nobody has built the dense full-memory checkpoint. The
sparse format is not a stock Hugging Face directory.

```sh
uv run python -m qwengameboy.capacity --full-memory
```

The command compiles the full-memory circuit. It then runs an original
17-instruction boundary program (banked ROM, cartridge RAM bank 3, the last
VRAM and WRAM bytes, echo RAM and IE). It compares every register, cycle and
write with the oracle.

## The baseline circuit

The first proof (v0) holds only A, B, F and PC. It supports 13 instructions,
128 bytes of ROM and 128 bytes of RAM, and it emits 12 tokens per instruction.
It stays as the stock Hugging Face fidelity fixture behind
`qwengameboy.validate`. See
[Getting started](GETTING_STARTED.md#first-check).

## What this design does not claim

- It does not run the boot ROM. Cartridge runs start from a declared
  post-firmware state.
- It does not model CGB, audio synthesis or the MBC3 clock.
- The host PPU is a progressive model with documented stalls. It is not a
  complete tile-fetch FIFO.
- No result here shows autonomous Qwen play, vision or real-time speed.

## Upstream starting points

[Qwenputer](https://github.com/divagr18/qwenputer) supplies the q35 compiler, IR,
primitives and emitter (MIT), adapted with attribution. Peanut-GB and SameBoy are
independent test references, and NESformer is a related research reference.
[PROVENANCE.md](../PROVENANCE.md) records exact revisions and adaptations.
