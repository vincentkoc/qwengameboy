# Emitted bus phases

By default the circuit computes an instruction at its boundary and the host
applies its writes at the final machine cycle. The optional bus-phase profiles
make the model itself emit *when* each fetch, read and write happens, so
peripherals can be advanced to exactly that point first. The host follows the
generated schedule; it never decodes an opcode, calls back into CPU memory or
computes a load result. Registers, ALU, branches, addresses, bank decisions and
written values still come from emitted weights.

Select the circuit and runtime together:

```sh
uv run python -m qwengameboy compile --timed-writes --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-cpu.safetensors
uv run python -m qwengameboy run --timing reads \
  --checkpoint checkpoints/dmg-cpu.safetensors --rom /path/to/owner-cartridge.gb \
  --instructions 100
```

Legacy checkpoints keep their original behaviour. `--legacy-bus` disables the
DMA/PPU bus-permission gates, which are otherwise on by default.

## Profiles

Each level includes the previous one.

| Compiler flag | Adds |
|---|---|
| `timed_reads=True` (`--timed-reads`) | Data-read phases |
| `timed_fetches=True` (`--timed-fetches`) | Opcode and operand fetch phases |
| `timed_writes=True` (`--timed-writes`) | Write phases and early IRQ acknowledge |
| `bus_start=True` (`--bus-start`) | Sample at the start rather than the end of each M-cycle |

## Data reads

At `PREPARE=5` the circuit captures opcode/operand bytes and boundary IRQ
lines, then generates `READ_TIME=34` and `READ2_TIME=35`: zero for no read, or
the read's T-cycle offset (8, 12 or 16 in the end-of-M profile). The host
advances peripherals to that offset, logs/injects ordered events and updated
BUS permissions, then sends `SAMPLE=6` / `SAMPLE2=7`. The model latches data and
validity from recurrent memory. `STEP=0` then computes the instruction.

Examples (end-of-M): `LD A,(HL)` reads at 8, `LDH A,(a8)` at 12, `LD A,(a16)` at
16, `POP` and `RET` at 8/12, a taken conditional `RET` at 12/16, CB memory
operations at 12.

Interrupt selection uses the captured boundary lines: an IRQ raised during a
load does not retroactively replace that instruction; the live IF head keeps
the bit for the next boundary.

## Fetches

At `BOUNDARY=8` the model captures IRQ lines and generates `FETCH_STATE=36`
(1: execute an instruction; 0: interrupt or idle). The host advances to the
opcode fetch and sends `FETCH_OPCODE=9`; the model samples the opcode under the
current bus permissions and generates `FETCH_LENGTH=37` (1–3; 0 for undefined).
The host follows that length with `FETCH_OPERAND=10` and `FETCH_HIGH=11`.
STOP skips its padding byte without a second fetch.

## Writes and early IRQ acknowledge

After the two read times, PREPARE generates `WRITE_TIME`/`WRITE2_TIME`
(families 38/39), then `PHASE_ACK`/`NO_ACK` (46/47). IRQ acknowledgement updates
the recurrent IF head and host mirror before the stack-write cycles; an
interrupt raised during service is kept rather than cleared at commit.

For each scheduled write, `WRITE_PHASE`/`WRITE2_PHASE` (12/13) generates
address-low, address-high and value tokens (families 40/41/42 or 43/44/45).
The model writes recurrent memory under the current BUS permission; IF/IE and
mapper writes take effect in this phase. The host observes the same tokens to
update its mirror. The final 29-token record repeats the write intent for
comparison only, and the host checks it equals the phase output.

## Start-of-M sampling

`bus_start=True` samples fetches at offsets 0/4/8 and data accesses four
T-cycles earlier than the end-of-M profile (for example `LD A,(HL)` reads at 4,
`LDH (a8),A` writes at 8). Durations and boundary IRQ selection are unchanged.
This profile matches several hardware-derived edges that the end-of-M profile
misses, notably the Mooneye rapid-toggle timer case
([DMA_TIMER.md](DMA_TIMER.md)). Snapshots are bound to their sampling profile
and cannot migrate between them. Link schedulers support both profiles.

```sh
uv run python -m qwengameboy compile --bus-start --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-start.safetensors
uv run python -m qwengameboy.frameproof --bus-start
```

## Token accounting

Each instruction adds two generated schedule tokens plus fetch/write phase
outputs, and receives one or more phase commands. Commands are recorded in
`input_trace`, generated phase outputs in `phase_tokens`; both are kept in
snapshots, along with any already-observed write so a resumed record never
repeats a side effect such as starting DMA. CLI token totals report CPU-record
and phase tokens separately.

## Validation and limits

Actual-weight tests cover a DIV change between fetch and load; VRAM blocked or
unblocked between fetch, read and write; IRQ arrival during a fetch or load; DMA
finishing before a blocked fetch; MBC3 phase writes; and mid-record snapshot
replay. All legal base/CB first-decode paths and undefined-opcode traps run
under each profile, and stock HF matches the native executor on representative
store/load and interrupt programs.

These qualify the tested edges, not every silicon T-phase. Peripheral events
are sampled at M-cycle boundaries, and STOP oscillator behaviour is not
qualified.
