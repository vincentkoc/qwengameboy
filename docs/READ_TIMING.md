# Compiled data-read phases

The optional `timed_reads=True, bus_control=True` circuit emits its own data-read
schedule. `Machine(..., timing="reads")` advances the disclosed peripherals to
those phases. There is no host opcode decoder, host CPU memory callback or
host-computed load result.

At `PREPARE=5`, the circuit captures opcode/operand bytes and the boundary IRQ
lines. It generates `READ_TIME=34` and `READ2_TIME=35` family tokens. Values are
zero for no read, or the read's ending T-cycle offset (8, 12 or 16). The host
consumes both generated tokens, advances the peripheral clock, logs/injects its
ordered events and updated BUS permissions, then sends `SAMPLE=6` / `SAMPLE2=7`.
Those commands latch data and validity from recurrent memory inside the model.
`STEP=0` computes the instruction from these captured inputs. Registers, ALU,
branches, addresses, bank decisions and writes still come from emitted weights.

Examples: `LD A,(HL)` samples at 8; `LDH A,(a8)` at 12; `LD A,(a16)` at 16;
`POP` reads at 8/12; unconditional `RET` at 8/12; taken conditional `RET` at
12/16; CB memory operations read at 12. The original 29-token commit record is
unchanged. Each instruction additionally generates two phase tokens and receives
one to three explicit phase commands. Phase commands are in `input_trace`, and
phase outputs in `phase_tokens`; both are retained in snapshots.

Interrupt selection uses the captured boundary lines. An interrupt raised while
an instruction reads does not retroactively replace that instruction. The live IF
head retains the newly raised bit for the next boundary. Normal writes retain
the existing final-machine-cycle scheduling.

```sh
uv run python -m qwengameboy compile --timed-reads \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/timed-cpu.safetensors
uv run python -m qwengameboy run --timing reads \
  --checkpoint checkpoints/timed-cpu.safetensors --rom /path/to/owner-cartridge.gb \
  --instructions 100
```

The circuit and timing mode must be selected together. Legacy checkpoints keep
their original behavior. CLI compilation also now correctly connects the
`--legacy-bus` option to the compiler; its default enables the bus gates.

## Evidence and remaining limits

Targeted actual-weight tests check a DIV transition between fetch and load,
VRAM becoming inaccessible before its data read, and IRQ arrival during a load.
Disk snapshot replay includes the read phase clock and generated phase history.
Stock unmodified HF and the native executor produce identical phase/commit
outputs when recurrent memory is explicitly changed between preparation and
sampling; the scalar reference checks the resulting CPU state.

This is a staged timing improvement, not a complete machine-cycle CPU. Opcode
and operand fetches are still captured at the instruction boundary. Write
permission is selected when the result record is computed, rather than at each
later write's bus cycle. Peripheral event sampling uses the end of a machine
cycle, not an independently qualified silicon T-phase. Read-timed link scheduling,
STOP oscillator behavior, I/O read masks and interrupt edge races remain further
gates. No idle skipping is implemented. Whole-machine snapshot schema 3 rejects
older whole-machine snapshots rather than guessing missing timing state.
