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

This is a staged timing improvement, not a complete machine-cycle CPU. With data-read phases alone, opcode
and operand fetches are captured at the instruction boundary; the optional
fetch protocol below removes that limitation. Write
permission is selected when the result record is computed, rather than at each
later write's bus cycle. Peripheral event sampling uses the end of a machine
cycle, not an independently qualified silicon T-phase. Read-timed link scheduling,
STOP oscillator behavior, I/O read masks and interrupt edge races remain further
gates. No idle skipping is implemented. Whole-machine snapshot schema 4 rejects
older whole-machine snapshots rather than guessing missing timing state.

## Optional opcode and operand fetch phases

`timed_fetches=True` (CLI `compile --timed-fetches`) additionally requires/enables
read phases. It retains the same `timing="reads"` host mode. At `BOUNDARY=8`,
weights capture IRQ lines and generate `FETCH_STATE=36` (1: execute an instruction,
0: interrupt or idle). For execution, the host advances to T=4 and sends
`FETCH_OPCODE=9`. The model samples the opcode from recurrent memory with the
current bus permissions and generates `FETCH_LENGTH=37` (1–3, zero for undefined
opcodes). The host follows that generated length, sending `FETCH_OPERAND=10` at
T=8 and `FETCH_HIGH=11` at T=12 when needed. It never decodes the opcode.
PREPARE/SAMPLE then handle any data reads as above. STOP advances past its padding
without a second fetch cycle; its oscillator and edge behavior remain unqualified.

Targeted tests sample DIV changes independently at opcode, low-operand and
high-operand fetches; finish DMA before a previously blocked ROM fetch; block a
VRAM fetch after mode 3 begins; and retain boundary IRQ selection while an IRQ
arrives during a fetch. The six cases passed in 6.27 s. All 512 base/CB decode
cases and the stock HF late-memory-change test passed in 93.41 s together.
Mid-record replay additionally retains both fetch and data latches and their
already-advanced clock. These tests qualify their explicit cases, not all
silicon bus edge races. With fetch/read phases alone, write permissions are selected when the result
record is computed and can become stale before its later write cycle; the write
profile below removes this limitation.

## Optional emitted writes and early IRQ acknowledgement

`timed_writes=True` / CLI `compile --timed-writes` enables the complete staged
fetch/read/write protocol with `timing="reads"`. It requires fetch and read
phases. PREPARE's two read-time outputs continue with WRITE_TIME/WRITE2_TIME
(families 38/39), then PHASE_ACK/NO_ACK (46/47). IRQ acknowledgement updates the
recurrent IF head and host mirror before its stack-write cycles. A newly raised
interrupt during service is retained rather than cleared again at final commit.

For a scheduled write, WRITE_PHASE/WRITE2_PHASE commands (12/13) generate three
address-low/address-high/value tokens: families 40/41/42 or 43/44/45. Forwarding
the generated value writes recurrent memory with the current BUS permission.
IF/IE update in this phase, and mapper changes use captured per-write permission.
The host observes those generated tokens and updates its peripheral mirror.
No address/value comes from a host opcode interpreter. The final 29-token CPU
record repeats the write intent for comparison but does not perform it again.
The host checks exact equality between phase attempts and the final record.
CLI token totals now include both CPU records and generated bus-phase tokens,
with separate counters for each component.

Targeted actual-tensor evidence:
- VRAM permission changing between opcode fetch and write, both blocked and
  newly allowed cases; IRQ reassertion after early ACK; stack disk replay; and
  DMA starting on the first write and blocking the second (5 tests, 13.25 s).
- IF reassertion between two CPU writes, DMA-blocked IE after an allowed HRAM
  write, and MBC3 phase writes/initial DMA-bank mirrors (3 tests, 11.97 s).
- All 512 base/CB decode cases including undefined traps (67.36 s).
- Unmodified stock HF and native match every phase/CPU token for an actual
  store/load pair and interrupt acknowledge/stack transition (68.92 s).
- Fresh-process full-memory CLI, legacy checkpoint and prior Machine regressions
  passed together (10 tests, 50.34 s).

Snapshot schema 4 also retains already-observed writes and mapper mirror state.
A resumed record must not repeat an I/O side effect such as starting DMA. Initial
host DMA mirrors now use the explicitly seeded ROM/RAM bank before the first
instruction, including disabled cartridge RAM. Authoritative CPU storage remains
recurrent. These results remove stale write-permission selection in this optional
profile. Silicon T-phase sampling, complete PPU FIFO/collisions, STOP oscillator,
I/O read masks and general linked scheduling remain unqualified.
The DMA mid-record side-effect replay passed separately in 14.14 s, retaining
the in-flight DMA byte index rather than restarting the transfer.

## Optional beginning-of-M-cycle sampling

`bus_start=True` / CLI `compile --bus-start` selects a separate coefficient
profile with all three bus protocols enabled. Opcode/operand fetches sample at
offsets 0/4/8. Active data reads and writes sample four T-cycles earlier than
the end-of-M profile; absent accesses still emit zero. For example `LD A,(HL)`
reads at 4 and `LDH (a8),A` writes at 8. Instruction durations and boundary IRQ
selection are unchanged. The host follows generated offsets; it does not decode
opcodes or calculate CPU results. Timer and DMA implementations are unchanged.

The independent scalar bus samples before advancing each access's four-cycle
duration and retains internal idle cycles. It checks every generated access
against that independent clock and drains the final instruction tail. Production
validation drivers derive the profile from checkpoint metadata. Existing
checkpoints without the flag retain end-of-M sampling; snapshots bind their
original coefficients and cannot silently migrate between profiles.

The new profile matches stock HF for emitted store/load and early IRQ service,
all 501 legal base/CB paths, and negative controls for absent writes and wrongly
timed reads. Selected TIMA/TMA reload, DIV-trigger, DMA end/restart/alias and
pending-transfer disk replay fixtures also pass. In particular the rapid-toggle
experiment now produces hardware BC=`FFD9`; the older profile's strict expected
failure remains BC=`FFD8`. These observations qualify selected access edges,
not all silicon T-phases or general hardware compatibility.
Both link schedulers also support this profile with independently checked
access clocks and disk replay. The matching-schedule driver requires the same
sampling profile on both peers; the asynchronous driver follows each peer's
own profile. Mixed-profile DIV-edge reads and full numeric replay pass separately.

```sh
uv run python -m qwengameboy compile --bus-start --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-start.safetensors
uv run python -m qwengameboy.frameproof --bus-start
```
